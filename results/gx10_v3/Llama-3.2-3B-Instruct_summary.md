# ASWS Paper Experiment Summary: `unsloth/Llama-3.2-3B-Instruct`

- **Architecture:** `is_hybrid=False`, `n_layers=28`, `layers_path=model.layers`
- **Components:** `mlp=28`, `full_attn=28`, `linear_attn=0`
- **ASWS Compute Time:** collect=677.17s + svd=38.68s = **715.85s** (rank=8, ridge=0.2)

## 1. Validation Sweep (ARC-Challenge val)

| Method | Group | Alpha | Acc (%) | Delta | PPL ↓ | McNemar p |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | — | — | **45.00%** | — | 18.387 | — |
| asws | `mlp_all` | +0.003 | 51.00% | +6.00% | 18.384 | 0.072951 |
| asws | `mlp_all` | +0.005 | 53.00% | +8.00% | 18.399 | 0.01952 |
| asws | `mlp_all` | +0.008 | 53.00% | +8.00% | 18.554 | 0.025896 |
| asws | `mlp_all` | -0.005 | 30.50% | -14.50% | 18.72 | 5.7e-05 |
| asws | `full_attn_all` | +0.003 | 51.50% | +6.50% | 18.407 | 0.035082 |
| asws | `full_attn_all` | +0.005 | 51.00% | +6.00% | 18.419 | 0.057613 |
| asws | `full_attn_all` | +0.008 | 52.50% | +7.50% | 18.451 | 0.023703 |
| asws | `full_attn_all` | -0.005 | 35.50% | -9.50% | 18.423 | 0.009399 |
| asws | `all_residual` | +0.003 | 51.50% | +6.50% | 18.406 | 0.059584 |
| asws | `all_residual` | +0.005 | 54.50% | +9.50% | 18.51 | 0.006609 |
| asws | `all_residual` | +0.008 | 54.50% | +9.50% | 18.879 | 0.007943 |
| asws | `all_residual` | -0.005 | 31.00% | -14.00% | 18.804 | 0.000394 |
| raw_grad | `all_residual` | +0.005 | 26.50% | -18.50% | 5430.709 | 7.4e-05 |

## 2. ASWS vs. 1-Epoch Pairwise LoRA Comparison

- **LoRA Training:** 66.2s, trainable_params=3,899,392, avg_loss=0.9256
- **ASWS Setup:** 715.85s, best=`all_residual` (α=+0.005)

| Method | Time (s) | ARC-val (%) | PPL ↓ | ARC-test (%) | OOD Avg (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | 0.0 | 45.00% | 18.387 | 45.14 | 47.18 |
| **ASWS (Ours)** | **715.85** | **54.50%** | 18.51 | 52.99 | 48.6 |
| **LoRA (1-ep)** | 66.2 | 59.00% | 17.993 | 59.73 | 53.16 |

## 3. OOD Generalization Breakdown

| Method | OpenBookQA | HellaSwag | MMLU-57 | OOD Avg |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline** | 43.20% | 57.33% | 41.00% | **47.18%** |
| **ASWS (Ours)** | 45.80% | 57.67% | 42.33% | **48.60%** |
| **LoRA (1-ep)** | 53.80% | 59.67% | 46.00% | **53.16%** |
