# UserHunter

An asynchronous CLI OSINT tool built in Python that checks for username existence across a configurable list of platforms.

## Features
- **Fast Async Scanning:** Powered by `httpx` and `asyncio.Semaphore` for concurrent, rate-limited checks.
- **Pre-Flight Control Scan:** Automatically probes a nonexistent gibberish username first to filter out platforms returning false positives ("soft 404s").
- **Smart Permutation Engine (`--mutate`):** Generates structural handle variations (name splitting, initials, truncations, leetspeak, and custom `--hint` clues).
- **Live Terminal UI:** Built with `typer` and `rich` for real-time status tables and JSON export.

---

## Installation & Setup

### Prerequisites
- **Python 3.10+**
- **Git**

### Windows (CMD / PowerShell)

1. **Clone the repository and enter the folder:**
   ```cmd
   git clone [https://github.com/KalidouSg/userhunter.git](https://github.com/KalidouSg/userhunter.git)
   cd userhunter
