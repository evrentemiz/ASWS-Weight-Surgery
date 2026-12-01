from __future__ import annotations

"""
Unified Paper Experiment Runner for Asymmetric Spectral Whitened Weight Surgery (ASWS).
Supports Qwen3, Qwen3.5 (hybrid Gated DeltaNet + Full Attention), Llama-3.2, and Gemma-3.

Features:
  - Automatic hybrid component discovery (mlp, full_attn, linear_attn)
  - Single-pass 1-shot contrastive sensitivity + covariance whitening + Top-k SVD
  - Layer-type ablation (--hybrid_ablation) for hybrid architectures
  - Raw 1-shot gradient & negative-alpha causal sanity checks
  - Exact paired McNemar significance testing on every benchmark
  - Fair 1-epoch pairwise LoRA baseline comparison (--compare_lora)
  - Publication-ready JSON + Markdown summary export

Original model files on disk are NEVER modified.
"""

import argparse
import json
import math
import random
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F
from datasets import load_dataset
from tqdm import tqdm

from arch_utils import discover_hybrid_targets, load_model_universal, paired_mcnemar
from lora_baseline import remove_lora, train_pairwise_lora


def slugify(model_id: str) -> str:
    name = Path(model_id).name if ("/" in model_id or "\\" in model_id) else model_id
    return re.sub(r"[^a-zA-Z0-9._-]+", "_", name).strip("_")


def score_choice_logprob(model: nn.Module, tokenizer: Any, prompt: str, choice_text: str) -> float:
    """Length-normalized log-probability of choice_text given prompt (no grad)."""
    prompt_ids = tokenizer(prompt, add_special_tokens=True, return_tensors="pt")["input_ids"]
    full_ids = tokenizer(prompt + " " + choice_text, add_special_tokens=True, return_tensors="pt")["input_ids"]
    p_len = prompt_ids.shape[1]
    if full_ids.shape[1] <= p_len:
        return -1e9
    input_ids = full_ids.to(model.device)
    with torch.no_grad():
        logits = model(input_ids=input_ids).logits
    shift_logits = logits[:, p_len - 1 : -1, :]
    shift_labels = input_ids[:, p_len:]
    log_probs = F.log_softmax(shift_logits.float(), dim=-1)
    token_lps = log_probs.gather(-1, shift_labels.unsqueeze(-1)).squeeze(-1)
    return float(token_lps.mean().item())


def choice_logprob_tensor(model: nn.Module, tokenizer: Any, prompt: str, choice_text: str):
    """Differentiable length-normalized log-probability of choice_text given prompt."""
    prompt_ids = tokenizer(prompt, add_special_tokens=True, return_tensors="pt")["input_ids"]
    full_ids = tokenizer(prompt + " " + choice_text, add_special_tokens=True, return_tensors="pt")["input_ids"]
    p_len = prompt_ids.shape[1]
    if full_ids.shape[1] <= p_len:
        return None
    input_ids = full_ids.to(model.device)
    logits = model(input_ids=input_ids).logits
    shift_logits = logits[:, p_len - 1 : -1, :]
    shift_labels = input_ids[:, p_len:]
    log_probs = F.log_softmax(shift_logits.float(), dim=-1)
    token_lps = log_probs.gather(-1, shift_labels.unsqueeze(-1)).squeeze(-1)
    return token_lps.mean()


def measure_prompt_ppl(model: nn.Module, tokenizer: Any, n_samples: int = 50) -> float:
    ds = load_dataset("allenai/ai2_arc", "ARC-Challenge", split="validation").select(range(n_samples))
    total_nll = 0.0
    total_tokens = 0
    with torch.no_grad():
        for ex in ds:
            ids = tokenizer(ex["question"], return_tensors="pt")["input_ids"].to(model.device)
            if ids.shape[1] < 2:
                continue
            out = model(input_ids=ids, labels=ids)
            n_tok = ids.shape[1] - 1
            total_nll += float(out.loss.item()) * n_tok
            total_tokens += n_tok
    return round(math.exp(total_nll / max(total_tokens, 1)), 3)


def eval_arc(model: nn.Module, tokenizer: Any, split: str = "validation", limit: int = 200) -> Dict[str, Any]:
    ds = load_dataset("allenai/ai2_arc", "ARC-Challenge", split=split)
    if limit > 0:
        ds = ds.select(range(min(limit, len(ds))))

    flags: List[bool] = []
    t0 = time.time()
    for ex in tqdm(ds, desc=f"ARC-Challenge ({split})"):
        prompt = f"Question: {ex['question']}\nAnswer:"
        labels = ex["choices"]["label"]
        texts = ex["choices"]["text"]
        scores = [score_choice_logprob(model, tokenizer, prompt, t) for t in texts]
        pred = labels[int(max(range(len(scores)), key=lambda i: scores[i]))]
        flags.append(bool(pred == ex["answerKey"]))

    correct = sum(flags)
    n = len(flags)
    return {
        "benchmark": f"ARC-{split}",
        "n": n,
        "correct": correct,
        "accuracy": round(100.0 * correct / max(n, 1), 2),
        "elapsed_s": round(time.time() - t0, 2),
        "flags": flags,
    }


def eval_openbookqa(model: nn.Module, tokenizer: Any, limit: int = 500) -> Dict[str, Any]:
    ds = load_dataset("allenai/openbookqa", "main", split="test")
    if limit > 0:
        ds = ds.select(range(min(limit, len(ds))))

    flags: List[bool] = []
    t0 = time.time()
    for ex in tqdm(ds, desc="OpenBookQA (test)"):
        prompt = f"Question: {ex['question_stem']}\nAnswer:"
        labels = ex["choices"]["label"]
        texts = ex["choices"]["text"]
        scores = [score_choice_logprob(model, tokenizer, prompt, t) for t in texts]
        pred = labels[int(max(range(len(scores)), key=lambda i: scores[i]))]
        flags.append(bool(pred == ex["answerKey"]))

    correct = sum(flags)
    n = len(flags)
    return {
        "benchmark": "OpenBookQA",
        "n": n,
        "correct": correct,
        "accuracy": round(100.0 * correct / max(n, 1), 2),
        "elapsed_s": round(time.time() - t0, 2),
        "flags": flags,
    }


def eval_hellaswag(model: nn.Module, tokenizer: Any, limit: int = 300) -> Dict[str, Any]:
    ds = load_dataset("Rowan/hellaswag", split="validation")
    if limit > 0:
        ds = ds.select(range(min(limit, len(ds))))

    flags: List[bool] = []
    t0 = time.time()
    for ex in tqdm(ds, desc="HellaSwag (val)"):
        ctx = ex["ctx"]
        endings = ex["endings"]
        gold = int(ex["label"])
        scores = [score_choice_logprob(model, tokenizer, ctx, e) for e in endings]
        pred = int(max(range(len(scores)), key=lambda i: scores[i]))
        flags.append(bool(pred == gold))

    correct = sum(flags)
    n = len(flags)
    return {
        "benchmark": "HellaSwag",
        "n": n,
        "correct": correct,
        "accuracy": round(100.0 * correct / max(n, 1), 2),
        "elapsed_s": round(time.time() - t0, 2),
        "flags": flags,
    }


def eval_mmlu(model: nn.Module, tokenizer: Any, limit: int = 300) -> Dict[str, Any]:
    ds = load_dataset("cais/mmlu", "all", split="test")
    total = len(ds)
    if limit > 0 and limit < total:
        step = total / float(limit)
        ds = ds.select([int(i * step) for i in range(limit)])

    flags: List[bool] = []
    t0 = time.time()
    for ex in tqdm(ds, desc="MMLU-57 (test)"):
        prompt = f"Question: {ex['question']}\nAnswer:"
        choices = ex["choices"]
        gold = int(ex["answer"])
        scores = [score_choice_logprob(model, tokenizer, prompt, c) for c in choices]
        pred = int(max(range(len(scores)), key=lambda i: scores[i]))
        flags.append(bool(pred == gold))

    correct = sum(flags)
    n = len(flags)
    return {
        "benchmark": "MMLU-57",
        "n": n,
        "correct": correct,
        "accuracy": round(100.0 * correct / max(n, 1), 2),
        "elapsed_s": round(time.time() - t0, 2),
        "flags": flags,
    }


def eval_ood_suite(
    model: nn.Module,
    tokenizer: Any,
    obqa_n: int,
    hs_n: int,
    mmlu_n: int,
    base_ood: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    r_obqa = eval_openbookqa(model, tokenizer, limit=obqa_n)
    r_hs = eval_hellaswag(model, tokenizer, limit=hs_n)
    r_mmlu = eval_mmlu(model, tokenizer, limit=mmlu_n)
    avg = round((r_obqa["accuracy"] + r_hs["accuracy"] + r_mmlu["accuracy"]) / 3.0, 2)
    out = {
        "OpenBookQA": r_obqa,
        "HellaSwag": r_hs,
        "MMLU-57": r_mmlu,
        "OOD_Avg": avg,
    }
    if base_ood is not None:
        for k in ("OpenBookQA", "HellaSwag", "MMLU-57"):
            out[k]["delta_acc"] = round(out[k]["accuracy"] - base_ood[k]["accuracy"], 2)
            out[k]["mcnemar"] = paired_mcnemar(base_ood[k]["flags"], out[k]["flags"])
        out["OOD_Avg_delta"] = round(avg - base_ood["OOD_Avg"], 2)
    return out


def strip_flags(obj: Any) -> Any:
    """Return a clean copy without per-question boolean lists for concise JSON saving."""
    if isinstance(obj, dict):
        return {k: strip_flags(v) for k, v in obj.items() if k != "flags"}
    if isinstance(obj, list):
        return [strip_flags(x) for x in obj]
    return obj


def collect_asws_stats_universal(
    model: nn.Module,
    tokenizer: Any,
    arch: Dict[str, Any],
    target_specs: List[Tuple[str, int]],
    n_train: int = 250,
    subset_seed: int = -1,
) -> Tuple[Dict[Tuple[str, int], torch.Tensor], Dict[Tuple[str, int], torch.Tensor]]:
    """
    Single-pass collection of contrastive margin sensitivity and input covariance
    across arbitrary (component_name, layer_idx) targets.
    """
    unique_specs = sorted(set(target_specs))

    for p in model.parameters():
        p.requires_grad_(False)
    for comp, l in unique_specs:
        arch["components"][comp][l].weight.requires_grad_(True)

    grads: Dict[Tuple[str, int], torch.Tensor] = {}
    in_cov: Dict[Tuple[str, int], torch.Tensor] = {}
    for comp, l in unique_specs:
        mod = arch["components"][comp][l]
        grads[(comp, l)] = torch.zeros((mod.out_features, mod.in_features), dtype=torch.float32)
        in_cov[(comp, l)] = torch.zeros((mod.in_features, mod.in_features), dtype=torch.float32)

    act_cache: Dict[Tuple[str, int], torch.Tensor] = {}
    hooks = []

    def make_hook(key: Tuple[str, int]):
        def hook_fn(mod, inp, out):
            act_cache[key] = inp[0].detach().float().mean(dim=(0, 1)).cpu()
        return hook_fn

    for key in unique_specs:
        comp, l = key
        hooks.append(arch["components"][comp][l].register_forward_hook(make_hook(key)))

    ds = load_dataset("allenai/ai2_arc", "ARC-Challenge", split="train")
    n_take = min(n_train, len(ds))
    if subset_seed >= 0:
        indices = random.Random(subset_seed).sample(range(len(ds)), n_take)
        ds = ds.select(indices)
    else:
        ds = ds.select(range(n_take))

    count = 0
    try:
        for ex in tqdm(ds, desc=f"ASWS 1-pass sensitivity ({len(unique_specs)} targets)"):
            q = ex["question"]
            labels = ex["choices"]["label"]
            texts = ex["choices"]["text"]
            gold = ex["answerKey"]
            if gold not in labels:
                continue
            prompt = f"Question: {q}\nAnswer:"
            gold_idx = labels.index(gold)

            with torch.no_grad():
                best_neg_idx = None
                best_neg_lp = -1e9
                for j, txt in enumerate(texts):
                    if j == gold_idx:
                        continue
                    lp = choice_logprob_tensor(model, tokenizer, prompt, txt)
                    if lp is not None and lp.item() > best_neg_lp:
                        best_neg_lp = lp.item()
                        best_neg_idx = j
            if best_neg_idx is None:
                continue

            model.zero_grad(set_to_none=True)
            lp_pos = choice_logprob_tensor(model, tokenizer, prompt, texts[gold_idx])
            if lp_pos is None:
                continue
            x_pos = {k: act_cache[k] for k in unique_specs}

            lp_neg = choice_logprob_tensor(model, tokenizer, prompt, texts[best_neg_idx])
            if lp_neg is None:
                continue
            x_neg = {k: act_cache[k] for k in unique_specs}

            obj = F.logsigmoid(lp_pos - lp_neg)
            obj.backward()

            for key in unique_specs:
                comp, l = key
                w = arch["components"][comp][l].weight
                if w.grad is not None:
                    grads[key] += w.grad.detach().float().cpu()
                    w.grad = None
                xp = x_pos[key]
                xn = x_neg[key]
                in_cov[key] += 0.5 * (torch.outer(xp, xp) + torch.outer(xn, xn))
            count += 1
    finally:
        for h in hooks:
            h.remove()
        for p in model.parameters():
            p.requires_grad_(False)
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    for key in unique_specs:
        grads[key] /= max(count, 1)
        in_cov[key] /= max(count, 1)

    print(f"Collected 1-pass asymmetric contrastive stats from {count} train examples.")
    return grads, in_cov


def build_deltas_universal(
    grads: Dict[Tuple[str, int], torch.Tensor],
    in_cov: Dict[Tuple[str, int], torch.Tensor],
    rank: int = 8,
    ridge: float = 0.2,
    fast_svd: bool = False,
) -> Tuple[Dict[Tuple[str, int], torch.Tensor], Dict[Tuple[str, int], torch.Tensor]]:
    raw_deltas: Dict[Tuple[str, int], torch.Tensor] = {}
    asws_deltas: Dict[Tuple[str, int], torch.Tensor] = {}
    use_cuda = fast_svd and torch.cuda.is_available()
    for key, G in grads.items():
        raw_deltas[key] = G.clone()
        cov = in_cov[key]
        d_in = cov.shape[0]
        diag_scale = cov.diagonal().mean().item()
        lam = ridge * max(diag_scale, 1e-6)
        if use_cuda:
            try:
                cov_gpu = cov.cuda()
                G_gpu = G.cuda()
                reg_cov = cov_gpu + lam * torch.eye(d_in, dtype=torch.float32, device=cov_gpu.device)
                M_gpu = torch.linalg.solve(reg_cov, G_gpu.T).T
                k = min(rank, min(M_gpu.shape))
                q = min(k + 8, min(M_gpu.shape))
                U, S, V = torch.svd_lowrank(M_gpu, q=q, niter=4)
                asws_deltas[key] = ((U[:, :k] * S[:k]) @ V[:, :k].T).cpu()
                continue
            except Exception as err:
                print(f"fast_svd fallback on {key} ({type(err).__name__}: {err})")
        reg_cov = cov + lam * torch.eye(d_in, dtype=torch.float32)
        M = torch.linalg.solve(reg_cov, G.T).T
        U, S, Vh = torch.linalg.svd(M, full_matrices=False)
        k = min(rank, S.shape[0])
        asws_deltas[key] = (U[:, :k] * S[:k]) @ Vh[:k, :]
    return raw_deltas, asws_deltas


def build_random_rank_k_deltas(
    arch: Dict[str, Any],
    target_specs: List[Tuple[str, int]],
    rank: int = 8,
    seed: int = 12345,
) -> Dict[Tuple[str, int], torch.Tensor]:
    """Deterministic norm-agnostic rank-k random orthogonal direction for control ablations."""
    gen = torch.Generator(device="cpu").manual_seed(seed)
    rand_deltas: Dict[Tuple[str, int], torch.Tensor] = {}
    for comp, l in target_specs:
        w = arch["components"][comp][l].weight
        m, n = w.shape
        k = min(rank, m, n)
        A = torch.randn((m, k), generator=gen, dtype=torch.float32)
        B = torch.randn((k, n), generator=gen, dtype=torch.float32)
        rand_deltas[(comp, l)] = A @ B
    return rand_deltas


def apply_deltas_universal(
    arch: Dict[str, Any],
    deltas: Dict[Tuple[str, int], torch.Tensor],
    target_specs: List[Tuple[str, int]],
    alpha: float,
) -> Dict[Tuple[str, int], torch.Tensor]:
    backups: Dict[Tuple[str, int], torch.Tensor] = {}
    with torch.no_grad():
        for comp, l in target_specs:
            w = arch["components"][comp][l].weight
            backups[(comp, l)] = w.detach().clone()
            dW = deltas[(comp, l)].to(device=w.device, dtype=torch.float32)
            w_norm = w.float().norm().item()
            dw_norm = dW.norm().item()
            if dw_norm > 1e-12:
                w.add_(((alpha * (w_norm / dw_norm)) * dW).to(w.dtype))
    return backups


def restore_deltas_universal(arch: Dict[str, Any], backups: Dict[Tuple[str, int], torch.Tensor]) -> None:
    with torch.no_grad():
        for (comp, l), orig in backups.items():
            arch["components"][comp][l].weight.copy_(orig)


def write_summary_markdown(summary: Dict[str, Any], out_md: Path) -> None:
    lines = [
        f"# ASWS Paper Experiment Summary: `{summary['model']}`",
        "",
        f"- **Architecture:** `is_hybrid={summary['arch']['is_hybrid']}`, `n_layers={summary['arch']['n_layers']}`, `layers_path={summary['arch']['layers_path']}`",
        f"- **Components:** `mlp={summary['arch']['component_counts'].get('mlp', 0)}`, `full_attn={summary['arch']['component_counts'].get('full_attn', 0)}`, `linear_attn={summary['arch']['component_counts'].get('linear_attn', 0)}`",
        f"- **ASWS Compute Time:** collect={summary['timings']['collect_s']}s + svd={summary['timings']['svd_s']}s = **{summary['timings']['asws_total_s']}s** (rank={summary['config']['rank']}, ridge={summary['config']['ridge']})",
        "",
        "## 1. Validation Sweep (ARC-Challenge val)",
        "",
        "| Method | Group | Alpha | Acc (%) | Delta | PPL ↓ | McNemar p |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    base_val = summary["baseline"]["arc_val"]
    lines.append(f"| **Baseline** | — | — | **{base_val['accuracy']:.2f}%** | — | {summary['baseline']['ppl']} | — |")
    for row in summary["val_sweep"]:
        p_str = str(row["mcnemar"]["p_value"]) if "mcnemar" in row else "—"
        lines.append(
            f"| {row['method']} | `{row['group']}` | {row['alpha']:+.3f} | {row['accuracy']:.2f}% | {row['delta_acc']:+.2f}% | {row['prompt_ppl']} | {p_str} |"
        )

    if summary.get("lora") is not None:
        lora = summary["lora"]
        lines.extend([
            "",
            "## 2. ASWS vs. 1-Epoch Pairwise LoRA Comparison",
            "",
            f"- **LoRA Training:** {lora['train_stats']['elapsed_s']}s, trainable_params={lora['train_stats']['trainable_params']:,}, avg_loss={lora['train_stats']['avg_loss']}",
            f"- **ASWS Setup:** {summary['timings']['asws_total_s']}s, best=`{summary['best_asws']['group']}` (α={summary['best_asws']['alpha']:+.3f})",
            "",
            "| Method | Time (s) | ARC-val (%) | PPL ↓ | ARC-test (%) | OOD Avg (%) |",
            "| :--- | :---: | :---: | :---: | :---: | :---: |",
        ])
        b_test = (summary["baseline"].get("arc_test") or {}).get("accuracy", "—")
        b_ood = (summary["baseline"].get("ood") or {}).get("OOD_Avg", "—")
        lines.append(f"| **Baseline** | 0.0 | {base_val['accuracy']:.2f}% | {summary['baseline']['ppl']} | {b_test} | {b_ood} |")

        a_test = (summary.get("best_asws_test") or {}).get("accuracy", "—")
        a_ood = (summary.get("best_asws_ood") or {}).get("OOD_Avg", "—")
        lines.append(
            f"| **ASWS (Ours)** | **{summary['timings']['asws_total_s']}** | **{summary['best_asws']['accuracy']:.2f}%** | {summary['best_asws']['prompt_ppl']} | {a_test} | {a_ood} |"
        )

        l_test = (lora.get("arc_test") or {}).get("accuracy", "—")
        l_ood = (lora.get("ood") or {}).get("OOD_Avg", "—")
        lines.append(
            f"| **LoRA (1-ep)** | {lora['train_stats']['elapsed_s']} | {lora['arc_val']['accuracy']:.2f}% | {lora['ppl']} | {l_test} | {l_ood} |"
        )

    if summary.get("best_asws_ood") is not None:
        lines.extend([
            "",
            "## 3. OOD Generalization Breakdown",
            "",
            "| Method | OpenBookQA | HellaSwag | MMLU-57 | OOD Avg |",
            "| :--- | :---: | :---: | :---: | :---: |",
        ])
        for label, key in [("Baseline", "baseline"), ("ASWS (Ours)", "best_asws"), ("Raw 1-Shot Grad", "raw_grad"), ("LoRA (1-ep)", "lora")]:
            ood_blk = (summary.get(key) or {}).get("ood") if key in ("baseline", "lora", "raw_grad") else summary.get(f"{key}_ood")
            if not ood_blk:
                continue
            lines.append(
                f"| **{label}** | {ood_blk['OpenBookQA']['accuracy']:.2f}% | {ood_blk['HellaSwag']['accuracy']:.2f}% | {ood_blk['MMLU-57']['accuracy']:.2f}% | **{ood_blk['OOD_Avg']:.2f}%** |"
            )

    out_md.parent.mkdir(parents=True, exist_ok=True)
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description="Universal ASWS paper experiment runner.")
    parser.add_argument("--model", type=str, required=True)
    parser.add_argument("--n_train", type=int, default=250)
    parser.add_argument("--val_limit", type=int, default=200)
    parser.add_argument("--rank", type=int, default=8)
    parser.add_argument("--ridge", type=float, default=0.2)
    parser.add_argument("--alphas", type=str, default="0.003,0.005,0.008,-0.005")
    parser.add_argument("--eval_test", action="store_true")
    parser.add_argument("--test_limit", type=int, default=0)
    parser.add_argument("--eval_ood", action="store_true")
    parser.add_argument("--obqa_n", type=int, default=500)
    parser.add_argument("--hs_n", type=int, default=300)
    parser.add_argument("--mmlu_n", type=int, default=300)
    parser.add_argument("--compare_lora", action="store_true")
    parser.add_argument("--lora_lr", type=float, default=1e-4)
    parser.add_argument("--lora_epochs", type=int, default=1)
    parser.add_argument("--hybrid_ablation", action="store_true")
    parser.add_argument("--target_group", type=str, default="")
    parser.add_argument("--fast_svd", action="store_true")
    parser.add_argument("--subset_seed", type=int, default=-1)
    parser.add_argument("--lora_seed", type=int, default=42)
    parser.add_argument("--random_control", action="store_true")
    parser.add_argument("--max_base_ppl", type=float, default=150.0)
    parser.add_argument("--out_tag", type=str, default="")
    parser.add_argument("--save_best_dir", type=str, default="")
    parser.add_argument("--out_dir", type=str, default="results/paper_runs")
    args = parser.parse_args()

    alphas = [float(x.strip()) for x in args.alphas.split(",") if x.strip()]

    model, tokenizer, _ = load_model_universal(args.model)
    model.eval()
    base_vram_mb = 0.0
    if torch.cuda.is_available():
        torch.cuda.synchronize()
        base_vram_mb = round(torch.cuda.memory_allocated() / (1024.0 ** 2), 1)

    arch = discover_hybrid_targets(model)
    comp_counts = {k: len(v) for k, v in arch["components"].items()}
    print(f"Discovered {arch['n_layers']} layers at '{arch['layers_path']}' (is_hybrid={arch['is_hybrid']}), components={comp_counts}")
    print(f"Available ablation groups: {list(arch['ablation_groups'].keys())}")

    # 1. Baseline
    print("\n=== 1. BASELINE EVALUATION ===")
    base_val = eval_arc(model, tokenizer, split="validation", limit=args.val_limit)
    base_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
    print(f"[BASELINE] ARC-val={base_val['accuracy']:.2f}% | PPL={base_ppl}")
    if args.max_base_ppl > 0 and base_ppl > args.max_base_ppl:
        raise RuntimeError(f"Baseline PPL sanity check failed: {base_ppl} > {args.max_base_ppl}")
    base_test = eval_arc(model, tokenizer, split="test", limit=args.test_limit) if args.eval_test else None
    base_ood = eval_ood_suite(model, tokenizer, args.obqa_n, args.hs_n, args.mmlu_n) if args.eval_ood else None

    # 2. Decide which ablation groups to sweep & collect stats once across their union
    if args.target_group:
        if args.target_group not in arch["ablation_groups"]:
            raise ValueError(f"--target_group '{args.target_group}' not in {list(arch['ablation_groups'].keys())}")
        sweep_groups = [args.target_group]
    elif args.hybrid_ablation:
        sweep_groups = list(arch["ablation_groups"].keys())
    else:
        default_g = "mlp_all" if "mlp_all" in arch["ablation_groups"] else next(iter(arch["ablation_groups"].keys()))
        sweep_groups = [default_g]

    union_specs: List[Tuple[str, int]] = []
    for g in sweep_groups:
        union_specs.extend(arch["ablation_groups"][g])

    if torch.cuda.is_available():
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()

    t0 = time.time()
    grads, in_cov = collect_asws_stats_universal(
        model, tokenizer, arch, union_specs, n_train=args.n_train, subset_seed=args.subset_seed
    )
    collect_s = round(time.time() - t0, 2)

    t1 = time.time()
    raw_deltas, asws_deltas = build_deltas_universal(
        grads, in_cov, rank=args.rank, ridge=args.ridge, fast_svd=args.fast_svd
    )
    svd_s = round(time.time() - t1, 2)
    asws_total_s = round(collect_s + svd_s, 2)

    asws_peak_vram_mb = 0.0
    asws_delta_vram_mb = 0.0
    if torch.cuda.is_available():
        torch.cuda.synchronize()
        asws_peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024.0 ** 2), 1)
        asws_delta_vram_mb = round(asws_peak_vram_mb - base_vram_mb, 1)

    print(f"ASWS computation complete in {asws_total_s}s (collect={collect_s}s, svd={svd_s}s, peak_vram={asws_peak_vram_mb} MB).")

    # 3. Validation sweep
    print("\n=== 2. VALIDATION SWEEP ===")
    val_sweep: List[Dict[str, Any]] = []
    best_asws: Optional[Dict[str, Any]] = None

    for g_name in sweep_groups:
        t_specs = arch["ablation_groups"][g_name]
        for alpha in alphas:
            backups = apply_deltas_universal(arch, asws_deltas, t_specs, alpha=alpha)
            res = eval_arc(model, tokenizer, split="validation", limit=args.val_limit)
            ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
            restore_deltas_universal(arch, backups)

            diff = round(res["accuracy"] - base_val["accuracy"], 2)
            mc = paired_mcnemar(base_val["flags"], res["flags"])
            entry = {
                "method": "asws",
                "group": g_name,
                "alpha": alpha,
                "correct": res["correct"],
                "n": res["n"],
                "accuracy": res["accuracy"],
                "delta_acc": diff,
                "prompt_ppl": ppl,
                "mcnemar": mc,
            }
            val_sweep.append(entry)
            is_better = (
                best_asws is None
                or entry["accuracy"] > best_asws["accuracy"]
                or (entry["accuracy"] == best_asws["accuracy"] and entry["prompt_ppl"] < best_asws["prompt_ppl"])
            )
            tag = " <== NEW BEST" if (alpha > 0 and is_better) else ""
            print(f"[ASWS | {g_name:22s} | a={alpha:+.3f}] {res['accuracy']:.2f}% ({diff:+.2f}%) | PPL={ppl} | p={mc['p_value']}{tag}")
            if alpha > 0 and is_better:
                best_asws = entry

    if best_asws is None:
        best_asws = val_sweep[0]

    # Raw 1-shot gradient comparison at winning group & positive alpha
    win_group = best_asws["group"]
    win_alpha = abs(best_asws["alpha"]) if best_asws["alpha"] != 0 else 0.005
    win_specs = arch["ablation_groups"][win_group]

    backups = apply_deltas_universal(arch, raw_deltas, win_specs, alpha=win_alpha)
    raw_val = eval_arc(model, tokenizer, split="validation", limit=args.val_limit)
    raw_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
    raw_val_mc = paired_mcnemar(base_val["flags"], raw_val["flags"])
    raw_val_entry = {
        "method": "raw_grad",
        "group": win_group,
        "alpha": win_alpha,
        "correct": raw_val["correct"],
        "n": raw_val["n"],
        "accuracy": raw_val["accuracy"],
        "delta_acc": round(raw_val["accuracy"] - base_val["accuracy"], 2),
        "prompt_ppl": raw_ppl,
        "mcnemar": raw_val_mc,
    }
    val_sweep.append(raw_val_entry)
    print(f"[RAW  | {win_group:22s} | a={win_alpha:+.3f}] {raw_val['accuracy']:.2f}% ({raw_val_entry['delta_acc']:+.2f}%) | PPL={raw_ppl} | p={raw_val_mc['p_value']}")

    raw_grad_test = None
    raw_grad_ood = None
    if args.eval_test and base_test is not None:
        raw_grad_test = eval_arc(model, tokenizer, split="test", limit=args.test_limit)
        raw_grad_test["delta_acc"] = round(raw_grad_test["accuracy"] - base_test["accuracy"], 2)
        raw_grad_test["mcnemar"] = paired_mcnemar(base_test["flags"], raw_grad_test["flags"])
    if args.eval_ood and base_ood is not None:
        raw_grad_ood = eval_ood_suite(model, tokenizer, args.obqa_n, args.hs_n, args.mmlu_n, base_ood=base_ood)
    restore_deltas_universal(arch, backups)

    # 4. Evaluate Best ASWS on Test & OOD (and optionally save permanently)
    best_asws_test = None
    best_asws_ood = None
    if args.eval_test or args.eval_ood or args.save_best_dir:
        print(f"\n=== 3. BEST ASWS FULL VERIFICATION ({win_group}, alpha={best_asws['alpha']:+.3f}) ===")
        backups = apply_deltas_universal(arch, asws_deltas, win_specs, alpha=best_asws["alpha"])
        if args.eval_test and base_test is not None:
            best_asws_test = eval_arc(model, tokenizer, split="test", limit=args.test_limit)
            best_asws_test["delta_acc"] = round(best_asws_test["accuracy"] - base_test["accuracy"], 2)
            best_asws_test["mcnemar"] = paired_mcnemar(base_test["flags"], best_asws_test["flags"])
            print(f"[ASWS TEST] {best_asws_test['accuracy']:.2f}% ({best_asws_test['delta_acc']:+.2f}%) | p={best_asws_test['mcnemar']['p_value']}")
        if args.eval_ood and base_ood is not None:
            best_asws_ood = eval_ood_suite(model, tokenizer, args.obqa_n, args.hs_n, args.mmlu_n, base_ood=base_ood)
            print(f"[ASWS OOD ] Avg={best_asws_ood['OOD_Avg']:.2f}% ({best_asws_ood['OOD_Avg_delta']:+.2f}%)")
        if args.save_best_dir:
            save_path = Path(args.save_best_dir)
            save_path.mkdir(parents=True, exist_ok=True)
            model.save_pretrained(save_path)
            tokenizer.save_pretrained(save_path)
            print(f"Saved edited ASWS weights to {save_path}")
        restore_deltas_universal(arch, backups)

    # 4b. Norm-matched random rank-k control on winning group
    random_control_block = None
    if args.random_control:
        print(f"\n=== 3b. RANDOM RANK-{args.rank} CONTROL ({win_group}, alpha={win_alpha:+.3f}) ===")
        rand_deltas = build_random_rank_k_deltas(arch, win_specs, rank=args.rank, seed=12345)
        backups = apply_deltas_universal(arch, rand_deltas, win_specs, alpha=win_alpha)
        rand_val = eval_arc(model, tokenizer, split="validation", limit=args.val_limit)
        rand_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
        rand_val_entry = {
            "method": "random_rank_k",
            "group": win_group,
            "alpha": win_alpha,
            "correct": rand_val["correct"],
            "n": rand_val["n"],
            "accuracy": rand_val["accuracy"],
            "delta_acc": round(rand_val["accuracy"] - base_val["accuracy"], 2),
            "prompt_ppl": rand_ppl,
            "mcnemar": paired_mcnemar(base_val["flags"], rand_val["flags"]),
        }
        rand_test = None
        if args.eval_test and base_test is not None:
            rand_test = eval_arc(model, tokenizer, split="test", limit=args.test_limit)
            rand_test["delta_acc"] = round(rand_test["accuracy"] - base_test["accuracy"], 2)
            rand_test["mcnemar"] = paired_mcnemar(base_test["flags"], rand_test["flags"])
        rand_ood = None
        if args.eval_ood and base_ood is not None:
            rand_ood = eval_ood_suite(model, tokenizer, args.obqa_n, args.hs_n, args.mmlu_n, base_ood=base_ood)
        restore_deltas_universal(arch, backups)
        random_control_block = {"val": rand_val_entry, "test": rand_test, "ood": rand_ood}
        print(f"[RAND CONTROL] ARC-val={rand_val['accuracy']:.2f}% ({rand_val_entry['delta_acc']:+.2f}%) | PPL={rand_ppl}")

    # 5. Fair 1-Epoch LoRA Comparison
    lora_block = None
    if args.compare_lora:
        print(f"\n=== 4. FAIR 1-EPOCH LORA BASELINE ({win_group}, rank={args.rank}) ===")
        restore_list, train_stats = train_pairwise_lora(
            model,
            tokenizer,
            target_specs=win_specs,
            n_train=args.n_train,
            rank=args.rank,
            lora_alpha=float(args.rank * 2),
            lr=args.lora_lr,
            epochs=args.lora_epochs,
            subset_seed=args.subset_seed,
            lora_seed=args.lora_seed,
        )
        lora_val = eval_arc(model, tokenizer, split="validation", limit=args.val_limit)
        lora_val["delta_acc"] = round(lora_val["accuracy"] - base_val["accuracy"], 2)
        lora_val["mcnemar"] = paired_mcnemar(base_val["flags"], lora_val["flags"])
        lora_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
        lora_test = None
        if args.eval_test and base_test is not None:
            lora_test = eval_arc(model, tokenizer, split="test", limit=args.test_limit)
            lora_test["delta_acc"] = round(lora_test["accuracy"] - base_test["accuracy"], 2)
            lora_test["mcnemar"] = paired_mcnemar(base_test["flags"], lora_test["flags"])
        lora_ood = None
        if args.eval_ood and base_ood is not None:
            lora_ood = eval_ood_suite(model, tokenizer, args.obqa_n, args.hs_n, args.mmlu_n, base_ood=base_ood)
        remove_lora(restore_list)

        lora_block = {
            "group": win_group,
            "train_stats": train_stats,
            "arc_val": lora_val,
            "ppl": lora_ppl,
            "arc_test": lora_test,
            "ood": lora_ood,
        }
        print(f"[LoRA] train={train_stats['elapsed_s']}s | ARC-val={lora_val['accuracy']:.2f}% ({lora_val['delta_acc']:+.2f}%) | PPL={lora_ppl}")

    summary = {
        "model": args.model,
        "arch": {
            "layers_path": arch["layers_path"],
            "n_layers": arch["n_layers"],
            "is_hybrid": arch["is_hybrid"],
            "component_counts": comp_counts,
        },
        "config": vars(args),
        "timings": {
            "collect_s": collect_s,
            "svd_s": svd_s,
            "asws_total_s": asws_total_s,
        },
        "memory": {
            "base_vram_mb": base_vram_mb,
            "asws_peak_vram_mb": asws_peak_vram_mb,
            "asws_delta_vram_mb": asws_delta_vram_mb,
            "lora_peak_vram_mb": lora_block["train_stats"]["peak_vram_mb"] if lora_block else None,
            "lora_delta_vram_mb": lora_block["train_stats"]["delta_vram_mb"] if lora_block else None,
        },
        "baseline": {
            "arc_val": base_val,
            "ppl": base_ppl,
            "arc_test": base_test,
            "ood": base_ood,
        },
        "val_sweep": val_sweep,
        "best_asws": best_asws,
        "best_asws_test": best_asws_test,
        "best_asws_ood": best_asws_ood,
        "raw_grad": {
            "val": raw_val_entry,
            "test": raw_grad_test,
            "ood": raw_grad_ood,
        },
        "random_control": random_control_block,
        "lora": lora_block,
    }

    slug = slugify(args.model)
    tag_part = f"_{slugify(args.out_tag)}" if args.out_tag else ""
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_json = out_dir / f"{slug}{tag_part}_paper_results.json"
    out_md = out_dir / f"{slug}{tag_part}_summary.md"

    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(strip_flags(summary), f, indent=2, ensure_ascii=False)
    write_summary_markdown(summary, out_md)
    print(f"\nSaved paper results JSON to {out_json}")
    print(f"Saved paper summary Markdown to {out_md}")


if __name__ == "__main__":
    main()
