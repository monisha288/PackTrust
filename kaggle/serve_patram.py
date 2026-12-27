"""Serve Patram 1.5-7B behind a minimal OpenAI-compatible endpoint (Kaggle, 2x T4).

Why not vLLM: stock vLLM does not support the `patram15` architecture, so we use
Transformers 4.57.x + FastAPI. packtrust/backends.py needs only POST /v1/chat/completions.

Run as ONE Kaggle notebook cell (Accelerator: GPU T4 x2, Internet ON,
Kaggle Secret `HF_TOKEN` = a Hugging Face *read* token with access to the gated model).
Paste the whole file into a cell, then Save Version -> "Save & Run All (Commit)".

NOTE: this file documents the serving approach used for the reported run. If you adapt it,
re-run `python evaluate.py --backend patram` to regenerate results/patram_cache.json.
"""
import base64, io, os, subprocess, sys, threading, time

subprocess.run([sys.executable, "-m", "pip", "-q", "install",
                "transformers>=4.57,<5", "accelerate", "fastapi", "uvicorn", "pillow"], check=True)

import torch, uvicorn
from fastapi import FastAPI
from huggingface_hub import snapshot_download
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor

MODEL_ID = "bharatgenai/Patram1.5-7B"
LOCAL = "/tmp/Patram1.5-7B"          # /tmp, not /kaggle/working: avoids a 16 GB output

try:
    from kaggle_secrets import UserSecretsClient
    os.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")
except Exception:
    pass                              # outside Kaggle: use your own HF_TOKEN env var

snapshot_download(MODEL_ID, local_dir=LOCAL, token=os.environ.get("HF_TOKEN"))
processor = AutoProcessor.from_pretrained(LOCAL, trust_remote_code=True)
model = AutoModelForImageTextToText.from_pretrained(
    LOCAL, torch_dtype=torch.float16,          # T4 has no bf16
    device_map="auto", trust_remote_code=True).eval()
print("MODEL LOADED")

app = FastAPI()


@app.get("/v1/models")
def models():
    return {"data": [{"id": MODEL_ID, "object": "model"}]}


@app.post("/v1/chat/completions")
def chat(req: dict):
    images, text = [], ""
    for part in req["messages"][-1]["content"]:
        if part["type"] == "image_url":
            b64 = part["image_url"]["url"].split(",", 1)[1]
            images.append(Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB"))
        elif part["type"] == "text":
            text += part["text"]
    content = [{"type": "image"} for _ in images] + [{"type": "text", "text": text}]
    prompt = processor.tokenizer.apply_chat_template(
        [{"role": "user", "content": content}], tokenize=False, add_generation_prompt=True)
    inputs = processor(text=prompt, images=images, return_tensors="pt").to(model.device)
    with torch.no_grad():
        out = model.generate(**inputs, do_sample=False,
                             max_new_tokens=int(req.get("max_tokens", 1500)))
    new_tokens = out[:, inputs["input_ids"].shape[1]:]
    answer = processor.tokenizer.batch_decode(new_tokens, skip_special_tokens=True)[0]
    return {"choices": [{"message": {"role": "assistant", "content": answer}}]}


threading.Thread(target=lambda: uvicorn.run(app, host="0.0.0.0", port=8000, log_level="warning"),
                 daemon=True).start()
time.sleep(5)

# Evaluate inside Kaggle (localhost): quick tunnels time out at ~100 s and give 502 errors.
# Put the repo (this project) in a Kaggle dataset, then:
#   os.environ["PATRAM_BASE_URL"] = "http://localhost:8000/v1"
#   subprocess.run([sys.executable, "evaluate.py", "--backend", "patram"], cwd="/kaggle/working/PackTrust")
