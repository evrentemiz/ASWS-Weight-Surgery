# ASWS: Single-Shot Contrastive Spectral Weight Surgery

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24659646.svg)](https://doi.org/10.5281/zenodo.24659646)

Official code, experimental results, and paper manuscript for:
**"Single-Shot Contrastive Spectral Weight Surgery for Reasoning Enhancement in Small and Hybrid Language Models"**

- **Preprint (Zenodo DOI):** [10.5281/zenodo.24659646](https://doi.org/10.5281/zenodo.24659646)
- **Paper (English PDF):** [`paper/ASWS_Paper_EN.pdf`](paper/ASWS_Paper_EN.pdf)
- **Paper (Turkish PDF):** [`paper/ASWS_Makale_TR.pdf`](paper/ASWS_Makale_TR.pdf)
- **LaTeX Source (Overleaf / arXiv):** [`paper/main.tex`](paper/main.tex)
- **Repository:** `https://github.com/evrentemiz/ASWS-Weight-Surgery`

---

## Key Highlights

- **Single-Shot Closed-Form Weight Editing:** Computes a permanent update $\Delta W_\ell = \alpha \cdot \operatorname{SVD}_k\!\big(G_\ell (C_\ell + \lambda_\ell I)^{-1}\big)$ from 250 `ARC-Challenge` training examples in a single deterministic pass—**zero training epochs, zero optimizer states**, and instant post-hoc $(\alpha, k)$ re-scaling.
- **Consistent Scaling & Positive OOD Transfer:** Across `Qwen3-0.6B`, `Qwen3-1.7B`, `Qwen3.5-2B`, and `Qwen3.5-4B`, ASWS improves unseen `ARC-Challenge test` ($N=1,172$) by **+4.52% to +12.62%** ($p < 10^{-4}$ to $p < 10^{-6}$) and 3-tier macro OOD average (`OpenBookQA`, `HellaSwag`, `MMLU`, $N=1,100$) by **+2.16% to +5.40%**, while covariance whitening preserves perplexity stability across step sizes.
- **Hybrid Gated DeltaNet Decomposition:** Within 3:1 hybrid `Qwen3.5` models, editing Gated DeltaNet `linear_attn.out_proj` layers alone improves `ARC-val` by **+8.00%** (2B) and **+8.50%** (4B) with negligible perplexity drift ($\Delta\mathrm{PPL} = -0.009$).

## Summary of Main Results

| Model (Architecture) | Method | ARC-test (1,172) | $\Delta$ARC | OOD Avg (1,100) | PPL $\downarrow$ |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `Qwen3-0.6B` (Pure) | Baseline | 33.36% | — | 36.04% | 21.78 |
| `Qwen3-0.6B` (Pure) | **ASWS (Ours, k=8)** | **40.10%** | **+6.74%** | **39.07%** | 22.45 |
| `Qwen3-1.7B` (Pure) | Baseline | 41.64% | — | 40.75% | 17.31 |
| `Qwen3-1.7B` (Pure) | **ASWS (Ours, k=8)** | **46.16%** | **+4.52%** | **42.91%** | 19.70 |
| `Qwen3.5-2B` (Hybrid 3:1) | Baseline | 42.24% | — | 40.89% | 11.19 |
| `Qwen3.5-2B` (Hybrid 3:1) | **ASWS (Ours, k=8)** | **52.82%** | **+10.58%** | **46.29%** | **12.15** |
| `Qwen3.5-2B` (Hybrid 3:1) | **ASWS (Ours, k=32)** | **54.86%** | **+12.62%** | **45.62%** | 16.33 |
| `Qwen3.5-4B` (Hybrid 3:1) | Baseline | 52.22% | — | 47.51% | 9.81 |
| `Qwen3.5-4B` (Hybrid 3:1) | **ASWS (Ours, k=8)** | **63.82%** | **+11.60%** | **52.55%** | **10.73** |

---

## Quickstart Reproduction

### Single Model (Laptop / Workstation GPU)
```bash
pip install -r requirements_gx10.txt
python src/asws_runner.py \
  --model Qwen/Qwen3.5-2B \
  --n_train 250 --val_limit 200 \
  --rank 8 --ridge 0.2 \
  --alphas "0.003,0.005,0.008,-0.005" \
  --eval_test --eval_ood --compare_lora --hybrid_ablation \
  --out_dir results/paper_runs
```

### Full ASUS Ascent GX10 Suite
```bash
bash run_gx10_suite.sh
```

### Regenerate Paper Figures
```bash
python src/generate_paper_figures.py
```

---

## Repository Structure

- `src/arch_utils.py`: Universal model loader and hybrid layer discovery (`mlp.down_proj`, `self_attn.o_proj`, `linear_attn.out_proj`).
- `src/asws_runner.py`: Unified experiment runner (ASWS, Raw 1-Shot Grad, OOD suite, McNemar tests, LoRA comparison).
- `src/lora_baseline.py`: Pure-PyTorch pairwise LoRA baseline.
- `src/generate_paper_figures.py`: Generates all 4 figures directly from `results/` JSON files.
- `src/build_paper_pdfs.py`: Builds `ASWS_Paper_EN.pdf` and `ASWS_Makale_TR.pdf`.
- `results/`: Complete verified JSON logs across all 4 models and diagnostic ablations.
- `paper/`: LaTeX source (`main.tex`, `references.bib`), 300-DPI figures, and compiled PDFs.

---

## Authors

- **Evren Temiz**\* (`evrentemiz@gmail.com`) — ORCID: [0000-0003-1961-0899](https://orcid.org/0000-0003-1961-0899)
- **Tuncay Yilmaz** (`tuncayyilmaz28@gmail.com`) — ORCID: [0009-0009-3149-6532](https://orcid.org/0009-0009-3149-6532)
- **Turan Turkmen** (`turanturkmen@gmail.com`) — ORCID: [0000-0001-7910-0642](https://orcid.org/0000-0001-7910-0642)

*Affiliation:* Ministry of National Education, Türkiye

## Citation

```bibtex
@misc{temiz2026asws,
  title={Single-Shot Contrastive Spectral Weight Surgery for Reasoning Enhancement in Small and Hybrid Language Models},
  author={Temiz, Evren and Yilmaz, Tuncay and Turkmen, Turan},
  year={2026},
  publisher={Zenodo},
  doi={10.5281/zenodo.24659646},
  url={https://doi.org/10.5281/zenodo.24659646},
  howpublished={\url{https://github.com/evrentemiz/ASWS-Weight-Surgery}}
}
```
