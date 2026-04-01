"""
MLflow experiment tracking for SSID story (OpenAI) generations.
"""
from __future__ import annotations

import hashlib
import os
from typing import Any

from ssid_story import StoryGenerationResult

EXPERIMENT_NAME = "wifi_qr_ssid_stories"


def mlflow_installed() -> bool:
    try:
        import mlflow  # noqa: F401
    except ImportError:
        return False
    return True


def fingerprint_ssid(ssid: str) -> str:
    return hashlib.sha256(ssid.strip().encode("utf-8")).hexdigest()[:16]


def hash_system_prompt(prompt: str) -> str:
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


def effective_tracking_uri(ui_uri: str | None) -> str:
    u = (ui_uri or "").strip()
    if u:
        return u
    env = (os.environ.get("MLFLOW_TRACKING_URI") or "").strip()
    if env:
        return env
    # Default: repo-root mlruns/ (same as scripts/run_streamlit_and_mlflow.py)
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "mlruns"))


def configure_tracking(uri: str | None) -> str:
    """Set MLflow tracking URI; returns the URI applied."""
    import mlflow

    resolved = effective_tracking_uri(uri)
    mlflow.set_tracking_uri(resolved)
    return resolved


def log_story_generation(
    *,
    tracking_uri_ui: str | None,
    model: str,
    ssid: str,
    system_prompt: str,
    result: StoryGenerationResult | None,
    success: bool,
    error_message: str | None = None,
) -> None:
    """Log one story generation as an MLflow run (params, metrics, story artifact)."""
    import mlflow

    configure_tracking(tracking_uri_ui)
    mlflow.set_experiment(EXPERIMENT_NAME)

    fp = fingerprint_ssid(ssid)
    sp_hash = hash_system_prompt(system_prompt)

    with mlflow.start_run(run_name=f"ssid-story-{fp[:8]}"):
        mlflow.set_tag("app", "wifi_qr_streamlit")
        mlflow.log_param("model", model)
        mlflow.log_param("ssid_fingerprint", fp)
        mlflow.log_param("system_prompt_sha256", sp_hash[:24])
        mlflow.log_param("success", str(success))

        if result is not None:
            mlflow.log_metric("latency_ms", round(result.latency_ms, 2))
            if result.prompt_tokens is not None:
                mlflow.log_metric("prompt_tokens", result.prompt_tokens)
            if result.completion_tokens is not None:
                mlflow.log_metric("completion_tokens", result.completion_tokens)
            if result.total_tokens is not None:
                mlflow.log_metric("total_tokens", result.total_tokens)
            mlflow.log_text(result.text, "outputs/story.txt")

        if error_message:
            mlflow.log_param("error_message", error_message[:2000])


def log_ui_test_ping(*, tracking_uri_ui: str | None) -> str:
    """Log a minimal run to verify MLflow connectivity. Returns resolved tracking URI."""
    import mlflow

    uri = configure_tracking(tracking_uri_ui)
    mlflow.set_experiment(EXPERIMENT_NAME)
    with mlflow.start_run(run_name="streamlit-ui-ping"):
        mlflow.set_tag("kind", "connectivity_test")
        mlflow.log_param("source", "streamlit_mlflow_panel")
        mlflow.log_metric("ping_ok", 1.0)
    return uri


def recent_runs_dataframe(
    *,
    tracking_uri_ui: str | None,
    max_results: int = 30,
) -> Any:
    """Return a pandas DataFrame of recent runs, or empty DataFrame."""
    import mlflow
    import pandas as pd

    configure_tracking(tracking_uri_ui)
    try:
        df = mlflow.search_runs(
            experiment_names=[EXPERIMENT_NAME],
            max_results=max_results,
        )
    except Exception:
        return pd.DataFrame()
    return df if df is not None else pd.DataFrame()
