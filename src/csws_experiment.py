"""
Experiment 1: Contrastive Spectral Weight Surgery (CSWS)
Forward-only, closed-form, permanent weight editing without backpropagation.

Original model files on disk are NEVER modified; all edits are applied in-memory
and restored cleanly between experimental configurations.
"""
import argparse
import json
import time
from pathlib import Path

import torch
import torch.nn.functional as F
from datasets import load_dataset
from tqdm import tqdm

from inspect_model import load_model_and_tokenizer
from eval_benchmark import eval_arc_challenge


def get_target_module(model, layer_idx: int, module_type: str):
    layer = model.model.layers[layer_idx]
    if module_type == "mlp.down_proj":
        return layer.mlp.down_proj
    elif module_type == "self_attn.o_proj":
        return layer.self_attn.o_proj
    else:
        raise ValueError(f"Unknown module_type: {module_type}")


def collect_contrastive_stats(
    model,
    tokenizer,
    layer_indices: list,
    module_type: str,
    n_train: int = 200,
    use_hard_negative: bool = True,
):
    """
    Forward-only collection of (x+, y+) and (x-, y-) mean-pooled over choice tokens
    on ARC-Challenge train split. Zero backpropagation, zero data leakage.
    """
    ds = load_dataset("allenai/ai2_arc", "ARC-Challenge", split="train")
    ds = ds.select(range(min(n_train, len(ds))))

    # Accumulate in float32 on CPU to keep VRAM tiny and precision high
    d_in = get_target_module(model, layer_indices[0], module_type).in_features
    d_out = get_target_module(model, layer_indices[0], module_type).out_features

    cross_cov = {l: torch.zeros((d_out, d_in), dtype=torch.float32) for l in layer_indices}
    in_cov = {l: torch.zeros((d_in, d_in), dtype=torch.float32) for l in layer_indices}
    count = 0

    # Register forward hooks
    cache = {}
    hooks = []

    def make_hook(l_idx):
        def hook_fn(mod, inp, out):
            # inp[0]: [1, seq, d_in], out: [1, seq, d_out]
            cache[l_idx] = (inp[0].detach(), out.detach())
        return hook_fn

    for l in layer_indices:
        mod = get_target_module(model, l, module_type)
        hooks.append(mod.register_forward_hook(make_hook(l)))

    def forward_choice(prompt: str, choice_text: str):
        prompt_ids = tokenizer(prompt, add_special_tokens=True, return_tensors="pt")["input_ids"]
        full_ids = tokenizer(prompt + " " + choice_text, add_special_tokens=True, return_tensors="pt")["input_ids"]
        p_len = prompt_ids.shape[1]
        if full_ids.shape[1] <= p_len:
            return None, -1e9
        input_ids = full_ids.to(model.device)
        cache.clear()
        with torch.no_grad():
            logits = model(input_ids=input_ids).logits
        shift_logits = logits[:, p_len - 1 : -1, :]
        shift_labels = input_ids[:, p_len:]
        lp = F.log_softmax(shift_logits.float(), dim=-1).gather(-1, shift_labels.unsqueeze(-1)).squeeze(-1).mean().item()

        pooled = {}
        for l in layer_indices:
            x, y = cache[l]
            # Mean pool over the choice token positions
            x_c = x[0, p_len:, :].float().mean(dim=0).cpu()
            y_c = y[0, p_len:, :].float().mean(dim=0).cpu()
            pooled[l] = (x_c, y_c)
        return pooled, lp

    try:
        for ex in tqdm(ds, desc=f"Collecting CSWS stats ({module_type})"):
            q = ex["question"]
            labels = ex["choices"]["label"]
            texts = ex["choices"]["text"]
            gold = ex["answerKey"]
            if gold not in labels:
                continue
            prompt = f"Question: {q}\nAnswer:"

            gold_idx = labels.index(gold)
            pos_pooled, _ = forward_choice(prompt, texts[gold_idx])
            if pos_pooled is None:
                continue

            # Evaluate incorrect choices and pick hard negative (highest logprob wrong choice)
            neg_candidates = []
            for j, txt in enumerate(texts):
                if j == gold_idx:
                    continue
                neg_p, neg_lp = forward_choice(prompt, txt)
                if neg_p is not None:
                    neg_candidates.append((neg_lp, neg_p))
            if not neg_candidates:
                continue

            if use_hard_negative:
                neg_candidates.sort(key=lambda t: t[0], reverse=True)
                neg_pooled = neg_candidates[0][1]
            else:
                # Average all wrong choices
                neg_pooled = {}
                for l in layer_indices:
                    xs = torch.stack([c[1][l][0] for c in neg_candidates]).mean(dim=0)
                    ys = torch.stack([c[1][l][1] for c in neg_candidates]).mean(dim=0)
                    neg_pooled[l] = (xs, ys)

            for l in layer_indices:
                xp, yp = pos_pooled[l]
                xn, yn = neg_pooled[l]
                dx = xp - xn
                dy = yp - yn
                cross_cov[l] += torch.outer(dy, dx)
                in_cov[l] += 0.5 * (torch.outer(xp, xp) + torch.outer(xn, xn))
            count += 1
    finally:
        for h in hooks:
            h.remove()

    for l in layer_indices:
        cross_cov[l] /= max(count, 1)
        in_cov[l] /= max(count, 1)

    print(f"Collected contrastive statistics from {count} train examples.")
    return cross_cov, in_cov


def compute_csws_deltas(cross_cov, in_cov, rank: int = 8, ridge: float = 1e-1):
    """
    Compute top-k SVD denoised closed-form weight updates:
      M_l = cross_cov_l @ (in_cov_l + lambda * I)^-1
      dW_l = SVD_k(M_l)
    """
    deltas = {}
    for l, cc in cross_cov.items():
        cov = in_cov[l]
        d_in = cov.shape[0]
        # Scale ridge relative to average diagonal energy for scale invariance
        diag_scale = cov.diagonal().mean().item()
        lam = ridge * max(diag_scale, 1e-6)
        reg_cov = cov + lam * torch.eye(d_in, dtype=torch.float32)

        # Solve M @ reg_cov = cc  =>  reg_cov^T @ M^T = cc^T
        M_T = torch.linalg.solve(reg_cov, cc.T)
        M = M_T.T  # [d_out, d_in]

        # Spectral filtering: keep top-k singular components
        U, S, Vh = torch.linalg.svd(M, full_matrices=False)
        k = min(rank, S.shape[0])
        dW = (U[:, :k] * S[:k]) @ Vh[:k, :]
        deltas[l] = dW
    return deltas


def apply_deltas(model, deltas, layer_subset, module_type: str, alpha: float):
    """Apply scale-normalized weight deltas in-memory; return backups for exact restoration."""
    backups = {}
    with torch.no_grad():
        for l in layer_subset:
            mod = get_target_module(model, l, module_type)
            w = mod.weight
            backups[l] = w.detach().clone()
            dW = deltas[l].to(device=w.device, dtype=torch.float32)
            w_norm = w.float().norm().item()
            dw_norm = dW.norm().item()
            if dw_norm > 1e-12:
                scaled = (alpha * (w_norm / dw_norm)) * dW
                w.add_(scaled.to(w.dtype))
    return backups


def restore_weights(model, backups, module_type: str):
    with torch.no_grad():
        for l, orig in backups.items():
            mod = get_target_module(model, l, module_type)
            mod.weight.copy_(orig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=str, required=True)
    parser.add_argument("--module", type=str, default="mlp.down_proj", choices=["mlp.down_proj", "self_attn.o_proj"])
    parser.add_argument("--n_train", type=int, default=200)
    parser.add_argument("--val_limit", type=int, default=200)
    parser.add_argument("--rank", type=int, default=8)
    parser.add_argument("--ridge", type=float, default=0.5)
    parser.add_argument("--out", type=str, default="results/csws_exp1_qwen3_0.6b.json")
    args = parser.parse_args()

    model, tokenizer, _ = load_model_and_tokenizer(args.model)
    model.eval()
    n_layers = len(model.model.layers)
    all_layers = list(range(n_layers))

    print(f"Model loaded ({n_layers} layers). Target module: {args.module}")

    # 1. Collect forward-only contrastive stats on train split
    t0 = time.time()
    cross_cov, in_cov = collect_contrastive_stats(
        model, tokenizer, all_layers, args.module, n_train=args.n_train, use_hard_negative=True
    )
    collect_time = round(time.time() - t0, 2)

    # 2. Compute spectral closed-form deltas
    t1 = time.time()
    deltas = compute_csws_deltas(cross_cov, in_cov, rank=args.rank, ridge=args.ridge)
    svd_time = round(time.time() - t1, 2)
    print(f"Computed closed-form SVD deltas (rank={args.rank}, ridge={args.ridge}) in {svd_time}s.")

    # 3. Baseline validation
    base_res = eval_arc_challenge(model, tokenizer, split="validation", limit=args.val_limit)
    print(f"\n[BASELINE] {base_res['correct']}/{base_res['n']} = {base_res['accuracy']:.2f}%")

    # 4. Sweep layer groups & step sizes (alpha)
    layer_groups = {
        "early_0_8": list(range(0, 9)),
        "mid_9_18": list(range(9, 19)),
        "late_19_27": list(range(19, n_layers)),
        "mid_late_14_27": list(range(14, n_layers)),
        "all_0_27": all_layers,
    }
    alphas = [0.005, 0.015, 0.03, -0.015]  # include negative sign sanity check!

    sweep_results = []
    best = {"accuracy": base_res["accuracy"], "config": "baseline"}

    for g_name, l_subset in layer_groups.items():
        for alpha in alphas:
            backups = apply_deltas(model, deltas, l_subset, args.module, alpha=alpha)
            res = eval_arc_challenge(model, tokenizer, split="validation", limit=args.val_limit)
            restore_weights(model, backups, args.module)

            diff = round(res["accuracy"] - base_res["accuracy"], 2)
            entry = {
                "group": g_name,
                "alpha": alpha,
                "correct": res["correct"],
                "n": res["n"],
                "accuracy": res["accuracy"],
                "delta_acc": diff,
            }
            sweep_results.append(entry)
            marker = " <== NEW BEST!" if res["accuracy"] > best["accuracy"] else ""
            print(f"[{g_name:15s} | alpha={alpha:+.3f}] {res['correct']}/{res['n']} = {res['accuracy']:.2f}% ({diff:+.2f}%){marker}")
            if res["accuracy"] > best["accuracy"]:
                best = {"accuracy": res["accuracy"], "config": entry}

    summary = {
        "model": args.model,
        "module": args.module,
        "n_train": args.n_train,
        "val_limit": args.val_limit,
        "rank": args.rank,
        "ridge": args.ridge,
        "collect_time_s": collect_time,
        "svd_time_s": svd_time,
        "baseline_accuracy": base_res["accuracy"],
        "best": best,
        "sweep": sweep_results,
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(f"\nSaved full experiment summary to {out_path}")


if __name__ == "__main__":
    main()
