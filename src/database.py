import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from src.checker import CheckResult

DEFAULT_DB_PATH = Path.home() / ".userhunter" / "history.db"
CACHE_TTL_SECONDS = 86400  # 24 hours


@dataclass
class ScanChange:
    username: str
    site_name: str
    url: str
    change_type: str  # "NEW_ACCOUNT" or "REMOVED_ACCOUNT"


class HistoryDB:
    """SQLite storage for 24-hour scan caching and historical change detection."""

    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS scan_history (
                    username TEXT NOT NULL,
                    site_name TEXT NOT NULL,
                    url TEXT NOT NULL,
                    found INTEGER NOT NULL,
                    status_code INTEGER,
                    checked_at REAL NOT NULL,
                    PRIMARY KEY (username, site_name)
                )
                """
            )
            conn.commit()

    def get_fresh_cache(
        self,
        username: str,
        site_names: list[str],
        ttl_seconds: int = CACHE_TTL_SECONDS,
    ) -> dict[str, CheckResult]:
        """Returns cached CheckResults for sites scanned within the last `ttl_seconds`."""
        cutoff = time.time() - ttl_seconds
        cached: dict[str, CheckResult] = {}

        with self._connect() as conn:
            cursor = conn.execute(
                """
                SELECT site_name, url, found, status_code
                FROM scan_history
                WHERE username = ? AND checked_at >= ?
                """,
                (username.lower(), cutoff),
            )
            allowed = set(site_names)
            for site_name, url, found_int, status_code in cursor.fetchall():
                if site_name in allowed:
                    cached[site_name] = CheckResult(
                        username=username,
                        site_name=site_name,
                        url=url,
                        found=bool(found_int),
                        status_code=status_code,
                    )
        return cached

    def save_and_detect_changes(self, results: list[CheckResult]) -> list[ScanChange]:
        """
        Compares new scan results against previous records to detect newly appeared
        or disappeared profiles, then updates the SQLite cache.
        """
        changes: list[ScanChange] = []
        now = time.time()

        with self._connect() as conn:
            for r in results:
                # Skip errored requests so network hiccups don't overwrite valid history
                if r.error:
                    continue

                uname = r.username.lower()
                row = conn.execute(
                    "SELECT found FROM scan_history WHERE username = ? AND site_name = ?",
                    (uname, r.site_name),
                ).fetchone()

                if row is not None:
                    prev_found = bool(row[0])
                    if not prev_found and r.found:
                        changes.append(
                            ScanChange(
                                username=r.username,
                                site_name=r.site_name,
                                url=r.url,
                                change_type="NEW_ACCOUNT",
                            )
                        )
                    elif prev_found and not r.found:
                        changes.append(
                            ScanChange(
                                username=r.username,
                                site_name=r.site_name,
                                url=r.url,
                                change_type="REMOVED_ACCOUNT",
                            )
                        )

                conn.execute(
                    """
                    INSERT INTO scan_history (username, site_name, url, found, status_code, checked_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(username, site_name) DO UPDATE SET
                        url = excluded.url,
                        found = excluded.found,
                        status_code = excluded.status_code,
                        checked_at = excluded.checked_at
                    """,
                    (uname, r.site_name, r.url, int(r.found), r.status_code, now),
                )
            conn.commit()

        return changes