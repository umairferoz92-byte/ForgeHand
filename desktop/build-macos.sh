#!/usr/bin/env bash
# macOS Build Script for Forgehand Growth Desktop
# Run on macOS 12+ (Monterey or later)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DESKTOP_DIR="$PROJECT_ROOT/desktop"
BUILD_DIR="$DESKTOP_DIR/build/macos"
DIST_DIR="$DESKTOP_DIR/dist/macos"

echo "=== Forgehand Growth Desktop - macOS Build ==="
echo "Project root: $PROJECT_ROOT"
echo "Desktop dir: $DESKTOP_DIR"
echo "Build dir: $BUILD_DIR"
echo "Dist dir: $DIST_DIR"

# Clean previous builds
rm -rf "$BUILD_DIR" "$DIST_DIR"
mkdir -p "$BUILD_DIR" "$DIST_DIR"

# Check for Xcode command line tools
if ! xcode-select -p &> /dev/null; then
    echo "Installing Xcode command line tools..."
    xcode-select --install
    echo "Please complete Xcode tools installation and re-run this script."
    exit 1
fi

# Install Homebrew if not present
if ! command -v brew &> /dev/null; then
    echo "Installing Homebrew..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
fi

# Install dependencies via Homebrew
echo "Installing dependencies..."
brew install python@3.12 qt6 pyinstaller create-dmg

# Create virtual environment
echo "Creating virtual environment..."
python3.12 -m venv "$BUILD_DIR/venv"
source "$BUILD_DIR/venv/bin/activate"

# Install Python dependencies
echo "Installing Python dependencies..."
pip install --upgrade pip setuptools wheel
pip install -e "$PROJECT_ROOT"  # forgehand-growth
pip install -e "$DESKTOP_DIR"   # forgehand-growth-desktop

# Build with PyInstaller
echo "Building with PyInstaller..."
cd "$DESKTOP_DIR"
"$BUILD_DIR/venv/bin/pyinstaller" \
    --clean \
    --distpath "$BUILD_DIR/dist" \
    --workpath "$BUILD_DIR/work" \
    --specpath "$BUILD_DIR" \
    --windowed \
    --icon="$DESKTOP_DIR/src/forgehand_growth_desktop/icons/forgehand.svg" \
    --name="Forgehand Growth" \
    --add-data="$DESKTOP_DIR/src/forgehand_growth_desktop/qml:forgehand_growth_desktop/qml" \
    --add-data="$DESKTOP_DIR/src/forgehand_growth_desktop/icons:forgehand_growth_desktop/icons" \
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

# Create .app bundle structure
APP_DIR="$BUILD_DIR/dist/Forgehand Growth.app"
echo "App bundle: $APP_DIR"

# Create DMG
echo "Creating DMG..."
create-dmg \
    --volname "Forgehand Growth" \
    --volicon "$DESKTOP_DIR/src/forgehand_growth_desktop/icons/forgehand.svg" \
    --window-pos 200 120 \
    --window-size 600 400 \
    --icon-size 100 \
    --icon "Forgehand Growth.app" 150 190 \
    --hide-extension "Forgehand Growth.app" \
    --app-drop-link 450 190 \
    "$DIST_DIR/Forgehand-Growth-0.1.0-macos.dmg" \
    "$BUILD_DIR/dist/"

# Also create a zip for distribution
echo "Creating ZIP archive..."
cd "$BUILD_DIR/dist"
zip -r "$DIST_DIR/Forgehand-Growth-0.1.0-macos.zip" "Forgehand Growth.app"

# Verify
if [ -f "$DIST_DIR/Forgehand-Growth-0.1.0-macos.dmg" ]; then
    echo "✅ Build successful!"
    echo "DMG: $DIST_DIR/Forgehand-Growth-0.1.0-macos.dmg"
    echo "ZIP: $DIST_DIR/Forgehand-Growth-0.1.0-macos.zip"
    ls -lh "$DIST_DIR/"
else
    echo "❌ Build failed!"
    exit 1
fi