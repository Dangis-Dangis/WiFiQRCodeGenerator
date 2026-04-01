WiFi QR Code Generator
======================

Generate scannable QR codes for Wi-Fi networks. Guests scan with a phone camera
to connect—no app required on their side.

You can run the app in two ways:

  • Web UI (Streamlit) — modern browser interface, cross-platform for manual entry
  • Desktop UI (Tkinter) — Windows-focused; includes saved-profile auto-fill


FEATURES
--------

  • Live QR preview as you enter network details
  • Auto-fill from saved Wi-Fi profiles (Windows only; uses netsh)
  • Print layout: copies per page (1/2/4/6/9), portrait/landscape, labels,
    instruction line, cut lines; PDF export and print
  • Save QR as PNG; print layouts as PDF (ReportLab)
  • WPA/WPA2, WEP, and open networks; hidden SSID support
  • Desktop app: fullscreen (F11), Escape to exit fullscreen


RUN THE STREAMLIT APP (RECOMMENDED FOR A MODERN UI)
---------------------------------------------------

  1. Python 3.8+ recommended.

  2. Create a venv and install dependencies:

       python -m venv .venv
       .venv\Scripts\activate          (Windows)
       source .venv/bin/activate       (macOS / Linux)

       pip install -r requirements.txt

  3. Start the app:

       streamlit run streamlit_app.py

  4. Open the URL shown in the terminal (usually http://localhost:8501).

  Saved-profile dropdown works when you run Streamlit on Windows. On Linux or
  macOS, enter SSID and password manually; QR and PDF features still work.


RUN THE DESKTOP APP (TKINTER)
-----------------------------

  python wifi_qr_generator.py

  Requires tkinter (usually included with Python on Windows).


PRE-BUILT WINDOWS EXE
-----------------------

If you have a release build, extract the zip and run WiFiQRCodeGenerator.exe.
No Python install needed on the target machine.


BUILD A STANDALONE EXE (WINDOWS)
--------------------------------

  build.bat

  Or manually:

       pip install pyinstaller
       pyinstaller wifi_qr_generator.spec --noconfirm --clean

  Output: dist\WiFiQRCodeGenerator\

  Zip the entire dist\WiFiQRCodeGenerator\ folder for distribution.


USAGE (QUICK)
-------------

  1. Pick a saved network (Windows) or type SSID and password yourself.
  2. Set security (WPA/WPA2, WEP, or Open) and Hidden if needed.
  3. Download PNG and/or configure print layout and download/open/print PDF.

  Streamlit: use the on-screen buttons. Desktop: Save Image, Generate PDF,
  Print Directly.


KEYBOARD (DESKTOP APP ONLY)
---------------------------

  F11       Toggle fullscreen
  Escape    Exit fullscreen


PROJECT FILES (MAIN)
--------------------

  streamlit_app.py      Streamlit front end (WiFi QR Studio)
  wifi_qr_core.py       Shared QR/PDF/network logic
  wifi_qr_generator.py  Tkinter desktop application
  wifi_qr_generator.spec PyInstaller spec
  build.bat             Build script for the Windows exe
  requirements.txt      pip dependencies
  output/               Default output folder (created automatically)


REQUIREMENTS (PIP)
------------------

  qrcode[pil], Pillow, reportlab, streamlit

  Tkinter is from the Python standard library on Windows.


HOW IT WORKS
------------

  Credentials are encoded as:

    WIFI:T:<type>;S:<ssid>;P:<password>;;

  Phones recognise this when scanned with the camera or a QR reader.


LICENSE
-------

  MIT License. See LICENSE.

  Third-party notices: THIRD_PARTY_LICENSES.txt


© 2026 Dan O'Donovan
