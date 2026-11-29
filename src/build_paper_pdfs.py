from __future__ import annotations

"""
Generate publication-grade English and Turkish academic PDFs:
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
  font-size: 10.2pt;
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
  font-size: 16pt;
  line-height: 1.25;
  margin: 0 0 8pt 0;
  color: #111;
}
.author-block {
  font-family: "DejaVu Sans", Arial, sans-serif;
  font-size: 9.5pt;
  color: #333;
}
.author-block .affil {
  font-size: 8.5pt;
  color: #555;
  margin-top: 2pt;
}
.abstract-box {
  background: #f6f8fa;
  border-left: 3pt solid #0072B2;
  padding: 9pt 12pt;
  margin: 0 0 14pt 0;
  font-size: 9.4pt;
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
  font-size: 12pt;
  color: #111;
  margin: 14pt 0 6pt 0;
  padding-bottom: 2pt;
  border-bottom: 0.75pt solid #d0d7de;
  break-after: avoid;
}
h3 {
  font-family: "DejaVu Sans", Arial, sans-serif;
  font-size: 10.5pt;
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
  font-size: 8.8pt;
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
  font-size: 9.6pt;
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
  font-size: 10.2pt;
}
.eq-body sub, .eq-body sup, .prop-box sub, .prop-box sup {
  font-size: 72%;
  line-height: 0;
  position: relative;
  vertical-align: baseline;
}
.eq-body sup, .prop-box sup { top: -0.42em; }
.eq-body sub, .prop-box sub { bottom: -0.22em; }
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
.table-caption {
  font-family: "DejaVu Sans", Arial, sans-serif;
  font-size: 8.5pt;
  color: #222;
  margin-bottom: 4pt;
  line-height: 1.35;
}
table {
  width: 100%;
  border-collapse: collapse;
  font-family: "DejaVu Sans", Arial, sans-serif;
  font-size: 7.7pt;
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
  padding: 3.3pt 3.5pt;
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
  font-size: 8.4pt;
  color: #333;
  text-align: justify;
  margin-top: 4pt;
  line-height: 1.35;
}
.refs {
  font-size: 8.5pt;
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
  <li>Clark, P., Cowhey, I., Etzioni, O., Khot, T., Sabharwal, A., Schoenick, C., &amp; Tafjord, O. (2018). Think you have Solved Question Answering? Try ARC, the AI2 Reasoning Challenge. <i>arXiv:1803.05457</i>.</li>
  <li>Cobbe, K., et al. (2021). Training Verifiers to Solve Math Word Problems. <i>arXiv:2110.14168</i>.</li>
  <li>Fang, J., Jiang, H., Wang, K., Ma, Y., Wang, X., He, X., &amp; Chua, T.-S. (2025). AlphaEdit: Null-Space Constrained Knowledge Editing for Language Models. <i>ICLR</i>.</li>
  <li>Hendrycks, D., et al. (2021). Measuring Massive Multitask Language Understanding. <i>ICLR</i>.</li>
  <li>Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., &amp; Chen, W. (2022). LoRA: Low-Rank Adaptation of Large Language Models. <i>ICLR</i>.</li>
  <li>Meng, K., Bau, D., Andonian, A., &amp; Belinkov, Y. (2022). Locating and Editing Factual Associations in GPT. <i>NeurIPS</i>.</li>
  <li>Meng, K., Sharma, A. S., Andonian, A., Belinkov, Y., &amp; Bau, D. (2023). Mass-Editing Memory in a Transformer. <i>ICLR</i>.</li>
  <li>Mihaylov, T., Clark, P., Khot, T., &amp; Sabharwal, A. (2018). Can a Suit of Armor Conduct Electricity? A New Dataset for Open Book Question Answering. <i>EMNLP</i>.</li>
  <li>Panickssery, N., Gabrieli, N., Schulz, J., Tong, M., Hubinger, E., &amp; Turner, A. M. (2024). Steering Llama 2 via Contrastive Activation Addition. <i>arXiv:2312.06681</i>.</li>
  <li>Qwen Team (2025). Qwen3 Technical Report. <i>arXiv:2505.09388</i>.</li>
  <li>Qwen Team (2026). Qwen3.5: Towards Native Multimodal Agents. <code>https://qwenlm.github.io/blog/qwen3.5/</code> (Architecture docs: <code>huggingface.co/docs/transformers/model_doc/qwen3_5</code>).</li>
  <li>Rafailov, R., Sharma, A., Mitchell, E., Manning, C. D., Ermon, S., &amp; Finn, C. (2023). Direct Preference Optimization: Your Language Model is Secretly a Reward Model. <i>NeurIPS</i>.</li>
  <li>Sharma, P., Ash, J. T., &amp; Misra, D. (2024). The Truth is in There: Improving Reasoning in Language Models with Layer-Selective Rank Reduction. <i>ICLR</i>.</li>
  <li>Takehi, R., Teoh, J., Zhang, A., &amp; Khattab, O. (2026). Sparks of Weight-Space Programming: LLMs Can Natively Read and Write Neural Network Weights. <code>https://rikiyat.github.io/blog/weight-space-programming/</code>.</li>
  <li>Wang, X., Zheng, Y., Wan, Z., &amp; Zhang, M. (2025). SVD-LLM: Truncation-aware Singular Value Decomposition for Large Language Model Compression. <i>ICLR</i>.</li>
  <li>Yang, S., Kautz, J., &amp; Hatamizadeh, A. (2025). Gated Delta Networks: Improving Mamba2 with Delta Rule. <i>ICLR</i>.</li>
  <li>Zellers, R., Holtzman, A., Bisk, Y., Farhadi, A., &amp; Choi, Y. (2019). HellaSwag: Can a Machine Really Finish Your Sentence? <i>ACL</i>.</li>
</ol>
"""


def build_english_html(imgs: dict[str, str]) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>ASWS Paper (English)</title>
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
    <div class="affil">Ministry of National Education, T&uuml;rkiye &bull; <sup>*</sup>Corresponding author &bull; Code: <a href="https://github.com/evrentemiz/ASWS-Weight-Surgery" style="color:#005a8f; text-decoration:none;">github.com/evrentemiz/ASWS-Weight-Surgery</a></div>
  </div>
</header>

<div class="abstract-box">
  <div class="abs-title">Abstract</div>
  Improving the discriminative reasoning accuracy of small language models (SLMs, 0.6B&ndash;4B parameters) typically relies on multi-step reinforcement learning or adapter-based fine-tuning (LoRA/SFT), which require iterative optimization loops, optimizer state memory, and careful learning-rate scheduling. In this work, we investigate whether a single, closed-form modification directly to pretrained weights can permanently improve multiple-choice reasoning and answer calibration without training epochs or optimizer state overhead. We introduce <b>Asymmetric Spectral Whitened Weight Surgery (ASWS)</b>, a deterministic single-pass method that extracts hard-negative pairwise-margin sensitivity <i>G</i><sub>&ell;</sub>, whitens it with the regularized inverse input activation covariance (<i>C</i><sub>&ell;</sub> + &lambda;<sub>&ell;</sub><i>I</i>)<sup>&minus;1</sup>, and applies a top-<i>k</i> singular value decomposition (SVD) update directly to residual-writing projections. Across four models spanning pure Transformers (<code>Qwen3-0.6B</code>, <code>Qwen3-1.7B</code>) and 3:1 hybrid Gated DeltaNet architectures (<code>Qwen3.5-2B</code>, <code>Qwen3.5-4B</code>), ASWS computed strictly from 250 <code>ARC-Challenge</code> training examples yields substantial, statistically significant gains on the unseen 1,172-question <code>ARC-Challenge</code> test set (<b>+4.52% to +12.62%</b>, McNemar <i>p</i> &lt; 10<sup>&minus;4</sup> to <i>p</i> &lt; 10<sup>&minus;6</sup>) while transferring positively across three unseen out-of-distribution (OOD) benchmarks (<code>OpenBookQA</code>, <code>HellaSwag</code>, <code>MMLU</code>, macro-averaging <b>+2.16% to +5.40%</b>). Within hybrid linear-attention models, editing only the Gated DeltaNet output projections (<code>linear_attn.out_proj</code>) improves <code>ARC-Challenge</code> validation by <b>+8.00%</b> on <code>Qwen3.5-2B</code> and <b>+8.50%</b> on <code>Qwen3.5-4B</code> with negligible perplexity drift (&Delta;PPL = &minus;0.009 on both). Finally, our diagnostic ablations establish why covariance whitening is required for spectral stability and fluency preservation across step sizes&mdash;while unwhitened gradients can occasionally score higher at a tuned step size before collapsing&mdash;and characterize the linear regime boundary on 200-problem <code>GSM8K</code> chain-of-thought generation.
</div>

<h2>1. Introduction</h2>
<p>Small language models (SLMs) in the 0.6B&ndash;4B parameter range are increasingly deployed on edge and workstation hardware, yet their discriminative reasoning reliability often lags behind larger models. Standard post-training remedies&mdash;such as supervised fine-tuning (SFT), LoRA [5], Direct Preference Optimization (DPO) [12], or online reinforcement learning&mdash;require iterative gradient optimization, AdamW optimizer state memory, and multi-step hyperparameter tuning.</p>
<p>An intriguing alternative is <i>direct weight surgery</i>: computing a single, permanent edit &Delta;<i>W</i><sub>&ell;</sub> to existing weight matrices without iterative training loops or optimizer state overhead. Prior weight-editing methods such as ROME [6], MEMIT [7], and AlphaEdit [3] target localized factual associations rather than broad discriminative reasoning, whereas SVD-based compression methods such as SVD-LLM [15] and LASER [13] truncate or compress existing weights rather than injecting contrastive decision-boundary directions. More recently, Weight-Space Programming (WSP) [14] demonstrated that frontier LLM agents can inspect and rewrite small-model weights, but at the cost of an expensive outer agent loop.</p>
<p>In this paper, we ask: <i>Can a fully automated, single-shot closed-form spectral update directly improve discriminative reasoning and answer calibration in small and hybrid language models without iterative training, and how do hybrid Gated DeltaNet layers respond compared to Softmax Attention within the same model?</i></p>
<p>We propose <b>Asymmetric Spectral Whitened Weight Surgery (ASWS)</b> and evaluate it systematically across four models (<code>Qwen3-0.6B</code>, <code>Qwen3-1.7B</code>, <code>Qwen3.5-2B</code>, and <code>Qwen3.5-4B</code>). Our main contributions are:</p>
<ol>
  <li><b>Single-Shot Closed-Form Discriminative Surgery:</b> ASWS combines hard-negative pairwise-margin sensitivity with input-covariance whitening and top-<i>k</i> SVD denoising in a single deterministic pass, achieving <b>+4.52% to +12.62%</b> accuracy gains on unseen <code>ARC-Challenge</code> test questions (<i>N</i> = 1,172) with zero iterative training or optimizer state memory, while allowing instant post-hoc re-scaling of (&alpha;, <i>k</i>) from a single cached decomposition.</li>
  <li><b>Positive OOD Transfer:</b> Extracted strictly from 250 <code>ARC-Challenge</code> training examples, ASWS transfers positively across <code>OpenBookQA</code> (<i>N</i> = 500), <code>HellaSwag</code> (<i>N</i> = 300), and 57-subject <code>MMLU</code> (<i>N</i> = 300), raising macro OOD averages by <b>+2.16% to +5.40%</b> with statistically significant gains on <code>OpenBookQA</code> and <code>MMLU</code> at 2B&ndash;4B scales (<i>p</i> &le; 7.2&times;10<sup>&minus;4</sup>).</li>
  <li><b>Hybrid Layer Decomposition:</b> Within 3:1 hybrid <code>Qwen3.5</code> models [11, 16], editing Gated DeltaNet <code>linear_attn.out_proj</code> layers alone yields <b>+8.00%</b> (2B) and <b>+8.50%</b> (4B) validation gains with negligible perplexity change (&Delta;PPL = &minus;0.009), and we document the empirical editability gap observed between <code>Qwen3.5-2B</code> and size-matched <code>Qwen3-1.7B</code>.</li>
  <li><b>Theoretical &amp; Diagnostic Ablations:</b> We show why symmetric forward-only covariance updates are directionally blind, demonstrate that covariance whitening stabilizes fluency across step sizes (whereas unwhitened 1-shot gradients can trigger PPL explosions up to 4.41&times;10<sup>8</sup>), show that non-contrastive SFT edits collapse open-ended chain-of-thought (<code>GSM8K</code> 42.5% &rarr; 5.0%) via premature <code>&lt;eos&gt;</code> bias, and document the linear regime boundary on <code>GSM8K-200</code> (49.50% &rarr; 49.50% with 25.7% faster generation).</li>
</ol>

<h2>2. Related Work</h2>
<p>Table 1 positions ASWS relative to existing weight-modification and adaptation paradigms. ROME [6], MEMIT [7], and AlphaEdit [3] use second-order input covariance statistics to project factual key-value updates into subspaces that minimally perturb existing knowledge. ASWS borrows the geometric principle of covariance-whitened null-space preservation, but replaces localized factual key-value targets with a global contrastive margin sensitivity matrix. SVD-LLM [15] applies truncation-aware data whitening before SVD compression, and LASER [13] shows that selective rank reduction in MLP layers can improve reasoning. Meanwhile, hybrid linear-attention architectures such as Gated DeltaNet [16] (adopted in <code>Qwen3.5</code> at a 3:1 linear-to-full attention ratio [11]) maintain fast-weight associative states rather than quadratic softmax caches. To our knowledge, ASWS is the first study to decompose single-shot spectral weight surgery across Gated DeltaNet versus Full Attention layers within hybrid models.</p>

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
      <tr><td class="left">ROME / MEMIT / AlphaEdit [3, 6, 7]</td><td>Factual memory</td><td>Closed-form</td><td>Yes</td><td>No</td></tr>
      <tr><td class="left">SVD-LLM / LASER [13, 15]</td><td>Compression / pruning</td><td>Single-shot SVD</td><td>Yes</td><td>No</td></tr>
      <tr><td class="left">CAA / Steering [9]</td><td>Activation steering</td><td>Forward pass</td><td>No (runtime hook)</td><td>No</td></tr>
      <tr><td class="left">WSP [14]</td><td>Agentic weight repair</td><td>Frontier LLM loop</td><td>Yes</td><td>Limited</td></tr>
      <tr><td class="left">LoRA [5]</td><td>Task adaptation</td><td>Multi-step AdamW</td><td>Adapter / merge</td><td>Yes</td></tr>
      <tr class="group-sep"><td class="left"><b>ASWS (Ours)</b></td><td><b>MC Reasoning + OOD</b></td><td><b>1-pass closed-form</b></td><td><b>Yes (0 opt. states)</b></td><td><b>Yes (analyzed)</b></td></tr>
    </tbody>
  </table>
</div>

<h2>3. Methodology: ASWS</h2>
<p>Let <i>W</i><sub>&ell;</sub> &isin; &#8477;<sup><i>d</i><sub>out</sub> &times; <i>d</i><sub>in</sub></sup> denote a residual-writing linear projection at decoder layer &ell; (specifically <code>mlp.down_proj</code>, <code>self_attn.o_proj</code>, or <code>linear_attn.out_proj</code>). Given a fixed calibration dataset ordering, ASWS is completely deterministic with zero random seed variance.</p>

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
<p><b>1. Hard-Negative Pairwise-Margin Sensitivity.</b> For each question <i>q<sub>i</sub></i>, we identify the highest-scoring incorrect option (hard negative) <i>c<sub>i</sub></i><sup>&minus;</sup> = argmax<sub><i>c</i> &ne; <i>c<sub>i</sub></i><sup>+</sup></sub> &ell;<sub>&theta;</sub>(<i>c</i> | <i>q<sub>i</sub></i>), where &ell;<sub>&theta;</sub>(<i>c</i> | <i>q</i>) is length-normalized log-probability. We compute the single-pass pairwise-margin sensitivity:</p>
<div class="eq-row">
  <div class="eq-body"><i>G</i><sub>&ell;</sub> = (1 / <i>N</i>) &Sigma;<sub><i>i</i>=1..<i>N</i></sub> &nabla;<sub><i>W</i><sub>&ell;</sub></sub> log &sigma;( &ell;<sub>&theta;</sub>(<i>c<sub>i</sub></i><sup>+</sup> | <i>q<sub>i</sub></i>) &minus; &ell;<sub>&theta;</sub>(<i>c<sub>i</sub></i><sup>&minus;</sup> | <i>q<sub>i</sub></i>) )</div>
  <div class="eq-num">(1)</div>
</div>
<p>The logistic margin weights harder/misclassified examples higher while cancelling shared prompt-format and token-prior gradients between <i>c<sub>i</sub></i><sup>+</sup> and <i>c<sub>i</sub></i><sup>&minus;</sup>.</p>

<p><b>2. Input-Covariance Whitening (Natural-Gradient Projection).</b> During the same pass, we record mean-pooled input activations <i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup>, <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup> &isin; &#8477;<sup><i>d</i><sub>in</sub></sup> entering <i>W</i><sub>&ell;</sub> and accumulate the empirical input covariance. Mean-pooling activations across sequence tokens matches the sequence-level log-probability margin objective while keeping covariance accumulation in <i>O</i>(<i>d</i><sub>in</sub><sup>2</sup>) memory without token-length buffer overhead:</p>
<div class="eq-row">
  <div class="eq-body"><i>C</i><sub>&ell;</sub> = (1 / 2<i>N</i>) &Sigma;<sub><i>i</i>=1..<i>N</i></sub> ( <i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup>(<i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup>)<sup>&top;</sup> + <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup>(<i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup>)<sup>&top;</sup> ), &nbsp;&nbsp; &lambda;<sub>&ell;</sub> = &rho; &middot; tr(<i>C</i><sub>&ell;</sub>) / <i>d</i><sub>in</sub></div>
  <div class="eq-num">(2)</div>
</div>
<div class="eq-row">
  <div class="eq-body"><i>M</i><sub>&ell;</sub> = <i>G</i><sub>&ell;</sub> (<i>C</i><sub>&ell;</sub> + &lambda;<sub>&ell;</sub><i>I</i>)<sup>&minus;1</sup></div>
  <div class="eq-num">(3)</div>
</div>

<p><b>3. Spectral Denoising &amp; Scale-Normalized Permanent Update.</b> To suppress rank-1 noise and retain coherent reasoning directions, we take the top-<i>k</i> truncated SVD of <i>M</i><sub>&ell;</sub> = <i>U</i><sub>&ell;</sub>&Sigma;<sub>&ell;</sub><i>V</i><sub>&ell;</sub><sup>&top;</sup> and apply a dimensionless relative Frobenius step &alpha;. Once the SVD is computed, arbitrary (&alpha;, <i>k</i>) combinations can be evaluated immediately without re-running backward passes:</p>
<div class="eq-row">
  <div class="eq-body"><i>M&#771;</i><sub>&ell;</sub><sup>(<i>k</i>)</sup> = <i>U</i><sub>&ell;,:<i>k</i></sub> &Sigma;<sub>&ell;,:<i>k</i></sub> <i>V</i><sub>&ell;,:<i>k</i></sub><sup>&top;</sup>, &nbsp;&nbsp;&nbsp; <i>W</i><sub>&ell;</sub> &larr; <i>W</i><sub>&ell;</sub> + &alpha; &middot; (||<i>W</i><sub>&ell;</sub>||<sub>F</sub> / ||<i>M&#771;</i><sub>&ell;</sub><sup>(<i>k</i>)</sup>||<sub>F</sub>) &middot; <i>M&#771;</i><sub>&ell;</sub><sup>(<i>k</i>)</sup></div>
  <div class="eq-num">(4)</div>
</div>

<h2>4. Experimental Setup</h2>
<p><b>Models and Hardware.</b> We evaluate four open-weight models in <code>bfloat16</code>: (i) <code>Qwen3-0.6B</code> (28 layers, pure Transformer) [10] on an RTX 5060 Laptop GPU (8 GB VRAM); (ii) <code>Qwen3-1.7B</code> (28 layers, pure Transformer) on an ASUS Ascent GX10 (NVIDIA GB10, 121.6 GB unified memory); (iii) <code>Qwen3.5-2B</code> (24 layers: 18 Gated DeltaNet + 6 Full Attention, 3:1 hybrid) [11] on the GX10; and (iv) <code>Qwen3.5-4B</code> (32 layers: 24 Gated DeltaNet + 8 Full Attention, 3:1 hybrid) on the GX10.</p>
<p><b>Strict Zero-Leakage Protocol and Benchmarks.</b> All ASWS and baseline edits are extracted strictly from <i>N</i> = 250 examples of <code>ARC-Challenge train</code> [1]. Hyperparameters (&alpha;, component group) are selected on <code>ARC-Challenge validation</code> (<i>N</i> = 200). Final evaluation is performed on: (a) full unseen <code>ARC-Challenge test</code> (<i>N</i> = 1,172); (b) 3-tier OOD suite (<i>N</i> = 1,100): <code>OpenBookQA test</code> (<i>N</i> = 500) [8], <code>HellaSwag val</code> (<i>N</i> = 300) [17], and 57-subject strided <code>MMLU test</code> (<i>N</i> = 300, &approx;5 questions per subject) [4], reporting <code>OOD Avg</code> as their unweighted macro mean (noting that <i>N</i> = 300 subsets carry &plusmn;5% finite-sample resolution unless backed by paired significance tests); (c) question-text perplexity (<code>Prompt PPL</code>) on 50 validation prompts and exact two-sided paired McNemar tests strictly on held-out test and OOD sets; and (d) a pure-PyTorch 1-epoch pairwise LoRA baseline (LoRA rank <i>r</i> = 8, lora_alpha = 16, AdamW lr = 10<sup>&minus;4</sup>, grad accum 4) on the exact same 250 <code>ARC-train</code> examples.</p>

<h2>5. Main Results</h2>
<h3>5.1 Scaling Across Pure and Hybrid Architectures</h3>
<p>Table 2 and Figure 1 summarize our main results using the single validation-selected configuration per model. ASWS consistently improves both unseen <code>ARC-Challenge</code> test accuracy (<b>+4.52% to +12.62%</b>, all <i>p</i> &lt; 10<sup>&minus;4</sup>) and 3-tier macro OOD average (<b>+2.16% to +5.40%</b>) across every scale. On held-out OOD benchmarks, paired McNemar tests confirm statistically significant gains on <code>OpenBookQA</code> (<i>p</i> = 4.7&times;10<sup>&minus;4</sup> at 2B-<i>k</i>8, <i>p</i> = 3.2&times;10<sup>&minus;5</sup> at 2B-<i>k</i>32, <i>p</i> = 9.6&times;10<sup>&minus;5</sup> at 4B) and <code>MMLU</code> (<i>p</i> = 0.014 at 1.7B, <i>p</i> = 7.2&times;10<sup>&minus;4</sup> at 2B-<i>k</i>8, <i>p</i> = 2.0&times;10<sup>&minus;4</sup> at 4B), while <code>HellaSwag</code> changes remain small and non-significant (<i>p</i> &ge; 0.22).</p>
<p><b>Role of Covariance Whitening.</b> Comparing ASWS against unwhitened <code>Raw 1-Shot Grad</code> at the identical step size &alpha; clarifies why whitening is essential for <i>spectral stability and fluency preservation</i> rather than being strictly required for accuracy at every operating point. On <code>Qwen3.5-2B</code> at &alpha; = 0.008, <code>Raw Grad</code> achieves higher multiple-choice accuracy (<b>57.00%</b> ARC-test, <b>47.29%</b> OOD Avg) than ASWS (<i>k</i> = 8: 52.82% / 46.29%), but inflates perplexity by +76% (11.19 &rarr; 19.70). Increasing to &alpha; = 0.020 causes <code>Raw Grad</code> to collapse catastrophically (PPL = 4.41&times;10<sup>8</sup>, OOD &minus;4.36%), and across 0.6B, 1.7B, and 4B, <code>Raw Grad</code> consistently explodes perplexity (68.5 to 3877.7) and harms OOD accuracy (&minus;0.60% to &minus;10.48%).</p>

<div class="table-wrap">
  <div class="table-caption"><b>Table 2:</b> Main scaling and OOD generalization results using the single validation-selected configuration per model (<i>k</i> = 8 for ASWS, <i>r</i> = 8 for LoRA unless noted). <code>OOD Avg</code> is the unweighted macro mean of OBQA (<i>N</i> = 500), HS (<i>N</i> = 300), and MMLU (<i>N</i> = 300). &dagger;On <code>Qwen3-0.6B</code>, Raw Grad <code>ARC-test</code> was omitted after validation PPL collapsed to 370.6.</div>
  <table>
    <thead>
      <tr>
        <th class="left">Model (Arch)</th>
        <th class="left">Method</th>
        <th>ARC-test</th>
        <th>&Delta;ARC</th>
        <th>OBQA</th>
        <th>HS</th>
        <th>MMLU</th>
        <th>OOD Avg</th>
        <th>PPL &darr;</th>
      </tr>
    </thead>
    <tbody>
      <tr><td class="left" rowspan="3"><code>Qwen3-0.6B</code><br><small>(Pure)</small></td><td class="left">Baseline</td><td>33.36%</td><td>&mdash;</td><td>34.80%</td><td>41.33%</td><td>32.00%</td><td>36.04%</td><td>21.78</td></tr>
      <tr><td class="left">Raw Grad (&alpha;=0.005)</td><td>&mdash;&dagger;</td><td>&mdash;</td><td>28.80%</td><td>40.33%</td><td>28.00%</td><td>32.38%</td><td class="bad">370.56</td></tr>
      <tr><td class="left"><b>ASWS (<i>k</i>=8, &alpha;=0.005)</b></td><td class="best">40.10%</td><td class="best">+6.74%</td><td class="best">38.20%</td><td class="best">42.67%</td><td class="best">36.33%</td><td class="best">39.07%</td><td>22.45</td></tr>

      <tr class="group-sep"><td class="left" rowspan="4"><code>Qwen3-1.7B</code><br><small>(Pure)</small></td><td class="left">Baseline</td><td>41.64%</td><td>&mdash;</td><td>40.60%</td><td>43.33%</td><td>38.33%</td><td>40.75%</td><td>17.31</td></tr>
      <tr><td class="left">Raw Grad (&alpha;=0.003)</td><td>28.67%</td><td class="bad">&minus;12.97%</td><td>25.80%</td><td>38.00%</td><td>27.00%</td><td>30.27%</td><td class="bad">3877.68</td></tr>
      <tr><td class="left"><b>ASWS (<i>k</i>=8, &alpha;=0.003)</b></td><td class="best">46.16%</td><td class="best">+4.52%</td><td class="best">41.40%</td><td class="best">43.67%</td><td class="best">43.67%</td><td class="best">42.91%</td><td>19.70</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>51.88%</td><td>+10.24%</td><td>45.00%</td><td>43.33%</td><td>46.33%</td><td>44.89%</td><td>15.25</td></tr>

      <tr class="group-sep"><td class="left" rowspan="6"><code>Qwen3.5-2B</code><br><small>(Hybrid 3:1)</small></td><td class="left">Baseline</td><td>42.24%</td><td>&mdash;</td><td>36.00%</td><td>48.33%</td><td>38.33%</td><td>40.89%</td><td>11.19</td></tr>
      <tr><td class="left">Raw Grad (&alpha;=0.008)</td><td>57.00%</td><td>+14.76%</td><td>44.20%</td><td>51.67%</td><td>46.00%</td><td>47.29%</td><td>19.70</td></tr>
      <tr><td class="left">Raw Grad (&alpha;=0.020)</td><td>42.58%</td><td>+0.34%</td><td>33.60%</td><td>41.33%</td><td>34.67%</td><td>36.53%</td><td class="bad">4.41&times;10<sup>8</sup></td></tr>
      <tr><td class="left"><b>ASWS (<i>k</i>=8, &alpha;=0.008)</b></td><td class="best">52.82%</td><td class="best">+10.58%</td><td class="best">43.20%</td><td class="best">49.33%</td><td class="best">46.33%</td><td class="best">46.29%</td><td class="best">12.15</td></tr>
      <tr><td class="left"><b>ASWS (<i>k</i>=32, &alpha;=0.020)</b></td><td class="best">54.86%</td><td class="best">+12.62%</td><td class="best">45.20%</td><td class="best">49.33%</td><td>42.33%</td><td class="best">45.62%</td><td>16.33</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>61.35%</td><td>+19.11%</td><td>49.40%</td><td>50.00%</td><td>50.67%</td><td>50.02%</td><td>10.99</td></tr>

      <tr class="group-sep"><td class="left" rowspan="4"><code>Qwen3.5-4B</code><br><small>(Hybrid 3:1)</small></td><td class="left">Baseline</td><td>52.22%</td><td>&mdash;</td><td>41.20%</td><td>57.67%</td><td>43.67%</td><td>47.51%</td><td>9.81</td></tr>
      <tr><td class="left">Raw Grad (&alpha;=0.005)</td><td>57.42%</td><td>+5.20%</td><td>46.40%</td><td>52.00%</td><td>42.33%</td><td>46.91%</td><td class="bad">68.49</td></tr>
      <tr><td class="left"><b>ASWS (<i>k</i>=8, &alpha;=0.005)</b></td><td class="best">63.82%</td><td class="best">+11.60%</td><td class="best">48.00%</td><td>56.33%</td><td class="best">53.33%</td><td class="best">52.55%</td><td class="best">10.73</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>75.68%</td><td>+23.46%</td><td>57.80%</td><td>61.00%</td><td>57.00%</td><td>58.60%</td><td>9.84</td></tr>
    </tbody>
  </table>
</div>

<figure>
  <img src="{imgs['fig1_scaling_and_ood']}" alt="Scaling and OOD Generalization">
  <figcaption><b>Figure 1:</b> Scaling across pure (<code>Qwen3-0.6B/1.7B</code>) and 3:1 hybrid (<code>Qwen3.5-2B/4B</code>) models on (a) unseen <code>ARC-Challenge</code> test (<i>N</i> = 1,172) and (b) 3-tier macro OOD average (<i>N</i> = 1,100). ASWS consistently improves both in-domain and OOD accuracy while preserving fluency across all scales, whereas Raw 1-Shot Grad behaves unstably&mdash;degrading OOD accuracy on 0.6B, 1.7B, and 4B, and nearly doubling PPL to 19.7 on 2B (<i>k</i> = 8) before collapsing at larger step sizes.</figcaption>
</figure>

<h3>5.2 Hybrid Component Decomposition</h3>
<p>Empirically comparing size-matched models with similar baseline accuracy&mdash;pure Transformer <code>Qwen3-1.7B</code> (41.64% ARC-test, 38.33% MMLU) versus hybrid <code>Qwen3.5-2B</code> (42.24% ARC-test, 38.33% MMLU)&mdash;we observe a 2.3&times; larger single-shot test gain on <code>Qwen3.5-2B</code> (<b>+10.58%</b> vs. +4.52%) alongside lower perplexity drift (+0.96 vs. +2.39 PPL). Because these two models come from different release generations and pretraining recipes, cross-model differences remain an empirical observation rather than causal architectural proof.</p>
<p>To isolate architectural behavior cleanly without cross-model confounders, Table 3 and Figure 2 decompose layer groups <i>within</i> the same <code>Qwen3.5-2B</code> and <code>Qwen3.5-4B</code> models: (1) <b>Zero-Degradation DeltaNet Surgery:</b> editing Gated DeltaNet <code>linear_attn.out_proj</code> layers alone yields <b>+8.00%</b> validation gain on 2B (matching <code>full_attn_all</code> at +8.00%) and <b>+8.50%</b> on 4B (exceeding <code>full_attn_all</code> at +6.00%), with negligible perplexity change (&Delta;PPL = &minus;0.009 on both); and (2) <b>Directional Asymmetry:</b> reversing the sign (&alpha; = &minus;0.005) drops validation accuracy across every group (up to <b>&minus;26.00%</b> on <code>Qwen3.5-4B</code>), confirming directional asymmetry in contrast to symmetric CSWS (Proposition 1).</p>

<div class="table-wrap">
  <div class="table-caption"><b>Table 3:</b> Within-model component-level ablation on 3:1 hybrid <code>Qwen3.5</code> models (exploratory <code>ARC-val</code>, <i>N</i> = 200). Editing Gated DeltaNet <code>linear_attn.out_proj</code> layers alone yields +8.00% to +8.50% validation gains with negligible perplexity drift (&Delta;PPL = &minus;0.009).</div>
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
  <figcaption><b>Figure 2:</b> Within-model hybrid component decomposition on <code>Qwen3.5-2B</code> and <code>Qwen3.5-4B</code>. Every component exhibits strong +&alpha; gains and &minus;&alpha; directional drops, with Gated DeltaNet (<code>linear_attn.out_proj</code>) achieving +8.0% to +8.5% gains with negligible perplexity drift.</figcaption>
</figure>

<h3>5.3 Fluency, Compute Cost, and Comparison vs. 1-Epoch LoRA</h3>
<p>Figure 3 plots validation accuracy gain against log perplexity drift log<sub>10</sub>(PPL / PPL<sub>base</sub>). ASWS remains clustered near zero fluency drift across all scales and ranks, whereas unwhitened raw gradients destabilize the language model at larger step sizes. Table 4 reports exact hyperparameters and wall-clock runtimes across all models against 1-epoch pairwise LoRA (62 AdamW steps on the same 250 <code>ARC-train</code> examples).</p>
<ul>
  <li><b>Accuracy &amp; Fluency Tradeoff:</b> Merged LoRA also adds zero runtime parameters, and on larger models (1.7B, 2B, 4B) 1-epoch AdamW LoRA achieves higher test accuracy (e.g., 75.68% vs. 63.82% on 4B) and lower PPL (9.84 vs. 10.73). Single-shot ASWS captures roughly half to two-thirds of LoRA's gain in a single closed-form linear update without AdamW optimizer states.</li>
  <li><b>Memory &amp; Wall-Clock Runtime:</b> On an 8 GB laptop GPU (<code>Qwen3-0.6B</code>), ASWS finishes in <b>139.1s</b> (<b>2.9&times; faster</b> than LoRA's 404.0s) and edges out LoRA on the matched 500-item OOD runner subset (39.78% vs. 38.55%, <i>p</i> = 0.0414 on <code>MMLU</code>, distinct from the full <i>N</i> = 1,100 OOD evaluation in Table 2). On the 121 GB GX10, our unoptimized reference implementation computes full <code>float32</code> dense SVD across all candidate groups (317.6s&ndash;859.6s), taking longer than single-group <code>bfloat16</code> LoRA (45.6s&ndash;113.2s); replacing dense SVD with randomized truncated SVD (<code>torch.svd_lowrank</code>) on a single selected group would eliminate most of that spectral overhead.</li>
</ul>

<div class="table-wrap">
  <div class="table-caption"><b>Table 4:</b> Exact hyperparameters, hardware, and wall-clock runtime comparison for reproducibility (all ASWS runs are deterministic with &rho; = 0.2, <i>N</i><sub>train</sub> = 250). LoRA trains for 1 epoch of AdamW (<i>r</i> = 8, lr = 10<sup>&minus;4</sup>) on the same target group.</div>
  <table>
    <thead>
      <tr>
        <th class="left">Model</th>
        <th class="left">Hardware</th>
        <th class="left">Target Group</th>
        <th>ASWS (<i>k</i>, &alpha;)</th>
        <th>ASWS Time (Col + SVD)</th>
        <th>LoRA Time</th>
        <th>LoRA Params</th>
      </tr>
    </thead>
    <tbody>
      <tr><td class="left"><code>Qwen3-0.6B</code></td><td class="left">RTX 5060 (8 GB)</td><td class="left"><code>mlp_all</code></td><td>(8, 0.005)</td><td class="best">139.1s (124.8 + 14.4)</td><td>404.0s</td><td>0.92M</td></tr>
      <tr><td class="left"><code>Qwen3-1.7B</code></td><td class="left">GX10 (121 GB)</td><td class="left"><code>all_residual</code></td><td>(8, 0.003)</td><td>343.7s (232.8 + 110.9)</td><td>45.6s</td><td>2.75M</td></tr>
      <tr><td class="left"><code>Qwen3.5-2B</code></td><td class="left">GX10 (121 GB)</td><td class="left"><code>mlp_linear_attn</code></td><td>(8, 0.008)</td><td>317.6s (223.6 + 94.0)</td><td>58.2s</td><td>1.18M</td></tr>
      <tr><td class="left"><code>Qwen3.5-2B</code></td><td class="left">GX10 (121 GB)</td><td class="left"><code>mlp_all</code></td><td>(32, 0.020)</td><td>271.6s (195.3 + 76.3)</td><td>&mdash;</td><td>&mdash;</td></tr>
      <tr><td class="left"><code>Qwen3.5-4B</code></td><td class="left">GX10 (121 GB)</td><td class="left"><code>all_residual</code></td><td>(8, 0.005)</td><td>859.6s (554.6 + 305.0)</td><td>113.2s</td><td>4.72M</td></tr>
    </tbody>
  </table>
</div>

<figure class="narrow">
  <img src="{imgs['fig3_fluency_pareto']}" alt="Accuracy vs Fluency Pareto">
  <figcaption><b>Figure 3:</b> Accuracy gain vs. fluency drift across all four models. ASWS stays inside the safe fluency regime (PPL &le; 1.8&times; base) while Raw 1-Shot Grad triggers catastrophic perplexity explosions at larger step sizes.</figcaption>
</figure>

<h2>6. Diagnostic Ablations and Regime Boundary</h2>
<p>Figure 4 summarizes our controlled ablations on <code>Qwen3-0.6B</code>:</p>
<ol>
  <li><b>Symmetric CSWS vs. ASWS:</b> Forward-only linear cross-covariance yields +1.5% for both +&alpha; and &minus;&alpha; on <code>ARC-val</code>, confirming Proposition 1.</li>
  <li><b>Contrastive vs. Non-Contrastive SFT on Open-Ended CoT:</b> Applying single-shot whitened surgery using only positive <code>GSM8K</code> [2] solutions (log <i>P</i>(<i>y</i><sup>+</sup> | <i>q</i>) without a negative contrast) collapses <code>GSM8K</code> (<i>N</i> = 40) from <b>42.50% to 5.00%</b>, shrinking generation time from 205.8s to 16.6s as the dominant singular vector triggers immediate <code>&lt;eos&gt;</code> emission. Unwhitened raw gradient collapses <code>GSM8K</code> (<i>N</i> = 30) to <b>0.00%</b> via repetition loops.</li>
  <li><b>On-Policy Contrastive <code>GSM8K-200</code> Regime Boundary:</b> Collecting 56 on-policy mistake pairs (<i>y</i><sup>+</sup>, <i>y</i><sup>&minus;</sup>) from 100 <code>GSM8K</code> training problems (omitting <code>&lt;eos&gt;</code>) eliminates premature stopping and preserves exact accuracy on 200 unseen <code>GSM8K</code> test problems (<b>49.50%</b> baseline vs. <b>49.50%</b> ASWS; McNemar: 29 fixed, 29 broken, <i>p</i> = 1.0) while reducing total generation time by <b>25.7%</b> (1124.2s &rarr; 835.2s). This establishes a clear empirical regime boundary: single-shot linear weight surgery excels at calibrating discriminative multiple-choice decision boundaries (<code>ARC</code>, <code>OpenBookQA</code>, <code>MMLU</code>) and pruning verbose generation, whereas 150+ token nonlinear autoregressive arithmetic chains require multi-step iterative updates or RL.</li>
</ol>

<figure>
  <img src="{imgs['fig4_diagnostic_ablations']}" alt="Diagnostic Ablations and Regime Boundary">
  <figcaption><b>Figure 4:</b> (a) Diagnostic ablations on <code>Qwen3-0.6B</code> showing why two-sided contrast and covariance whitening are required for stability. (b) Empirical regime boundary comparing discriminative/OOD tasks (&alpha; = 0.005) against 200-problem autoregressive <code>GSM8K</code> CoT.</figcaption>
</figure>

<h2>7. Limitations and Future Work</h2>
<p>First, our main gains are evaluated via length-normalized log-probability scoring on multiple-choice benchmarks, where both ASWS and pairwise LoRA optimize discriminative answer calibration; comparing ASWS directly against inference-time calibration (contextual calibration, few-shot prompting), CAA steering [9], LASER [13], and norm-matched random rank-<i>k</i> control directions is an important next step. Second, single-shot ASWS is a linear rank-<i>k</i> perturbation: multi-step autoregressive math (<code>GSM8K-200</code>) hits a zero-net-gain regime boundary, motivating <i>iterative</i> multi-round ASWS (3&ndash;5 small steps with refreshed on-policy negatives). Third, our experiments focus on <code>Qwen3</code> and <code>Qwen3.5</code>; validating ASWS on non-Qwen families such as <code>Llama-3.2</code> and <code>Gemma-3</code> (for which our runner already provides native support) will establish cross-family generality. Finally, replacing full <code>float32</code> SVD with randomized low-rank SVD (<code>torch.svd_lowrank</code>) will substantially accelerate single-shot surgery on 2B&ndash;4B+ models.</p>

<h2>8. Conclusion</h2>
<p>We presented <b>ASWS</b>, a deterministic single-shot closed-form weight surgery method that combines hard-negative pairwise-margin sensitivity, input-covariance whitening, and top-<i>k</i> SVD denoising. Across 0.6B&ndash;4B pure and 3:1 hybrid models, ASWS delivers +4.52% to +12.62% unseen <code>ARC-Challenge</code> test gains and +2.16% to +5.40% macro OOD transfer without iterative training loops or optimizer state overhead, while demonstrating that Gated DeltaNet layers in hybrid architectures can be edited for +8.0% to +8.5% validation gains with negligible perplexity drift.</p>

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
<title>ASWS Makalesi (Türkçe)</title>
<style>{COMMON_CSS}</style>
</head>
<body>

<header class="paper-header">
  <h1 class="paper-title">Küçük ve Hibrit Dil Modellerinde Muhakeme Artışı İçin Tek-Seferlik Kontrastif Spektral Ağırlık Cerrahisi (ASWS)</h1>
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
    <div class="affil">Millî Eğitim Bakanlığı, Türkiye &bull; <sup>*</sup>Sorumlu yazar &bull; Kod: <a href="https://github.com/evrentemiz/ASWS-Weight-Surgery" style="color:#005a8f; text-decoration:none;">github.com/evrentemiz/ASWS-Weight-Surgery</a></div>
  </div>
</header>

<div class="abstract-box">
  <div class="abs-title">Özet (Abstract)</div>
  Küçük dil modellerinin (SLM, 0.6B&ndash;4B parametre) ayırt edici muhakeme doğruluğunu artırmak için yaygın olarak kullanılan pekiştirmeli öğrenme (RL) veya adaptör tabanlı ince ayar (LoRA/SFT) yöntemleri çok adımlı optimizasyon döngüleri ve optimizer durum belleği gerektirir. Bu çalışmada, eğitim epoch'u veya optimizer belleği olmadan, doğrudan önceden eğitilmiş ağırlıklara yapılan tek bir kapalı-form müdahalenin çoktan seçmeli muhakemeyi ve yanıt kalibrasyonunu kalıcı olarak iyileştirip iyileştiremeyeceğini araştırıyoruz. Zorlayıcı yanlış seçenek (hard-negative) ikili marj duyarlılığını (<i>G</i><sub>&ell;</sub>) çıkaran, bunu düzenlileştirilmiş giriş aktivasyon kovaryansının tersiyle (<i>C</i><sub>&ell;</sub> + &lambda;<sub>&ell;</sub><i>I</i>)<sup>&minus;1</sup> beyazlatan ve ilk <i>k</i> tekil değer ayrışımı (SVD) güncellemesini doğrudan artık-yol projeksiyonlarına uygulayan deterministik tek geçişli <b>Asimetrik Spektral Beyazlatmalı Ağırlık Cerrahisi (ASWS)</b> yöntemini öneriyoruz. Saf Transformer (<code>Qwen3-0.6B</code>, <code>Qwen3-1.7B</code>) ve 3:1 hibrit Gated DeltaNet (<code>Qwen3.5-2B</code>, <code>Qwen3.5-4B</code>) mimarilerini kapsayan dört modelde, yalnızca 250 <code>ARC-Challenge</code> eğitim örneğinden hesaplanan ASWS; hiç görülmemiş 1.172 soruluk <code>ARC-Challenge</code> test setinde anlamlı artışlar (<b>+%4.52 ila +%12.62</b>, McNemar <i>p</i> &lt; 10<sup>&minus;4</sup> &ndash; 10<sup>&minus;6</sup>) sağlarken, üç farklı alan-dışı testte (<code>OpenBookQA</code>, <code>HellaSwag</code>, <code>MMLU</code>) makro ortalama <b>+%2.16 ila +%5.40</b> pozitif transfer göstermiştir. Hibrit lineer-dikkat modelleri içinde yalnızca Gated DeltaNet çıkış projeksiyonlarına (<code>linear_attn.out_proj</code>) müdahale etmek <code>Qwen3.5-2B</code>'de <b>+%8.00</b> ve <code>Qwen3.5-4B</code>'de <b>+%8.50</b> doğrulama artışı sağlarken akıcılığı ihmal edilebilir düzeyde korumuştur (&Delta;PPL = &minus;0.009). Son olarak teşhis ablasyonlarımız, kovaryans beyazlatmanın adım boyutları boyunca spektral kararlılık ve akıcılık koruması için neden gerekli olduğunu göstermekte ve 200 soruluk <code>GSM8K</code> adım adım çözüm üretimindeki lineer rejim sınırını ortaya koymaktadır.
</div>

<h2>1. Giriş</h2>
<p>0.6B&ndash;4B parametre aralığındaki küçük dil modelleri (SLM) uç cihazlarda ve yerel iş istasyonlarında giderek daha fazla kullanılmaktadır; ancak ayırt edici muhakeme güvenilirlikleri büyük modellere kıyasla geride kalmaktadır. İnce ayar (SFT), LoRA [5], Doğrudan Tercih Optimizasyonu (DPO) [12] veya çevrimiçi RL gibi standart eğitim sonrası yöntemler yinelemeli gradyan optimizasyonu, AdamW optimizer durum belleği ve çok adımlı hiperparametre ayarı gerektirir.</p>
<p>İlgi çekici bir alternatif, <i>doğrudan ağırlık cerrahisidir</i>: yinelemeli eğitim döngüleri veya optimizer belleği olmadan mevcut ağırlık matrislerine tek bir kalıcı &Delta;<i>W</i><sub>&ell;</sub> düzeltmesi uygulamak. Literatürdeki ROME [6], MEMIT [7] ve AlphaEdit [3] gibi yöntemler geniş ayırt edici muhakeme yerine tekil olgusal hafıza düzenlemeyi hedeflerken; SVD-LLM [15] ve LASER [13] ağırlık sıkıştırma/budama odaklıdır. Yakın tarihli Weight-Space Programming (WSP) [14] yaklaşımı ise büyük bir ajan LLM'in küçük model ağırlıklarını inceleyip yeniden yazabileceğini göstermiş, ancak pahalı bir dış ajan döngüsüne dayanmıştır.</p>
<p>Bu makalede şu temel soruyu soruyoruz: <i>Tam otomatik, tek-seferlik kapalı-form bir spektral güncelleme, yinelemeli eğitim olmadan küçük ve hibrit dil modellerinde ayırt edici muhakeme ve yanıt kalibrasyonunu doğrudan artırabilir mi; ayrıca aynı model içinde hibrit Gated DeltaNet katmanları Softmax Dikkat katmanlarına kıyasla nasıl yanıt verir?</i></p>
<p>Önerdiğimiz <b>ASWS</b> yönteminin dört model (<code>Qwen3-0.6B</code>, <code>Qwen3-1.7B</code>, <code>Qwen3.5-2B</code>, <code>Qwen3.5-4B</code>) üzerindeki başlıca katkıları şunlardır:</p>
<ol>
  <li><b>Tek-Seferlik Kapalı-Form Ayırt Edici Cerrahi:</b> ASWS, zorlayıcı yanlış seçenek kontrastif marj duyarlılığını giriş kovaryans beyazlatması ve ilk-<i>k</i> SVD gürültü gidermeyle deterministik tek geçişte birleştirir; yinelemeli eğitim ve optimizer belleği olmadan <code>ARC-Challenge</code> test setinde (<i>N</i> = 1.172) <b>+%4.52 ila +%12.62</b> artış sağlar ve tek bir önbellekli ayrışımdan (&alpha;, <i>k</i>) değerlerinin anında ölçeklenmesine izin verir.</li>
  <li><b>Pozitif OOD Transferi:</b> Yalnızca 250 <code>ARC-Challenge</code> eğitim örneğinden çıkarılan ağırlık cerrahisi, <code>OpenBookQA</code> (<i>N</i> = 500), <code>HellaSwag</code> (<i>N</i> = 300) ve 57 branşlı <code>MMLU</code> (<i>N</i> = 300) üzerinde makro ortalama <b>+%2.16 ila +%5.40</b> pozitif transfer üretir; 2B&ndash;4B ölçeklerinde <code>OpenBookQA</code> ve <code>MMLU</code> kazanımları istatistiksel olarak anlamlıdır (<i>p</i> &le; 7.2&times;10<sup>&minus;4</sup>).</li>
  <li><b>Hibrit Katman Ayrıştırması:</b> 3:1 hibrit <code>Qwen3.5</code> modellerinde [11, 16] yalnızca <code>linear_attn.out_proj</code> katmanlarını düzenlemek 2B'de <b>+%8.00</b> ve 4B'de <b>+%8.50</b> doğrulama artışı sağlarken akıcılığı bozmaz (&Delta;PPL = &minus;0.009); ayrıca <code>Qwen3.5-2B</code> ile eşdeğer boyuttaki <code>Qwen3-1.7B</code> arasındaki ampirik düzenlenebilirlik farkı belgelenmiştir.</li>
  <li><b>Teorik ve Teşhis Ablasyonları:</b> Simetrik ileri-geçişli kovaryansın neden yön körü olduğunu gösteriyor, kovaryans beyazlatmanın adım boyutları boyunca akıcılığı stabilize ettiğini (ham gradyanların 4.41&times;10<sup>8</sup> PPL patlamasına yol açabildiğini), kontrastifsiz SFT cerrahisinin erken <code>&lt;eos&gt;</code> yanlılığıyla CoT'yi bozduğunu (<code>GSM8K</code> %42.5 &rarr; %5.0) gösteriyor ve <code>GSM8K-200</code> üzerinde lineer rejim sınırını (%49.50 = %49.50, %25.7 daha hızlı üretim) karakterize ediyoruz.</li>
</ol>

<h2>2. İlgili Çalışmalar</h2>
<p>Tablo 1, ASWS yöntemini mevcut ağırlık düzenleme ve uyarlama yaklaşımlarıyla konumlandırmaktadır. ROME [6], MEMIT [7] ve AlphaEdit [3] mevcut bilgiyi az bozmak için ikinci mertebeden kovaryans istatistikleri kullanır; ASWS aynı sıfır-uzayı koruma geometrisini alır ancak yerel olgusal hedefler yerine küresel bir kontrastif marj duyarlılık matrisi kullanır. SVD-LLM [15] sıkıştırma öncesi veri beyazlatma uygular, LASER [13] ise MLP katmanlarında rank indirgeme kullanır. Öte yandan Gated DeltaNet [16] gibi hibrit lineer-dikkat mimarileri (<code>Qwen3.5</code>'te 3:1 oranında kullanılmıştır [11]) karesel softmax önbellekleri yerine hızlı-ağırlık ilişkisel durumları taşır. Bildiğimiz kadarıyla ASWS, hibrit modellerin kendi içinde Gated DeltaNet ile Tam Dikkat katmanlarında tek-seferlik spektral ağırlık cerrahisini ayrıştıran ilk çalışmadır.</p>

<div class="table-wrap">
  <div class="table-caption"><b>Tablo 1:</b> ASWS yönteminin literatürdeki ağırlık düzenleme, sıkıştırma, yönlendirme ve uyarlama yöntemleriyle karşılaştırması. Birleştirilmiş (merged) LoRA da eğitim sonrası sıfır çıkarım yükü getirir; ASWS ise yinelemeli optimizasyonu ve optimizer durum belleğini ortadan kaldırır.</div>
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
      <tr><td class="left">ROME / MEMIT / AlphaEdit [3, 6, 7]</td><td>Olgusal hafıza düzenleme</td><td>Kapalı-form</td><td>Evet</td><td>Hayır</td></tr>
      <tr><td class="left">SVD-LLM / LASER [13, 15]</td><td>Sıkıştırma / budama</td><td>Tek-seferlik SVD</td><td>Evet</td><td>Hayır</td></tr>
      <tr><td class="left">CAA / Steering [9]</td><td>Aktivasyon yönlendirme</td><td>İleri geçiş</td><td>Hayır (runtime hook)</td><td>Hayır</td></tr>
      <tr><td class="left">WSP [14]</td><td>Ajan destekli tamir</td><td>Büyük LLM ajan döngüsü</td><td>Evet</td><td>Sınırlı</td></tr>
      <tr><td class="left">LoRA [5]</td><td>Görev uyarlama</td><td>Çok adımlı AdamW</td><td>Adaptör / birleştirme</td><td>Evet</td></tr>
      <tr class="group-sep"><td class="left"><b>ASWS (Bizim Yöntem)</b></td><td><b>Çoktan Seçmeli + OOD</b></td><td><b>Tek geçiş kapalı-form</b></td><td><b>Evet (0 opt. durumu)</b></td><td><b>Evet (incelendi)</b></td></tr>
    </tbody>
  </table>
</div>

<h2>3. Yöntem: ASWS</h2>
<p>Çözücü katman &ell;'deki artık-yola (residual stream) yazan doğrusal projeksiyon matrisi <i>W</i><sub>&ell;</sub> &isin; &#8477;<sup><i>d</i><sub>out</sub> &times; <i>d</i><sub>in</sub></sup> olsun (<code>mlp.down_proj</code>, <code>self_attn.o_proj</code> veya <code>linear_attn.out_proj</code>). Sabit veri sıralaması altında ASWS tamamen deterministiktir ve rastgele tohum (seed) varyansı taşımaz.</p>

<h3>3.1 İleri-Geçişli Kontrastif Kovaryans Neden Yön Körüdür?</h3>
<p>Gradyansız ağırlık düzenlemesi için ilk doğal deneme (CSWS), kontrastif gizli durum farkları &Delta;<i>y</i><sub>&ell;,<i>i</i></sub> = <i>y</i><sub>&ell;,<i>i</i></sub><sup>+</sup> &minus; <i>y</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup> ile giriş farkları &Delta;<i>x</i><sub>&ell;,<i>i</i></sub> = <i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup> &minus; <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup> arasındaki çapraz kovaryansı biriktirmektir.</p>
<div class="prop-box">
  <b>Önerme 1 (Doğrusal Çapraz Kovaryansın Yön Simetrisi).</b> Doğrusal <i>y</i> = <i>W</i><sub>&ell;</sub><i>x</i> projeksiyonu için &Delta;<i>y</i><sub>&ell;,<i>i</i></sub> = <i>W</i><sub>&ell;</sub>&Delta;<i>x</i><sub>&ell;,<i>i</i></sub> olduğundan,
  <div style="text-align:center; margin:4pt 0; font-family:'Cambria Math', Georgia, serif;">
    &Sigma;<sub><i>i</i>=1..<i>N</i></sub> &Delta;<i>y</i><sub>&ell;,<i>i</i></sub> &Delta;<i>x</i><sub>&ell;,<i>i</i></sub><sup>&top;</sup> = <i>W</i><sub>&ell;</sub> &Sigma;<sub><i>i</i>=1..<i>N</i></sub> (<i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup> &minus; <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup>)(<i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup> &minus; <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup>)<sup>&top;</sup>
  </div>
  ifadesi (<i>x</i><sup>+</sup>, <i>y</i><sup>+</sup>) &harr; (<i>x</i><sup>&minus;</sup>, <i>y</i><sup>&minus;</sup>) değişimi altında değişmez kalır. Dolayısıyla doğrusal çapraz kovaryans yalnızca ayrım varyansını ölçekler, ancak hangi şıkkın doğru olduğunu kodlayamaz.
</div>
<p>Deneysel olarak da (Bölüm 6), CSWS altında hem +&alpha; hem &minus;&alpha; aynı +%1.5 salınımı vermiştir; bu durum asimetrik formülasyonumuzu motive etmiştir.</p>

<h3>3.2 Asimetrik Spektral Beyazlatmalı Ağırlık Cerrahisi (ASWS)</h3>
<p>Yinelemeli optimizasyon olmadan <i>N</i> eğitim örneği {{(<i>q<sub>i</sub></i>, <i>c<sub>i</sub></i><sup>+</sup>, {{<i>c<sub>i,j</sub></i><sup>&minus;</sup>}})}} üzerinden tek geçişte simetriyi kırmak için üç adım izlenir:</p>
<p><b>1. Zorlayıcı Yanlış (Hard-Negative) İkili Marj Duyarlılığı.</b> Her <i>q<sub>i</sub></i> sorusu için modelin en yüksek olasılık verdiği yanlış şık <i>c<sub>i</sub></i><sup>&minus;</sup> = argmax<sub><i>c</i> &ne; <i>c<sub>i</sub></i><sup>+</sup></sub> &ell;<sub>&theta;</sub>(<i>c</i> | <i>q<sub>i</sub></i>) seçilir ve tek geçişli ikili marj duyarlılığı hesaplanır:</p>
<div class="eq-row">
  <div class="eq-body"><i>G</i><sub>&ell;</sub> = (1 / <i>N</i>) &Sigma;<sub><i>i</i>=1..<i>N</i></sub> &nabla;<sub><i>W</i><sub>&ell;</sub></sub> log &sigma;( &ell;<sub>&theta;</sub>(<i>c<sub>i</sub></i><sup>+</sup> | <i>q<sub>i</sub></i>) &minus; &ell;<sub>&theta;</sub>(<i>c<sub>i</sub></i><sup>&minus;</sup> | <i>q<sub>i</sub></i>) )</div>
  <div class="eq-num">(1)</div>
</div>
<p>Lojistik marj, zor ve hatalı örneklere daha fazla ağırlık verirken <i>c<sub>i</sub></i><sup>+</sup> ile <i>c<sub>i</sub></i><sup>&minus;</sup> arasındaki ortak format ve token-öncül gradyanlarını birbirinden çıkararak sıfırlar.</p>

<p><b>2. Giriş Kovaryans Beyazlatma (Doğal Gradyan İzdüşümü).</b> Aynı geçiş sırasında <i>W</i><sub>&ell;</sub>'ye giren ortalama (mean-pooled) giriş aktivasyonları <i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup>, <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup> &isin; &#8477;<sup><i>d</i><sub>in</sub></sup> toplanarak ampirik giriş kovaryansı elde edilir; tokenlar üzerinden ortalama almak dizi-düzeyindeki log-olasılık marjı hedefiyle uyumludur ve bellek maliyetini <i>O</i>(<i>d</i><sub>in</sub><sup>2</sup>) düzeyinde tutar:</p>
<div class="eq-row">
  <div class="eq-body"><i>C</i><sub>&ell;</sub> = (1 / 2<i>N</i>) &Sigma;<sub><i>i</i>=1..<i>N</i></sub> ( <i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup>(<i>x</i><sub>&ell;,<i>i</i></sub><sup>+</sup>)<sup>&top;</sup> + <i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup>(<i>x</i><sub>&ell;,<i>i</i></sub><sup>&minus;</sup>)<sup>&top;</sup> ), &nbsp;&nbsp; &lambda;<sub>&ell;</sub> = &rho; &middot; tr(<i>C</i><sub>&ell;</sub>) / <i>d</i><sub>in</sub></div>
  <div class="eq-num">(2)</div>
</div>
<div class="eq-row">
  <div class="eq-body"><i>M</i><sub>&ell;</sub> = <i>G</i><sub>&ell;</sub> (<i>C</i><sub>&ell;</sub> + &lambda;<sub>&ell;</sub><i>I</i>)<sup>&minus;1</sup></div>
  <div class="eq-num">(3)</div>
</div>

<p><b>3. Spektral Gürültü Giderme ve Ölçek-Normalize Kalıcı Güncelleme.</b> Gürültüyü bastırmak için <i>M</i><sub>&ell;</sub> = <i>U</i><sub>&ell;</sub>&Sigma;<sub>&ell;</sub><i>V</i><sub>&ell;</sub><sup>&top;</sup> ayrışımının ilk <i>k</i> tekil bileşeni alınır ve boyutsuz göreli Frobenius adım boyutu &alpha; ile ağırlığa kalıcı olarak işlenir. SVD hesaplandıktan sonra ek geri yayılım gerekmeden farklı (&alpha;, <i>k</i>) kombinasyonları anında denenebilir:</p>
<div class="eq-row">
  <div class="eq-body"><i>M&#771;</i><sub>&ell;</sub><sup>(<i>k</i>)</sup> = <i>U</i><sub>&ell;,:<i>k</i></sub> &Sigma;<sub>&ell;,:<i>k</i></sub> <i>V</i><sub>&ell;,:<i>k</i></sub><sup>&top;</sup>, &nbsp;&nbsp;&nbsp; <i>W</i><sub>&ell;</sub> &larr; <i>W</i><sub>&ell;</sub> + &alpha; &middot; (||<i>W</i><sub>&ell;</sub>||<sub>F</sub> / ||<i>M&#771;</i><sub>&ell;</sub><sup>(<i>k</i>)</sup>||<sub>F</sub>) &middot; <i>M&#771;</i><sub>&ell;</sub><sup>(<i>k</i>)</sup></div>
  <div class="eq-num">(4)</div>
</div>

<h2>4. Deney Düzeni</h2>
<p><b>Modeller ve Donanım.</b> Dört açık ağırlıklı model <code>bfloat16</code> hassasiyetinde değerlendirilmiştir: (i) <code>Qwen3-0.6B</code> (28 katman, saf Transformer) [10] RTX 5060 Laptop GPU (8 GB VRAM) üzerinde; (ii) <code>Qwen3-1.7B</code> (28 katman, saf Transformer) ASUS Ascent GX10 (NVIDIA GB10, 121.6 GB birleşik bellek) üzerinde; (iii) <code>Qwen3.5-2B</code> (24 katman: 18 Gated DeltaNet + 6 Tam Dikkat, 3:1 hibrit) [11] GX10 üzerinde; ve (iv) <code>Qwen3.5-4B</code> (32 katman: 24 Gated DeltaNet + 8 Tam Dikkat, 3:1 hibrit) GX10 üzerinde.</p>
<p><b>Sıfır-Sızıntı Protokolü ve Testler.</b> Tüm ASWS ve taban düzenlemeleri yalnızca <code>ARC-Challenge train</code> setindeki <i>N</i> = 250 örnekten çıkarılmıştır [1]. Hiperparametreler (&alpha;, bileşen grubu) <code>ARC-Challenge validation</code> (<i>N</i> = 200) üzerinde seçilmiştir. Nihai değerlendirme şu setlerde yapılmıştır: (a) hiç görülmemiş tam <code>ARC-Challenge test</code> (<i>N</i> = 1.172); (b) 3 kademeli OOD paketi (<i>N</i> = 1.100): <code>OpenBookQA test</code> (<i>N</i> = 500) [8], <code>HellaSwag val</code> (<i>N</i> = 300) [17] ve 57 branşlı <code>MMLU test</code> (<i>N</i> = 300, branş başına &approx;5 soru) [4]; <code>OOD Ort.</code> bu üç testin ağırlıksız makro ortalamasıdır (<i>N</i> = 300 alt kümelerinin &plusmn;5% sonlu örneklem çözünürlüğü taşıdığı not edilir); (c) 50 soru metni üzerinde akıcılık (<code>Prompt PPL</code>) ve yalnızca test/OOD setlerinde iki yönlü eşleştirilmiş McNemar anlamlılık testleri; (d) aynı 250 örnek üzerinde 1-epoch saf PyTorch LoRA (LoRA rank <i>r</i> = 8, AdamW lr = 10<sup>&minus;4</sup>) kıyası.</p>

<h2>5. Ana Sonuçlar</h2>
<h3>5.1 Saf ve Hibrit Mimarilerde Ölçekleme</h3>
<p>Tablo 2 ve Şekil 1, her model için doğrulama setinde seçilen tek konfigürasyonla elde edilen ana sonuçları özetlemektedir. ASWS tüm ölçeklerde hem <code>ARC-Challenge</code> test doğruluğunu (<b>+%4.52 ila +%12.62</b>, tümü <i>p</i> &lt; 10<sup>&minus;4</sup>) hem de 3 kademeli makro OOD ortalamasını (<b>+%2.16 ila +%5.40</b>) tutarlı şekilde artırmıştır. Dış-alan setlerinde <code>OpenBookQA</code> (2B-<i>k</i>8 <i>p</i> = 4.7&times;10<sup>&minus;4</sup>, 2B-<i>k</i>32 <i>p</i> = 3.2&times;10<sup>&minus;5</sup>, 4B <i>p</i> = 9.6&times;10<sup>&minus;5</sup>) ve <code>MMLU</code> (1.7B <i>p</i> = 0.014, 2B-<i>k</i>8 <i>p</i> = 7.2&times;10<sup>&minus;4</sup>, 4B <i>p</i> = 2.0&times;10<sup>&minus;4</sup>) kazanımları istatistiksel olarak anlamlıyken, <code>HellaSwag</code> değişimleri küçük ve anlamsızdır (<i>p</i> &ge; 0.22).</p>
<p><b>Kovaryans Beyazlatmanın Rolü.</b> Aynı &alpha; adımında beyazlatılmamış <code>Ham Gradyan</code> ile kıyaslama, beyazlatmanın her noktada doğruluk için değil <i>spektral kararlılık ve akıcılık koruması</i> için gerekli olduğunu gösterir. <code>Qwen3.5-2B</code>'de &alpha; = 0.008 için <code>Ham Gradyan</code> (%57.00 ARC-test, %47.29 OOD) ASWS'ten (%52.82 / %46.29) yüksek doğruluk almış ancak PPL'i %76 artırmıştır (11.19 &rarr; 19.70). Adım &alpha; = 0.020'ye çıkarıldığında ise ham gradyan çökmüş (PPL = 4.41&times;10<sup>8</sup>, OOD &minus;%4.36) ve 0.6B, 1.7B, 4B modellerinde PPL'i patlatıp (68.5&ndash;3877.7) OOD performansını düşürmüştür.</p>

<div class="table-wrap">
  <div class="table-caption"><b>Tablo 2:</b> Dört modelde validation'da seçilen tek konfigürasyonla ana ölçekleme ve OOD sonuçları (aksi belirtilmedikçe ASWS için <i>k</i> = 8, LoRA için <i>r</i> = 8). <code>OOD Ort.</code>; OBQA (<i>N</i> = 500), HS (<i>N</i> = 300) ve MMLU (<i>N</i> = 300) ağırlıksız makro ortalamasıdır. &dagger;<code>Qwen3-0.6B</code>'de Ham Gradyan val PPL 370.6'ya çöktüğü için 1172 test koşulmamıştır.</div>
  <table>
    <thead>
      <tr>
        <th class="left">Model (Mimari)</th>
        <th class="left">Yöntem</th>
        <th>ARC-test</th>
        <th>&Delta;ARC</th>
        <th>OBQA</th>
        <th>HS</th>
        <th>MMLU</th>
        <th>OOD Ort.</th>
        <th>PPL &darr;</th>
      </tr>
    </thead>
    <tbody>
      <tr><td class="left" rowspan="3"><code>Qwen3-0.6B</code><br><small>(Saf)</small></td><td class="left">Baseline</td><td>%33.36</td><td>&mdash;</td><td>%34.80</td><td>%41.33</td><td>%32.00</td><td>%36.04</td><td>21.78</td></tr>
      <tr><td class="left">Ham Gradyan (&alpha;=0.005)</td><td>&mdash;&dagger;</td><td>&mdash;</td><td>%28.80</td><td>%40.33</td><td>%28.00</td><td>%32.38</td><td class="bad">370.56</td></tr>
      <tr><td class="left"><b>ASWS (<i>k</i>=8, &alpha;=0.005)</b></td><td class="best">%40.10</td><td class="best">+%6.74</td><td class="best">%38.20</td><td class="best">%42.67</td><td class="best">%36.33</td><td class="best">%39.07</td><td>22.45</td></tr>

      <tr class="group-sep"><td class="left" rowspan="4"><code>Qwen3-1.7B</code><br><small>(Saf)</small></td><td class="left">Baseline</td><td>%41.64</td><td>&mdash;</td><td>%40.60</td><td>%43.33</td><td>%38.33</td><td>%40.75</td><td>17.31</td></tr>
      <tr><td class="left">Ham Gradyan (&alpha;=0.003)</td><td>%28.67</td><td class="bad">&minus;%12.97</td><td>%25.80</td><td>%38.00</td><td>%27.00</td><td>%30.27</td><td class="bad">3877.68</td></tr>
      <tr><td class="left"><b>ASWS (<i>k</i>=8, &alpha;=0.003)</b></td><td class="best">%46.16</td><td class="best">+%4.52</td><td class="best">%41.40</td><td class="best">%43.67</td><td class="best">%43.67</td><td class="best">%42.91</td><td>19.70</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>%51.88</td><td>+%10.24</td><td>%45.00</td><td>%43.33</td><td>%46.33</td><td>%44.89</td><td>15.25</td></tr>

      <tr class="group-sep"><td class="left" rowspan="6"><code>Qwen3.5-2B</code><br><small>(Hibrit 3:1)</small></td><td class="left">Baseline</td><td>%42.24</td><td>&mdash;</td><td>%36.00</td><td>%48.33</td><td>%38.33</td><td>%40.89</td><td>11.19</td></tr>
      <tr><td class="left">Ham Gradyan (&alpha;=0.008)</td><td>%57.00</td><td>+%14.76</td><td>%44.20</td><td>%51.67</td><td>%46.00</td><td>%47.29</td><td>19.70</td></tr>
      <tr><td class="left">Ham Gradyan (&alpha;=0.020)</td><td>%42.58</td><td>+%0.34</td><td>%33.60</td><td>%41.33</td><td>%34.67</td><td>%36.53</td><td class="bad">4.41&times;10<sup>8</sup></td></tr>
      <tr><td class="left"><b>ASWS (<i>k</i>=8, &alpha;=0.008)</b></td><td class="best">%52.82</td><td class="best">+%10.58</td><td class="best">%43.20</td><td class="best">%49.33</td><td class="best">%46.33</td><td class="best">%46.29</td><td class="best">12.15</td></tr>
      <tr><td class="left"><b>ASWS (<i>k</i>=32, &alpha;=0.020)</b></td><td class="best">%54.86</td><td class="best">+%12.62</td><td class="best">%45.20</td><td class="best">%49.33</td><td>%42.33</td><td class="best">%45.62</td><td>16.33</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>%61.35</td><td>+%19.11</td><td>%49.40</td><td>%50.00</td><td>%50.67</td><td>%50.02</td><td>10.99</td></tr>

      <tr class="group-sep"><td class="left" rowspan="4"><code>Qwen3.5-4B</code><br><small>(Hibrit 3:1)</small></td><td class="left">Baseline</td><td>%52.22</td><td>&mdash;</td><td>%41.20</td><td>%57.67</td><td>%43.67</td><td>%47.51</td><td>9.81</td></tr>
      <tr><td class="left">Ham Gradyan (&alpha;=0.005)</td><td>%57.42</td><td>+%5.20</td><td>%46.40</td><td>%52.00</td><td>%42.33</td><td>%46.91</td><td class="bad">68.49</td></tr>
      <tr><td class="left"><b>ASWS (<i>k</i>=8, &alpha;=0.005)</b></td><td class="best">%63.82</td><td class="best">+%11.60</td><td class="best">%48.00</td><td>%56.33</td><td class="best">%53.33</td><td class="best">%52.55</td><td class="best">10.73</td></tr>
      <tr><td class="left">LoRA (<i>r</i>=8, 1-ep)</td><td>%75.68</td><td>+%23.46</td><td>%57.80</td><td>%61.00</td><td>%57.00</td><td>%58.60</td><td>9.84</td></tr>
    </tbody>
  </table>
</div>

<figure>
  <img src="{imgs['fig1_scaling_and_ood']}" alt="Ölçekleme ve OOD Genelleme">
  <figcaption><b>Şekil 1:</b> Saf (<code>Qwen3-0.6B/1.7B</code>) ve 3:1 hibrit (<code>Qwen3.5-2B/4B</code>) modellerde (a) hiç görülmemiş <code>ARC-Challenge</code> test (<i>N</i> = 1.172) ve (b) 3 kademeli makro OOD ortalaması (<i>N</i> = 1.100). ASWS tüm ölçeklerde akıcılığı koruyarak hem alan içi hem OOD doğruluğunu artırırken, Ham 1-Shot Gradyan kararsız davranmakta ve büyük adımda çökmektedir.</figcaption>
</figure>

<h3>5.2 Hibrit Bileşen Ayrıştırması</h3>
<p>Benzer başlangıç başarımına sahip saf Transformer <code>Qwen3-1.7B</code> (%41.64 ARC-test, %38.33 MMLU) ile hibrit <code>Qwen3.5-2B</code> (%42.24 ARC-test, %38.33 MMLU) karşılaştırıldığında <code>Qwen3.5-2B</code>'de 2.3&times; daha büyük tek-seferlik artış (<b>+%10.58</b> vs. +%4.52) ve daha düşük perplexity kayması (+0.96 vs. +2.39 PPL) gözlenmiştir. İki model farklı nesil ve eğitim tariflerinden geldiği için modeller arası bu fark nedensel mimari kanıt değil ampirik bir gözlem olarak değerlendirilmektedir.</p>
<p>Karıştırıcı değişkenler olmadan mimari davranışı ayrıştırmak için Tablo 3 ve Şekil 2, <i>aynı</i> <code>Qwen3.5-2B</code> ve <code>Qwen3.5-4B</code> modelleri içindeki katman gruplarını kıyaslar: (1) <b>Sıfır Bozulmalı DeltaNet Cerrahisi:</b> yalnızca Gated DeltaNet <code>linear_attn.out_proj</code> katmanlarını düzenlemek 2B'de <b>+%8.00</b> (<code>full_attn_all</code> ile eşit) ve 4B'de <b>+%8.50</b> (<code>full_attn_all</code> +%6.00'nın üzerinde) artış verirken perplexity'yi ihmal edilebilir düzeyde korur (&Delta;PPL = &minus;0.009); (2) <b>Yön Asimetrisi:</b> işaretin ters çevrilmesi (&alpha; = &minus;0.005) tüm gruplarda doğruluğu düşürerek (<code>4B</code>'de &minus;%26.00'ya kadar) simetrik CSWS'ye kıyasla yön asimetrisini doğrular.</p>

<div class="table-wrap">
  <div class="table-caption"><b>Tablo 3:</b> 3:1 hibrit <code>Qwen3.5</code> modellerinde model-içi bileşen ablasyonu (keşif amaçlı <code>ARC-val</code>, <i>N</i> = 200). Yalnızca <code>linear_attn.out_proj</code> katmanlarını düzenlemek ihmal edilebilir PPL değişimiyle (&Delta;PPL = &minus;0.009) +%8.00 ila +%8.50 artış verir.</div>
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
      <tr><td class="left"><code>mlp_all</code></td><td>+11.50%</td><td>12.972 (+1.779)</td><td>&minus;%7.50</td><td>+%9.00</td><td>11.156 (+1.350)</td><td>&minus;%21.00</td></tr>
      <tr><td class="left"><code>all_residual</code></td><td>+%10.50</td><td>14.641 (+3.448)</td><td>&minus;%4.00</td><td class="best">+%10.00</td><td>10.729 (+0.923)</td><td class="bad">&minus;%26.00</td></tr>
    </tbody>
  </table>
</div>

<figure>
  <img src="{imgs['fig2_hybrid_deltanet_ablation']}" alt="Hibrit Bileşen Ayrıştırması">
  <figcaption><b>Şekil 2:</b> <code>Qwen3.5-2B</code> ve <code>Qwen3.5-4B</code> üzerinde model-içi hibrit bileşen ayrıştırması. Tüm gruplar güçlü +&alpha; artışları ve &minus;&alpha; yön düşüşleri gösterirken, Gated DeltaNet (<code>linear_attn.out_proj</code>) ihmal edilebilir PPL değişimiyle +%8.0&ndash;%8.5 kazanç sağlamaktadır.</figcaption>
</figure>

<h3>5.3 Akıcılık, Hesaplama Maliyeti ve 1-Epoch LoRA Karşılaştırması</h3>
<p>Şekil 3, doğruluk artışını logaritmik perplexity kayması log<sub>10</sub>(PPL / PPL<sub>base</sub>) ile karşılaştırmaktadır. Tablo 4 ise tüm modeller için kesin hiperparametreleri ve çalışma sürelerini 1-epoch ikili LoRA (250 <code>ARC-train</code> örneği üzerinde 62 AdamW adımı) ile yan yana sunmaktadır:</p>
<ul>
  <li><b>Doğruluk ve Akıcılık Dengesi:</b> Birleştirilmiş (merged) LoRA da çıkarım anında sıfır ek parametre getirir ve 1.7B, 2B, 4B modellerinde daha yüksek doğruluk ile daha düşük PPL elde eder (4B'de %75.68 vs. %63.82). Tek-seferlik ASWS ise AdamW optimizer durum belleği olmadan LoRA kazanımının yaklaşık yarısı ila üçte ikisini tek kapalı-form adımda yakalar.</li>
  <li><b>Bellek ve Süre:</b> 8 GB dizüstü GPU'sunda (<code>Qwen3-0.6B</code>) ASWS <b>139.1s</b> sürede tamamlanarak LoRA'dan (404.0s) <b>2.9&times; daha hızlı</b> çalışmış ve eşleştirilmiş 500 soruluk runner OOD alt kümesinde LoRA'yı geçmiştir (%39.78 vs. %38.55; <code>MMLU</code> <i>p</i> = 0.0414, Tablo 2'deki tam <i>N</i> = 1.100 OOD değerlendirmesinden ayrıdır). 121 GB GX10 üzerinde ise optimize edilmemiş referans kodumuz tüm aday gruplar için tam <code>float32</code> yoğun SVD hesapladığından (317.6s&ndash;859.6s) tek gruplu <code>bfloat16</code> LoRA'dan (45.6s&ndash;113.2s) uzun sürmüştür; yalnızca seçilen grup üzerinde rastgeleleştirilmiş düşük-rank SVD (<code>torch.svd_lowrank</code>) kullanmak bu süreyi büyük ölçüde düşürecektir.</li>
</ul>

<div class="table-wrap">
  <div class="table-caption"><b>Tablo 4:</b> Tekrarlanabilirlik için kesin hiperparametreler, donanım ve çalışma süresi kıyası (tüm ASWS koşuları &rho; = 0.2, <i>N</i><sub>train</sub> = 250 ile deterministiktir). LoRA aynı hedef grupta 1 epoch AdamW (<i>r</i> = 8, lr = 10<sup>&minus;4</sup>) eğitilir.</div>
  <table>
    <thead>
      <tr>
        <th class="left">Model</th>
        <th class="left">Donanım</th>
        <th class="left">Hedef Grup</th>
        <th>ASWS (<i>k</i>, &alpha;)</th>
        <th>ASWS Süre (Top. + SVD)</th>
        <th>LoRA Süre</th>
        <th>LoRA Param.</th>
      </tr>
    </thead>
    <tbody>
      <tr><td class="left"><code>Qwen3-0.6B</code></td><td class="left">RTX 5060 (8 GB)</td><td class="left"><code>mlp_all</code></td><td>(8, 0.005)</td><td class="best">139.1s (124.8 + 14.4)</td><td>404.0s</td><td>0.92M</td></tr>
      <tr><td class="left"><code>Qwen3-1.7B</code></td><td class="left">GX10 (121 GB)</td><td class="left"><code>all_residual</code></td><td>(8, 0.003)</td><td>343.7s (232.8 + 110.9)</td><td>45.6s</td><td>2.75M</td></tr>
      <tr><td class="left"><code>Qwen3.5-2B</code></td><td class="left">GX10 (121 GB)</td><td class="left"><code>mlp_linear_attn</code></td><td>(8, 0.008)</td><td>317.6s (223.6 + 94.0)</td><td>58.2s</td><td>1.18M</td></tr>
      <tr><td class="left"><code>Qwen3.5-2B</code></td><td class="left">GX10 (121 GB)</td><td class="left"><code>mlp_all</code></td><td>(32, 0.020)</td><td>271.6s (195.3 + 76.3)</td><td>&mdash;</td><td>&mdash;</td></tr>
      <tr><td class="left"><code>Qwen3.5-4B</code></td><td class="left">GX10 (121 GB)</td><td class="left"><code>all_residual</code></td><td>(8, 0.005)</td><td>859.6s (554.6 + 305.0)</td><td>113.2s</td><td>4.72M</td></tr>
    </tbody>
  </table>
</div>

<figure class="narrow">
  <img src="{imgs['fig3_fluency_pareto']}" alt="Doğruluk vs Akıcılık Pareto">
  <figcaption><b>Şekil 3:</b> Dört modelde doğruluk artışı vs. akıcılık kayması. ASWS güvenli akıcılık bölgesinde (PPL &le; 1.8&times; taban) kalırken Ham 1-Shot Gradyan büyük adım boyutlarında felaket düzeyinde perplexity patlamalarına yol açmaktadır.</figcaption>
</figure>

<h2>6. Teşhis Ablasyonları ve Rejim Sınırı</h2>
<p>Şekil 4, <code>Qwen3-0.6B</code> üzerindeki kontrollü ablasyonlarımızı özetlemektedir:</p>
<ol>
  <li><b>Simetrik CSWS vs. ASWS:</b> İleri-geçişli doğrusal çapraz kovaryans <code>ARC-val</code>'da hem +&alpha; hem &minus;&alpha; için +%1.5 vererek Önerme 1'i doğrulamıştır.</li>
  <li><b>Açık Uçlu CoT'de Kontrastif vs. Kontrastifsiz SFT:</b> Yalnızca pozitif <code>GSM8K</code> [2] çözümleriyle (negatif kontrast olmadan) tek-seferlik cerrahi uygulamak <code>GSM8K</code> (<i>N</i> = 40) skorunu <b>%42.50'den %5.00'e</b> çökertmiş, baskın tekil vektör anında <code>&lt;eos&gt;</code> ürettiği için üretim süresi 205.8s'den 16.6s'ye düşmüştür. Ham gradyan ise tekrar döngüleriyle skoru <b>%0.00</b>'a düşürmüştür.</li>
  <li><b>On-Policy Kontrastif <code>GSM8K-200</code> Rejim Sınırı:</b> 100 <code>GSM8K</code> eğitim probleminden modelin kendi yaptığı 56 hata çifti (<i>y</i><sup>+</sup>, <i>y</i><sup>&minus;</sup>) toplanıp <code>&lt;eos&gt;</code> çıkarıldığında erken durma tamamen ortadan kalkar ve 200 görülmemiş test probleminde tam doğruluk korunur (<b>%49.50</b> Baseline vs. <b>%49.50</b> ASWS; McNemar: 29 düzeldi, 29 bozuldu, <i>p</i> = 1.0), üretim süresi ise <b>%25.7</b> kısalır (1124.2s &rarr; 835.2s). Bu durum net bir ampirik rejim sınırı çizer: tek-seferlik lineer cerrahi ayırt edici çoktan seçmeli karar sınırlarını kalibre etmede (<code>ARC</code>, <code>OpenBookQA</code>, <code>MMLU</code>) çok etkilidir; ancak 150+ tokenlik doğrusal-olmayan matematik zincirleri çok adımlı yinelemeli güncellemeler veya RL gerektirir.</li>
</ol>

<figure>
  <img src="{imgs['fig4_diagnostic_ablations']}" alt="Teşhis Ablasyonları ve Rejim Sınırı">
  <figcaption><b>Şekil 4:</b> (a) <code>Qwen3-0.6B</code> üzerinde çift taraflı kontrast ve kovaryans beyazlatmanın kararlılık için neden gerekli olduğunu gösteren ablasyonlar. (b) Ayırt edici/OOD görevleri (&alpha; = 0.005) ile 200 soruluk otoregresif <code>GSM8K</code> CoT arasındaki ampirik rejim sınırı.</figcaption>
</figure>

<h2>7. Kısıtlar ve Gelecek Çalışmalar</h2>
<p>İlk olarak, ana kazanımlarımız çoktan seçmeli testlerde uzunluk-normalize log-olasılık skorlamasıyla ölçülmüştür; ASWS'yi bağlamsal kalibrasyon (contextual calibration), az-örnekli istemleme, CAA [9], LASER [13] ve aynı normda rastgele rank-<i>k</i> kontrol yönleriyle doğrudan kıyaslamak önemli bir sonraki adımdır. İkinci olarak, tek-seferlik ASWS doğrusal bir rank-<i>k</i> düzeltmesidir ve <code>GSM8K-200</code>'de sıfır net kazanç sınırına çarpar; bu da 3&ndash;5 küçük adımlı <i>yinelemeli ASWS</i> yaklaşımını motive etmektedir. Üçüncü olarak, deneylerimiz <code>Qwen3</code> ve <code>Qwen3.5</code> ailelerine odaklanmıştır; kodumuzun desteklediği <code>Llama-3.2</code> ve <code>Gemma-3</code> modellerinde çapraz aile doğrulaması genelliği güçlendirecektir. Son olarak, tam <code>float32</code> SVD yerine rastgeleleştirilmiş düşük-rank SVD (<code>torch.svd_lowrank</code>) kullanmak 2B&ndash;4B+ modellerde çalışma süresini önemli ölçüde hızlandıracaktır.</p>

<h2>8. Sonuç</h2>
<p>Bu çalışmada zorlayıcı yanlış seçenek duyarlılığını, giriş kovaryans beyazlatmasını ve ilk-<i>k</i> SVD gürültü gidermeyi birleştiren deterministik tek-seferlik ağırlık cerrahisi yöntemi <b>ASWS</b>'yi sunduk. 0.6B&ndash;4B arası saf ve 3:1 hibrit modellerde ASWS, eğitim döngüsü veya optimizer durum belleği olmadan <code>ARC-Challenge</code> test setinde +%4.52 ila +%12.62 ve makro OOD testlerinde +%2.16 ila +%5.40 artış sağlarken; hibrit mimarilerdeki Gated DeltaNet katmanlarının ihmal edilebilir perplexity değişimiyle +%8.0&ndash;%8.5 oranında düzenlenebileceğini ortaya koymuştur.</p>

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

    for pdf in (en_pdf, tr_pdf):
        pages = count_pdf_pages(pdf)
        kb = round(pdf.stat().st_size / 1024.0, 1)
        print(f"Verified PDF: {pdf.name} | {pages} pages | {kb} KB")


if __name__ == "__main__":
    main()
