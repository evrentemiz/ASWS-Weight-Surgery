from __future__ import annotations

"""
v3 Reviewer-Closing Benchmarks on GX10:
  Part A: Peak GPU VRAM (torch.cuda.max_memory_allocated) + GPU svd_lowrank wall-clock
          benchmark comparing single-group ASWS vs 1-epoch LoRA across all 4 Qwen models.
  Part B: 3-subset (seed 0, 1, 2) mean +- std variance on Qwen3.5-2B for both ASWS and
          1-epoch LoRA, plus norm-matched random rank-k control on ARC-test (1,172) & OOD (1,100).
"""

import argparse
import gc
import json
import statistics
import time
from pathlib import Path
from typing import Any, Dict, List

import torch

from arch_utils import discover_hybrid_targets, load_model_universal, paired_mcnemar
from asws_runner import (
    apply_deltas_universal,
    build_deltas_universal,
    build_random_rank_k_deltas,
    collect_asws_stats_universal,
    eval_arc,
    eval_ood_suite,
    measure_prompt_ppl,
    restore_deltas_universal,
    strip_flags,
)
from lora_baseline import remove_lora, train_pairwise_lora


def free_gpu():
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()


def run_vram_speed_benchmark(out_dir: Path, n_train: int = 250, rank: int = 8, ridge: float = 0.2) -> None:
    specs = [
        ("Qwen/Qwen3-0.6B", "mlp_all"),
        ("Qwen/Qwen3-1.7B", "all_residual"),
        ("Qwen/Qwen3.5-2B", "mlp_linear_attn_layers"),
        ("Qwen/Qwen3.5-4B", "all_residual"),
    ]
    rows: List[Dict[str, Any]] = []

    for model_id, group_name in specs:
        print(f"\n=== VRAM & Speed Benchmark: {model_id} ({group_name}) ===")
        model, tokenizer, _ = load_model_universal(model_id)
        model.eval()
        arch = discover_hybrid_targets(model)
        target_specs = arch["ablation_groups"][group_name]

        torch.cuda.synchronize()
        base_vram_mb = round(torch.cuda.memory_allocated() / (1024.0 ** 2), 1)

        # 1. ASWS with GPU svd_lowrank
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
        t0 = time.time()
        grads, in_cov = collect_asws_stats_universal(model, tokenizer, arch, target_specs, n_train=n_train)
        collect_s = round(time.time() - t0, 2)

        t1 = time.time()
        _, _ = build_deltas_universal(grads, in_cov, rank=rank, ridge=ridge, fast_svd=True)
        svd_s = round(time.time() - t1, 2)
        asws_total_s = round(collect_s + svd_s, 2)

        torch.cuda.synchronize()
        asws_peak_mb = round(torch.cuda.max_memory_allocated() / (1024.0 ** 2), 1)
        asws_delta_mb = round(asws_peak_mb - base_vram_mb, 1)

        del grads, in_cov
        gc.collect()
        torch.cuda.empty_cache()

        # 2. 1-Epoch LoRA
        restore_list, lora_stats = train_pairwise_lora(
            model,
            tokenizer,
            target_specs=target_specs,
            n_train=n_train,
            rank=rank,
            lora_alpha=float(rank * 2),
            lr=1e-4,
            epochs=1,
            subset_seed=-1,
            lora_seed=42,
        )
        remove_lora(restore_list)

        row = {
            "model": model_id,
            "group": group_name,
            "n_targets": len(target_specs),
            "base_vram_mb": base_vram_mb,
            "asws_collect_s": collect_s,
            "asws_fast_svd_s": svd_s,
            "asws_total_s": asws_total_s,
            "asws_peak_vram_mb": asws_peak_mb,
            "asws_delta_vram_mb": asws_delta_mb,
            "lora_time_s": lora_stats["elapsed_s"],
            "lora_peak_vram_mb": lora_stats["peak_vram_mb"],
            "lora_delta_vram_mb": lora_stats["delta_vram_mb"],
            "lora_trainable_params": lora_stats["trainable_params"],
        }
        print("BENCH ROW:", row)
        rows.append(row)

        del model, tokenizer
        free_gpu()

    out_path = out_dir / "vram_speed_benchmark.json"
    out_path.write_text(json.dumps({"results": rows}, indent=2), encoding="utf-8")
    print(f"Saved VRAM & speed benchmark to {out_path}")


def _mean_std(vals: List[float]) -> Dict[str, float]:
    return {
        "mean": round(statistics.mean(vals), 2),
        "std": round(statistics.stdev(vals), 2) if len(vals) > 1 else 0.0,
    }


def run_3seed_variance_and_random_control(
    out_dir: Path,
    model_id: str = "Qwen/Qwen3.5-2B",
    group_name: str = "mlp_linear_attn_layers",
    alpha: float = 0.008,
    rank: int = 8,
    ridge: float = 0.2,
    n_train: int = 250,
) -> None:
    print(f"\n=== 3-Seed Subset Variance & Random Control: {model_id} ({group_name}) ===")
    model, tokenizer, _ = load_model_universal(model_id)
    model.eval()
    arch = discover_hybrid_targets(model)
    target_specs = arch["ablation_groups"][group_name]

    base_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
    base_test = eval_arc(model, tokenizer, split="test", limit=0)
    base_ood = eval_ood_suite(model, tokenizer, obqa_n=500, hs_n=300, mmlu_n=300)

    # Random rank-k norm-matched control
    rand_deltas = build_random_rank_k_deltas(arch, target_specs, rank=rank, seed=12345)
    backups = apply_deltas_universal(arch, rand_deltas, target_specs, alpha=alpha)
    rand_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
    rand_test = eval_arc(model, tokenizer, split="test", limit=0)
    rand_test["delta_acc"] = round(rand_test["accuracy"] - base_test["accuracy"], 2)
    rand_test["mcnemar"] = paired_mcnemar(base_test["flags"], rand_test["flags"])
    rand_ood = eval_ood_suite(model, tokenizer, 500, 300, 300, base_ood=base_ood)
    restore_deltas_universal(arch, backups)

    asws_runs: List[Dict[str, Any]] = []
    lora_runs: List[Dict[str, Any]] = []

    for seed in (0, 1, 2):
        print(f"\n--- Subset Seed {seed} ---")
        t0 = time.time()
        grads, in_cov = collect_asws_stats_universal(model, tokenizer, arch, target_specs, n_train=n_train, subset_seed=seed)
        _, asws_deltas = build_deltas_universal(grads, in_cov, rank=rank, ridge=ridge, fast_svd=True)
        asws_s = round(time.time() - t0, 2)

        backups = apply_deltas_universal(arch, asws_deltas, target_specs, alpha=alpha)
        a_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
        a_test = eval_arc(model, tokenizer, split="test", limit=0)
        a_test["delta_acc"] = round(a_test["accuracy"] - base_test["accuracy"], 2)
        a_test["mcnemar"] = paired_mcnemar(base_test["flags"], a_test["flags"])
        a_ood = eval_ood_suite(model, tokenizer, 500, 300, 300, base_ood=base_ood)
        restore_deltas_universal(arch, backups)
        asws_runs.append({"seed": seed, "time_s": asws_s, "ppl": a_ppl, "arc_test": a_test, "ood": a_ood})

        restore_list, l_stats = train_pairwise_lora(
            model,
            tokenizer,
            target_specs=target_specs,
            n_train=n_train,
            rank=rank,
            lora_alpha=float(rank * 2),
            lr=1e-4,
            epochs=1,
            subset_seed=seed,
            lora_seed=42 + seed,
        )
        l_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
        l_test = eval_arc(model, tokenizer, split="test", limit=0)
        l_test["delta_acc"] = round(l_test["accuracy"] - base_test["accuracy"], 2)
        l_test["mcnemar"] = paired_mcnemar(base_test["flags"], l_test["flags"])
        l_ood = eval_ood_suite(model, tokenizer, 500, 300, 300, base_ood=base_ood)
        remove_lora(restore_list)
        lora_runs.append({"seed": seed, "train_stats": l_stats, "ppl": l_ppl, "arc_test": l_test, "ood": l_ood})

    summary = {
        "model": model_id,
        "group": group_name,
        "alpha": alpha,
        "rank": rank,
        "ridge": ridge,
        "baseline": {"ppl": base_ppl, "arc_test": base_test, "ood": base_ood},
        "random_control": {"ppl": rand_ppl, "arc_test": rand_test, "ood": rand_ood},
        "asws_runs": asws_runs,
        "lora_runs": lora_runs,
        "asws_summary": {
            "arc_test": _mean_std([r["arc_test"]["accuracy"] for r in asws_runs]),
            "ood_avg": _mean_std([r["ood"]["OOD_Avg"] for r in asws_runs]),
            "ppl": _mean_std([r["ppl"] for r in asws_runs]),
        },
        "lora_summary": {
            "arc_test": _mean_std([r["arc_test"]["accuracy"] for r in lora_runs]),
            "ood_avg": _mean_std([r["ood"]["OOD_Avg"] for r in lora_runs]),
            "ppl": _mean_std([r["ppl"] for r in lora_runs]),
        },
    }

    out_path = out_dir / "qwen35_2b_3seed_variance.json"
    out_path.write_text(json.dumps(strip_flags(summary), indent=2), encoding="utf-8")
    print(f"Saved 3-seed variance & random control to {out_path}")

    del model, tokenizer
    free_gpu()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out_dir", type=str, default="results/gx10_v3")
    args = parser.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    run_vram_speed_benchmark(out_dir)
    run_3seed_variance_and_random_control(out_dir)


if __name__ == "__main__":
    main()
