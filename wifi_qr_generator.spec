# -*- mode: python ; coding: utf-8 -*-

import os

# SPECPATH is the directory containing this .spec file (project root when the spec lives there).
_project_root = os.path.abspath(SPECPATH)

a = Analysis(
    ['desktop/wifi_qr_generator.py'],
    pathex=[_project_root],
    binaries=[],
    datas=[
        ('desktop/assets/icon.ico', 'assets'),
        ('LICENSE', '.'),
        ('THIRD_PARTY_LICENSES.txt', '.'),
    ],
    hiddenimports=['shared', 'shared.core'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='WiFiQRCodeGenerator',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon='desktop/assets/icon.ico',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='WiFiQRCodeGenerator',
)
