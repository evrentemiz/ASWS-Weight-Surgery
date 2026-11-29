"""
Experiment 3: 3-Tier Out-of-Distribution (OOD) Generalization & Retention Test

Extracts ASWS and Raw-Gradient weight edits STRICTLY from ARC-Challenge train (250 examples),
then evaluates zero-shot transfer and catastrophic forgetting across 3 unseen benchmarks:
  1. Near-OOD: OpenBookQA (test, 500 questions) - scientific/commonsense reasoning
  2. Mid-OOD:  HellaSwag (validation, 300 questions) - everyday physical commonsense
  3. Far-OOD:  MMLU (test, 300 uniformly sampled across all 57 subjects) - broad knowledge

Original model files on disk are NEVER modified.
"""
import argparse
import json
import time
from pathlib import Path

import torch
from datasets import load_dataset
from tqdm import tqdm

from inspect_model import load_model_and_tokenizer
from eval_benchmark import score_choice_logprob
from asws_experiment import (
    collect_asws_stats,
    build_asws_deltas,
    apply_deltas,
    restore_weights,
    measure_prompt_ppl,
)


def eval_openbookqa(model, tokenizer, limit: int = 500):
    ds = load_dataset("allenai/openbookqa", "main", split="test")
    if limit > 0:
        ds = ds.select(range(min(limit, len(ds))))

    correct = 0
    t0 = time.time()
    for ex in tqdm(ds, desc="OpenBookQA (test)"):
        prompt = f"Question: {ex['question_stem']}\nAnswer:"
        labels = ex["choices"]["label"]
        texts = ex["choices"]["text"]
        gold = ex["answerKey"]
        scores = [score_choice_logprob(model, tokenizer, prompt, t) for t in texts]
        pred = labels[int(max(range(len(scores)), key=lambda i: scores[i]))]
        correct += int(pred == gold)

    n = len(ds)
    return {
        "benchmark": "OpenBookQA",
        "n": n,
        "correct": correct,
        "accuracy": round(100.0 * correct / n, 2),
        "elapsed_s": round(time.time() - t0, 2),
    }


def eval_hellaswag(model, tokenizer, limit: int = 300):
    ds = load_dataset("Rowan/hellaswag", split="validation")
    if limit > 0:
        ds = ds.select(range(min(limit, len(ds))))

    correct = 0
    t0 = time.time()
    for ex in tqdm(ds, desc="HellaSwag (val)"):
        ctx = ex["ctx"]
        endings = ex["endings"]
        gold = int(ex["label"])
        scores = [score_choice_logprob(model, tokenizer, ctx, e) for e in endings]
        pred = int(max(range(len(scores)), key=lambda i: scores[i]))
        correct += int(pred == gold)

    n = len(ds)
    return {
        "benchmark": "HellaSwag",
        "n": n,
        "correct": correct,
        "accuracy": round(100.0 * correct / n, 2),
        "elapsed_s": round(time.time() - t0, 2),
    }


def eval_mmlu(model, tokenizer, limit: int = 300):
    ds = load_dataset("cais/mmlu", "all", split="test")
    # Uniformly stride across all 57 subjects so STEM + Humanities + Social Sciences are all covered
    total = len(ds)
    if limit > 0 and limit < total:
        step = total / limit
        indices = [int(i * step) for i in range(limit)]
        ds = ds.select(indices)

    correct = 0
    t0 = time.time()
    for ex in tqdm(ds, desc="MMLU (all-57)"):
        prompt = f"Question: {ex['question']}\nAnswer:"
        choices = ex["choices"]
        gold = int(ex["answer"])
        scores = [score_choice_logprob(model, tokenizer, prompt, c) for c in choices]
        pred = int(max(range(len(scores)), key=lambda i: scores[i]))
        correct += int(pred == gold)

    n = len(ds)
    return {
        "benchmark": "MMLU-57",
        "n": n,
        "correct": correct,
        "accuracy": round(100.0 * correct / n, 2),
        "elapsed_s": round(time.time() - t0, 2),
    }


def run_suite(model, tokenizer, obqa_n: int, hs_n: int, mmlu_n: int):
    r_obqa = eval_openbookqa(model, tokenizer, limit=obqa_n)
    r_hs = eval_hellaswag(model, tokenizer, limit=hs_n)
    r_mmlu = eval_mmlu(model, tokenizer, limit=mmlu_n)
    ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
    avg = round((r_obqa["accuracy"] + r_hs["accuracy"] + r_mmlu["accuracy"]) / 3.0, 2)
    return {
        "OpenBookQA": r_obqa,
        "HellaSwag": r_hs,
        "MMLU-57": r_mmlu,
        "OOD_Avg": avg,
        "prompt_ppl": ppl,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=str, required=True)
    parser.add_argument("--module", type=str, default="mlp.down_proj")
    parser.add_argument("--n_train", type=int, default=250)
    parser.add_argument("--rank", type=int, default=8)
    parser.add_argument("--ridge", type=float, default=0.2)
    parser.add_argument("--obqa_n", type=int, default=500)
    parser.add_argument("--hs_n", type=int, default=300)
    parser.add_argument("--mmlu_n", type=int, default=300)
    parser.add_argument("--out", type=str, default="results/ood_generalization_qwen3_0.6b.json")
    args = parser.parse_args()

    model, tokenizer, _ = load_model_and_tokenizer(args.model)
    model.eval()
    n_layers = len(model.model.layers)
    all_layers = list(range(n_layers))

    # 1. Baseline OOD Suite
    print("\n=== 1/4: BASELINE (Original Qwen3-0.6B) ===")
    base_res = run_suite(model, tokenizer, args.obqa_n, args.hs_n, args.mmlu_n)
    print(f"[BASELINE] OBQA={base_res['OpenBookQA']['accuracy']}% | HS={base_res['HellaSwag']['accuracy']}% | MMLU={base_res['MMLU-57']['accuracy']}% | Avg={base_res['OOD_Avg']}% | PPL={base_res['prompt_ppl']}")

    # 2. Extract ASWS & Raw-Grad strictly from ARC-Challenge train
    print("\n=== EXTRACTING WEIGHT EDITS FROM ARC-CHALLENGE TRAIN ONLY ===")
    grads, in_cov = collect_asws_stats(model, tokenizer, all_layers, args.module, n_train=args.n_train)
    raw_deltas, asws_deltas = build_asws_deltas(grads, in_cov, rank=args.rank, ridge=args.ridge)

    # 3. Evaluate Raw 1-Shot Gradient (alpha=0.005)
    print("\n=== 2/4: RAW 1-SHOT GRADIENT (alpha=0.005) ===")
    backups = apply_deltas(model, raw_deltas, all_layers, args.module, alpha=0.005)
    raw_res = run_suite(model, tokenizer, args.obqa_n, args.hs_n, args.mmlu_n)
    restore_weights(model, backups, args.module)
    print(f"[RAW_GRAD] OBQA={raw_res['OpenBookQA']['accuracy']}% | HS={raw_res['HellaSwag']['accuracy']}% | MMLU={raw_res['MMLU-57']['accuracy']}% | Avg={raw_res['OOD_Avg']}% | PPL={raw_res['prompt_ppl']}")

    # 4. Evaluate ASWS (alpha=0.005)
    print("\n=== 3/4: ASWS (Ours, rank=8, alpha=0.005) ===")
    backups = apply_deltas(model, asws_deltas, all_layers, args.module, alpha=0.005)
    asws_005 = run_suite(model, tokenizer, args.obqa_n, args.hs_n, args.mmlu_n)
    restore_weights(model, backups, args.module)
    print(f"[ASWS .005] OBQA={asws_005['OpenBookQA']['accuracy']}% | HS={asws_005['HellaSwag']['accuracy']}% | MMLU={asws_005['MMLU-57']['accuracy']}% | Avg={asws_005['OOD_Avg']}% | PPL={asws_005['prompt_ppl']}")

    # 5. Evaluate ASWS (alpha=0.003 - gentler step)
    print("\n=== 4/4: ASWS (Ours, rank=8, alpha=0.003) ===")
    backups = apply_deltas(model, asws_deltas, all_layers, args.module, alpha=0.003)
    asws_003 = run_suite(model, tokenizer, args.obqa_n, args.hs_n, args.mmlu_n)
    restore_weights(model, backups, args.module)
    print(f"[ASWS .003] OBQA={asws_003['OpenBookQA']['accuracy']}% | HS={asws_003['HellaSwag']['accuracy']}% | MMLU={asws_003['MMLU-57']['accuracy']}% | Avg={asws_003['OOD_Avg']}% | PPL={asws_003['prompt_ppl']}")

    summary = {
        "model": args.model,
        "source_train": "ARC-Challenge train (250)",
        "module": args.module,
        "rank": args.rank,
        "ridge": args.ridge,
        "baseline": base_res,
        "raw_grad_005": raw_res,
        "asws_005": asws_005,
        "asws_003": asws_003,
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(f"\nSaved OOD generalization results to {out_path}")


if __name__ == "__main__":
    main()
