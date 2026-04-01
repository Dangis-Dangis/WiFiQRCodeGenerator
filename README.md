# WiFi QR Code Generator

Two tools in one repo that encode Wi‑Fi credentials into **standard QR codes** (`WIFI:T:…;S:…;P:…`) so phones can scan and join the network. **Shared logic** lives in [`shared/core.py`](shared/core.py) (QR image, Windows `netsh` helpers where applicable, ReportLab print PDFs).

| App | Role |
| --- | --- |
| **Desktop** (`desktop/`) | Small **Tkinter** UI (Windows‑first): saved‑profile auto‑fill, QR preview, save image, print layout → PDF / printer. Build a **portable folder** with **PyInstaller**. |
| **Web** (`web/`) | **Streamlit** UI: same core features plus optional **OpenAI** SSID micro‑stories and **MLflow** logging for those calls. |

---

## Screenshots

UIs are saved as PNGs in [`docs/screenshots/`](docs/screenshots/) (**commit both** [`desktop-tkinter.png`](docs/screenshots/desktop-tkinter.png) and [`web-streamlit.png`](docs/screenshots/web-streamlit.png) so GitHub and clones render the table). See [`docs/screenshots/README.md`](docs/screenshots/README.md) to refresh captures.

| Desktop (Tkinter, Windows) | Web (Streamlit in browser) |
| --- | --- |
| ![Desktop app: network, QR preview, print layout](docs/screenshots/desktop-tkinter.png) | ![Streamlit WiFi QR Studio](docs/screenshots/web-streamlit.png) |

---

## Requirements

- **Python 3.10+** recommended (3.8+ may work).
- **Desktop:** [tkinter](https://docs.python.org/3/library/tkinter.html) (included with most Windows installers).
- **Dependencies:** see [`requirements-desktop.txt`](requirements-desktop.txt), [`requirements-web.txt`](requirements-web.txt), or [`requirements.txt`](requirements.txt) for the full set.

---

## Quick start (full environment)

From the repository root:

```bash
python -m venv .venv
```

**Windows (cmd/PowerShell):**

```bat
.venv\Scripts\activate
pip install -r requirements.txt
```

**macOS / Linux:**

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

`requirements.txt` pulls in [`requirements-web.txt`](requirements-web.txt), which includes the desktop libraries and the web stack.

---

## Run the desktop app (Tkinter)

**Install (desktop only):**

```bash
pip install -r requirements-desktop.txt
```

**Run (always from repo root so `shared` imports resolve):**

```bash
python desktop/wifi_qr_generator.py
```

**Linux / macOS helper** (creates `.venv` if missing, installs desktop deps, launches the app):

```bash
chmod +x run_wifi_qr.sh
./run_wifi_qr.sh
```

Saved Wi‑Fi profile auto‑fill uses **Windows `netsh`**; on other OSes you enter SSID/password manually.

---

## Run the web app (Streamlit)

**Install (web stack, includes shared libs):**

```bash
pip install -r requirements-web.txt
```

**Run the app (repo root):**

```bash
streamlit run web/streamlit_app.py
```

Default URL: [http://127.0.0.1:8501](http://127.0.0.1:8501)

**Alternative launchers (repo root):**

| Method | Command |
| --- | --- |
| Python launcher | `python scripts/run_streamlit_server.py` |
| Windows batch | `scripts\run_streamlit.bat` (uses `.venv` if present) |

**Streamlit + MLflow UI** (starts MLflow on port 5000, then Streamlit on 8501; MLflow stops when you exit Streamlit):

```bash
python scripts/run_streamlit_and_mlflow.py
```

| Windows batch | `scripts\run_streamlit_and_mlflow.bat` |

**Optional API keys (OpenAI, etc.):** copy [`web/.streamlit/secrets.toml.example`](web/.streamlit/secrets.toml.example) to `web/.streamlit/secrets.toml` and follow [Streamlit secrets](https://docs.streamlit.io/develop/concepts/connections/secrets-management) documentation.

**VS Code / Cursor:** **Run and Debug** → pick **WiFi QR · Streamlit …** (module, server script, or Streamlit+MLflow) or **WiFi QR · Desktop …** — see [`.vscode/launch.json`](.vscode/launch.json). **Tasks** → **Streamlit: Run WiFi QR Studio** is in [`.vscode/tasks.json`](.vscode/tasks.json).

---

## Build the Windows desktop executable (PyInstaller)

Produces a **folder** under `dist\WiFiQRCodeGenerator\` you can zip and ship (no Python required on the target PC).

**One step:**

```bat
build.bat
```

**Manual:**

```bat
pip install pyinstaller
pyinstaller wifi_qr_generator.spec --noconfirm --clean
```

**Output:** `dist\WiFiQRCodeGenerator\WiFiQRCodeGenerator.exe` plus bundled files. Distribute the **entire** `dist\WiFiQRCodeGenerator\` directory.

`build/` and `dist/` are build artifacts (ignored by git); remove them anytime and rebuild.

---

## Project layout

```
WiFiQRCodeGenerator/
├── shared/core.py              # Shared Wi‑Fi string, QR, PDF, netsh helpers
├── desktop/
│   ├── wifi_qr_generator.py    # Tkinter entry
│   └── assets/icon.ico         # Icon + PyInstaller data
├── web/
│   ├── streamlit_app.py
│   ├── ssid_story.py
│   ├── story_mlflow.py
│   └── .streamlit/secrets.toml.example
├── scripts/                    # run_streamlit_*.py and .bat helpers
├── docs/screenshots/           # README screenshots (PNG)
├── wifi_qr_generator.spec      # PyInstaller spec
├── build.bat
├── requirements.txt            # Full dev (includes web)
├── requirements-desktop.txt
├── requirements-web.txt
├── run_wifi_qr.sh
├── LICENSE
└── THIRD_PARTY_LICENSES.txt
```

Generated at runtime (not shipped as source): `output/` (default save folder in dev), `mlruns/` (optional MLflow), `build/` / `dist/` (PyInstaller).

---

## Usage (both apps)

1. Enter **SSID**, **password** (if any), **security** (WPA / WEP / open), and **hidden** if needed—or pick a **saved Windows profile** where supported.
2. The **QR** updates from the same payload as the PDF/print sheet.
3. **Save** the QR image or use **Print layout** → **Generate PDF** / **Print** (desktop).

---

## How it works

Payload format: `WIFI:T:<type>;S:<ssid>;P:<password>;;` with `H:true` when the network is hidden. Phone cameras and QR readers treat this as a Wi‑Fi join action.

---

## License

MIT — see [LICENSE](LICENSE). Third‑party notices: [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).
