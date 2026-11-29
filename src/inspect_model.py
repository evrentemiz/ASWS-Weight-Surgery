"""Inspect Qwen3.5 hybrid architecture (Gated DeltaNet vs Full Attention vs MLP)."""
import argparse
import time
import torch
from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer

try:
    from transformers import AutoModelForImageTextToText, AutoProcessor
except ImportError:
    AutoModelForImageTextToText = None
    AutoProcessor = None


def load_model_and_tokenizer(model_id: str, dtype=torch.bfloat16):
    config = AutoConfig.from_pretrained(model_id, trust_remote_code=True)
    print(f"Model config type: {config.model_type}")
    print(f"Architectures: {getattr(config, 'architectures', None)}")

    # Prefer CausalLM if supported, fallback to ImageTextToText for native multimodal models
    try:
        tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(
            model_id,
            torch_dtype=dtype,
            device_map="cuda" if torch.cuda.is_available() else "cpu",
            trust_remote_code=True,
        )
        return model, tokenizer, config
    except Exception as e:
        print(f"AutoModelForCausalLM fallback ({type(e).__name__}: {e})")
        if AutoModelForImageTextToText is None:
            raise
        processor = AutoProcessor.from_pretrained(model_id, trust_remote_code=True)
        tokenizer = getattr(processor, "tokenizer", processor)
        model = AutoModelForImageTextToText.from_pretrained(
            model_id,
            torch_dtype=dtype,
            device_map="cuda" if torch.cuda.is_available() else "cpu",
            trust_remote_code=True,
        )
        return model, tokenizer, config


def inspect_layers(model):
    print("\n=== MODEL PARAMETER BREAKDOWN ===")
    total_params = 0
    buckets = {
        "linear_attn / deltanet": 0,
        "full_attn / self_attn": 0,
        "mlp": 0,
        "vision": 0,
        "embed / lm_head": 0,
        "norm / other": 0,
    }

    layer_types = {}
    for name, param in model.named_parameters():
        n = param.numel()
        total_params += n
        lname = name.lower()
        if "visual" in lname or "vision" in lname:
            buckets["vision"] += n
        elif "embed" in lname or "lm_head" in lname:
            buckets["embed / lm_head"] += n
        elif "linear_attn" in lname or "delta" in lname or "ssm" in lname or "conv1d" in lname:
            buckets["linear_attn / deltanet"] += n
        elif "self_attn" in lname or "attn" in lname:
            buckets["full_attn / self_attn"] += n
        elif "mlp" in lname or "gate_proj" in lname or "up_proj" in lname or "down_proj" in lname:
            buckets["mlp"] += n
        else:
            buckets["norm / other"] += n

        # Record per-layer type
        if ".layers." in name:
            parts = name.split(".layers.")[1].split(".")
            layer_idx = int(parts[0])
            submod = parts[1]
            if layer_idx not in layer_types:
                layer_types[layer_idx] = set()
            layer_types[layer_idx].add(submod)

    print(f"Total parameters: {total_params / 1e6:.2f}M")
    for k, v in buckets.items():
        pct = 100.0 * v / total_params if total_params else 0.0
        print(f"  {k:25s}: {v / 1e6:8.2f}M ({pct:5.1f}%)")

    print("\n=== LAYER-BY-LAYER HYBRID MAP ===")
    for idx in sorted(layer_types.keys()):
        subs = sorted(layer_types[idx])
        print(f"  Layer {idx:02d}: {', '.join(subs)}")

    # Print sample parameter names from first two distinct layer types
    print("\n=== SAMPLE PARAMETER NAMES (Layer 0 & Layer 3) ===")
    for name, param in model.named_parameters():
        if ".layers.0." in name or ".layers.3." in name:
            print(f"  {name:65s} {str(tuple(param.shape)):20s} {param.dtype}")


def quick_smoke_test(model, tokenizer):
    print("\n=== QUICK SMOKE TEST ===")
    prompt = "Question: A store has 15 apples. They sell 6 apples and then receive a shipment of 12 more apples. How many apples does the store have now?\nAnswer:"
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    t0 = time.time()
    with torch.no_grad():
        out = model.generate(
            **inputs,
            max_new_tokens=96,
            do_sample=False,
        )
    dt = time.time() - t0
    gen_tokens = out.shape[-1] - inputs["input_ids"].shape[-1]
    text = tokenizer.decode(out[0][inputs["input_ids"].shape[-1]:], skip_special_tokens=True)
    print(f"Generated {gen_tokens} tokens in {dt:.2f}s ({gen_tokens / max(dt, 1e-6):.1f} tok/s)")
    if torch.cuda.is_available():
        mem_gb = torch.cuda.max_memory_allocated() / (1024 ** 3)
        print(f"Peak CUDA VRAM allocated: {mem_gb:.2f} GB")
    print(f"Output:\n{text.strip()}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=str, default="Qwen/Qwen3.5-0.8B")
    args = parser.parse_args()

    print(f"CUDA available: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"GPU: {torch.cuda.get_device_name(0)}")

    model, tokenizer, _ = load_model_and_tokenizer(args.model)
    inspect_layers(model)
    quick_smoke_test(model, tokenizer)


if __name__ == "__main__":
    main()
