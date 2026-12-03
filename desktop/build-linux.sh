#!/usr/bin/env bash
# Linux AppImage Build Script for Forgehand Growth Desktop
# Run on Ubuntu 22.04+ or similar

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DESKTOP_DIR="$PROJECT_ROOT/desktop"
BUILD_DIR="$DESKTOP_DIR/build/linux"
DIST_DIR="$DESKTOP_DIR/dist/linux"

echo "=== Forgehand Growth Desktop - Linux AppImage Build ==="
echo "Project root: $PROJECT_ROOT"
echo "Desktop dir: $DESKTOP_DIR"
echo "Build dir: $BUILD_DIR"
echo "Dist dir: $DIST_DIR"

# Clean previous builds
rm -rf "$BUILD_DIR" "$DIST_DIR"
mkdir -p "$BUILD_DIR" "$DIST_DIR"

# Install dependencies
echo "Installing system dependencies..."
sudo apt-get update -qq
sudo apt-get install -y -qq \
    python3.12 python3.12-venv python3.12-dev \
    libqt6core6 libqt6gui6 libqt6widgets6 libqt6qml6 libqt6quick6 \
    qt6-base-dev qt6-declarative-dev \
    patchelf \
    desktop-file-utils \
    appimagetool || true

# Create virtual environment
echo "Creating virtual environment..."
python3.12 -m venv "$BUILD_DIR/venv"
source "$BUILD_DIR/venv/bin/activate"

# Install Python dependencies
echo "Installing Python dependencies..."
pip install --upgrade pip setuptools wheel
pip install -e "$PROJECT_ROOT"  # forgehand-growth
pip install -e "$DESKTOP_DIR"   # forgehand-growth-desktop
pip install pyinstaller

# Build with PyInstaller
echo "Building with PyInstaller..."
cd "$DESKTOP_DIR"
"$BUILD_DIR/venv/bin/pyinstaller" \
    --clean \
    --distpath "$BUILD_DIR/dist" \
    --workpath "$BUILD_DIR/work" \
    --specpath "$BUILD_DIR" \
    forgehand-growth.spec

# Create AppDir structure
echo "Creating AppDir..."
APPDIR="$BUILD_DIR/AppDir"
mkdir -p "$APPDIR/usr/bin"
mkdir -p "$APPDIR/usr/share/applications"
mkdir -p "$APPDIR/usr/share/icons/hicolor/256x256/apps"
mkdir -p "$APPDIR/usr/share/metainfo"

# Copy built executable
cp -r "$BUILD_DIR/dist/forgehand-growth" "$APPDIR/usr/bin/"

# Create desktop file
cat > "$APPDIR/usr/share/applications/forgehand-growth.desktop" << 'EOF'
[Desktop Entry]
Type=Application
Name=Forgehand Growth
GenericName=Growth Engine
Comment=Forgehand Growth Engine Desktop App
Exec=forgehand-growth
Icon=forgehand-growth
Terminal=false
Categories=Development;Business;
StartupNotify=true
EOF

# Copy icon (convert SVG to PNG for AppImage)
cd "$DESKTOP_DIR/src/forgehand_growth_desktop/icons"
if command -v rsvg-convert &> /dev/null; then
    rsvg-convert -w 256 -h 256 forgehand.svg -o "$APPDIR/usr/share/icons/hicolor/256x256/apps/forgehand-growth.png"
else
    cp forgehand.svg "$APPDIR/usr/share/icons/hicolor/256x256/apps/forgehand-growth.svg"
fi

# Create AppRun entry point
cat > "$APPDIR/AppRun" << 'EOF'
#!/bin/bash
HERE="$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"
export PATH="$HERE/usr/bin:$PATH"
export LD_LIBRARY_PATH="$HERE/usr/lib:$HERE/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH"
export QT_PLUGIN_PATH="$HERE/usr/lib/qt6/plugins:$QT_PLUGIN_PATH"
export QML2_IMPORT_PATH="$HERE/usr/lib/qt6/qml:$QML2_IMPORT_PATH"
exec "$HERE/usr/bin/forgehand-growth/forgehand-growth" "$@"
EOF
chmod +x "$APPDIR/AppRun"

# Copy desktop file and icon to AppDir root (required by appimagetool)
cp "$APPDIR/usr/share/applications/forgehand-growth.desktop" "$APPDIR/"
cp "$APPDIR/usr/share/icons/hicolor/256x256/apps/forgehand-growth.png" "$APPDIR/forgehand-growth.png" 2>/dev/null || \
cp "$APPDIR/usr/share/icons/hicolor/256x256/apps/forgehand-growth.svg" "$APPDIR/forgehand-growth.svg"

# Create AppStream metadata
cat > "$APPDIR/usr/share/metainfo/forgehand-growth.metainfo.xml" << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<component type="desktop-application">
  <id>forgehand-growth</id>
  <name>Forgehand Growth</name>
  <summary>Growth Engine Desktop App</summary>
  <description>
    <p>Forgehand Growth Engine - Cross-platform desktop application for managing growth strategies.</p>
  </description>
  <project_license>MIT</project_license>
  <url type="homepage">https://github.com/forgehand/forgehand-growth</url>
  <launchable type="desktop-id">forgehand-growth.desktop</launchable>
  <provides>
    <binary>forgehand-growth</binary>
  </provides>
  <screenshots>
    <screenshot type="default">
      <image>https://github.com/forgehand/forgehand-growth/raw/main/assets/screenshot.png</image>
    </screenshot>
  </screenshots>
  <releases>
    <release version="0.1.0" date="2026-11-28">
      <description>Initial release</description>
    </release>
  </releases>
</component>
EOF

# Download appimagetool if not available
if ! command -v appimagetool &> /dev/null; then
    echo "Downloading appimagetool..."
    wget -q "https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage" -O "$BUILD_DIR/appimagetool"
    chmod +x "$BUILD_DIR/appimagetool"
    APPIMAGETOOL="$BUILD_DIR/appimagetool"
else
    APPIMAGETOOL="appimagetool"
fi

# Build AppImage
echo "Building AppImage..."
ARCH=x86_64 "$APPIMAGETOOL" "$APPDIR" "$DIST_DIR/Forgehand-Growth-0.1.0-x86_64.AppImage"

# Verify
if [ -f "$DIST_DIR/Forgehand-Growth-0.1.0-x86_64.AppImage" ]; then
    echo "✅ Build successful!"
    echo "AppImage: $DIST_DIR/Forgehand-Growth-0.1.0-x86_64.AppImage"
    ls -lh "$DIST_DIR/"
else
    echo "❌ Build failed!"
    exit 1
fi