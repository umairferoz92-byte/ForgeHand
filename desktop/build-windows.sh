#!/usr/bin/env bash
# Windows Build Script for Forgehand Growth Desktop
# Run on Windows with Git Bash / WSL / MSYS2, or use build-windows.ps1 for native PowerShell

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DESKTOP_DIR="$PROJECT_ROOT/desktop"
BUILD_DIR="$DESKTOP_DIR/build/windows"
DIST_DIR="$DESKTOP_DIR/dist/windows"

echo "=== Forgehand Growth Desktop - Windows Build ==="
echo "Project root: $PROJECT_ROOT"
echo "Desktop dir: $DESKTOP_DIR"
echo "Build dir: $BUILD_DIR"
echo "Dist dir: $DIST_DIR"

# Clean previous builds
rm -rf "$BUILD_DIR" "$DIST_DIR"
mkdir -p "$BUILD_DIR" "$DIST_DIR"

# Create virtual environment
echo "Creating virtual environment..."
python -m venv "$BUILD_DIR/venv"
source "$BUILD_DIR/venv/Scripts/activate"

# Install Python dependencies
echo "Installing Python dependencies..."
pip install --upgrade pip setuptools wheel
pip install -e "$PROJECT_ROOT"  # forgehand-growth
pip install -e "$DESKTOP_DIR"   # forgehand-growth-desktop
pip install pyinstaller

# Build with PyInstaller
echo "Building with PyInstaller..."
cd "$DESKTOP_DIR"
"$BUILD_DIR/venv/Scripts/pyinstaller" \
    --clean \
    --distpath "$BUILD_DIR/dist" \
    --workpath "$BUILD_DIR/work" \
    --specpath "$BUILD_DIR" \
    --windowed \
    --icon="$DESKTOP_DIR/src/forgehand_growth_desktop/icons/forgehand.svg" \
    --name="Forgehand Growth" \
    --add-data="$DESKTOP_DIR/src/forgehand_growth_desktop/qml;forgehand_growth_desktop/qml" \
    --add-data="$DESKTOP_DIR/src/forgehand_growth_desktop/icons;forgehand_growth_desktop/icons" \
    --hidden-import=forgehand_growth \
    --hidden-import=forgehand_growth.analytics \
    --hidden-import=forgehand_growth.campaigns \
    --hidden-import=forgehand_growth.cli \
    --hidden-import=forgehand_growth.developer \
    --hidden-import=forgehand_growth.growth_engine \
    --hidden-import=forgehand_growth.niche_strategies \
    --hidden-import=forgehand_growth.security \
    --hidden-import=forgehand_growth.social_accounts \
    --hidden-import=forgehand_warden \
    --hidden-import=forgehand_warden.db \
    "$DESKTOP_DIR/src/forgehand_growth_desktop/main.py"

# Create installer using NSIS (if available)
if command -v makensis &> /dev/null; then
    echo "Creating NSIS installer..."
    cat > "$BUILD_DIR/installer.nsi" << 'EOF'
; Forgehand Growth NSIS Installer Script
!include "MUI2.nsh"

Name "Forgehand Growth"
OutFile "Forgehand-Growth-0.1.0-windows-installer.exe"
InstallDir "$PROGRAMFILES64\Forgehand Growth"
InstallDirRegKey HKCU "Software\Forgehand Growth" ""
RequestExecutionLevel admin

!define MUI_ABORTWARNING
!define MUI_ICON "${NSISDIR}\Contrib\Graphics\Icons\modern-install.ico"
!define MUI_UNICON "${NSISDIR}\Contrib\Graphics\Icons\modern-uninstall.ico"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_WELCOME
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH

Section "MainSection" SEC01
    SetOutPath "$INSTDIR"
    File /r "dist\Forgehand Growth\*"
    
    CreateDirectory "$SMPROGRAMS\Forgehand Growth"
    CreateShortcut "$SMPROGRAMS\Forgehand Growth\Forgehand Growth.lnk" "$INSTDIR\Forgehand Growth.exe"
    CreateShortcut "$DESKTOP\Forgehand Growth.lnk" "$INSTDIR\Forgehand Growth.exe"
    
    WriteRegStr HKCU "Software\Forgehand Growth" "" $INSTDIR
    WriteUninstaller "$INSTDIR\Uninstall.exe"
SectionEnd

Section "Uninstall"
    Delete "$INSTDIR\*"
    RMDir /r "$INSTDIR"
    Delete "$SMPROGRAMS\Forgehand Growth\Forgehand Growth.lnk"
    Delete "$DESKTOP\Forgehand Growth.lnk"
    RMDir "$SMPROGRAMS\Forgehand Growth"
    DeleteRegKey HKCU "Software\Forgehand Growth"
SectionEnd
EOF
    cd "$BUILD_DIR"
    makensis installer.nsi
    cp installer.exe "$DIST_DIR/Forgehand-Growth-0.1.0-windows-installer.exe"
fi

# Create portable ZIP
echo "Creating portable ZIP..."
cd "$BUILD_DIR/dist"
zip -r "$DIST_DIR/Forgehand-Growth-0.1.0-windows-portable.zip" "Forgehand Growth"

# Verify
if [ -f "$DIST_DIR/Forgehand-Growth-0.1.0-windows-portable.zip" ]; then
    echo "✅ Build successful!"
    echo "Portable ZIP: $DIST_DIR/Forgehand-Growth-0.1.0-windows-portable.zip"
    if [ -f "$DIST_DIR/Forgehand-Growth-0.1.0-windows-installer.exe" ]; then
        echo "NSIS Installer: $DIST_DIR/Forgehand-Growth-0.1.0-windows-installer.exe"
    fi
    ls -lh "$DIST_DIR/"
else
    echo "❌ Build failed!"
    exit 1
fi