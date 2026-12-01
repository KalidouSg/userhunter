<div align="center">

# 🔍 UserHunter

**Asynchronous OSINT Username Reconnaissance CLI Tool**

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey?style=for-the-badge)]()
[![Async](https://img.shields.io/badge/Powered%20By-HTTPX%20%26%20Rich-009688?style=for-the-badge)]()

</div>

---

## ✨ Features
- **⚡ Fast Async Scanning:** Uses `httpx` and `asyncio.Semaphore` for concurrent, rate-limited lookups across platforms.
- **🛡️ Pre-Flight Control Scan:** Automatically probes a nonexistent gibberish username first to detect and drop platforms returning false positives ("soft 404s").
- **🧬 Smart Permutation Engine (`--mutate`):** Generates structural handle variations (name splitting, initials, truncations, leetspeak, and custom `--hint` clues).
- **📊 Live Terminal UI:** Built with `typer` and `rich` for real-time status tables and clean JSON export.

---

## 🚀 Installation

### Option 1: Quick Global Install (No Virtual Environment Required)
Install `userhunter` directly from GitHub in **one command** so it works from any terminal window on Windows, Linux, or macOS:

```bash
pip install git+[https://github.com/KalidouSg/userhunter.git](https://github.com/KalidouSg/userhunter.git)
```
*(Or using `pipx` for isolated global CLI tools: `pipx install git+https://github.com/KalidouSg/userhunter.git`)*

---

### Option 2: Clone & Install Locally

#### 🪟 Windows (CMD / PowerShell)
```cmd
git clone [https://github.com/KalidouSg/userhunter.git](https://github.com/KalidouSg/userhunter.git)
cd userhunter
pip install .
```
*(Optional: If you prefer using a virtual environment, run `python -m venv venv` and `venv\Scripts\activate` before `pip install .`)*

#### 🐧 Linux (Ubuntu / Debian / Kali / Arch)
```bash
git clone [https://github.com/KalidouSg/userhunter.git](https://github.com/KalidouSg/userhunter.git)
cd userhunter
python3 -m venv venv
source venv/bin/activate
pip install .
```
*(Note: On Debian/Ubuntu/Kali, if `python3-venv` is missing, install it with `sudo apt update && sudo apt install -y python3-venv`.)*

---

## 💻 How to Use (Windows & Linux)

Once installed, run `userhunter` directly from your terminal:

### 1. Basic Username Scan
Search for a single username across all configured platforms:
```bash
userhunter <username>
```

### 2. Scan Multiple Usernames at Once
Check several usernames in a single run:
```bash
userhunter <username1> <username2> <username3>
```

### 3. Export Found Profiles to JSON (`-o` / `--output`)
Save all discovered accounts and profile URLs to a structured JSON file:
```bash
userhunter <username> -o results.json
```

### 4. Auto-Generate Handle Variations (`-m` / `--mutate`)
When you only know someone's full name or root handle, automatically generate and scan common variations (initials, separators, truncations, and leetspeak):
```bash
userhunter "john.doe" --mutate
```

### 5. Combine Variations With Custom Clues (`-H` / `--hint`)
Attach known hints (such as a birth year, city, or keyword) to generated username variations:
```bash
userhunter johndoe -m -H 1999 -H dev
```

### 6. Adjust Concurrency & Timeouts (`-n` / `-t`)
Control maximum simultaneous requests (`--concurrency`) and wait time per site (`--timeout`):
```bash
userhunter <username> -n 30 -t 15
```

### 7. Use a Custom Site List (`-c` / `--config`)
Scan using your own custom JSON list of websites:
```bash
userhunter <username> -c path/to/custom_sites.json
```

### 8. Skip the Pre-Flight Control Scan (`--skip-control`)
Start scanning immediately without running the initial false-positive filter:
```bash
userhunter <username> --skip-control
```

---

## ⚙️ Command-Line Flags

| Flag | Short | Description | Default |
| :--- | :--- | :--- | :--- |
| `--mutate` | `-m` | Generate structural variations from the given name/username | `False` |
| `--hint` | `-H` | Extra keyword/year to combine with mutated handles (repeatable) | `None` |
| `--output` | `-o` | Save found profiles to a JSON file | `None` |
| `--config` | `-c` | Path to a custom `sites.json` configuration file | Built-in list |
| `--concurrency` | `-n` | Maximum number of simultaneous HTTP requests | `20` |
| `--timeout` | `-t` | Request timeout in seconds | `10.0` |
| `--skip-control` | — | Bypass the pre-flight false-positive check | `False` |
| `--help` | — | Display the built-in CLI help menu | — |

---

## ⚠️ Disclaimer
This tool is intended strictly for educational purposes, authorized security research, and open-source intelligence (OSINT) gathering on publicly accessible endpoints.
