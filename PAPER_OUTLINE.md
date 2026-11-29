# Makale Özeti ve Sonuç Raporu: ASWS (`paper/main.tex`)

**Overleaf'e Hazır Tam LaTeX Paketi:**
- Ana Makale: [paper/main.tex](file:///c:/Users/Evren/Desktop/Demo_Proje/Hybrid_Weight_Surgery/paper/main.tex)
- Kaynakça: [paper/references.bib](file:///c:/Users/Evren/Desktop/Demo_Proje/Hybrid_Weight_Surgery/paper/references.bib)
- Yayın Grafikleri (PNG + PDF): [paper/figures/](file:///c:/Users/Evren/Desktop/Demo_Proje/Hybrid_Weight_Surgery/paper/figures)

---

## Başlık
**Single-Shot Contrastive Spectral Weight Surgery for Reasoning Enhancement in Small and Hybrid Language Models**

## 4 Ana Bilimsel Katkı
1. **Tek-Seferlik Kapalı-Form Muhakeme Cerrahisi (`ASWS`):** Eğitim epoch'u veya ekstra adaptör parametresi olmadan, yalnızca 250 `ARC-train` örneğinden tek geçişte kalıcı ağırlık güncellemesi (`ARC-test +4.52%` ila `+12.62%`, McNemar $p < 10^{-4}$ – $10^{-6}$).
2. **Sıfır Unutma ile 3 Kademeli OOD Transfer (`N = 1,100`):** `OpenBookQA (500)`, `HellaSwag (300)` ve `MMLU-57 (300)` üzerinde **+2.16% ila +5.40%** OOD ortalama artışı.
3. **Hibrit Gated DeltaNet Keşfi (`Qwen3.5-2B/4B`):** Yalnızca Gated DeltaNet (`linear_attn.out_proj`) katmanlarına ASWS uygulamak `ARC-val`'da **+8.00%** (2B) ve **+8.50%** (4B) artış sağlarken **PPL'yi bile iyileştirdi (`ΔPPL = -0.009`)**. Ayrıca hibrit `Qwen3.5-2B`, aynı boyuttaki saf Transformer `Qwen3-1.7B`'den **2.3x daha fazla** tek-seferlik artış verdi.
4. **Teorik & Teşhis Ablasyonları:** Simetrik ileri-geçiş (`CSWS`) yön körlüğü, ham 1-shot gradyan PPL çöküşü (`370.6` – `440.9M`), kontrastifsiz SFT'nin erken `<eos>` ile CoT çöküşü (`42.5% → 5.0%`) ve `GSM8K-200` lineer rejim sınırı (`49.50% = 49.50%`, %25.7 daha hızlı üretim).

---

## Birleşik 4 Model Ana Tablosu (Faz 1 + Faz 2 GX10)

| Model *(Mimari)* | Yöntem | ARC-test *(1172)* | ΔARC | OBQA *(500)* | MMLU-57 *(300)* | OOD Ort. *(1100)* | PPL ↓ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `Qwen3-0.6B` *(Saf)* | Baseline | 33.36% | — | 34.80% | 32.00% | 36.04% | 21.78 |
| `Qwen3-0.6B` *(Saf)* | Raw 1-Shot Grad | — | — | 28.80% | 28.00% | 32.38% | **370.56** ❌ |
| `Qwen3-0.6B` *(Saf)* | **ASWS (Ours, r=8)** | **40.10%** | **+6.74%** | **39.20%** | **36.33%** | **39.07%** | 22.08 |
| `Qwen3-1.7B` *(Saf)* | Baseline | 41.64% | — | 40.60% | 38.33% | 40.75% | 17.31 |
| `Qwen3-1.7B` *(Saf)* | Raw 1-Shot Grad | 28.67% | -12.97% | — | — | 30.27% | **3877.68** ❌ |
| `Qwen3-1.7B` *(Saf)* | **ASWS (Ours, r=8)** | **46.16%** | **+4.52%** | **41.40%** | **43.67%** | **42.91%** | 19.70 |
| `Qwen3-1.7B` *(Saf)* | LoRA (1-ep AdamW) | 51.88% | +10.24% | 45.00% | 46.33% | 44.89% | 15.25 |
| `Qwen3.5-2B` *(Hibrit 3:1)* | Baseline | 42.24% | — | 36.00% | 38.33% | 40.89% | 11.19 |
| `Qwen3.5-2B` *(Hibrit 3:1)* | Raw Grad (α=0.020) | 42.58% | +0.34% | 33.60% | 34.67% | 36.53% | **440.9M** ❌ |
| `Qwen3.5-2B` *(Hibrit 3:1)* | **ASWS (r=8, α=0.008)** | **52.82%** | **+10.58%** | **43.20%** | **46.33%** | **46.29%** | **12.15** |
| `Qwen3.5-2B` *(Hibrit 3:1)* | **ASWS (r=32, α=0.020)** | **54.86%** | **+12.62%** | **45.20%** | 42.33% | **45.62%** | 16.33 |
| `Qwen3.5-2B` *(Hibrit 3:1)* | LoRA (1-ep AdamW) | 61.35% | +19.11% | 49.40% | 50.67% | 50.02% | 10.99 |
| `Qwen3.5-4B` *(Hibrit 3:1)* | Baseline | 52.22% | — | 41.20% | 43.67% | 47.51% | 9.81 |
| `Qwen3.5-4B` *(Hibrit 3:1)* | Raw 1-Shot Grad | 57.42% | +5.20% | — | — | 46.91% | **68.49** ❌ |
| `Qwen3.5-4B` *(Hibrit 3:1)* | **ASWS (Ours, r=8)** | **63.82%** | **+11.60%** | **48.00%** | **53.33%** | **52.55%** | **10.73** |
| `Qwen3.5-4B` *(Hibrit 3:1)* | LoRA (1-ep AdamW) | 75.68% | +23.46% | 57.80% | 57.00% | 58.60% | 9.84 |
