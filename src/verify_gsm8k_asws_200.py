"""
Experiment 7: Large-Scale Statistical Verification of On-Policy Contrastive GSM8K ASWS
  - Evaluates Baseline vs On-Policy Contrastive ASWS (alpha=0.002, rank=8, ridge=0.3)
    on 200 unseen GSM8K test problems with exact McNemar's significance test.
  - Evaluates side-by-side on our 10 custom EN+TR contamination-free open-ended questions.
  - Checks cross-task ARC-val (200) and Prompt PPL.
  - Saves the permanently edited weights to models/Qwen3-0.6B-ASWS-Math (original untouched!).
"""
import argparse
import json
import math
import time
from pathlib import Path

import torch
from scipy.stats import binomtest

from inspect_model import load_model_and_tokenizer
from eval_benchmark import eval_arc_challenge
from asws_experiment import (
    build_asws_deltas,
    apply_deltas,
    restore_weights,
    measure_prompt_ppl,
)
from open_ended_eval import eval_gsm8k_chat, eval_custom_questions, write_markdown_report
from contrastive_gsm8k_asws import (
    collect_onpolicy_gsm8k_pairs,
    collect_contrastive_gsm8k_stats,
)


def mcnemar_stats(base_records, edit_records):
    """Paired McNemar exact two-sided test on per-question correctness."""
    both_right = 0
    both_wrong = 0
    fixed = 0      # base wrong -> edit right
    broken = 0     # base right -> edit wrong
    for b, e in zip(base_records, edit_records):
        bc, ec = bool(b["correct"]), bool(e["correct"])
        if bc and ec:
            both_right += 1
        elif (not bc) and (not ec):
            both_wrong += 1
        elif (not bc) and ec:
            fixed += 1
        else:
            broken += 1

    discordant = fixed + broken
    p_val = binomtest(fixed, discordant, 0.5, alternative="two-sided").pvalue if discordant > 0 else 1.0
    return {
        "both_right": both_right,
        "both_wrong": both_wrong,
        "fixed_by_asws": fixed,
        "broken_by_asws": broken,
        "net_gain_questions": fixed - broken,
        "mcnemar_p_value": round(float(p_val), 6),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=str, required=True)
    parser.add_argument("--custom", type=str, default="data/custom_questions.json")
    parser.add_argument("--n_scan", type=int, default=100)
    parser.add_argument("--gsm_test", type=int, default=200)
    parser.add_argument("--arc_val", type=int, default=200)
    parser.add_argument("--alpha", type=float, default=0.002)
    parser.add_argument("--rank", type=int, default=8)
    parser.add_argument("--ridge", type=float, default=0.3)
    parser.add_argument("--save_dir", type=str, default="models/Qwen3-0.6B-ASWS-Math")
    parser.add_argument("--out_json", type=str, default="results/verify_gsm8k_asws_200.json")
    parser.add_argument("--out_md", type=str, default="results/gsm8k_asws_200_comparison.md")
    args = parser.parse_args()

    model, tokenizer, _ = load_model_and_tokenizer(args.model)
    model.eval()
    n_layers = len(model.model.layers)
    all_layers = list(range(n_layers))

    # 1. Baseline evaluation
    print("=== 1/3: BASELINE (Original Qwen3-0.6B) ===")
    base_gsm = eval_gsm8k_chat(model, tokenizer, limit=args.gsm_test)
    base_arc = eval_arc_challenge(model, tokenizer, split="validation", limit=args.arc_val)
    base_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
    base_cus = eval_custom_questions(model, tokenizer, args.custom)
    print(f"[BASELINE] GSM8K={base_gsm['correct']}/{base_gsm['n']} ({base_gsm['accuracy']}%, {base_gsm['elapsed_s']}s) | ARC-200={base_arc['accuracy']}% | PPL={base_ppl}")

    # 2. Extract On-Policy Contrastive GSM8K ASWS strictly from GSM8K train
    print(f"\n=== 2/3: EXTRACTING ON-POLICY CONTRASTIVE ASWS (scan={args.n_scan} train) ===")
    pairs = collect_onpolicy_gsm8k_pairs(model, tokenizer, n_scan=args.n_scan)
    grads, in_cov = collect_contrastive_gsm8k_stats(model, tokenizer, pairs, all_layers, "mlp.down_proj")
    _, asws_deltas = build_asws_deltas(grads, in_cov, rank=args.rank, ridge=args.ridge)

    # 3. Apply permanent in-memory ASWS edit and evaluate
    print(f"\n=== 3/3: ASWS-Math (rank={args.rank}, ridge={args.ridge}, alpha={args.alpha}) ===")
    backups = apply_deltas(model, asws_deltas, all_layers, "mlp.down_proj", alpha=args.alpha)
    edit_gsm = eval_gsm8k_chat(model, tokenizer, limit=args.gsm_test)
    edit_arc = eval_arc_challenge(model, tokenizer, split="validation", limit=args.arc_val)
    edit_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
    edit_cus = eval_custom_questions(model, tokenizer, args.custom)

    stats = mcnemar_stats(base_gsm["records"], edit_gsm["records"])
    delta_gsm = round(edit_gsm["accuracy"] - base_gsm["accuracy"], 2)
    delta_arc = round(edit_arc["accuracy"] - base_arc["accuracy"], 2)

    print(
        f"\n[ASWS-Math] GSM8K={edit_gsm['correct']}/{edit_gsm['n']} ({edit_gsm['accuracy']}%, {delta_gsm:+.2f}%, {edit_gsm['elapsed_s']}s) "
        f"| ARC-200={edit_arc['accuracy']}% ({delta_arc:+.2f}%) | PPL={edit_ppl}"
    )
    print(
        f"[McNemar] Fixed={stats['fixed_by_asws']}, Broken={stats['broken_by_asws']}, "
        f"Net={stats['net_gain_questions']:+d}, p={stats['mcnemar_p_value']}"
    )

    saved_path = None
    if edit_gsm["accuracy"] > base_gsm["accuracy"]:
        save_dir = Path(args.save_dir)
        save_dir.mkdir(parents=True, exist_ok=True)
        model.save_pretrained(save_dir)
        tokenizer.save_pretrained(save_dir)
        saved_path = str(save_dir)
        print(f"Saved improved permanent weights to {save_dir} (original untouched!)")

    restore_weights(model, backups, "mlp.down_proj")

    summary = {
        "model": args.model,
        "n_scan_train": args.n_scan,
        "n_mistake_pairs": len(pairs),
        "alpha": args.alpha,
        "rank": args.rank,
        "ridge": args.ridge,
        "baseline": {
            "gsm8k_correct": base_gsm["correct"],
            "gsm8k_n": base_gsm["n"],
            "gsm8k_acc": base_gsm["accuracy"],
            "gsm8k_time_s": base_gsm["elapsed_s"],
            "arc_200": base_arc["accuracy"],
            "ppl": base_ppl,
        },
        "asws_math": {
            "gsm8k_correct": edit_gsm["correct"],
            "gsm8k_n": edit_gsm["n"],
            "gsm8k_acc": edit_gsm["accuracy"],
            "gsm8k_delta": delta_gsm,
            "gsm8k_time_s": edit_gsm["elapsed_s"],
            "arc_200": edit_arc["accuracy"],
            "arc_delta": delta_arc,
            "ppl": edit_ppl,
        },
        "mcnemar": stats,
        "saved_model_dir": saved_path,
    }

    out_json = Path(args.out_json)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    write_markdown_report(
        {"Baseline": base_cus, f"ASWS-Math (a={args.alpha})": edit_cus},
        {
            "Baseline": {k: v for k, v in base_gsm.items() if k != "records"},
            f"ASWS-Math (a={args.alpha})": {k: v for k, v in edit_gsm.items() if k != "records"},
        },
        Path(args.out_md),
    )
    print(f"Saved JSON to {out_json} and Markdown report to {args.out_md}")


if __name__ == "__main__":
    main()
