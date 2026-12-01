# ASWS Paper Experiment Summary: `Qwen/Qwen3.5-4B`

- **Architecture:** `is_hybrid=True`, `n_layers=32`, `layers_path=model.layers`
- **Components:** `mlp=32`, `full_attn=8`, `linear_attn=24`
- **ASWS Compute Time:** collect=199.93s + svd=10.62s = **210.55s** (rank=8, ridge=0.2)

## 1. Validation Sweep (ARC-Challenge val)

| Method | Group | Alpha | Acc (%) | Delta | PPL ↓ | McNemar p |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | — | — | **55.50%** | — | 9.806 | — |
| asws | `linear_attn_all` | +0.003 | 61.50% | +6.00% | 9.804 | 0.016901 |
| asws | `linear_attn_all` | +0.005 | 62.00% | +6.50% | 9.792 | 0.010622 |
| asws | `linear_attn_all` | +0.008 | 64.00% | +8.50% | 9.804 | 0.000911 |
| asws | `linear_attn_all` | -0.005 | 35.00% | -20.50% | 9.828 | 0.0 |
| raw_grad | `linear_attn_all` | +0.008 | 29.00% | -26.50% | 44.682 | 0.0 |

## 3. OOD Generalization Breakdown

| Method | OpenBookQA | HellaSwag | MMLU-57 | OOD Avg |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline** | 41.20% | 57.67% | 43.67% | **47.51%** |
| **ASWS (Ours)** | 47.00% | 57.33% | 52.00% | **52.11%** |
| **Raw 1-Shot Grad** | 28.80% | 36.00% | 29.33% | **31.38%** |
