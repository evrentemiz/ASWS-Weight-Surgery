from __future__ import annotations

"""
Pure-PyTorch LoRA baseline (zero `peft` dependency) for fair comparison against ASWS.
Uses the exact same ARC-Challenge train[:n_train] hard-negative pairwise-margin loss:
    L = -log_sigmoid(logP(c+) - logP(c-))
with identical rank and target residual projections.
"""

import argparse
import json
import math
import random
import time
from typing import Any, Dict, List, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F
from datasets import load_dataset
from tqdm import tqdm

from arch_utils import discover_hybrid_targets, find_decoder_layers, load_model_universal


class LoRALinear(nn.Module):
    """Wraps a frozen nn.Linear with trainable float32 low-rank adapters A and B."""

    def __init__(self, base: nn.Linear, rank: int = 8, lora_alpha: float = 16.0):
        super().__init__()
        self.base = base
        self.rank = rank
        self.scale = float(lora_alpha) / float(rank)
        dev = base.weight.device

        self.lora_A = nn.Parameter(torch.empty((rank, base.in_features), device=dev, dtype=torch.float32))
        self.lora_B = nn.Parameter(torch.zeros((base.out_features, rank), device=dev, dtype=torch.float32))
        nn.init.kaiming_uniform_(self.lora_A, a=math.sqrt(5))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = self.base(x)
        delta = F.linear(F.linear(x.float(), self.lora_A), self.lora_B) * self.scale
        return out + delta.to(out.dtype)


def _resolve_parent_and_attr(layer: nn.Module, comp_name: str) -> Tuple[nn.Module, str]:
    if comp_name == "mlp":
        return layer.mlp, "down_proj"
    if comp_name == "full_attn":
        return layer.self_attn, "o_proj"
    if comp_name == "linear_attn":
        return layer.linear_attn, "out_proj"
    raise ValueError(f"Unknown component name: {comp_name}")


def inject_lora(
    model: nn.Module,
    target_specs: List[Tuple[str, int]],
    rank: int = 8,
    lora_alpha: float = 16.0,
) -> List[Tuple[nn.Module, str, nn.Linear]]:
    """
    Freeze all base parameters, replace each (comp_name, layer_idx) nn.Linear
    with LoRALinear, and return a restore_list for exact baseline restoration.
    """
    for p in model.parameters():
        p.requires_grad_(False)

    layers, _ = find_decoder_layers(model)
    restore_list: List[Tuple[nn.Module, str, nn.Linear]] = []
    seen = set()

    for comp_name, layer_idx in target_specs:
        if (comp_name, layer_idx) in seen:
            continue
        seen.add((comp_name, layer_idx))
        parent, attr = _resolve_parent_and_attr(layers[layer_idx], comp_name)
        orig_mod = getattr(parent, attr)
        if not isinstance(orig_mod, nn.Linear):
            raise TypeError(f"Expected nn.Linear at layer {layer_idx} {comp_name}, got {type(orig_mod)}")
        lora_mod = LoRALinear(orig_mod, rank=rank, lora_alpha=lora_alpha)
        setattr(parent, attr, lora_mod)
        restore_list.append((parent, attr, orig_mod))

    return restore_list


def remove_lora(restore_list: List[Tuple[nn.Module, str, nn.Linear]]) -> None:
    """Restore original nn.Linear modules and free LoRA parameters."""
    for parent, attr, orig_mod in restore_list:
        setattr(parent, attr, orig_mod)
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def _choice_logprob_tensor(model: nn.Module, tokenizer: Any, prompt: str, choice_text: str):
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


def train_pairwise_lora(
    model: nn.Module,
    tokenizer: Any,
    target_specs: List[Tuple[str, int]],
    n_train: int = 250,
    rank: int = 8,
    lora_alpha: float = 16.0,
    lr: float = 1e-4,
    epochs: int = 1,
    grad_accum: int = 4,
    subset_seed: int = -1,
    lora_seed: int = 42,
) -> Tuple[List[Tuple[nn.Module, str, nn.Linear]], Dict[str, Any]]:
    """
    Train LoRA adapters on ARC-Challenge train[:n_train] (or deterministic subset_seed)
    using the identical hard-negative pairwise margin objective as ASWS.
    """
    torch.manual_seed(lora_seed)
    base_vram_mb = 0.0
    if torch.cuda.is_available():
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
        base_vram_mb = torch.cuda.memory_allocated() / (1024.0 ** 2)

    restore_list = inject_lora(model, target_specs, rank=rank, lora_alpha=lora_alpha)
    lora_params = [p for p in model.parameters() if p.requires_grad]
    trainable_params = sum(p.numel() for p in lora_params)

    optimizer = torch.optim.AdamW(lora_params, lr=lr, weight_decay=0.0)
    ds = load_dataset("allenai/ai2_arc", "ARC-Challenge", split="train")
    n_take = min(n_train, len(ds))
    if subset_seed >= 0:
        indices = random.Random(subset_seed).sample(range(len(ds)), n_take)
        ds = ds.select(indices)
    else:
        ds = ds.select(range(n_take))

    model.eval()  # Keep dropout disabled for deterministic comparison with ASWS
    optimizer.zero_grad(set_to_none=True)

    t0 = time.time()
    total_loss = 0.0
    n_examples = 0
    accum_step = 0

    for ep in range(epochs):
        for ex in tqdm(ds, desc=f"LoRA pairwise train (ep {ep + 1}/{epochs}, r={rank})"):
            q = ex["question"]
            labels = ex["choices"]["label"]
            texts = ex["choices"]["text"]
            gold = ex["answerKey"]
            if gold not in labels:
                continue
            prompt = f"Question: {q}\nAnswer:"
            gold_idx = labels.index(gold)

            # Pick hard negative under current model (no grad)
            with torch.no_grad():
                best_neg_idx = None
                best_neg_lp = -1e9
                for j, txt in enumerate(texts):
                    if j == gold_idx:
                        continue
                    lp = _choice_logprob_tensor(model, tokenizer, prompt, txt)
                    if lp is not None and lp.item() > best_neg_lp:
                        best_neg_lp = lp.item()
                        best_neg_idx = j
            if best_neg_idx is None:
                continue

            lp_pos = _choice_logprob_tensor(model, tokenizer, prompt, texts[gold_idx])
            if lp_pos is None:
                continue
            lp_neg = _choice_logprob_tensor(model, tokenizer, prompt, texts[best_neg_idx])
            if lp_neg is None:
                continue

            loss = -F.logsigmoid(lp_pos - lp_neg)
            (loss / float(grad_accum)).backward()

            total_loss += float(loss.item())
            n_examples += 1
            accum_step += 1

            if accum_step % grad_accum == 0:
                torch.nn.utils.clip_grad_norm_(lora_params, max_norm=1.0)
                optimizer.step()
                optimizer.zero_grad(set_to_none=True)

        if accum_step % grad_accum != 0:
            torch.nn.utils.clip_grad_norm_(lora_params, max_norm=1.0)
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)
            accum_step = 0

    elapsed_s = round(time.time() - t0, 2)
    peak_vram_mb = 0.0
    delta_vram_mb = 0.0
    if torch.cuda.is_available():
        torch.cuda.synchronize()
        peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024.0 ** 2), 1)
        delta_vram_mb = round(peak_vram_mb - base_vram_mb, 1)

    stats = {
        "elapsed_s": elapsed_s,
        "trainable_params": trainable_params,
        "rank": rank,
        "lora_alpha": lora_alpha,
        "lr": lr,
        "epochs": epochs,
        "grad_accum": grad_accum,
        "n_examples": n_examples,
        "avg_loss": round(total_loss / max(n_examples, 1), 4),
        "subset_seed": subset_seed,
        "lora_seed": lora_seed,
        "base_vram_mb": round(base_vram_mb, 1),
        "peak_vram_mb": peak_vram_mb,
        "delta_vram_mb": delta_vram_mb,
    }
    return restore_list, stats


def main():
    parser = argparse.ArgumentParser(description="Standalone 1-epoch pairwise LoRA baseline on ARC-Challenge.")
    parser.add_argument("--model", type=str, required=True)
    parser.add_argument("--group", type=str, default="mlp_all")
    parser.add_argument("--n_train", type=int, default=250)
    parser.add_argument("--val_limit", type=int, default=200)
    parser.add_argument("--rank", type=int, default=8)
    parser.add_argument("--lora_alpha", type=float, default=16.0)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--out", type=str, default="")
    args = parser.parse_args()

    model, tokenizer, _ = load_model_universal(args.model)
    arch = discover_hybrid_targets(model)
    if args.group not in arch["ablation_groups"]:
        raise ValueError(f"Group '{args.group}' not in {list(arch['ablation_groups'].keys())}")
    target_specs = arch["ablation_groups"][args.group]

    restore_list, train_stats = train_pairwise_lora(
        model,
        tokenizer,
        target_specs=target_specs,
        n_train=args.n_train,
        rank=args.rank,
        lora_alpha=args.lora_alpha,
        lr=args.lr,
        epochs=args.epochs,
    )

    ds_val = load_dataset("allenai/ai2_arc", "ARC-Challenge", split="validation")
    if args.val_limit > 0:
        ds_val = ds_val.select(range(min(args.val_limit, len(ds_val))))

    correct = 0
    with torch.no_grad():
        for ex in tqdm(ds_val, desc="ARC-Challenge (val)"):
            prompt = f"Question: {ex['question']}\nAnswer:"
            labels = ex["choices"]["label"]
            texts = ex["choices"]["text"]
            scores = [_choice_logprob_tensor(model, tokenizer, prompt, t).item() for t in texts]
            pred = labels[int(max(range(len(scores)), key=lambda i: scores[i]))]
            correct += int(pred == ex["answerKey"])

    acc = round(100.0 * correct / len(ds_val), 2)
    remove_lora(restore_list)

    out_data = {
        "model": args.model,
        "group": args.group,
        "train_stats": train_stats,
        "val_correct": correct,
        "val_n": len(ds_val),
        "val_accuracy": acc,
    }
    print(f"[LoRA Baseline] {correct}/{len(ds_val)} = {acc:.2f}% | train={train_stats['elapsed_s']}s")
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(out_data, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
