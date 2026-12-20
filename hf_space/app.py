"""Hugging Face Spaces entry point for the Shrimp Pond Monitor website.

Space secrets (Settings -> Variables and secrets), all optional:
  GEMINI_API_KEY     Google Gemini key  -> "Double-check with Gemini AI"
  ROBOFLOW_API_KEY   Roboflow key       -> adds the Roboflow shrimp counter to the blend
  SITE_PASSWORD      if set, the website asks for user "sairam" (or SITE_USER) and this password
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.chdir(HERE)

import gradio as gr  # noqa: E402
import uvicorn  # noqa: E402

import shrimp_health_app as A  # noqa: E402

A.load_models(str(HERE / "models"))
A.CAPTURE_DIR.mkdir(exist_ok=True)
A.load_pi_history()
pw = os.environ.get("SITE_PASSWORD", "").strip()
auth = (os.environ.get("SITE_USER", "sairam").strip(), pw) if pw else None
uvicorn.run(A.build_app(A.build_ui(), auth), host="0.0.0.0", port=int(os.environ.get("PORT", 7860)), log_level="warning")
