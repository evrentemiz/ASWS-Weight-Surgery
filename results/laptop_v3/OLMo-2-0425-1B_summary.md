# ASWS Paper Experiment Summary: `c:\Users\Evren\Desktop\Demo_Proje\Hybrid_Weight_Surgery\models\OLMo-2-0425-1B`

- **Architecture:** `is_hybrid=False`, `n_layers=16`, `layers_path=model.layers`
- **Components:** `mlp=16`, `full_attn=16`, `linear_attn=0`
- **ASWS Compute Time:** collect=714.12s + svd=7.6s = **721.72s** (rank=8, ridge=0.2)

## 1. Validation Sweep (ARC-Challenge val)

| Method | Group | Alpha | Acc (%) | Delta | PPL ↓ | McNemar p |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | — | — | **42.00%** | — | 15.049 | — |
| asws | `mlp_all` | +0.001 | 45.00% | +3.00% | 15.171 | 0.210114 |
| asws | `mlp_all` | +0.001 | 46.50% | +4.50% | 15.467 | 0.09314 |
| asws | `mlp_all` | +0.003 | 48.50% | +6.50% | 17.084 | 0.029449 |
| asws | `mlp_all` | +0.005 | 50.00% | +8.00% | 19.251 | 0.016589 |
| asws | `mlp_all` | -0.005 | 32.00% | -10.00% | 20.136 | 0.015134 |
| asws | `full_attn_all` | +0.001 | 45.50% | +3.50% | 15.039 | 0.039062 |
| asws | `full_attn_all` | +0.001 | 45.50% | +3.50% | 15.042 | 0.118469 |
| asws | `full_attn_all` | +0.003 | 47.00% | +5.00% | 15.106 | 0.063915 |
| asws | `full_attn_all` | +0.005 | 47.00% | +5.00% | 15.207 | 0.087159 |
| asws | `full_attn_all` | -0.005 | 34.00% | -8.00% | 15.055 | 0.044047 |
| asws | `all_residual` | +0.001 | 46.00% | +4.00% | 15.173 | 0.096252 |
| asws | `all_residual` | +0.001 | 46.00% | +4.00% | 15.503 | 0.168638 |
| asws | `all_residual` | +0.003 | 48.00% | +6.00% | 17.262 | 0.050102 |
| asws | `all_residual` | +0.005 | 48.00% | +6.00% | 19.861 | 0.072951 |
| asws | `all_residual` | -0.005 | 29.00% | -13.00% | 20.438 | 0.000862 |
| raw_grad | `mlp_all` | +0.005 | 43.50% | +1.50% | 71.898 | 0.815121 |

## 2. ASWS vs. 1-Epoch Pairwise LoRA Comparison

- **LoRA Training:** 141.5s, trainable_params=1,310,720, avg_loss=0.97
- **ASWS Setup:** 721.72s, best=`mlp_all` (α=+0.005)

| Method | Time (s) | ARC-val (%) | PPL ↓ | ARC-test (%) | OOD Avg (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | 0.0 | 42.00% | 15.049 | 42.49 | 44.0 |
| **ASWS (Ours)** | **721.72** | **50.00%** | 19.251 | 48.72 | 45.49 |
| **LoRA (1-ep)** | 141.5 | 48.00% | 15.015 | 46.5 | 45.62 |

## 3. OOD Generalization Breakdown

| Method | OpenBookQA | HellaSwag | MMLU-57 | OOD Avg |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline** | 40.00% | 54.33% | 37.67% | **44.00%** |
| **ASWS (Ours)** | 44.80% | 53.00% | 38.67% | **45.49%** |
| **Raw 1-Shot Grad** | 43.00% | 53.00% | 36.00% | **44.00%** |
| **LoRA (1-ep)** | 42.20% | 54.33% | 40.33% | **45.62%** |
