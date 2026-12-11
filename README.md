<div align="center">

<!-- Animated Top Wave Banner -->
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0b132b,50:0077b6,100:00d8ff&height=120&section=header" width="100%" />

<!-- Project Logo -->
<img src="assets/logo.png" alt="UserHunter Logo" width="220" />

<h1>UserHunter</h1>

<!-- Live Typing Animation -->
<a href="https://github.com/KalidouSg/userhunter">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=600&size=18&duration=2800&pause=900&color=00D8FF&center=true&vCenter=true&width=680&lines=Asynchronous+OSINT+Username+Reconnaissance;TLS+Fingerprinting+%26+Browser+Impersonation;Perceptual+Avatar+Correlation+(pHash);Automated+Email+%26+Bio+Artifact+Pivoting;Powered+by+curl_cffi+%2B+WhatsMyName" alt="Typing SVG" />
</a>

<br/>

[![Python](https://img.shields.io/badge/Python-3.10%2B-00d8ff?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-0f172a?style=for-the-badge)]()
[![Engine](https://img.shields.io/badge/Stealth-curl__cffi%20TLS-0284c7?style=for-the-badge)]()
[![Database](https://img.shields.io/badge/Rules-WhatsMyName%20Sync-10b981?style=for-the-badge)]()

<p>
  <a href="#-installation">Installation</a> •
  <a href="#-live-workflow">Workflow</a> •
  <a href="#-core-capabilities">Capabilities</a> •
  <a href="#-command-line-reference">CLI Reference</a>
</p>

</div>

---

## 🖥️ Terminal Preview

```text
  _   _               _   _             _
 | | | |___  ___ _ __| | | |_   _ _ __ | |_ ___ _ __
 | | | / __|/ _ \ '__| |_| | | | | '_ \| __/ _ \ '__|
 | |_| \__ \  __/ |  |  _  | |_| | | | | ||  __/ |
  \___/|___/\___|_|  |_| |_|\__,_|_| |_|\__\___|_|
  Asynchronous OSINT Username Reconnaissance Tool

✔ Control scan passed: 0 false positives detected.
⚡ Cache Hit: Loaded 142 recent results (<24h) for torvalds.
✔ Finished torvalds: 28/640 profiles found.

┏━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Avatar pHash ┃ Linked Accounts                       ┃
┡━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ f8e4c2a19b30 │ GitHub (torvalds), GitLab (torvalds)  │
└──────────────┴───────────────────────────────────────┘
```

---

## 🎯 Core Capabilities

| Module | Feature | Technical Breakdown |
| :--- | :--- | :--- |
| **🛡️ Stealth Engine** | **TLS & HTTP/2 Impersonation** | Uses `curl_cffi` to replicate real Chrome TLS handshakes, bypassing WAFs and anti-bot blocks—with optional HTTP/SOCKS5 proxy rotation (`--proxies`). |
| **🔄 Rule Sync** | **WhatsMyName Integration** | Pulls and merges hundreds of community-maintained platform detection signatures directly from WhatsMyName (`userhunter update-sites`). |
| **🔗 Visual Correlation** | **Perceptual Avatar Hashing** | Extracts `og:image` profile photos from confirmed accounts and clusters visually identical avatars across platforms using pHash (`--correlate`). |
| **🧭 Artifact Pivoting** | **Email & Bio Harvesting** | Scrapes exposed email addresses and external bio links from confirmed profiles—or derives and scans candidate handles from an email (`userhunter pivot`). |
| **⚡ Intelligence Cache** | **SQLite History & Diff Alerts** | Caches results locally for 24 hours to eliminate redundant traffic and alerts you when previously missing accounts appear or disappear. |
| **🧬 Handle Mutator** | **Smart Permutations** | Expands a target name or root handle into realistic variations (initials, separators, truncations, leetspeak, and custom `--hint` keywords). |
| **🧹 Control Filter** | **Soft-404 Elimination** | Runs an automated pre-flight probe with a nonexistent gibberish handle to drop unreliable platforms before scanning your target. |

---

## 🚀 Installation

### Option 1: One-Command Global Install *(No Virtual Environment Required)*
Install `userhunter` directly from GitHub so it works globally from any terminal on Windows, Linux, or macOS:

```bash
pip install git+[https://github.com/KalidouSg/userhunter.git](https://github.com/KalidouSg/userhunter.git)
```

*(Or with `pipx`: `pipx install git+https://github.com/KalidouSg/userhunter.git`)*

<details>
<summary><b>📦 Option 2: Clone & Install Locally (Windows / Linux)</b></summary>
<br/>

#### 🪟 Windows (CMD / PowerShell)
```cmd
git clone [https://github.com/KalidouSg/userhunter.git](https://github.com/KalidouSg/userhunter.git)
cd userhunter
pip install .
```
*(Optional: To use a virtual environment, run `python -m venv venv` and `venv\Scripts\activate` before `pip install .`)*

#### 🐧 Linux (Ubuntu / Debian / Kali / Arch)
```bash
git clone [https://github.com/KalidouSg/userhunter.git](https://github.com/KalidouSg/userhunter.git)
cd userhunter
python3 -m venv venv
source venv/bin/activate
pip install .
```
*(Note: On Debian/Ubuntu/Kali, install `python3-venv` first if needed: `sudo apt update && sudo apt install -y python3-venv`.)*

</details>

---

## ⚡ Live Workflow

### 1️⃣ Sync the Latest Platform Signatures
Pull hundreds of active site detection rules from WhatsMyName into your local database:
```bash
userhunter update-sites
```

### 2️⃣ Run a Target Scan
Search for a username and display a clean summary table of confirmed profiles (`-f`):
```bash
userhunter scan <username> -f
```

### 3️⃣ Scan Multiple Targets & Export JSON
Check several handles in one run and export confirmed hits to a structured JSON file:
```bash
userhunter scan <username1> <username2> -f -o results.json
```

### 4️⃣ Generate Handle Variations (`--mutate` & `--hint`)
Expand a full name or root handle into common variations, optionally combined with known keywords or years:
```bash
userhunter scan "john.doe" --mutate -f
userhunter scan johndoe -m -H 1999 -H dev -f
```

### 5️⃣ Link Accounts via Profile Pictures (`--correlate`)
Download profile avatars from discovered accounts and group platforms sharing the same image:
```bash
userhunter scan <username> --correlate -f
```

### 6️⃣ Pivot Between Emails & Usernames (`pivot`)
Harvest exposed emails and external links from a username's profiles—or feed an email address to derive and scan matching handles:
```bash
userhunter pivot <username>
userhunter pivot user@example.com
```

### 7️⃣ Rotate Proxies & Bypass Local Cache
Cycle through a list of HTTP/SOCKS5 proxies (one per line) or force fresh HTTP requests ignoring the 24-hour SQLite cache:
```bash
userhunter scan <username> --proxies proxies.txt --no-cache -f
```

---

## ⚙️ Command-Line Reference

### Top-Level Commands
| Command | Description |
| :--- | :--- |
| `userhunter scan <usernames...>` | Scan one or more usernames across all configured platforms. |
| `userhunter pivot <target>` | Pivot from a username to exposed emails/links, or from an email to derived handles. |
| `userhunter update-sites` | Download and merge the latest detection rules from WhatsMyName. |

### `scan` Flags
| Flag | Short | Description | Default |
| :--- | :--- | :--- | :--- |
| `--mutate` | `-m` | Generate structural handle variations from the target input | `False` |
| `--hint` | `-H` | Additional keyword or year to combine with mutated handles (repeatable) | `None` |
| `--correlate` | `-C` | Download profile avatars and group visually matching images (pHash) | `False` |
| `--found` | `-f` | Display a consolidated summary table of confirmed profiles | `False` |
| `--output` | `-o` | Export confirmed profiles to a JSON file | `None` |
| `--proxies` | `-p` | Path to a text file containing HTTP/SOCKS5 proxies (one per line) | `None` |
| `--no-cache` | — | Ignore the 24-hour SQLite cache and force fresh requests | `False` |
| `--config` | `-c` | Path to a custom `sites.json` rules file | Built-in list |
| `--concurrency` | `-n` | Maximum simultaneous HTTP requests | `30` |
| `--timeout` | `-t` | Per-request timeout in seconds | `10.0` |
| `--skip-control` | — | Skip the pre-flight soft-404 control scan | `False` |

---

## ⚠️ Legal & Ethical Disclaimer
**UserHunter** is built strictly for educational purposes, authorized security assessments, and open-source intelligence (OSINT) research on publicly accessible web endpoints. Users are solely responsible for complying with applicable laws and platform terms of service.

<!-- Animated Bottom Wave Footer -->
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:00d8ff,50:0077b6,100:0b132b&height=100&section=footer" width="100%" />