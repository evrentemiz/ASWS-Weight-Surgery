from __future__ import annotations

"""
GX10 Cross-Dataset Calibration Check:
Calibrates ASWS strictly from OpenBookQA-train (N=250, zero ARC data) on Qwen/Qwen3.5-2B
for both mlp_linear_attn_layers (alpha=0.008) and linear_attn_all DeltaNet-only (alpha=0.003),
then evaluates bidirectional transfer on OpenBookQA-test (500), ARC-test (1,172), HellaSwag (300),
and MMLU-57 (300) with exact paired McNemar tests.
"""

import json
from pathlib import Path

from arch_utils import discover_hybrid_targets, load_model_universal
from asws_runner import (
    apply_deltas_universal,
    build_deltas_universal,
    measure_prompt_ppl,
    restore_deltas_universal,
    strip_flags,
)
from eval_mcnemar_and_stacked import (
    collect_asws_stats_openbookqa,
    compare_methods,
    eval_0shot_with_flags,
)


def main():
    model_id = "Qwen/Qwen3.5-2B"
    model, tokenizer, _ = load_model_universal(model_id)
    model.eval()
    arch = discover_hybrid_targets(model)

    base_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
    base_res = eval_0shot_with_flags(model, tokenizer)

    runs = {}
    for group_name, alpha in [("mlp_linear_attn_layers", 0.008), ("linear_attn_all", 0.003)]:
        target_specs = arch["ablation_groups"][group_name]
        grads, cov = collect_asws_stats_openbookqa(model, tokenizer, arch, target_specs, n_train=250)
        _, deltas = build_deltas_universal(grads, cov, rank=8, ridge=0.2, fast_svd=True)
        backups = apply_deltas_universal(arch, deltas, target_specs, alpha=alpha)
        ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
        res = eval_0shot_with_flags(model, tokenizer)
        restore_deltas_universal(arch, backups)
        cmp = compare_methods("obqa_asws", res, "base", base_res)
        runs[group_name] = {
            "alpha": alpha,
            "ppl": ppl,
            "results": strip_flags(res),
            "vs_base": cmp,
        }
        print(
            f"[Qwen3.5-2B OBQA-cal | {group_name} a={alpha}] "
            f"OBQA={res['OpenBookQA']['accuracy']}% (p={cmp['OpenBookQA']['mcnemar']['p_value']}) | "
            f"ARC={res['ARC-test']['accuracy']}% (p={cmp['ARC-test']['mcnemar']['p_value']}) | "
            f"MMLU={res['MMLU-57']['accuracy']}% | PPL={ppl}"
        )

    out_path = Path(__file__).resolve().parent.parent / "results" / "gx10_v3" / "qwen35_2b_obqa_calibration.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps({"model": model_id, "baseline": {**strip_flags(base_res), "ppl": base_ppl}, "runs": runs}, indent=2),
        encoding="utf-8",
    )
    print(f"Saved GX10 OBQA-train calibration results to {out_path}")


if __name__ == "__main__":
    main()
