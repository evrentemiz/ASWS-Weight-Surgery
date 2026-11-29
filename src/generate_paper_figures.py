from __future__ import annotations

"""
Generate 4 publication-grade figures (300 DPI PNG + vector PDF) dynamically
from the verified JSON experiment results under results/.
"""

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np


ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
FIG_DIR = ROOT / "paper" / "figures"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 8.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linestyle": "--",
})

# Colorblind-safe Okabe-Ito inspired palette
C_BASE = "#7F8C8D"
C_RAW = "#D55E00"
C_ASWS = "#0072B2"
C_LORA = "#009E73"
C_NEG = "#CC79A7"


def load_json(rel_path: str) -> dict:
    with open(RESULTS / rel_path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_fig(fig, name: str):
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"{name}.png", dpi=300, bbox_inches="tight")
    fig.savefig(FIG_DIR / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {name}.png and {name}.pdf")


def fig1_scaling_and_ood():
    r06_arc = load_json("asws_exp2_mlp_qwen3_0.6b.json")
    r06_ood = load_json("ood_generalization_qwen3_0.6b.json")
    r17 = load_json("gx10/Qwen3-1.7B_paper_results.json")
    r20 = load_json("gx10/Qwen3.5-2B_paper_results.json")
    r40 = load_json("gx10/Qwen3.5-4B_paper_results.json")

    models = [
        "Qwen3-0.6B\n(Pure)",
        "Qwen3-1.7B\n(Pure)",
        "Qwen3.5-2B\n(Hybrid 3:1)",
        "Qwen3.5-4B\n(Hybrid 3:1)",
    ]

    base_arc = [
        r06_arc["test_comparison"]["baseline_test"]["accuracy"],
        r17["baseline"]["arc_test"]["accuracy"],
        r20["baseline"]["arc_test"]["accuracy"],
        r40["baseline"]["arc_test"]["accuracy"],
    ]
    raw_arc = [
        np.nan,
        r17["raw_grad"]["test"]["accuracy"],
        r20["raw_grad"]["test"]["accuracy"],
        r40["raw_grad"]["test"]["accuracy"],
    ]
    asws_arc = [
        r06_arc["test_comparison"]["edited_test"]["accuracy"],
        r17["best_asws_test"]["accuracy"],
        r20["best_asws_test"]["accuracy"],
        r40["best_asws_test"]["accuracy"],
    ]
    lora_arc = [
        np.nan,
        r17["lora"]["arc_test"]["accuracy"],
        r20["lora"]["arc_test"]["accuracy"],
        r40["lora"]["arc_test"]["accuracy"],
    ]

    base_ood = [
        r06_ood["baseline"]["OOD_Avg"],
        r17["baseline"]["ood"]["OOD_Avg"],
        r20["baseline"]["ood"]["OOD_Avg"],
        r40["baseline"]["ood"]["OOD_Avg"],
    ]
    raw_ood = [
        r06_ood["raw_grad_005"]["OOD_Avg"],
        r17["raw_grad"]["ood"]["OOD_Avg"],
        r20["raw_grad"]["ood"]["OOD_Avg"],
        r40["raw_grad"]["ood"]["OOD_Avg"],
    ]
    asws_ood = [
        r06_ood["asws_005"]["OOD_Avg"],
        r17["best_asws_ood"]["OOD_Avg"],
        r20["best_asws_ood"]["OOD_Avg"],
        r40["best_asws_ood"]["OOD_Avg"],
    ]
    lora_ood = [
        np.nan,
        r17["lora"]["ood"]["OOD_Avg"],
        r20["lora"]["ood"]["OOD_Avg"],
        r40["lora"]["ood"]["OOD_Avg"],
    ]

    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.5), sharey=False)
    x = np.arange(len(models))
    w = 0.185

    panels = [
        (axes[0], "(a) ARC-Challenge Unseen Test (N = 1,172)", base_arc, raw_arc, asws_arc, lora_arc, 86),
        (axes[1], "(b) 3-Tier OOD Average (N = 1,100)", base_ood, raw_ood, asws_ood, lora_ood, 67),
    ]

    for ax, title, b_vals, r_vals, a_vals, l_vals, ymax in panels:
        rects_b = ax.bar(x - 1.5 * w, b_vals, w, color=C_BASE)
        rects_r = ax.bar(x - 0.5 * w, np.nan_to_num(r_vals, nan=0.0), w, color=C_RAW)
        rects_a = ax.bar(x + 0.5 * w, a_vals, w, color=C_ASWS)
        rects_l = ax.bar(x + 1.5 * w, np.nan_to_num(l_vals, nan=0.0), w, color=C_LORA)

        for i in range(len(models)):
            if np.isnan(r_vals[i]):
                rects_r[i].set_visible(False)
            if np.isnan(l_vals[i]):
                rects_l[i].set_visible(False)

            ax.text(x[i] - 1.5 * w, b_vals[i] + 0.9, f"{b_vals[i]:.1f}", ha="center", va="bottom", fontsize=7.2, color="#444")
            if not np.isnan(r_vals[i]):
                ax.text(x[i] - 0.5 * w, r_vals[i] + 0.9, f"{r_vals[i]:.1f}", ha="center", va="bottom", fontsize=7.2, color=C_RAW)
            ax.text(x[i] + 0.5 * w, a_vals[i] + 0.9, f"{a_vals[i]:.1f}", ha="center", va="bottom", fontsize=7.4, fontweight="bold", color=C_ASWS)
            if not np.isnan(l_vals[i]):
                ax.text(x[i] + 1.5 * w, l_vals[i] + 0.9, f"{l_vals[i]:.1f}", ha="center", va="bottom", fontsize=7.2, color=C_LORA)

        ax.set_title(title)
        ax.set_xticks(x)
        ax.set_xticklabels(models)
        ax.set_ylabel("Accuracy (%)")
        ax.set_ylim(20, ymax)

    legend_handles = [
        Patch(facecolor=C_BASE, label="Baseline"),
        Patch(facecolor=C_RAW, label="Raw 1-Shot Grad"),
        Patch(facecolor=C_ASWS, label="ASWS (Ours, 1-shot)"),
        Patch(facecolor=C_LORA, label="LoRA (1-ep AdamW)"),
    ]
    axes[0].legend(handles=legend_handles, loc="upper left", frameon=True, framealpha=0.95)
    fig.suptitle("Scaling & Zero-Forgetting OOD Generalization Across Pure and Hybrid Architectures", fontsize=12, fontweight="bold", y=1.02)
    fig.tight_layout()
    save_fig(fig, "fig1_scaling_and_ood")


def _extract_hybrid_group_stats(paper_json: dict):
    base_ppl = paper_json["baseline"]["ppl"]
    groups = [
        ("linear_attn_all", "Gated DeltaNet\n(linear_attn.out_proj)"),
        ("full_attn_all", "Full Attention\n(self_attn.o_proj)"),
        ("mlp_full_attn_layers", "MLP in Full-Attn\nLayers Only"),
        ("mlp_linear_attn_layers", "MLP in DeltaNet\nLayers Only"),
        ("mlp_all", "MLP All Layers\n(mlp.down_proj)"),
        ("all_residual", "All Residual\nProjections"),
    ]
    rows = []
    for g_key, g_label in groups:
        pos = [e for e in paper_json["val_sweep"] if e["method"] == "asws" and e["group"] == g_key and e["alpha"] > 0]
        neg = [e for e in paper_json["val_sweep"] if e["method"] == "asws" and e["group"] == g_key and e["alpha"] < 0]
        best_pos = max(pos, key=lambda e: (e["accuracy"], -e["prompt_ppl"]))
        best_neg = neg[0]
        rows.append({
            "key": g_key,
            "label": g_label,
            "pos_delta": best_pos["delta_acc"],
            "pos_ppl_delta": round(best_pos["prompt_ppl"] - base_ppl, 3),
            "pos_p": best_pos["mcnemar"]["p_value"],
            "neg_delta": best_neg["delta_acc"],
        })
    return rows


def fig2_hybrid_deltanet_ablation():
    r20 = load_json("gx10/Qwen3.5-2B_paper_results.json")
    r40 = load_json("gx10/Qwen3.5-4B_paper_results.json")

    rows20 = _extract_hybrid_group_stats(r20)
    rows40 = _extract_hybrid_group_stats(r40)

    fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.9), sharey=True)
    y = np.arange(len(rows20))
    h = 0.36

    for ax, rows, title in [
        (axes[0], rows20, "(a) Qwen3.5-2B (18 DeltaNet + 6 Full-Attn)"),
        (axes[1], rows40, "(b) Qwen3.5-4B (24 DeltaNet + 8 Full-Attn)"),
    ]:
        pos_vals = [r["pos_delta"] for r in rows]
        neg_vals = [r["neg_delta"] for r in rows]

        ax.barh(y + h / 2, pos_vals, h, color=C_ASWS)
        ax.barh(y - h / 2, neg_vals, h, color=C_NEG)
        ax.axvline(0, color="#222", linewidth=1.0)

        for i, r in enumerate(rows):
            ppl_str = f"ΔPPL={r['pos_ppl_delta']:+.3f}"
            ax.text(
                r["pos_delta"] + 0.5,
                y[i] + h / 2,
                f"+{r['pos_delta']:.1f}% ({ppl_str})",
                va="center",
                ha="left",
                fontsize=7.6,
                fontweight="bold" if r["key"] == "linear_attn_all" else "normal",
                color="#004c7a" if r["key"] == "linear_attn_all" else "#222",
            )
            ax.text(
                r["neg_delta"] - 0.5,
                y[i] - h / 2,
                f"{r['neg_delta']:.1f}%",
                va="center",
                ha="right",
                fontsize=7.6,
                color="#7a2956",
            )

        ax.set_title(title)
        ax.set_xlabel("ARC-Challenge Validation Δ Accuracy (%)")
        ax.set_xlim(-34, 28)

    axes[0].set_yticks(y)
    axes[0].set_yticklabels([r["label"] for r in rows20])
    axes[0].invert_yaxis()

    legend_handles = [
        Patch(facecolor=C_ASWS, label="Best +α ASWS"),
        Patch(facecolor=C_NEG, label="Reversed −α (−0.005)"),
    ]
    fig.legend(handles=legend_handles, loc="upper center", ncol=2, bbox_to_anchor=(0.54, 0.94), frameon=True, framealpha=0.95)
    fig.suptitle("Hybrid Component Decomposition & Directional Sign Reversal in Qwen3.5", fontsize=12, fontweight="bold", y=1.01)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    save_fig(fig, "fig2_hybrid_deltanet_ablation")


def fig3_fluency_pareto():
    r06 = load_json("asws_exp2_mlp_qwen3_0.6b.json")
    r17 = load_json("gx10/Qwen3-1.7B_paper_results.json")
    r20 = load_json("gx10/Qwen3.5-2B_paper_results.json")
    r20_r32 = load_json("gx10_r32/Qwen3.5-2B_paper_results.json")
    r40 = load_json("gx10/Qwen3.5-4B_paper_results.json")

    fig, ax = plt.subplots(figsize=(8.0, 4.8))

    datasets = [
        ("Qwen3-0.6B", r06["baseline_val"]["ppl"], [e for e in r06["sweep"] if e["method"] == "asws" and e["group"] == "all_0_27" and e["alpha"] > 0], [e for e in r06["sweep"] if e["method"] == "raw_grad" and e["group"] == "all_0_27" and e["alpha"] == 0.005], "o"),
        ("Qwen3-1.7B", r17["baseline"]["ppl"], [e for e in r17["val_sweep"] if e["method"] == "asws" and e["group"] == "all_residual" and e["alpha"] > 0], [r17["raw_grad"]["val"]], "s"),
        ("Qwen3.5-2B (k=8)", r20["baseline"]["ppl"], [e for e in r20["val_sweep"] if e["method"] == "asws" and e["group"] == "mlp_linear_attn_layers" and e["alpha"] > 0], [r20["raw_grad"]["val"]], "^"),
        ("Qwen3.5-2B (k=32)", r20_r32["baseline"]["ppl"], [e for e in r20_r32["val_sweep"] if e["method"] == "asws" and e["group"] == "mlp_all" and e["alpha"] > 0], [r20_r32["raw_grad"]["val"]], "D"),
        ("Qwen3.5-4B", r40["baseline"]["ppl"], [e for e in r40["val_sweep"] if e["method"] == "asws" and e["group"] == "all_residual" and e["alpha"] > 0], [r40["raw_grad"]["val"]], "P"),
    ]

    raw_label_layout = {
        "Qwen3.5-2B (k=8)": ("Raw Qwen3.5-2B (k=8, PPL=20)", (1.15, 18.0), "left"),
        "Qwen3.5-4B": ("Raw Qwen3.5-4B (PPL=68)", (1.70, 5.2), "left"),
        "Qwen3-0.6B": ("Raw Qwen3-0.6B (PPL=371)", (2.25, 0.5), "left"),
        "Qwen3-1.7B": ("Raw Qwen3-1.7B (PPL=3878)", (2.85, -3.2), "left"),
        "Qwen3.5-2B (k=32)": ("Raw Qwen3.5-2B (k=32, PPL=441M)", (6.40, 8.8), "center"),
    }

    for label, base_ppl, asws_pts, raw_pts, marker in datasets:
        ax.scatter(
            [math.log10(p["prompt_ppl"] / base_ppl) for p in asws_pts],
            [p["delta_acc"] for p in asws_pts],
            color=C_ASWS,
            marker=marker,
            s=65,
            alpha=0.9,
            label=f"ASWS: {label}",
        )
        for p in raw_pts:
            lx = math.log10(p["prompt_ppl"] / base_ppl)
            ax.scatter([lx], [p["delta_acc"]], color=C_RAW, marker=marker, s=80, edgecolor="black", linewidth=0.7, zorder=4)
            txt, xy_txt, ha_align = raw_label_layout[label]
            ax.annotate(
                txt,
                xy=(lx, p["delta_acc"]),
                xytext=xy_txt,
                fontsize=7.6,
                fontweight="bold",
                color=C_RAW,
                ha=ha_align,
                va="center",
                arrowprops=dict(arrowstyle="->", color=C_RAW, lw=0.85, shrinkA=2, shrinkB=5),
            )

    ax.axvspan(-0.05, 0.25, color=C_ASWS, alpha=0.07, label="Safe Fluency Regime (PPL ≤ 1.8× base)")
    ax.axvline(0.0, color="#444", linestyle=":", linewidth=1.0)
    ax.axhline(0.0, color="#444", linestyle=":", linewidth=1.0)
    ax.set_xlim(-0.35, 8.1)
    ax.set_ylim(-11.5, 21.5)
    ax.set_xlabel(r"Fluency Drift: $\log_{10}(\mathrm{PPL}_{\mathrm{edited}} / \mathrm{PPL}_{\mathrm{base}})$  (0 = no drift)")
    ax.set_ylabel("ARC-Challenge Validation Δ Accuracy (%)")
    ax.set_title("Accuracy Gain vs. Fluency Preservation: ASWS vs. Raw 1-Shot Gradient")

    handles, labels = ax.get_legend_handles_labels()
    handles.append(Line2D([], [], marker="o", linestyle="None", color=C_RAW, markeredgecolor="black", markersize=7, label="Raw 1-Shot Grad (orange)"))
    ax.legend(handles=handles, loc="lower right", ncol=2, fontsize=7.5, frameon=True, framealpha=0.95)

    fig.tight_layout()
    save_fig(fig, "fig3_fluency_pareto")


def fig4_diagnostic_ablations():
    r_csws = load_json("csws_exp1_mlp_qwen3_0.6b.json")
    r_asws = load_json("asws_exp2_mlp_qwen3_0.6b.json")
    r_v2 = load_json("asws_v2_qwen3_0.6b.json")
    r_gsm = load_json("verify_gsm8k_asws_200.json")
    r_ood = load_json("ood_generalization_qwen3_0.6b.json")
    r_open = load_json("open_ended_qwen3_0.6b.json")

    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.4))

    sft_delta = r_v2["summary"]["ASWS-v2 GSM-only (MLP, a=0.005)"]["gsm8k_delta"]
    raw_gsm_delta = r_open["gsm8k"]["Raw Grad (alpha=0.005)"]["accuracy"] - r_open["gsm8k"]["Baseline"]["accuracy"]
    asws_pos_delta = r_asws["best_val"]["config"]["delta_acc"]
    asws_neg_delta = [e for e in r_asws["sweep"] if e["method"] == "asws" and e["group"] == "all_0_27" and e["alpha"] == -0.03][0]["delta_acc"]
    csws_delta = r_csws["best"]["config"]["delta_acc"]

    bars_a_lbl = [
        "Non-Contrastive\nSFT (GSM8K)",
        "Raw 1-Shot Grad\n(GSM8K)",
        "ASWS Reversed\n(−α, ARC-val)",
        "Symmetric CSWS\n(+α / −α, ARC-val)",
        "ASWS (Ours)\n(+α, ARC-val)",
    ]
    bars_a_val = [sft_delta, raw_gsm_delta, asws_neg_delta, csws_delta, asws_pos_delta]
    bars_a_col = [C_RAW, C_RAW, C_NEG, C_BASE, C_ASWS]

    xa = np.arange(len(bars_a_lbl))
    axes[0].bar(xa, bars_a_val, color=bars_a_col, width=0.58)
    axes[0].axhline(0, color="#222", linewidth=1.0)
    for i, v in enumerate(bars_a_val):
        axes[0].text(i, v + (1.2 if v >= 0 else -2.5), f"{v:+.1f}%", ha="center", va="bottom" if v >= 0 else "top", fontsize=8.5, fontweight="bold")
    axes[0].set_xticks(xa)
    axes[0].set_xticklabels(bars_a_lbl, fontsize=8)
    axes[0].set_ylabel("Accuracy Change vs. Baseline (%)")
    axes[0].set_ylim(-44, 11)
    axes[0].set_title("(a) Contrast & Whitening Stability Ablations (Qwen3-0.6B)")

    bars_b_lbl = [
        "ARC-Test\n(N=1,172)",
        "OpenBookQA\n(N=500)",
        "MMLU-57\n(N=300)",
        "HellaSwag\n(N=300)",
        "GSM8K CoT\n(N=200)",
    ]
    bars_b_val = [
        r_asws["test_comparison"]["delta_test_acc"],
        round(r_ood["asws_005"]["OpenBookQA"]["accuracy"] - r_ood["baseline"]["OpenBookQA"]["accuracy"], 2),
        round(r_ood["asws_005"]["MMLU-57"]["accuracy"] - r_ood["baseline"]["MMLU-57"]["accuracy"], 2),
        round(r_ood["asws_005"]["HellaSwag"]["accuracy"] - r_ood["baseline"]["HellaSwag"]["accuracy"], 2),
        r_gsm["asws_math"]["gsm8k_delta"],
    ]
    bars_b_col = [C_ASWS, C_ASWS, C_ASWS, C_ASWS, C_BASE]
    xb = np.arange(len(bars_b_lbl))
    axes[1].bar(xb, bars_b_val, color=bars_b_col, width=0.55)
    axes[1].axhline(0, color="#222", linewidth=1.0)
    for i, v in enumerate(bars_b_val):
        note = "\n(−25.7% time)" if i == 4 else ""
        axes[1].text(i, v + 0.25, f"{v:+.2f}%{note}", ha="center", va="bottom", fontsize=8, fontweight="bold")
    axes[1].set_xticks(xb)
    axes[1].set_xticklabels(bars_b_lbl, fontsize=8.3)
    axes[1].set_ylabel("Accuracy Gain vs. Baseline (%)")
    axes[1].set_ylim(-0.5, 8.2)
    axes[1].set_title("(b) Single-Shot Regime: Discriminative vs. CoT (Qwen3-0.6B)")

    fig.suptitle("Diagnostic Ablations & Empirical Regime Boundary of Single-Shot Weight Surgery", fontsize=12, fontweight="bold", y=1.02)
    fig.tight_layout()
    save_fig(fig, "fig4_diagnostic_ablations")


def main():
    fig1_scaling_and_ood()
    fig2_hybrid_deltanet_ablation()
    fig3_fluency_pareto()
    fig4_diagnostic_ablations()


if __name__ == "__main__":
    main()
