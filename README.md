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

- **Cross-Family Single-Shot Discriminative Surgery:** Across **6 of 7 models spanning 4 families** (`Qwen3-0.6B/1.7B`, AI2 reordered-norm `OLMo-2-1B`, Meta `Llama-3.2-3B-Instruct`, `Qwen3.5-2B/4B`), ASWS computed in one pass from 250 `ARC-Challenge` training examples improves unseen `ARC-Challenge test` ($N=1,172$) by **+4.52% to +12.62%** ($p < 10^{-4}$ to $p < 10^{-6}$)—beating 1-epoch LoRA on `ARC-test` for both `Qwen3-0.6B` and `OLMo-2-1B`, and outperforming inference-time Contextual Calibration and DC-PMI with zero runtime overhead—while raising 3-tier macro OOD average ($N=1,100$) by **+1.42% to +5.40%** (random rank-8 controls: `-0.26%` to `+0.51%`).
- **Full Test Verification of Gated DeltaNet Editability:** Editing *only* `linear_attn.out_proj` delivers **+9.38%** ARC-test (**+4.00%** OOD, PPL `11.19 -> 11.18`) on `Qwen3.5-2B` and **+10.49%** ARC-test (**+4.60%** OOD, PPL `9.81 -> 9.80`) on `Qwen3.5-4B`, while Raw Grad collapses `-24.23%` (`PPL=44.68`).
- **Peak VRAM Parity, GPU `svd_lowrank` Speed & 3-Subset Stability:** GPU `svd_lowrank` runs spectral decomposition in `2.4s–32.0s` at Peak GPU VRAM parity with 1-epoch LoRA on unified GX10 benchmarks; across 3 identical 250-example subsets on `Qwen3.5-2B`, ASWS scores `52.99 ± 0.34%` ARC-test and `46.30 ± 0.11%` OOD Avg (vs. LoRA `58.33 ± 0.79%` / `48.62 ± 0.48%`).
- **Post-Sublayer RMSNorm Falsification & Operating Limits:** Strong gains on `OLMo-2-1B` (`+6.23%`, reordered post-sublayer RMSNorm $x + \mathrm{RMSNorm}(F(x))$ without pre-norm) rule out post-sublayer RMSNorm alone behind muted gains on multimodal sandwich-norm `Gemma-3-4B-it` (`+1.03%`), while `GSM8K-200` (`49.50% -> 49.50%`, `-25.7%` latency) delineates the nonlinear CoT limit.

## Summary of Main Results

| Model (Family / Norm) | Method | ARC-test (1,172) | $\Delta$ARC | OOD Avg (1,100) | PPL $\downarrow$ |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `Qwen3-0.6B` (Pre-Norm) | Baseline | 33.19% | — | 35.93% | 21.83 |
| `Qwen3-0.6B` (Pre-Norm) | **ASWS (Ours, k=8)** | **40.02%** | **+6.83%** | **38.42%** | 22.38 |
| `Qwen3-0.6B` (Pre-Norm) | LoRA (r=8, 1-ep) | 39.16% | +5.97% | 37.51% | 21.09 |
| `Qwen3-1.7B` (Pre-Norm) | Baseline | 41.64% | — | 40.75% | 17.31 |
| `Qwen3-1.7B` (Pre-Norm) | **ASWS (Ours, k=8)** | **46.16%** | **+4.52%** | **42.91%** | 19.70 |
| `OLMo-2-1B` (AI2 Reordered Norm) | Baseline | 42.49% | — | 44.00% | 15.05 |
| `OLMo-2-1B` (AI2 Reordered Norm) | **ASWS (Ours, k=8)** | **48.72%** | **+6.23%** | **45.49%** | 19.25 |
| `OLMo-2-1B` (AI2 Reordered Norm) | LoRA (r=8, 1-ep) | 46.50% | +4.01% | 45.62% | 15.02 |
| `Llama-3.2-3B` (Meta Pre-Norm) | Baseline | 45.14% | — | 47.18% | 18.39 |
| `Llama-3.2-3B` (Meta Pre-Norm) | **ASWS (Ours, k=8)** | **52.99%** | **+7.85%** | **48.60%** | **18.51** |
| `Qwen3.5-2B` (Hybrid 3:1) | Baseline | 42.24% | — | 40.89% | 11.19 |
| `Qwen3.5-2B` (Hybrid 3:1) | **ASWS DeltaNet-Only (k=8)** | **51.62%** | **+9.38%** | **44.89%** | **11.18** |
| `Qwen3.5-2B` (Hybrid 3:1) | **ASWS (Ours, k=8)** | **52.82%** | **+10.58%** | **46.29%** | 12.15 |
| `Qwen3.5-2B` (Hybrid 3:1) | **ASWS (Ours, k=32)** | **54.86%** | **+12.62%** | **45.62%** | 16.33 |
| `Qwen3.5-4B` (Hybrid 3:1) | Baseline | 52.22% | — | 47.51% | 9.81 |
| `Qwen3.5-4B` (Hybrid 3:1) | **ASWS DeltaNet-Only (k=8)** | **62.71%** | **+10.49%** | **52.11%** | **9.80** |
| `Qwen3.5-4B` (Hybrid 3:1) | **ASWS (Ours, k=8)** | **63.82%** | **+11.60%** | **52.55%** | 10.73 |
| `Gemma-3-4B-it` (Google Sandwich-Norm) | Baseline | 56.14% | — | 49.42% | 29.68 |
| `Gemma-3-4B-it` (Google Sandwich-Norm) | ASWS (`full_attn`, α=0.0006) | 57.17% | +1.03% | 48.91% | 30.15 |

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
- `results/`: Complete verified JSON logs across all 7 models and diagnostic ablations.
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
