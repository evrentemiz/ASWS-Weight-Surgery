from __future__ import annotations

"""
Universal model loading, hybrid architecture discovery (Gated DeltaNet + Full Attention + MLP),
and exact paired statistical testing utilities.
Compatible with Python 3.9+ and transformers 4.51.x / 5.x.
"""

from typing import Any, Dict, List, Tuple
import torch
import torch.nn as nn
from scipy.stats import binomtest
from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer

try:
    from transformers import AutoModelForImageTextToText, AutoProcessor
except ImportError:
    AutoModelForImageTextToText = None
    AutoProcessor = None

try:
    from transformers import AutoModelForMultimodalLM
except ImportError:
    AutoModelForMultimodalLM = None


def _load_pretrained_with_dtype(cls, model_id: str, dtype: torch.dtype):
    """Handle transformers 4.51 (torch_dtype) vs 5.x (dtype) gracefully."""
    device_map = "cuda" if torch.cuda.is_available() else "cpu"
    try:
        return cls.from_pretrained(
            model_id,
            torch_dtype=dtype,
            device_map=device_map,
            trust_remote_code=True,
        )
    except TypeError:
        return cls.from_pretrained(
            model_id,
            dtype=dtype,
            device_map=device_map,
            trust_remote_code=True,
        )


def load_model_universal(model_id: str, dtype: torch.dtype = torch.bfloat16) -> Tuple[nn.Module, Any, Any]:
    """
    Load any causal or native-multimodal (Qwen3.5, Gemma-4, Gemma-3, Qwen3, Llama-3.2) model
    and return (model, tokenizer, config).
    """
    config = AutoConfig.from_pretrained(model_id, trust_remote_code=True)
    print(f"Model config type: {getattr(config, 'model_type', 'unknown')}")
    print(f"Architectures: {getattr(config, 'architectures', None)}")

    try:
        tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
        model = _load_pretrained_with_dtype(AutoModelForCausalLM, model_id, dtype)
        return model, tokenizer, config
    except Exception as e:
        print(f"AutoModelForCausalLM fallback ({type(e).__name__}: {e})")
        multimodal_classes = [cls for cls in (AutoModelForMultimodalLM, AutoModelForImageTextToText) if cls is not None]
        if not multimodal_classes:
            raise
        try:
            if AutoProcessor is not None:
                processor = AutoProcessor.from_pretrained(model_id, trust_remote_code=True)
                tokenizer = getattr(processor, "tokenizer", processor)
            else:
                tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
        except Exception:
            tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)

        last_err: Exception = e
        for cls in multimodal_classes:
            try:
                model = _load_pretrained_with_dtype(cls, model_id, dtype)
                return model, tokenizer, config
            except Exception as err:
                last_err = err
                print(f"{cls.__name__} fallback ({type(err).__name__}: {err})")
        raise last_err


def find_decoder_layers(model: nn.Module) -> Tuple[nn.ModuleList, str]:
    """Locate the primary text decoder ModuleList across CausalLM and Multimodal architectures."""
    candidate_paths = [
        ("model.layers", lambda m: m.model.layers),
        ("model.language_model.layers", lambda m: m.model.language_model.layers),
        ("language_model.model.layers", lambda m: m.language_model.model.layers),
        ("transformer.h", lambda m: m.transformer.h),
    ]
    for path_str, getter in candidate_paths:
        try:
            layers = getter(model)
            if isinstance(layers, nn.ModuleList) and len(layers) > 0:
                return layers, path_str
        except AttributeError:
            continue

    # Fallback: longest ModuleList with 'layers' in name, excluding vision/visual/audio towers
    best_mod = None
    best_name = ""
    best_len = 0
    for name, mod in model.named_modules():
        lname = name.lower()
        if any(k in lname for k in ("vision", "visual", "audio")):
            continue
        if isinstance(mod, nn.ModuleList) and "layers" in lname and len(mod) > best_len:
            best_mod = mod
            best_name = name
            best_len = len(mod)

    if best_mod is None:
        raise RuntimeError("Could not locate decoder layers ModuleList in model.")
    return best_mod, best_name


def discover_hybrid_targets(model: nn.Module) -> Dict[str, Any]:
    """
    Inspect all decoder layers and discover residual-writing nn.Linear projections:
      - mlp:         layer.mlp.down_proj
      - full_attn:   layer.self_attn.o_proj
      - linear_attn: layer.linear_attn.out_proj  (Qwen3.5 Gated DeltaNet)
    """
    layers, layers_path = find_decoder_layers(model)
    n_layers = len(layers)

    components: Dict[str, Dict[int, nn.Linear]] = {
        "mlp": {},
        "full_attn": {},
        "linear_attn": {},
    }
    layer_kinds: Dict[int, str] = {}

    for idx, layer in enumerate(layers):
        if hasattr(layer, "mlp") and hasattr(layer.mlp, "down_proj") and isinstance(layer.mlp.down_proj, nn.Linear):
            components["mlp"][idx] = layer.mlp.down_proj

        has_full = hasattr(layer, "self_attn") and hasattr(layer.self_attn, "o_proj") and isinstance(layer.self_attn.o_proj, nn.Linear)
        has_lin = hasattr(layer, "linear_attn") and hasattr(layer.linear_attn, "out_proj") and isinstance(layer.linear_attn.out_proj, nn.Linear)

        if has_full:
            components["full_attn"][idx] = layer.self_attn.o_proj
        if has_lin:
            components["linear_attn"][idx] = layer.linear_attn.out_proj

        if has_lin:
            layer_kinds[idx] = "linear_attn"
        elif has_full:
            layer_kinds[idx] = "full_attn"
        else:
            layer_kinds[idx] = "other"

    is_hybrid = bool(len(components["linear_attn"]) > 0 and len(components["full_attn"]) > 0)

    ablation_groups: Dict[str, List[Tuple[str, int]]] = {}
    if components["mlp"]:
        ablation_groups["mlp_all"] = [("mlp", l) for l in sorted(components["mlp"].keys())]
    if components["full_attn"]:
        ablation_groups["full_attn_all"] = [("full_attn", l) for l in sorted(components["full_attn"].keys())]
    if components["linear_attn"]:
        ablation_groups["linear_attn_all"] = [("linear_attn", l) for l in sorted(components["linear_attn"].keys())]

    all_residual: List[Tuple[str, int]] = []
    for comp in ("mlp", "full_attn", "linear_attn"):
        for l in sorted(components[comp].keys()):
            all_residual.append((comp, l))
    if all_residual:
        ablation_groups["all_residual"] = all_residual

    if is_hybrid and components["mlp"]:
        ablation_groups["mlp_linear_attn_layers"] = [
            ("mlp", l) for l in sorted(components["mlp"].keys()) if layer_kinds[l] == "linear_attn"
        ]
        ablation_groups["mlp_full_attn_layers"] = [
            ("mlp", l) for l in sorted(components["mlp"].keys()) if layer_kinds[l] == "full_attn"
        ]

    return {
        "layers_path": layers_path,
        "n_layers": n_layers,
        "is_hybrid": is_hybrid,
        "components": components,
        "layer_kinds": layer_kinds,
        "ablation_groups": ablation_groups,
    }


def paired_mcnemar(base_correct_flags: List[bool], edit_correct_flags: List[bool]) -> Dict[str, Any]:
    """Compute exact two-sided McNemar test on per-question boolean correctness."""
    if len(base_correct_flags) != len(edit_correct_flags):
        raise ValueError(f"Length mismatch: {len(base_correct_flags)} vs {len(edit_correct_flags)}")

    both_right = 0
    both_wrong = 0
    fixed = 0
    broken = 0
    for b, e in zip(base_correct_flags, edit_correct_flags):
        bc, ec = bool(b), bool(e)
        if bc and ec:
            both_right += 1
        elif (not bc) and (not ec):
            both_wrong += 1
        elif (not bc) and ec:
            fixed += 1
        else:
            broken += 1

    discordant = fixed + broken
    p_val = float(binomtest(fixed, discordant, 0.5, alternative="two-sided").pvalue) if discordant > 0 else 1.0
    return {
        "both_right": both_right,
        "both_wrong": both_wrong,
        "fixed": fixed,
        "broken": broken,
        "net": fixed - broken,
        "p_value": round(p_val, 6),
    }
