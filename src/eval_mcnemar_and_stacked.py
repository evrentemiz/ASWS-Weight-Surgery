from __future__ import annotations

"""
Final TMLR / Q1 Reviewer-Closing Experiment Suite (Read-Only on Model Files):
  Part 1 (Paired McNemar + Stacked ASWS + 5-Shot):
    On Qwen3-0.6B and OLMo-2-1B (identical RTX 5060 hardware):
      - Baseline (0-shot)
      - 5-Shot Prompting (first 5 examples from ARC-train)
      - 1-Epoch Pairwise LoRA (r=8, mlp_all, ARC-train 250)
      - ASWS (k=8, mlp_all, alpha=0.005, ARC-train 250)
      - ASWS + 5-Shot (stacked / complementary test!)
    Computes EXACT paired McNemar p-values for:
      - ASWS vs. 5-Shot
      - ASWS vs. LoRA
      - (ASWS + 5-Shot) vs. 5-Shot, vs. ASWS, and vs. Baseline

  Part 2 (Second Calibration Source: OpenBookQA-train, N=250, zero ARC data):
    Extracts ASWS strictly from OpenBookQA train (N=250) on Qwen3-0.6B and OLMo-2-1B,
    and evaluates bidirectional transfer on:
      - OpenBookQA test (500, in-domain for OBQA-calibrated ASWS)
      - ARC-Challenge test (1,172, now OOD!)
      - HellaSwag val (300, OOD)
      - MMLU-57 test (300, OOD)
      - Prompt PPL (50)

Original model files on disk are NEVER modified.
"""

import argparse
import gc
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F
from datasets import load_dataset
from tqdm import tqdm

from arch_utils import discover_hybrid_targets, load_model_universal, paired_mcnemar
from asws_runner import (
    apply_deltas_universal,
    build_deltas_universal,
    choice_logprob_tensor,
    collect_asws_stats_universal,
    eval_arc,
    eval_ood_suite,
    measure_prompt_ppl,
    restore_deltas_universal,
    score_choice_logprob,
    strip_flags,
)
from eval_5shot_and_table6_parity import build_5shot_arc_prefix
from lora_baseline import remove_lora, train_pairwise_lora


def eval_5shot_with_flags(
    model: nn.Module,
    tokenizer: Any,
    label: str,
    prefix: str,
) -> Dict[str, Any]:
    arc_ds = load_dataset("allenai/ai2_arc", "ARC-Challenge", split="test")
    obqa_ds = load_dataset("allenai/openbookqa", "main", split="test").select(range(500))
    hs_ds = load_dataset("Rowan/hellaswag", split="validation").select(range(300))
    mmlu_full = load_dataset("cais/mmlu", "all", split="test")
    step = len(mmlu_full) / 300.0
    mmlu_ds = mmlu_full.select([int(i * step) for i in range(300)])

    specs = [
        ("ARC-test", [(prefix + f"Question: {ex['question']}\nAnswer:", ex["choices"]["text"], ex["choices"]["label"].index(ex["answerKey"])) for ex in arc_ds]),
        ("OpenBookQA", [(prefix + f"Question: {ex['question_stem']}\nAnswer:", ex["choices"]["text"], ex["choices"]["label"].index(ex["answerKey"])) for ex in obqa_ds]),
        ("HellaSwag", [(prefix + ex["ctx"], ex["endings"], int(ex["label"])) for ex in hs_ds]),
        ("MMLU-57", [(prefix + f"Question: {ex['question']}\nAnswer:", ex["choices"], int(ex["answer"])) for ex in mmlu_ds]),
    ]

    out: Dict[str, Any] = {}
    for b_name, examples in specs:
        flags: List[bool] = []
        for prompt, choices, gold_idx in tqdm(examples, desc=f"{label} | {b_name}"):
            scores = [score_choice_logprob(model, tokenizer, prompt, c) for c in choices]
            flags.append(bool(int(max(range(len(scores)), key=lambda i: scores[i])) == gold_idx))
        out[b_name] = {
            "n": len(flags),
            "correct": sum(flags),
            "accuracy": round(100.0 * sum(flags) / max(len(flags), 1), 2),
            "flags": flags,
        }
    out["OOD_Avg"] = round(sum(out[b]["accuracy"] for b in ("OpenBookQA", "HellaSwag", "MMLU-57")) / 3.0, 2)
    return out


def eval_0shot_with_flags(model: nn.Module, tokenizer: Any) -> Dict[str, Any]:
    arc = eval_arc(model, tokenizer, split="test", limit=0)
    ood = eval_ood_suite(model, tokenizer, obqa_n=500, hs_n=300, mmlu_n=300)
    return {
        "ARC-test": {"n": arc["n"], "correct": arc["correct"], "accuracy": arc["accuracy"], "flags": arc["flags"]},
        "OpenBookQA": {"n": ood["OpenBookQA"]["n"], "correct": ood["OpenBookQA"]["correct"], "accuracy": ood["OpenBookQA"]["accuracy"], "flags": ood["OpenBookQA"]["flags"]},
        "HellaSwag": {"n": ood["HellaSwag"]["n"], "correct": ood["HellaSwag"]["correct"], "accuracy": ood["HellaSwag"]["accuracy"], "flags": ood["HellaSwag"]["flags"]},
        "MMLU-57": {"n": ood["MMLU-57"]["n"], "correct": ood["MMLU-57"]["correct"], "accuracy": ood["MMLU-57"]["accuracy"], "flags": ood["MMLU-57"]["flags"]},
        "OOD_Avg": ood["OOD_Avg"],
    }


def collect_asws_stats_openbookqa(
    model: nn.Module,
    tokenizer: Any,
    arch: Dict[str, Any],
    target_specs: List[Tuple[str, int]],
    n_train: int = 250,
) -> Tuple[Dict[Tuple[str, int], torch.Tensor], Dict[Tuple[str, int], torch.Tensor]]:
    """Collect single-pass ASWS stats strictly from OpenBookQA train (N=250, zero ARC data)."""
    ds = load_dataset("allenai/openbookqa", "main", split="train").select(range(n_train))

    unique_specs = sorted(set(target_specs))
    in_cov: Dict[Tuple[str, int], torch.Tensor] = {}
    grads: Dict[Tuple[str, int], torch.Tensor] = {}
    count = 0
    captures: Dict[Tuple[str, int], torch.Tensor] = {}
    hooks = []

    for comp, li in unique_specs:
        mod = arch["components"][comp][li]
        w = mod.weight
        d_out, d_in = w.shape
        in_cov[(comp, li)] = torch.zeros((d_in, d_in), dtype=torch.float32)
        grads[(comp, li)] = torch.zeros((d_out, d_in), dtype=torch.float32)

        def make_hook(key: Tuple[str, int]):
            def hook_fn(_module, inp, _out):
                x = inp[0].detach().float()
                captures[key] = x.mean(dim=(0, 1)).cpu()
            return hook_fn

        hooks.append(mod.register_forward_hook(make_hook((comp, li))))

    for p in model.parameters():
        p.requires_grad_(False)
    for comp, li in unique_specs:
        arch["components"][comp][li].weight.requires_grad_(True)

    for ex in tqdm(ds, desc=f"OBQA-train ASWS 1-pass ({len(unique_specs)} targets)"):
        prompt = f"Question: {ex['question_stem']}\nAnswer:"
        labels = ex["choices"]["label"]
        texts = ex["choices"]["text"]
        if ex["answerKey"] not in labels:
            continue
        gold_idx = labels.index(ex["answerKey"])
        gold_text = texts[gold_idx]

        # Identify hard negative
        best_neg_text = None
        best_neg_score = -1e18
        for idx, t in enumerate(texts):
            if idx == gold_idx:
                continue
            sc = score_choice_logprob(model, tokenizer, prompt, t)
            if sc > best_neg_score:
                best_neg_score = sc
                best_neg_text = t
        if best_neg_text is None:
            continue

        model.zero_grad(set_to_none=True)
        captures.clear()
        lp_pos = choice_logprob_tensor(model, tokenizer, prompt, gold_text)
        x_pos = dict(captures)

        captures.clear()
        lp_neg = choice_logprob_tensor(model, tokenizer, prompt, best_neg_text)
        x_neg = dict(captures)

        if lp_pos is None or lp_neg is None:
            continue

        loss = -F.logsigmoid(lp_pos - lp_neg)
        loss.backward()

        for key in unique_specs:
            comp, li = key
            w = arch["components"][comp][li].weight
            if w.grad is not None:
                grads[key].add_(-w.grad.detach().float().cpu())
            if key in x_pos and key in x_neg:
                xp = x_pos[key]
                xn = x_neg[key]
                in_cov[key].add_(0.5 * (torch.outer(xp, xp) + torch.outer(xn, xn)))
        count += 1

    for h in hooks:
        h.remove()
    for p in model.parameters():
        p.requires_grad_(False)

    if count > 0:
        for key in unique_specs:
            grads[key].div_(count)
            in_cov[key].div_(count)
    return grads, in_cov


def compare_methods(name_a: str, res_a: Dict[str, Any], name_b: str, res_b: Dict[str, Any]) -> Dict[str, Any]:
    out = {}
    for b in ("ARC-test", "OpenBookQA", "HellaSwag", "MMLU-57"):
        out[b] = {
            f"{name_a}_acc": res_a[b]["accuracy"],
            f"{name_b}_acc": res_b[b]["accuracy"],
            "diff_a_minus_b": round(res_a[b]["accuracy"] - res_b[b]["accuracy"], 2),
            "mcnemar": paired_mcnemar(res_b[b]["flags"], res_a[b]["flags"]),
        }
    return out


def run_model_full(model_path: str, model_label: str, prefix: str) -> Dict[str, Any]:
    print(f"\n================ {model_label} ================")
    model, tokenizer, _ = load_model_universal(model_path)
    model.eval()
    arch = discover_hybrid_targets(model)
    target_specs = arch["ablation_groups"]["mlp_all"]

    # 1. Baseline 0-shot
    base_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
    base_res = eval_0shot_with_flags(model, tokenizer)

    # 2. 5-Shot (unmodified weights)
    five_shot_res = eval_5shot_with_flags(model, tokenizer, f"{model_label} 5-Shot", prefix)

    # 3. 1-Epoch Pairwise LoRA (ARC-train 250, mlp_all)
    restore_lora, lora_stats = train_pairwise_lora(
        model, tokenizer, target_specs=target_specs, n_train=250, rank=8, lora_alpha=16.0, lr=1e-4, epochs=1, subset_seed=-1, lora_seed=42
    )
    lora_res = eval_0shot_with_flags(model, tokenizer)
    remove_lora(restore_lora)

    # 4. ASWS from ARC-train (mlp_all, alpha=0.005) + Stacked ASWS + 5-Shot
    grads_arc, cov_arc = collect_asws_stats_universal(model, tokenizer, arch, target_specs, n_train=250)
    _, deltas_arc = build_deltas_universal(grads_arc, cov_arc, rank=8, ridge=0.2, fast_svd=True)
    backups = apply_deltas_universal(arch, deltas_arc, target_specs, alpha=0.005)
    asws_arc_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
    asws_arc_res = eval_0shot_with_flags(model, tokenizer)
    stacked_res = eval_5shot_with_flags(model, tokenizer, f"{model_label} ASWS+5-Shot", prefix)
    restore_deltas_universal(arch, backups)

    del grads_arc, cov_arc, deltas_arc
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    # 5. Second Calibration Source: ASWS strictly from OpenBookQA-train (N=250)
    grads_obqa, cov_obqa = collect_asws_stats_openbookqa(model, tokenizer, arch, target_specs, n_train=250)
    _, deltas_obqa = build_deltas_universal(grads_obqa, cov_obqa, rank=8, ridge=0.2, fast_svd=True)
    backups = apply_deltas_universal(arch, deltas_obqa, target_specs, alpha=0.005)
    asws_obqa_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
    asws_obqa_res = eval_0shot_with_flags(model, tokenizer)
    restore_deltas_universal(arch, backups)

    paired_tests = {
        "asws_vs_5shot": compare_methods("asws", asws_arc_res, "5shot", five_shot_res),
        "asws_vs_lora": compare_methods("asws", asws_arc_res, "lora", lora_res),
        "stacked_vs_base": compare_methods("stacked", stacked_res, "base", base_res),
        "stacked_vs_5shot": compare_methods("stacked", stacked_res, "5shot", five_shot_res),
        "stacked_vs_asws": compare_methods("stacked", stacked_res, "asws", asws_arc_res),
        "obqa_cal_vs_base": compare_methods("obqa_asws", asws_obqa_res, "base", base_res),
    }

    print(f"\n--- SUMMARY [{model_label}] ---")
    print(f"  Baseline       : ARC={base_res['ARC-test']['accuracy']}% | OBQA={base_res['OpenBookQA']['accuracy']}% | OOD={base_res['OOD_Avg']}% | PPL={base_ppl}")
    print(f"  5-Shot         : ARC={five_shot_res['ARC-test']['accuracy']}% | OBQA={five_shot_res['OpenBookQA']['accuracy']}% | OOD={five_shot_res['OOD_Avg']}%")
    print(f"  LoRA (1-ep)    : ARC={lora_res['ARC-test']['accuracy']}% | OBQA={lora_res['OpenBookQA']['accuracy']}% | OOD={lora_res['OOD_Avg']}%")
    print(f"  ASWS (ARC-cal) : ARC={asws_arc_res['ARC-test']['accuracy']}% | OBQA={asws_arc_res['OpenBookQA']['accuracy']}% | OOD={asws_arc_res['OOD_Avg']}% | PPL={asws_arc_ppl}")
    print(f"  ASWS + 5-Shot  : ARC={stacked_res['ARC-test']['accuracy']}% | OBQA={stacked_res['OpenBookQA']['accuracy']}% | OOD={stacked_res['OOD_Avg']}%")
    print(f"  ASWS (OBQA-cal): ARC={asws_obqa_res['ARC-test']['accuracy']}% | OBQA={asws_obqa_res['OpenBookQA']['accuracy']}% | OOD={asws_obqa_res['OOD_Avg']}% | PPL={asws_obqa_ppl}")
    print(f"  p(ASWS vs 5-Shot ARC)={paired_tests['asws_vs_5shot']['ARC-test']['mcnemar']['p_value']}")
    print(f"  p(ASWS vs LoRA   ARC)={paired_tests['asws_vs_lora']['ARC-test']['mcnemar']['p_value']}")
    print(f"  p(Stacked vs ASWS ARC)={paired_tests['stacked_vs_asws']['ARC-test']['mcnemar']['p_value']}")
    print(f"  p(OBQA-cal vs Base OBQA)={paired_tests['obqa_cal_vs_base']['OpenBookQA']['mcnemar']['p_value']}, ARC={paired_tests['obqa_cal_vs_base']['ARC-test']['mcnemar']['p_value']}")

    del model, tokenizer, grads_obqa, cov_obqa, deltas_obqa
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    return {
        "model": model_label,
        "baseline": {**strip_flags(base_res), "ppl": base_ppl},
        "five_shot": strip_flags(five_shot_res),
        "lora": {**strip_flags(lora_res), "train_stats": lora_stats},
        "asws_arc_cal": {**strip_flags(asws_arc_res), "ppl": asws_arc_ppl},
        "asws_plus_5shot": strip_flags(stacked_res),
        "asws_obqa_cal": {**strip_flags(asws_obqa_res), "ppl": asws_obqa_ppl},
        "paired_mcnemar": paired_tests,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out_path", type=str, default="results/laptop_v3/tmlr_final_checks.json")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    prefix = build_5shot_arc_prefix(k=5)

    out = {
        "Qwen3-0.6B": run_model_full(str(root / "models" / "Qwen3-0.6B"), "Qwen3-0.6B", prefix),
        "OLMo-2-1B": run_model_full(str(root / "models" / "OLMo-2-0425-1B"), "OLMo-2-1B", prefix),
    }
    out_file = root / args.out_path
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\nSaved TMLR final checks to {out_file}")


if __name__ == "__main__":
    main()
