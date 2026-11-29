# ASWS Paper Experiment Summary: `Qwen/Qwen3-1.7B`

- **Architecture:** `is_hybrid=False`, `n_layers=28`, `layers_path=model.layers`
- **Components:** `mlp=28`, `full_attn=28`, `linear_attn=0`
- **ASWS Compute Time:** collect=232.84s + svd=110.9s = **343.74s** (rank=8, ridge=0.2)

## 1. Validation Sweep (ARC-Challenge val)

| Method | Group | Alpha | Acc (%) | Delta | PPL ↓ | McNemar p |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | — | — | **41.00%** | — | 17.314 | — |
| asws | `mlp_all` | +0.003 | 42.50% | +1.50% | 19.308 | 0.728332 |
| asws | `mlp_all` | +0.005 | 44.50% | +3.50% | 21.548 | 0.310505 |
| asws | `mlp_all` | +0.008 | 43.50% | +2.50% | 26.27 | 0.47313 |
| asws | `mlp_all` | -0.005 | 33.50% | -7.50% | 17.987 | 0.067445 |
| asws | `full_attn_all` | +0.003 | 41.50% | +0.50% | 17.671 | 1.0 |
| asws | `full_attn_all` | +0.005 | 43.50% | +2.50% | 17.903 | 0.458258 |
| asws | `full_attn_all` | +0.008 | 42.50% | +1.50% | 18.337 | 0.711071 |
| asws | `full_attn_all` | -0.005 | 33.00% | -8.00% | 16.885 | 0.032839 |
| asws | `all_residual` | +0.003 | 44.50% | +3.50% | 19.697 | 0.324009 |
| asws | `all_residual` | +0.005 | 43.00% | +2.00% | 22.48 | 0.607591 |
| asws | `all_residual` | +0.008 | 43.00% | +2.00% | 29.45 | 0.617719 |
| asws | `all_residual` | -0.005 | 34.50% | -6.50% | 17.72 | 0.085433 |
| raw_grad | `all_residual` | +0.003 | 31.50% | -9.50% | 3877.677 | 0.044829 |

## 2. ASWS vs. 1-Epoch Pairwise LoRA Comparison

- **LoRA Training:** 45.62s, trainable_params=2,752,512, avg_loss=1.1981
- **ASWS Setup:** 343.74s, best=`all_residual` (α=+0.003)

| Method | Time (s) | ARC-val (%) | PPL ↓ | ARC-test (%) | OOD Avg (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | 0.0 | 41.00% | 17.314 | 41.64 | 40.75 |
| **ASWS (Ours)** | **343.74** | **44.50%** | 19.697 | 46.16 | 42.91 |
| **LoRA (1-ep)** | 45.62 | 50.00% | 15.252 | 51.88 | 44.89 |

## 3. OOD Generalization Breakdown

| Method | OpenBookQA | HellaSwag | MMLU-57 | OOD Avg |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline** | 40.60% | 43.33% | 38.33% | **40.75%** |
| **ASWS (Ours)** | 41.40% | 43.67% | 43.67% | **42.91%** |
| **LoRA (1-ep)** | 45.00% | 43.33% | 46.33% | **44.89%** |
