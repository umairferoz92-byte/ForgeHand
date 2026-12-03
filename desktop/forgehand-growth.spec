# -*- mode: python ; coding: utf-8 -*-

import sys
import os
from pathlib import Path

# Get the desktop source directory - use current working directory
DESKTOP_SRC = Path.cwd() / "src" / "forgehand_growth_desktop"
QML_DIR = DESKTOP_SRC / "qml"
ICONS_DIR = DESKTOP_SRC / "icons"

# Data files to include
datas = [
    (str(QML_DIR), "forgehand_growth_desktop/qml"),
    (str(ICONS_DIR), "forgehand_growth_desktop/icons"),
]

# Hidden imports for forgehand_growth modules
hiddenimports = [
    "forgehand_growth",
    "forgehand_growth.analytics",
    "forgehand_growth.campaigns",
    "forgehand_growth.cli",
    "forgehand_growth.developer",
    "forgehand_growth.growth_engine",
    "forgehand_growth.niche_strategies",
    "forgehand_growth.security",
    "forgehand_growth.social_accounts",
    "forgehand_warden",
    "forgehand_warden.db",
    "sqlite3",
    "json",
    "pathlib",
    "tempfile",
    "shutil",
]

# Main script
main_script = str(DESKTOP_SRC / "main.py")

# Icon
icon_path = str(ICONS_DIR / "forgehand.svg")

a = Analysis(
    [main_script],
    pathex=[str(DESKTOP_SRC.parent)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=None)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="forgehand-growth",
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
    icon=icon_path if sys.platform != "linux" else None,
)