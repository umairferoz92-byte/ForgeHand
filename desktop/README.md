# Forgehand Growth Desktop

Cross-platform desktop application for the Forgehand Growth Engine, built with **PyQt6** and **Qt Quick (QML)**.

## Features

- 🎯 **Niche Strategy Browser** - Browse all available growth niches and their strategies
- 📋 **Execution Plan Generator** - Generate customized execution plans with budget & timeline
- 🏥 **Health Check (Healer)** - Run system diagnostics across all 6 subsystems
- 🌙 **Native Dark Theme** - Catppuccin Mocha inspired color scheme
- 📦 **Cross-Platform** - Native apps for Linux (AppImage), macOS (DMG), Windows (ZIP + NSIS installer)

## Architecture

```
desktop/
├── src/forgehand_growth_desktop/
│   ├── main.py              # Python backend (QObject for QML)
│   ├── qml/Main.qml         # Qt Quick UI
│   ├── icons/               # SVG icons
│   └── resources.qrc        # Qt resource file
├── build-linux.sh           # Linux AppImage builder
├── build-macos.sh           # macOS DMG builder
├── build-windows.sh         # Windows ZIP builder (bash)
├── build-windows.ps1        # Windows builder (PowerShell)
├── build-all.sh             # Auto-detect platform builder
├── forgehand-growth.spec    # PyInstaller spec
└── pyproject.toml           # Package config
```

## Quick Start (Development)

```bash
cd forgehand-growth/desktop

# Install dependencies
pip install -e ..          # forgehand-growth
pip install -e .           # this package
pip install PyQt6

# Run development version
python -m forgehand_growth_desktop
```

## Building for Distribution

### Linux (AppImage)
```bash
./build-linux.sh
# Output: dist/linux/Forgehand-Growth-0.1.0-x86_64.AppImage
```

**Requirements:** Ubuntu 22.04+, python3.12, qt6, patchelf, appimagetool

### macOS (DMG + ZIP)
```bash
./build-macos.sh
# Output: dist/macos/Forgehand-Growth-0.1.0-macos.dmg
#         dist/macos/Forgehand-Growth-0.1.0-macos.zip
```

**Requirements:** macOS 12+, Homebrew, python@3.12, qt6, create-dmg

### Windows (Portable ZIP + NSIS Installer)
```bash
# Option 1: PowerShell (native)
./build-windows.ps1

# Option 2: Git Bash / WSL
./build-windows.sh
# Output: dist/windows/Forgehand-Growth-0.1.0-windows-portable.zip
#         dist/windows/Forgehand-Growth-0.1.0-windows-installer.exe (if NSIS installed)
```

**Requirements:** Windows 10/11, Python 3.12+, NSIS (optional, for .exe installer)

## Backend API (Exposed to QML)

| Method | Description |
|--------|-------------|
| `load_niches()` | Load all niche strategies |
| `load_strategy(niche_id)` | Load detailed strategy for a niche |
| `generate_plan(niche_id, budget_usd, weeks)` | Generate execution plan |
| `run_healer()` | Run health check on all subsystems |

## Signals (Backend → QML)

| Signal | Payload |
|--------|---------|
| `nichesLoaded(list)` | `[{id, name, available, phases}, ...]` |
| `strategyLoaded(dict)` | `{name, niche, phases: [{name, duration_weeks, description, tactics}, ...]}` |
| `planGenerated(dict)` | `{tactics_count, milestones_count, budget, milestones, tactics}` |
| `healerResult(dict)` | `{healthy, results: {subsystem: {status, error}}}` |
| `errorOccurred(str)` | Error message |

## UI Screens

1. **Welcome** - Landing page with quick actions
2. **Sidebar** - Filterable list of niches (left panel)
3. **Strategy View** - Phases & tactics for selected niche
4. **Plan Generator** - Budget/weeks input → execution plan
5. **Plan View** - Tabs for Milestones & Tactics
6. **Healer Dialog** - Health check results with status indicators

## Theming

Colors follow **Catppuccin Mocha**:
- Base: `#1e1e2e`
- Surface: `#181825`
- Overlay: `#313244`
- Text: `#cdd6f4`
- Muted: `#6c7086`
- Accent (Blue): `#89b4fa`
- Success (Green): `#a6e3a1`
- Warning (Yellow): `#fab387`
- Error (Red): `#f38ba8`
- Pink: `#f5c2e7`

## CI/CD Integration

Add to `.github/workflows/desktop-build.yml`:

```yaml
jobs:
  build-linux:
    runs-on: ubuntu-22.04
    steps:
      - uses: actions/checkout@v4
      - name: Build Linux AppImage
        run: ./desktop/build-linux.sh
      - uses: actions/upload-artifact@v4
        with:
          name: linux-appimage
          path: desktop/dist/linux/*.AppImage

  build-macos:
    runs-on: macos-13
    steps:
      - uses: actions/checkout@v4
      - name: Build macOS DMG
        run: ./desktop/build-macos.sh
      - uses: actions/upload-artifact@v4
        with:
          name: macos-dmg
          path: desktop/dist/macos/*.dmg

  build-windows:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - name: Build Windows
        run: .\desktop\build-windows.ps1
      - uses: actions/upload-artifact@v4
        with:
          name: windows-zip
          path: desktop/dist/windows/*.zip
```

## License

MIT - Same as forgehand-growth