"""Production entry point for Gunicorn on Render."""
import os

from flask import jsonify

from app import create_app
from src.retention import ARTIFACTS


app = create_app({
    "SECRET_KEY": os.environ["SECRET_KEY"],
    "SESSION_COOKIE_SECURE": True,
})


@app.get("/healthz")
def health():
    required = ("churn.joblib", "segments.json", "segment_bins.json", "segments.png")
    ready = all((ARTIFACTS / name).is_file() for name in required)
    return jsonify(status="ok" if ready else "missing_artifacts"), 200 if ready else 503
