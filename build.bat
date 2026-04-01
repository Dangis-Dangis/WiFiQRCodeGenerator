@echo off
setlocal

echo === WiFi QR Code Generator - Build ===
echo.

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH.
    pause
    exit /b 1
)

echo Installing / updating build dependencies...
pip install pyinstaller --quiet
if %errorlevel% neq 0 (
    echo ERROR: Failed to install PyInstaller.
    pause
    exit /b 1
)

echo.
echo Building executable...
pyinstaller wifi_qr_generator.spec --noconfirm --clean
if %errorlevel% neq 0 (
    echo ERROR: Build failed.
    pause
    exit /b 1
)

echo.
echo === Build complete ===
echo Output: dist\WiFiQRCodeGenerator\WiFiQRCodeGenerator.exe
echo.
echo You can distribute the entire dist\WiFiQRCodeGenerator folder as a zip.
pause
