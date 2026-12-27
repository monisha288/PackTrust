# What to do, in order
1. Copy `packtrust/`, `patram_adapter.py` and `app_patch/app.py` (as app.py) into your LegalMetrix project.
2. The 30-case dataset is ALREADY built (`test_dataset/cases.jsonl`, from your photos).
3. Start Patram on Kaggle (`kaggle/serve_patram.md`).
4. In this PackTrust folder: `python evaluate.py --backend patram` -> real metrics in `results/`.
5. Fill README and docs/REPORT.md from `results/RESULTS.md`. Record the video. Push to GitHub (never commit .env or google_credentials.json).
