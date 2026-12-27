# Serving Patram 1.5-7B on Kaggle (2x T4) for PackTrust

This is how the reported results were produced. Judges do **not** need a GPU: `python evaluate.py`
replays the saved raw Patram outputs in `results/patram_cache.json`.

**Why Transformers and not vLLM.** Stock vLLM fails on this model
(`'Patram15Processor' object has no attribute '_get_num_multimodal_tokens'`). The model repo's
vLLM patch needs Docker, which Kaggle does not allow. So `serve_patram.py` loads the model with
Transformers 4.57.x (fp16, `device_map="auto"` across both T4s) and exposes one OpenAI-style
endpoint, `POST /v1/chat/completions`, which is all `packtrust/backends.py` uses.

## Steps
1. Accept the licence at https://huggingface.co/bharatgenai/Patram1.5-7B (gated model).
2. Create a Hugging Face **Read** token. Store it in Kaggle -> Add-ons -> Secrets as `HF_TOKEN`.
   Never commit it.
3. New Kaggle notebook: Accelerator **GPU T4 x2**, Internet **ON**.
4. Upload this repo as a Kaggle dataset. Paste `serve_patram.py` into one cell and append the
   evaluation lines shown at its end (point `cwd` at the copied repo).
5. **Save Version -> Save & Run All (Commit).** Interactive sessions reset and lose the server;
   a committed run does not.
6. Download `results/patram_cache.json` and the other `results/` files from the run output, and
   commit them.

Notes: `transformers` must be `>=4.57,<5` (newer versions fail with
`Unexpected keyword argument image_use_col_tokens`). Evaluate on localhost inside Kaggle, because
Cloudflare quick tunnels time out at ~100 s (502 errors).

Never commit the HF token or any tunnel URL.
