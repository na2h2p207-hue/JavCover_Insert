# -*- mode: python ; coding: utf-8 -*-
# NOTE: Update paths below to match your local project directory before building.
import os
import platform
PROJ_DIR = os.path.dirname(os.path.dirname(SPECPATH))  # resolves to project root

# pythonnet/clr_loader are only needed for the Windows EdgeChromium (WebView2)
# backend. On macOS pywebview uses the native WebKit backend (pyobjc) instead.
_backend_imports = ['clr_loader', 'pythonnet'] if platform.system() == "Windows" else []

a = Analysis(
    [os.path.join(PROJ_DIR, 'JavCover_WebView.py')],
    pathex=[os.path.join(PROJ_DIR, 'rename')],
    binaries=[],
    datas=[
        (os.path.join(SPECPATH, '..', 'icon.ico'), '.'),
        (os.path.join(PROJ_DIR, 'gui'), 'gui'),
    ],
    hiddenimports=['rename_movies', 'manual_fix', 'cloudscraper', 'mutagen', 'PIL', 'webview'] + _backend_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='JavCover',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[os.path.join(SPECPATH, '..', 'icon.ico')],
)
