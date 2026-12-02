import asyncio
from dataclasses import dataclass
from itertools import cycle
from pathlib import Path
import random
import string
from typing import Callable
from curl_cffi.requests import AsyncSession
from src.models import Site


@dataclass
class CheckResult:
    username: str
    site_name: str
    url: str
    found: bool
    status_code: int | None = None
    error: str | None = None


class ProxyManager:
    """Manages optional HTTP/SOCKS5 proxy rotation from a text file."""

    def __init__(self, proxy_list: list[str] | None = None) -> None:
        self.proxies = [p.strip() for p in (proxy_list or []) if p.strip() and not p.strip().startswith("#")]
        self._pool = cycle(self.proxies) if self.proxies else None

    @classmethod
    def from_file(cls, filepath: Path | None) -> "ProxyManager":
        if not filepath:
            return cls([])
        if not filepath.exists():
            raise FileNotFoundError(f"Proxy file not found: {filepath}")
        lines = filepath.read_text(encoding="utf-8").splitlines()
        return cls(lines)

    def next_proxy(self) -> str | None:
        if not self._pool:
            return None
        return next(self._pool)


def generate_control_username(length: int = 16) -> str:
    """Generates a random nonexistent username for false-positive detection."""
    chars = string.ascii_lowercase + string.digits
    return "uh_ctrl_" + "".join(random.choices(chars, k=length))


def evaluate_response(site: Site, status_code: int, body: str, username: str) -> bool:
    """Determines if a profile exists based on status code or body keywords."""
    if site.check_type == "status":
        return 200 <= status_code < 300

    if status_code >= 400:
        return False

    if site.found_keyword:
        expected = site.found_keyword.format(username=username)
        return expected in body

    if site.missing_keyword:
        missing = site.missing_keyword.format(username=username)
        return missing not in body

    return False


async def check_single_site(
    session: AsyncSession,
    semaphore: asyncio.Semaphore,
    site: Site,
    username: str,
    timeout: float,
    proxy_manager: ProxyManager | None = None,
) -> CheckResult:
    """Checks a single site using browser TLS impersonation and optional proxy rotation."""
    url = site.url.format(username=username)
    proxy = proxy_manager.next_proxy() if proxy_manager else None

    async with semaphore:
        try:
            response = await session.get(
                url,
                timeout=timeout,
                allow_redirects=True,
                proxy=proxy,
            )
            found = evaluate_response(site, response.status_code, response.text, username)
            return CheckResult(
                username=username,
                site_name=site.name,
                url=url,
                found=found,
                status_code=response.status_code,
            )
        except Exception as exc:
            err_msg = type(exc).__name__
            if "Timeout" in err_msg:
                err_msg = "Timeout"
            return CheckResult(
                username=username,
                site_name=site.name,
                url=url,
                found=False,
                error=err_msg,
            )


async def pre_flight_check(
    sites: list[Site],
    concurrency: int = 20,
    timeout: float = 10.0,
    proxy_manager: ProxyManager | None = None,
) -> tuple[list[Site], list[str]]:
    """
    Probes all sites with a random nonexistent username first.
    Drops any site that falsely reports 'Found' to eliminate soft-404 noise.
    """
    control_user = generate_control_username()
    semaphore = asyncio.Semaphore(concurrency)

    async with AsyncSession(impersonate="chrome") as session:
        tasks = [
            check_single_site(session, semaphore, site, control_user, timeout, proxy_manager)
            for site in sites
        ]
        results = await asyncio.gather(*tasks)

    dropped_names = {r.site_name for r in results if r.found}
    reliable_sites = [s for s in sites if s.name not in dropped_names]
    return reliable_sites, sorted(dropped_names)


async def scan_username(
    username: str,
    sites: list[Site],
    concurrency: int = 20,
    timeout: float = 10.0,
    on_complete: Callable[[CheckResult], None] | None = None,
    proxy_manager: ProxyManager | None = None,
) -> list[CheckResult]:
    """Scans a username concurrently across all provided sites."""
    semaphore = asyncio.Semaphore(concurrency)
    results: list[CheckResult] = []

    async with AsyncSession(impersonate="chrome") as session:
        tasks = [
            asyncio.create_task(
                check_single_site(session, semaphore, site, username, timeout, proxy_manager)
            )
            for site in sites
        ]

        for task in asyncio.as_completed(tasks):
            res = await task
            results.append(res)
            if on_complete:
                on_complete(res)

    return results