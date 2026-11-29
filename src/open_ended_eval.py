"""
Experiment 4: Open-Ended Generation Test (GSM8K + Custom Contamination-Free Questions)

Compares open-ended free-form generation of:
  1. Original Qwen3-0.6B (Baseline)
  2. Raw 1-Shot Gradient (alpha=0.005)
  3. ASWS (Ours, rank=8, alpha=0.003 & alpha=0.005) — extracted strictly from ARC-Challenge train!

Saves both quantitative JSON results and a human-readable side-by-side Markdown report
for our custom questions.
"""
import argparse
import json
import re
import time
from pathlib import Path

import torch
from datasets import load_dataset
from tqdm import tqdm

from inspect_model import load_model_and_tokenizer
from asws_experiment import (
    collect_asws_stats,
    build_asws_deltas,
    apply_deltas,
    restore_weights,
)


def extract_last_number(text: str):
    cleaned = text.replace(",", "")
    matches = re.findall(r"-?\d+(?:\.\d+)?", cleaned)
    return matches[-1] if matches else None


def generate_chat(model, tokenizer, user_prompt: str, max_new_tokens: int = 256, enable_thinking: bool = False):
    messages = [{"role": "user", "content": user_prompt}]
    try:
        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=enable_thinking,
        )
    except TypeError:
        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )

    inputs = tokenizer(text, return_tensors="pt").to(model.device)
    with torch.no_grad():
        out = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
        )
    gen = tokenizer.decode(out[0][inputs["input_ids"].shape[-1]:], skip_special_tokens=True)
    return gen.strip()


def eval_gsm8k_chat(model, tokenizer, limit: int = 60, max_new_tokens: int = 256):
    ds = load_dataset("openai/gsm8k", "main", split="test")
    if limit > 0:
        ds = ds.select(range(min(limit, len(ds))))

    correct = 0
    records = []
    t0 = time.time()
    for idx, ex in enumerate(tqdm(ds, desc="GSM8K (open-ended)")):
        q = ex["question"]
        gold = ex["answer"].split("####")[-1].strip().replace(",", "")
        prompt = f"Solve this math problem step by step and end with 'Final Answer: <number>'.\n\n{q}"
        gen = generate_chat(model, tokenizer, prompt, max_new_tokens=max_new_tokens, enable_thinking=False)
        pred = extract_last_number(gen)
        is_ok = False
        if pred is not None:
            try:
                is_ok = abs(float(pred) - float(gold)) < 1e-4
            except ValueError:
                is_ok = pred == gold
        correct += int(is_ok)
        records.append({
            "idx": idx,
            "gold": gold,
            "pred": pred,
            "correct": is_ok,
            "gen_len": len(gen),
            "generation": gen[:600],
        })

    n = len(records)
    return {
        "benchmark": "GSM8K",
        "n": n,
        "correct": correct,
        "accuracy": round(100.0 * correct / max(n, 1), 2),
        "elapsed_s": round(time.time() - t0, 2),
        "records": records,
    }


def eval_custom_questions(model, tokenizer, questions_path: str, max_new_tokens: int = 200):
    with open(questions_path, "r", encoding="utf-8") as f:
        questions = json.load(f)

    outputs = []
    for item in tqdm(questions, desc="Custom open-ended"):
        gen = generate_chat(model, tokenizer, item["prompt"], max_new_tokens=max_new_tokens, enable_thinking=False)
        outputs.append({
            "id": item["id"],
            "category": item["category"],
            "lang": item["lang"],
            "prompt": item["prompt"],
            "expected": item["expected"],
            "response": gen,
        })
    return outputs


def write_markdown_report(custom_results_by_model: dict, gsm8k_summary: dict, out_md: Path):
    lines = [
        "# Açık Uçlu Üretim Karşılaştırma Raporu (`Qwen3-0.6B`)",
        "",
        "## 1. GSM8K Sayısal Sonuçlar (Serbest Adım Adım Matematik Üretimi)",
        "",
        "| Model / Yöntem | Doğru / Toplam | Doğruluk (%) | Süre (sn) |",
        "| :--- | :---: | :---: | :---: |",
    ]
    for name, res in gsm8k_summary.items():
        lines.append(f"| **{name}** | {res['correct']} / {res['n']} | **{res['accuracy']:.2f}%** | {res['elapsed_s']}s |")

    lines.extend([
        "",
        "## 2. Özel Sıfır-Kontaminasyon Açık Uçlu Sorular (Yan Yana Çıktılar)",
        "",
    ])

    model_names = list(custom_results_by_model.keys())
    n_q = len(custom_results_by_model[model_names[0]])
    for i in range(n_q):
        q0 = custom_results_by_model[model_names[0]][i]
        lines.append(f"### {i+1}. `{q0['id']}` ({q0['category']} / {q0['lang']})")
        lines.append(f"**Soru:** {q0['prompt']}")
        lines.append(f"**Beklenen:** `{q0['expected']}`")
        lines.append("")
        for m in model_names:
            resp = custom_results_by_model[m][i]["response"].replace("\n", " ")
            if len(resp) > 420:
                resp = resp[:420] + "..."
            lines.append(f"- **{m}:** {resp}")
        lines.append("")

    out_md.parent.mkdir(parents=True, exist_ok=True)
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=str, required=True)
    parser.add_argument("--custom", type=str, default="data/custom_questions.json")
    parser.add_argument("--gsm8k_n", type=int, default=60)
    parser.add_argument("--out_json", type=str, default="results/open_ended_qwen3_0.6b.json")
    parser.add_argument("--out_md", type=str, default="results/open_ended_comparison.md")
    args = parser.parse_args()

    model, tokenizer, _ = load_model_and_tokenizer(args.model)
    model.eval()
    n_layers = len(model.model.layers)
    all_layers = list(range(n_layers))

    # Extract ARC-train ASWS & raw_grad deltas
    print("=== Extracting ASWS & raw_grad from ARC-Challenge train (250) ===")
    grads, in_cov = collect_asws_stats(model, tokenizer, all_layers, "mlp.down_proj", n_train=250)
    raw_deltas, asws_deltas = build_asws_deltas(grads, in_cov, rank=8, ridge=0.2)

    configs = [
        ("Baseline", None, 0.0),
        ("ASWS (alpha=0.003)", asws_deltas, 0.003),
        ("ASWS (alpha=0.005)", asws_deltas, 0.005),
        ("Raw Grad (alpha=0.005)", raw_deltas, 0.005),
    ]

    gsm8k_all = {}
    custom_all = {}

    for name, delta_dict, alpha in configs:
        print(f"\n=== Evaluating: {name} ===")
        backups = None
        if delta_dict is not None:
            backups = apply_deltas(model, delta_dict, all_layers, "mlp.down_proj", alpha=alpha)

        g_res = eval_gsm8k_chat(model, tokenizer, limit=args.gsm8k_n)
        c_res = eval_custom_questions(model, tokenizer, args.custom)

        if backups is not None:
            restore_weights(model, backups, "mlp.down_proj")

        gsm8k_all[name] = {k: v for k, v in g_res.items() if k != "records"}
        custom_all[name] = c_res
        print(f"[{name}] GSM8K: {g_res['correct']}/{g_res['n']} = {g_res['accuracy']:.2f}% ({g_res['elapsed_s']}s)")

    out_json = Path(args.out_json)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({"gsm8k": gsm8k_all, "custom": custom_all}, f, indent=2, ensure_ascii=False)

    write_markdown_report(custom_all, gsm8k_all, Path(args.out_md))
    print(f"\nSaved JSON to {out_json} and Markdown report to {args.out_md}")


if __name__ == "__main__":
    main()
