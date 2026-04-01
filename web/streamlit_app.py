"""
WiFi QR Code Generator — Streamlit UI.

Run from repo root: streamlit run web/streamlit_app.py

Privacy model: QR/PDF/network logic runs in Python on the machine hosting Streamlit (typically the user's
own PC). The browser is the interface only—see in-app “Privacy” copy. Optional OpenAI / MLflow features
are clearly labeled and off by default.
"""
from __future__ import annotations

import base64
import html
import io
import os
import sys
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import streamlit as st
from PIL import Image

import story_mlflow

from ssid_story import (
    SYSTEM_PROMPT,
    StoryGenerationResult,
    generate_ssid_story_detailed,
)

from shared.core import (
    GRID_LAYOUTS,
    HAS_REPORTLAB,
    create_qr_image,
    generate_print_pdf,
    generate_wifi_string,
    get_current_ssid,
    get_profile_details,
    get_wifi_profiles,
    open_file,
    output_dir,
    render_print_preview_thumbnail,
    send_to_printer,
)

_CSS = r"""
<style>
/* System fonts only — no external font requests; keeps browsing aligned with local-first use. */
html, body, [class*="css"] {
    font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
}

/* Animated mesh background */
.stApp {
    background: linear-gradient(135deg, #0a0e1a 0%, #12182e 25%, #1a0f2e 50%, #0d1f2d 75%, #0a1628 100%);
    background-size: 400% 400%;
    animation: meshMove 18s ease infinite;
}

@keyframes meshMove {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

.stApp::before {
    content: "";
    position: fixed;
    inset: 0;
    background:
        radial-gradient(ellipse 100% 80% at 0% 0%, rgba(139, 92, 246, 0.45), transparent 55%),
        radial-gradient(ellipse 80% 60% at 100% 0%, rgba(236, 72, 153, 0.35), transparent 50%),
        radial-gradient(ellipse 70% 50% at 100% 100%, rgba(34, 211, 238, 0.25), transparent 45%),
        radial-gradient(ellipse 60% 40% at 0% 100%, rgba(251, 146, 60, 0.2), transparent 45%);
    pointer-events: none;
    z-index: 0;
    animation: orbPulse 12s ease-in-out infinite alternate;
}

@keyframes orbPulse {
    0% { opacity: 0.85; filter: saturate(1); }
    100% { opacity: 1; filter: saturate(1.15); }
}

/* Fluid main area */
.block-container {
    padding-top: clamp(0.75rem, 2.5vw, 2rem) !important;
    padding-left: clamp(0.5rem, 2vw, 2rem) !important;
    padding-right: clamp(0.5rem, 2vw, 2rem) !important;
    max-width: min(96vw, 1500px) !important;
    width: 100% !important;
}

/* Sidebar — desktop-first panel */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(15, 23, 42, 0.97) 0%, rgba(30, 27, 75, 0.92) 100%) !important;
    border-right: 1px solid rgba(139, 92, 246, 0.25) !important;
    box-shadow: 8px 0 40px rgba(0, 0, 0, 0.35);
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 1.25rem !important;
}

section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] .stRadio label,
section[data-testid="stSidebar"] .stCheckbox label {
    color: rgba(255, 255, 255, 0.92) !important;
}

section[data-testid="stSidebar"] .stTextInput input,
section[data-testid="stSidebar"] .stSelectbox [data-baseweb="select"] > div {
    background: rgba(0, 0, 0, 0.35) !important;
    border: 1px solid rgba(167, 139, 250, 0.35) !important;
    border-radius: 12px !important;
    color: #fff !important;
    font-family: ui-monospace, "Cascadia Code", "Consolas", monospace !important;
    font-size: 0.9rem !important;
}

section[data-testid="stSidebar"] .stExpander {
    background: rgba(0, 0, 0, 0.25);
    border: 1px solid rgba(167, 139, 250, 0.2);
    border-radius: 14px;
}

/* Centered hero — compact variant keeps print + QR above the fold */
.hero-shell {
    text-align: center;
    padding: clamp(0.35rem, 2vw, 1rem) clamp(0.5rem, 2vw, 1rem);
    margin-bottom: clamp(0.5rem, 1.5vw, 1rem);
    position: relative;
}

.hero-shell.hero-compact .hero-pills {
    margin-top: 0.5rem;
}

.hero-deco {
    position: absolute;
    left: 50%;
    top: 50%;
    transform: translate(-50%, -50%);
    width: min(90vw, 720px);
    height: min(40vw, 200px);
    background: radial-gradient(ellipse at center, rgba(139, 92, 246, 0.25) 0%, transparent 70%);
    pointer-events: none;
    animation: heroGlow 5s ease-in-out infinite;
    z-index: 0;
}

@keyframes heroGlow {
    0%, 100% { opacity: 0.6; transform: translate(-50%, -50%) scale(1); }
    50% { opacity: 1; transform: translate(-50%, -50%) scale(1.05); }
}

.hero-title {
    position: relative;
    z-index: 1;
    font-size: clamp(2.25rem, 5.5vw + 1rem, 4.25rem);
    font-weight: 800;
    letter-spacing: -0.04em;
    line-height: 1.05;
    margin: 0 auto 0.5rem;
    max-width: 20ch;
    background: linear-gradient(
        120deg,
        #fff 0%,
        #e0e7ff 18%,
        #c4b5fd 35%,
        #f472b6 52%,
        #22d3ee 68%,
        #a78bfa 85%,
        #fff 100%
    );
    background-size: 200% auto;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    animation: titleShimmer 7s linear infinite;
}

@keyframes titleShimmer {
    0% { background-position: 0% center; }
    100% { background-position: 200% center; }
}

.hero-sub {
    position: relative;
    z-index: 1;
    color: rgba(255, 255, 255, 0.62);
    font-size: clamp(0.95rem, 1.5vw + 0.5rem, 1.25rem);
    font-weight: 500;
    max-width: 36rem;
    margin: 0 auto;
    line-height: 1.45;
}

.hero-pills {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 0.5rem;
    margin-top: 1rem;
    position: relative;
    z-index: 1;
}

.hero-pill {
    display: inline-block;
    padding: 0.35rem 0.85rem;
    border-radius: 999px;
    font-size: clamp(0.7rem, 1.2vw, 0.8rem);
    font-weight: 600;
    letter-spacing: 0.02em;
    border: 1px solid rgba(255, 255, 255, 0.15);
    animation: pillFloat 4s ease-in-out infinite;
}

.hero-pill:nth-child(1) { background: linear-gradient(135deg, rgba(139, 92, 246, 0.5), rgba(236, 72, 153, 0.35)); animation-delay: 0s; }
.hero-pill:nth-child(2) { background: linear-gradient(135deg, rgba(34, 211, 238, 0.4), rgba(59, 130, 246, 0.35)); animation-delay: 0.4s; }
.hero-pill:nth-child(3) { background: linear-gradient(135deg, rgba(251, 146, 60, 0.45), rgba(244, 63, 94, 0.3)); animation-delay: 0.8s; }

@keyframes pillFloat {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-3px); }
}

/* Main stage — fluid QR (narrower in split column) */
.main-stage {
    width: 100%;
    max-width: min(92vw, 400px);
    margin-left: auto;
    margin-right: auto;
}

.qr-glow-wrap {
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    min-height: min(42vw, 280px);
    border-radius: 24px;
    background: linear-gradient(155deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.02));
    border: 1px solid rgba(255, 255, 255, 0.14);
    overflow: hidden;
    padding: clamp(0.75rem, 3vw, 1.5rem);
    box-shadow:
        0 0 0 1px rgba(139, 92, 246, 0.15),
        0 25px 50px -12px rgba(0, 0, 0, 0.45);
}

.qr-glow-wrap::before {
    content: "";
    position: absolute;
    inset: -50%;
    background: conic-gradient(from 180deg at 50% 50%, transparent, rgba(139, 92, 246, 0.15), transparent, rgba(236, 72, 153, 0.12), transparent);
    animation: spinSlow 14s linear infinite;
    opacity: 0.6;
}

@keyframes spinSlow {
    to { transform: rotate(360deg); }
}

.qr-glow-wrap::after {
    content: "";
    position: absolute;
    inset: 0;
    border-radius: 24px;
    padding: 2px;
    background: linear-gradient(130deg, rgba(139, 92, 246, 0.8), rgba(236, 72, 153, 0.5), rgba(34, 211, 238, 0.65), rgba(251, 146, 60, 0.45));
    -webkit-mask: linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0);
    mask: linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0);
    -webkit-mask-composite: xor;
    mask-composite: exclude;
    pointer-events: none;
    animation: borderRainbow 5s ease infinite;
}

@keyframes borderRainbow {
    0%, 100% { opacity: 0.75; filter: hue-rotate(0deg); }
    50% { opacity: 1; filter: hue-rotate(25deg); }
}

.qr-glow-wrap img.qr-inner-img {
    position: relative;
    z-index: 2;
    width: 100%;
    max-width: min(85vw, 340px);
    height: auto;
    display: block;
    margin: 0 auto;
    border-radius: 12px;
    animation: qrPop 0.7s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes qrPop {
    from { opacity: 0; transform: scale(0.92); }
    to { opacity: 1; transform: scale(1); }
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(255, 255, 255, 0.05) !important;
    border: 1px solid rgba(255, 255, 255, 0.1) !important;
    border-radius: 16px !important;
    backdrop-filter: blur(14px);
}

label, .stRadio label, .stCheckbox label, .stSelectbox label {
    color: rgba(255, 255, 255, 0.9) !important;
}

.stTextInput input, .stSelectbox [data-baseweb="select"] > div {
    background: rgba(0, 0, 0, 0.28) !important;
    border-color: rgba(255, 255, 255, 0.14) !important;
    color: #fff !important;
    border-radius: 12px !important;
    font-family: ui-monospace, "Cascadia Code", "Consolas", monospace !important;
}

.stExpander {
    background: rgba(0, 0, 0, 0.22);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 14px;
}

/* Buttons — colorful tiers */
.stDownloadButton button {
    border-radius: 14px !important;
    font-weight: 700 !important;
    letter-spacing: 0.02em !important;
    border: none !important;
    transition: transform 0.2s ease, box-shadow 0.2s ease, filter 0.2s ease !important;
    background: linear-gradient(135deg, #7c3aed 0%, #db2777 50%, #0891b2 100%) !important;
    background-size: 200% auto !important;
    animation: btnGradient 4s ease infinite !important;
    color: white !important;
    box-shadow: 0 8px 28px rgba(124, 58, 237, 0.4) !important;
}

@keyframes btnGradient {
    0%, 100% { background-position: 0% center; }
    50% { background-position: 100% center; }
}

.stDownloadButton button:hover {
    transform: translateY(-2px) scale(1.02) !important;
    box-shadow: 0 14px 36px rgba(236, 72, 153, 0.45) !important;
    filter: brightness(1.08);
}

.stButton > button {
    border-radius: 14px !important;
    font-weight: 600 !important;
    transition: transform 0.18s ease, box-shadow 0.18s ease !important;
}

.stButton > button:not(:disabled):hover {
    transform: translateY(-2px);
    filter: brightness(1.08);
}

/* Main area buttons — color bands per horizontal row (visual variety) */
section[data-testid="stMain"] div[data-testid="stHorizontalBlock"]:nth-of-type(1) .stButton > button {
    background: linear-gradient(145deg, #7c3aed 0%, #6366f1 100%) !important;
    color: #fff !important;
    border: 1px solid rgba(255, 255, 255, 0.22) !important;
    box-shadow: 0 8px 24px rgba(124, 58, 237, 0.4);
}

section[data-testid="stMain"] div[data-testid="stHorizontalBlock"]:nth-of-type(2) .stButton > button {
    background: linear-gradient(145deg, #059669 0%, #10b981 100%) !important;
    color: #fff !important;
    border: 1px solid rgba(255, 255, 255, 0.2) !important;
    box-shadow: 0 8px 24px rgba(16, 185, 129, 0.35);
}

section[data-testid="stMain"] div[data-testid="stHorizontalBlock"]:nth-of-type(3) .stButton > button {
    background: linear-gradient(145deg, #ea580c 0%, #f97316 100%) !important;
    color: #fff !important;
    border: 1px solid rgba(255, 255, 255, 0.2) !important;
    box-shadow: 0 8px 24px rgba(249, 115, 22, 0.38);
}

section[data-testid="stMain"] div[data-testid="stHorizontalBlock"]:nth-of-type(4) .stButton > button {
    background: linear-gradient(145deg, #0891b2 0%, #06b6d4 100%) !important;
    color: #fff !important;
    border: 1px solid rgba(255, 255, 255, 0.2) !important;
    box-shadow: 0 8px 24px rgba(6, 182, 212, 0.35);
}

/* Print column: larger tap targets for primary export actions */
section[data-testid="stMain"] div[data-testid="column"]:nth-child(2) .stDownloadButton button,
section[data-testid="stMain"] div[data-testid="column"]:nth-child(2) .stButton > button {
    min-height: 48px !important;
    padding: 0.6rem 1rem !important;
    font-size: 1.02rem !important;
}

section[data-testid="stMain"] div[data-testid="column"]:nth-child(1) .stDownloadButton button {
    min-height: 44px !important;
    font-size: 0.98rem !important;
}

@media (max-width: 900px) {
    section[data-testid="stMain"] div[data-testid="column"]:nth-child(2) .stDownloadButton button,
    section[data-testid="stMain"] div[data-testid="column"]:nth-child(2) .stButton > button {
        min-height: 48px !important;
    }
}

.tip-card {
    margin-top: clamp(1rem, 3vw, 1.75rem);
    padding: clamp(0.85rem, 2vw, 1.15rem);
    border-radius: 16px;
    background: linear-gradient(135deg, rgba(139, 92, 246, 0.15), rgba(34, 211, 238, 0.08));
    border: 1px solid rgba(255, 255, 255, 0.1);
    box-shadow: 0 12px 40px rgba(0, 0, 0, 0.2);
}

.badge-row { display: flex; flex-wrap: wrap; gap: 0.45rem; margin-top: 0.65rem; }

.badge {
    display: inline-block;
    padding: 0.22rem 0.55rem;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 600;
    background: rgba(139, 92, 246, 0.35);
    color: #e9d5ff;
    border: 1px solid rgba(167, 139, 250, 0.45);
}

hr { border-color: rgba(255, 255, 255, 0.1); }

.sidebar-brand {
    font-size: 1.05rem;
    font-weight: 800;
    background: linear-gradient(90deg, #c4b5fd, #f472b6, #22d3ee);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.25rem;
}

@media (max-width: 768px) {
    .hero-title { font-size: clamp(1.85rem, 8vw, 2.5rem); }
    section[data-testid="stSidebar"] { min-width: min(100vw, 320px); }
}
</style>
"""


def _init_session() -> None:
    defaults: dict[str, Any] = {
        "ssid": "",
        "password": "",
        "security": "WPA",
        "hidden": False,
        "copies": 4,
        "orientation": "portrait",
        "include_ssid": True,
        "include_password": True,
        "include_security": False,
        "include_instruction": True,
        "instruction_text": "Scan to connect to WiFi",
        "cut_lines": False,
        "network_cache": {},
        "net_pick": "— Select a saved network —",
        "ai_stories_enabled": False,
        "user_openai_api_key": "",
        "user_story_system_prompt": SYSTEM_PROMPT,
        "mlflow_logging_enabled": False,
        "mlflow_tracking_uri": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _network_choices() -> tuple[list[str], dict[str, str]]:
    profiles = get_wifi_profiles()
    current = get_current_ssid()
    display: list[str] = []
    to_ssid: dict[str, str] = {}
    if current and current in profiles:
        label = f"{current} (connected)"
        display.append(label)
        to_ssid[label] = current
        profiles = [p for p in profiles if p != current]
    for p in profiles:
        display.append(p)
        to_ssid[p] = p
    if not display:
        display = ["(no saved networks — enter SSID manually)"]
        to_ssid[display[0]] = ""
    placeholder = "— Select a saved network —"
    full = [placeholder] + display
    full_map = {placeholder: ""}
    full_map.update(to_ssid)
    return full, full_map


def _print_settings() -> dict[str, Any]:
    return {
        "copies": st.session_state["copies"],
        "orientation": st.session_state["orientation"],
        "include_ssid": st.session_state["include_ssid"],
        "include_password": st.session_state["include_password"],
        "include_security": st.session_state["include_security"],
        "include_instruction": st.session_state["include_instruction"],
        "instruction_text": (st.session_state.get("instruction_text") or "").strip(),
        "cut_lines": st.session_state["cut_lines"],
    }


def _try_qr_image() -> Image.Image | None:
    if not st.session_state["ssid"].strip():
        return None
    try:
        ws = generate_wifi_string(
            st.session_state["ssid"],
            st.session_state["password"],
            st.session_state["security"],
            st.session_state["hidden"],
        )
        return create_qr_image(ws)
    except Exception:
        return None


def _clear_form() -> None:
    st.session_state["ssid"] = ""
    st.session_state["password"] = ""
    st.session_state["security"] = "WPA"
    st.session_state["hidden"] = False
    st.session_state["net_pick"] = "— Select a saved network —"
    st.session_state.pop("_last_net_pick", None)
    st.session_state.pop("_wifi_payload", None)
    st.session_state.pop("_ssid_story_cache", None)


def _read_openai_settings() -> tuple[str | None, str, str | None]:
    """API key: session input (sidebar) overrides env and secrets; then env; then secrets."""
    key: str | None = None
    try:
        u = (st.session_state.get("user_openai_api_key") or "").strip()
        if u:
            key = u
    except Exception:
        pass
    if not key:
        key = (os.environ.get("OPENAI_API_KEY") or "").strip() or None
    model = (os.environ.get("OPENAI_MODEL") or "gpt-4o-mini").strip()
    base = (os.environ.get("OPENAI_BASE_URL") or "").strip() or None
    try:
        if not key and "OPENAI_API_KEY" in st.secrets:
            key = str(st.secrets["OPENAI_API_KEY"]).strip() or None
        if "OPENAI_MODEL" in st.secrets:
            model = str(st.secrets["OPENAI_MODEL"]).strip()
        if "OPENAI_BASE_URL" in st.secrets:
            base = str(st.secrets["OPENAI_BASE_URL"]).strip() or None
    except Exception:
        pass
    return key, model, base


def _effective_story_system_prompt() -> str:
    raw = (st.session_state.get("user_story_system_prompt") or "").strip()
    return raw if raw else SYSTEM_PROMPT


def _maybe_log_story_mlflow(
    *,
    model: str,
    ssid: str,
    sprompt: str,
    result: StoryGenerationResult | None,
    success: bool,
    error_message: str | None = None,
) -> None:
    if not st.session_state.get("mlflow_logging_enabled"):
        return
    if not story_mlflow.mlflow_installed():
        return
    try:
        story_mlflow.log_story_generation(
            tracking_uri_ui=(st.session_state.get("mlflow_tracking_uri") or "").strip() or None,
            model=model,
            ssid=ssid,
            system_prompt=sprompt,
            result=result,
            success=success,
            error_message=error_message,
        )
        st.session_state.pop("_mlflow_last_error", None)
    except Exception as ex:
        st.session_state["_mlflow_last_error"] = str(ex)


def _render_ssid_story_panel(ssid_raw: str) -> None:
    if not st.session_state.get("ai_stories_enabled"):
        return
    ssid = ssid_raw.strip()
    if not ssid:
        return

    st.markdown("###### ✨ Story for this network name")
    st.caption(
        "A tiny AI-written vignette inspired only by the SSID. "
        "The name is sent to OpenAI when you click the button below. "
        "Edit the **system prompt** in the sidebar (AI story → *System prompt*) to change tone and rules."
    )

    api_key, model, base_url = _read_openai_settings()
    if not api_key:
        st.info(
            "Paste an **OpenAI API key** in the sidebar (masked field under **AI story**), "
            "or set **OPENAI_API_KEY** in `.streamlit/secrets.toml` / your environment."
        )
        return

    try:
        import openai  # noqa: F401
    except ImportError:
        st.warning(
            "The **openai** package is not installed in the Python environment running Streamlit. "
            "From your project folder, run: `pip install -r requirements.txt` "
            "(or `pip install openai`) using the **same interpreter** as in `.vscode/settings.json` / your venv."
        )
        return

    cache: dict[str, str] = st.session_state.setdefault("_ssid_story_cache", {})

    c1, c2 = st.columns(2)
    with c1:
        write = st.button(
            "✨ Write story",
            key="btn_ssid_story_write",
            use_container_width=True,
            help="Generates 2–4 sentences via the configured model (uses a small amount of API usage).",
        )
    with c2:
        retake = st.button(
            "🔄 New take",
            key="btn_ssid_story_retake",
            use_container_width=True,
            help="Discards the cached story for this SSID and generates a fresh one.",
        )

    sprompt = _effective_story_system_prompt()

    if write:
        with st.spinner("Drafting a short story…"):
            try:
                det = generate_ssid_story_detailed(
                    ssid,
                    api_key=api_key,
                    model=model,
                    base_url=base_url,
                    system_prompt=sprompt,
                )
                cache[ssid] = det.text
                _maybe_log_story_mlflow(
                    model=model,
                    ssid=ssid,
                    sprompt=sprompt,
                    result=det,
                    success=True,
                )
            except Exception as e:
                st.error(f"Story request failed: {e}")
                _maybe_log_story_mlflow(
                    model=model,
                    ssid=ssid,
                    sprompt=sprompt,
                    result=None,
                    success=False,
                    error_message=str(e),
                )
                return

    if retake:
        cache.pop(ssid, None)
        with st.spinner("Trying another angle…"):
            try:
                det = generate_ssid_story_detailed(
                    ssid,
                    api_key=api_key,
                    model=model,
                    base_url=base_url,
                    system_prompt=sprompt,
                )
                cache[ssid] = det.text
                _maybe_log_story_mlflow(
                    model=model,
                    ssid=ssid,
                    sprompt=sprompt,
                    result=det,
                    success=True,
                )
            except Exception as e:
                st.error(f"Story request failed: {e}")
                _maybe_log_story_mlflow(
                    model=model,
                    ssid=ssid,
                    sprompt=sprompt,
                    result=None,
                    success=False,
                    error_message=str(e),
                )
                return

    if ssid in cache:
        safe = html.escape(cache[ssid])
        st.markdown(
            f'<div style="margin-top:0.5rem;padding:0.85rem 1rem;border-radius:14px;'
            f"background:rgba(139,92,246,0.12);border:1px solid rgba(167,139,250,0.35);"
            f'line-height:1.55;color:rgba(255,255,255,0.92);font-size:0.98rem;">'
            f"{safe}"
            f"</div>",
            unsafe_allow_html=True,
        )


def main() -> None:
    st.set_page_config(
        page_title="WiFi QR Studio",
        page_icon="📶",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(_CSS, unsafe_allow_html=True)
    _init_session()

    # ——— Sidebar: network only (print layout lives in main — no scroll to find it) ———
    with st.sidebar:
        st.markdown('<p class="sidebar-brand">⚡ WiFi QR Studio</p>', unsafe_allow_html=True)
        with st.expander("Privacy — data stays on this computer", expanded=False):
            st.markdown(
                """
**Local processing.** Your browser only displays the interface. **Wi‑Fi strings, QR images, PDFs, and
Windows `netsh` profile reads all run in Python on this same machine.** They are not sent to a hosted
“WiFi QR Studio” backend—we do not operate one.

**Files** save where you choose; the default output folder is on this PC.

**Optional (you must enable):**
- **AI story** — sends the **SSID** to **OpenAI’s API** when you generate a story (your API key).
- **MLflow** — logs runs locally under `./mlruns` by default, or to any **tracking URI** you configure (including remote servers).

**Hosted by someone else?** If this Streamlit app runs on **another** computer, that server would see session
traffic—run it on **your own PC** (`streamlit run web/streamlit_app.py`) for credentials to stay on your device.
"""
            )
        st.markdown(
            "**Step 1 — Network**  \n"
            "Set the Wi‑Fi details here. The QR and print sheet use these values automatically."
        )

        opts, opt_to_ssid = _network_choices()
        c1, c2 = st.columns([3, 1])
        with c1:
            pick = st.selectbox(
                "Saved profile (Windows)",
                options=opts,
                key="net_pick",
                label_visibility="collapsed",
                help="Windows only: saved WLAN profiles from netsh. Pick one to fill SSID and password when available.",
            )
        with c2:
            if st.button("🔄", help="Refresh saved networks", key="refresh_net"):
                st.toast("Refreshing networks…", icon="🔄")
                st.rerun()

        raw_ssid = opt_to_ssid.get(pick, "")
        if raw_ssid and st.session_state.get("_last_net_pick") != pick:
            st.session_state["_last_net_pick"] = pick
            details = st.session_state["network_cache"].get(raw_ssid)
            if details is None:
                details = get_profile_details(raw_ssid)
                st.session_state["network_cache"][raw_ssid] = details
            st.session_state["ssid"] = raw_ssid
            st.session_state["security"] = details["security"]
            st.session_state["hidden"] = details["hidden"]
            if details["password"] is not None:
                st.session_state["password"] = details["password"]
            st.rerun()

        st.text_input(
            "📡 Network name (SSID)",
            key="ssid",
            help="The exact name guests see when choosing Wi‑Fi (case-sensitive on some devices).",
        )
        show_pw = st.checkbox("Show password", value=False, key="show_pw")
        st.text_input(
            "🔑 Password",
            key="password",
            type="password" if not show_pw else "default",
            help="Leave empty only for open networks. For WPA/WPA2, use the same password as on the router.",
        )

        st.radio(
            "🛡️ Security",
            options=["WPA", "WEP", "nopass"],
            format_func=lambda x: {"WPA": "WPA / WPA2", "WEP": "WEP", "nopass": "Open (no password)"}[x],
            key="security",
            help="Most home networks use WPA2/WPA3 — choose WPA / WPA2 here.",
        )

        st.checkbox(
            "👁️‍🗨️ Hidden network",
            key="hidden",
            help="Turn on if the router does not broadcast the SSID.",
        )

        if sys.platform == "win32" and raw_ssid:
            det = st.session_state["network_cache"].get(raw_ssid) or get_profile_details(raw_ssid)
            st.session_state["network_cache"][raw_ssid] = det
            sec_l = {"WPA": "WPA/WPA2", "WEP": "WEP", "nopass": "Open"}.get(det["security"], det["security"])
            pw_note = "Password from profile" if det["password"] is not None else "Password not in profile"
            st.markdown(
                f'<div class="badge-row">'
                f'<span class="badge">{sec_l}</span>'
                f'<span class="badge">{pw_note}</span>'
                f'<span class="badge">{"Hidden" if det["hidden"] else "Visible"}</span>'
                f"</div>",
                unsafe_allow_html=True,
            )

        st.divider()
        st.markdown("**Optional — AI story**")
        st.checkbox(
            "✨ Short story for this SSID",
            key="ai_stories_enabled",
            help="When enabled, the main column can generate a whimsical 2–4 sentence story using only the network name. Requires an OpenAI API key.",
        )
        if st.session_state.get("ai_stories_enabled"):
            st.text_input(
                "OpenAI API key",
                type="password",
                key="user_openai_api_key",
                placeholder="sk-…",
                help=(
                    "Create a key at platform.openai.com → API keys. "
                    "Stored only in this browser session (not saved to disk by the app). "
                    "Overrides OPENAI_API_KEY from secrets or environment when filled."
                ),
            )
            st.caption(
                "Prefer not to paste here? Use `.streamlit/secrets.toml` or the `OPENAI_API_KEY` environment variable instead."
            )
            _key, _model, _ = _read_openai_settings()
            if _key:
                st.success(f"Ready · model `{_model}`")
            else:
                st.warning("Enter a key above, or configure secrets / environment.")
            if st.session_state.get("user_openai_api_key"):
                if st.button("Clear pasted key from session", key="btn_clear_openai_key"):
                    st.session_state["user_openai_api_key"] = ""
                    st.toast("API key cleared from this session", icon="🔒")
                    st.rerun()

            with st.expander("System prompt (model instructions)", expanded=False):
                st.caption(
                    "This text is sent as the model’s **system** message (tone, length, style). "
                    "The **SSID name** is still sent separately in the user message. "
                    "Clear the box entirely to fall back to the built-in default."
                )
                st.text_area(
                    "System prompt",
                    key="user_story_system_prompt",
                    height=260,
                    help="Customize how stories are written. The built-in default asks for 2–4 witty, warm sentences.",
                )
                if st.button("Restore built-in default prompt", key="btn_reset_story_prompt", use_container_width=True):
                    st.session_state["user_story_system_prompt"] = SYSTEM_PROMPT
                    st.toast("Restored default system prompt", icon="✓")
                    st.rerun()

            with st.expander("MLflow — story experiments", expanded=False):
                st.caption(
                    "Log **latency**, **token usage**, and **story text** per generation. "
                    "Only a **hash** of the SSID is stored in run params—not the raw name."
                )
                st.checkbox(
                    "Log each story generation to MLflow",
                    key="mlflow_logging_enabled",
                    help=(
                        f"Creates a run in experiment `{story_mlflow.EXPERIMENT_NAME}` "
                        "when you use Write story or New take."
                    ),
                )
                st.text_input(
                    "Tracking URI (optional)",
                    key="mlflow_tracking_uri",
                    placeholder="Empty = project ./mlruns or MLFLOW_TRACKING_URI",
                    help="Local file store (default), or a remote tracking server URI. See MLflow documentation.",
                )
                if not story_mlflow.mlflow_installed():
                    st.warning("Install MLflow: `pip install mlflow pandas` (included in requirements.txt).")
                else:
                    _tr_uri = story_mlflow.effective_tracking_uri(
                        (st.session_state.get("mlflow_tracking_uri") or "").strip() or None
                    )
                    st.caption(f"Resolved tracking URI: `{_tr_uri}`")

                    if st.button("Send test run (connectivity check)", key="btn_mlflow_ping", use_container_width=True):
                        try:
                            uri = story_mlflow.log_ui_test_ping(
                                tracking_uri_ui=(st.session_state.get("mlflow_tracking_uri") or "").strip() or None,
                            )
                            st.success(f"Logged test run. Tracking URI: `{uri}`")
                        except Exception as e:
                            st.error(str(e))

                    df_runs = story_mlflow.recent_runs_dataframe(
                        tracking_uri_ui=(st.session_state.get("mlflow_tracking_uri") or "").strip() or None,
                        max_results=25,
                    )
                    if df_runs is not None and not getattr(df_runs, "empty", True):
                        st.dataframe(df_runs, use_container_width=True, height=240)
                    else:
                        st.caption("No runs yet — enable logging and generate a story, or send a test run.")

                    st.markdown("**Browse experiments locally** — run in a terminal from the project folder:")
                    st.code(
                        f'mlflow ui --backend-store-uri "{_tr_uri}"',
                        language="bash",
                    )
                    st.caption("Then open http://127.0.0.1:5000 in your browser (default MLflow UI port).")

                err_mf = st.session_state.get("_mlflow_last_error")
                if err_mf:
                    st.error(f"Last MLflow logging error: {err_mf}")

        st.divider()
        if st.button("🧹 Clear network fields", use_container_width=True, key="btn_clear_sb"):
            _clear_form()
            st.toast("Network fields cleared", icon="✨")
            st.rerun()

        with st.expander("Advanced — encoded string", expanded=False):
            st.caption("Raw Wi‑Fi QR payload (for troubleshooting).")
            if st.button("Load Wi‑Fi string into buffer", key="btn_show_string_sb"):
                try:
                    ws = generate_wifi_string(
                        st.session_state["ssid"],
                        st.session_state["password"],
                        st.session_state["security"],
                        st.session_state["hidden"],
                    )
                    st.session_state["_wifi_payload"] = ws
                except Exception as ex:
                    st.session_state["_wifi_payload"] = f"Error: {ex}"
            if st.session_state.get("_wifi_payload"):
                st.code(st.session_state["_wifi_payload"], language=None)

    # ——— Main: workflow + QR + print sheet side by side ———
    st.markdown(
        """
<div class="hero-shell hero-compact">
  <div class="hero-deco"></div>
  <h1 class="hero-title">WiFi QR Studio</h1>
  <p class="hero-sub">QR for phones · print-ready sheets · <strong style="color:rgba(255,255,255,0.88);">all core processing on this device</strong> — see sidebar “Privacy”</p>
  <div class="hero-pills">
    <span class="hero-pill">① Sidebar: network</span>
    <span class="hero-pill">② QR preview</span>
    <span class="hero-pill">③ Print layout → PDF</span>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )

    st.info(
        "**Privacy:** Your SSID, password, and generated QR/PDF data are processed **only on this computer** by the "
        "local Python app (the browser is just the UI). Nothing is uploaded to us for the main features. "
        "**Optional** AI stories contact OpenAI; **optional** MLflow can log locally or to a URI you set.\n\n"
        "**Typical flow:** **1)** Fill **network** in the sidebar → **2)** Confirm the **QR** (left) → "
        "**3)** Set **print layout** (right): how many codes per page, what text to show, then **download PDF** or **print**. "
        "Everything updates live—no separate “generate” step."
    )

    qr_img = _try_qr_image()

    col_qr, col_print = st.columns([1, 1.12], gap="large")

    with col_qr:
        st.markdown("##### ② Your QR code")
        st.caption(
            "Scannable by any phone camera. Appears when the sidebar has a **network name** (SSID)."
        )
        try:
            if qr_img is not None:
                buf = io.BytesIO()
                qr_img.save(buf, format="PNG")
                png_bytes = buf.getvalue()
                b64 = base64.b64encode(png_bytes).decode("ascii")
                st.markdown(
                    f'<div class="main-stage"><div class="qr-glow-wrap">'
                    f'<img class="qr-inner-img" src="data:image/png;base64,{b64}" alt="WiFi QR code" />'
                    f"</div></div>",
                    unsafe_allow_html=True,
                )
                st.download_button(
                    label="⬇️ Download PNG image",
                    data=png_bytes,
                    file_name=f"wifi_qr_{st.session_state['ssid'].strip()}.png",
                    mime="image/png",
                    use_container_width=True,
                    key="dl_png_main",
                    help="Single image for social posts, email, or digital signage.",
                )
            else:
                st.markdown(
                    '<div class="main-stage"><div class="qr-glow-wrap">'
                    "<div style='text-align:center;padding:2rem 1rem;position:relative;z-index:2;'>"
                    "<p style='color:rgba(255,255,255,0.55);font-size:clamp(0.9rem,2.2vw,1.05rem);margin:0;line-height:1.5;'>"
                    "Enter a <strong>network name</strong> in the sidebar to generate the QR."
                    "</p></div></div></div>",
                    unsafe_allow_html=True,
                )
        except Exception as e:
            st.error(f"Could not generate QR: {e}")

        _render_ssid_story_panel(st.session_state["ssid"])

    with col_print:
        with st.container(border=True):
            st.markdown("##### ③ Print sheet — layout & export")
            st.caption(
                "Choose how the QR appears on **US Letter** paper: copies per page, labels, and optional cut lines. "
                "Then open, save, or send to your printer."
            )

            st.radio(
                "How many QR codes per page?",
                options=sorted(GRID_LAYOUTS.keys()),
                horizontal=True,
                key="copies",
                help="Match this to how many cards or labels you want to cut from one sheet (e.g. 4 for a 2×2 grid).",
            )

            st.radio(
                "Paper orientation",
                options=["portrait", "landscape"],
                format_func=lambda x: x.title(),
                horizontal=True,
                key="orientation",
                help="Portrait is usual for a wall print; landscape fits wider sheets.",
            )

            st.markdown("**Text under each QR on the sheet**")
            ic1, ic2 = st.columns(2)
            with ic1:
                st.checkbox(
                    "Network name (SSID)",
                    key="include_ssid",
                    help="Shows the Wi‑Fi name on the printed page.",
                )
                st.checkbox(
                    "Password",
                    key="include_password",
                    help="Shows the password in plain text on the sheet—only for trusted spaces.",
                )
            with ic2:
                st.checkbox(
                    "Security type",
                    key="include_security",
                    help="e.g. WPA/WPA2 for clarity.",
                )
                st.checkbox(
                    "Instruction line",
                    key="include_instruction",
                    help="Short line above the QR, e.g. “Scan to connect”.",
                )

            st.text_input(
                "Instruction text",
                key="instruction_text",
                disabled=not st.session_state["include_instruction"],
                help="Shown when “Instruction line” is enabled.",
            )
            st.checkbox(
                "Cut lines (dashed guides)",
                key="cut_lines",
                help="Prints light dashed lines to guide scissors or a paper trimmer.",
            )

            prev = render_print_preview_thumbnail(
                copies=st.session_state["copies"],
                orientation=st.session_state["orientation"],
                include_ssid=st.session_state["include_ssid"],
                include_password=st.session_state["include_password"],
                include_security=st.session_state["include_security"],
                include_instruction=st.session_state["include_instruction"],
                cut_lines=st.session_state["cut_lines"],
                size=(168, 208),
            )
            st.image(prev, caption="Layout preview (not to scale)", use_container_width=True)

        settings = _print_settings()

        st.markdown("**Export**")
        if not qr_img:
            st.warning("Add a **network name** in the sidebar to enable PDF export and printing.")
        elif not HAS_REPORTLAB:
            st.warning("Install **reportlab** (`pip install reportlab`) to create PDFs.")

        pdf_bytes_main: bytes | None = None
        if qr_img and HAS_REPORTLAB:
            try:
                pdf_path = generate_print_pdf(
                    ssid=st.session_state["ssid"],
                    password=st.session_state["password"],
                    security=st.session_state["security"],
                    qr_image=qr_img,
                    settings=settings,
                    out_dir=output_dir(),
                )
                with open(pdf_path, "rb") as f:
                    pdf_bytes_main = f.read()
            except Exception as e:
                st.error(str(e))

        if pdf_bytes_main:
            st.download_button(
                label="⬇️ Download print PDF",
                data=pdf_bytes_main,
                file_name=f"wifi_qr_{st.session_state['ssid'].strip() or 'network'}.pdf",
                mime="application/pdf",
                use_container_width=True,
                key="dl_pdf_main",
                help="Save a file you can print later or share.",
            )

        b_open, b_print = st.columns(2)
        with b_open:
            if st.button(
                "📂 Open PDF",
                use_container_width=True,
                key="open_pdf_main",
                disabled=not (qr_img and HAS_REPORTLAB),
                help="Opens the generated PDF in your default viewer.",
            ):
                if qr_img and HAS_REPORTLAB:
                    try:
                        pdf_path = generate_print_pdf(
                            ssid=st.session_state["ssid"],
                            password=st.session_state["password"],
                            security=st.session_state["security"],
                            qr_image=qr_img,
                            settings=settings,
                            out_dir=output_dir(),
                        )
                        open_file(pdf_path)
                        st.toast("Opened PDF", icon="📄")
                    except Exception as e:
                        st.error(str(e))
        with b_print:
            if st.button(
                "🖨️ Print",
                use_container_width=True,
                key="print_main",
                disabled=not (qr_img and HAS_REPORTLAB),
                help="Sends the PDF to your default printer (Windows: print dialog).",
            ):
                if qr_img and HAS_REPORTLAB:
                    try:
                        pdf_path = generate_print_pdf(
                            ssid=st.session_state["ssid"],
                            password=st.session_state["password"],
                            security=st.session_state["security"],
                            qr_image=qr_img,
                            settings=settings,
                            out_dir=output_dir(),
                        )
                        send_to_printer(pdf_path)
                        st.toast("Sent to printer", icon="🖨️")
                    except Exception as e:
                        st.error(str(e))

    st.markdown(
        """
<div class="tip-card">
<p style="margin:0;color:rgba(255,255,255,0.78);font-size:clamp(0.85rem,1.2vw,0.95rem);line-height:1.5;">
<strong style="color:#c4b5fd;">Tip:</strong> On a small screen, columns stack; scroll to see print options after the QR. On a wide desktop, keep the sidebar open and you’ll see **network + QR + print** in one view.
</p>
</div>
""",
        unsafe_allow_html=True,
    )

    st.markdown("---")
    st.caption("© 2026 Dan O'Donovan · MIT License · Streamlit · qrcode · Pillow · ReportLab")


if __name__ == "__main__":
    main()
