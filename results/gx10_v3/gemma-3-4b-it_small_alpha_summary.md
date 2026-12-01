# ASWS Paper Experiment Summary: `unsloth/gemma-3-4b-it`

- **Architecture:** `is_hybrid=False`, `n_layers=34`, `layers_path=model.language_model.layers`
- **Components:** `mlp=34`, `full_attn=34`, `linear_attn=0`
- **ASWS Compute Time:** collect=808.95s + svd=44.25s = **853.2s** (rank=8, ridge=0.2)

## 1. Validation Sweep (ARC-Challenge val)

| Method | Group | Alpha | Acc (%) | Delta | PPL ↓ | McNemar p |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | — | — | **56.50%** | — | 29.678 | — |
| asws | `mlp_all` | +0.000 | 55.50% | -1.00% | 28.888 | 0.5 |
| asws | `mlp_all` | +0.000 | 52.00% | -4.50% | 27.53 | 0.078354 |
| asws | `mlp_all` | +0.001 | 52.00% | -4.50% | 26.007 | 0.149613 |
| asws | `mlp_all` | +0.001 | 46.50% | -10.00% | 24.397 | 0.001193 |
| asws | `mlp_all` | -0.001 | 50.50% | -6.00% | 35.54 | 0.050102 |
| asws | `full_attn_all` | +0.000 | 56.00% | -0.50% | 29.736 | 1.0 |
| asws | `full_attn_all` | +0.000 | 55.50% | -1.00% | 29.904 | 0.5 |
| asws | `full_attn_all` | +0.001 | 57.50% | +1.00% | 30.149 | 0.753906 |
| asws | `full_attn_all` | +0.001 | 52.00% | -4.50% | 30.431 | 0.107752 |
| asws | `full_attn_all` | -0.001 | 55.00% | -1.50% | 29.438 | 0.507812 |
| asws | `all_residual` | +0.000 | 56.50% | +0.00% | 28.936 | 1.0 |
| asws | `all_residual` | +0.000 | 53.50% | -3.00% | 27.694 | 0.307456 |
| asws | `all_residual` | +0.001 | 51.50% | -5.00% | 26.232 | 0.098737 |
| asws | `all_residual` | +0.001 | 45.50% | -11.00% | 24.807 | 0.00068 |
| asws | `all_residual` | -0.001 | 50.00% | -6.50% | 35.065 | 0.047031 |
| raw_grad | `full_attn_all` | +0.001 | 53.00% | -3.50% | 25.591 | 0.189247 |

## 3. OOD Generalization Breakdown

| Method | OpenBookQA | HellaSwag | MMLU-57 | OOD Avg |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline** | 46.60% | 58.33% | 43.33% | **49.42%** |
| **ASWS (Ours)** | 46.40% | 58.33% | 42.00% | **48.91%** |
| **Raw 1-Shot Grad** | 46.60% | 57.33% | 43.00% | **48.98%** |
