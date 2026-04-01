# WiFi QR Code Generator

Windows-first tools to generate scannable Wi‑Fi QR codes: a **simple desktop app** (Tkinter + portable `.exe`) and a **Streamlit web UI** with optional extras (OpenAI SSID stories, MLflow).

## Features (shared)

- **Live QR preview** — updates as you edit SSID, password, security, and hidden flag
- **Auto-fill from saved networks** — Windows `netsh` saved WLAN profiles (desktop and web)
- **Print layout** — copies per page (1/2/4/6/9), orientation, labels, instruction line, cut lines; PDF or direct print
- **Save as image** — PNG, JPEG, or single-page PDF
- **Security types** — WPA/WPA2, WEP, open networks; hidden SSID support

## Web app (Streamlit)

Modern UI and optional **SSID micro-stories** (OpenAI) plus **MLflow** experiment tracking for those generations.

**Privacy:** Core Wi‑Fi QR and PDF work runs in **Python on the machine where you start Streamlit** (usually your own PC). The browser is only the interface; credentials are not sent to a project-hosted cloud. Optional AI/MLflow features are off by default and documented in the app. For maximum privacy, run Streamlit locally, not on a shared server.

From the repo root, with `requirements-web.txt` installed:

```bash
streamlit run web/streamlit_app.py
```

Or: `python scripts/run_streamlit_server.py` (or `scripts/run_streamlit.bat` on Windows with `.venv`).

Secrets: copy `web/.streamlit/secrets.toml.example` to `web/.streamlit/secrets.toml` if you use API keys (see Streamlit docs).

## Desktop app

Plain Tkinter UI, PyInstaller-friendly. Run from source:

```bash
pip install -r requirements-desktop.txt
python desktop/wifi_qr_generator.py
```

### Portable `.exe` (Windows)

```
build.bat
```

Output: `dist\WiFiQRCodeGenerator\`. Zip that folder for distribution.

Manual: `pyinstaller wifi_qr_generator.spec --noconfirm --clean`

## Running from source (full dev env)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

- Desktop only: `pip install -r requirements-desktop.txt`
- Web (includes desktop libs): `pip install -r requirements-web.txt`

### Linux / macOS helper

```bash
./run_wifi_qr.sh
```

Installs `requirements-desktop.txt` and launches `desktop/wifi_qr_generator.py` (manual SSID entry; no Windows profile picker).

## Usage

1. Pick a saved Windows profile or enter **SSID**, **password**, **security**, **hidden** as needed.
2. QR updates automatically; **Save image** or use **Print layout** → **Generate PDF** / **Print directly**.

## Project layout

```
WiFiQRCodeGenerator/
├── shared/                     # Shared Wi‑Fi / QR / PDF logic
│   └── core.py
├── desktop/
│   ├── wifi_qr_generator.py    # Tkinter entry point
│   └── assets/icon.ico
├── web/
│   ├── streamlit_app.py
│   ├── ssid_story.py
│   ├── story_mlflow.py
│   └── .streamlit/
├── wifi_qr_generator.spec      # PyInstaller (desktop)
├── build.bat
├── requirements.txt            # Desktop + web
├── requirements-desktop.txt
├── requirements-web.txt
├── scripts/                    # Streamlit launchers
├── assets/icon.ico             # Optional copy; build uses desktop/assets
├── output/                     # Default output (repo root in dev; next to .exe when frozen)
└── .vscode/
```

## Requirements

- **Python 3.10+** recommended (3.7+ may work)
- **tkinter** for desktop (bundled with most Python installs on Windows)
- See `requirements-*.txt` for packages

## How it works

Credentials are encoded as `WIFI:T:<type>;S:<ssid>;P:<password>;;` (with `H:true` when hidden). Phone cameras and QR apps recognise this and offer to join the network.

## License

MIT. See [LICENSE](LICENSE) and [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).
