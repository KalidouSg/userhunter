# UserHunter

An asynchronous CLI OSINT tool built in Python that checks for username availability and profile existence across a configurable list of platforms.

## Features
- **Concurrent Scanning:** Powered by `httpx` and `asyncio.Semaphore` for fast, rate-limited requests.
- **Pre-Flight Control Scan:** Automatically probes a nonexistent gibberish username prior to scanning to filter out platforms returning false positives ("soft 404s").
- **Smart Permutation Engine (`--mutate`):** Generates structural handle variations (name splitting, initials, truncations, leetspeak, and custom `--hint` clues).
- **Cross-Platform CLI:** Works natively on Windows (CMD / PowerShell), Linux, and macOS with a live `rich` terminal UI and JSON export.

## Installation (Windows, Linux & macOS)

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/KalidouSg/userhunter.git](https://github.com/YOUR_USERNAME/userhunter.git)
   cd userhunter