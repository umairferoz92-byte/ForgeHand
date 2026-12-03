# 🚀 Forgehand Growth Engine

> **Multi-Platform Growth, Social Media Automation, and Real-Time Analytics Platform**

[![Security Audit](https://github.com/umairferoz92-byte/forgehand-growth/actions/workflows/ci.yml/badge.svg)](https://github.com/umairferoz92-byte/forgehand-growth/actions)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## 🌟 Overview

Forgehand Growth is a high-performance growth engine designed for multi-platform social media automation, campaign orchestration, niche discovery, security auditing, and real-time analytics. Built with Python and Qt Quick/QML, it delivers a lightning-fast desktop experience across **Windows**, **macOS**, and **Linux**.

---

## 📥 Downloads & Cross-Platform Installers

Get the latest production-ready builds for your operating system:

| Platform | Architecture | Download Link | Status |
| :--- | :--- | :--- | :--- |
| **Windows** | x86_64 / ARM64 | [Forgehand-Growth-Setup-Win64.exe](https://github.com/umairferoz92-byte/forgehand-growth/releases/latest) | 🟢 Stable |
| **macOS** | Apple Silicon (M1/M2/M3) & Intel | [Forgehand-Growth-macOS-Universal.dmg](https://github.com/umairferoz92-byte/forgehand-growth/releases/latest) | 🟢 Stable |
| **Linux** | AppImage / Flatpak / Tarball | [Forgehand-Growth-x86_64.AppImage](https://github.com/umairferoz92-byte/forgehand-growth/releases/latest) | 🟢 Stable |

---

## 🖥️ Operating System Support & Installation

### 🪟 Windows (10 / 11)
1. Download `Forgehand-Growth-Setup-Win64.exe` from the [Releases page](https://github.com/umairferoz92-byte/forgehand-growth/releases).
2. Run the installer and follow the setup wizard.
3. Launch **Forgehand Growth** from your desktop or start menu.

### 🍎 macOS (Ventura / Sonoma / Sequoia)
1. Download `Forgehand-Growth-macOS-Universal.dmg`.
2. Open the disk image and drag **Forgehand Growth** to your `Applications` folder.
3. On first launch, right-click the app and select **Open** to bypass Gatekeeper.

### 🐧 Linux (Ubuntu, Fedora, Arch Linux, Debian)
1. Download `Forgehand-Growth-x86_64.AppImage`.
2. Make the file executable and run:
   ```bash
   chmod +x Forgehand-Growth-x86_64.AppImage
   ./Forgehand-Growth-x86_64.AppImage
   ```

---

## 🛡️ Security Hardened (18-Point Audit Verified)

- **API Key Protection:** AES Fernet encrypted credential storage at rest.
- **SQL Injection Prevention:** Parameterized queries and explicit whitelist validation for dynamic dimensions.
- **Input Sanitization & XSS Defense:** Strict validation on all forms and properties.
- **Rate Limiting & Data Isolation:** Tenant and user ID scoping enforced across all database queries.
- **Zero High-Severity SAST Findings:** Verified clean via Bandit and pip-audit.

---

## 🛠️ Quick Start (Developer Setup)

```bash
# Clone the repository
git clone https://github.com/umairferoz92-byte/forgehand-growth.git
cd forgehand-growth

# Create virtual environment & install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

# Run CLI healer & tests
forgehand-growth healer
pytest tests/
```

---

## 📜 License

Distributed under the MIT License. See `LICENSE` for more information.
