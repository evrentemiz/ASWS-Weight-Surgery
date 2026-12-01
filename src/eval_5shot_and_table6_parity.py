from __future__ import annotations

"""
5-Shot Prompting Baseline + Same-Hardware (RTX 5060) Table 6 Parity Verification:
  1. Builds a fixed 5-shot prompt strictly from the first 5 examples of the
     same 250-example ARC-Challenge train pool used by ASWS (zero leakage).
  2. Evaluates 5-shot prompting on both Qwen3-0.6B and OLMo-2-1B across
     ARC-test (1,172), OpenBookQA (500), HellaSwag (300), and MMLU-57 (300),
     with exact paired McNemar tests vs. 0-shot baseline.
  3. Re-runs Qwen3-0.6B ASWS (mlp_all, k=8, ridge=0.2, alpha=0.005, fast_svd)
     in-memory on the exact same RTX 5060 GPU so EVERY row of Table 6
     (Baseline, 5-Shot, Contextual Calib., DC-PMI, ASWS) is measured on
     identical hardware.

Original model files on disk are NEVER modified.
"""

import argparse
import gc
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import torch
from datasets import load_dataset
from tqdm import tqdm

from arch_utils import discover_hybrid_targets, load_model_universal, paired_mcnemar
from asws_runner import (
    apply_deltas_universal,
    build_deltas_universal,
    collect_asws_stats_universal,
    eval_arc,
    eval_ood_suite,
    measure_prompt_ppl,
    restore_deltas_universal,
    score_choice_logprob,
    strip_flags,
)


def build_5shot_arc_prefix(k: int = 5) -> str:
    ds = load_dataset("allenai/ai2_arc", "ARC-Challenge", split="train").select(range(k))
    blocks = []
    for ex in ds:
        gold_idx = ex["choices"]["label"].index(ex["answerKey"])
        gold_text = ex["choices"]["text"][gold_idx]
        blocks.append(f"Question: {ex['question']}\nAnswer: {gold_text}")
    return "\n\n".join(blocks) + "\n\n"


def eval_5shot_suite(
    model: torch.nn.Module,
    tokenizer: Any,
    model_label: str,
    prefix: str,
    base_flags: Dict[str, List[bool]] | None = None,
) -> Dict[str, Any]:
    prefix_tokens = int(tokenizer(prefix, add_special_tokens=False, return_tensors="pt")["input_ids"].shape[1])

    arc_ds = load_dataset("allenai/ai2_arc", "ARC-Challenge", split="test")
    obqa_ds = load_dataset("allenai/openbookqa", "main", split="test").select(range(500))
    hs_ds = load_dataset("Rowan/hellaswag", split="validation").select(range(300))
    mmlu_full = load_dataset("cais/mmlu", "all", split="test")
    step = len(mmlu_full) / 300.0
    mmlu_ds = mmlu_full.select([int(i * step) for i in range(300)])

    specs = [
        (
            "ARC-test",
            [
                (
                    prefix + f"Question: {ex['question']}\nAnswer:",
                    ex["choices"]["text"],
                    ex["choices"]["label"].index(ex["answerKey"]),
                )
                for ex in arc_ds
            ],
        ),
        (
            "OpenBookQA",
            [
                (
                    prefix + f"Question: {ex['question_stem']}\nAnswer:",
                    ex["choices"]["text"],
                    ex["choices"]["label"].index(ex["answerKey"]),
                )
                for ex in obqa_ds
            ],
        ),
        (
            "HellaSwag",
            [(prefix + ex["ctx"], ex["endings"], int(ex["label"])) for ex in hs_ds],
        ),
        (
            "MMLU-57",
            [
                (prefix + f"Question: {ex['question']}\nAnswer:", ex["choices"], int(ex["answer"]))
                for ex in mmlu_ds
            ],
        ),
    ]

    out: Dict[str, Any] = {"prefix_tokens": prefix_tokens, "benchmarks": {}}
    for b_name, examples in specs:
        flags: List[bool] = []
        t0 = time.time()
        for prompt, choices, gold_idx in tqdm(examples, desc=f"{model_label} 5-shot | {b_name}"):
            scores = [score_choice_logprob(model, tokenizer, prompt, c) for c in choices]
            pred = int(max(range(len(scores)), key=lambda i: scores[i]))
            flags.append(bool(pred == gold_idx))
        elapsed = round(time.time() - t0, 2)
        n = len(flags)
        acc = round(100.0 * sum(flags) / max(n, 1), 2)
        entry: Dict[str, Any] = {"n": n, "correct": sum(flags), "accuracy": acc, "elapsed_s": elapsed}
        if base_flags and b_name in base_flags:
            b_acc = round(100.0 * sum(base_flags[b_name]) / max(len(base_flags[b_name]), 1), 2)
            entry["delta_acc"] = round(acc - b_acc, 2)
            entry["mcnemar"] = paired_mcnemar(base_flags[b_name], flags)
        out["benchmarks"][b_name] = entry

    ood_vals = [out["benchmarks"][b]["accuracy"] for b in ("OpenBookQA", "HellaSwag", "MMLU-57")]
    out["ood_avg"] = round(sum(ood_vals) / 3.0, 2)
    return out


def eval_baseline_flags(model: torch.nn.Module, tokenizer: Any) -> Tuple[Dict[str, List[bool]], Dict[str, Any]]:
    arc = eval_arc(model, tokenizer, split="test", limit=0)
    ood = eval_ood_suite(model, tokenizer, obqa_n=500, hs_n=300, mmlu_n=300)
    flags = {
        "ARC-test": arc["flags"],
        "OpenBookQA": ood["OpenBookQA"]["flags"],
        "HellaSwag": ood["HellaSwag"]["flags"],
        "MMLU-57": ood["MMLU-57"]["flags"],
    }
    summary = {
        "ARC-test": arc["accuracy"],
        "OpenBookQA": ood["OpenBookQA"]["accuracy"],
        "HellaSwag": ood["HellaSwag"]["accuracy"],
        "MMLU-57": ood["MMLU-57"]["accuracy"],
        "OOD_Avg": ood["OOD_Avg"],
    }
    return flags, summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--out_path",
        type=str,
        default="results/laptop_v3/five_shot_and_table6_parity.json",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    prefix = build_5shot_arc_prefix(k=5)
    print(f"5-shot ARC-train prefix built ({len(prefix)} chars).")

    results: Dict[str, Any] = {}

    # 1. Qwen3-0.6B: Baseline + ASWS (same RTX 5060 hardware!) + 5-Shot
    print("\n=== [1/2] Qwen3-0.6B: RTX 5060 Parity (Baseline + ASWS + 5-Shot) ===")
    q_path = str(root / "models" / "Qwen3-0.6B")
    model, tokenizer, _ = load_model_universal(q_path)
    model.eval()
    arch = discover_hybrid_targets(model)

    q_base_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
    q_base_flags, q_base_sum = eval_baseline_flags(model, tokenizer)
    q_5shot = eval_5shot_suite(model, tokenizer, "Qwen3-0.6B", prefix, base_flags=q_base_flags)

    target_specs = arch["ablation_groups"]["mlp_all"]
    grads, in_cov = collect_asws_stats_universal(model, tokenizer, arch, target_specs, n_train=250)
    _, asws_deltas = build_deltas_universal(grads, in_cov, rank=8, ridge=0.2, fast_svd=True)
    backups = apply_deltas_universal(arch, asws_deltas, target_specs, alpha=0.005)
    q_asws_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
    q_asws_test = eval_arc(model, tokenizer, split="test", limit=0)
    q_asws_test["delta_acc"] = round(q_asws_test["accuracy"] - q_base_sum["ARC-test"], 2)
    q_asws_test["mcnemar"] = paired_mcnemar(q_base_flags["ARC-test"], q_asws_test["flags"])
    q_asws_ood = eval_ood_suite(
        model,
        tokenizer,
        obqa_n=500,
        hs_n=300,
        mmlu_n=300,
        base_ood={
            "OpenBookQA": {"accuracy": q_base_sum["OpenBookQA"], "flags": q_base_flags["OpenBookQA"]},
            "HellaSwag": {"accuracy": q_base_sum["HellaSwag"], "flags": q_base_flags["HellaSwag"]},
            "MMLU-57": {"accuracy": q_base_sum["MMLU-57"], "flags": q_base_flags["MMLU-57"]},
            "OOD_Avg": q_base_sum["OOD_Avg"],
        },
    )
    restore_deltas_universal(arch, backups)

    results["Qwen3-0.6B"] = {
        "baseline": {**q_base_sum, "ppl": q_base_ppl},
        "five_shot": q_5shot,
        "asws_rtx5060": {
            "group": "mlp_all",
            "rank": 8,
            "alpha": 0.005,
            "ppl": q_asws_ppl,
            "arc_test": strip_flags(q_asws_test),
            "ood": strip_flags(q_asws_ood),
        },
    }
    print(
        f"[Qwen3-0.6B RTX 5060] Base={q_base_sum['ARC-test']}%/{q_base_sum['OOD_Avg']}% | "
        f"5-Shot={q_5shot['benchmarks']['ARC-test']['accuracy']}%/{q_5shot['ood_avg']}% | "
        f"ASWS={q_asws_test['accuracy']}%/{q_asws_ood['OOD_Avg']}% (PPL {q_asws_ppl})"
    )

    del model, tokenizer, grads, in_cov, asws_deltas
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    # 2. OLMo-2-1B: 5-Shot (Baseline + ASWS already measured on this exact RTX 5060!)
    print("\n=== [2/2] OLMo-2-1B: 5-Shot Prompting (RTX 5060) ===")
    o_path = str(root / "models" / "OLMo-2-0425-1B")
    model, tokenizer, _ = load_model_universal(o_path)
    model.eval()
    o_base_flags, o_base_sum = eval_baseline_flags(model, tokenizer)
    o_5shot = eval_5shot_suite(model, tokenizer, "OLMo-2-1B", prefix, base_flags=o_base_flags)
    results["OLMo-2-1B"] = {
        "baseline": o_base_sum,
        "five_shot": o_5shot,
    }
    print(
        f"[OLMo-2-1B RTX 5060] Base={o_base_sum['ARC-test']}%/{o_base_sum['OOD_Avg']}% | "
        f"5-Shot={o_5shot['benchmarks']['ARC-test']['accuracy']}%/{o_5shot['ood_avg']}%"
    )

    out_file = root / args.out_path
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved 5-shot + Table 6 parity results to {out_file}")


if __name__ == "__main__":
    main()
