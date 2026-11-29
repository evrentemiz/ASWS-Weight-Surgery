# ASWS Paper Experiment Summary: `C:\Users\Evren\Desktop\Demo_Proje\Hybrid_Weight_Surgery\models\Qwen3-0.6B`

- **Architecture:** `is_hybrid=False`, `n_layers=28`, `layers_path=model.layers`
- **Components:** `mlp=28`, `full_attn=28`, `linear_attn=0`
- **ASWS Compute Time:** collect=124.76s + svd=14.35s = **139.11s** (rank=8, ridge=0.2)

## 1. Validation Sweep (ARC-Challenge val)

| Method | Group | Alpha | Acc (%) | Delta | PPL ↓ | McNemar p |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | — | — | **36.00%** | — | 21.781 | — |
| asws | `mlp_all` | +0.003 | 40.50% | +4.50% | 22.082 | 0.175465 |
| asws | `mlp_all` | +0.005 | 41.00% | +5.00% | 22.433 | 0.132498 |
| asws | `mlp_all` | -0.005 | 29.00% | -7.00% | 22.206 | 0.070394 |
| raw_grad | `mlp_all` | +0.005 | 34.50% | -1.50% | 370.56 | 0.794844 |

## 2. ASWS vs. 1-Epoch Pairwise LoRA Comparison

- **LoRA Training:** 403.98s, trainable_params=917,504, avg_loss=1.2203
- **ASWS Setup:** 139.11s, best=`mlp_all` (α=+0.005)

| Method | Time (s) | ARC-val (%) | PPL ↓ | ARC-test (%) | OOD Avg (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | 0.0 | 36.00% | 21.781 | — | 36.78 |
| **ASWS (Ours)** | **139.11** | **41.00%** | 22.433 | — | 39.78 |
| **LoRA (1-ep)** | 403.98 | 40.00% | 21.032 | — | 38.55 |

## 3. OOD Generalization Breakdown

| Method | OpenBookQA | HellaSwag | MMLU-57 | OOD Avg |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline** | 39.00% | 40.67% | 30.67% | **36.78%** |
| **ASWS (Ours)** | 40.00% | 42.00% | 37.33% | **39.78%** |
| **LoRA (1-ep)** | 41.00% | 41.33% | 33.33% | **38.55%** |
