#!/usr/bin/env bash
set -euo pipefail

# Complete v3 Reviewer-Closing Experiment Suite for ASUS Ascent GX10
# 1) Cross-family models: Gemma-3-4B-it & Llama-3.2-3B-Instruct
# 2) Gated DeltaNet-only (linear_attn_all) full ARC-test + OOD on Qwen3.5-2B & 4B
# 3) Qwen3-0.6B full ARC-test + OOD + LoRA row
# 4) Peak GPU VRAM + GPU svd_lowrank speed + 3-subset (mean+-std) + random rank-k control

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON_BIN="${PYTHON_BIN:-/home/asus/tekno/bin/python}"
OUT_DIR="${OUT_DIR:-results/gx10_v3}"
mkdir -p "$OUT_DIR"

echo "=== Pre-flight Check (v3 Suite) ==="
"$PYTHON_BIN" -c "
import torch, transformers
print('PyTorch:', torch.__version__, 'CUDA:', torch.cuda.is_available())
if torch.cuda.is_available():
    print('Device:', torch.cuda.get_device_name(0))
    print('Total Mem (GB):', round(torch.cuda.get_device_properties(0).total_memory / 1024**3, 1))
print('Transformers:', transformers.__version__)
"

echo ""
echo "=== [1/6] Cross-Family: unsloth/gemma-3-4b-it ==="
"$PYTHON_BIN" src/asws_runner.py \
  --model "unsloth/gemma-3-4b-it" \
  --n_train 250 --val_limit 200 --rank 8 --ridge 0.2 \
  --alphas "0.003,0.005,0.008,-0.005" \
  --fast_svd --eval_test --eval_ood --obqa_n 500 --hs_n 300 --mmlu_n 300 \
  --compare_lora --random_control --hybrid_ablation \
  --out_dir "$OUT_DIR"

echo ""
echo "=== [2/6] Cross-Family: unsloth/Llama-3.2-3B-Instruct ==="
"$PYTHON_BIN" src/asws_runner.py \
  --model "unsloth/Llama-3.2-3B-Instruct" \
  --n_train 250 --val_limit 200 --rank 8 --ridge 0.2 \
  --alphas "0.003,0.005,0.008,-0.005" \
  --fast_svd --eval_test --eval_ood --obqa_n 500 --hs_n 300 --mmlu_n 300 \
  --compare_lora --random_control --hybrid_ablation \
  --out_dir "$OUT_DIR"

echo ""
echo "=== [3/6] DeltaNet-Only Full Test+OOD: Qwen/Qwen3.5-2B ==="
"$PYTHON_BIN" src/asws_runner.py \
  --model "Qwen/Qwen3.5-2B" \
  --target_group "linear_attn_all" --out_tag "deltanet_only" \
  --n_train 250 --val_limit 200 --rank 8 --ridge 0.2 \
  --alphas "0.003,0.005,0.008,-0.005" \
  --fast_svd --eval_test --eval_ood --obqa_n 500 --hs_n 300 --mmlu_n 300 \
  --random_control --out_dir "$OUT_DIR"

echo ""
echo "=== [4/6] DeltaNet-Only Full Test+OOD: Qwen/Qwen3.5-4B ==="
"$PYTHON_BIN" src/asws_runner.py \
  --model "Qwen/Qwen3.5-4B" \
  --target_group "linear_attn_all" --out_tag "deltanet_only" \
  --n_train 250 --val_limit 200 --rank 8 --ridge 0.2 \
  --alphas "0.003,0.005,0.008,-0.005" \
  --fast_svd --eval_test --eval_ood --obqa_n 500 --hs_n 300 --mmlu_n 300 \
  --random_control --out_dir "$OUT_DIR"

echo ""
echo "=== [5/6] Missing Row: Qwen/Qwen3-0.6B Full Test+OOD+LoRA ==="
"$PYTHON_BIN" src/asws_runner.py \
  --model "Qwen/Qwen3-0.6B" \
  --target_group "mlp_all" --out_tag "full_lora" \
  --n_train 250 --val_limit 200 --rank 8 --ridge 0.2 \
  --alphas "0.003,0.005,0.008,-0.005" \
  --fast_svd --eval_test --eval_ood --obqa_n 500 --hs_n 300 --mmlu_n 300 \
  --compare_lora --random_control --out_dir "$OUT_DIR"

echo ""
echo "=== [6/6] Peak VRAM + GPU svd_lowrank Speed + 3-Seed Variance ==="
"$PYTHON_BIN" src/v3_bench_vram_seeds.py --out_dir "$OUT_DIR"

echo ""
echo "ALL v3 RUNS COMPLETE! Results under: $OUT_DIR"
