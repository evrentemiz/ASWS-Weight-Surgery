# ASWS Paper Experiment Summary: `unsloth/gemma-3-4b-it`

- **Architecture:** `is_hybrid=False`, `n_layers=34`, `layers_path=model.language_model.layers`
- **Components:** `mlp=34`, `full_attn=34`, `linear_attn=0`
- **ASWS Compute Time:** collect=838.73s + svd=38.38s = **877.11s** (rank=8, ridge=0.2)

## 1. Validation Sweep (ARC-Challenge val)

| Method | Group | Alpha | Acc (%) | Delta | PPL ↓ | McNemar p |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | — | — | **56.50%** | — | 29.678 | — |
| asws | `mlp_all` | +0.003 | 41.00% | -15.50% | 20.853 | 9e-06 |
| asws | `mlp_all` | +0.005 | 40.50% | -16.00% | 25.617 | 9e-06 |
| asws | `mlp_all` | +0.008 | 40.00% | -16.50% | 27.891 | 9e-06 |
| asws | `mlp_all` | -0.005 | 37.50% | -19.00% | 551.762 | 8e-06 |
| asws | `full_attn_all` | +0.003 | 48.50% | -8.00% | 32.146 | 0.011331 |
| asws | `full_attn_all` | +0.005 | 43.00% | -13.50% | 34.439 | 6.6e-05 |
| asws | `full_attn_all` | +0.008 | 39.00% | -17.50% | 39.593 | 1e-06 |
| asws | `full_attn_all` | -0.005 | 43.50% | -13.00% | 27.322 | 0.000862 |
| asws | `all_residual` | +0.003 | 41.00% | -15.50% | 22.301 | 1.5e-05 |
| asws | `all_residual` | +0.005 | 41.00% | -15.50% | 31.321 | 3.3e-05 |
| asws | `all_residual` | +0.008 | 39.50% | -17.00% | 39.256 | 5e-06 |
| asws | `all_residual` | -0.005 | 36.50% | -20.00% | 694.857 | 5e-06 |
| raw_grad | `full_attn_all` | +0.003 | 43.00% | -13.50% | 20.217 | 6.6e-05 |

## 2. ASWS vs. 1-Epoch Pairwise LoRA Comparison

- **LoRA Training:** 87.36s, trainable_params=1,253,376, avg_loss=1.0317
- **ASWS Setup:** 877.11s, best=`full_attn_all` (α=+0.003)

| Method | Time (s) | ARC-val (%) | PPL ↓ | ARC-test (%) | OOD Avg (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | 0.0 | 56.50% | 29.678 | 56.14 | 49.42 |
| **ASWS (Ours)** | **877.11** | **48.50%** | 32.146 | 50.0 | 48.29 |
| **LoRA (1-ep)** | 87.36 | 62.50% | 26.383 | 62.97 | 51.8 |

## 3. OOD Generalization Breakdown

| Method | OpenBookQA | HellaSwag | MMLU-57 | OOD Avg |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline** | 46.60% | 58.33% | 43.33% | **49.42%** |
| **ASWS (Ours)** | 45.20% | 58.00% | 41.67% | **48.29%** |
| **LoRA (1-ep)** | 50.40% | 58.33% | 46.67% | **51.80%** |
