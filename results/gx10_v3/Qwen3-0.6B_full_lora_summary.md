# ASWS Paper Experiment Summary: `Qwen/Qwen3-0.6B`

- **Architecture:** `is_hybrid=False`, `n_layers=28`, `layers_path=model.layers`
- **Components:** `mlp=28`, `full_attn=28`, `linear_attn=0`
- **ASWS Compute Time:** collect=74.96s + svd=3.88s = **78.84s** (rank=8, ridge=0.2)

## 1. Validation Sweep (ARC-Challenge val)

| Method | Group | Alpha | Acc (%) | Delta | PPL ↓ | McNemar p |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | — | — | **36.50%** | — | 21.831 | — |
| asws | `mlp_all` | +0.003 | 41.50% | +5.00% | 22.075 | 0.121449 |
| asws | `mlp_all` | +0.005 | 42.00% | +5.50% | 22.376 | 0.080143 |
| asws | `mlp_all` | +0.008 | 39.00% | +2.50% | 23.188 | 0.48685 |
| asws | `mlp_all` | -0.005 | 27.00% | -9.50% | 22.223 | 0.01266 |
| raw_grad | `mlp_all` | +0.005 | 34.50% | -2.00% | 369.499 | 0.694004 |

## 2. ASWS vs. 1-Epoch Pairwise LoRA Comparison

- **LoRA Training:** 26.29s, trainable_params=917,504, avg_loss=1.2207
- **ASWS Setup:** 78.84s, best=`mlp_all` (α=+0.005)

| Method | Time (s) | ARC-val (%) | PPL ↓ | ARC-test (%) | OOD Avg (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | 0.0 | 36.50% | 21.831 | 33.19 | 35.93 |
| **ASWS (Ours)** | **78.84** | **42.00%** | 22.376 | 40.02 | 38.42 |
| **LoRA (1-ep)** | 26.29 | 41.00% | 21.093 | 39.16 | 37.51 |

## 3. OOD Generalization Breakdown

| Method | OpenBookQA | HellaSwag | MMLU-57 | OOD Avg |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline** | 34.80% | 41.00% | 32.00% | **35.93%** |
| **ASWS (Ours)** | 37.60% | 40.67% | 37.00% | **38.42%** |
| **Raw 1-Shot Grad** | 29.60% | 40.33% | 27.00% | **32.31%** |
| **LoRA (1-ep)** | 38.20% | 41.33% | 33.00% | **37.51%** |
