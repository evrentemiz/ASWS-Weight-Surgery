"""
Experiment 6: On-Policy Contrastive GSM8K ASWS (Open-Ended Reasoning Surgery)

Fixes the non-contrastive SFT premature-stopping bug discovered in Experiment 5:
  1. Runs Qwen3-0.6B on GSM8K train (80 problems) to collect its OWN wrong solutions (y-).
  2. Pairs each on-policy mistake y- with the gold step-by-step solution y+ (NO EOS token).
  3. Computes 1-pass pairwise contrastive margin sensitivity:
       G_l = (1/N) sum_i grad_{W_l} [ log_sigmoid( mean_logP(y_i+ | q_i) - mean_logP(y_i- | q_i) ) ]
  4. Applies Covariance-Whitened Top-k SVD (ASWS) to mlp.down_proj.
  5. Evaluates on unseen GSM8K test (40 problems), ARC-val (100), and Prompt PPL,
     including a negative-sign (-alpha) causal sanity check.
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
from asws_experiment import (
    get_target_module,
    build_asws_deltas,
    apply_deltas,
    restore_weights,
    measure_prompt_ppl,
)
from open_ended_eval import extract_last_number, generate_chat, eval_gsm8k_chat


def format_gsm8k_prefix(tokenizer, question: str) -> str:
    msgs = [{"role": "user", "content": f"Solve this math problem step by step and end with 'Final Answer: <number>'.\n\n{question}"}]
    try:
        return tokenizer.apply_chat_template(
            msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False
        )
    except TypeError:
        return tokenizer.apply_chat_template(
            msgs, tokenize=False, add_generation_prompt=True
        )


def mean_solution_logprob(model, tokenizer, prefix: str, solution: str, max_len: int = 512):
    """Differentiable length-normalized log-prob of solution tokens ONLY (no EOS token)."""
    p_ids = tokenizer(prefix, add_special_tokens=False, return_tensors="pt")["input_ids"]
    f_ids = tokenizer(prefix + solution, add_special_tokens=False, return_tensors="pt")["input_ids"]
    if f_ids.shape[1] > max_len:
        f_ids = f_ids[:, :max_len]
    p_len = p_ids.shape[1]
    if f_ids.shape[1] <= p_len + 2:
        return None
    input_ids = f_ids.to(model.device)
    logits = model(input_ids=input_ids).logits
    shift_logits = logits[:, p_len - 1 : -1, :]
    shift_labels = input_ids[:, p_len:]
    lps = F.log_softmax(shift_logits.float(), dim=-1).gather(-1, shift_labels.unsqueeze(-1)).squeeze(-1)
    return lps.mean()


def collect_onpolicy_gsm8k_pairs(model, tokenizer, n_scan: int = 80, max_new_tokens: int = 200):
    """Generate model solutions on GSM8K train and keep pairs where model made a mistake."""
    ds = load_dataset("openai/gsm8k", "main", split="train").select(range(n_scan))
    pairs = []
    t0 = time.time()
    for ex in tqdm(ds, desc="Scanning GSM8K train for on-policy mistakes"):
        q = ex["question"]
        gold_num = ex["answer"].split("####")[-1].strip().replace(",", "")
        gold_sol = ex["answer"].replace("####", "Final Answer:")
        prompt = f"Solve this math problem step by step and end with 'Final Answer: <number>'.\n\n{q}"
        gen = generate_chat(model, tokenizer, prompt, max_new_tokens=max_new_tokens, enable_thinking=False)
        pred = extract_last_number(gen)
        is_ok = False
        if pred is not None:
            try:
                is_ok = abs(float(pred) - float(gold_num)) < 1e-4
            except ValueError:
                is_ok = pred == gold_num
        if not is_ok and len(gen) > 15:
            pairs.append({
                "question": q,
                "gold_sol": gold_sol,
                "wrong_sol": gen,
            })
    print(f"Found {len(pairs)}/{n_scan} on-policy mistake pairs in {time.time() - t0:.1f}s.")
    return pairs


def collect_contrastive_gsm8k_stats(model, tokenizer, pairs, layer_indices, module_type: str = "mlp.down_proj"):
    for p in model.parameters():
        p.requires_grad_(False)
    for l in layer_indices:
        get_target_module(model, l, module_type).weight.requires_grad_(True)

    d_in = get_target_module(model, layer_indices[0], module_type).in_features
    d_out = get_target_module(model, layer_indices[0], module_type).out_features

    grads = {l: torch.zeros((d_out, d_in), dtype=torch.float32) for l in layer_indices}
    in_cov = {l: torch.zeros((d_in, d_in), dtype=torch.float32) for l in layer_indices}

    act_cache = {}
    hooks = []

    def make_hook(l_idx):
        def hook_fn(mod, inp, out):
            act_cache[l_idx] = inp[0].detach().float().mean(dim=(0, 1)).cpu()
        return hook_fn

    for l in layer_indices:
        hooks.append(get_target_module(model, l, module_type).register_forward_hook(make_hook(l)))

    count = 0
    try:
        for pair in tqdm(pairs, desc="Contrastive GSM8K 1-pass sensitivity"):
            prefix = format_gsm8k_prefix(tokenizer, pair["question"])
            model.zero_grad(set_to_none=True)

            lp_pos = mean_solution_logprob(model, tokenizer, prefix, pair["gold_sol"])
            if lp_pos is None:
                continue
            x_pos = {l: act_cache[l] for l in layer_indices}

            lp_neg = mean_solution_logprob(model, tokenizer, prefix, pair["wrong_sol"])
            if lp_neg is None:
                continue
            x_neg = {l: act_cache[l] for l in layer_indices}

            # Contrastive margin objective (NO EOS bias!)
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

    print(f"Collected contrastive GSM8K stats from {count} on-policy mistake pairs.")
    return grads, in_cov


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=str, required=True)
    parser.add_argument("--n_scan", type=int, default=80)
    parser.add_argument("--gsm_test", type=int, default=40)
    parser.add_argument("--arc_val", type=int, default=100)
    parser.add_argument("--rank", type=int, default=8)
    parser.add_argument("--ridge", type=float, default=0.3)
    parser.add_argument("--out", type=str, default="results/contrastive_gsm8k_asws_qwen3_0.6b.json")
    args = parser.parse_args()

    model, tokenizer, _ = load_model_and_tokenizer(args.model)
    model.eval()
    n_layers = len(model.model.layers)
    all_layers = list(range(n_layers))

    # 1. Baseline
    print("=== 1. BASELINE ===")
    base_gsm = eval_gsm8k_chat(model, tokenizer, limit=args.gsm_test)
    base_arc = eval_arc_challenge(model, tokenizer, split="validation", limit=args.arc_val)
    base_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
    print(f"[BASELINE] GSM8K={base_gsm['correct']}/{base_gsm['n']} ({base_gsm['accuracy']}%, {base_gsm['elapsed_s']}s) | ARC-100={base_arc['accuracy']}% | PPL={base_ppl}")

    # 2. Collect on-policy mistakes on GSM8K train
    pairs = collect_onpolicy_gsm8k_pairs(model, tokenizer, n_scan=args.n_scan)
    grads, in_cov = collect_contrastive_gsm8k_stats(model, tokenizer, pairs, all_layers, "mlp.down_proj")
    _, asws_deltas = build_asws_deltas(grads, in_cov, rank=args.rank, ridge=args.ridge)

    # 3. Sweep alphas (including negative sanity check)
    alphas = [0.002, 0.004, 0.007, -0.004]
    sweep = []
    for alpha in alphas:
        print(f"\n=== Contrastive GSM8K ASWS (alpha={alpha:+.3f}) ===")
        backups = apply_deltas(model, asws_deltas, all_layers, "mlp.down_proj", alpha=alpha)
        r_gsm = eval_gsm8k_chat(model, tokenizer, limit=args.gsm_test)
        r_arc = eval_arc_challenge(model, tokenizer, split="validation", limit=args.arc_val)
        r_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
        restore_weights(model, backups, "mlp.down_proj")

        entry = {
            "alpha": alpha,
            "gsm8k_correct": r_gsm["correct"],
            "gsm8k_n": r_gsm["n"],
            "gsm8k_acc": r_gsm["accuracy"],
            "gsm8k_delta": round(r_gsm["accuracy"] - base_gsm["accuracy"], 2),
            "gsm8k_time_s": r_gsm["elapsed_s"],
            "arc_100": r_arc["accuracy"],
            "ppl": r_ppl,
        }
        sweep.append(entry)
        print(
            f"[alpha={alpha:+.3f}] GSM8K={r_gsm['correct']}/{r_gsm['n']} ({r_gsm['accuracy']}%, {entry['gsm8k_delta']:+.2f}%, {r_gsm['elapsed_s']}s) "
            f"| ARC-100={r_arc['accuracy']}% | PPL={r_ppl}"
        )

    summary = {
        "model": args.model,
        "n_scan": args.n_scan,
        "n_mistake_pairs": len(pairs),
        "rank": args.rank,
        "ridge": args.ridge,
        "baseline": {
            "gsm8k_correct": base_gsm["correct"],
            "gsm8k_n": base_gsm["n"],
            "gsm8k_acc": base_gsm["accuracy"],
            "gsm8k_time_s": base_gsm["elapsed_s"],
            "arc_100": base_arc["accuracy"],
            "ppl": base_ppl,
        },
        "sweep": sweep,
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(f"\nSaved Contrastive GSM8K ASWS results to {out_path}")


if __name__ == "__main__":
    main()
