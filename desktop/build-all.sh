#!/usr/bin/env bash
# Master Build Script - Builds for all platforms
# Run on Linux (builds Linux AppImage)
# For macOS/Windows, run their respective scripts on those platforms

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLATFORM="$(uname -s)"

echo "=== Forgehand Growth Desktop - Multi-Platform Build ==="
echo "Platform: $PLATFORM"

case "$PLATFORM" in
    Linux)
        echo "Building for Linux..."
        exec "$SCRIPT_DIR/build-linux.sh"
        ;;
    Darwin)
        echo "Building for macOS..."
        exec "$SCRIPT_DIR/build-macos.sh"
        ;;
    CYGWIN*|MINGW*|MSYS*)
        echo "Building for Windows..."
        exec "$SCRIPT_DIR/build-windows.sh"
        ;;
    *)
        echo "Unknown platform: $PLATFORM"
        echo "Available build scripts:"
        echo "  Linux:   ./build-linux.sh   (creates AppImage)"
        echo "  macOS:   ./build-macos.sh   (creates DMG + ZIP)"
        echo "  Windows: ./build-windows.sh (creates portable ZIP + NSIS installer)"
        echo "  Windows (PowerShell): ./build-windows.ps1"
        exit 1
        ;;
esac