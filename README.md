# PackTrust: a Zero-Silent-Error Trust & Verification Layer on Patram 1.5

**Patram Innovision Hackathon (BharatGen), Track 3.**
Question: *how do you make Patram's answers accurate enough to trust without checking each one?*

PackTrust sits on top of **Patram 1.5-7B** for high-stakes Indian consumer packaging and compliance documents
(MRP, net quantity, dates, batch, manufacturer, barcode). Its rule: **a wrong answer that looks right is the
worst outcome, so the system must either be right or say "a human must look".**

## How it works (four stages)
1. **Direct visual read.** Patram 1.5 reads the image itself. There is no separate OCR step. Works on single
   photos, 360-degree multi-side sets and document pages.
2. **Abstention gate.** The prompt forces `ABSTAIN_UNREADABLE` for printed-but-unreadable text and
   `NOT_PRESENT` for absent text. A value is only kept if it is confirmed by an independent verbatim
   transcription of the same image (and, in strict mode, by a second targeted re-read).
3. **Deterministic checks.** Pure Python: MRP/quantity/date formats, Mfg <= Expiry, EAN-13 checksum,
   MRP vs unit price, front-vs-back agreement.
4. **Human-in-the-loop.** Only a scan where every mandatory field passes is shown as
   *"Verified: No Human Inspection Required"*. Anything else is *"Human Review Required"* with the reasons.
   Consumer Mode and the AI voice use the same gate.

Document Q&A has one rule: no supporting quote found in the page, no answer.

## Reproduce the results (one command, no GPU)
```
pip install -r requirements-eval.txt
python evaluate.py
```
This replays the Patram 1.5 outputs saved in `results/patram_cache.json` and writes
`results/metrics.json`, `results/per_case.csv`, `results/RESULTS.md`.
To regenerate the cache from live Patram: see `kaggle/serve_patram.md`, then `python evaluate.py --backend patram`.
(`--backend mock` is a pipeline smoke test only; its output is labelled INVALID.)

## Metrics
- **Silent Error Rate**: accepted fields whose value is wrong, over accepted fields (target 0), with a Wilson 95% upper bound.
- **Catch rate**: of corrupted/absent fields, the share that were NOT accepted.
- **Field accuracy**: Patram + verification vs the same Patram read trusted blindly (baseline).

## Results
> Fill from `results/RESULTS.md` after your real run. Do not publish numbers you did not measure.

## Run the app
```
set VISION_BACKEND=patram
set PATRAM_BASE_URL=https://<your-kaggle-tunnel>/v1
streamlit run app.py
```
Without `VISION_BACKEND=patram` the app behaves as before.

## Honest limits
- 30 cases cannot prove 0% silent errors; that is why the Wilson upper bound is reported.
- Patram is a document model; glossy curved packaging is harder. Failures are listed in the report.
- The Kaggle tunnel is temporary; evaluation is reproducible offline through the cache.

## Prior work disclosure
The Streamlit app shell, database and rule screens existed before the hackathon. New for this submission:
the Patram integration, `packtrust/` verification layer, evaluation harness, dataset and tests.
