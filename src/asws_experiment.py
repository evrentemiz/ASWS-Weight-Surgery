"""
Experiment 2: Asymmetric Spectral Whitened Weight Surgery (ASWS)
Single-pass closed-form natural-gradient spectral weight editing.

Compares:
  1. Original Baseline
  2. Raw 1-shot contrastive gradient (unwhitened, full-rank)
  3. ASWS (Ours): Covariance-whitened + Top-k SVD spectral denoising
     - Includes negative-sign (-alpha) causal sanity check
     - Includes prompt-NLL fluency check to ensure no language degradation
  4. Final verification on the completely unseen ARC-Challenge test split (1172 questions)

Original model files on disk are NEVER modified.
"""
import argparse
import json
import math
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


def choice_logprob_tensor(model, tokenizer, prompt: str, choice_text: str):
    """Differentiable length-normalized log-prob of choice_text given prompt."""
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


def measure_prompt_ppl(model, tokenizer, n_samples: int = 50):
    """Measure language-modeling perplexity on ARC validation question text (fluency check)."""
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
            total_nll += out.loss.item() * n_tok
            total_tokens += n_tok
    return round(math.exp(total_nll / max(total_tokens, 1)), 3)


def collect_asws_stats(model, tokenizer, layer_indices, module_type: str, n_train: int = 250):
    """
    Single-pass collection of:
      - G_l = (1/N) sum_i grad_{W_l} [ log P(c_i+ | q_i) - log P(c_i- | q_i) ]  (maximize margin!)
      - C_l = (1/N) sum_i x_{l,i} x_{l,i}^T  (input activation covariance for whitening)
    """
    ds = load_dataset("allenai/ai2_arc", "ARC-Challenge", split="train")
    ds = ds.select(range(min(n_train, len(ds))))

    # Freeze all parameters except target modules
    for p in model.parameters():
        p.requires_grad_(False)
    for l in layer_indices:
        get_target_module(model, l, module_type).weight.requires_grad_(True)

    d_in = get_target_module(model, layer_indices[0], module_type).in_features
    d_out = get_target_module(model, layer_indices[0], module_type).out_features

    grads = {l: torch.zeros((d_out, d_in), dtype=torch.float32) for l in layer_indices}
    in_cov = {l: torch.zeros((d_in, d_in), dtype=torch.float32) for l in layer_indices}

    # Forward hook to capture inputs for covariance (detached)
    act_cache = {}
    hooks = []

    def make_hook(l_idx):
        def hook_fn(mod, inp, out):
            # Accumulate mean input activation over sequence
            act_cache[l_idx] = inp[0].detach().float().mean(dim=(0, 1)).cpu()
        return hook_fn

    for l in layer_indices:
        hooks.append(get_target_module(model, l, module_type).register_forward_hook(make_hook(l)))

    count = 0
    try:
        for ex in tqdm(ds, desc=f"ASWS 1-pass sensitivity ({module_type})"):
            q = ex["question"]
            labels = ex["choices"]["label"]
            texts = ex["choices"]["text"]
            gold = ex["answerKey"]
            if gold not in labels:
                continue
            prompt = f"Question: {q}\nAnswer:"
            gold_idx = labels.index(gold)

            # 1. Pick hard negative (no grad)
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

            # 2. Single differentiable pairwise margin pass: maximize log P(c+) - log P(c-)
            # Using logistic/DPO-like weighting: sigmoid(-(lp_pos - lp_neg)) focuses more on hard/wrong examples!
            model.zero_grad(set_to_none=True)
            lp_pos = choice_logprob_tensor(model, tokenizer, prompt, texts[gold_idx])
            if lp_pos is None:
                continue
            x_pos = {l: act_cache[l] for l in layer_indices}

            lp_neg = choice_logprob_tensor(model, tokenizer, prompt, texts[best_neg_idx])
            if lp_neg is None:
                continue
            x_neg = {l: act_cache[l] for l in layer_indices}

            # Margin objective to MAXIMIZE: log(sigmoid(lp_pos - lp_neg))
            # Ascent direction grad(log_sigmoid(margin)) = (1 - sigmoid(margin)) * grad(margin)
            obj = F.logsigmoid(lp_pos - lp_neg)
            obj.backward()

            for l in layer_indices:
                w = get_target_module(model, l, module_type).weight
                if w.grad is not None:
                    grads[l] += w.grad.detach().float().cpu()
                    w.grad = None
                in_cov[l] += 0.5 * (torch.outer(x_pos[l], x_pos[l]) + torch.outer(x_neg[l], x_neg[l]))
            count += 1
    finally:
        for h in hooks:
            h.remove()
        for p in model.parameters():
            p.requires_grad_(False)
        torch.cuda.empty_cache()

    for l in layer_indices:
        grads[l] /= max(count, 1)
        in_cov[l] /= max(count, 1)

    print(f"Collected 1-pass asymmetric contrastive sensitivity from {count} train examples.")
    return grads, in_cov


def build_asws_deltas(grads, in_cov, rank: int = 8, ridge: float = 0.2):
    """Build both raw-gradient deltas (baseline) and whitened top-k SVD deltas (ASWS)."""
    raw_deltas = {}
    asws_deltas = {}
    for l, G in grads.items():
        raw_deltas[l] = G.clone()
        cov = in_cov[l]
        d_in = cov.shape[0]
        diag_scale = cov.diagonal().mean().item()
        lam = ridge * max(diag_scale, 1e-6)
        reg_cov = cov + lam * torch.eye(d_in, dtype=torch.float32)

        # Natural-gradient whitened direction: M = G @ (C + lam*I)^-1
        M = torch.linalg.solve(reg_cov, G.T).T

        # Spectral denoising: top-k SVD
        U, S, Vh = torch.linalg.svd(M, full_matrices=False)
        k = min(rank, S.shape[0])
        asws_deltas[l] = (U[:, :k] * S[:k]) @ Vh[:k, :]
    return raw_deltas, asws_deltas


def apply_deltas(model, deltas, layer_subset, module_type: str, alpha: float):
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
                w.add_(((alpha * (w_norm / dw_norm)) * dW).to(w.dtype))
    return backups


def restore_weights(model, backups, module_type: str):
    with torch.no_grad():
        for l, orig in backups.items():
            get_target_module(model, l, module_type).weight.copy_(orig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=str, required=True)
    parser.add_argument("--module", type=str, default="mlp.down_proj", choices=["mlp.down_proj", "self_attn.o_proj"])
    parser.add_argument("--n_train", type=int, default=250)
    parser.add_argument("--val_limit", type=int, default=200)
    parser.add_argument("--rank", type=int, default=8)
    parser.add_argument("--ridge", type=float, default=0.2)
    parser.add_argument("--run_test", action="store_true", help="Evaluate best config on full unseen ARC-Challenge test (1172)")
    parser.add_argument("--out", type=str, default="results/asws_exp2_qwen3_0.6b.json")
    args = parser.parse_args()

    model, tokenizer, _ = load_model_and_tokenizer(args.model)
    model.eval()
    n_layers = len(model.model.layers)
    all_layers = list(range(n_layers))

    # 1. Baseline validation + fluency PPL
    base_val = eval_arc_challenge(model, tokenizer, split="validation", limit=args.val_limit)
    base_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
    print(f"\n[BASELINE VAL] {base_val['correct']}/{base_val['n']} = {base_val['accuracy']:.2f}% | Prompt PPL = {base_ppl}")

    # 2. Single-pass ASWS stats collection on train split
    t0 = time.time()
    grads, in_cov = collect_asws_stats(model, tokenizer, all_layers, args.module, n_train=args.n_train)
    collect_time = round(time.time() - t0, 2)

    t1 = time.time()
    raw_deltas, asws_deltas = build_asws_deltas(grads, in_cov, rank=args.rank, ridge=args.ridge)
    svd_time = round(time.time() - t1, 2)
    print(f"Computed raw & ASWS (rank={args.rank}, ridge={args.ridge}) deltas in {svd_time}s.")

    # 3. Validation sweep: ASWS vs Raw Gradient + Negative Sanity Check
    layer_groups = {
        "mid_9_18": list(range(9, 19)),
        "late_19_27": list(range(19, n_layers)),
        "all_0_27": all_layers,
    }
    alphas = [0.005, 0.015, 0.03, 0.05, -0.03]

    sweep = []
    best = {"accuracy": base_val["accuracy"], "config": None}

    for method_name, delta_dict in [("asws", asws_deltas), ("raw_grad", raw_deltas)]:
        for g_name, l_subset in layer_groups.items():
            for alpha in alphas:
                # Only run negative sanity check on ASWS to save time
                if method_name == "raw_grad" and alpha < 0:
                    continue
                backups = apply_deltas(model, delta_dict, l_subset, args.module, alpha=alpha)
                res = eval_arc_challenge(model, tokenizer, split="validation", limit=args.val_limit)
                ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
                restore_weights(model, backups, args.module)

                diff = round(res["accuracy"] - base_val["accuracy"], 2)
                entry = {
                    "method": method_name,
                    "group": g_name,
                    "alpha": alpha,
                    "correct": res["correct"],
                    "n": res["n"],
                    "accuracy": res["accuracy"],
                    "delta_acc": diff,
                    "prompt_ppl": ppl,
                }
                sweep.append(entry)
                tag = " <== NEW BEST!" if res["accuracy"] > best["accuracy"] else ""
                print(
                    f"[{method_name:8s} | {g_name:10s} | alpha={alpha:+.3f}] "
                    f"{res['correct']}/{res['n']} = {res['accuracy']:.2f}% ({diff:+.2f}%) | PPL={ppl}{tag}"
                )
                if res["accuracy"] > best["accuracy"]:
                    best = {"accuracy": res["accuracy"], "config": entry}

    # 4. Unseen Test Set Evaluation (all 1172 questions!) if requested and best > baseline
    test_comparison = None
    if args.run_test and best["config"] is not None:
        print("\n=== UNSEEN TEST SET VERIFICATION (ARC-Challenge test, 1172 questions) ===")
        base_test = eval_arc_challenge(model, tokenizer, split="test", limit=0)
        print(f"[TEST BASELINE] {base_test['correct']}/{base_test['n']} = {base_test['accuracy']:.2f}%")

        cfg = best["config"]
        chosen_deltas = asws_deltas if cfg["method"] == "asws" else raw_deltas
        chosen_layers = layer_groups[cfg["group"]]
        backups = apply_deltas(model, chosen_deltas, chosen_layers, args.module, alpha=cfg["alpha"])
        edit_test = eval_arc_challenge(model, tokenizer, split="test", limit=0)
        edit_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
        restore_weights(model, backups, args.module)

        test_diff = round(edit_test["accuracy"] - base_test["accuracy"], 2)
        print(
            f"[TEST EDITED  ] {edit_test['correct']}/{edit_test['n']} = {edit_test['accuracy']:.2f}% "
            f"({test_diff:+.2f}%) | PPL={edit_ppl} (base={base_ppl})"
        )
        test_comparison = {
            "config": cfg,
            "baseline_test": {"correct": base_test["correct"], "n": base_test["n"], "accuracy": base_test["accuracy"], "ppl": base_ppl},
            "edited_test": {"correct": edit_test["correct"], "n": edit_test["n"], "accuracy": edit_test["accuracy"], "ppl": edit_ppl},
            "delta_test_acc": test_diff,
        }

    summary = {
        "model": args.model,
        "module": args.module,
        "n_train": args.n_train,
        "val_limit": args.val_limit,
        "rank": args.rank,
        "ridge": args.ridge,
        "collect_time_s": collect_time,
        "svd_time_s": svd_time,
        "baseline_val": {"accuracy": base_val["accuracy"], "correct": base_val["correct"], "n": base_val["n"], "ppl": base_ppl},
        "best_val": best,
        "test_comparison": test_comparison,
        "sweep": sweep,
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(f"\nSaved full Experiment 2 summary to {out_path}")


if __name__ == "__main__":
    main()
