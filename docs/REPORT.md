# PackTrust: Zero Silent Errors on Patram 1.5 (2-page report)

## 1. Problem
Indian packaged goods must declare MRP, quantity, dates, batch, manufacturer and consumer-care details. Reading
them with a vision model is easy to demo and hard to trust: the dangerous failure is a *confident wrong value*
(a silent error). Track 3 asks how to trust Patram without checking each answer. We target packaging and
compliance documents, where a wrong digit has legal or safety cost and the people who need it (shoppers,
small-shop owners, inspectors) cannot re-read every pack.

## 2. Approach
Patram 1.5 reads images directly. Four stages: (1) read with prompts that force `ABSTAIN_UNREADABLE` /
`NOT_PRESENT`; (2) keep a value only if an independent verbatim transcription confirms it, and in strict mode a
second targeted re-read agrees; (3) deterministic rules: formats, Mfg <= Expiry, EAN-13 checksum, MRP vs unit
price, cross-side agreement; (4) auto-trust only if every mandatory field passes, otherwise Human Review with
reasons. Document answers need a quote that exists in the page text.

## 3. Results
Setup: 30 hand-labelled cases (clean, glare, blur, low light, missing/tampered field, multi-side, document Q&A),
Patram1.5-7B on Kaggle 2xT4, temperature 0, outputs cached for offline reproduction.

| Metric | Baseline (trust first read) | PackTrust |
|---|---|---|
| Silent errors | **[fill]** | **[fill]** |
| Silent error rate (95% upper bound) | **[fill]** | **[fill]** |
| Catch rate on corrupted fields | **[fill]** | **[fill]** |
| Fields auto-accepted | **[fill]** | **[fill]** |

Copy these from `results/RESULTS.md`. The price of safety is coverage: more scans go to a human. Report it.

## 4. Honest failures
**[Fill from per_case.csv.]** List each case where a silent error occurred or where the gate rejected a correct
read, and the cause. Known risks: a wrong value that appears identically in both reads and the transcription;
curved or glossy packs; date formats the parser does not know. With only 30 cases, "0 silent errors" bounds the
true rate near 10% (95%), not zero.

## 5. Next steps
Larger labelled set; calibrated confidence from multiple sampled reads; more date and unit formats; regional
language labels; measure human-review workload; deploy the gate as a service.
