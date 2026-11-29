#!/usr/bin/env bash
set -euo pipefail

# Full Paper Experiment Suite for ASUS Ascent GX10 (128 GB Unified Memory)
# Usage:
#   bash run_gx10_suite.sh
#   MODELS="Qwen/Qwen3.5-2B Qwen/Qwen3-1.7B" bash run_gx10_suite.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
OUT_DIR="${OUT_DIR:-results/gx10}"

if [[ -z "${MODELS:-}" ]]; then
  MODEL_LIST=(
    "Qwen/Qwen3.5-2B"
    "Qwen/Qwen3.5-4B"
    "Qwen/Qwen3-1.7B"
    "meta-llama/Llama-3.2-3B-Instruct"
    "google/gemma-3-4b-it"
  )
else
  read -r -a MODEL_LIST <<< "$MODELS"
fi

echo "=== Pre-flight Check ==="
"$PYTHON_BIN" -c "
import torch, transformers
print('PyTorch:', torch.__version__, 'CUDA:', torch.cuda.is_available())
if torch.cuda.is_available():
    print('Device:', torch.cuda.get_device_name(0))
    print('Total Mem (GB):', round(torch.cuda.get_device_properties(0).total_memory / 1024**3, 1))
print('Transformers:', transformers.__version__)
"

mkdir -p "$OUT_DIR"

for MODEL_ID in "${MODEL_LIST[@]}"; do
  echo ""
  echo "================================================================"
  echo "Running ASWS Paper Suite on: $MODEL_ID"
  echo "================================================================"
  "$PYTHON_BIN" src/asws_runner.py \
    --model "$MODEL_ID" \
    --n_train 250 \
    --val_limit 200 \
    --rank 8 \
    --ridge 0.2 \
    --alphas "0.003,0.005,0.008,-0.005" \
    --eval_test \
    --eval_ood \
    --obqa_n 500 \
    --hs_n 300 \
    --mmlu_n 300 \
    --compare_lora \
    --hybrid_ablation \
    --out_dir "$OUT_DIR"
done

echo ""
echo "All GX10 paper runs complete. Results saved under: $OUT_DIR"
