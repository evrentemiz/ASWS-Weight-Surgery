from __future__ import annotations

"""
Inference-Time Calibration Baselines (Read-Only Forward Evaluation):
  1. Baseline: Length-normalized log-probability l_theta(c | q)
  2. DCPMI (Holtzman et al., 2021): Domain-Conditional PMI
       - Standard total log-prob ratio: log P(c | q) - log P(c | p_dom)
       - Length-normalized variant:     l(c | q) - l(c | p_dom)
  3. Content-Free Contextual Calibration (Zhao et al., 2021):
       - l(c | q) - l(c | p_cf), where p_cf = "Question: N/A\nAnswer:" (QA) / "\n" (HellaSwag)

Evaluates on the exact same ARC-Challenge test (1,172) and 3-tier OOD suite
(OpenBookQA 500, HellaSwag 300, strided MMLU-57 300) as asws_runner.py.
Model files on disk are NEVER modified.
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

from arch_utils import load_model_universal, paired_mcnemar


def score_choice_mean_and_sum(
    model: nn.Module, tokenizer: Any, prompt: str, choice_text: str
) -> Tuple[float, float]:
    """Return (length_normalized_mean_lp, total_sum_lp) of choice_text given prompt."""
    prompt_ids = tokenizer(prompt, add_special_tokens=True, return_tensors="pt")["input_ids"]
    full_ids = tokenizer(prompt + " " + choice_text, add_special_tokens=True, return_tensors="pt")["input_ids"]
    p_len = prompt_ids.shape[1]
    if full_ids.shape[1] <= p_len:
        return (-1e9, -1e9)
    input_ids = full_ids.to(model.device)
    with torch.no_grad():
        logits = model(input_ids=input_ids).logits
    shift_logits = logits[:, p_len - 1 : -1, :]
    shift_labels = input_ids[:, p_len:]
    log_probs = F.log_softmax(shift_logits.float(), dim=-1)
    token_lps = log_probs.gather(-1, shift_labels.unsqueeze(-1)).squeeze(-1)
    return (float(token_lps.mean().item()), float(token_lps.sum().item()))


def eval_benchmark_calibrated(
    model: nn.Module,
    tokenizer: Any,
    name: str,
    examples: List[Tuple[str, List[str], int]],
    dom_prior_prompt: str,
    cf_prior_prompt: str,
) -> Dict[str, Any]:
    flags = {
        "baseline": [],
        "dcpmi_sum": [],
        "dcpmi_mean": [],
        "cc_mean": [],
    }
    t0 = time.time()
    for prompt, choices, gold_idx in tqdm(examples, desc=name):
        q_scores = [score_choice_mean_and_sum(model, tokenizer, prompt, c) for c in choices]
        dom_scores = [score_choice_mean_and_sum(model, tokenizer, dom_prior_prompt, c) for c in choices]
        cf_scores = [score_choice_mean_and_sum(model, tokenizer, cf_prior_prompt, c) for c in choices]

        base_s = [q[0] for q in q_scores]
        dcpmi_s = [q[1] - d[1] for q, d in zip(q_scores, dom_scores)]
        dcpmi_m = [q[0] - d[0] for q, d in zip(q_scores, dom_scores)]
        cc_m = [q[0] - f[0] for q, f in zip(q_scores, cf_scores)]

        flags["baseline"].append(int(max(range(len(choices)), key=lambda i: base_s[i])) == gold_idx)
        flags["dcpmi_sum"].append(int(max(range(len(choices)), key=lambda i: dcpmi_s[i])) == gold_idx)
        flags["dcpmi_mean"].append(int(max(range(len(choices)), key=lambda i: dcpmi_m[i])) == gold_idx)
        flags["cc_mean"].append(int(max(range(len(choices)), key=lambda i: cc_m[i])) == gold_idx)

    elapsed = round(time.time() - t0, 2)
    n = len(examples)
    out: Dict[str, Any] = {"n": n, "elapsed_s": elapsed}
    base_acc = round(100.0 * sum(flags["baseline"]) / max(n, 1), 2)
    for k, fl in flags.items():
        acc = round(100.0 * sum(fl) / max(n, 1), 2)
        entry: Dict[str, Any] = {"correct": sum(fl), "accuracy": acc}
        if k != "baseline":
            entry["delta_acc"] = round(acc - base_acc, 2)
            entry["mcnemar"] = paired_mcnemar(flags["baseline"], fl)
        out[k] = entry
    return out


def load_all_benchmarks() -> Dict[str, Tuple[List[Tuple[str, List[str], int]], str, str]]:
    arc_ds = load_dataset("allenai/ai2_arc", "ARC-Challenge", split="test")
    arc_ex = [
        (f"Question: {ex['question']}\nAnswer:", ex["choices"]["text"], ex["choices"]["label"].index(ex["answerKey"]))
        for ex in arc_ds
    ]

    obqa_ds = load_dataset("allenai/openbookqa", "main", split="test").select(range(500))
    obqa_ex = [
        (f"Question: {ex['question_stem']}\nAnswer:", ex["choices"]["text"], ex["choices"]["label"].index(ex["answerKey"]))
        for ex in obqa_ds
    ]

    hs_ds = load_dataset("Rowan/hellaswag", split="validation").select(range(300))
    hs_ex = [(ex["ctx"], ex["endings"], int(ex["label"])) for ex in hs_ds]

    mmlu_full = load_dataset("cais/mmlu", "all", split="test")
    step = len(mmlu_full) / 300.0
    mmlu_ds = mmlu_full.select([int(i * step) for i in range(300)])
    mmlu_ex = [
        (f"Question: {ex['question']}\nAnswer:", ex["choices"], int(ex["answer"]))
        for ex in mmlu_ds
    ]

    return {
        "ARC-test": (arc_ex, "Answer:", "Question: N/A\nAnswer:"),
        "OpenBookQA": (obqa_ex, "Answer:", "Question: N/A\nAnswer:"),
        "HellaSwag": (hs_ex, "\n", "N/A"),
        "MMLU-57": (mmlu_ex, "Answer:", "Question: N/A\nAnswer:"),
    }


def evaluate_model(model_path: str, model_label: str, benchmarks: Dict[str, Any]) -> Dict[str, Any]:
    print(f"\n=== Inference-Time Calibration Benchmark: {model_label} ===")
    model, tokenizer, _ = load_model_universal(model_path)
    model.eval()

    res: Dict[str, Any] = {"model": model_label, "path": model_path, "benchmarks": {}}
    for b_name, (examples, dom_p, cf_p) in benchmarks.items():
        b_res = eval_benchmark_calibrated(model, tokenizer, f"{model_label} | {b_name}", examples, dom_p, cf_p)
        res["benchmarks"][b_name] = b_res

    # Compute OOD macro average per method
    ood_summary: Dict[str, Any] = {}
    for m_key in ("baseline", "dcpmi_sum", "dcpmi_mean", "cc_mean"):
        vals = [res["benchmarks"][b][m_key]["accuracy"] for b in ("OpenBookQA", "HellaSwag", "MMLU-57")]
        ood_avg = round(sum(vals) / 3.0, 2)
        ood_summary[m_key] = ood_avg
    res["ood_avg"] = ood_summary

    print(f"Summary [{model_label}]:")
    for m_key in ("baseline", "dcpmi_sum", "dcpmi_mean", "cc_mean"):
        arc_a = res["benchmarks"]["ARC-test"][m_key]["accuracy"]
        arc_d = res["benchmarks"]["ARC-test"][m_key].get("delta_acc", 0.0)
        arc_p = res["benchmarks"]["ARC-test"][m_key].get("mcnemar", {}).get("p_value", None)
        print(f"  {m_key:11s} | ARC-test={arc_a:.2f}% ({arc_d:+.2f}%, p={arc_p}) | OOD_Avg={ood_summary[m_key]:.2f}%")

    del model, tokenizer
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return res


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--out_path",
        type=str,
        default="results/laptop_v3/contextual_calibration_results.json",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    benchmarks = load_all_benchmarks()

    models = [
        (str(root / "models" / "Qwen3-0.6B"), "Qwen3-0.6B"),
        (str(root / "models" / "OLMo-2-0425-1B"), "OLMo-2-1B"),
    ]
    all_res = [evaluate_model(p, lbl, benchmarks) for p, lbl in models]

    out_file = root / args.out_path
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps({"results": all_res}, indent=2), encoding="utf-8")
    print(f"\nSaved contextual calibration results to {out_file}")


if __name__ == "__main__":
    main()
