"""Clean baseline evaluator for ARC-Challenge (log-likelihood) and GSM8K (greedy generation)."""
import argparse
import json
import os
import re
import time
from pathlib import Path

import torch
import torch.nn.functional as F
from datasets import load_dataset
from tqdm import tqdm

from inspect_model import load_model_and_tokenizer


def score_choice_logprob(model, tokenizer, prompt: str, choice_text: str) -> float:
    """Compute length-normalized log-probability of choice_text given prompt."""
    prompt_ids = tokenizer(prompt, add_special_tokens=True, return_tensors="pt")["input_ids"]
    full_ids = tokenizer(prompt + " " + choice_text, add_special_tokens=True, return_tensors="pt")["input_ids"]
    prompt_len = prompt_ids.shape[1]
    if full_ids.shape[1] <= prompt_len:
        return -1e9

    input_ids = full_ids.to(model.device)
    with torch.no_grad():
        logits = model(input_ids=input_ids).logits

    # Shift logits so position t predicts token t+1
    shift_logits = logits[:, prompt_len - 1 : -1, :]
    shift_labels = input_ids[:, prompt_len:]
    log_probs = F.log_softmax(shift_logits.float(), dim=-1)
    token_log_probs = log_probs.gather(-1, shift_labels.unsqueeze(-1)).squeeze(-1)
    return token_log_probs.mean().item()


def eval_arc_challenge(model, tokenizer, split: str = "validation", limit: int = 100):
    ds = load_dataset("allenai/ai2_arc", "ARC-Challenge", split=split)
    if limit > 0:
        ds = ds.select(range(min(limit, len(ds))))

    correct = 0
    records = []
    t0 = time.time()
    for idx, ex in enumerate(tqdm(ds, desc=f"ARC-Challenge ({split})")):
        question = ex["question"]
        labels = ex["choices"]["label"]
        texts = ex["choices"]["text"]
        gold = ex["answerKey"]

        prompt = f"Question: {question}\nAnswer:"
        scores = [score_choice_logprob(model, tokenizer, prompt, t) for t in texts]
        pred_idx = int(max(range(len(scores)), key=lambda i: scores[i]))
        pred = labels[pred_idx]
        is_correct = pred == gold
        correct += int(is_correct)
        records.append({
            "idx": idx,
            "question": question,
            "gold": gold,
            "pred": pred,
            "correct": is_correct,
            "scores": dict(zip(labels, [round(s, 4) for s in scores])),
        })

    acc = 100.0 * correct / len(records)
    return {
        "benchmark": "ARC-Challenge",
        "split": split,
        "n": len(records),
        "correct": correct,
        "accuracy": round(acc, 2),
        "elapsed_s": round(time.time() - t0, 2),
        "records": records,
    }


def extract_last_number(text: str):
    cleaned = text.replace(",", "")
    matches = re.findall(r"-?\d+(?:\.\d+)?", cleaned)
    return matches[-1] if matches else None


def eval_gsm8k(model, tokenizer, split: str = "test", limit: int = 50, max_new_tokens: int = 256):
    ds = load_dataset("openai/gsm8k", "main", split=split)
    if limit > 0:
        ds = ds.select(range(min(limit, len(ds))))

    correct = 0
    records = []
    t0 = time.time()
    for idx, ex in enumerate(tqdm(ds, desc=f"GSM8K ({split})")):
        q = ex["question"]
        gold_str = ex["answer"].split("####")[-1].strip().replace(",", "")
        prompt = (
            "Solve the following math problem step by step. "
            "End your response with 'Final Answer: <number>'.\n\n"
            f"Problem: {q}\nSolution:"
        )
        inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
        with torch.no_grad():
            out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
        gen = tokenizer.decode(out[0][inputs["input_ids"].shape[-1]:], skip_special_tokens=True)
        pred = extract_last_number(gen)
        is_correct = pred is not None and pred == gold_str
        correct += int(is_correct)
        records.append({
            "idx": idx,
            "gold": gold_str,
            "pred": pred,
            "correct": is_correct,
            "generation": gen[:500],
        })

    acc = 100.0 * correct / len(records)
    return {
        "benchmark": "GSM8K",
        "split": split,
        "n": len(records),
        "correct": correct,
        "accuracy": round(acc, 2),
        "elapsed_s": round(time.time() - t0, 2),
        "records": records,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=str, default="Qwen/Qwen3.5-0.8B")
    parser.add_argument("--task", type=str, choices=["arc", "gsm8k"], default="arc")
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--out", type=str, default="results/baseline_arc.json")
    args = parser.parse_args()

    model, tokenizer, _ = load_model_and_tokenizer(args.model)
    model.eval()

    if args.task == "arc":
        res = eval_arc_challenge(model, tokenizer, limit=args.limit)
    else:
        res = eval_gsm8k(model, tokenizer, limit=args.limit)

    res["model"] = args.model
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)

    print(f"\n[{res['benchmark']}] {res['correct']}/{res['n']} = {res['accuracy']:.2f}% ({res['elapsed_s']}s)")
    print(f"Saved to {out_path}")


if __name__ == "__main__":
    main()
