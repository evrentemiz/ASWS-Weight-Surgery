# ASWS Paper Experiment Summary: `Qwen/Qwen3.5-4B`

- **Architecture:** `is_hybrid=True`, `n_layers=32`, `layers_path=model.layers`
- **Components:** `mlp=32`, `full_attn=8`, `linear_attn=24`
- **ASWS Compute Time:** collect=554.6s + svd=305.0s = **859.6s** (rank=8, ridge=0.2)

## 1. Validation Sweep (ARC-Challenge val)

| Method | Group | Alpha | Acc (%) | Delta | PPL ↓ | McNemar p |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | — | — | **55.50%** | — | 9.806 | — |
| asws | `mlp_all` | +0.003 | 62.00% | +6.50% | 9.909 | 0.02412 |
| asws | `mlp_all` | +0.005 | 64.00% | +8.50% | 10.378 | 0.002316 |
| asws | `mlp_all` | +0.008 | 64.50% | +9.00% | 11.156 | 0.001431 |
| asws | `mlp_all` | -0.005 | 34.50% | -21.00% | 10.154 | 0.0 |
| asws | `full_attn_all` | +0.003 | 60.00% | +4.50% | 9.812 | 0.035156 |
| asws | `full_attn_all` | +0.005 | 61.50% | +6.00% | 9.802 | 0.011818 |
| asws | `full_attn_all` | +0.008 | 61.00% | +5.50% | 9.845 | 0.03469 |
| asws | `full_attn_all` | -0.005 | 40.00% | -15.50% | 9.838 | 3e-06 |
| asws | `linear_attn_all` | +0.003 | 61.50% | +6.00% | 9.797 | 0.016901 |
| asws | `linear_attn_all` | +0.005 | 62.50% | +7.00% | 9.795 | 0.006611 |
| asws | `linear_attn_all` | +0.008 | 64.00% | +8.50% | 9.797 | 0.001514 |
| asws | `linear_attn_all` | -0.005 | 34.50% | -21.00% | 9.806 | 0.0 |
| asws | `all_residual` | +0.003 | 64.00% | +8.50% | 10.141 | 0.002316 |
| asws | `all_residual` | +0.005 | 65.50% | +10.00% | 10.729 | 0.000325 |
| asws | `all_residual` | +0.008 | 65.50% | +10.00% | 12.103 | 0.000325 |
| asws | `all_residual` | -0.005 | 29.50% | -26.00% | 10.499 | 0.0 |
| asws | `mlp_linear_attn_layers` | +0.003 | 61.50% | +6.00% | 9.819 | 0.028959 |
| asws | `mlp_linear_attn_layers` | +0.005 | 62.00% | +6.50% | 9.953 | 0.019157 |
| asws | `mlp_linear_attn_layers` | +0.008 | 64.50% | +9.00% | 10.354 | 0.000912 |
| asws | `mlp_linear_attn_layers` | -0.005 | 34.50% | -21.00% | 9.95 | 0.0 |
| asws | `mlp_full_attn_layers` | +0.003 | 62.00% | +6.50% | 9.854 | 0.007197 |
| asws | `mlp_full_attn_layers` | +0.005 | 61.00% | +5.50% | 9.937 | 0.043285 |
| asws | `mlp_full_attn_layers` | +0.008 | 62.00% | +6.50% | 10.134 | 0.02412 |
| asws | `mlp_full_attn_layers` | -0.005 | 36.00% | -19.50% | 9.979 | 0.0 |
| raw_grad | `all_residual` | +0.005 | 57.00% | +1.50% | 68.485 | 0.798153 |

## 2. ASWS vs. 1-Epoch Pairwise LoRA Comparison

- **LoRA Training:** 113.17s, trainable_params=4,718,592, avg_loss=0.6933
- **ASWS Setup:** 859.6s, best=`all_residual` (α=+0.005)

| Method | Time (s) | ARC-val (%) | PPL ↓ | ARC-test (%) | OOD Avg (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | 0.0 | 55.50% | 9.806 | 52.22 | 47.51 |
| **ASWS (Ours)** | **859.6** | **65.50%** | 10.729 | 63.82 | 52.55 |
| **LoRA (1-ep)** | 113.17 | 75.00% | 9.839 | 75.68 | 58.6 |

## 3. OOD Generalization Breakdown

| Method | OpenBookQA | HellaSwag | MMLU-57 | OOD Avg |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline** | 41.20% | 57.67% | 43.67% | **47.51%** |
| **ASWS (Ours)** | 48.00% | 56.33% | 53.33% | **52.55%** |
| **LoRA (1-ep)** | 57.80% | 61.00% | 57.00% | **58.60%** |
