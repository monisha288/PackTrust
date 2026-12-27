# PackTrust: a Zero-Silent-Error Trust & Verification Layer on Patram 1.5
Patram Innovision Hackathon (BharatGen), Track 3: Zero silent errors

## 1. Problem
Indian consumer packaging carries legally and commercially important facts: MRP, net quantity, manufacturing and expiry dates, batch, manufacturer, consumer-care details, country of origin and a barcode. A vision-language model can read these, but the dangerous failure is not "I could not read it". It is a confident wrong answer that looks right: a dropped digit in a barcode, a wrong batch code, a date from the wrong line. Nobody checks an answer that looks right, so the error passes silently into a record, a listing or a compliance decision.

Our target is therefore not just accuracy. It is **zero silent errors**: every field is either correct or explicitly sent to a human. Impact: a reviewer only has to look at scans the system could not confirm, instead of checking every scan, and the system never presents a guess as a fact.

## 2. Approach
PackTrust sits on top of **Patram 1.5-7B**. Patram reads the image directly; there is no separate OCR step. Four stages:

1. **Direct read.** Patram returns a JSON of 22 fields, with `ABSTAIN_UNREADABLE` for printed-but-unreadable text and `NOT_PRESENT` for absent text. Patram's own ability to abstain is the first safety layer.
2. **Abstention gate.** A value is kept only if an independent transcription of the key lines of the same image supports it. In strict mode, each critical field is re-read by a targeted question: a different answer forces review; a re-read that abstains is treated as neutral.
3. **Deterministic checks (pure Python).** Format checks, Mfg <= Expiry, relative best-before ("24 months from the date of Mfg") accepted only if the number appears in the transcript, barcode digits-only with EAN-13 / UPC-A / EAN-8 check digits, unit price vs MRP, and front-vs-back agreement for multi-side scans.
4. **Human-in-the-loop.** A scan is "Verified: No Human Inspection Required" only if every mandatory field is accepted. Anything else is "Human Review Required", with the reasons shown.

Document Q&A follows one rule: no supporting quote found in the page text, no answer. The Streamlit app was not redesigned; only the vision backend was swapped to Patram.

## 3. Results
Setup: Patram1.5-7B, fp16, 2x T4 on Kaggle, Transformers 4.57.6, greedy decoding, strict mode. Dataset: 30 cases (25 real packaging photos and 5 degraded copies: low light, glare, blur), 127 scored fields, 24 truly absent or unreadable. Reproduce with one command, `python evaluate.py`, which replays the saved raw Patram outputs offline.

| Metric | Unverified baseline | PackTrust |
|---|---|---|
| Silent errors | 18 | **0** |
| Silent error rate | 19.35% | **0.00%** (95% upper bound 7.27%) |
| Catch rate on absent/unreadable fields | 91.67% | **100%** |
| Fields auto-accepted | 93 | 49 (38.58%) |
| Correct and trusted / all fields | 59.06% | 38.58% |

The baseline trusts Patram's first read blindly. Case-level silent error rate is 0 of 30. The cost of safety is coverage: PackTrust trusts 38.58% of fields, and 1 of 30 whole scans is fully verified; the rest go to a human.

## 4. Honest failures
* **First full run had 4 silent errors.** Two were a barcode with a dropped leading digit (`901725008888`) and a barcode with a letter and a wrong digit (`B906127100754`). Two were our own labelling mistake: a Good Day batch is printed `A27316 10:45` and we had typed it differently. We added digits-only and check-digit rules and corrected the label.
* **Development set.** Those fixes were made after seeing the failures, on the same 30 cases. The final numbers are therefore development-set numbers, not a blind test.
* **Zero is not proven.** 30 cases cannot prove 0% silent errors; the upper bound is 7.27%.
* **Rotated text** (the Horlicks photos) was mostly missed. Blurry photos were correctly abstained rather than guessed.
* **Over-cautious early versions.** Early runs had 0% coverage: the transcript was truncated before the price/date block, and one-field re-reads made Patram abstain on values it had read correctly. We fixed the transcript prompt and softened the re-read wording.
* **Dataset limits.** Labels were typed by one person, some photos come from the web, and the scored set has no multi-side pairs and no document-QA cases.
* **Serving.** Stock vLLM does not support `patram15`; we serve with Transformers behind a small OpenAI-style endpoint.

## 5. Next steps
1. Evaluate on a fresh, unseen set labelled by two people, and report the silent error rate without further tuning.
2. Auto-rotate photos before reading, to recover rotated text and raise coverage.
3. Score multi-side (front/back) sets and document-QA pages, which the pipeline supports but this run did not measure.
4. Calibrate strictness per field, so low-risk fields can be auto-accepted without raising silent errors.
5. Prior work disclosure: the Streamlit app shell, database and rule screens existed before the hackathon. New here: the Patram integration, the verification layer, the evaluation harness, the dataset and the tests.

Code and results: https://github.com/monisha288/PackTrust
