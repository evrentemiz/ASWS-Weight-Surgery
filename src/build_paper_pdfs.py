from __future__ import annotations

"""
Generate full publication-grade English and Turkish academic PDFs (v3, 1-to-1 parity with paper/main.tex):
  - paper/ASWS_Paper_EN.pdf
  - paper/ASWS_Makale_TR.pdf

Embeds all 4 300-DPI PNG figures as base64 data URIs so rendering is 100% offline
and renders via headless Google Chrome (or Microsoft Edge fallback).
"""

import base64
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
PAPER_DIR = ROOT / "paper"
FIG_DIR = PAPER_DIR / "figures"

CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def load_b64_img(name: str) -> str:
    p = FIG_DIR / f"{name}.png"
    raw = p.read_bytes()
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


COMMON_CSS = r"""
@page {
  size: A4;
  margin: 18mm 17mm 19mm 17mm;
  @bottom-center {
    content: counter(page);
    font-family: "DejaVu Sans", Arial, sans-serif;
    font-size: 8.5pt;
    color: #555;
  }
}
* {
  box-sizing: border-box;
}
body {
  font-family: Georgia, "Times New Roman", serif;
  font-size: 10.1pt;
  line-height: 1.48;
  color: #1a1a1a;
  margin: 0;
  padding: 0;
}
header.paper-header {
  text-align: center;
  margin-bottom: 14pt;
  padding-bottom: 10pt;
  border-bottom: 1.5pt solid #222;
}
h1.paper-title {
  font-size: 15.8pt;
  line-height: 1.25;
  margin: 0 0 8pt 0;
  color: #111;
}
.author-block {
  font-family: "DejaVu Sans", Arial, sans-serif;
  font-size: 9.4pt;
  color: #333;
}
.author-block .affil {
  font-size: 8.4pt;
  color: #555;
  margin-top: 2pt;
}
.abstract-box {
  background: #f6f8fa;
  border-left: 3pt solid #0072B2;
  padding: 9pt 12pt;
  margin: 0 0 14pt 0;
  font-size: 9.3pt;
  line-height: 1.44;
  break-inside: avoid;
}
.abstract-box .abs-title {
  font-family: "DejaVu Sans", Arial, sans-serif;
  font-weight: bold;
  font-size: 9.5pt;
  text-transform: uppercase;
  letter-spacing: 0.4pt;
  color: #0072B2;
  margin-bottom: 4pt;
}
h2 {
  font-family: "DejaVu Sans", Arial, sans-serif;
  font-size: 11.9pt;
  color: #111;
  margin: 14pt 0 6pt 0;
  padding-bottom: 2pt;
  border-bottom: 0.75pt solid #d0d7de;
  break-after: avoid;
}
h3 {
  font-family: "DejaVu Sans", Arial, sans-serif;
  font-size: 10.4pt;
  color: #222;
  margin: 10pt 0 4pt 0;
  break-after: avoid;
}
p {
  margin: 0 0 7pt 0;
  text-align: justify;
}
ul, ol {
  margin: 4pt 0 8pt 0;
  padding-left: 18pt;
}
li {
  margin-bottom: 3.5pt;
  text-align: justify;
}
code {
  font-family: Consolas, "Courier New", monospace;
  font-size: 8.7pt;
  background: #f2f4f7;
  padding: 0.5pt 2.5pt;
  border-radius: 2pt;
}
.prop-box {
  background: #fbfbfc;
  border: 0.8pt solid #cbd5e1;
  border-left: 3pt solid #334155;
  padding: 8pt 11pt;
  margin: 8pt 0 10pt 0;
  font-size: 9.5pt;
  break-inside: avoid;
}
.eq-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 7pt 0 9pt 0;
  padding: 4pt 8pt;
  background: #fafbfc;
  border-radius: 3pt;
  break-inside: avoid;
}
.eq-body {
  flex: 1;
  text-align: center;
  font-family: "Cambria Math", Georgia, serif;
  font-size: 10.1pt;
}
.eq-body sub, .eq-body sup, .prop-box sub, .prop-box sup, p sub, p sup, li sub, li sup, .abstract-box sub, .abstract-box sup {
  font-size: 72%;
  line-height: 0;
  position: relative;
  vertical-align: baseline;
}
.eq-body sup, .prop-box sup, p sup, li sup, .abstract-box sup { top: -0.42em; }
.eq-body sub, .prop-box sub, p sub, li sub, .abstract-box sub { bottom: -0.22em; }
.math-nowrap {
  white-space: nowrap;
  display: inline-block;
}
.eq-num {
  font-family: "DejaVu Sans", Arial, sans-serif;
  font-size: 9pt;
  color: #444;
  min-width: 28pt;
  text-align: right;
}
.table-wrap {
  margin: 9pt 0 11pt 0;
  break-inside: avoid;
}
.table-compact {
  margin: 6pt 0 8pt 0;
  break-inside: avoid;
}
.table-compact .table-caption {
  font-size: 8.0pt;
  margin-bottom: 3pt;
  line-height: 1.28;
}
.table-compact table {
  font-size: 6.9pt;
  line-height: 1.18;
}
.table-compact th, .table-compact td {
  padding: 1.85pt 2.8pt;
}
.table-compact code {
  font-size: 7.3pt;
  padding: 0 2pt;
}
.table-caption {
  font-family: "DejaVu Sans", Arial, sans-serif;
  font-size: 8.4pt;
  color: #222;
  margin-bottom: 4pt;
  line-height: 1.35;
}
table {
  width: 100%;
  border-collapse: collapse;
  font-family: "DejaVu Sans", Arial, sans-serif;
  font-size: 7.4pt;
  table-layout: auto;
}
thead tr {
  border-top: 1.4pt solid #111;
  border-bottom: 0.9pt solid #111;
}
tbody tr:last-child {
  border-bottom: 1.4pt solid #111;
}
tr.group-sep td {
  border-top: 0.6pt solid #bbb;
}
th, td {
  padding: 2.9pt 3.2pt;
  text-align: center;
  vertical-align: middle;
}
th:first-child, td:first-child,
th.left, td.left {
  text-align: left;
}
.best {
  font-weight: bold;
  color: #005a8f;
}
.bad {
  color: #b42318;
  font-weight: bold;
}
figure {
  margin: 10pt 0 12pt 0;
  text-align: center;
  break-inside: avoid;
}
figure img {
  width: 100%;
  max-width: 100%;
  height: auto;
  border: 0.4pt solid #e2e8f0;
}
figure.narrow img {
  width: 84%;
}
figcaption {
  font-family: "DejaVu Sans", Arial, sans-serif;
  font-size: 8.3pt;
  color: #333;
  text-align: justify;
  margin-top: 4pt;
  line-height: 1.35;
}
.refs {
  font-size: 8.4pt;
  line-height: 1.38;
  padding-left: 18pt;
}
.refs li {
  margin-bottom: 3pt;
  text-align: left;
}
"""


REFS_HTML = r"""
<ol class="refs">
  <li>Amari, S. (1998). Natural Gradient Works Efficiently in Learning. <i>Neural Computation</i>, 10(2), 251&ndash;276.</li>
  <li>Clark, P., Cowhey, I., Etzioni, O., Khot, T., Sabharwal, A., Schoenick, C., &amp; Tafjord, O. (2018). Think you have Solved Question Answering? Try ARC, the AI2 Reasoning Challenge. <i>arXiv preprint arXiv:1803.05457</i>.</li>
  <li>Cobbe, K., Kosaraju, V., Bavarian, M., Chen, M., Jun, H., Kaiser, L., Plappert, M., Tworek, J., Hilton, J., Nakano, R., Hesse, C., &amp; Schulman, J. (2021). Training Verifiers to Solve Math Word Problems. <i>arXiv preprint arXiv:2110.14168</i>.</li>
  <li>Fang, J., Jiang, H., Wang, K., Ma, Y., Wang, X., He, X., &amp; Chua, T.-S. (2025). AlphaEdit: Null-Space Constrained Knowledge Editing for Language Models. <i>International Conference on Learning Representations (ICLR)</i>.</li>
  <li>Gemma Team (2025). Gemma 3 Technical Report. <i>arXiv preprint arXiv:2503.19786</i>.</li>
  <li>George, T., Laurent, C., Bouthillier, X., Ballas, N., &amp; Vincent, P. (2018). Fast Approximate Natural Gradient Descent in a Kronecker-factored Eigenbasis. <i>Advances in Neural Information Processing Systems (NeurIPS)</i>.</li>
  <li>Grattafiori, A., Dubey, A., Jauhri, A., Pandey, A., Kadian, A., et al. (2024). The Llama 3 Herd of Models. <i>arXiv preprint arXiv:2407.21783</i>.</li>
  <li>Hendrycks, D., Burns, C., Basart, S., Zou, A., Mazeika, M., Song, D., &amp; Steinhardt, J. (2021). Measuring Massive Multitask Language Understanding. <i>International Conference on Learning Representations (ICLR)</i>.</li>
  <li>Holtzman, A., West, P., Shwartz, V., Choi, Y., &amp; Zettlemoyer, L. (2021). Surface Form Competition: Why the Highest Probability Answer Isn't Always Right. <i>Conference on Empirical Methods in Natural Language Processing (EMNLP)</i>.</li>
  <li>Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., &amp; Chen, W. (2022). LoRA: Low-Rank Adaptation of Large Language Models. <i>International Conference on Learning Representations (ICLR)</i>.</li>
  <li>Martens, J., &amp; Grosse, R. (2015). Optimizing Neural Networks with Kronecker-factored Approximate Curvature. <i>International Conference on Machine Learning (ICML)</i>.</li>
  <li>Meng, K., Bau, D., Andonian, A., &amp; Belinkov, Y. (2022). Locating and Editing Factual Associations in GPT. <i>Advances in Neural Information Processing Systems (NeurIPS)</i>.</li>
  <li>Meng, K., Sharma, A. S., Andonian, A., Belinkov, Y., &amp; Bau, D. (2023). Mass-Editing Memory in a Transformer. <i>International Conference on Learning Representations (ICLR)</i>.</li>
  <li>Mihaylov, T., Clark, P., Khot, T., &amp; Sabharwal, A. (2018). Can a Suit of Armor Conduct Electricity? A New Dataset for Open Book Question Answering. <i>Conference on Empirical Methods in Natural Language Processing (EMNLP)</i>.</li>
  <li>Panickssery, N., Gabrieli, N., Schulz, J., Tong, M., Hubinger, E., &amp; Turner, A. M. (2024). Steering Llama 2 via Contrastive Activation Addition. <i>arXiv preprint arXiv:2312.06681</i>.</li>
  <li>Qwen Team (2025). Qwen3 Technical Report. <i>arXiv preprint arXiv:2505.09388</i>.</li>
  <li>Qwen Team (2026). Qwen3.5: Towards Native Multimodal Agents. <code>https://qwenlm.github.io/blog/qwen3.5/</code> (Hybrid 3:1 Gated DeltaNet documentation: <code>https://huggingface.co/docs/transformers/model_doc/qwen3_5</code>).</li>
  <li>Rafailov, R., Sharma, A., Mitchell, E., Manning, C. D., Ermon, S., &amp; Finn, C. (2023). Direct Preference Optimization: Your Language Model is Secretly a Reward Model. <i>Advances in Neural Information Processing Systems (NeurIPS)</i>.</li>
  <li>Sharma, P., Ash, J. T., &amp; Misra, D. (2024). The Truth is in There: Improving Reasoning in Language Models with Layer-Selective Rank Reduction. <i>International Conference on Learning Representations (ICLR)</i>.</li>
  <li>Takehi, R., Teoh, J., Zhang, A., &amp; Khattab, O. (2026). Sparks of Weight-Space Programming: LLMs Can Natively Read and Write Neural Network Weights. <code>https://rikiyat.github.io/blog/weight-space-programming/</code>.</li>
  <li>Team OLMo, Walsh, P., Soldaini, L., Groeneveld, D., Lo, K., Arora, S., Bhagia, A., Gu, Y., Huang, S., Jordan, M., et al. (2025). 2 OLMo 2 Furious. <i>arXiv preprint arXiv:2501.00656</i>.</li>
  <li>Wang, X., Zheng, Y., Wan, Z., &amp; Zhang, M. (2025). SVD-LLM: Truncation-aware Singular Value Decomposition for Large Language Model Compression. <i>International Conference on Learning Representations (ICLR)</i>.</li>
  <li>Yang, S., Kautz, J., &amp; Hatamizadeh, A. (2025). Gated Delta Networks: Improving Mamba2 with Delta Rule. <i>International Conference on Learning Representations (ICLR)</i>.</li>
  <li>Zellers, R., Holtzman, A., Bisk, Y., Farhadi, A., &amp; Choi, Y. (2019). HellaSwag: Can a Machine Really Finish Your Sentence? <i>Proceedings of the Association for Computational Linguistics (ACL)</i>.</li>
  <li>Zhao, T. Z., Wallace, E., Feng, S., Klein, D., &amp; Singh, S. (2021). Calibrate Before Use: Improving Few-Shot Performance of Language Models. <i>International Conference on Machine Learning (ICML)</i>.</li>
</ol>
"""


def build_english_html(imgs: dict[str, str]) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>ASWS Paper v3 (English)</title>
<style>{COMMON_CSS}</style>
</head>
<body>

<header class="paper-header">
  <h1 class="paper-title">Single-Shot Contrastive Spectral Weight Surgery for Reasoning Enhancement in Small and Hybrid Language Models</h1>
  <div class="author-block">
    <div style="display:flex; justify-content:center; gap:20pt; margin-bottom:4pt; font-size:9.1pt;">
      <div>
        <div><strong>Evren Temiz<sup>*</sup></strong></div>
        <div style="font-size:7.9pt;"><a href="mailto:evrentemiz@gmail.com" style="color:#333; text-decoration:none;">evrentemiz@gmail.com</a></div>
        <div style="font-size:7.6pt;"><a href="https://orcid.org/0000-0003-1961-0899" style="color:#005a8f; text-decoration:none;">ORCID: 0000-0003-1961-0899</a></div>
      </div>
      <div>
        <div><strong>Tuncay Yilmaz</strong></div>
        <div style="font-size:7.9pt;"><a href="mailto:tuncayyilmaz28@gmail.com" style="color:#333; text-decoration:none;">tuncayyilmaz28@gmail.com</a></div>
        <div style="font-size:7.6pt;"><a href="https://orcid.org/0009-0009-3149-6532" style="color:#005a8f; text-decoration:none;">ORCID: 0009-0009-3149-6532</a></div>
      </div>
      <div>
        <div><strong>Turan Turkmen</strong></div>
        <div style="font-size:7.9pt;"><a href="mailto:turanturkmen@gmail.com" style="color:#333; text-decoration:none;">turanturkmen@gmail.com</a></div>
        <div style="font-size:7.6pt;"><a href="https://orcid.org/0000-0001-7910-0642" style="color:#005a8f; text-decoration:none;">ORCID: 0000-0001-7910-0642</a></div>
      </div>
    </div>
    <div class="affil">Ministry of National Education, T&uuml;rkiye &bull; <sup>*</sup>Corresponding author &bull; Code: <a href="https://github.com/evrentemiz/ASWS-Weight-Surgery" style="color:#005a8f; text-decoration:none;">github.com/evrentemiz/ASWS-Weight-Surgery</a> &bull; DOI: <a href="https://doi.org/10.5281/zenodo.24659646" style="color:#005a8f; text-decoration:none;">10.5281/zenodo.24659646</a></div>
  </div>
</header>

<div class="abstract-box">
  <div class="abs-title">Abstract</div>
  Improving multiple-choice reasoning in small language models (SLMs, 0.6B&ndash;4B) typically relies on iterative fine-tuning (LoRA/SFT) or RL, requiring multi-step optimization and AdamW state memory. We introduce <b>Asymmetric Spectral Whitened Weight Surgery (ASWS)</b>, a single-pass closed-form method that extracts hard-negative pairwise-margin sensitivity <i>G</i><sub>&ell;</sub>, applies a one-sided input-whitened natural-gradient step <i>G</i><sub>&ell;</sub>(<i>C</i><sub>&ell;</sub> + &lambda;<sub>&ell;</sub><i>I</i>)<sup>&minus;1</sup>, and permanently fuses a top-<i>k</i> SVD update into residual projections without training epochs or optimizer states. Across <b>seven models from four families</b>&mdash;Pre-Norm (<code>Qwen3-0.6B/1.7B</code>, <code>Llama-3.2-3B-Instruct</code>), reordered post-sublayer RMSNorm (<code>OLMo-2-1B</code>), 3:1 hybrid Gated DeltaNet (<code>Qwen3.5-2B/4B</code>), and multimodal sandwich-norm (<code>Gemma-3-4B-it</code>)&mdash;ASWS from 250 <code>ARC-Challenge</code> examples improves unseen <code>ARC-test</code> (<i>N</i> = 1,172) on <b>six of seven models</b> by <b>+4.52% to +12.62%</b> (<i>p</i> &lt; 10<sup>&minus;4</sup> to <i>p</i> &lt; 10<sup>&minus;6</sup>) and boosts OOD averages (<b>+1.42% to +5.40%</b>) at Peak VRAM parity with LoRA. On <code>Qwen3-0.6B</code> and <code>OLMo-2-1B</code>, ASWS matches or exceeds 1-epoch LoRA and 5-shot prompting (paired McNemar <i>p</i> = 0.066&ndash;0.523) and outperforms contextual calibration and DC-PMI on <code>ARC-test</code> at zero inference overhead, while stacking ASWS+5-shot reaches 50.43% on <code>OLMo-2-1B</code> (+4.18% over 5-shot, <i>p</i> = 2.6&times;10<sup>&minus;4</sup>). Calibrating strictly from <code>OpenBookQA-train</code> transfers bidirectionally to <code>ARC-test</code> (+5.55% to +7.93%, <i>p</i> &le; 10<sup>&minus;6</sup>) on <code>Qwen3-0.6B</code> and <code>Qwen3.5-2B</code>. DeltaNet-only surgery yields <b>+9.38%</b> (2B) and <b>+10.49%</b> (4B) ARC-test gains (&Delta;PPL &le; &minus;0.002), <code>OLMo-2-1B</code> (+6.23%) rules out post-sublayer RMSNorm alone behind muted <code>Gemma-3-4B-it</code> gains (+1.03%), and <code>GSM8K-200</code> marks the CoT limit.
</div>

<h2>1. Introduction</h2>
<p>Small language models (SLMs) in the 0.6B&ndash;4B parameter range are increasingly deployed on edge and workstation hardware, yet their discriminative reasoning reliability often lags behind larger models. Standard post-training remedies&mdash;such as supervised fine-tuning (SFT), LoRA [10], Direct Preference Optimization (DPO) [18], or online reinforcement learning&mdash;require iterative gradient optimization, AdamW optimizer state memory, and multi-step hyperparameter tuning.</p>
<p>An intriguing alternative is <i>direct weight surgery</i>: computing a single, permanent edit &Delta;<i>W</i><sub>&ell;</sub> to existing weight matrices without iterative training loops or optimizer state overhead. Prior weight-editing methods such as ROME [12], MEMIT [13], and AlphaEdit [4] target localized factual associations rather than broad discriminative reasoning, whereas SVD-based compression methods such as SVD-LLM [22] and LASER [19] truncate or compress existing weights rather than injecting contrastive decision-boundary directions. More recently, Weight-Space Programming (WSP) [20] demonstrated that frontier LLM agents can inspect and rewrite small-model weights, but at the cost of an expensive outer agent loop.</p>
<p>In this paper, we ask: <i>Can a fully automated, single-shot closed-form spectral update directly improve discriminative reasoning and answer calibration beyond inference-time prior calibration across diverse model families and normalization schemes (Pre-Norm, reordered post-sublayer RMSNorm, hybrid Gated DeltaNet, and sandwich-norm)?</i></p>
<p>We propose <b>Asymmetric Spectral Whitened Weight Surgery (ASWS)</b> and evaluate it systematically across seven models from four families (<code>Qwen3/3.5</code>, Meta <code>Llama-3.2</code>, AI2 <code>OLMo-2</code>, and Google <code>Gemma-3</code>). Our main contributions are:</p>
<ol>
  <li><b>Cross-Family Single-Shot Discriminative Surgery:</b> Across all six Pre-Norm, reordered-norm, and hybrid models (<code>Qwen3-0.6B/1.7B</code>, <code>OLMo-2-1B</code>, <code>Llama-3.2-3B-Instruct</code>, <code>Qwen3.5-2B/4B</code>), ASWS computed in one pass from 250 <code>ARC-Challenge</code> training examples improves unseen <code>ARC-Challenge test</code> (<i>N</i> = 1,172) by <b>+4.52% to +12.62%</b> (<i>p</i> &lt; 10<sup>&minus;4</sup> to <i>p</i> &lt; 10<sup>&minus;6</sup>). On <code>Qwen3-0.6B</code> and <code>OLMo-2-1B</code>, ASWS statistically matches or numerically exceeds 1-epoch LoRA (<i>p</i> = 0.263 / <i>p</i> = 0.077 on <code>ARC-test</code>; +4.33% over LoRA on <code>Qwen3-0.6B</code> <code>MMLU</code>, <i>p</i> = 0.024) and 5-shot prompting (<i>p</i> = 0.523 / <i>p</i> = 0.066) with zero training epochs or context-token overhead, outperforms Contextual Calibration [25] and DC-PMI [9], and composes additively with 5-shot prompting (reaching 50.43% <code>ARC-test</code> on <code>OLMo-2-1B</code>, +4.18% over 5-shot, <i>p</i> = 2.6&times;10<sup>&minus;4</sup>). Norm-matched random rank-<i>k</i> perturbations stay near zero (&minus;0.26% to +0.51%, all <i>p</i> &ge; 0.07), showing that the whitened contrastive direction&mdash;not perturbation magnitude alone&mdash;drives the gain.</li>
  <li><b>Bidirectional Cross-Dataset &amp; OOD Transfer:</b> Calibrated from <code>ARC-train</code>, ASWS raises 3-tier macro OOD averages (<code>OpenBookQA</code>, <code>HellaSwag</code>, 57-subject <code>MMLU</code>) by <b>+1.42% to +5.40%</b> across all six Pre-Norm, reordered-norm, and hybrid models, with significant <code>OpenBookQA</code> gains on <code>OLMo-2-1B</code> (<i>p</i> = 0.012) and <code>Qwen3.5-2B/4B</code> (<i>p</i> &le; 2.6&times;10<sup>&minus;3</sup>) and <code>MMLU</code> gains on <code>Qwen3-0.6B/1.7B</code> and <code>Qwen3.5-2B/4B</code> (<i>p</i> &le; 0.028). Conversely, calibrating strictly from 250 <code>OpenBookQA-train</code> examples (zero <code>ARC</code> data) improves in-domain <code>OpenBookQA</code> across all three tested families (+2.40% to +7.20%, <i>p</i> &le; 9.3&times;10<sup>&minus;4</sup> on <code>OLMo-2-1B</code> and <code>Qwen3.5-2B</code>) and transfers bidirectionally to <code>ARC-test</code> (+5.55% to +7.93%, <i>p</i> &le; 10<sup>&minus;6</sup>) on <code>Qwen3-0.6B</code> and <code>Qwen3.5-2B</code> (both full and DeltaNet-only).</li>
  <li><b>Full Test Verification of Gated DeltaNet Editability:</b> Editing <i>only</i> Gated DeltaNet <code>linear_attn.out_proj</code> layers achieves <b>+9.38%</b> ARC-test (<b>+4.00%</b> OOD, PPL 11.193 &rarr; 11.184) on <code>Qwen3.5-2B</code> (88.7% of full-model <i>k</i>=8 ASWS test gain) and <b>+10.49%</b> ARC-test (<b>+4.60%</b> OOD, PPL 9.806 &rarr; 9.804) on <code>Qwen3.5-4B</code> (90.4% of full-model <code>all_residual</code> test gain while editing only 24 of 64 residual matrices), whereas unwhitened gradients on the same 4B DeltaNet layers collapse by &minus;24.23% (PPL = 44.68).</li>
  <li><b>Compute Profile, Memory Parity &amp; Empirical Falsification:</b> GPU randomized SVD (<code>svd_lowrank</code>) reduces spectral decomposition 9.5&times;&ndash;27.5&times; to 2.4s&ndash;32.0s, and ASWS operates at Peak GPU VRAM parity with 1-epoch LoRA on unified GX10 benchmarks (within &minus;476 MB to +504 MB on single-group runs). Crucially, evaluating <code>OLMo-2-1B</code>&mdash;which applies the same post-sublayer RMSNorm as <code>Gemma-3</code> without pre-norm (<i>x</i> + RMSNorm(<i>F</i>(<i>x</i>)))&mdash;yields +6.23% ARC-test (<i>p</i> = 2&times;10<sup>&minus;6</sup>), directly falsifying the hypothesis that post-sublayer RMSNorm alone blocks ASWS and narrowing the muted <code>Gemma-3-4B-it</code> response (+1.03%) to sandwich-norm / multimodal instruction-tuned conditioning, alongside the <code>GSM8K-200</code> CoT regime limit (49.50% &rarr; 49.50%, 25.7% faster generation).</li>
</ol>

<h2>2. Related Work</h2>
<p>Table 1 positions ASWS relative to existing weight-modification and adaptation paradigms.</p>

<div class="table-wrap">
  <div class="table-caption"><b>Table 1:</b> Comparison of ASWS against related weight editing, compression, steering, and adaptation methods. Merged LoRA also incurs zero inference overhead after training, whereas ASWS avoids iterative optimization and optimizer states.</div>
  <table>
    <thead>
      <tr>
        <th class="left">Method</th>
        <th>Objective</th>
        <th>Optimization Cost</th>
        <th>Permanent Edit</th>
        <th>Hybrid DeltaNet</th>
      </tr>
    </thead>
    <tbody>
      <tr><td class="left">ROME / MEMIT / AlphaEdit [4, 12, 13]</td><td>Factual memory</td><td>Closed-form</td><td>Yes</td><td>No</td></tr>
      <tr><td class="left">SVD-LLM / LASER [19, 22]</td><td>Compression / pruning</td><td>Single-shot SVD</td><td>Yes</td><td>No</td></tr>
      <tr><td class="left">CAA / Steering [15]</td><td>Activation steering</td><td>Forward pass</td><td>No (runtime hook)</td><td>No</td></tr>
      <tr><td class="left">WSP [20]</td><td>Agentic weight repair</td><td>Frontier LLM loop</td><td>Yes</td><td>Limited</td></tr>
      <tr><td class="left">LoRA [10]</td><td>Task adaptation</td><td>Multi-step AdamW</td><td>Adapter / merge</td><td>Yes</td></tr>
      <tr><td class="left">K-FAC / EKFAC [6, 11]</td><td>2nd-order precond.</td><td>Iterative <i>A</i><sub>&ell;</sub><sup>&minus;1</sup>, <i>S</i><sub>&ell;</sub><sup>&minus;1</sup></td><td>Yes</td><td>No</td></tr>
      <tr class="group-sep"><td class="left"><b>ASWS (Ours)</b></td><td><b>MC Reasoning + OOD</b></td><td><b>1-pass closed-form</b></td><td><b>Yes (0 opt. states)</b></td><td><b>Yes (analyzed)</b></td></tr>
    </tbody>
  </table>
</div>

<p><b>Natural Gradient, K-FAC, and Single-Step Preconditioned Updates.</b> Natural gradient descent [1] preconditions parameter gradients by the inverse Fisher information matrix, and Kronecker-Factored Approximate Curvature (K-FAC) [11]&mdash;along with its eigenbasis refinement EKFAC [6]&mdash;approximates layer-wise curvature as the Kronecker product of input activation covariance <i>A</i><sub>&ell;</sub> and output-gradient covariance <i>S</i><sub>&ell;</sub>. Viewed through this lens, ASWS's core projection <i>M</i><sub>&ell;</sub> = <i>G</i><sub>&ell;</sub>(<i>C</i><sub>&ell;</sub> + &lambda;<sub>&ell;</sub><i>I</i>)<sup>&minus;1</sup> is a <i>one-sided (input-only) K-FAC / natural-gradient step</i> applied once in closed form. Rather than claiming a new second-order optimizer, ASWS contributes four design choices and empirical findings tailored to single-shot SLM weight surgery: (i) replacing standard cross-entropy with a hard-negative pairwise-margin loss that cancels shared prompt-prior gradients; (ii) omitting the output-gradient Kronecker factor <i>S</i><sub>&ell;</sub><sup>&minus;1</sup>, avoiding <i>O</i>(<i>d</i><sub>out</sub><sup>2</sup>) buffers and maintaining Peak VRAM parity with LoRA; (iii) applying top-<i>k</i> truncated SVD denoising and Frobenius scale normalization to suppress rank-1 noise and allow instant post-hoc (&alpha;, <i>k</i>) sweeping; and (iv) decomposing single-shot editability across hybrid Gated DeltaNet layers and Pre-Norm, reordered post-sublayer RMSNorm, and sandwich-norm architectures.</p>
<p><b>Knowledge Editing and Null-Space Preservation.</b> ROME [12], MEMIT [13], and AlphaEdit [4] use second-order input covariance statistics to project factual key-value updates into subspaces that minimally perturb existing knowledge. ASWS borrows the geometric principle of covariance-whitened null-space preservation, but replaces localized factual key-value targets with a global contrastive margin sensitivity matrix.</p>
<p><b>Spectral Weight Modification and Hybrid Architectures.</b> SVD-LLM [22] applies truncation-aware data whitening before SVD compression, and LASER [19] shows that selective rank reduction in MLP layers can improve reasoning. Meanwhile, hybrid linear-attention architectures such as Gated DeltaNet [23] (adopted in <code>Qwen3.5</code> at a 3:1 linear-to-full attention ratio [17]) maintain fast-weight associative states rather than quadratic softmax caches. To our knowledge, ASWS is the first study to decompose single-shot spectral weight surgery across Gated DeltaNet versus Full Attention layers and systematically compare Pre-Norm, reordered post-sublayer RMSNorm, and sandwich-norm architectures.</p>

<h2>3. Methodology: ASWS</h2>
<p>Let <i>W</i><sub>&ell;</sub> &isin; &#8477;<sup><i>d</i><sub>out</sub> &times; <i>d</i><sub>in</sub></sup> denote a residual-writing linear projection at decoder layer &ell; (specifically <code>mlp.down_proj</code>, <code>self_attn.o_proj</code>, or <code>linear_attn.out_proj</code>). Given a fixed calibration dataset subset, ASWS is completely deterministic with zero optimizer-seed randomness.</p>

<h3>3.1 Why Forward-Only Contrastive Covariance Is Directionally Blind</h3>
<p>A natural first attempt at gradient-free weight editing (which we term CSWS) accumulates the cross-covariance between contrastive hidden-state differences &Delta;<i>y</i><sub>&ell;,<i>i</i></sub> = <i>y</i><sub>&ell;,<i>i</i></sub><sup>+</sup> &minus; <i>y</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup> and input differences &Delta;<i>x</i><sub>&ell;,<i>i</i></sub> = <i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup> &minus; <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup>.</p>
<div class="prop-box">
  <b>Proposition 1 (Directional Symmetry of Linear Cross-Covariance).</b> For a linear projection <i>y</i> = <i>W</i><sub>&ell;</sub><i>x</i>, &Delta;<i>y</i><sub>&ell;,<i>i</i></sub> = <i>W</i><sub>&ell;</sub>&Delta;<i>x</i><sub>&ell;,<i>i</i></sub>, so
  <div style="text-align:center; margin:4pt 0; font-family:'Cambria Math', Georgia, serif;">
    &Sigma;<sub><i>i</i>=1..<i>N</i></sub> &Delta;<i>y</i><sub>&ell;,<i>i</i></sub> &Delta;<i>x</i><sub>&ell;,<i>i</i></sub><sup>&top;</sup> = <i>W</i><sub>&ell;</sub> &Sigma;<sub><i>i</i>=1..<i>N</i></sub> (<i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup> &minus; <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup>)(<i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup> &minus; <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup>)<sup>&top;</sup>,
  </div>
  which is invariant under swapping (<i>x</i><sup>+</sup>, <i>y</i><sup>+</sup>) &harr; (<i>x</i><sup>&minus;</sup>, <i>y</i><sup>&minus;</sup>). Thus, linear cross-covariance scales separation variance but cannot encode which choice is correct.
</div>
<p>Empirically (Section 6), both +&alpha; and &minus;&alpha; yield identical +1.5% fluctuations under CSWS, motivating an asymmetric formulation.</p>

<h3>3.2 Asymmetric Spectral Whitened Weight Surgery (ASWS)</h3>
<p>To break symmetry in a single pass over <i>N</i> training examples {{(<i>q<sub>i</sub></i>, <i>c<sub>i</sub></i><sup>+</sup>, {{<i>c<sub>i,j</sub></i><sup>&minus;</sup>}})}} without iterative optimizer steps:</p>
<p><b>1. Hard-Negative Pairwise-Margin Sensitivity.</b> For each question <i>q<sub>i</sub></i>, we first identify the highest-scoring incorrect option (hard negative) <span class="math-nowrap"><i>c</i><sub><i>i</i></sub><sup>&minus;</sup> = argmax<sub style="font-size:72%; bottom:-0.25em;"><i>c</i> &ne; <i>c</i><span style="font-size:78%; position:relative; top:0.22em;"><i>i</i></span><span style="font-size:78%; position:relative; top:-0.35em;">+</span></sub> &ell;<sub>&theta;</sub>(<i>c</i> | <i>q<sub>i</sub></i>)</span>, where &ell;<sub>&theta;</sub>(<i>c</i> | <i>q</i>) is length-normalized log-probability. We compute the single-pass pairwise-margin sensitivity:</p>
<div class="eq-row">
  <div class="eq-body"><i>G</i><sub>&ell;</sub> = (1 / <i>N</i>) &Sigma;<sub><i>i</i>=1..<i>N</i></sub> &nabla;<sub><i>W</i><sub>&ell;</sub></sub> log &sigma;( &ell;<sub>&theta;</sub>(<i>c<sub>i</sub></i><sup>+</sup> | <i>q<sub>i</sub></i>) &minus; &ell;<sub>&theta;</sub>(<i>c<sub>i</sub></i><sup>&minus;</sup> | <i>q<sub>i</sub></i>) )</div>
  <div class="eq-num">(1)</div>
</div>
<p>The logistic margin weights harder/misclassified examples higher while cancelling shared prompt-format and token-prior gradients between <i>c<sub>i</sub></i><sup>+</sup> and <i>c<sub>i</sub></i><sup>&minus;</sup>.</p>

<p><b>2. Input-Covariance Whitening (Natural-Gradient Projection).</b> During the same pass, we record mean-pooled input activations <i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup>, <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup> &isin; &#8477;<sup><i>d</i><sub>in</sub></sup> entering <i>W</i><sub>&ell;</sub> and accumulate the empirical input covariance:</p>
<div class="eq-row">
  <div class="eq-body"><i>C</i><sub>&ell;</sub> = (1 / 2<i>N</i>) &Sigma;<sub><i>i</i>=1..<i>N</i></sub> ( <i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup>(<i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup>)<sup>&top;</sup> + <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup>(<i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup>)<sup>&top;</sup> ), &nbsp;&nbsp; &lambda;<sub>&ell;</sub> = &rho; &middot; tr(<i>C</i><sub>&ell;</sub>) / <i>d</i><sub>in</sub></div>
  <div class="eq-num">(2)</div>
</div>
<p>where &rho; &gt; 0 is a scale-invariant ridge coefficient (default &rho; = 0.2). Mean-pooling activations across sequence tokens matches the sequence-level log-probability margin objective while keeping covariance accumulation in <i>O</i>(<i>d</i><sub>in</sub><sup>2</sup>) memory without token-length buffer overhead. We whiten <i>G</i><sub>&ell;</sub> against high-energy input directions:</p>
<div class="eq-row">
  <div class="eq-body"><i>M</i><sub>&ell;</sub> = <i>G</i><sub>&ell;</sub> (<i>C</i><sub>&ell;</sub> + &lambda;<sub>&ell;</sub><i>I</i>)<sup>&minus;1</sup></div>
  <div class="eq-num">(3)</div>
</div>
<p>Mathematically, Eq. (3) is a single one-sided (input-only) K-FAC / natural-gradient preconditioned update [1, 6, 11] that suppresses dominant input-covariance directions while avoiding the <i>O</i>(<i>d</i><sub>out</sub><sup>2</sup>) memory and inversion cost of the output-gradient Kronecker factor.</p>

<p><b>3. Spectral Denoising &amp; Scale-Normalized Permanent Update.</b> To suppress rank-1 noise and retain coherent reasoning directions, we take the top-<i>k</i> truncated SVD of <i>M</i><sub>&ell;</sub> = <i>U</i><sub>&ell;</sub>&Sigma;<sub>&ell;</sub><i>V</i><sub>&ell;</sub><sup>&top;</sup> (accelerated on GPU via randomized <code>torch.svd_lowrank</code> with oversampling <i>q</i> = <i>k</i> + 8 and 4 subspace iterations):</p>
<div class="eq-row">
  <div class="eq-body"><i>M&#771;</i><sub>&ell;</sub><sup>(<i>k</i>)</sup> = <i>U</i><sub>&ell;,:<i>k</i></sub> &Sigma;<sub>&ell;,:<i>k</i></sub> <i>V</i><sub>&ell;,:<i>k</i></sub><sup>&top;</sup>, &nbsp;&nbsp;&nbsp; <i>W</i><sub>&ell;</sub> &larr; <i>W</i><sub>&ell;</sub> + &alpha; &middot; (||<i>W</i><sub>&ell;</sub>||<sub>F</sub> / ||<i>M&#771;</i><sub>&ell;</sub><sup>(<i>k</i>)</sup>||<sub>F</sub>) &middot; <i>M&#771;</i><sub>&ell;</sub><sup>(<i>k</i>)</sup></div>
  <div class="eq-num">(4)</div>
</div>
<p>where &alpha; is a dimensionless relative Frobenius step size. This update is fused permanently into <i>W</i><sub>&ell;</sub>, and once the SVD is computed, arbitrary (&alpha;, <i>k</i>) combinations can be evaluated immediately without re-running backward passes.</p>

<h2>4. Experimental Setup</h2>
<p><b>Models and Hardware.</b> We evaluate seven open-weight models in <code>bfloat16</code> across four model families: (i) <code>Qwen3-0.6B</code> (28 layers, Pre-Norm Transformer) [16]; (ii) <code>Qwen3-1.7B</code> (28 layers, Pre-Norm Transformer); (iii) AI2 <code>OLMo-2-0425-1B</code> (16 layers, text-only base model with reordered post-sublayer RMSNorm <i>x</i> + RMSNorm(<i>F</i>(<i>x</i>)) and QK-Norm, without pre-norm; denoted <code>OLMo-2-1B</code>) [21]; (iv) Meta <code>Llama-3.2-3B-Instruct</code> (28 layers, Pre-Norm Transformer) [7]; (v) <code>Qwen3.5-2B</code> (24 layers: 18 Gated DeltaNet + 6 Full Attention, 3:1 hybrid Pre-Norm) [17]; (vi) <code>Qwen3.5-4B</code> (32 layers: 24 Gated DeltaNet + 8 Full Attention, 3:1 hybrid Pre-Norm); and (vii) Google <code>Gemma-3-4B-it</code> (34 text decoder layers, instruction-tuned multimodal Transformer employing sandwich Pre+Post RMSNorm) [5]. All unified Peak VRAM / runtime benchmarks (Table 4), DeltaNet-only runs, 3-subset stability runs, and six primary models run on an ASUS Ascent GX10 (NVIDIA GB10, 121.6 GB unified memory), while <code>OLMo-2-1B</code> (Table 2) and the <code>Qwen3-0.6B</code> diagnostic <code>GSM8K</code>/CSWS ablations (Section 6) were evaluated in <code>bfloat16</code> on an RTX 5060 Laptop GPU (8 GB VRAM).</p>
<p><b>Strict Zero-Leakage Protocol, Controls, and Benchmarks.</b> All ASWS and baseline edits are extracted strictly from <i>N</i> = 250 examples of <code>ARC-Challenge train</code> [2]. Hyperparameters (&alpha;, component group) are selected on <code>ARC-Challenge validation</code> (<i>N</i> = 200). Final evaluation is performed on:</p>
<ul>
  <li><b>In-Domain Test:</b> Full unseen <code>ARC-Challenge test</code> (<i>N</i> = 1,172).</li>
  <li><b>3-Tier OOD Suite (<i>N</i> = 1,100):</b> <code>OpenBookQA test</code> (<i>N</i> = 500) [14], <code>HellaSwag val</code> (<i>N</i> = 300) [24], and 57-subject strided <code>MMLU test</code> (<i>N</i> = 300, &approx;5 questions per subject) [8]. We report <code>OOD Avg</code> as the unweighted macro-average of these three benchmark accuracies, noting that <i>N</i> = 300 subsets carry &plusmn;5% finite-sample resolution unless backed by paired significance tests.</li>
  <li><b>Fluency, Significance &amp; Controls:</b> Question-text perplexity (<code>Prompt PPL</code>) on 50 held-out validation prompts, exact two-sided paired McNemar tests strictly on held-out test and OOD sets, a deterministic norm-matched random rank-<i>k</i> control (<i>AB</i> scaled to exact &alpha;||<i>W</i><sub>&ell;</sub>||<sub>F</sub>), 3-subset data-sampling variance (seed &isin; {{0, 1, 2}}), and <code>torch.cuda.max_memory_allocated()</code> Peak GPU VRAM tracking.</li>
  <li><b>Fair 1-Epoch LoRA Baseline:</b> A pure-PyTorch LoRA baseline (LoRA rank <i>r</i> = 8, lora_alpha = 16, 1 epoch of AdamW, lr = 10<sup>&minus;4</sup>, grad accum 4) trained on the exact same 250 <code>ARC-train</code> examples, hard-negative pairwise-margin objective, and target component group.</li>
</ul>

<h2>5. Main Results</h2>
<h3>5.1 Cross-Family Scaling, Reordered-Norm Verification, and Sandwich-Norm Observation</h3>
<p>Table 2 and Figure 1 summarize our main results across all seven models using the validation-selected configuration per model (plus dedicated DeltaNet-only test runs). Across <b>six of seven models&mdash;every Pre-Norm, reordered-norm, and hybrid model</b>&mdash;ASWS consistently improves both unseen <code>ARC-Challenge</code> test accuracy (<b>+4.52% to +12.62%</b>, all <i>p</i> &lt; 10<sup>&minus;4</sup> to <i>p</i> &lt; 10<sup>&minus;6</sup>) and 3-tier macro OOD average (<b>+1.42% to +5.40%</b>). Notably, ASWS statistically matches or numerically exceeds 1-epoch LoRA on <code>ARC-test</code> on two base models under the identical full <i>N</i> = 1,172 / <i>N</i> = 1,100 protocol: <code>Qwen3-0.6B</code> (40.02% vs. 39.16% in Table 2; paired RTX 5060 McNemar 40.02% vs. 38.91%, <i>p</i> = 0.263 on <code>ARC-test</code> and +4.33%, <i>p</i> = 0.024 on <code>MMLU</code>) and <code>OLMo-2-1B</code> (48.72% vs. 46.50% in Table 2; paired McNemar 48.63% vs. 46.50%, <i>p</i> = 0.077 on <code>ARC-test</code>, while LoRA retains a slight edge on <code>OLMo-2-1B</code> macro OOD average at 45.62% vs. 45.49% and lower PPL at 15.02 vs. 19.25, a +28% drift under ASWS). On Meta <code>Llama-3.2-3B-Instruct</code>, ASWS improves <code>ARC-test</code> by <b>+7.85%</b> (45.14% &rarr; 52.99%, <i>p</i> &lt; 10<sup>&minus;6</sup>) and <code>OOD Avg</code> by <b>+1.42%</b> with negligible PPL drift (18.39 &rarr; 18.51). Across all models tested with random rank-8 controls (<code>Qwen3-0.6B</code>, <code>OLMo-2-1B</code>, <code>Llama-3.2-3B</code>, <code>Qwen3.5-2B/4B</code>), norm-matched random perturbations produce &minus;0.26% to +0.51% (all <i>p</i> &ge; 0.07; exactly 0.00%, <i>p</i> = 1.0 on <code>OLMo-2-1B</code>), showing that the gains depend specifically on the whitened contrastive gradient direction rather than the mere presence of a rank-8 Frobenius perturbation of magnitude &alpha;.</p>
<p><b>Role of Covariance Whitening.</b> Comparing ASWS against unwhitened <code>Raw 1-Shot Grad</code> at the identical step size &alpha; clarifies why whitening is essential for <i>spectral stability and fluency preservation</i>. On <code>Qwen3.5-2B</code> at &alpha; = 0.008, <code>Raw Grad</code> achieves higher MC accuracy (<b>57.00%</b> ARC-test, <b>47.29%</b> OOD Avg) than ASWS (<i>k</i> = 8: 52.82% / 46.29%), but inflates perplexity by +76% (11.19 &rarr; 19.70). Raising the <code>Qwen3.5-2B</code> step size to &alpha; = 0.020 causes <code>Raw Grad</code> to collapse (PPL = 4.41&times;10<sup>8</sup>, OOD &minus;4.36%). Independently, at their own tuned step sizes (&alpha; = 0.003&ndash;0.008), <code>Raw Grad</code> degrades fluency and/or accuracy on <code>Qwen3-0.6B</code> (PPL = 369.5, &minus;0.68%), <code>Qwen3-1.7B</code> (PPL = 3877.7, &minus;12.97%), <code>OLMo-2-1B</code> (PPL = 71.90, +2.05% insignificant <i>p</i> = 0.22, OOD 0.00%), <code>Llama-3.2-3B</code> (PPL = 5430.7, &minus;19.88%), and <code>Qwen3.5-4B</code> DeltaNet-only (PPL = 44.68, &minus;24.23%). Whitening keeps fluency bounded across every Pre-Norm, reordered-norm, and hybrid model.</p>
<p><b>Falsifying Post-Sublayer RMSNorm Attenuation via <code>OLMo-2-1B</code> vs. Sandwich-Norm <code>Gemma-3-4B-it</code>.</b> On Google <code>Gemma-3-4B-it</code>&mdash;an instruction-tuned multimodal architecture employing sandwich Pre+Post RMSNorm on sublayer outputs&mdash;single-shot gains are muted: at &alpha; = 0.003, ASWS overshoots (56.14% &rarr; 50.00%), and reducing to &alpha; = 0.0006 on <code>full_attn_all</code> yields only +1.03% ARC-test (57.17%, <i>p</i> = 0.16) and &minus;0.51% OOD change at PPL = 30.15 (vs. LoRA +6.83%). Moreover, at &alpha; = 0.0006, unwhitened <code>Raw Grad</code> slightly outperforms ASWS on both ARC-test (+1.28% vs. +1.03%) and fluency (PPL: 29.68 &rarr; 25.59 vs. 30.15). To test whether post-sublayer RMSNorm alone causes this attenuation, we evaluated AI2 <code>OLMo-2-1B</code>, a text-only base model that uses the <i>exact same</i> post-sublayer RMSNorm without pre-norm (reordered norm, <i>x</i> + RMSNorm(<i>F</i>(<i>x</i>)), distinct from classic Post-LN LN(<i>x</i> + <i>F</i>(<i>x</i>))) and without multimodal or instruction-tuning confounders. Contrary to a post-sublayer RMSNorm attenuation hypothesis, <code>OLMo-2-1B</code> responds strongly to ASWS (<code>mlp_all</code>, &alpha; = 0.005): <b>+6.23%</b> ARC-test (42.49% &rarr; 48.72%, <i>p</i> = 2&times;10<sup>&minus;6</sup>, numerically exceeding 1-epoch LoRA's 46.50%, paired <i>p</i> = 0.077), <b>+1.49%</b> OOD Avg (<code>OpenBookQA</code> +4.80%, <i>p</i> = 0.012), bounded fluency (PPL: 15.05 &rarr; 19.25 vs. Raw Grad 71.90), 0.00% random rank-8 control (<i>p</i> = 1.0), and strong sign reversal (&minus;10.0% to &minus;13.0% at &alpha; = &minus;0.005). Thus, post-sublayer RMSNorm alone does <i>not</i> block ASWS; rather, the muted <code>Gemma-3-4B-it</code> response is specific to its combination of sandwich Pre+Post RMSNorm, multimodal pretraining, and already-calibrated instruction-tuned logits.</p>

<div class="table-wrap table-compact">
  <div class="table-caption"><b>Table 2:</b> Main cross-family scaling, DeltaNet-only test verification, random rank-8 controls, and OOD generalization results (<i>k</i> = 8 for ASWS, <i>r</i> = 8 for LoRA unless noted). <code>OOD Avg</code> is the unweighted macro mean of <code>OpenBookQA</code> (<i>N</i> = 500), <code>HellaSwag</code> (<i>N</i> = 300), and strided <code>MMLU</code> (<i>N</i> = 300). &Dagger;Evaluated in <code>bfloat16</code> on an RTX 5060 Laptop GPU (8 GB); all other six models ran on ASUS Ascent GX10.</div>
  <table>
    <thead>
      <tr><th class="left">Model (Family / Norm)</th><th class="left">Method</th><th>ARC-test</th><th>&Delta;ARC</th><th>OBQA</th><th>HS</th><th>MMLU</th><th>OOD Avg</th><th>PPL &darr;</th></tr>
    </thead>
    <tbody>
      <tr><td class="left" rowspan="5"><code>Qwen3-0.6B</code><br><small>(Pre-Norm)</small></td><td class="left">Baseline</td><td>33.19%</td><td>&mdash;</td><td>34.80%</td><td>41.00%</td><td>32.00%</td><td>35.93%</td><td>21.83</td></tr>
      <tr><td class="left">Raw Grad (&alpha;=0.005)</td><td>32.51%</td><td>&minus;0.68%</td><td>29.60%</td><td>40.33%</td><td>27.00%</td><td>32.31%</td><td class="bad">369.50</td></tr>
      <tr><td class="left">Rand Rank-8 (&alpha;=0.005)</td><td>33.70%</td><td>+0.51%</td><td>34.80%</td><td>41.00%</td><td>32.00%</td><td>35.93%</td><td>21.76</td></tr>
      <tr><td class="left"><b>ASWS (<code>mlp_all</code>, 0.005)</b></td><td class="best">40.02%</td><td class="best">+6.83%</td><td>37.60%</td><td>40.67%</td><td class="best">37.00%</td><td class="best">38.42%</td><td>22.38</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>39.16%</td><td>+5.97%</td><td>38.20%</td><td>41.33%</td><td>33.00%</td><td>37.51%</td><td>21.09</td></tr>

      <tr class="group-sep"><td class="left" rowspan="4"><code>Qwen3-1.7B</code><br><small>(Pre-Norm)</small></td><td class="left">Baseline</td><td>41.64%</td><td>&mdash;</td><td>40.60%</td><td>43.33%</td><td>38.33%</td><td>40.75%</td><td>17.31</td></tr>
      <tr><td class="left">Raw Grad (&alpha;=0.003)</td><td>28.67%</td><td class="bad">&minus;12.97%</td><td>25.80%</td><td>38.00%</td><td>27.00%</td><td>30.27%</td><td class="bad">3877.68</td></tr>
      <tr><td class="left"><b>ASWS (<code>all_res</code>, 0.003)</b></td><td class="best">46.16%</td><td class="best">+4.52%</td><td class="best">41.40%</td><td class="best">43.67%</td><td class="best">43.67%</td><td class="best">42.91%</td><td>19.70</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>51.88%</td><td>+10.24%</td><td>45.00%</td><td>43.33%</td><td>46.33%</td><td>44.89%</td><td>15.25</td></tr>

      <tr class="group-sep"><td class="left" rowspan="5"><code>OLMo-2-1B</code>&Dagger;<br><small>(AI2 Reordered)</small></td><td class="left">Baseline</td><td>42.49%</td><td>&mdash;</td><td>40.00%</td><td>54.33%</td><td>37.67%</td><td>44.00%</td><td>15.05</td></tr>
      <tr><td class="left">Raw Grad (&alpha;=0.005)</td><td>44.54%</td><td>+2.05%</td><td>43.00%</td><td>53.00%</td><td>36.00%</td><td>44.00%</td><td class="bad">71.90</td></tr>
      <tr><td class="left">Rand Rank-8 (&alpha;=0.005)</td><td>42.49%</td><td>0.00%</td><td>39.60%</td><td>54.33%</td><td>37.33%</td><td>43.75%</td><td>15.01</td></tr>
      <tr><td class="left"><b>ASWS (<code>mlp_all</code>, 0.005)</b></td><td class="best">48.72%</td><td class="best">+6.23%</td><td class="best">44.80%</td><td>53.00%</td><td class="best">38.67%</td><td class="best">45.49%</td><td>19.25</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>46.50%</td><td>+4.01%</td><td>42.20%</td><td>54.33%</td><td>40.33%</td><td>45.62%</td><td>15.02</td></tr>

      <tr class="group-sep"><td class="left" rowspan="5"><code>Llama-3.2-3B</code><br><small>(Meta Pre-Norm)</small></td><td class="left">Baseline</td><td>45.14%</td><td>&mdash;</td><td>43.20%</td><td>57.33%</td><td>41.00%</td><td>47.18%</td><td>18.39</td></tr>
      <tr><td class="left">Raw Grad (&alpha;=0.005)</td><td>25.26%</td><td class="bad">&minus;19.88%</td><td>20.20%</td><td>29.67%</td><td>26.00%</td><td>25.29%</td><td class="bad">5430.71</td></tr>
      <tr><td class="left">Rand Rank-8 (&alpha;=0.005)</td><td>44.88%</td><td>&minus;0.26%</td><td>43.20%</td><td>57.33%</td><td>41.33%</td><td>47.29%</td><td>18.34</td></tr>
      <tr><td class="left"><b>ASWS (<code>all_res</code>, 0.005)</b></td><td class="best">52.99%</td><td class="best">+7.85%</td><td class="best">45.80%</td><td class="best">57.67%</td><td class="best">42.33%</td><td class="best">48.60%</td><td class="best">18.51</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>59.73%</td><td>+14.59%</td><td>53.80%</td><td>59.67%</td><td>46.00%</td><td>53.16%</td><td>17.99</td></tr>

      <tr class="group-sep"><td class="left" rowspan="8"><code>Qwen3.5-2B</code><br><small>(Hybrid 3:1)</small></td><td class="left">Baseline</td><td>42.24%</td><td>&mdash;</td><td>36.00%</td><td>48.33%</td><td>38.33%</td><td>40.89%</td><td>11.19</td></tr>
      <tr><td class="left">Raw Grad (&alpha;=0.008)</td><td>57.00%</td><td>+14.76%</td><td>44.20%</td><td>51.67%</td><td>46.00%</td><td>47.29%</td><td>19.70</td></tr>
      <tr><td class="left">Raw Grad (&alpha;=0.020)</td><td>42.58%</td><td>+0.34%</td><td>33.60%</td><td>41.33%</td><td>34.67%</td><td>36.53%</td><td class="bad">4.41&times;10<sup>8</sup></td></tr>
      <tr><td class="left">Rand Rank-8 (DeltaNet)</td><td>42.06%</td><td>&minus;0.18%</td><td>36.20%</td><td>49.00%</td><td>39.67%</td><td>41.62%</td><td>11.19</td></tr>
      <tr><td class="left"><b>ASWS DeltaNet-Only (0.003)</b></td><td class="best">51.62%</td><td class="best">+9.38%</td><td class="best">42.00%</td><td>48.67%</td><td class="best">44.00%</td><td class="best">44.89%</td><td class="best">11.18</td></tr>
      <tr><td class="left"><b>ASWS (<i>k</i>=8, &alpha;=0.008)</b></td><td class="best">52.82%</td><td class="best">+10.58%</td><td class="best">43.20%</td><td class="best">49.33%</td><td class="best">46.33%</td><td class="best">46.29%</td><td>12.15</td></tr>
      <tr><td class="left"><b>ASWS (<i>k</i>=32, &alpha;=0.020)</b></td><td class="best">54.86%</td><td class="best">+12.62%</td><td class="best">45.20%</td><td class="best">49.33%</td><td>42.33%</td><td class="best">45.62%</td><td>16.33</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>61.35%</td><td>+19.11%</td><td>49.40%</td><td>50.00%</td><td>50.67%</td><td>50.02%</td><td>10.99</td></tr>

      <tr class="group-sep"><td class="left" rowspan="7"><code>Qwen3.5-4B</code><br><small>(Hybrid 3:1)</small></td><td class="left">Baseline</td><td>52.22%</td><td>&mdash;</td><td>41.20%</td><td>57.67%</td><td>43.67%</td><td>47.51%</td><td>9.81</td></tr>
      <tr><td class="left">Raw Grad (<code>all_res</code>, 0.005)</td><td>57.42%</td><td>+5.20%</td><td>46.40%</td><td>52.00%</td><td>42.33%</td><td>46.91%</td><td class="bad">68.49</td></tr>
      <tr><td class="left">Raw Grad (DeltaNet, 0.008)</td><td>27.99%</td><td class="bad">&minus;24.23%</td><td>28.80%</td><td>36.00%</td><td>29.33%</td><td>31.38%</td><td class="bad">44.68</td></tr>
      <tr><td class="left">Rand Rank-8 (DeltaNet)</td><td>52.73%</td><td>+0.51%</td><td>41.40%</td><td>57.33%</td><td>44.00%</td><td>47.58%</td><td>9.82</td></tr>
      <tr><td class="left"><b>ASWS DeltaNet-Only (0.008)</b></td><td class="best">62.71%</td><td class="best">+10.49%</td><td class="best">47.00%</td><td>57.33%</td><td class="best">52.00%</td><td class="best">52.11%</td><td class="best">9.80</td></tr>
      <tr><td class="left"><b>ASWS (<code>all_res</code>, 0.005)</b></td><td class="best">63.82%</td><td class="best">+11.60%</td><td class="best">48.00%</td><td>56.33%</td><td class="best">53.33%</td><td class="best">52.55%</td><td>10.73</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>75.68%</td><td>+23.46%</td><td>57.80%</td><td>61.00%</td><td>57.00%</td><td>58.60%</td><td>9.84</td></tr>

      <tr class="group-sep"><td class="left" rowspan="5"><code>Gemma-3-4B-it</code><br><small>(Google Sandwich-Norm)</small></td><td class="left">Baseline</td><td>56.14%</td><td>&mdash;</td><td>46.60%</td><td>58.33%</td><td>43.33%</td><td>49.42%</td><td>29.68</td></tr>
      <tr><td class="left">Raw Grad (<code>full_attn</code>, 0.0006)</td><td>57.42%</td><td>+1.28%</td><td>46.60%</td><td>57.33%</td><td>43.00%</td><td>48.98%</td><td>25.59</td></tr>
      <tr><td class="left">ASWS (<code>full_attn</code>, 0.003)</td><td>50.00%</td><td>&minus;6.14%</td><td>45.20%</td><td>58.00%</td><td>41.67%</td><td>48.29%</td><td>32.15</td></tr>
      <tr><td class="left">ASWS (<code>full_attn</code>, 0.0006)</td><td>57.17%</td><td>+1.03%</td><td>46.40%</td><td>58.33%</td><td>42.00%</td><td>48.91%</td><td>30.15</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>62.97%</td><td>+6.83%</td><td>50.40%</td><td>58.33%</td><td>46.67%</td><td>51.80%</td><td>26.38</td></tr>
    </tbody>
  </table>
</div>

<figure>
  <img src="{imgs['fig1_scaling_and_ood']}" alt="Cross-Family Scaling and OOD Generalization">
  <figcaption><b>Figure 1:</b> Cross-family scaling across all seven models spanning four families on (a) unseen <code>ARC-Challenge</code> test (<i>N</i> = 1,172) and (b) 3-tier macro OOD average (<i>N</i> = 1,100). ASWS improves every Pre-Norm, reordered post-sublayer RMSNorm (<code>OLMo-2-1B</code>, matching or numerically exceeding 1-epoch LoRA on <code>ARC-test</code>), and hybrid model while keeping fluency bounded, whereas Raw 1-Shot Grad collapses on 1.7B, Llama-3.2-3B, and 4B DeltaNet. <code>Gemma-3-4B-it</code> illustrates the muted response on a multimodal sandwich-norm model.</figcaption>
</figure>

<h3>5.2 Hybrid Component Decomposition and DeltaNet Test Verification</h3>
<p>Empirically comparing size-matched models with similar baseline accuracy&mdash;pure Pre-Norm <code>Qwen3-1.7B</code> (41.64% ARC-test) versus hybrid <code>Qwen3.5-2B</code> (42.24% ARC-test)&mdash;we observe a 2.3&times; larger single-shot gain on <code>Qwen3.5-2B</code> (<b>+10.58%</b> vs. +4.52%), noted as an empirical observation across distinct model generations rather than causal proof.</p>
<p>To isolate architectural behavior cleanly <i>within</i> the same <code>Qwen3.5-2B</code> and <code>Qwen3.5-4B</code> models, Table 3 and Figure 2 decompose layer groups on <code>ARC-val</code>, and Table 2 verifies <code>linear_attn_all</code> directly on the full held-out test and OOD suites:</p>
<ol>
  <li><b>Zero-Degradation DeltaNet Surgery on Held-Out Test &amp; OOD:</b> Editing <i>only</i> Gated DeltaNet <code>linear_attn.out_proj</code> layers achieves <b>+9.38%</b> ARC-test (51.62%, <i>p</i> &lt; 10<sup>&minus;6</sup>) and <b>+4.00%</b> OOD (44.89%; OBQA <i>p</i> = 0.0026, MMLU <i>p</i> = 0.0076) on <code>Qwen3.5-2B</code> (&alpha; = 0.003, PPL: 11.193 &rarr; 11.184), and <b>+10.49%</b> ARC-test (62.71%, <i>p</i> &lt; 10<sup>&minus;6</sup>) and <b>+4.60%</b> OOD (52.11%; OBQA <i>p</i> = 2.0&times;10<sup>&minus;4</sup>, MMLU <i>p</i> = 6.2&times;10<sup>&minus;4</sup>) on <code>Qwen3.5-4B</code> (&alpha; = 0.008, PPL: 9.806 &rarr; 9.804). In both models, &alpha; was selected automatically on the held-out <code>ARC-val</code> split (<i>N</i> = 200, maximizing validation accuracy within the safe fluency regime) prior to test evaluation, with the larger 4B model tolerating a larger relative step without fluency drift. DeltaNet-only ASWS captures 88.7% of full-model <i>k</i>=8 ASWS test gain on <code>2B</code> and 90.4% of full-model <code>all_residual</code> test gain on <code>4B</code> while editing only 24 of 64 residual matrices; meanwhile, unwhitened Raw Grad on the exact same 4B DeltaNet matrices collapses by &minus;24.23% (PPL = 44.68).</li>
  <li><b>Directional Asymmetry:</b> Reversing the sign (&alpha; = &minus;0.005) drops validation accuracy across every component group (up to <b>&minus;26.00%</b> on <code>Qwen3.5-4B</code>), confirming directional asymmetry in contrast to symmetric CSWS (Proposition 1).</li>
</ol>

<div class="table-wrap">
  <div class="table-caption"><b>Table 3:</b> Within-model component-level ablation on 3:1 hybrid <code>Qwen3.5</code> models (exploratory <code>ARC-val</code>, <i>N</i> = 200). Editing Gated DeltaNet <code>linear_attn.out_proj</code> layers alone yields +8.00% to +8.50% validation gains with &Delta;PPL = &minus;0.009 on <code>ARC-val</code> (and &Delta;PPL = &minus;0.009 / &minus;0.002 on the 2B / 4B held-out test configurations in Table 2).</div>
  <table>
    <thead>
      <tr>
        <th class="left" rowspan="2">Target Component Group</th>
        <th colspan="3"><code>Qwen3.5-2B</code> (Base 39.50%, PPL 11.193)</th>
        <th colspan="3"><code>Qwen3.5-4B</code> (Base 55.50%, PPL 9.806)</th>
      </tr>
      <tr>
        <th>Best +&alpha;</th><th>PPL (&Delta;)</th><th>Rev. (&minus;&alpha;)</th>
        <th>Best +&alpha;</th><th>PPL (&Delta;)</th><th>Rev. (&minus;&alpha;)</th>
      </tr>
    </thead>
    <tbody>
      <tr><td class="left"><code>linear_attn_all</code> (DeltaNet)</td><td>+8.00%</td><td class="best">11.184 (&minus;0.009)</td><td>&minus;5.00%</td><td>+8.50%</td><td class="best">9.797 (&minus;0.009)</td><td>&minus;21.00%</td></tr>
      <tr><td class="left"><code>full_attn_all</code> (Softmax)</td><td>+8.00%</td><td>11.222 (+0.029)</td><td>&minus;4.50%</td><td>+6.00%</td><td>9.802 (&minus;0.004)</td><td>&minus;15.50%</td></tr>
      <tr><td class="left"><code>mlp_full_attn_layers</code></td><td>+10.00%</td><td>11.511 (+0.318)</td><td>&minus;3.50%</td><td>+6.50%</td><td>9.854 (+0.048)</td><td>&minus;19.50%</td></tr>
      <tr><td class="left"><code>mlp_linear_attn_layers</code></td><td class="best">+11.50%</td><td>12.150 (+0.957)</td><td>&minus;5.00%</td><td>+9.00%</td><td>10.354 (+0.548)</td><td>&minus;21.00%</td></tr>
      <tr><td class="left"><code>mlp_all</code></td><td>+11.50%</td><td>12.972 (+1.779)</td><td>&minus;7.50%</td><td>+9.00%</td><td>11.156 (+1.350)</td><td>&minus;21.00%</td></tr>
      <tr><td class="left"><code>all_residual</code></td><td>+10.50%</td><td>14.641 (+3.448)</td><td>&minus;4.00%</td><td class="best">+10.00%</td><td>10.729 (+0.923)</td><td class="bad">&minus;26.00%</td></tr>
    </tbody>
  </table>
</div>

<figure>
  <img src="{imgs['fig2_hybrid_deltanet_ablation']}" alt="Hybrid Component Decomposition">
  <figcaption><b>Figure 2:</b> Within-model hybrid component decomposition on <code>Qwen3.5-2B</code> and <code>Qwen3.5-4B</code>. Every component exhibits strong +&alpha; gains and &minus;&alpha; directional drops, with Gated DeltaNet (<code>linear_attn.out_proj</code>) achieving +8.0% to +8.5% validation gains (and +9.38% to +10.49% on unseen <code>ARC-test</code>) with negligible perplexity drift.</figcaption>
</figure>

<h3>5.3 Peak VRAM Parity, GPU <code>svd_lowrank</code> Speed, Subset Stability, and Calibration Baselines</h3>
<p>Figure 3 plots validation accuracy gain against log perplexity drift across Pre-Norm, reordered-norm, and hybrid models: ASWS stays clustered near zero fluency drift while Raw 1-Shot Grad triggers large PPL spikes. Table 4 reports unified GX10 Peak GPU VRAM (<code>torch.cuda.max_memory_allocated()</code>) and wall-clock runtimes using GPU <code>svd_lowrank</code>:</p>
<ul>
  <li><b>Peak VRAM Parity with LoRA:</b> Across single-group benchmarks, ASWS operates at memory parity with 1-epoch LoRA&mdash;using slightly less peak VRAM on <code>Qwen3-0.6B</code> (1,508 vs. 1,549 MB), <code>Qwen3.5-2B</code> (7,408 vs. 7,467 MB), and <code>Llama-3.2-3B</code> (8,389 vs. 8,865 MB), and +457&ndash;504 MB higher peak memory on 56&ndash;64-matrix <code>all_residual</code> targets (<code>1.7B</code>, <code>4B</code>) due to temporary GPU <code>float32</code> covariance-solve buffers on large MLP layers (and +1,283 MB on multi-group <code>Gemma-3-4B-it</code>).</li>
  <li><b>Wall-Clock Runtime:</b> GPU <code>svd_lowrank</code> cuts spectral decomposition 9.5&times;&ndash;27.5&times; down to 2.4s&ndash;32.0s (e.g., 84.4s total for <code>Qwen3.5-2B</code> DeltaNet-only). On GX10, our sequential single-example gradient collection (76.8s&ndash;555.7s) remains slower than single-group <code>bfloat16</code> LoRA (26.3s&ndash;113.6s), while allowing instant post-hoc (&alpha;, <i>k</i>) sweeping from a single cached SVD without re-running backward passes.</li>
  <li><b>Descriptive 3-Subset Stability on <code>Qwen3.5-2B</code> (Table 5):</b> Evaluating both ASWS and 1-epoch LoRA on the <i>exact same</i> three independently sampled 250-example subsets of <code>ARC-train</code> (<code>subset_seed</code> &isin; {{0, 1, 2}}, with LoRA additionally varying its adapter initialization and shuffle seed <code>lora_seed</code> = 42 + seed), ASWS yields <b>52.99 &plusmn; 0.34%</b> ARC-test and <b>46.30 &plusmn; 0.11%</b> OOD Avg versus LoRA's 58.33 &plusmn; 0.79% and 48.62 &plusmn; 0.48%. Because this comparison spans <i>n</i> = 3 subsets on a single model, we report these standard deviations purely as a descriptive observation rather than a formal variance-ratio claim.</li>
  <li><b>Inference-Time Calibration, 5-Shot Prompting, Paired Significance, and Composability (Table 6):</b> To verify whether ASWS merely replicates zero-training calibration or in-context prompting&mdash;and to evaluate exact item-level statistical significance&mdash;we benchmark Contextual Calibration [25] (2&times; forward passes), DC-PMI [9] (2&times; passes), 5-Shot Prompting (first 5 examples from the identical 250-example <code>ARC-train</code> pool, +171 prompt tokens), 1-epoch LoRA (<i>r</i> = 8), standalone ASWS (1&times;, 0 extra tokens), and stacked <b>ASWS + 5-Shot</b> on <i>identical</i> RTX 5060 <code>bfloat16</code> hardware for <code>Qwen3-0.6B</code> and <code>OLMo-2-1B</code>. Content-free calibration hurts both models (&minus;0.17% to &minus;1.96% ARC-test). DC-PMI beats standalone ASWS on <code>OpenBookQA</code> (39.20% vs. 38.20% on 0.6B; 48.00% vs. 45.00% on <code>OLMo-2-1B</code>) but degrades <code>HellaSwag</code> (&minus;3.33% to &minus;11.00%), leaving ASWS ahead of DC-PMI on both <code>ARC-test</code> (+2.22% / +4.60%) and macro <code>OOD Avg</code> (+2.11% / +2.45%). Against 5-Shot and LoRA, exact paired McNemar tests clarify that on <code>Qwen3-0.6B</code>, ASWS (40.02%) <i>statistically matches</i> 5-Shot (39.25%, +0.77%, <i>p</i> = 0.523) and LoRA (38.91%, +1.11%, <i>p</i> = 0.263) on <code>ARC-test</code>&mdash;while significantly beating LoRA on <code>MMLU</code> (37.33% vs. 33.00%, <i>p</i> = 0.024)&mdash;with zero training loops and zero extra prompt tokens. On <code>OLMo-2-1B</code>, ASWS (48.63%) edges 5-Shot (46.25%, +2.38%, <i>p</i> = 0.066) and LoRA (46.50%, +2.13%, <i>p</i> = 0.077) on <code>ARC-test</code> at zero overhead, whereas 5-Shot leads standalone ASWS on macro OOD (46.95% vs. 45.67%). Crucially, stacking <b>ASWS + 5-Shot</b> yields the highest overall scores on <i>both</i> models: on <code>Qwen3-0.6B</code>, macro OOD rises to <b>39.36%</b> (<code>OBQA</code> 39.40%, <i>p</i> = 0.035 vs. base); on <code>OLMo-2-1B</code>, <code>ARC-test</code> reaches <b>50.43%</b> (+4.18% over 5-Shot, <i>p</i> = 2.6&times;10<sup>&minus;4</sup>; +1.80% over ASWS, <i>p</i> = 0.071), <code>OpenBookQA</code> reaches <b>48.60%</b> (+3.60% over ASWS, <i>p</i> = 0.036), and macro OOD reaches <b>47.76%</b>&mdash;proving that permanent weight-space surgery composes additively with in-context prompting.</li>
</ul>

<div class="table-wrap">
  <div class="table-caption"><b>Table 4:</b> Unified GX10 Peak GPU VRAM (<code>torch.cuda.max_memory_allocated()</code>) and wall-clock runtime across the six GX10-benchmarked models (&rho; = 0.2, <i>N</i><sub>train</sub> = 250, GPU <code>svd_lowrank</code>; <code>OLMo-2-1B</code> was evaluated on an RTX 5060 Laptop GPU and omitted here for hardware parity). &dagger;Includes gradient collection across all candidate component groups (<code>--hybrid_ablation</code>); Qwen rows benchmark the single winning target group.</div>
  <table>
    <thead>
      <tr><th class="left">Model</th><th class="left">Target Group</th><th>ASWS (<i>k</i>, &alpha;)</th><th>ASWS Time (Col + SVD)</th><th>ASWS VRAM</th><th>LoRA Time</th><th>LoRA VRAM (Params)</th></tr>
    </thead>
    <tbody>
      <tr><td class="left"><code>Qwen3-0.6B</code></td><td class="left"><code>mlp_all</code></td><td>(8, 0.005)</td><td>80.1s (76.8 + 3.3)</td><td class="best">1,508 MB</td><td>26.3s</td><td>1,549 MB (0.92M)</td></tr>
      <tr><td class="left"><code>Qwen3-1.7B</code></td><td class="left"><code>all_residual</code></td><td>(8, 0.003)</td><td>252.4s (234.5 + 17.9)</td><td>5,023 MB</td><td>44.9s</td><td class="best">4,518 MB (2.75M)</td></tr>
      <tr><td class="left"><code>Llama-3.2-3B</code>&dagger;</td><td class="left"><code>all_residual</code></td><td>(8, 0.005)</td><td>715.9s (677.2 + 38.7)</td><td class="best">8,389 MB</td><td>66.2s</td><td>8,865 MB (3.90M)</td></tr>
      <tr><td class="left"><code>Qwen3.5-2B</code></td><td class="left"><code>mlp_linear_attn</code></td><td>(8, 0.008)</td><td>164.3s (160.9 + 3.4)</td><td class="best">7,408 MB</td><td>58.7s</td><td>7,467 MB (1.18M)</td></tr>
      <tr><td class="left"><code>Qwen3.5-2B</code></td><td class="left"><code>linear_attn_all</code></td><td>(8, 0.003)</td><td>84.4s (82.0 + 2.4)</td><td>4,688 MB</td><td>&mdash;</td><td>&mdash;</td></tr>
      <tr><td class="left"><code>Qwen3.5-4B</code></td><td class="left"><code>all_residual</code></td><td>(8, 0.005)</td><td>587.7s (555.7 + 32.0)</td><td>12,897 MB</td><td>113.6s</td><td class="best">12,440 MB (4.72M)</td></tr>
      <tr><td class="left"><code>Qwen3.5-4B</code></td><td class="left"><code>linear_attn_all</code></td><td>(8, 0.008)</td><td>210.6s (199.9 + 10.6)</td><td>10,709 MB</td><td>&mdash;</td><td>&mdash;</td></tr>
      <tr><td class="left"><code>Gemma-3-4B-it</code>&dagger;</td><td class="left"><code>full_attn_all</code></td><td>(8, 0.0006)</td><td>853.2s (809.0 + 44.3)</td><td>10,877 MB</td><td>87.4s</td><td class="best">9,594 MB (1.25M)</td></tr>
    </tbody>
  </table>
</div>

<div class="table-wrap">
  <div class="table-caption"><b>Table 5:</b> Descriptive three-subset stability (<i>n</i> = 3 independently sampled 250-example <code>ARC-train</code> subsets, <code>subset_seed</code> &isin; {{0, 1, 2}}) and norm-matched random rank-8 control on <code>Qwen3.5-2B</code> (<code>mlp_linear_attn_layers</code>, &alpha; = 0.008). Both ASWS and 1-epoch LoRA used the identical three training subsets; LoRA additionally varied its initialization/shuffle seed (<code>lora_seed</code> = 42 + seed). Values are mean &plusmn; sample standard deviation.</div>
  <table>
    <thead>
      <tr><th class="left">Method</th><th>ARC-test (1,172)</th><th>OOD Avg (1,100)</th><th>Prompt PPL &darr;</th></tr>
    </thead>
    <tbody>
      <tr><td class="left">Baseline</td><td>42.24%</td><td>40.89%</td><td>11.19</td></tr>
      <tr><td class="left">Random Rank-8 Control</td><td>42.06% (<i>p</i> = 0.69)</td><td>41.47%</td><td>11.21</td></tr>
      <tr><td class="left"><b>ASWS (3 identical subsets)</b></td><td class="best">52.99 &plusmn; 0.34%</td><td class="best">46.30 &plusmn; 0.11%</td><td>11.78 &plusmn; 0.21</td></tr>
      <tr><td class="left">LoRA (<i>r</i> = 8, 1-ep, 3 identical subsets + init seed)</td><td>58.33 &plusmn; 0.79%</td><td>48.62 &plusmn; 0.48%</td><td>11.01 &plusmn; 0.03</td></tr>
    </tbody>
  </table>
</div>

<div class="table-wrap">
  <div class="table-caption"><b>Table 6:</b> Same-hardware (RTX 5060 <code>bfloat16</code>) comparison of ASWS against inference-time calibration, 5-shot prompting, 1-epoch LoRA (<i>r</i> = 8), and stacked <b>ASWS + 5-Shot</b> on <code>Qwen3-0.6B</code> and <code>OLMo-2-1B</code>. Baseline, 5-Shot, LoRA, ASWS, and ASWS+5-Shot were evaluated jointly in one paired pass for exact item-level McNemar tests (differing from Table 2 by at most 1 item / 0.09% on <code>OLMo-2-1B</code> due to randomized SVD sketch variance in <code>bfloat16</code>). Contextual Calibration [25] and DC-PMI [9] require 2&times; passes and 5-Shot adds +171 prompt tokens, whereas standalone ASWS incurs 1&times; (0 extra tokens) inference cost.</div>
  <table>
    <thead>
      <tr><th class="left">Model</th><th class="left">Method (Inference Cost)</th><th>ARC-test</th><th>OBQA</th><th>HS</th><th>MMLU</th><th>OOD Avg</th></tr>
    </thead>
    <tbody>
      <tr><td class="left" rowspan="7"><code>Qwen3-0.6B</code></td><td class="left">Baseline (1&times;)</td><td>33.36%</td><td>34.80%</td><td>41.33%</td><td>32.00%</td><td>36.04%</td></tr>
      <tr><td class="left">Contextual Calib. [25] (2&times;)</td><td>33.19%</td><td>35.20%</td><td>40.33%</td><td>29.33%</td><td>34.95%</td></tr>
      <tr><td class="left">DC-PMI [9] (2&times;)</td><td>37.80%</td><td>39.20%</td><td>38.00%</td><td>33.67%</td><td>36.96%</td></tr>
      <tr><td class="left">5-Shot Prompting (+171 tok)</td><td>39.25%</td><td>38.20%</td><td>41.33%</td><td>34.33%</td><td>37.95%</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep, 1&times;)</td><td>38.91%</td><td>37.80%</td><td>41.33%</td><td>33.00%</td><td>37.38%</td></tr>
      <tr><td class="left"><b>ASWS (Ours, 1&times;, 0 extra tok)</b></td><td class="best">40.02%</td><td>38.20%</td><td>41.67%</td><td class="best">37.33%</td><td>39.07%</td></tr>
      <tr><td class="left"><b>ASWS + 5-Shot (Stacked, +171 tok)</b></td><td class="best">40.02%</td><td class="best">39.40%</td><td class="best">42.00%</td><td>36.67%</td><td class="best">39.36%</td></tr>
      <tr class="group-sep"><td class="left" rowspan="7"><code>OLMo-2-1B</code></td><td class="left">Baseline (1&times;)</td><td>42.49%</td><td>40.00%</td><td>54.33%</td><td>37.67%</td><td>44.00%</td></tr>
      <tr><td class="left">Contextual Calib. [25] (2&times;)</td><td>40.53%</td><td>39.60%</td><td>49.67%</td><td>34.33%</td><td>41.20%</td></tr>
      <tr><td class="left">DC-PMI [9] (2&times;)</td><td>44.03%</td><td>48.00%</td><td>43.33%</td><td>38.33%</td><td>43.22%</td></tr>
      <tr><td class="left">5-Shot Prompting (+171 tok)</td><td>46.25%</td><td>46.20%</td><td>54.33%</td><td class="best">40.33%</td><td>46.95%</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep, 1&times;)</td><td>46.50%</td><td>42.20%</td><td>54.33%</td><td class="best">40.33%</td><td>45.62%</td></tr>
      <tr><td class="left"><b>ASWS (Ours, 1&times;, 0 extra tok)</b></td><td>48.63%</td><td>45.00%</td><td>53.33%</td><td>38.67%</td><td>45.67%</td></tr>
      <tr><td class="left"><b>ASWS + 5-Shot (Stacked, +171 tok)</b></td><td class="best">50.43%</td><td class="best">48.60%</td><td class="best">55.00%</td><td>39.67%</td><td class="best">47.76%</td></tr>
    </tbody>
  </table>
</div>

<figure class="narrow">
  <img src="{imgs['fig3_fluency_pareto']}" alt="Accuracy vs Fluency Pareto">
  <figcaption><b>Figure 3:</b> Accuracy gain vs. fluency drift across Pre-Norm, reordered-norm (<code>OLMo-2-1B</code>), and hybrid models. ASWS stays inside the safe fluency regime (PPL &le; 1.8&times; base) while Raw 1-Shot Grad triggers large perplexity spikes.</figcaption>
</figure>

<h3>5.4 Cross-Dataset Calibration: Calibrating Strictly from <code>OpenBookQA-train</code></h3>
<p>To verify that ASWS does not depend on calibrating specifically from <code>ARC-Challenge</code>, we extracted single-shot ASWS updates strictly from <i>N</i> = 250 examples of <code>OpenBookQA-train</code> [14] (<b>zero <code>ARC</code> data</b>), transferring each model's ARC-selected step size &alpha; <i>without retuning</i>, across three models from three distinct families: Pre-Norm <code>Qwen3-0.6B</code>, reordered-norm <code>OLMo-2-1B</code>, and 3:1 hybrid <code>Qwen3.5-2B</code> (both <code>mlp_linear_attn</code> and DeltaNet-only <code>linear_attn_all</code>). Table 7 summarizes the results. Every model gains in-domain <code>OpenBookQA</code> accuracy (<b>+2.40% to +7.20%</b>, <i>p</i> &le; 9.3&times;10<sup>&minus;4</sup> on <code>OLMo-2-1B</code> and <code>Qwen3.5-2B</code>). More importantly, on <code>Qwen3-0.6B</code> and hybrid <code>Qwen3.5-2B</code>, calibrating strictly from <code>OpenBookQA-train</code> transfers <i>bidirectionally</i> to unseen <code>ARC-test</code> (<b>+5.55% to +7.93%</b>, all <i>p</i> &le; 10<sup>&minus;6</sup>) and <code>MMLU</code> (<b>+3.00% to +8.34%</b>, <i>p</i> = 1.7&times;10<sup>&minus;4</sup> on <code>Qwen3.5-2B</code>) with minimal fluency drift&mdash;even when editing <i>only</i> Gated DeltaNet output projections (&Delta;PPL = +0.02). On <code>OLMo-2-1B</code>, transferring &alpha; = 0.005 un-tuned boosts in-domain <code>OpenBookQA</code> strongly (+6.60%, <i>p</i> = 9.3&times;10<sup>&minus;4</sup>) but elevates perplexity (15.05 &rarr; 30.17) and nudges <code>ARC-test</code> slightly below baseline (&minus;2.39%, <i>p</i> = 0.080), showing that sensitive post-sublayer-norm checkpoints benefit from per-source &alpha; validation rather than blind step-size transfer.</p>

<div class="table-wrap">
  <div class="table-caption"><b>Table 7:</b> Second calibration source verification: ASWS calibrated strictly from <i>N</i> = 250 <code>OpenBookQA-train</code> examples (<b>zero <code>ARC</code> data</b>, <i>k</i> = 8, &rho; = 0.2, transferring each model's ARC-selected &alpha; without retuning). <code>OBQA</code> is in-domain; <code>ARC-test</code> (<i>N</i> = 1,172), <code>HS</code>, and <code>MMLU</code> are strictly unseen cross-dataset transfer.</div>
  <table>
    <thead>
      <tr><th class="left">Model (Target, &alpha;)</th><th class="left">Setting</th><th>OBQA (ID)</th><th>&Delta;OBQA (<i>p</i>)</th><th>ARC-test (OOD)</th><th>&Delta;ARC (<i>p</i>)</th><th>MMLU</th><th>PPL &darr;</th></tr>
    </thead>
    <tbody>
      <tr><td class="left" rowspan="2"><code>Qwen3-0.6B</code><br><small>(<code>mlp_all</code>, 0.005)</small></td><td class="left">Baseline</td><td>34.80%</td><td>&mdash;</td><td>33.36%</td><td>&mdash;</td><td>32.00%</td><td>21.78</td></tr>
      <tr><td class="left"><b>ASWS (OBQA-cal)</b></td><td class="best">37.20%</td><td>+2.40% (0.201)</td><td class="best">38.91%</td><td class="best">+5.55% (10<sup>&minus;6</sup>)</td><td class="best">35.00%</td><td>22.02</td></tr>
      <tr class="group-sep"><td class="left" rowspan="2"><code>OLMo-2-1B</code><br><small>(<code>mlp_all</code>, 0.005)</small></td><td class="left">Baseline</td><td>40.00%</td><td>&mdash;</td><td>42.49%</td><td>&mdash;</td><td>37.67%</td><td>15.05</td></tr>
      <tr><td class="left"><b>ASWS (OBQA-cal)</b></td><td class="best">46.60%</td><td class="best">+6.60% (9.3&times;10<sup>&minus;4</sup>)</td><td>40.10%</td><td>&minus;2.39% (0.080)</td><td>36.00%</td><td>30.17</td></tr>
      <tr class="group-sep"><td class="left" rowspan="3"><code>Qwen3.5-2B</code><br><small>(Hybrid 3:1)</small></td><td class="left">Baseline</td><td>36.00%</td><td>&mdash;</td><td>42.24%</td><td>&mdash;</td><td>38.33%</td><td>11.19</td></tr>
      <tr><td class="left"><b>ASWS (<code>mlp_lin</code>, 0.008)</b></td><td class="best">43.20%</td><td class="best">+7.20% (7.0&times;10<sup>&minus;5</sup>)</td><td class="best">50.17%</td><td class="best">+7.93% (&lt;10<sup>&minus;6</sup>)</td><td class="best">46.67%</td><td>11.61</td></tr>
      <tr><td class="left"><b>ASWS (DeltaNet-only, 0.003)</b></td><td class="best">42.60%</td><td class="best">+6.60% (6.7&times;10<sup>&minus;5</sup>)</td><td class="best">48.29%</td><td class="best">+6.05% (&lt;10<sup>&minus;6</sup>)</td><td>41.33%</td><td class="best">11.21</td></tr>
    </tbody>
  </table>
</div>

<h2>6. Diagnostic Ablations and Regime Boundary</h2>
<p>Figure 4 summarizes our controlled ablations on <code>Qwen3-0.6B</code>:</p>
<ol>
  <li><b>Symmetric CSWS vs. ASWS:</b> Forward-only linear cross-covariance yields +1.5% for both +&alpha; and &minus;&alpha; on <code>ARC-val</code>, confirming Proposition 1.</li>
  <li><b>Contrastive vs. Non-Contrastive SFT on Open-Ended CoT:</b> Applying single-shot whitened surgery using only positive <code>GSM8K</code> [3] solutions (log <i>P</i>(<i>y</i><sup>+</sup> | <i>q</i>) without a negative contrast) collapses <code>GSM8K</code> (<i>N</i> = 40) from <b>42.50% to 5.00%</b>, shrinking generation time from 205.8s to 16.6s as the dominant singular vector triggers immediate <code>&lt;eos&gt;</code> emission. Unwhitened raw gradient collapses <code>GSM8K</code> (<i>N</i> = 30) to <b>0.00%</b> via repetition loops.</li>
  <li><b>On-Policy Contrastive <code>GSM8K-200</code> Regime Boundary:</b> Collecting 56 on-policy mistake pairs (<i>y</i><sup>+</sup>, <i>y</i><sup>&minus;</sup>) from 100 <code>GSM8K</code> training problems (omitting <code>&lt;eos&gt;</code>) eliminates premature stopping and preserves exact accuracy on 200 unseen <code>GSM8K</code> test problems (<b>49.50%</b> baseline vs. <b>49.50%</b> ASWS; McNemar: 29 fixed, 29 broken, <i>p</i> = 1.0) while reducing total generation time by <b>25.7%</b> (1124.2s &rarr; 835.2s). Together with our <code>Gemma-3-4B-it</code> observation, this delineates the practical operating regime of single-shot linear surgery: it excels at calibrating Pre-Norm, reordered-norm, and hybrid multiple-choice decision boundaries (<code>ARC</code>, <code>OpenBookQA</code>, <code>MMLU</code>) and pruning verbose generation, whereas 150+ token nonlinear arithmetic chains require multi-step iterative updates or RL, and multimodal sandwich-norm instruction-tuned checkpoints warrant further study.</li>
</ol>

<figure>
  <img src="{imgs['fig4_diagnostic_ablations']}" alt="Diagnostic Ablations and Regime Boundary">
  <figcaption><b>Figure 4:</b> (a) Diagnostic ablations on <code>Qwen3-0.6B</code> showing why two-sided contrast and covariance whitening are required for stability. (b) Empirical regime boundary comparing discriminative/OOD tasks (&alpha; = 0.005) against the norm-matched random rank-8 control and 200-problem autoregressive <code>GSM8K</code> CoT.</figcaption>
</figure>

<h2>7. Limitations and Future Work</h2>
<p>First, our main gains are evaluated via length-normalized log-probability scoring on multiple-choice benchmarks; while Table 6 shows that on <code>Qwen3-0.6B</code> and <code>OLMo-2-1B</code> ASWS matches or exceeds 1-epoch LoRA and 5-shot prompting (at zero runtime/training overhead), outperforms Contextual Calibration [25] and DC-PMI [9], and composes additively with 5-shot prompting, and Table 7 verifies bidirectional calibration from a second dataset (<code>OpenBookQA-train</code>), evaluating broader non-MC discriminative tasks and comparing directly against activation steering (CAA [15]) and rank-reduction compression (LASER [19]) remain important future work. Second, single-shot linear updates hit clear limits on autoregressive math (<code>GSM8K-200</code> yields zero net accuracy gain), motivating <i>iterative</i> multi-round ASWS (3&ndash;5 small steps with refreshed on-policy negatives) and per-source &alpha; validation on sensitive post-sublayer-norm checkpoints (as noted in Table 7). Third, while <code>OLMo-2-1B</code> confirms that post-sublayer RMSNorm alone does not prevent strong single-shot gains, disentangling which specific aspect of <code>Gemma-3-4B-it</code> (sandwich Pre+Post RMSNorm vs. multimodal instruction-tuned logit calibration) causes its muted response&mdash;for instance by testing a base non-instruct <code>Gemma-3</code> checkpoint&mdash;remains open. Finally, batching our sequential single-example gradient collection pass will reduce wall-clock collection time on larger GPUs.</p>

<h2>8. Conclusion</h2>
<p>We presented <b>ASWS</b>, a single-shot closed-form weight surgery method combining hard-negative pairwise-margin sensitivity, one-sided (input-only) K-FAC / natural-gradient whitening, and GPU-accelerated top-<i>k</i> SVD denoising. Across six of seven models spanning four families (<code>Qwen3</code>, <code>Qwen3.5</code>, AI2 reordered-norm <code>OLMo-2</code>, and Meta <code>Llama-3.2</code>), ASWS delivers +4.52% to +12.62% unseen <code>ARC-Challenge</code> test gains and +1.42% to +5.40% macro OOD transfer at Peak GPU VRAM parity with 1-epoch LoRA. On <code>Qwen3-0.6B</code> and <code>OLMo-2-1B</code>, ASWS statistically matches or numerically exceeds LoRA and 5-shot prompting (<i>p</i> = 0.066&ndash;0.523) and outperforms Contextual Calibration and DC-PMI on <code>ARC-test</code> at zero inference overhead, composes additively with 5-shot prompting (50.43% <code>ARC-test</code> on <code>OLMo-2-1B</code>, <i>p</i> = 2.6&times;10<sup>&minus;4</sup> vs. 5-shot), and transfers bidirectionally to <code>ARC-test</code> (+5.55% to +7.93%, <i>p</i> &le; 10<sup>&minus;6</sup>) when calibrated strictly from <code>OpenBookQA-train</code>. Editing Gated DeltaNet <code>linear_attn.out_proj</code> layers alone yields +9.38% to +10.49% test gains with negligible perplexity drift, while <code>OLMo-2-1B</code> vs. <code>Gemma-3-4B-it</code> and <code>GSM8K-200</code> clarify the architectural and nonlinear CoT operating regime of single-shot linear weight surgery.</p>

<h2>References</h2>
{REFS_HTML}

</body>
</html>
"""


def build_turkish_html(imgs: dict[str, str]) -> str:
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>ASWS Makalesi v3 (Türkçe)</title>
<style>{COMMON_CSS}</style>
</head>
<body>

<header class="paper-header">
  <h1 class="paper-title">Küçük ve Hibrit Dil Modellerinde Çoktan Seçmeli Muhakeme Artışı İçin Tek-Seferlik Kontrastif Spektral Ağırlık Cerrahisi (ASWS)</h1>
  <div class="author-block">
    <div style="display:flex; justify-content:center; gap:20pt; margin-bottom:4pt; font-size:9.1pt;">
      <div>
        <div><strong>Evren Temiz<sup>*</sup></strong></div>
        <div style="font-size:7.9pt;"><a href="mailto:evrentemiz@gmail.com" style="color:#333; text-decoration:none;">evrentemiz@gmail.com</a></div>
        <div style="font-size:7.6pt;"><a href="https://orcid.org/0000-0003-1961-0899" style="color:#005a8f; text-decoration:none;">ORCID: 0000-0003-1961-0899</a></div>
      </div>
      <div>
        <div><strong>Tuncay Yılmaz</strong></div>
        <div style="font-size:7.9pt;"><a href="mailto:tuncayyilmaz28@gmail.com" style="color:#333; text-decoration:none;">tuncayyilmaz28@gmail.com</a></div>
        <div style="font-size:7.6pt;"><a href="https://orcid.org/0009-0009-3149-6532" style="color:#005a8f; text-decoration:none;">ORCID: 0009-0009-3149-6532</a></div>
      </div>
      <div>
        <div><strong>Turan Türkmen</strong></div>
        <div style="font-size:7.9pt;"><a href="mailto:turanturkmen@gmail.com" style="color:#333; text-decoration:none;">turanturkmen@gmail.com</a></div>
        <div style="font-size:7.6pt;"><a href="https://orcid.org/0000-0001-7910-0642" style="color:#005a8f; text-decoration:none;">ORCID: 0000-0001-7910-0642</a></div>
      </div>
    </div>
    <div class="affil">Millî Eğitim Bakanlığı, Türkiye &bull; <sup>*</sup>Sorumlu yazar &bull; Kod: <a href="https://github.com/evrentemiz/ASWS-Weight-Surgery" style="color:#005a8f; text-decoration:none;">github.com/evrentemiz/ASWS-Weight-Surgery</a> &bull; DOI: <a href="https://doi.org/10.5281/zenodo.24659646" style="color:#005a8f; text-decoration:none;">10.5281/zenodo.24659646</a></div>
  </div>
</header>

<div class="abstract-box">
  <div class="abs-title">Özet (Abstract)</div>
  Küçük dil modellerinde (SLM, 0.6B&ndash;4B) çoktan seçmeli muhakeme doğruluğunu artırmak genellikle çok adımlı ince ayar (LoRA/SFT) veya RL gerektirir. Zorlayıcı yanlış seçenek ikili marj duyarlılığını (<i>G</i><sub>&ell;</sub>) çıkaran, tek taraflı giriş-beyazlatmalı doğal-gradyan adımı <i>G</i><sub>&ell;</sub>(<i>C</i><sub>&ell;</sub> + &lambda;<sub>&ell;</sub><i>I</i>)<sup>&minus;1</sup> uygulayan ve ilk-<i>k</i> SVD güncellemesini eğitim epoch'u veya AdamW durum belleği olmadan artık-yol projeksiyonlarına kalıcı olarak birleştiren tek geçişli <b>Asimetrik Spektral Beyazlatmalı Ağırlık Cerrahisi (ASWS)</b> yöntemini öneriyoruz. Dört aileden <b>yedi modelde</b>&mdash;Pre-Norm (<code>Qwen3-0.6B/1.7B</code>, <code>Llama-3.2-3B-Instruct</code>), yeniden sıralı alt-katman çıkışı RMSNorm (<code>OLMo-2-1B</code>), 3:1 hibrit Gated DeltaNet (<code>Qwen3.5-2B/4B</code>) ve çok-kipli sandviç-norm (<code>Gemma-3-4B-it</code>)&mdash;250 <code>ARC-Challenge</code> örneğinden hesaplanan ASWS, <b>yedi modelin altısında</b> görülmemiş <code>ARC-test</code> doğruluğunu (<i>N</i> = 1.172) <b>+%4.52 ila +%12.62</b> (<i>p</i> &lt; 10<sup>&minus;4</sup> &ndash; 10<sup>&minus;6</sup>) artırıp LoRA ile Peak VRAM paritesinde <b>+%1.42 ila +%5.40</b> makro OOD artışı sağlar. <code>Qwen3-0.6B</code> ve <code>OLMo-2-1B</code>'de ASWS, sıfır çıkarım yüküyle <code>ARC-test</code>'te 1-epoch LoRA ve 5-shot istemlemeyle eşleşir veya öne geçer (eşleştirilmiş McNemar <i>p</i> = 0.066&ndash;0.523), bağlamsal kalibrasyon ve DC-PMI'yı geride bırakır; ASWS+5-shot birleşimi <code>OLMo-2-1B</code>'de %50.43'e ulaşır (5-shot'a göre +%4.18, <i>p</i> = 2.6&times;10<sup>&minus;4</sup>). Yalnızca <code>OpenBookQA-train</code> ile kalibrasyon <code>Qwen3-0.6B</code> ve <code>Qwen3.5-2B</code>'de <code>ARC-test</code>'e çift yönlü transfer verir (+%5.55 ila +%7.93, <i>p</i> &le; 10<sup>&minus;6</sup>). DeltaNet-only cerrahi <b>+%9.38</b> (2B) ve <b>+%10.49</b> (4B) ARC-test kazancı (&Delta;PPL &le; &minus;0.002) verir; <code>OLMo-2-1B</code> (+%6.23) <code>Gemma-3-4B-it</code> (+%1.03) sınırını tek başına alt-katman RMSNorm'dan ayırırken <code>GSM8K-200</code> CoT sınırını belirler.
</div>

<h2>1. Giriş</h2>
<p>0.6B&ndash;4B parametre aralığındaki küçük dil modelleri (SLM) uç cihazlarda ve yerel iş istasyonlarında giderek daha fazla kullanılmaktadır; ancak ayırt edici muhakeme güvenilirlikleri büyük modellere kıyasla geride kalmaktadır. İnce ayar (SFT), LoRA [10], Doğrudan Tercih Optimizasyonu (DPO) [18] veya çevrimiçi RL gibi standart eğitim sonrası yöntemler yinelemeli gradyan optimizasyonu, AdamW optimizer durum belleği ve çok adımlı hiperparametre ayarı gerektirir.</p>
<p>İlgi çekici bir alternatif, <i>doğrudan ağırlık cerrahisidir</i>: yinelemeli eğitim döngüleri veya optimizer belleği olmadan mevcut ağırlık matrislerine tek bir kalıcı &Delta;<i>W</i><sub>&ell;</sub> düzeltmesi uygulamak. Literatürdeki ROME [12], MEMIT [13] ve AlphaEdit [4] gibi yöntemler geniş ayırt edici muhakeme yerine yerel olgusal hafıza düzenlemeyi hedeflerken; SVD-LLM [22] ve LASER [19] ağırlık sıkıştırma/budama odaklıdır. Yakın tarihli Weight-Space Programming (WSP) [20] yaklaşımı ise büyük bir ajan LLM'in küçük model ağırlıklarını inceleyip yeniden yazabileceğini göstermiş, ancak pahalı bir dış ajan döngüsüne dayanmıştır.</p>
<p>Bu makalede şu temel soruyu soruyoruz: <i>Tam otomatik, tek-seferlik kapalı-form bir spektral güncelleme farklı model ailelerinde ve normalizasyon düzenlerinde (Pre-Norm, yeniden sıralı alt-katman çıkışı RMSNorm, hibrit Gated DeltaNet ve sandviç-norm) ayırt edici muhakeme ve yanıt kalibrasyonunu çıkarım-zamanı öncül kalibrasyonunun ötesinde iyileştirebilir mi?</i></p>
<p>Önerdiğimiz <b>Asimetrik Spektral Beyazlatmalı Ağırlık Cerrahisi (ASWS)</b> yöntemini dört aileden yedi model (<code>Qwen3/3.5</code>, Meta <code>Llama-3.2</code>, AI2 <code>OLMo-2</code> ve Google <code>Gemma-3</code>) üzerinde sistematik olarak değerlendiriyoruz. Başlıca katkılarımız şunlardır:</p>
<ol>
  <li><b>Çapraz-Aile Tek-Seferlik Ayırt Edici Cerrahi:</b> Altı Pre-Norm, yeniden sıralı norm ve hibrit modelin tamamında (<code>Qwen3-0.6B/1.7B</code>, <code>OLMo-2-1B</code>, <code>Llama-3.2-3B-Instruct</code>, <code>Qwen3.5-2B/4B</code>) 250 <code>ARC-Challenge</code> eğitim örneğinden tek geçişte hesaplanan ASWS, hiç görülmemiş <code>ARC-Challenge test</code> (<i>N</i> = 1.172) doğruluğunu <b>+%4.52 ila +%12.62</b> (<i>p</i> &lt; 10<sup>&minus;4</sup> &ndash; 10<sup>&minus;6</sup>) artırmaktadır. <code>Qwen3-0.6B</code> ve <code>OLMo-2-1B</code>'de ASWS, sıfır eğitim döngüsü veya bağlam-token yüküyle <code>ARC-test</code> üzerinde 1-epoch LoRA (<i>p</i> = 0.263 / <i>p</i> = 0.077; <code>Qwen3-0.6B</code> <code>MMLU</code>'da LoRA'ya göre +%4.33, <i>p</i> = 0.024) ve 5-shot istemleme (<i>p</i> = 0.523 / <i>p</i> = 0.066) ile istatistiksel olarak eşleşmekte veya sayısal olarak öne geçmekte, Bağlamsal Kalibrasyon [25] ve DC-PMI'yı [9] geride bırakmakta ve 5-shot istemlemeyle eklemeli olarak birleşebilmektedir (<code>OLMo-2-1B</code>'de %50.43 <code>ARC-test</code>, 5-shot'a göre +%4.18, <i>p</i> = 2.6&times;10<sup>&minus;4</sup>). Norm-eşleşmeli rastgele rank-<i>k</i> kontrolleri sıfır civarında kalmaktadır (&minus;%0.26 ila +%0.51, tümü <i>p</i> &ge; 0.07), bu da kazanımı yaratanın yalnızca pertürbasyon büyüklüğü değil beyazlatılmış kontrastif yön olduğunu göstermektedir.</li>
  <li><b>Çift Yönlü Çapraz-Veri ve OOD Transferi:</b> <code>ARC-train</code> ile kalibre edilen ASWS, altı Pre-Norm, yeniden sıralı norm ve hibrit modelin tamamında 3 kademeli makro OOD ortalamasını (<code>OpenBookQA</code>, <code>HellaSwag</code>, 57 branşlı <code>MMLU</code>) <b>+%1.42 ila +%5.40</b> yükseltmekte; <code>OLMo-2-1B</code> (<i>p</i> = 0.012) ve <code>Qwen3.5-2B/4B</code> (<i>p</i> &le; 2.6&times;10<sup>&minus;3</sup>) üzerinde <code>OpenBookQA</code>, <code>Qwen3-0.6B/1.7B</code> ve <code>Qwen3.5-2B/4B</code> (<i>p</i> &le; 0.028) üzerinde <code>MMLU</code> artışları anlamlı çıkmaktadır. Ters yönde, sıfır <code>ARC</code> verisiyle yalnızca 250 <code>OpenBookQA-train</code> örneğinden kalibrasyon, test edilen üç ailenin tamamında alan-içi <code>OpenBookQA</code>'yı iyileştirmekte (+%2.40 ila +%7.20, <code>OLMo-2-1B</code> ve <code>Qwen3.5-2B</code>'de <i>p</i> &le; 9.3&times;10<sup>&minus;4</sup>) ve <code>Qwen3-0.6B</code> ile <code>Qwen3.5-2B</code>'de (tam ve DeltaNet-only) <code>ARC-test</code>'e çift yönlü transfer (+%5.55 ila +%7.93, <i>p</i> &le; 10<sup>&minus;6</sup>) vermektedir.</li>
  <li><b>Gated DeltaNet Düzenlenebilirliğinin Tam Test Doğrulaması:</b> <i>Yalnızca</i> Gated DeltaNet <code>linear_attn.out_proj</code> katmanlarını düzenlemek <code>Qwen3.5-2B</code>'de <b>+%9.38</b> ARC-test (<b>+%4.00</b> OOD, PPL 11.193 &rarr; 11.184; tam model <i>k</i>=8 ASWS kazanımının %88.7'si) ve <code>Qwen3.5-4B</code>'de <b>+%10.49</b> ARC-test (<b>+%4.60</b> OOD, PPL 9.806 &rarr; 9.804; 64 artık matristen yalnızca 24'üne dokunarak tam model <code>all_residual</code> kazanımının %90.4'ü) sağlarken, aynı 4B DeltaNet katmanlarında beyazlatılmamış ham gradyan &minus;%24.23 çökmektedir (PPL = 44.68).</li>
  <li><b>Hesaplama Profili, Bellek Paritesi ve Ampirik Yanlışlama:</b> GPU rastgeleleştirilmiş SVD (<code>svd_lowrank</code>) spektral ayrışımı 9.5&times;&ndash;27.5&times; hızlandırarak 2.4s&ndash;32.0s aralığına indirmekte ve ASWS birleşik GX10 kıyaslamalarında 1-epoch LoRA ile Peak GPU VRAM paritesinde çalışmaktadır (tek-gruplu koşularda &minus;476 MB ile +504 MB fark aralığında). Önemli olarak, <code>Gemma-3</code> ile aynı alt-katman çıkışı RMSNorm'unu pre-norm olmadan kullanan <code>OLMo-2-1B</code> (<i>x</i> + RMSNorm(<i>F</i>(<i>x</i>))) +%6.23 ARC-test (<i>p</i> = 2&times;10<sup>&minus;6</sup>) vererek alt-katman çıkışı RMSNorm'unun tek başına ASWS'yi engellediği hipotezini doğrudan yanlışlamakta ve <code>Gemma-3-4B-it</code>'deki sınırlı tepkiyi (+%1.03) sandviç-norm / çok-kipli talimat-uyarlı koşullanmaya daraltmaktadır; <code>GSM8K-200</code> CoT ise doğrusal-olmayan rejim sınırını (%49.50 &rarr; %49.50, %25.7 daha hızlı üretim) belirlemektedir.</li>
</ol>

<h2>2. İlgili Çalışmalar</h2>
<p>Tablo 1, ASWS yöntemini literatürdeki mevcut ağırlık düzenleme ve uyarlama yaklaşımlarıyla konumlandırmaktadır.</p>

<div class="table-wrap">
  <div class="table-caption"><b>Tablo 1:</b> ASWS yönteminin ilgili ağırlık düzenleme, sıkıştırma, yönlendirme ve uyarlama yöntemleriyle karşılaştırması. Birleştirilmiş (merged) LoRA da eğitim sonrası sıfır çıkarım yükü getirir; ASWS ise yinelemeli optimizasyonu ve optimizer durum belleğini ortadan kaldırır.</div>
  <table>
    <thead>
      <tr>
        <th class="left">Yöntem</th>
        <th>Amaç</th>
        <th>Optimizasyon Maliyeti</th>
        <th>Kalıcı Ağırlık</th>
        <th>Hibrit DeltaNet</th>
      </tr>
    </thead>
    <tbody>
      <tr><td class="left">ROME / MEMIT / AlphaEdit [4, 12, 13]</td><td>Olgusal hafıza düzenleme</td><td>Kapalı-form</td><td>Evet</td><td>Hayır</td></tr>
      <tr><td class="left">SVD-LLM / LASER [19, 22]</td><td>Sıkıştırma / budama</td><td>Tek-seferlik SVD</td><td>Evet</td><td>Hayır</td></tr>
      <tr><td class="left">CAA / Steering [15]</td><td>Aktivasyon yönlendirme</td><td>İleri geçiş</td><td>Hayır (runtime hook)</td><td>Hayır</td></tr>
      <tr><td class="left">WSP [20]</td><td>Ajan destekli tamir</td><td>Büyük LLM ajan döngüsü</td><td>Evet</td><td>Sınırlı</td></tr>
      <tr><td class="left">LoRA [10]</td><td>Görev uyarlama</td><td>Çok adımlı AdamW</td><td>Adaptör / birleştirme</td><td>Evet</td></tr>
      <tr><td class="left">K-FAC / EKFAC [6, 11]</td><td>2. mertebe önkoşul.</td><td>Yinelemeli <i>A</i><sub>&ell;</sub><sup>&minus;1</sup>, <i>S</i><sub>&ell;</sub><sup>&minus;1</sup></td><td>Evet</td><td>Hayır</td></tr>
      <tr class="group-sep"><td class="left"><b>ASWS (Bizim Yöntem)</b></td><td><b>Çoktan Seçmeli + OOD</b></td><td><b>Tek geçiş kapalı-form</b></td><td><b>Evet (0 opt. durumu)</b></td><td><b>Evet (incelendi)</b></td></tr>
    </tbody>
  </table>
</div>

<p><b>Doğal Gradyan, K-FAC ve Tek Adımlı Önkoşullandırılmış Güncellemeler.</b> Doğal gradyan inişi [1] parametre gradyanlarını ters Fisher bilgi matrisiyle önkoşullandırır; Kronecker-Çarpanlı Yaklaşık Eğrilik (K-FAC) [11] ve öz-taban iyileştirmesi EKFAC [6] ise katman bazlı eğriliği giriş aktivasyon kovaryansı <i>A</i><sub>&ell;</sub> ile çıkış-gradyan kovaryansı <i>S</i><sub>&ell;</sub>'nin Kronecker çarpımı olarak yakınsar. Bu çerçeveden bakıldığında ASWS'nin temel izdüşümü <i>M</i><sub>&ell;</sub> = <i>G</i><sub>&ell;</sub>(<i>C</i><sub>&ell;</sub> + &lambda;<sub>&ell;</sub><i>I</i>)<sup>&minus;1</sup>, kapalı formda tek seferde uygulanan <i>tek taraflı (yalnızca giriş) bir K-FAC / doğal gradyan adımıdır</i>. Yeni bir ikinci mertebe eniyileyici iddia etmek yerine ASWS, tek-seferlik SLM ağırlık cerrahisine özgü dört tasarım seçimi ve ampirik bulgu sunar: (i) ortak istem-öncül gradyanlarını sadeleştiren zorlayıcı yanlış ikili marj kaybı; (ii) çıkış-gradyan Kronecker çarpanı <i>S</i><sub>&ell;</sub><sup>&minus;1</sup>'i dışarıda bırakarak <i>O</i>(<i>d</i><sub>out</sub><sup>2</sup>) tamponlarından kaçınma ve LoRA ile Peak VRAM paritesini koruma; (iii) rank-1 gürültüsünü bastırıp anında (&alpha;, <i>k</i>) taramasına izin veren ilk-<i>k</i> kesilmiş SVD ve Frobenius ölçek normalizasyonu; ve (iv) hibrit Gated DeltaNet katmanları ile Pre-Norm, yeniden sıralı alt-katman çıkışı RMSNorm ve sandviç-norm mimarileri arasında düzenlenebilirliğin sistematik ayrıştırılması.</p>
<p><b>Bilgi Düzenleme ve Sıfır-Uzayı Koruması.</b> ROME [12], MEMIT [13] ve AlphaEdit [4], mevcut bilgiyi en az bozacak alt-uzaylara izdüşüm yapmak için ikinci mertebeden giriş kovaryans istatistiklerinden yararlanır. ASWS kovaryans-beyazlatmalı sıfır-uzayı koruma geometrisini devralır, ancak yerel olgusal anahtar-değer hedefleri yerine küresel bir kontrastif marj duyarlılık matrisi kullanır.</p>
<p><b>Spektral Ağırlık Müdahalesi ve Hibrit Mimariler.</b> SVD-LLM [22] sıkıştırma öncesi kesmeye duyarlı veri beyazlatması uygular, LASER [19] ise MLP katmanlarında seçici rank indirgemesinin muhakemeyi iyileştirebileceğini gösterir. Öte yandan Gated DeltaNet [23] gibi hibrit lineer-dikkat mimarileri (<code>Qwen3.5</code>'te 3:1 lineer/tam dikkat oranında benimsenmiştir [17]) karesel softmax önbellekleri yerine hızlı-ağırlık ilişkisel durumları korur. Bildiğimiz kadarıyla ASWS, tek-seferlik spektral ağırlık cerrahisini Gated DeltaNet ile Tam Dikkat katmanları arasında ayrıştıran ve Pre-Norm, yeniden sıralı alt-katman çıkışı RMSNorm ve sandviç-norm mimarilerini sistematik olarak kıyaslayan ilk çalışmadır.</p>

<h2>3. Yöntem: ASWS</h2>
<p>Çözücü katman &ell;'deki artık-yola (residual stream) yazan doğrusal projeksiyon matrisi <i>W</i><sub>&ell;</sub> &isin; &#8477;<sup><i>d</i><sub>out</sub> &times; <i>d</i><sub>in</sub></sup> olsun (özellikle <code>mlp.down_proj</code>, <code>self_attn.o_proj</code> veya <code>linear_attn.out_proj</code>). Sabit bir kalibrasyon veri alt-kümesi verildiğinde ASWS, sıfır optimizer-tohum rastgeleliğiyle tamamen deterministiktir.</p>

<h3>3.1 İleri-Geçişli Kontrastif Kovaryans Neden Yön Körüdür?</h3>
<p>Gradyansız ağırlık düzenlemesi için ilk doğal deneme (CSWS), kontrastif gizli durum farkları &Delta;<i>y</i><sub>&ell;,<i>i</i></sub> = <i>y</i><sub>&ell;,<i>i</i></sub><sup>+</sup> &minus; <i>y</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup> ile giriş farkları &Delta;<i>x</i><sub>&ell;,<i>i</i></sub> = <i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup> &minus; <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup> arasındaki çapraz kovaryansı biriktirmektir.</p>
<div class="prop-box">
  <b>Önerme 1 (Doğrusal Çapraz Kovaryansın Yön Simetrisi).</b> Doğrusal <i>y</i> = <i>W</i><sub>&ell;</sub><i>x</i> projeksiyonu için &Delta;<i>y</i><sub>&ell;,<i>i</i></sub> = <i>W</i><sub>&ell;</sub>&Delta;<i>x</i><sub>&ell;,<i>i</i></sub> olduğundan,
  <div style="text-align:center; margin:4pt 0; font-family:'Cambria Math', Georgia, serif;">
    &Sigma;<sub><i>i</i>=1..<i>N</i></sub> &Delta;<i>y</i><sub>&ell;,<i>i</i></sub> &Delta;<i>x</i><sub>&ell;,<i>i</i></sub><sup>&top;</sup> = <i>W</i><sub>&ell;</sub> &Sigma;<sub><i>i</i>=1..<i>N</i></sub> (<i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup> &minus; <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup>)(<i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup> &minus; <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup>)<sup>&top;</sup>
  </div>
  ifadesi (<i>x</i><sup>+</sup>, <i>y</i><sup>+</sup>) &harr; (<i>x</i><sup>&minus;</sup>, <i>y</i><sup>&minus;</sup>) değişimi altında değişmez kalır. Dolayısıyla doğrusal çapraz kovaryans yalnızca ayrım varyansını ölçekler, ancak hangi seçeneğin doğru olduğunu kodlayamaz.
</div>
<p>Deneysel olarak da (Bölüm 6), CSWS altında hem +&alpha; hem &minus;&alpha; aynı +%1.5 salınımı vermiş ve bu durum asimetrik formülasyonumuzu motive etmiştir.</p>

<h3>3.2 Asimetrik Spektral Beyazlatmalı Ağırlık Cerrahisi (ASWS)</h3>
<p>Yinelemeli optimizasyon adımları olmadan <i>N</i> eğitim örneği {{(<i>q<sub>i</sub></i>, <i>c<sub>i</sub></i><sup>+</sup>, {{<i>c<sub>i,j</sub></i><sup>&minus;</sup>}})}} üzerinden tek geçişte simetriyi kırmak için üç adım izlenir:</p>
<p><b>1. Zorlayıcı Yanlış (Hard-Negative) İkili Marj Duyarlılığı.</b> Her <i>q<sub>i</sub></i> sorusu için önce modelin en yüksek olasılık verdiği yanlış seçenek <span class="math-nowrap"><i>c</i><sub><i>i</i></sub><sup>&minus;</sup> = argmax<sub style="font-size:72%; bottom:-0.25em;"><i>c</i> &ne; <i>c</i><span style="font-size:78%; position:relative; top:0.22em;"><i>i</i></span><span style="font-size:78%; position:relative; top:-0.35em;">+</span></sub> &ell;<sub>&theta;</sub>(<i>c</i> | <i>q<sub>i</sub></i>)</span> seçilir (burada &ell;<sub>&theta;</sub>(<i>c</i> | <i>q</i>) uzunluk-normalize log-olasılıktır) ve tek geçişli ikili marj duyarlılığı hesaplanır:</p>
<div class="eq-row">
  <div class="eq-body"><i>G</i><sub>&ell;</sub> = (1 / <i>N</i>) &Sigma;<sub><i>i</i>=1..<i>N</i></sub> &nabla;<sub><i>W</i><sub>&ell;</sub></sub> log &sigma;( &ell;<sub>&theta;</sub>(<i>c<sub>i</sub></i><sup>+</sup> | <i>q<sub>i</sub></i>) &minus; &ell;<sub>&theta;</sub>(<i>c<sub>i</sub></i><sup>&minus;</sup> | <i>q<sub>i</sub></i>) )</div>
  <div class="eq-num">(1)</div>
</div>
<p>Lojistik marj, zor ve yanlış sınıflandırılan örneklere daha yüksek ağırlık verirken <i>c<sub>i</sub></i><sup>+</sup> ile <i>c<sub>i</sub></i><sup>&minus;</sup> arasındaki ortak istem-formatı ve token-öncül gradyanlarını birbirinden çıkararak sıfırlar.</p>

<p><b>2. Giriş Kovaryans Beyazlatma (Doğal Gradyan İzdüşümü).</b> Aynı geçiş sırasında <i>W</i><sub>&ell;</sub>'ye giren ortalama (mean-pooled) giriş aktivasyonları <i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup>, <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup> &isin; &#8477;<sup><i>d</i><sub>in</sub></sup> kaydedilir ve ampirik giriş kovaryansı biriktirilir:</p>
<div class="eq-row">
  <div class="eq-body"><i>C</i><sub>&ell;</sub> = (1 / 2<i>N</i>) &Sigma;<sub><i>i</i>=1..<i>N</i></sub> ( <i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup>(<i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup>)<sup>&top;</sup> + <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup>(<i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup>)<sup>&top;</sup> ), &nbsp;&nbsp; &lambda;<sub>&ell;</sub> = &rho; &middot; tr(<i>C</i><sub>&ell;</sub>) / <i>d</i><sub>in</sub></div>
  <div class="eq-num">(2)</div>
</div>
<p>burada &rho; &gt; 0 ölçekten bağımsız sırt (ridge) katsayısıdır (varsayılan &rho; = 0.2). Aktivasyonların dizi tokenları üzerinden ortalamasını almak dizi-düzeyindeki log-olasılık marjı hedefiyle uyumludur ve token uzunluğuna bağlı tampon bellek olmadan kovaryans birikimini <i>O</i>(<i>d</i><sub>in</sub><sup>2</sup>) bellekte tutar. <i>G</i><sub>&ell;</sub> yüksek enerjili giriş yönlerine karşı beyazlatılır:</p>
<div class="eq-row">
  <div class="eq-body"><i>M</i><sub>&ell;</sub> = <i>G</i><sub>&ell;</sub> (<i>C</i><sub>&ell;</sub> + &lambda;<sub>&ell;</sub><i>I</i>)<sup>&minus;1</sup></div>
  <div class="eq-num">(3)</div>
</div>
<p>Matematiksel olarak Denklem (3), çıkış-gradyan Kronecker çarpanının <i>O</i>(<i>d</i><sub>out</sub><sup>2</sup>) bellek ve ters alma maliyetinden kaçınırken yüksek enerjili giriş yönlerini bastıran tek bir tek taraflı (yalnızca giriş) K-FAC / doğal gradyan önkoşullandırma adımıdır [1, 6, 11].</p>

<p><b>3. Spektral Gürültü Giderme ve Ölçek-Normalize Kalıcı Güncelleme.</b> Rank-1 gürültüsünü bastırmak ve tutarlı muhakeme yönlerini korumak için <i>M</i><sub>&ell;</sub> = <i>U</i><sub>&ell;</sub>&Sigma;<sub>&ell;</sub><i>V</i><sub>&ell;</sub><sup>&top;</sup> ayrışımının ilk <i>k</i> kesilmiş SVD bileşeni alınır (GPU üzerinde <i>q</i> = <i>k</i> + 8 aşırı örnekleme ve 4 alt-uzay iterasyonu ile <code>torch.svd_lowrank</code> kullanılarak hızlandırılır):</p>
<div class="eq-row">
  <div class="eq-body"><i>M&#771;</i><sub>&ell;</sub><sup>(<i>k</i>)</sup> = <i>U</i><sub>&ell;,:<i>k</i></sub> &Sigma;<sub>&ell;,:<i>k</i></sub> <i>V</i><sub>&ell;,:<i>k</i></sub><sup>&top;</sup>, &nbsp;&nbsp;&nbsp; <i>W</i><sub>&ell;</sub> &larr; <i>W</i><sub>&ell;</sub> + &alpha; &middot; (||<i>W</i><sub>&ell;</sub>||<sub>F</sub> / ||<i>M&#771;</i><sub>&ell;</sub><sup>(<i>k</i>)</sup>||<sub>F</sub>) &middot; <i>M&#771;</i><sub>&ell;</sub><sup>(<i>k</i>)</sup></div>
  <div class="eq-num">(4)</div>
</div>
<p>burada &alpha; boyutsuz göreli Frobenius adım boyutudur. Güncelleme <i>W</i><sub>&ell;</sub> içine kalıcı olarak birleştirilir ve SVD hesaplandıktan sonra ek geri yayılım çalıştırmadan keyfi (&alpha;, <i>k</i>) kombinasyonları anında değerlendirilebilir.</p>

<h2>4. Deney Düzeni</h2>
<p><b>Modeller ve Donanım.</b> Dört model ailesinden yedi açık ağırlıklı model <code>bfloat16</code> hassasiyetinde değerlendirilmiştir: (i) <code>Qwen3-0.6B</code> (28 katman, Pre-Norm Transformer) [16]; (ii) <code>Qwen3-1.7B</code> (28 katman, Pre-Norm Transformer); (iii) AI2 <code>OLMo-2-0425-1B</code> (16 katman, pre-norm'suz yeniden sıralı alt-katman çıkışı RMSNorm <i>x</i> + RMSNorm(<i>F</i>(<i>x</i>)) ve QK-Norm kullanan metin tabanlı temel model, kısaca <code>OLMo-2-1B</code>) [21]; (iv) Meta <code>Llama-3.2-3B-Instruct</code> (28 katman, Pre-Norm Transformer) [7]; (v) <code>Qwen3.5-2B</code> (24 katman: 18 Gated DeltaNet + 6 Tam Dikkat, 3:1 hibrit Pre-Norm) [17]; (vi) <code>Qwen3.5-4B</code> (32 katman: 24 Gated DeltaNet + 8 Tam Dikkat, 3:1 hibrit Pre-Norm); ve (vii) Google <code>Gemma-3-4B-it</code> (34 metin çözücü katmanı, sandviç Pre+Post RMSNorm kullanan talimat-uyarlı çok-kipli Transformer) [5]. Birleşik Peak VRAM / süre kıyaslamaları (Tablo 4), DeltaNet-only koşuları, 3 alt-küme kararlılığı ve altı ana model ASUS Ascent GX10 (NVIDIA GB10, 121.6 GB birleşik bellek) üzerinde koşulmuş; <code>OLMo-2-1B</code> (Tablo 2) ve <code>Qwen3-0.6B</code> teşhis amaçlı <code>GSM8K</code>/CSWS ablasyonları (Bölüm 6) ise RTX 5060 Laptop GPU (8 GB VRAM) üzerinde <code>bfloat16</code> ile gerçekleştirilmiştir.</p>
<p><b>Sıfır-Sızıntı Protokolü, Kontroller ve Testler.</b> Tüm ASWS ve taban düzenlemeleri yalnızca <code>ARC-Challenge train</code> setindeki <i>N</i> = 250 örnekten çıkarılmıştır [2]. Hiperparametreler (&alpha;, bileşen grubu) <code>ARC-Challenge validation</code> (<i>N</i> = 200) üzerinde seçilmiştir. Nihai değerlendirme şu setlerde yapılmıştır:</p>
<ul>
  <li><b>Alan-İçi Test:</b> Hiç görülmemiş tam <code>ARC-Challenge test</code> (<i>N</i> = 1.172).</li>
  <li><b>3 Kademeli OOD Paketi (<i>N</i> = 1.100):</b> <code>OpenBookQA test</code> (<i>N</i> = 500) [14], <code>HellaSwag val</code> (<i>N</i> = 300) [24] ve 57 branşlı <code>MMLU test</code> (<i>N</i> = 300, branş başına &approx;5 soru) [8]. <code>OOD Ort.</code> bu üç testin ağırlıksız makro ortalamasıdır; <i>N</i> = 300 alt kümelerinin eşleştirilmiş anlamlılık testleriyle desteklenmedikçe &plusmn;5% sonlu örneklem çözünürlüğü taşıdığı not edilir.</li>
  <li><b>Akıcılık, Anlamlılık ve Kontroller:</b> 50 soru metni üzerinde akıcılık (<code>Prompt PPL</code>), yalnızca görülmemiş test ve OOD setlerinde iki yönlü eşleştirilmiş McNemar testleri, deterministik norm-eşleşmeli rastgele rank-<i>k</i> kontrolü (tam &alpha;||<i>W</i><sub>&ell;</sub>||<sub>F</sub> normuna ölçeklenmiş <i>AB</i>), 3 alt-küme veri örnekleme varyansı (seed &isin; {{0, 1, 2}}) ve <code>torch.cuda.max_memory_allocated()</code> ile Peak GPU VRAM ölçümü.</li>
  <li><b>Adil 1-Epoch LoRA Tabanı:</b> Aynı 250 <code>ARC-train</code> örneği, aynı zorlayıcı yanlış ikili marj amacı ve aynı hedef bileşen grubu üzerinde eğitilen saf PyTorch LoRA (LoRA rank <i>r</i> = 8, lora_alpha = 16, 1 epoch AdamW, lr = 10<sup>&minus;4</sup>, grad accum 4).</li>
</ul>

<h2>5. Ana Sonuçlar</h2>
<h3>5.1 Çapraz-Aile Ölçekleme, Yeniden Sıralı Norm Doğrulaması ve Sandviç-Norm Gözlemi</h3>
<p>Tablo 2 ve Şekil 1, her model için doğrulama setinde seçilen konfigürasyonla (ek olarak özel DeltaNet-only test koşularıyla) yedi modeldeki ana sonuçları özetlemektedir. <b>Yedi modelin altısında&mdash;tüm Pre-Norm, yeniden sıralı norm ve hibrit modellerde</b>&mdash;ASWS hem görülmemiş <code>ARC-Challenge</code> test doğruluğunu (<b>+%4.52 ila +%12.62</b>, tümü <i>p</i> &lt; 10<sup>&minus;4</sup> &ndash; 10<sup>&minus;6</sup>) hem de 3 kademeli makro OOD ortalamasını (<b>+%1.42 ila +%5.40</b>) tutarlı biçimde artırmıştır. Özellikle aynı tam <i>N</i> = 1.172 / <i>N</i> = 1.100 protokolünde değerlendirilen iki temel modelde ASWS, 1-epoch LoRA ile <code>ARC-test</code> üzerinde istatistiksel olarak eşleşmekte veya sayısal olarak öne geçmektedir: <code>Qwen3-0.6B</code> (Tablo 2'de %40.02 vs. %39.16; RTX 5060 eşleştirilmiş McNemar %40.02 vs. %38.91, <code>ARC-test</code>'te <i>p</i> = 0.263 ve <code>MMLU</code>'da +%4.33, <i>p</i> = 0.024) ve <code>OLMo-2-1B</code> (Tablo 2'de %48.72 vs. %46.50; eşleştirilmiş McNemar %48.63 vs. %46.50, <code>ARC-test</code>'te <i>p</i> = 0.077; buna karşın LoRA, <code>OLMo-2-1B</code>'de makro OOD ortalamasında %45.62 vs. %45.49 ve PPL'de 15.02 vs. 19.25, yani ASWS'te +%28 kaymaya kıyasla hafifçe öndedir). Meta <code>Llama-3.2-3B-Instruct</code> üzerinde ASWS <code>ARC-test</code> skorunu <b>+%7.85</b> (%45.14 &rarr; %52.99, <i>p</i> &lt; 10<sup>&minus;6</sup>) ve <code>OOD Ort.</code> skorunu <b>+%1.42</b> artırırken PPL neredeyse sabit kalmıştır (18.39 &rarr; 18.51). Rastgele rank-8 kontrolü koşulan tüm modellerde (<code>Qwen3-0.6B</code>, <code>OLMo-2-1B</code>, <code>Llama-3.2-3B</code>, <code>Qwen3.5-2B/4B</code>) norm-eşleşmeli rastgele pertürbasyonlar &minus;%0.26 ila +%0.51 arasında kalmış (tümü <i>p</i> &ge; 0.07; <code>OLMo-2-1B</code>'de tam %0.00, <i>p</i> = 1.0), kazanımların yalnızca &alpha; büyüklüğündeki bir rank-8 pertürbasyondan değil beyazlatılmış kontrastif gradyan yönünden kaynaklandığını göstermiştir.</p>
<p><b>Kovaryans Beyazlatmanın Rolü.</b> Aynı &alpha; adımında beyazlatılmamış <code>Ham Gradyan</code> ile kıyaslama, beyazlatmanın <i>spektral kararlılık ve akıcılık koruması</i> için zorunlu olduğunu ortaya koyar. <code>Qwen3.5-2B</code>'de &alpha; = 0.008 için <code>Ham Gradyan</code> daha yüksek çoktan seçmeli doğruluk (<b>%57.00</b> ARC-test, <b>%47.29</b> OOD) almış, ancak perplexity'yi +%76 artırmıştır (11.19 &rarr; 19.70). <code>Qwen3.5-2B</code>'de adım &alpha; = 0.020'ye çıkarıldığında <code>Ham Gradyan</code> tamamen çökmüştür (PPL = 4.41&times;10<sup>8</sup>, OOD &minus;%4.36). Bundan bağımsız olarak kendi seçilen adım boyutlarında (&alpha; = 0.003&ndash;0.008) <code>Ham Gradyan</code>; <code>Qwen3-0.6B</code> (PPL = 369.5, &minus;%0.68), <code>Qwen3-1.7B</code> (PPL = 3877.7, &minus;%12.97), <code>OLMo-2-1B</code> (PPL = 71.90, +%2.05 anlamsız <i>p</i> = 0.22, OOD %0.00), <code>Llama-3.2-3B</code> (PPL = 5430.7, &minus;%19.88) ve <code>Qwen3.5-4B</code> DeltaNet-only (PPL = 44.68, &minus;%24.23) modellerinde akıcılığı ve/veya doğruluğu bozmuştur. Beyazlatma tüm Pre-Norm, yeniden sıralı norm ve hibrit modellerde akıcılığı güvenli sınırda tutar.</p>
<p><b>Alt-Katman Çıkışı RMSNorm Sönümleme Hipotezinin <code>OLMo-2-1B</code> ile Yanlışlanması ve Sandviç-Norm <code>Gemma-3-4B-it</code>.</b> Alt-katman çıkışlarında sandviç Pre+Post RMSNorm kullanan talimat-uyarlı çok-kipli Google <code>Gemma-3-4B-it</code> modelinde tek-seferlik artışlar sınırlı kalmıştır: &alpha; = 0.003'te ASWS aşım yaparak skoru düşürür (%56.14 &rarr; %50.00); &alpha; = 0.0006'ya indirildiğinde ise <code>full_attn_all</code> üzerinde yalnızca +%1.03 ARC-test (%57.17, <i>p</i> = 0.16) ve &minus;%0.51 OOD değişimi elde edilir (PPL = 30.15; LoRA +%6.83). Üstelik &alpha; = 0.0006'da beyazlatılmamış <code>Ham Gradyan</code> hem ARC-test (+%1.28 vs. +%1.03) hem de akıcılık (PPL: 29.68 &rarr; 25.59 vs. 30.15) açısından ASWS'ten hafifçe daha iyi sonuç verir. Bu sönümlemenin tek başına alt-katman çıkışı RMSNorm'undan kaynaklanıp kaynaklanmadığını sınamak için, çok-kipli ve talimat-uyarlı karıştırıcılar olmadan <code>Gemma-3</code> ile <i>birebir aynı</i> alt-katman çıkışı RMSNorm'unu pre-norm'suz kullanan AI2 <code>OLMo-2-1B</code> (yeniden sıralı norm, <i>x</i> + RMSNorm(<i>F</i>(<i>x</i>)); klasik Post-LN LN(<i>x</i> + <i>F</i>(<i>x</i>))'den farklıdır) değerlendirilmiştir. Sönümleme hipotezinin aksine <code>OLMo-2-1B</code>, ASWS'ye (<code>mlp_all</code>, &alpha; = 0.005) güçlü yanıt vermiştir: <b>+%6.23</b> ARC-test (%42.49 &rarr; %48.72, <i>p</i> = 2&times;10<sup>&minus;6</sup>, 1-epoch LoRA'nın %46.50 skorunu sayısal olarak aşarak, eşleştirilmiş <i>p</i> = 0.077), <b>+%1.49</b> OOD Ort. (<code>OpenBookQA</code> +%4.80, <i>p</i> = 0.012), sınırlı akıcılık kayması (PPL: 15.05 &rarr; 19.25; Ham Gradyan 71.90), %0.00 rastgele rank-8 kontrolü (<i>p</i> = 1.0) ve güçlü işaret terslenmesi (&alpha; = &minus;0.005'te &minus;%10.0 ila &minus;%13.0). Dolayısıyla alt-katman çıkışı RMSNorm'u tek başına ASWS'yi <i>engellememekte</i>; <code>Gemma-3-4B-it</code>'deki sınırlı tepki sandviç Pre+Post RMSNorm, çok-kipli ön eğitim ve önceden kalibre edilmiş talimat-uyarlı logitlerin birleşimine özgü görünmektedir.</p>

<div class="table-wrap table-compact">
  <div class="table-caption"><b>Tablo 2:</b> Dört model ailesinde ana ölçekleme, DeltaNet-only test doğrulaması, rastgele rank-8 kontrolleri ve OOD genelleme sonuçları (aksi belirtilmedikçe ASWS için <i>k</i> = 8, LoRA için <i>r</i> = 8). <code>OOD Ort.</code>; <code>OpenBookQA</code> (<i>N</i> = 500), <code>HellaSwag</code> (<i>N</i> = 300) ve <code>MMLU</code> (<i>N</i> = 300) ağırlıksız makro ortalamasıdır. &Dagger;RTX 5060 Laptop GPU (8 GB, <code>bfloat16</code>) üzerinde değerlendirilmiştir; diğer altı model ASUS Ascent GX10'da koşulmuştur.</div>
  <table>
    <thead>
      <tr><th class="left">Model (Aile / Norm)</th><th class="left">Yöntem</th><th>ARC-test</th><th>&Delta;ARC</th><th>OBQA</th><th>HS</th><th>MMLU</th><th>OOD Ort.</th><th>PPL &darr;</th></tr>
    </thead>
    <tbody>
      <tr><td class="left" rowspan="5"><code>Qwen3-0.6B</code><br><small>(Pre-Norm)</small></td><td class="left">Baseline</td><td>%33.19</td><td>&mdash;</td><td>%34.80</td><td>%41.00</td><td>%32.00</td><td>%35.93</td><td>21.83</td></tr>
      <tr><td class="left">Ham Gradyan (&alpha;=0.005)</td><td>%32.51</td><td>&minus;%0.68</td><td>%29.60</td><td>%40.33</td><td>%27.00</td><td>%32.31</td><td class="bad">369.50</td></tr>
      <tr><td class="left">Rastgele Rank-8 (0.005)</td><td>%33.70</td><td>+%0.51</td><td>%34.80</td><td>%41.00</td><td>%32.00</td><td>%35.93</td><td>21.76</td></tr>
      <tr><td class="left"><b>ASWS (<code>mlp_all</code>, 0.005)</b></td><td class="best">%40.02</td><td class="best">+%6.83</td><td>%37.60</td><td>%40.67</td><td class="best">%37.00</td><td class="best">%38.42</td><td>22.38</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>%39.16</td><td>+%5.97</td><td>%38.20</td><td>%41.33</td><td>%33.00</td><td>%37.51</td><td>21.09</td></tr>

      <tr class="group-sep"><td class="left" rowspan="4"><code>Qwen3-1.7B</code><br><small>(Pre-Norm)</small></td><td class="left">Baseline</td><td>%41.64</td><td>&mdash;</td><td>%40.60</td><td>%43.33</td><td>%38.33</td><td>%40.75</td><td>17.31</td></tr>
      <tr><td class="left">Ham Gradyan (&alpha;=0.003)</td><td>%28.67</td><td class="bad">&minus;%12.97</td><td>%25.80</td><td>%38.00</td><td>%27.00</td><td>%30.27</td><td class="bad">3877.68</td></tr>
      <tr><td class="left"><b>ASWS (<code>all_res</code>, 0.003)</b></td><td class="best">%46.16</td><td class="best">+%4.52</td><td class="best">%41.40</td><td class="best">%43.67</td><td class="best">%43.67</td><td class="best">%42.91</td><td>19.70</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>%51.88</td><td>+%10.24</td><td>%45.00</td><td>%43.33</td><td>%46.33</td><td>%44.89</td><td>15.25</td></tr>

      <tr class="group-sep"><td class="left" rowspan="5"><code>OLMo-2-1B</code>&Dagger;<br><small>(AI2 Yeniden Sıralı)</small></td><td class="left">Baseline</td><td>%42.49</td><td>&mdash;</td><td>%40.00</td><td>%54.33</td><td>%37.67</td><td>%44.00</td><td>15.05</td></tr>
      <tr><td class="left">Ham Gradyan (&alpha;=0.005)</td><td>%44.54</td><td>+%2.05</td><td>%43.00</td><td>%53.00</td><td>%36.00</td><td>%44.00</td><td class="bad">71.90</td></tr>
      <tr><td class="left">Rastgele Rank-8 (0.005)</td><td>%42.49</td><td>%0.00</td><td>%39.60</td><td>%54.33</td><td>%37.33</td><td>%43.75</td><td>15.01</td></tr>
      <tr><td class="left"><b>ASWS (<code>mlp_all</code>, 0.005)</b></td><td class="best">%48.72</td><td class="best">+%6.23</td><td class="best">%44.80</td><td>%53.00</td><td class="best">%38.67</td><td class="best">%45.49</td><td>19.25</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>%46.50</td><td>+%4.01</td><td>%42.20</td><td>%54.33</td><td>%40.33</td><td>%45.62</td><td>15.02</td></tr>

      <tr class="group-sep"><td class="left" rowspan="5"><code>Llama-3.2-3B</code><br><small>(Meta Pre-Norm)</small></td><td class="left">Baseline</td><td>%45.14</td><td>&mdash;</td><td>%43.20</td><td>%57.33</td><td>%41.00</td><td>%47.18</td><td>18.39</td></tr>
      <tr><td class="left">Ham Gradyan (&alpha;=0.005)</td><td>%25.26</td><td class="bad">&minus;%19.88</td><td>%20.20</td><td>%29.67</td><td>%26.00</td><td>%25.29</td><td class="bad">5430.71</td></tr>
      <tr><td class="left">Rastgele Rank-8 (0.005)</td><td>%44.88</td><td>&minus;%0.26</td><td>%43.20</td><td>%57.33</td><td>%41.33</td><td>%47.29</td><td>18.34</td></tr>
      <tr><td class="left"><b>ASWS (<code>all_res</code>, 0.005)</b></td><td class="best">%52.99</td><td class="best">+%7.85</td><td class="best">%45.80</td><td class="best">%57.67</td><td class="best">%42.33</td><td class="best">%48.60</td><td class="best">18.51</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>%59.73</td><td>+%14.59</td><td>%53.80</td><td>%59.67</td><td>%46.00</td><td>%53.16</td><td>17.99</td></tr>

      <tr class="group-sep"><td class="left" rowspan="8"><code>Qwen3.5-2B</code><br><small>(Hibrit 3:1)</small></td><td class="left">Baseline</td><td>%42.24</td><td>&mdash;</td><td>%36.00</td><td>%48.33</td><td>%38.33</td><td>%40.89</td><td>11.19</td></tr>
      <tr><td class="left">Ham Gradyan (&alpha;=0.008)</td><td>%57.00</td><td>+%14.76</td><td>%44.20</td><td>%51.67</td><td>%46.00</td><td>%47.29</td><td>19.70</td></tr>
      <tr><td class="left">Ham Gradyan (&alpha;=0.020)</td><td>%42.58</td><td>+%0.34</td><td>%33.60</td><td>%41.33</td><td>%34.67</td><td>%36.53</td><td class="bad">4.41&times;10<sup>8</sup></td></tr>
      <tr><td class="left">Rastgele Rank-8 (DeltaNet)</td><td>%42.06</td><td>&minus;%0.18</td><td>%36.20</td><td>%49.00</td><td>%39.67</td><td>%41.62</td><td>11.19</td></tr>
      <tr><td class="left"><b>ASWS DeltaNet-Only (0.003)</b></td><td class="best">%51.62</td><td class="best">+%9.38</td><td class="best">%42.00</td><td>%48.67</td><td class="best">%44.00</td><td class="best">%44.89</td><td class="best">11.18</td></tr>
      <tr><td class="left"><b>ASWS (<i>k</i>=8, &alpha;=0.008)</b></td><td class="best">%52.82</td><td class="best">+%10.58</td><td class="best">%43.20</td><td class="best">%49.33</td><td class="best">%46.33</td><td class="best">%46.29</td><td>12.15</td></tr>
      <tr><td class="left"><b>ASWS (<i>k</i>=32, &alpha;=0.020)</b></td><td class="best">%54.86</td><td class="best">+%12.62</td><td class="best">%45.20</td><td class="best">%49.33</td><td>%42.33</td><td class="best">%45.62</td><td>16.33</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>%61.35</td><td>+%19.11</td><td>%49.40</td><td>%50.00</td><td>%50.67</td><td>%50.02</td><td>10.99</td></tr>

      <tr class="group-sep"><td class="left" rowspan="7"><code>Qwen3.5-4B</code><br><small>(Hibrit 3:1)</small></td><td class="left">Baseline</td><td>%52.22</td><td>&mdash;</td><td>%41.20</td><td>%57.67</td><td>%43.67</td><td>%47.51</td><td>9.81</td></tr>
      <tr><td class="left">Ham Gradyan (<code>all_res</code>, 0.005)</td><td>%57.42</td><td>+%5.20</td><td>%46.40</td><td>%52.00</td><td>%42.33</td><td>%46.91</td><td class="bad">68.49</td></tr>
      <tr><td class="left">Ham Gradyan (DeltaNet, 0.008)</td><td>%27.99</td><td class="bad">&minus;%24.23</td><td>%28.80</td><td>%36.00</td><td>%29.33</td><td>%31.38</td><td class="bad">44.68</td></tr>
      <tr><td class="left">Rastgele Rank-8 (DeltaNet)</td><td>%52.73</td><td>+%0.51</td><td>%41.40</td><td>%57.33</td><td>%44.00</td><td>%47.58</td><td>9.82</td></tr>
      <tr><td class="left"><b>ASWS DeltaNet-Only (0.008)</b></td><td class="best">%62.71</td><td class="best">+%10.49</td><td class="best">%47.00</td><td>%57.33</td><td class="best">%52.00</td><td class="best">%52.11</td><td class="best">9.80</td></tr>
      <tr><td class="left"><b>ASWS (<code>all_res</code>, 0.005)</b></td><td class="best">%63.82</td><td class="best">+%11.60</td><td class="best">%48.00</td><td>%56.33</td><td class="best">%53.33</td><td class="best">%52.55</td><td>10.73</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>%75.68</td><td>+%23.46</td><td>%57.80</td><td>%61.00</td><td>%57.00</td><td>%58.60</td><td>9.84</td></tr>

      <tr class="group-sep"><td class="left" rowspan="5"><code>Gemma-3-4B-it</code><br><small>(Google Sandviç-Norm)</small></td><td class="left">Baseline</td><td>%56.14</td><td>&mdash;</td><td>%46.60</td><td>%58.33</td><td>%43.33</td><td>%49.42</td><td>29.68</td></tr>
      <tr><td class="left">Ham Gradyan (<code>full_attn</code>, 0.0006)</td><td>%57.42</td><td>+%1.28</td><td>%46.60</td><td>%57.33</td><td>%43.00</td><td>%48.98</td><td>25.59</td></tr>
      <tr><td class="left">ASWS (<code>full_attn</code>, 0.003)</td><td>%50.00</td><td>&minus;%6.14</td><td>%45.20</td><td>%58.00</td><td>%41.67</td><td>%48.29</td><td>32.15</td></tr>
      <tr><td class="left">ASWS (<code>full_attn</code>, 0.0006)</td><td>%57.17</td><td>+%1.03</td><td>%46.40</td><td>%58.33</td><td>%42.00</td><td>%48.91</td><td>30.15</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>%62.97</td><td>+%6.83</td><td>%50.40</td><td>%58.33</td><td>%46.67</td><td>%51.80</td><td>26.38</td></tr>
    </tbody>
  </table>
</div>

<figure>
  <img src="{imgs['fig1_scaling_and_ood']}" alt="Çapraz Aile Ölçekleme ve OOD Genelleme">
  <figcaption><b>Şekil 1:</b> Dört aileden yedi modelde (a) hiç görülmemiş <code>ARC-Challenge</code> test (<i>N</i> = 1.172) ve (b) 3 kademeli makro OOD ortalaması (<i>N</i> = 1.100). ASWS tüm Pre-Norm, yeniden sıralı alt-katman çıkışı RMSNorm (<code>OLMo-2-1B</code>, <code>ARC-test</code>'te 1-epoch LoRA ile eşleşip sayısal olarak öne geçerek) ve hibrit modellerde akıcılığı koruyarak doğruluğu artırırken Ham Gradyan 1.7B, Llama-3.2-3B ve 4B DeltaNet'te çökmekte; <code>Gemma-3-4B-it</code> ise çok-kipli sandviç-norm modelde gözlenen sınırlı tepkiyi göstermektedir.</figcaption>
</figure>

<h3>5.2 Hibrit Bileşen Ayrıştırması ve DeltaNet Test Doğrulaması</h3>
<p>Benzer başlangıç başarımına sahip saf Pre-Norm <code>Qwen3-1.7B</code> (%41.64 ARC-test) ile hibrit <code>Qwen3.5-2B</code> (%42.24 ARC-test) ampirik olarak karşılaştırıldığında <code>Qwen3.5-2B</code>'de 2.3&times; daha büyük tek-seferlik artış (<b>+%10.58</b> vs. +%4.52) gözlenmektedir; bu fark farklı model nesilleri arasında ampirik bir gözlem olarak raporlanmaktadır.</p>
<p>Mimari davranışı <i>aynı</i> <code>Qwen3.5-2B</code> ve <code>Qwen3.5-4B</code> modelleri içinde temiz biçimde ayrıştırmak için Tablo 3 ve Şekil 2 katman gruplarını <code>ARC-val</code> üzerinde incelerken, Tablo 2 <code>linear_attn_all</code> grubunu doğrudan tam test ve OOD setlerinde doğrulamaktadır:</p>
<ol>
  <li><b>Görülmemiş Test ve OOD'de Sıfır Bozulmalı DeltaNet Cerrahisi:</b> <i>Yalnızca</i> Gated DeltaNet <code>linear_attn.out_proj</code> katmanlarını düzenlemek <code>Qwen3.5-2B</code>'de <b>+%9.38</b> ARC-test (%51.62, <i>p</i> &lt; 10<sup>&minus;6</sup>) ve <b>+%4.00</b> OOD (%44.89; OBQA <i>p</i> = 0.0026, MMLU <i>p</i> = 0.0076; &alpha; = 0.003, PPL 11.193 &rarr; 11.184), <code>Qwen3.5-4B</code>'de ise <b>+%10.49</b> ARC-test (%62.71, <i>p</i> &lt; 10<sup>&minus;6</sup>) ve <b>+%4.60</b> OOD (%52.11; OBQA <i>p</i> = 2.0&times;10<sup>&minus;4</sup>, MMLU <i>p</i> = 6.2&times;10<sup>&minus;4</sup>; &alpha; = 0.008, PPL 9.806 &rarr; 9.804) kazancı üretmektedir. Her iki modelde de &alpha; değeri test öncesinde <code>ARC-val</code> (<i>N</i> = 200) üzerinde güvenli akıcılık bölgesinde doğrulama başarımını maksimize edecek biçimde otomatik seçilmiş, daha büyük olan 4B modeli akıcılık kayması olmadan daha büyük bir göreli adımı tolere etmiştir. DeltaNet-only ASWS, <code>2B</code>'de tam model <i>k</i>=8 ASWS kazanımının %88.7'sini ve <code>4B</code>'de 64 artık matristen yalnızca 24'üne dokunarak tam model <code>all_residual</code> kazanımının %90.4'ünü yakalarken, aynı 24 matriste beyazlatılmamış Ham Gradyan &minus;%24.23 çökmektedir (PPL = 44.68).</li>
  <li><b>Yön Asimetrisi:</b> İşaretin ters çevrilmesi (&alpha; = &minus;0.005) her bileşen grubunda doğrulama başarımını düşürerek (<code>Qwen3.5-4B</code>'de <b>&minus;%26.00</b>'ya kadar) simetrik CSWS'nin aksine yön asimetrisini doğrulamaktadır (Önerme 1).</li>
</ol>

<div class="table-wrap">
  <div class="table-caption"><b>Tablo 3:</b> 3:1 hibrit <code>Qwen3.5</code> modellerinde model-içi bileşen ablasyonu (keşif amaçlı <code>ARC-val</code>, <i>N</i> = 200). Yalnızca Gated DeltaNet <code>linear_attn.out_proj</code> katmanlarını düzenlemek <code>ARC-val</code> üzerinde &Delta;PPL = &minus;0.009 ile +%8.00 ila +%8.50 doğrulama artışı verir (Tablo 2'deki 2B / 4B test konfigürasyonlarında &Delta;PPL = &minus;0.009 / &minus;0.002).</div>
  <table>
    <thead>
      <tr>
        <th class="left" rowspan="2">Hedef Bileşen Grubu</th>
        <th colspan="3"><code>Qwen3.5-2B</code> (Taban %39.50, PPL 11.193)</th>
        <th colspan="3"><code>Qwen3.5-4B</code> (Taban %55.50, PPL 9.806)</th>
      </tr>
      <tr>
        <th>En İyi +&alpha;</th><th>PPL (&Delta;)</th><th>Ters (&minus;&alpha;)</th>
        <th>En İyi +&alpha;</th><th>PPL (&Delta;)</th><th>Ters (&minus;&alpha;)</th>
      </tr>
    </thead>
    <tbody>
      <tr><td class="left"><code>linear_attn_all</code> (DeltaNet)</td><td>+%8.00</td><td class="best">11.184 (&minus;0.009)</td><td>&minus;%5.00</td><td>+%8.50</td><td class="best">9.797 (&minus;0.009)</td><td>&minus;%21.00</td></tr>
      <tr><td class="left"><code>full_attn_all</code> (Softmax)</td><td>+%8.00</td><td>11.222 (+0.029)</td><td>&minus;%4.50</td><td>+%6.00</td><td>9.802 (&minus;0.004)</td><td>&minus;%15.50</td></tr>
      <tr><td class="left"><code>mlp_full_attn_layers</code></td><td>+%10.00</td><td>11.511 (+0.318)</td><td>&minus;%3.50</td><td>+%6.50</td><td>9.854 (+0.048)</td><td>&minus;%19.50</td></tr>
      <tr><td class="left"><code>mlp_linear_attn_layers</code></td><td class="best">+%11.50</td><td>12.150 (+0.957)</td><td>&minus;%5.00</td><td>+%9.00</td><td>10.354 (+0.548)</td><td>&minus;%21.00</td></tr>
      <tr><td class="left"><code>mlp_all</code></td><td>+%11.50</td><td>12.972 (+1.779)</td><td>&minus;%7.50</td><td>+%9.00</td><td>11.156 (+1.350)</td><td>&minus;%21.00</td></tr>
      <tr><td class="left"><code>all_residual</code></td><td>+%10.50</td><td>14.641 (+3.448)</td><td>&minus;%4.00</td><td class="best">+%10.00</td><td>10.729 (+0.923)</td><td class="bad">&minus;%26.00</td></tr>
    </tbody>
  </table>
</div>

<figure>
  <img src="{imgs['fig2_hybrid_deltanet_ablation']}" alt="Hibrit Bileşen Ayrıştırması">
  <figcaption><b>Şekil 2:</b> <code>Qwen3.5-2B</code> ve <code>Qwen3.5-4B</code> üzerinde model-içi hibrit bileşen ayrıştırması. Tüm gruplar güçlü +&alpha; artışları ve &minus;&alpha; yön düşüşleri gösterirken, Gated DeltaNet (<code>linear_attn.out_proj</code>) ihmal edilebilir PPL değişimiyle +%8.0&ndash;%8.5 doğrulama (ve +%9.38&ndash;%10.49 test) kazancı sağlamaktadır.</figcaption>
</figure>

<h3>5.3 Peak VRAM Paritesi, GPU <code>svd_lowrank</code> Hızı, Alt-Küme Kararlılığı ve Kalibrasyon Tabanları</h3>
<p>Şekil 3, Pre-Norm, yeniden sıralı norm ve hibrit modellerde doğruluk artışını logaritmik perplexity kaymasıyla karşılaştırmaktadır: ASWS sıfır kaymaya yakın güvenli bölgede kalırken Ham 1-Shot Gradyan büyük PPL sıçramalarına yol açar. Tablo 4, birleşik GX10 protokolünde GPU <code>svd_lowrank</code> ile ölçülen kesin Peak GPU VRAM (<code>torch.cuda.max_memory_allocated()</code>) ve çalışma sürelerini sunmaktadır:</p>
<ul>
  <li><b>LoRA ile Peak VRAM Paritesi:</b> Tek-gruplu kıyaslamalarda ASWS, 1-epoch LoRA ile bellek paritesinde çalışmaktadır&mdash;<code>Qwen3-0.6B</code> (1.508 vs. 1.549 MB), <code>Qwen3.5-2B</code> (7.408 vs. 7.467 MB) ve <code>Llama-3.2-3B</code> (8.389 vs. 8.865 MB) modellerinde hafifçe daha az tepe bellek tüketirken; 56&ndash;64 matrisli <code>all_residual</code> hedeflerinde (<code>1.7B</code>, <code>4B</code>) büyük MLP katmanlarındaki geçici GPU <code>float32</code> kovaryans çözme tamponları nedeniyle +457&ndash;504 MB (çok-gruplu <code>Gemma-3-4B-it</code>'de +1.283 MB) daha fazla bellek kullanmaktadır.</li>
  <li><b>Çalışma Süresi:</b> GPU <code>svd_lowrank</code> spektral ayrışımı 9.5&times;&ndash;27.5&times; hızlandırarak 2.4s&ndash;32.0s aralığına indirmiştir (ör. <code>Qwen3.5-2B</code> DeltaNet-only toplam 84.4s). GX10 üzerinde tek örnekli ardışık gradyan toplama (76.8s&ndash;555.7s) tek gruplu <code>bfloat16</code> LoRA'dan (26.3s&ndash;113.6s) daha uzun sürmekle birlikte, tek bir önbellekli SVD'den ek geri yayılım çalıştırmadan anında (&alpha;, <i>k</i>) taramasına izin vermektedir.</li>
  <li><b><code>Qwen3.5-2B</code> Üzerinde Betimleyici 3 Alt-Küme Kararlılığı (Tablo 5):</b> Hem ASWS hem de 1-epoch LoRA, <code>ARC-train</code>'den bağımsız örneklenen <i>birebir aynı</i> üç 250 soruluk alt kümede (<code>subset_seed</code> &isin; {{0, 1, 2}}; LoRA ek olarak adaptör başlatma ve karıştırma tohumunu <code>lora_seed</code> = 42 + seed şeklinde değiştirerek) değerlendirildiğinde, ASWS <b>%52.99 &plusmn; 0.34</b> ARC-test ve <b>%46.30 &plusmn; 0.11</b> OOD Ort., LoRA ise %58.33 &plusmn; 0.79 ve %48.62 &plusmn; 0.48 elde etmiştir. Bu ölçüm tek bir modelde <i>n</i> = 3 alt küme ile sınırlı olduğundan, standart sapma değerleri resmi bir varyans oranı iddiası yerine betimleyici gözlem olarak raporlanmaktadır.</li>
  <li><b>Çıkarım-Zamanı Kalibrasyon, 5-Shot İstemleme, Eşleştirilmiş Anlamlılık ve Birleştirilebilirlik (Tablo 6):</b> ASWS'nin yalnızca eğitimsiz kalibrasyon veya bağlam-içi istemlemeyi taklit edip etmediğini sınamak ve madde-bazlı kesin istatistiksel anlamlılık hesaplamak için <code>Qwen3-0.6B</code> ve <code>OLMo-2-1B</code> üzerinde <i>birebir aynı</i> RTX 5060 <code>bfloat16</code> donanımında Bağlamsal Kalibrasyon [25] (2&times; geçiş), DC-PMI [9] (2&times; geçiş), 5-Shot İstemleme (aynı 250'lik <code>ARC-train</code> havuzunun ilk 5 örneği, +171 token), 1-epoch LoRA (<i>r</i> = 8), tek başına ASWS (1&times;, 0 ek token) ve birleşik <b>ASWS + 5-Shot</b> ölçülmüştür. İçeriksiz kalibrasyon her iki modelde doğruluğu düşürmüştür (&minus;%0.17 ila &minus;%1.96 ARC-test). DC-PMI <code>OpenBookQA</code>'da tek başına ASWS'i geçse de (0.6B'de %39.20 vs. %38.20; <code>OLMo-2-1B</code>'de %48.00 vs. %45.00), <code>HellaSwag</code>'ı bozmuş (&minus;%3.33 ila &minus;%11.00) ve ASWS hem <code>ARC-test</code> (+%2.22 / +%4.60) hem de makro <code>OOD Ort.</code> (+%2.11 / +%2.45) üzerinde DC-PMI'yı geride bırakmıştır. 5-Shot ve LoRA'ya karşı kesin eşleştirilmiş McNemar testleri şunu netleştirmektedir: <code>Qwen3-0.6B</code>'de ASWS (%40.02), sıfır eğitim döngüsü ve sıfır ek tokenla <code>ARC-test</code>'te 5-Shot (%39.25, +%0.77, <i>p</i> = 0.523) ve LoRA (%38.91, +%1.11, <i>p</i> = 0.263) ile <i>istatistiksel olarak eşleşmekte</i>, <code>MMLU</code>'da ise LoRA'yı anlamlı biçimde geçmektedir (%37.33 vs. %33.00, <i>p</i> = 0.024). <code>OLMo-2-1B</code>'de ASWS (%48.63), sıfır ek maliyetle <code>ARC-test</code>'te 5-Shot (%46.25, +%2.38, <i>p</i> = 0.066) ve LoRA'nın (%46.50, +%2.13, <i>p</i> = 0.077) sayısal olarak önündeyken 5-Shot makro OOD'de tek başına ASWS'i geçmiştir (%46.95 vs. %45.67). En önemlisi, <b>ASWS + 5-Shot</b> birleşimi <i>her iki modelde</i> de en yüksek skorları vermektedir: <code>Qwen3-0.6B</code>'de makro OOD <b>%39.36</b>'ya (<code>OBQA</code> %39.40, tabana göre <i>p</i> = 0.035), <code>OLMo-2-1B</code>'de ise <code>ARC-test</code> <b>%50.43</b>'e (5-Shot'a göre +%4.18, <i>p</i> = 2.6&times;10<sup>&minus;4</sup>; ASWS'e göre +%1.80, <i>p</i> = 0.071), <code>OpenBookQA</code> <b>%48.60</b>'a (ASWS'e göre +%3.60, <i>p</i> = 0.036) ve makro OOD <b>%47.76</b>'ya yükselerek kalıcı ağırlık cerrahisinin bağlam-içi istemlemeyle eklemeli olarak birleştiğini kanıtlamaktadır.</li>
</ul>

<div class="table-wrap">
  <div class="table-caption"><b>Tablo 4:</b> GX10 üzerinde ölçülen altı model için birleşik Peak GPU VRAM (<code>torch.cuda.max_memory_allocated()</code>) ve GPU <code>svd_lowrank</code> çalışma süreleri (&rho; = 0.2, <i>N</i><sub>train</sub> = 250; <code>OLMo-2-1B</code> RTX 5060 Laptop GPU üzerinde değerlendirildiği için donanım eşitliği adına tabloya dahil edilmemiştir). &dagger;Tüm aday bileşen gruplarının gradyan toplamasını (<code>--hybrid_ablation</code>) içerir; Qwen satırları yalnızca kazanan hedef grubu ölçer.</div>
  <table>
    <thead>
      <tr><th class="left">Model</th><th class="left">Hedef Grup</th><th>ASWS (<i>k</i>, &alpha;)</th><th>ASWS Süre (Top. + SVD)</th><th>ASWS VRAM</th><th>LoRA Süre</th><th>LoRA VRAM (Param.)</th></tr>
    </thead>
    <tbody>
      <tr><td class="left"><code>Qwen3-0.6B</code></td><td class="left"><code>mlp_all</code></td><td>(8, 0.005)</td><td>80.1s (76.8 + 3.3)</td><td class="best">1.508 MB</td><td>26.3s</td><td>1.549 MB (0.92M)</td></tr>
      <tr><td class="left"><code>Qwen3-1.7B</code></td><td class="left"><code>all_residual</code></td><td>(8, 0.003)</td><td>252.4s (234.5 + 17.9)</td><td>5.023 MB</td><td>44.9s</td><td class="best">4.518 MB (2.75M)</td></tr>
      <tr><td class="left"><code>Llama-3.2-3B</code>&dagger;</td><td class="left"><code>all_residual</code></td><td>(8, 0.005)</td><td>715.9s (677.2 + 38.7)</td><td class="best">8.389 MB</td><td>66.2s</td><td>8.865 MB (3.90M)</td></tr>
      <tr><td class="left"><code>Qwen3.5-2B</code></td><td class="left"><code>mlp_linear_attn</code></td><td>(8, 0.008)</td><td>164.3s (160.9 + 3.4)</td><td class="best">7.408 MB</td><td>58.7s</td><td>7.467 MB (1.18M)</td></tr>
      <tr><td class="left"><code>Qwen3.5-2B</code></td><td class="left"><code>linear_attn_all</code></td><td>(8, 0.003)</td><td>84.4s (82.0 + 2.4)</td><td>4.688 MB</td><td>&mdash;</td><td>&mdash;</td></tr>
      <tr><td class="left"><code>Qwen3.5-4B</code></td><td class="left"><code>all_residual</code></td><td>(8, 0.005)</td><td>587.7s (555.7 + 32.0)</td><td>12.897 MB</td><td>113.6s</td><td class="best">12.440 MB (4.72M)</td></tr>
      <tr><td class="left"><code>Qwen3.5-4B</code></td><td class="left"><code>linear_attn_all</code></td><td>(8, 0.008)</td><td>210.6s (199.9 + 10.6)</td><td>10.709 MB</td><td>&mdash;</td><td>&mdash;</td></tr>
      <tr><td class="left"><code>Gemma-3-4B-it</code>&dagger;</td><td class="left"><code>full_attn_all</code></td><td>(8, 0.0006)</td><td>853.2s (809.0 + 44.3)</td><td>10.877 MB</td><td>87.4s</td><td class="best">9.594 MB (1.25M)</td></tr>
    </tbody>
  </table>
</div>

<div class="table-wrap">
  <div class="table-caption"><b>Tablo 5:</b> <code>Qwen3.5-2B</code> (<code>mlp_linear_attn_layers</code>, &alpha; = 0.008) üzerinde betimleyici üç alt-küme kararlılığı (<i>n</i> = 3 bağımsız 250 soruluk <code>ARC-train</code> alt kümesi, <code>subset_seed</code> &isin; {{0, 1, 2}}) ve norm-eşleşmeli rastgele rank-8 kontrolü. Hem ASWS hem 1-epoch LoRA aynı üç eğitim alt kümesiyle koşulmuş; LoRA ek olarak başlatma/karıştırma tohumunu (<code>lora_seed</code> = 42 + seed) değiştirmiştir. Değerler ortalama &plusmn; örneklem standart sapmasıdır.</div>
  <table>
    <thead>
      <tr><th class="left">Yöntem</th><th>ARC-test (1.172)</th><th>OOD Ort. (1.100)</th><th>Prompt PPL &darr;</th></tr>
    </thead>
    <tbody>
      <tr><td class="left">Baseline</td><td>%42.24</td><td>%40.89</td><td>11.19</td></tr>
      <tr><td class="left">Rastgele Rank-8 Kontrol</td><td>%42.06 (<i>p</i> = 0.69)</td><td>%41.47</td><td>11.21</td></tr>
      <tr><td class="left"><b>ASWS (aynı 3 alt-küme)</b></td><td class="best">%52.99 &plusmn; 0.34</td><td class="best">%46.30 &plusmn; 0.11</td><td>11.78 &plusmn; 0.21</td></tr>
      <tr><td class="left">LoRA (<i>r</i> = 8, 1-ep, aynı 3 alt-küme + başlatma seed'i)</td><td>%58.33 &plusmn; 0.79</td><td>%48.62 &plusmn; 0.48</td><td>11.01 &plusmn; 0.03</td></tr>
    </tbody>
  </table>
</div>

<div class="table-wrap">
  <div class="table-caption"><b>Tablo 6:</b> <code>Qwen3-0.6B</code> ve <code>OLMo-2-1B</code> üzerinde birebir aynı donanımda (RTX 5060 <code>bfloat16</code>) ASWS'nin çıkarım-zamanı kalibrasyon, 5-shot istemleme, 1-epoch LoRA (<i>r</i> = 8) ve birleşik <b>ASWS + 5-Shot</b> ile karşılaştırması. Baseline, 5-Shot, LoRA, ASWS ve ASWS+5-Shot madde-bazlı kesin McNemar testleri için tek eşleştirilmiş geçişte birlikte ölçülmüştür (<code>bfloat16</code> rastgele SVD varyansı nedeniyle Tablo 2'den <code>OLMo-2-1B</code>'de en fazla 1 soru / %0.09 fark vardır). Bağlamsal Kalibrasyon [25] ve DC-PMI [9] 2&times; geçiş, 5-Shot ise +171 token gerektirirken tek başına ASWS 1&times; (0 ek token) maliyetle çalışır.</div>
  <table>
    <thead>
      <tr><th class="left">Model</th><th class="left">Yöntem (Çıkarım Maliyeti)</th><th>ARC-test</th><th>OBQA</th><th>HS</th><th>MMLU</th><th>OOD Ort.</th></tr>
    </thead>
    <tbody>
      <tr><td class="left" rowspan="7"><code>Qwen3-0.6B</code></td><td class="left">Baseline (1&times;)</td><td>%33.36</td><td>%34.80</td><td>%41.33</td><td>%32.00</td><td>%36.04</td></tr>
      <tr><td class="left">Bağlamsal Kalib. [25] (2&times;)</td><td>%33.19</td><td>%35.20</td><td>%40.33</td><td>%29.33</td><td>%34.95</td></tr>
      <tr><td class="left">DC-PMI [9] (2&times;)</td><td>%37.80</td><td>%39.20</td><td>%38.00</td><td>%33.67</td><td>%36.96</td></tr>
      <tr><td class="left">5-Shot İstemleme (+171 tok)</td><td>%39.25</td><td>%38.20</td><td>%41.33</td><td>%34.33</td><td>%37.95</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep, 1&times;)</td><td>%38.91</td><td>%37.80</td><td>%41.33</td><td>%33.00</td><td>%37.38</td></tr>
      <tr><td class="left"><b>ASWS (Bizim Yöntem, 1&times;, 0 ek tok)</b></td><td class="best">%40.02</td><td>%38.20</td><td>%41.67</td><td class="best">%37.33</td><td>%39.07</td></tr>
      <tr><td class="left"><b>ASWS + 5-Shot (Birleşik, +171 tok)</b></td><td class="best">%40.02</td><td class="best">%39.40</td><td class="best">%42.00</td><td>%36.67</td><td class="best">%39.36</td></tr>
      <tr class="group-sep"><td class="left" rowspan="7"><code>OLMo-2-1B</code></td><td class="left">Baseline (1&times;)</td><td>%42.49</td><td>%40.00</td><td>%54.33</td><td>%37.67</td><td>%44.00</td></tr>
      <tr><td class="left">Bağlamsal Kalib. [25] (2&times;)</td><td>%40.53</td><td>%39.60</td><td>%49.67</td><td>%34.33</td><td>%41.20</td></tr>
      <tr><td class="left">DC-PMI [9] (2&times;)</td><td>%44.03</td><td>%48.00</td><td>%43.33</td><td>%38.33</td><td>%43.22</td></tr>
      <tr><td class="left">5-Shot İstemleme (+171 tok)</td><td>%46.25</td><td>%46.20</td><td>%54.33</td><td class="best">%40.33</td><td>%46.95</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep, 1&times;)</td><td>%46.50</td><td>%42.20</td><td>%54.33</td><td class="best">%40.33</td><td>%45.62</td></tr>
      <tr><td class="left"><b>ASWS (Bizim Yöntem, 1&times;, 0 ek tok)</b></td><td>%48.63</td><td>%45.00</td><td>%53.33</td><td>%38.67</td><td>%45.67</td></tr>
      <tr><td class="left"><b>ASWS + 5-Shot (Birleşik, +171 tok)</b></td><td class="best">%50.43</td><td class="best">%48.60</td><td class="best">%55.00</td><td>%39.67</td><td class="best">%47.76</td></tr>
    </tbody>
  </table>
</div>

<figure class="narrow">
  <img src="{imgs['fig3_fluency_pareto']}" alt="Doğruluk vs Akıcılık Pareto">
  <figcaption><b>Şekil 3:</b> Pre-Norm, yeniden sıralı norm (<code>OLMo-2-1B</code>) ve hibrit modellerde doğruluk artışı vs. akıcılık kayması. ASWS güvenli akıcılık bölgesinde (PPL &le; 1.8&times; taban) kalırken Ham 1-Shot Gradyan büyük perplexity sıçramalarına yol açmaktadır.</figcaption>
</figure>

<h3>5.4 Çapraz-Veri Kalibrasyonu: Yalnızca <code>OpenBookQA-train</code> ile Kalibrasyon</h3>
<p>ASWS'nin özellikle <code>ARC-Challenge</code> kalibrasyonuna bağlı olmadığını doğrulamak için, <b>sıfır <code>ARC</code> verisiyle</b> yalnızca <i>N</i> = 250 <code>OpenBookQA-train</code> [14] örneğinden tek-seferlik ASWS güncellemeleri çıkarılmış ve her modelin ARC'de seçilen &alpha; adım boyutu <i>yeniden ayarlanmadan</i> üç farklı aileden üç modele uygulanmıştır: Pre-Norm <code>Qwen3-0.6B</code>, yeniden sıralı normlu <code>OLMo-2-1B</code> ve 3:1 hibrit <code>Qwen3.5-2B</code> (hem <code>mlp_linear_attn</code> hem DeltaNet-only <code>linear_attn_all</code>). Tablo 7 sonuçları özetlemektedir. Tüm modeller alan-içi <code>OpenBookQA</code>'da artış elde etmiştir (<b>+%2.40 ila +%7.20</b>; <code>OLMo-2-1B</code> ve <code>Qwen3.5-2B</code>'de <i>p</i> &le; 9.3&times;10<sup>&minus;4</sup>). Daha önemlisi, <code>Qwen3-0.6B</code> ve hibrit <code>Qwen3.5-2B</code>'de yalnızca <code>OpenBookQA-train</code> ile kalibrasyon görülmemiş <code>ARC-test</code> (<b>+%5.55 ila +%7.93</b>, tümü <i>p</i> &le; 10<sup>&minus;6</sup>) ve <code>MMLU</code> (<b>+%3.00 ila +%8.34</b>, <code>Qwen3.5-2B</code>'de <i>p</i> = 1.7&times;10<sup>&minus;4</sup>) setlerine düşük akıcılık kaymasıyla <i>çift yönlü</i> transfer olmuştur&mdash;üstelik yalnızca Gated DeltaNet çıkış projeksiyonları düzenlendiğinde bile (&Delta;PPL = +0.02). <code>OLMo-2-1B</code>'de ise &alpha; = 0.005'i yeniden ayarlamadan aktarmak alan-içi <code>OpenBookQA</code>'yı güçlü biçimde artırırken (+%6.60, <i>p</i> = 9.3&times;10<sup>&minus;4</sup>), perplexity'yi yükseltmiş (15.05 &rarr; 30.17) ve <code>ARC-test</code>'i tabanın hafifçe altına çekmiştir (&minus;%2.39, <i>p</i> = 0.080); bu durum hassas alt-katman-sonrası norm modellerinde yeni bir kalibrasyon kaynağı için &alpha;'nın ayrıca doğrulanması gerektiğini göstermektedir.</p>

<div class="table-wrap">
  <div class="table-caption"><b>Tablo 7:</b> İkinci kalibrasyon kaynağı doğrulaması: ASWS yalnızca <i>N</i> = 250 <code>OpenBookQA-train</code> örneğinden kalibre edilmiştir (<b>sıfır <code>ARC</code> verisi</b>, <i>k</i> = 8, &rho; = 0.2; ARC'de seçilen &alpha; yeniden ayarlanmadan aktarılmıştır). <code>OBQA</code> alan-içidir; <code>ARC-test</code> (<i>N</i> = 1.172), <code>HS</code> ve <code>MMLU</code> tamamen görülmemiş çapraz-veri transferidir.</div>
  <table>
    <thead>
      <tr><th class="left">Model (Hedef, &alpha;)</th><th class="left">Ayar</th><th>OBQA (ID)</th><th>&Delta;OBQA (<i>p</i>)</th><th>ARC-test (OOD)</th><th>&Delta;ARC (<i>p</i>)</th><th>MMLU</th><th>PPL &darr;</th></tr>
    </thead>
    <tbody>
      <tr><td class="left" rowspan="2"><code>Qwen3-0.6B</code><br><small>(<code>mlp_all</code>, 0.005)</small></td><td class="left">Baseline</td><td>%34.80</td><td>&mdash;</td><td>%33.36</td><td>&mdash;</td><td>%32.00</td><td>21.78</td></tr>
      <tr><td class="left"><b>ASWS (OBQA-kal.)</b></td><td class="best">%37.20</td><td>+%2.40 (0.201)</td><td class="best">%38.91</td><td class="best">+%5.55 (10<sup>&minus;6</sup>)</td><td class="best">%35.00</td><td>22.02</td></tr>
      <tr class="group-sep"><td class="left" rowspan="2"><code>OLMo-2-1B</code><br><small>(<code>mlp_all</code>, 0.005)</small></td><td class="left">Baseline</td><td>%40.00</td><td>&mdash;</td><td>%42.49</td><td>&mdash;</td><td>%37.67</td><td>15.05</td></tr>
      <tr><td class="left"><b>ASWS (OBQA-kal.)</b></td><td class="best">%46.60</td><td class="best">+%6.60 (9.3&times;10<sup>&minus;4</sup>)</td><td>%40.10</td><td>&minus;%2.39 (0.080)</td><td>%36.00</td><td>30.17</td></tr>
      <tr class="group-sep"><td class="left" rowspan="3"><code>Qwen3.5-2B</code><br><small>(Hibrit 3:1)</small></td><td class="left">Baseline</td><td>%36.00</td><td>&mdash;</td><td>%42.24</td><td>&mdash;</td><td>%38.33</td><td>11.19</td></tr>
      <tr><td class="left"><b>ASWS (<code>mlp_lin</code>, 0.008)</b></td><td class="best">%43.20</td><td class="best">+%7.20 (7.0&times;10<sup>&minus;5</sup>)</td><td class="best">%50.17</td><td class="best">+%7.93 (&lt;10<sup>&minus;6</sup>)</td><td class="best">%46.67</td><td>11.61</td></tr>
      <tr><td class="left"><b>ASWS (DeltaNet-only, 0.003)</b></td><td class="best">%42.60</td><td class="best">+%6.60 (6.7&times;10<sup>&minus;5</sup>)</td><td class="best">%48.29</td><td class="best">+%6.05 (&lt;10<sup>&minus;6</sup>)</td><td>%41.33</td><td class="best">11.21</td></tr>
    </tbody>
  </table>
</div>

<h2>6. Teşhis Ablasyonları ve Rejim Sınırı</h2>
<p>Şekil 4, <code>Qwen3-0.6B</code> üzerindeki kontrollü ablasyonlarımızı özetlemektedir:</p>
<ol>
  <li><b>Simetrik CSWS vs. ASWS:</b> İleri-geçişli doğrusal çapraz kovaryans <code>ARC-val</code>'da hem +&alpha; hem &minus;&alpha; için +%1.5 vererek Önerme 1'i doğrulamıştır.</li>
  <li><b>Açık Uçlu CoT'de Kontrastif vs. Kontrastifsiz SFT:</b> Yalnızca pozitif <code>GSM8K</code> [3] çözümleriyle (negatif kontrast olmadan) tek-seferlik beyazlatmalı cerrahi uygulamak <code>GSM8K</code> (<i>N</i> = 40) skorunu <b>%42.50'den %5.00'e</b> çökertmiş, baskın tekil vektör anında <code>&lt;eos&gt;</code> ürettiği için üretim süresi 205.8s'den 16.6s'ye düşmüştür. Beyazlatılmamış ham gradyan ise tekrar döngüleriyle skoru (<i>N</i> = 30) <b>%0.00</b>'a düşürmüştür.</li>
  <li><b>On-Policy Kontrastif <code>GSM8K-200</code> Rejim Sınırı:</b> 100 <code>GSM8K</code> eğitim probleminden modelin kendi yaptığı 56 hata çifti (<i>y</i><sup>+</sup>, <i>y</i><sup>&minus;</sup>) toplanıp <code>&lt;eos&gt;</code> çıkarıldığında erken durma tamamen ortadan kalkar ve 200 görülmemiş test probleminde tam doğruluk korunur (<b>%49.50</b> Baseline vs. <b>%49.50</b> ASWS; McNemar: 29 düzeldi, 29 bozuldu, <i>p</i> = 1.0), toplam üretim süresi ise <b>%25.7</b> kısalır (1124.2s &rarr; 835.2s). <code>Gemma-3-4B-it</code> gözlemimizle birlikte bu sonuç tek-seferlik lineer cerrahinin pratik çalışma rejimini belirler: Pre-Norm, yeniden sıralı norm ve hibrit çoktan seçmeli karar sınırlarını kalibre etmede (<code>ARC</code>, <code>OpenBookQA</code>, <code>MMLU</code>) ve gereksiz üretimi budamada çok etkilidir; buna karşın 150+ tokenlik doğrusal-olmayan matematik zincirleri çok adımlı yinelemeli güncellemeler veya RL gerektirir ve çok-kipli sandviç-norm talimat-uyarlı modeller daha ileri inceleme gerektirir.</li>
</ol>

<figure>
  <img src="{imgs['fig4_diagnostic_ablations']}" alt="Teşhis Ablasyonları ve Rejim Sınırı">
  <figcaption><b>Şekil 4:</b> (a) <code>Qwen3-0.6B</code> üzerinde çift taraflı kontrast ve kovaryans beyazlatmanın kararlılık için neden gerekli olduğunu gösteren ablasyonlar. (b) Ayırt edici/OOD görevleri (&alpha; = 0.005) ile norm-eşleşmeli rastgele rank-8 kontrolü ve 200 soruluk otoregresif <code>GSM8K</code> CoT arasındaki ampirik rejim sınırı.</figcaption>
</figure>

<h2>7. Kısıtlar ve Gelecek Çalışmalar</h2>
<p>İlk olarak, ana kazanımlarımız çoktan seçmeli testlerde uzunluk-normalize log-olasılık skorlamasıyla ölçülmüştür; Tablo 6, <code>Qwen3-0.6B</code> ve <code>OLMo-2-1B</code> üzerinde ASWS'nin sıfır çıkarım/eğitim yüküyle 1-epoch LoRA ve 5-shot istemlemeyle eşleştiğini veya öne geçtiğini, Bağlamsal Kalibrasyon [25] ve DC-PMI'yı [9] geride bıraktığını ve 5-shot ile eklemeli birleştiğini gösterirken, Tablo 7 ikinci bir veri kaynağından (<code>OpenBookQA-train</code>) çift yönlü kalibrasyonu doğrulamaktadır; ancak çoktan seçmeli dışı ayırt edici görevler ile aktivasyon yönlendirmesi (CAA [15]) ve rank indirgeme sıkıştırması (LASER [19]) ile doğrudan karşılaştırma önemli bir gelecek çalışmadır. İkinci olarak, tek-seferlik lineer güncellemeler otoregresif matematikte net sınıra ulaşmakta (<code>GSM8K-200</code> sıfır net doğruluk kazancı), bu da yenilenen on-policy negatiflerle 3&ndash;5 küçük adımlı <i>yinelemeli ASWS</i> yaklaşımını ve hassas alt-katman-sonrası norm modellerinde kaynak-bazlı &alpha; doğrulamasını (Tablo 7) motive etmektedir. Üçüncü olarak, <code>OLMo-2-1B</code> alt-katman çıkışı RMSNorm'unun tek başına güçlü tek-seferlik artışları engellemediğini doğrularken, <code>Gemma-3-4B-it</code>'deki sınırlı tepkinin hangi bileşenden (sandviç Pre+Post RMSNorm vs. çok-kipli talimat-uyarlı logit kalibrasyonu) kaynaklandığını temel (non-instruct) bir <code>Gemma-3</code> modeliyle ayrıştırmak açık bir araştırma sorusudur. Son olarak, tek örnekli ardışık gradyan toplama adımını toplu (batched) hale getirmek büyük GPU'larda çalışma süresini önemli ölçüde azaltacaktır.</p>

<h2>8. Sonuç</h2>
<p>Bu çalışmada zorlayıcı yanlış seçenek duyarlılığını, tek taraflı (yalnızca giriş) K-FAC / doğal gradyan beyazlatmasını ve GPU hızlandırmalı ilk-<i>k</i> SVD gürültü gidermeyi birleştiren tek-seferlik kapalı-form ağırlık cerrahisi yöntemi <b>ASWS</b>'yi sunduk. Dört aileyi kapsayan yedi modelin altısında (<code>Qwen3</code>, <code>Qwen3.5</code>, AI2 yeniden sıralı normlu <code>OLMo-2</code> ve Meta <code>Llama-3.2</code>) ASWS, 1-epoch LoRA ile Peak GPU VRAM paritesinde hiç görülmemiş <code>ARC-Challenge</code> test setinde +%4.52 ila +%12.62 ve makro OOD testlerinde +%1.42 ila +%5.40 kazanç sağlamıştır. <code>Qwen3-0.6B</code> ve <code>OLMo-2-1B</code>'de ASWS, sıfır çıkarım yüküyle <code>ARC-test</code> üzerinde LoRA ve 5-shot istemlemeyle istatistiksel olarak eşleşip sayısal olarak öne geçmekte (<i>p</i> = 0.066&ndash;0.523), Bağlamsal Kalibrasyon ve DC-PMI'yı geride bırakmakta, 5-shot istemlemeyle eklemeli olarak birleşmekte (<code>OLMo-2-1B</code>'de %50.43 <code>ARC-test</code>, 5-shot'a göre <i>p</i> = 2.6&times;10<sup>&minus;4</sup>) ve yalnızca <code>OpenBookQA-train</code> ile kalibre edildiğinde <code>ARC-test</code>'e çift yönlü (+%5.55 ila +%7.93, <i>p</i> &le; 10<sup>&minus;6</sup>) transfer olmaktadır. Yalnızca Gated DeltaNet <code>linear_attn.out_proj</code> katmanlarını düzenlemek ihmal edilebilir perplexity kaymasıyla +%9.38 ila +%10.49 test artışı üretirken, <code>OLMo-2-1B</code> vs. <code>Gemma-3-4B-it</code> ve <code>GSM8K-200</code> tek-seferlik lineer ağırlık cerrahisinin mimari ve doğrusal-olmayan CoT çalışma rejimini net biçimde ortaya koymuştur.</p>

<h2>Kaynakça</h2>
{REFS_HTML}

</body>
</html>
"""


def render_pdf(html_path: Path, pdf_path: Path) -> None:
    uri = html_path.resolve().as_uri()
    last_err = ""
    for exe in CHROME_PATHS:
        if not Path(exe).exists():
            continue
        cmd = [
            exe,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            "--allow-file-access-from-files",
            f"--print-to-pdf={str(pdf_path)}",
            uri,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0 and pdf_path.exists() and pdf_path.stat().st_size > 10000:
            header = pdf_path.read_bytes()[:5]
            if header == b"%PDF-":
                return
        last_err = f"{exe} rc={res.returncode} stderr={res.stderr[:400]}"
    raise RuntimeError(f"Failed to render {pdf_path}: {last_err}")


def count_pdf_pages(pdf_path: Path) -> int:
    data = pdf_path.read_bytes()
    return len(re.findall(rb"/Type\s*/Page\b", data))


def main():
    imgs = {
        name: load_b64_img(name)
        for name in [
            "fig1_scaling_and_ood",
            "fig2_hybrid_deltanet_ablation",
            "fig3_fluency_pareto",
            "fig4_diagnostic_ablations",
        ]
    }

    en_html = PAPER_DIR / "ASWS_Paper_EN.html"
    en_pdf = PAPER_DIR / "ASWS_Paper_EN.pdf"
    tr_html = PAPER_DIR / "ASWS_Makale_TR.html"
    tr_pdf = PAPER_DIR / "ASWS_Makale_TR.pdf"

    en_html.write_text(build_english_html(imgs), encoding="utf-8")
    tr_html.write_text(build_turkish_html(imgs), encoding="utf-8")

    render_pdf(en_html, en_pdf)
    render_pdf(tr_html, tr_pdf)

    for pdf, html in ((en_pdf, en_html), (tr_pdf, tr_html)):
        pages = count_pdf_pages(pdf)
        kb = round(pdf.stat().st_size / 1024.0, 1)
        h2s = re.findall(r"<h2>(.*?)</h2>", html.read_text(encoding="utf-8"))
        print(f"Verified PDF: {pdf.name} | {pages} pages | {kb} KB | h2_count={len(h2s)} | sections={h2s}")


if __name__ == "__main__":
    main()
