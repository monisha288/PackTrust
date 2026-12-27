# PackTrust: a Zero-Silent-Error Trust & Verification Layer on Patram 1.5

**Patram Innovision Hackathon (BharatGen), Track 3: Zero silent errors.**
Question: *how do you make Patram's answers accurate enough to trust without checking each one?*

PackTrust sits on top of **Patram 1.5-7B** for high-stakes Indian consumer packaging and compliance documents
(MRP, net quantity, dates, batch, manufacturer, barcode). Its rule: **a wrong answer that looks right is the
worst outcome, so the system must either be right or say "a human must look".**

> **Note:** The Streamlit UI depends on the rest of our LegalMetrix app, which is not included here. It is shown in the
> demo video. The evaluation (`python evaluate.py`) runs without it.

## How it works (four stages)
1. **Direct visual read.** Patram 1.5 reads the image itself. There is no separate OCR step. Works on single
   photos and multi-side sets.
2. **Abstention gate.** The prompt forces `ABSTAIN_UNREADABLE` for printed-but-unreadable text and
   `NOT_PRESENT` for absent text. A value is kept only if an independent transcription of the same image
   confirms it (and, in strict mode, a second targeted re-read agrees or abstains).
3. **Deterministic checks.** Pure Python: MRP/quantity/date formats, Mfg <= Expiry, relative best-before,
   barcode digits-only with EAN-13 / UPC-A / EAN-8 check digits, unit price vs MRP, front-vs-back agreement.
4. **Human-in-the-loop.** Only a scan where every mandatory field passes is shown as
   *"Verified: No Human Inspection Required"*. Anything else is *"Human Review Required"* with the reasons.

Document Q&A has one rule: no supporting quote found in the page text, no answer.

## Reproduce the results (one command, no GPU)
```
pip install -r requirements-eval.txt
python evaluate.py
```
This replays the real Patram 1.5 outputs saved in `results/patram_cache.json` and writes
`results/metrics.json`, `results/per_case.csv`, `results/RESULTS.md`.
To regenerate the cache from live Patram, see `kaggle/serve_patram.md`, then `python evaluate.py --backend patram`.
(`--backend mock` is a pipeline smoke test only; its output is labelled INVALID.)

## Results (measured)
Setup: Patram1.5-7B, fp16, 2x T4 (Kaggle), Transformers 4.57.6, greedy decoding, strict mode.
30 cases (25 real photos + 5 degraded copies), 127 scored fields, 24 of them truly absent/unreadable.

| Metric | Unverified baseline | PackTrust |
|---|---|---|
| Silent errors (accepted and wrong) | 18 | **0** |
| Silent error rate (of accepted fields) | 19.35% | **0.00%** (95% upper bound 7.27%) |
| Catch rate on absent/unreadable fields | 91.67% | **100%** |
| Fields auto-accepted (coverage) | 93 | 49 (38.58%) |
| Correct and trusted / all fields | 59.06% | 38.58% |

Case-level silent error rate: 0 of 30. Baseline = trusting Patram's first read blindly.

## Metrics
* **Silent error rate:** accepted fields whose value is wrong (or accepted although absent), over accepted fields, with a Wilson 95% upper bound.
* **Catch rate:** of absent/unreadable fields, the share that were NOT accepted.
* **Field accuracy:** Patram + verification vs the same Patram read trusted blindly.

## Honest limits
* **Only 1 of 30 whole scans is fully auto-verified.** The gate is deliberately strict; coverage is 38.58% of fields.
* **Development set, not a blind test.** After the first full run showed 4 silent errors, we fixed barcode rules
  (digits-only, check digits) and corrected one of our own labelling mistakes (a batch code). The reported numbers
  are after those fixes, on the same 30 cases. A fresh unseen set is the next step.
* 30 cases cannot prove 0% silent errors; that is why the Wilson upper bound (7.27%) is reported.
* Rotated text (the Horlicks photos) was mostly missed; blurry photos were correctly abstained.
* Labels were typed by one person; some photos come from the web. No multi-side pairs or document-QA cases are in the scored set.

## Run the app (demo)
Replay mode (no GPU, uses the saved outputs):
```
$env:VISION_BACKEND="patram"
$env:PATRAM_CACHE="results/patram_cache.json"
streamlit run app.py
```
Live mode: set `PATRAM_BASE_URL` to your Patram server (`kaggle/serve_patram.md`).
Without `VISION_BACKEND=patram` the app behaves as before.

**Serving note:** stock vLLM does not know the `patram15` architecture (the model repo ships a Docker-based vLLM
patch), so on Kaggle we serve the model with Transformers 4.57.x behind a small OpenAI-compatible endpoint
(`kaggle/serve_patram.py`).

## Security
No API keys, tokens, credentials or databases are committed. The Hugging Face token lives only in Kaggle Secrets.

## Prior work disclosure
The Streamlit app shell, database and rule screens existed before the hackathon. New for this submission: the
Patram integration, the `packtrust/` verification layer, the evaluation harness, the dataset and the tests.
