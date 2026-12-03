<# 
.SYNOPSIS
    Build Forgehand Growth Desktop for Windows (PowerShell native)

.DESCRIPTION
    Creates a portable ZIP and NSIS installer for Windows distribution.
    Run in PowerShell 5.1+ or PowerShell 7+ on Windows 10/11.

.NOTES
    Requires: Python 3.12+, NSIS (optional, for installer)
#>

param(
    [string]$ProjectRoot = (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)),
    [string]$DesktopDir = Join-Path $ProjectRoot "desktop",
    [string]$BuildDir = Join-Path $DesktopDir "build\windows",
    [string]$DistDir = Join-Path $DesktopDir "dist\windows"
)

Write-Host "=== Forgehand Growth Desktop - Windows Build (PowerShell) ===" -ForegroundColor Cyan
Write-Host "Project root: $ProjectRoot"
Write-Host "Desktop dir: $DesktopDir"
Write-Host "Build dir: $BuildDir"
Write-Host "Dist dir: $DistDir"

# Clean previous builds
if (Test-Path $BuildDir) { Remove-Item -Recurse -Force $BuildDir }
if (Test-Path $DistDir) { Remove-Item -Recurse -Force $DistDir }
New-Item -ItemType Directory -Force -Path $BuildDir, $DistDir | Out-Null

# Check Python
$python = "python"
if (-not (Get-Command $python -ErrorAction SilentlyContinue)) {
    $python = "python3"
}
if (-not (Get-Command $python -ErrorAction SilentlyContinue)) {
    Write-Error "Python not found. Install Python 3.12+ from python.org"
    exit 1
}

# Create virtual environment
Write-Host "Creating virtual environment..." -ForegroundColor Yellow
& $python -m venv "$BuildDir\venv"
$venvPython = "$BuildDir\venv\Scripts\python.exe"
$venvPip = "$BuildDir\venv\Scripts\pip.exe"

# Install dependencies
Write-Host "Installing Python dependencies..." -ForegroundColor Yellow
& $venvPip install --upgrade pip setuptools wheel
& $venvPip install -e $ProjectRoot
& $venvPip install -e $DesktopDir
& $venvPip install pyinstaller

# Build with PyInstaller
Write-Host "Building with PyInstaller..." -ForegroundColor Yellow
$pyinstaller = "$BuildDir\venv\Scripts\pyinstaller.exe"
$mainPy = Join-Path $DesktopDir "src\forgehand_growth_desktop\main.py"
$iconPath = Join-Path $DesktopDir "src\forgehand_growth_desktop\icons\forgehand.svg"
$qmlDir = Join-Path $DesktopDir "src\forgehand_growth_desktop\qml"
$iconsDir = Join-Path $DesktopDir "src\forgehand_growth_desktop\icons"

& $pyinstaller `
    --clean `
    --distpath "$BuildDir\dist" `
    --workpath "$BuildDir\work" `
    --specpath "$BuildDir" `
    --windowed `
    --icon="$iconPath" `
    --name="Forgehand Growth" `
    --add-data="$qmlDir;forgehand_growth_desktop/qml" `
    --add-data="$iconsDir;forgehand_growth_desktop/icons" `
    --hidden-import=forgehand_growth `
    --hidden-import=forgehand_growth.analytics `
    --hidden-import=forgehand_growth.campaigns `
    --hidden-import=forgehand_growth.cli `
    --hidden-import=forgehand_growth.developer `
    --hidden-import=forgehand_growth.growth_engine `
    --hidden-import=forgehand_growth.niche_strategies `
    --hidden-import=forgehand_growth.security `
    --hidden-import=forgehand_growth.social_accounts `
    --hidden-import=forgehand_warden `
    --hidden-import=forgehand_warden.db `
    $mainPy

# Create portable ZIP
Write-Host "Creating portable ZIP..." -ForegroundColor Yellow
$distApp = "$BuildDir\dist\Forgehand Growth"
if (Test-Path $distApp) {
    Compress-Archive -Path "$distApp\*" -DestinationPath "$DistDir\Forgehand-Growth-0.1.0-windows-portable.zip" -Force
    Write-Host "Portable ZIP: $DistDir\Forgehand-Growth-0.1.0-windows-portable.zip" -ForegroundColor Green
} else {
    Write-Error "Build output not found at $distApp"
    exit 1
}

# Create NSIS installer (if NSIS is installed)
$nsisPath = "C:\Program Files (x86)\NSIS\makensis.exe"
if (Test-Path $nsisPath) {
    Write-Host "Creating NSIS installer..." -ForegroundColor Yellow
    
    $nsiScript = @"
; Forgehand Growth NSIS Installer Script
!include "MUI2.nsh"

Name "Forgehand Growth"
OutFile "$DistDir\Forgehand-Growth-0.1.0-windows-installer.exe"
InstallDir "\$PROGRAMFILES64\Forgehand Growth"
InstallDirRegKey HKCU "Software\Forgehand Growth" ""
RequestExecutionLevel admin

!define MUI_ABORTWARNING
!define MUI_ICON "\$NSISDIR\Contrib\Graphics\Icons\modern-install.ico"
!define MUI_UNICON "\$NSISDIR\Contrib\Graphics\Icons\modern-uninstall.ico"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_WELCOME
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH

Section "MainSection" SEC01
    SetOutPath "\$INSTDIR"
    File /r "$BuildDir\dist\Forgehand Growth\*"
    
    CreateDirectory "\$SMPROGRAMS\Forgehand Growth"
    CreateShortcut "\$SMPROGRAMS\Forgehand Growth\Forgehand Growth.lnk" "\$INSTDIR\Forgehand Growth.exe"
    CreateShortcut "\$DESKTOP\Forgehand Growth.lnk" "\$INSTDIR\Forgehand Growth.exe"
    
    WriteRegStr HKCU "Software\Forgehand Growth" "" \$INSTDIR
    WriteUninstaller "\$INSTDIR\Uninstall.exe"
SectionEnd

Section "Uninstall"
    Delete "\$INSTDIR\*"
    RMDir /r "\$INSTDIR"
    Delete "\$SMPROGRAMS\Forgehand Growth\Forgehand Growth.lnk"
    Delete "\$DESKTOP\Forgehand Growth.lnk"
    RMDir "\$SMPROGRAMS\Forgehand Growth"
    DeleteRegKey HKCU "Software\Forgehand Growth"
SectionEnd
"@
    
    $nsiPath = "$BuildDir\installer.nsi"
    Set-Content -Path $nsiPath -Value $nsiScript -Encoding UTF8
    & $nsisPath $nsiPath
    
    if (Test-Path "$DistDir\Forgehand-Growth-0.1.0-windows-installer.exe") {
        Write-Host "NSIS Installer: $DistDir\Forgehand-Growth-0.1.0-windows-installer.exe" -ForegroundColor Green
    }
} else {
    Write-Warning "NSIS not found at $nsisPath - skipping installer creation"
    Write-Host "Install NSIS from https://nsis.sourceforge.io/ to create .exe installer"
}

# Verify outputs
Write-Host "`n=== Build Summary ===" -ForegroundColor Cyan
Get-ChildItem $DistDir | ForEach-Object {
    Write-Host "  $($_.Name) - $([math]::Round($_.Length/1MB, 2)) MB" -ForegroundColor Green
}

Write-Host "`n✅ Windows build complete!" -ForegroundColor Green