"""
Experiment 5: ASWS v2 — Multi-Task Anchor-Whitened Spectral Weight Surgery
Combines:
  1. Discriminative reasoning sensitivity G_arc (from ARC-Challenge train)
  2. Generative step-by-step math sensitivity G_gsm (from GSM8K train)
  3. General-Anchor Covariance Whitening C_anchor (diverse question/text anchor to prevent forgetting)
  4. Joint MLP (down_proj) + Attention (o_proj) top-k SVD spectral surgery

Evaluates on:
  - ARC-Challenge validation (200)
  - GSM8K test (50, open-ended greedy generation)
  - 10 Custom contamination-free questions (EN + TR)

Original model files on disk are NEVER modified.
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
    collect_asws_stats,
    measure_prompt_ppl,
    restore_weights,
)
from open_ended_eval import eval_gsm8k_chat, eval_custom_questions, write_markdown_report


def collect_gsm8k_generative_sensitivity(model, tokenizer, layer_indices, module_types, n_train: int = 120):
    """
    Single-pass generative reasoning sensitivity on GSM8K train:
      G_gsm = (1/N) sum_i grad_W [ mean_token_logP(gold_solution | question) ]
    Also accumulates general anchor covariance C_anchor on prompt + solution inputs.
    """
    ds = load_dataset("openai/gsm8k", "main", split="train").select(range(n_train))

    for p in model.parameters():
        p.requires_grad_(False)
    for mt in module_types:
        for l in layer_indices:
            get_target_module(model, l, mt).weight.requires_grad_(True)

    grads = {}
    in_cov = {}
    for mt in module_types:
        d_in = get_target_module(model, layer_indices[0], mt).in_features
        d_out = get_target_module(model, layer_indices[0], mt).out_features
        grads[mt] = {l: torch.zeros((d_out, d_in), dtype=torch.float32) for l in layer_indices}
        in_cov[mt] = {l: torch.zeros((d_in, d_in), dtype=torch.float32) for l in layer_indices}

    act_cache = {}
    hooks = []

    def make_hook(mt, l_idx):
        def hook_fn(mod, inp, out):
            act_cache[(mt, l_idx)] = inp[0].detach().float().mean(dim=(0, 1)).cpu()
        return hook_fn

    for mt in module_types:
        for l in layer_indices:
            hooks.append(get_target_module(model, l, mt).register_forward_hook(make_hook(mt, l)))

    count = 0
    try:
        for ex in tqdm(ds, desc="ASWS v2 GSM8K 1-pass sensitivity"):
            q = ex["question"]
            ans = ex["answer"].replace("####", "Final Answer:")
            prompt_msgs = [{"role": "user", "content": f"Solve this math problem step by step and end with 'Final Answer: <number>'.\n\n{q}"}]
            try:
                prefix = tokenizer.apply_chat_template(
                    prompt_msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False
                )
            except TypeError:
                prefix = tokenizer.apply_chat_template(
                    prompt_msgs, tokenize=False, add_generation_prompt=True
                )

            prefix_ids = tokenizer(prefix, add_special_tokens=False, return_tensors="pt")["input_ids"]
            full_ids = tokenizer(prefix + ans + tokenizer.eos_token, add_special_tokens=False, return_tensors="pt")["input_ids"]
            p_len = prefix_ids.shape[1]
            if full_ids.shape[1] <= p_len + 2 or full_ids.shape[1] > 512:
                continue

            input_ids = full_ids.to(model.device)
            model.zero_grad(set_to_none=True)
            logits = model(input_ids=input_ids).logits
            shift_logits = logits[:, p_len - 1 : -1, :]
            shift_labels = input_ids[:, p_len:]

            # Maximize mean log-prob of gold reasoning tokens (negative CE loss)
            loss = F.cross_entropy(
                shift_logits.reshape(-1, shift_logits.size(-1)).float(),
                shift_labels.reshape(-1),
            )
            (-loss).backward()

            for mt in module_types:
                for l in layer_indices:
                    w = get_target_module(model, l, mt).weight
                    if w.grad is not None:
                        grads[mt][l] += w.grad.detach().float().cpu()
                        w.grad = None
                    x = act_cache[(mt, l)]
                    in_cov[mt][l] += torch.outer(x, x)
            count += 1
    finally:
        for h in hooks:
            h.remove()
        for p in model.parameters():
            p.requires_grad_(False)
        torch.cuda.empty_cache()

    for mt in module_types:
        for l in layer_indices:
            grads[mt][l] /= max(count, 1)
            in_cov[mt][l] /= max(count, 1)

    print(f"Collected GSM8K 1-pass generative sensitivity from {count} train examples.")
    return grads, in_cov


def build_multitask_asws_v2_deltas(
    g_arc, c_arc, g_gsm, c_gsm,
    w_arc: float = 0.5,
    w_gsm: float = 0.5,
    rank: int = 12,
    ridge: float = 0.25,
):
    """
    Compute Frobenius-balanced multi-task anchor-whitened spectral deltas:
      G_mix = w_arc * (G_arc / ||G_arc||) + w_gsm * (G_gsm / ||G_gsm||)
      C_anchor = 0.5 * C_arc + 0.5 * C_gsm
      dW = SVD_k( G_mix @ (C_anchor + lambda * I)^-1 )
    """
    deltas = {}
    for l in g_arc.keys():
        ga = g_arc[l]
        gg = g_gsm[l]
        ga_n = ga / max(ga.norm().item(), 1e-8)
        gg_n = gg / max(gg.norm().item(), 1e-8)
        G_mix = w_arc * ga_n + w_gsm * gg_n

        # Dual-domain anchor covariance (protects both QA and open-ended generative subspaces)
        ca = c_arc[l] / max(c_arc[l].diagonal().mean().item(), 1e-6)
        cg = c_gsm[l] / max(c_gsm[l].diagonal().mean().item(), 1e-6)
        C_anchor = 0.5 * ca + 0.5 * cg

        d_in = C_anchor.shape[0]
        reg_cov = C_anchor + ridge * torch.eye(d_in, dtype=torch.float32)

        M = torch.linalg.solve(reg_cov, G_mix.T).T
        U, S, Vh = torch.linalg.svd(M, full_matrices=False)
        k = min(rank, S.shape[0])
        deltas[l] = (U[:, :k] * S[:k]) @ Vh[:k, :]
    return deltas


def apply_multi_module_deltas(model, deltas_by_mod, layer_subset, alpha: float):
    backups = {}
    with torch.no_grad():
        for mt, d_map in deltas_by_mod.items():
            backups[mt] = {}
            for l in layer_subset:
                mod = get_target_module(model, l, mt)
                w = mod.weight
                backups[mt][l] = w.detach().clone()
                dW = d_map[l].to(device=w.device, dtype=torch.float32)
                w_norm = w.float().norm().item()
                dw_norm = dW.norm().item()
                if dw_norm > 1e-12:
                    w.add_(((alpha * (w_norm / dw_norm)) * dW).to(w.dtype))
    return backups


def restore_multi_module(model, backups):
    with torch.no_grad():
        for mt, b_map in backups.items():
            restore_weights(model, b_map, mt)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=str, required=True)
    parser.add_argument("--custom", type=str, default="data/custom_questions.json")
    parser.add_argument("--arc_train", type=int, default=200)
    parser.add_argument("--gsm_train", type=int, default=120)
    parser.add_argument("--arc_val", type=int, default=200)
    parser.add_argument("--gsm_test", type=int, default=50)
    parser.add_argument("--rank", type=int, default=12)
    parser.add_argument("--ridge", type=float, default=0.25)
    parser.add_argument("--out_json", type=str, default="results/asws_v2_qwen3_0.6b.json")
    parser.add_argument("--out_md", type=str, default="results/asws_v2_comparison.md")
    args = parser.parse_args()

    model, tokenizer, _ = load_model_and_tokenizer(args.model)
    model.eval()
    n_layers = len(model.model.layers)
    all_layers = list(range(n_layers))
    module_types = ["mlp.down_proj", "self_attn.o_proj"]

    # 1. Baseline
    print("=== 1. BASELINE ===")
    base_arc = eval_arc_challenge(model, tokenizer, split="validation", limit=args.arc_val)
    base_gsm = eval_gsm8k_chat(model, tokenizer, limit=args.gsm_test)
    base_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
    base_custom = eval_custom_questions(model, tokenizer, args.custom)
    print(f"[BASELINE] ARC-val={base_arc['accuracy']}% | GSM8K={base_gsm['correct']}/{base_gsm['n']} ({base_gsm['accuracy']}%) | PPL={base_ppl}")

    # 2. Collect ARC sensitivity for both MLP and Attn
    g_arc, c_arc = {}, {}
    for mt in module_types:
        g_arc[mt], c_arc[mt] = collect_asws_stats(model, tokenizer, all_layers, mt, n_train=args.arc_train)

    # 3. Collect GSM8K generative sensitivity for both MLP and Attn (single pass!)
    g_gsm, c_gsm = collect_gsm8k_generative_sensitivity(model, tokenizer, all_layers, module_types, n_train=args.gsm_train)

    # 4. Build ASWS v2 variants
    deltas_gsm_only_mlp = {
        "mlp.down_proj": build_multitask_asws_v2_deltas(
            g_arc["mlp.down_proj"], c_arc["mlp.down_proj"],
            g_gsm["mlp.down_proj"], c_gsm["mlp.down_proj"],
            w_arc=0.0, w_gsm=1.0, rank=args.rank, ridge=args.ridge,
        )
    }
    deltas_mix_mlp = {
        "mlp.down_proj": build_multitask_asws_v2_deltas(
            g_arc["mlp.down_proj"], c_arc["mlp.down_proj"],
            g_gsm["mlp.down_proj"], c_gsm["mlp.down_proj"],
            w_arc=0.5, w_gsm=0.5, rank=args.rank, ridge=args.ridge,
        )
    }
    deltas_mix_both = {
        mt: build_multitask_asws_v2_deltas(
            g_arc[mt], c_arc[mt], g_gsm[mt], c_gsm[mt],
            w_arc=0.5, w_gsm=0.5, rank=args.rank, ridge=args.ridge,
        )
        for mt in module_types
    }

    configs = [
        ("ASWS-v2 GSM-only (MLP, a=0.005)", deltas_gsm_only_mlp, 0.005),
        ("ASWS-v2 MultiTask (MLP, a=0.004)", deltas_mix_mlp, 0.004),
        ("ASWS-v2 MultiTask (MLP+Attn, a=0.003)", deltas_mix_both, 0.003),
        ("ASWS-v2 MultiTask (MLP+Attn, a=0.005)", deltas_mix_both, 0.005),
    ]

    results = {
        "Baseline": {
            "arc_val": base_arc["accuracy"],
            "gsm8k": base_gsm["accuracy"],
            "gsm8k_correct": base_gsm["correct"],
            "gsm8k_n": base_gsm["n"],
            "ppl": base_ppl,
        }
    }
    gsm_for_md = {"Baseline": {k: v for k, v in base_gsm.items() if k != "records"}}
    custom_for_md = {"Baseline": base_custom}

    for name, d_by_mod, alpha in configs:
        print(f"\n=== Evaluating: {name} ===")
        backups = apply_multi_module_deltas(model, d_by_mod, all_layers, alpha=alpha)
        r_arc = eval_arc_challenge(model, tokenizer, split="validation", limit=args.arc_val)
        r_gsm = eval_gsm8k_chat(model, tokenizer, limit=args.gsm_test)
        r_ppl = measure_prompt_ppl(model, tokenizer, n_samples=50)
        r_cus = eval_custom_questions(model, tokenizer, args.custom)
        restore_multi_module(model, backups)

        results[name] = {
            "arc_val": r_arc["accuracy"],
            "arc_delta": round(r_arc["accuracy"] - base_arc["accuracy"], 2),
            "gsm8k": r_gsm["accuracy"],
            "gsm8k_correct": r_gsm["correct"],
            "gsm8k_n": r_gsm["n"],
            "gsm8k_delta": round(r_gsm["accuracy"] - base_gsm["accuracy"], 2),
            "ppl": r_ppl,
        }
        gsm_for_md[name] = {k: v for k, v in r_gsm.items() if k != "records"}
        custom_for_md[name] = r_cus
        print(
            f"[{name}] ARC-val={r_arc['accuracy']}% ({results[name]['arc_delta']:+.2f}%) | "
            f"GSM8K={r_gsm['correct']}/{r_gsm['n']} ({r_gsm['accuracy']}%, {results[name]['gsm8k_delta']:+.2f}%) | PPL={r_ppl}"
        )

    out_json = Path(args.out_json)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({"summary": results, "custom": custom_for_md}, f, indent=2, ensure_ascii=False)

    write_markdown_report(custom_for_md, gsm_for_md, Path(args.out_md))
    print(f"\nSaved ASWS v2 JSON to {out_json} and Markdown report to {args.out_md}")


if __name__ == "__main__":
    main()
