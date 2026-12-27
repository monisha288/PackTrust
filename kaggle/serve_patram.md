# Serving Patram 1.5 on Kaggle (2x T4) for PackTrust

**Status: UNTESTED by the author of this kit.** The Hugging Face model card could not be reached from
the build environment, so confirm loading details at https://huggingface.co/bharatgenai/Patram1.5-7B.

1. Kaggle notebook -> Settings: Accelerator "GPU T4 x2", Internet ON.
2. Accept the model licence on Hugging Face (the repo is gated). Create a read token and store it in
   Kaggle -> Add-ons -> Secrets as `HF_TOKEN`.
3. Cell 1:
```python
!pip -q install vllm
import os
from kaggle_secrets import UserSecretsClient
os.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")
```
4. Cell 2 (server in background; T4 has no bf16, so fp16):
```python
import subprocess
srv = subprocess.Popen(["vllm","serve","bharatgenai/Patram1.5-7B","--trust-remote-code",
    "--dtype","half","--tensor-parallel-size","2","--max-model-len","8192",
    "--limit-mm-per-prompt","image=2","--port","8000"])
```
   Wait until `curl localhost:8000/v1/models` answers. If vLLM does not support the model class, use a small
   FastAPI wrapper around `transformers` (`AutoModelForImageTextToText`, `trust_remote_code=True`, fp16,
   `device_map="auto"`) exposing `POST /v1/chat/completions` in the OpenAI format. `packtrust/backends.py`
   needs only that one endpoint.
5. Cell 3 (public URL):
```python
!wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O cf && chmod +x cf
subprocess.Popen(["./cf","tunnel","--url","http://localhost:8000"])
```
   Copy the `https://....trycloudflare.com` URL from the output.
6. On your laptop (Windows):
```
set VISION_BACKEND=patram
set PATRAM_BASE_URL=https://<url>.trycloudflare.com/v1
python evaluate.py --backend patram
```
   This runs all cases and writes `results/patram_cache.json`.
7. Commit `results/`. Judges then run plain `python evaluate.py` offline.

Never commit the tunnel URL or HF token.
