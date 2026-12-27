"""Model backends. Only OpenAICompatBackend talks to real Patram 1.5."""

import base64
import hashlib
import json
import os


class CacheMiss(RuntimeError):
    pass


def _key(images, prompt):
    h = hashlib.sha256()
    for img in images:
        h.update(hashlib.sha256(img).digest())
    h.update(prompt.encode("utf-8"))
    return h.hexdigest()


class OpenAICompatBackend:
    """Patram 1.5 served by vLLM/SGLang (e.g. on Kaggle, behind a tunnel)."""

    name = "patram"

    def __init__(self, base_url=None, model=None, api_key=None, timeout=180):
        self.base_url = (base_url or os.getenv("PATRAM_BASE_URL", "")).rstrip("/")
        self.model = model or os.getenv("PATRAM_MODEL", "bharatgenai/Patram1.5-7B")
        self.api_key = api_key or os.getenv("PATRAM_API_KEY", "EMPTY")
        self.timeout = timeout
        if not self.base_url:
            raise ValueError("Set PATRAM_BASE_URL (your Kaggle tunnel URL ending in /v1)")

    def generate(self, images, prompt, max_tokens=1500):
        import requests

        content = [
            {"type": "image_url", "image_url": {
                "url": "data:image/jpeg;base64," + base64.b64encode(i).decode()}}
            for i in images
        ]
        content.append({"type": "text", "text": prompt})
        resp = requests.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={"model": self.model, "temperature": 0, "max_tokens": max_tokens,
                  "messages": [{"role": "user", "content": content}]},
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]


class CacheBackend:
    """Replays saved Patram outputs so `python evaluate.py` runs without a GPU.

    If `inner` is given, misses are sent to it and recorded (that is how the
    cache is created, once, on a machine that can reach Patram)."""

    name = "cache"

    def __init__(self, path, inner=None):
        self.path, self.inner = path, inner
        self.data = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self.data = json.load(f)

    def generate(self, images, prompt, **kw):
        k = _key(images, prompt)
        if k in self.data:
            return self.data[k]
        if self.inner is None:
            raise CacheMiss("no cached Patram output for this request")
        out = self.inner.generate(images, prompt, **kw)
        self.data[k] = out
        return out

    def save(self):
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f)


class MockBackend:
    """Scripted outputs for unit tests ONLY. Never used for reported results."""

    name = "mock"

    def __init__(self, responder):
        self.responder = responder

    def generate(self, images, prompt, **kw):
        return self.responder(images, prompt)
