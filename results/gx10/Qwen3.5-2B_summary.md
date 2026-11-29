# ASWS Paper Experiment Summary: `Qwen/Qwen3.5-2B`

- **Architecture:** `is_hybrid=True`, `n_layers=24`, `layers_path=model.layers`
- **Components:** `mlp=24`, `full_attn=6`, `linear_attn=18`
- **ASWS Compute Time:** collect=223.58s + svd=93.99s = **317.57s** (rank=8, ridge=0.2)

## 1. Validation Sweep (ARC-Challenge val)

| Method | Group | Alpha | Acc (%) | Delta | PPL ↓ | McNemar p |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | — | — | **39.50%** | — | 11.193 | — |
| asws | `mlp_all` | +0.003 | 49.50% | +10.00% | 11.334 | 0.000821 |
| asws | `mlp_all` | +0.005 | 48.50% | +9.00% | 11.882 | 0.005098 |
| asws | `mlp_all` | +0.008 | 51.00% | +11.50% | 12.972 | 0.000431 |
| asws | `mlp_all` | -0.005 | 32.00% | -7.50% | 11.502 | 0.067445 |
| asws | `full_attn_all` | +0.003 | 47.50% | +8.00% | 11.222 | 0.001544 |
| asws | `full_attn_all` | +0.005 | 47.50% | +8.00% | 11.272 | 0.005223 |
| asws | `full_attn_all` | +0.008 | 47.50% | +8.00% | 11.455 | 0.005223 |
| asws | `full_attn_all` | -0.005 | 35.00% | -4.50% | 11.19 | 0.222053 |
| asws | `linear_attn_all` | +0.003 | 47.50% | +8.00% | 11.184 | 0.005223 |
| asws | `linear_attn_all` | +0.005 | 47.00% | +7.50% | 11.208 | 0.013531 |
| asws | `linear_attn_all` | +0.008 | 47.00% | +7.50% | 11.232 | 0.013531 |
| asws | `linear_attn_all` | -0.005 | 34.50% | -5.00% | 11.223 | 0.245061 |
| asws | `all_residual` | +0.003 | 48.50% | +9.00% | 11.745 | 0.002935 |
| asws | `all_residual` | +0.005 | 49.50% | +10.00% | 12.972 | 0.001658 |
| asws | `all_residual` | +0.008 | 50.00% | +10.50% | 14.641 | 0.001914 |
| asws | `all_residual` | -0.005 | 35.50% | -4.00% | 11.818 | 0.374152 |
| asws | `mlp_linear_attn_layers` | +0.003 | 48.50% | +9.00% | 11.247 | 0.002102 |
| asws | `mlp_linear_attn_layers` | +0.005 | 49.50% | +10.00% | 11.481 | 0.001193 |
| asws | `mlp_linear_attn_layers` | +0.008 | 51.00% | +11.50% | 12.15 | 0.000294 |
| asws | `mlp_linear_attn_layers` | -0.005 | 34.50% | -5.00% | 11.252 | 0.245061 |
| asws | `mlp_full_attn_layers` | +0.003 | 48.00% | +8.50% | 11.228 | 0.002316 |
| asws | `mlp_full_attn_layers` | +0.005 | 48.50% | +9.00% | 11.322 | 0.001431 |
| asws | `mlp_full_attn_layers` | +0.008 | 49.50% | +10.00% | 11.511 | 0.000535 |
| asws | `mlp_full_attn_layers` | -0.005 | 36.00% | -3.50% | 11.371 | 0.401062 |
| raw_grad | `mlp_linear_attn_layers` | +0.008 | 58.50% | +19.00% | 19.702 | 1e-06 |

## 2. ASWS vs. 1-Epoch Pairwise LoRA Comparison

- **LoRA Training:** 58.19s, trainable_params=1,179,648, avg_loss=0.8895
- **ASWS Setup:** 317.57s, best=`mlp_linear_attn_layers` (α=+0.008)

| Method | Time (s) | ARC-val (%) | PPL ↓ | ARC-test (%) | OOD Avg (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | 0.0 | 39.50% | 11.193 | 42.24 | 40.89 |
| **ASWS (Ours)** | **317.57** | **51.00%** | 12.15 | 52.82 | 46.29 |
| **LoRA (1-ep)** | 58.19 | 63.50% | 10.986 | 61.35 | 50.02 |

## 3. OOD Generalization Breakdown

| Method | OpenBookQA | HellaSwag | MMLU-57 | OOD Avg |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline** | 36.00% | 48.33% | 38.33% | **40.89%** |
| **ASWS (Ours)** | 43.20% | 49.33% | 46.33% | **46.29%** |
| **LoRA (1-ep)** | 49.40% | 50.00% | 50.67% | **50.02%** |
