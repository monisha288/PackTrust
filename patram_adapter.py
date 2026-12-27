"""Glue between the (unchanged-looking) Streamlit app and the PackTrust layer.

Switch on with environment variables (or Streamlit secrets):
    VISION_BACKEND=patram
    PATRAM_BASE_URL=https://<your-tunnel>.trycloudflare.com/v1
    PATRAM_MODEL=bharatgenai/Patram1.5-7B
"""
import os

from packtrust import pipeline
from packtrust.backends import OpenAICompatBackend
from packtrust.schema import ACCEPT, ABSENT, ABSTAIN
from packtrust import prompts as P


def patram_enabled():
    return os.getenv("VISION_BACKEND", "").strip().lower() == "patram"


_backend = None


def _get_backend():
    global _backend
    if _backend is None:
        _backend = OpenAICompatBackend()
    return _backend


def report_to_product_data(report):
    """Map the gate result onto the app's existing product_data schema.
    Anything not ACCEPTED becomes UNCERTAIN, so the app's own mandatory-declaration
    logic can never show 'safe' for a value the gate did not verify."""
    data = {}
    for key in P.FIELD_KEYS:
        f = report["fields"].get(key)
        if not f or f["status"] == ABSENT:
            data[key] = "NOT FOUND"
        elif f["status"] == ACCEPT:
            data[key] = f["value"]
        else:
            data[key] = "UNCERTAIN"
    return data


def run_patram_extraction(image_bytes, mode="standard"):
    report = pipeline.read_single(_get_backend(), image_bytes, mode)
    try:
        import streamlit as st
        st.session_state["lm_last_trust_report"] = {
            "verdict": report["verdict"], "reasons": report["reasons"]}
    except Exception:
        pass
    if not report["fields"]:
        raise RuntimeError("; ".join(report["reasons"]) or "Patram call failed")
    return report_to_product_data(report)
