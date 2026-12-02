<div align="center">

# 🔍 UserHunter

**Asynchronous OSINT Username Reconnaissance CLI Tool**

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey?style=for-the-badge)]()
[![Powered By](https://img.shields.io/badge/Powered%20By-curl__cffi%20%26%20Rich-009688?style=for-the-badge)]()

</div>

---

## ✨ Features
- **🛡️ Stealth & TLS Impersonation:** Powered by `curl_cffi` to mimic real browser TLS/HTTP2 fingerprints and bypass anti-bot blocks, with optional HTTP/SOCKS5 proxy rotation (`--proxies`).
- **🔄 Auto-Updating Site Database (`update-sites`):** Syncs and merges hundreds of community detection rules directly from WhatsMyName.
- **⚡ Smart 24h SQLite Cache & Change Alerts:** Caches scan results locally to avoid redundant requests and alerts you when previously missing accounts appear or disappear.
- **🧬 Permutation Engine (`--mutate`):** Generates structural handle variations (name splitting, initials, truncations, leetspeak, and custom `--hint` clues).
- **🔗 Visual Avatar Correlation (`--correlate`):** Downloads profile pictures (`og:image`) from confirmed accounts and links profiles using the same image via perceptual hashing (pHash).
- **🧭 Email & Bio Pivoting (`pivot`):** Extracts exposed email addresses and external links from discovered profiles, or derives handles from an email address.
- **🧹 Pre-Flight Control Scan:** Automatically probes a random nonexistent username first to eliminate false positives ("soft 404s").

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

### 1. Update the Platform Database
Pull the latest detection rules from WhatsMyName into your local site database:
```bash
userhunter update-sites
```

### 2. Basic Username Scan
Search for a single username across all configured platforms:
```bash
userhunter scan <username>
```

### 3. Show Only Confirmed Profiles (`-f` / `--found`)
Print a clean summary table of confirmed hits at the end of a scan:
```bash
userhunter scan <username> -f
```

### 4. Scan Multiple Usernames & Export to JSON (`-o` / `--output`)
Check several usernames at once and save confirmed profiles to a JSON file:
```bash
userhunter scan <username1> <username2> -o results.json
```

### 5. Auto-Generate Handle Variations (`-m` / `--mutate` & `-H` / `--hint`)
Generate structural handle variations from a name or root handle, optionally combined with known keywords or years:
```bash
userhunter scan "john.doe" --mutate
userhunter scan johndoe -m -H 1999 -H dev
```

### 6. Visual Avatar Correlation (`-C` / `--correlate`)
Download profile images from found accounts and group platforms sharing the same avatar:
```bash
userhunter scan <username> --correlate -f
```

### 7. Pivot Between Emails & Usernames (`pivot`)
Scan a username and harvest exposed emails/external bio links, or pass an email address to derive and scan handle variations:
```bash
userhunter pivot <username>
userhunter pivot user@example.com
```

### 8. Rotate Proxies & Bypass Cache (`-p` / `--no-cache`)
Route requests through an HTTP/SOCKS5 proxy list (one per line) or force a fresh check ignoring the 24-hour local cache:
```bash
userhunter scan <username> --proxies proxies.txt --no-cache
```

---

## ⚙️ Command-Line Flags (`scan`)

| Flag | Short | Description | Default |
| :--- | :--- | :--- | :--- |
| `--mutate` | `-m` | Generate structural variations from the given name/username | `False` |
| `--hint` | `-H` | Extra keyword/year to combine with mutated handles (repeatable) | `None` |
| `--correlate` | `-C` | Link found accounts sharing matching profile photos (pHash) | `False` |
| `--found` | `-f` | Print a clean summary table of confirmed profiles | `False` |
| `--output` | `-o` | Save found profiles to a JSON file | `None` |
| `--proxies` | `-p` | Path to a text file of HTTP/SOCKS5 proxies (one per line) | `None` |
| `--no-cache` | — | Ignore the 24-hour SQLite cache and force fresh requests | `False` |
| `--config` | `-c` | Path to a custom `sites.json` configuration file | Built-in list |
| `--concurrency` | `-n` | Maximum number of simultaneous HTTP requests | `30` |
| `--timeout` | `-t` | Request timeout in seconds | `10.0` |
| `--skip-control` | — | Bypass the pre-flight false-positive check | `False` |

---

## ⚠️ Disclaimer
This tool is intended strictly for educational purposes, authorized security research, and open-source intelligence (OSINT) gathering on publicly accessible endpoints.