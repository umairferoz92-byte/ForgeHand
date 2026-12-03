#!/usr/bin/env bash
# Linux AppImage Build Script for Forgehand Growth Desktop (Arch Linux / Omarchy)
# Uses system Python and Qt6 packages via pacman

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DESKTOP_DIR="$PROJECT_ROOT/desktop"
BUILD_DIR="$DESKTOP_DIR/build/linux"
DIST_DIR="$DESKTOP_DIR/dist/linux"

echo "=== Forgehand Growth Desktop - Linux AppImage Build (Arch) ==="
echo "Project root: $PROJECT_ROOT"
echo "Desktop dir: $DESKTOP_DIR"
echo "Build dir: $BUILD_DIR"
echo "Dist dir: $DIST_DIR"

# Clean previous builds
rm -rf "$BUILD_DIR" "$DIST_DIR"
mkdir -p "$BUILD_DIR" "$DIST_DIR"

# Check system dependencies
echo "Checking system dependencies..."
for cmd in python3 patchelf appimagetool; do
    if ! command -v "$cmd" &> /dev/null; then
        echo "❌ Missing: $cmd"
        echo "Install with: sudo pacman -S python patchelf"
        echo "For appimagetool, download from: https://github.com/AppImage/AppImageKit/releases"
        exit 1
    fi
done

# Check Python packages using the project venv
echo "Checking Python packages..."
if [ -f "$PROJECT_ROOT/.venv/bin/python" ]; then
    "$PROJECT_ROOT/.venv/bin/python" -c "import PyQt6" 2>/dev/null && \
    "$PROJECT_ROOT/.venv/bin/pyinstaller" --version >/dev/null 2>&1 && \
    echo "✅ Using project venv with PyQt6 and PyInstaller" || {
        echo "❌ Project venv missing packages. Install with:"
        echo "  $PROJECT_ROOT/.venv/bin/pip install pyinstaller"
        echo "  (PyQt6 should be available via system package symlink)"
        exit 1
    }
else
    echo "❌ Project venv not found at $PROJECT_ROOT/.venv"
    exit 1
fi

# Build with PyInstaller using project venv
echo "Building with PyInstaller..."
cd "$DESKTOP_DIR"
"$PROJECT_ROOT/.venv/bin/pyinstaller" \
    --clean \
    --distpath "$BUILD_DIR/dist" \
    --workpath "$BUILD_DIR/work" \
    forgehand-growth.spec

# Create AppDir structure
echo "Creating AppDir..."
APPDIR="$BUILD_DIR/AppDir"
mkdir -p "$APPDIR/usr/bin"
mkdir -p "$APPDIR/usr/share/applications"
mkdir -p "$APPDIR/usr/share/icons/hicolor/256x256/apps"
mkdir -p "$APPDIR/usr/share/metainfo"

# Copy built executable
cp "$BUILD_DIR/dist/forgehand-growth" "$APPDIR/usr/bin/"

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
Categories=Development;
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
exec "$HERE/usr/bin/forgehand-growth" "$@"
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

# Build AppImage
echo "Building AppImage..."
ARCH=x86_64 appimagetool "$APPDIR" "$DIST_DIR/Forgehand-Growth-0.1.0-x86_64.AppImage"

# Verify
if [ -f "$DIST_DIR/Forgehand-Growth-0.1.0-x86_64.AppImage" ]; then
    echo "✅ Build successful!"
    echo "AppImage: $DIST_DIR/Forgehand-Growth-0.1.0-x86_64.AppImage"
    ls -lh "$DIST_DIR/"
else
    echo "❌ Build failed!"
    exit 1
fi