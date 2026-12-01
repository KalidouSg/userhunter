import asyncio
from dataclasses import dataclass
from typing import Callable
import httpx
from src.models import Site
from src.detector import evaluate_response

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

CONTROL_USERNAME = "xj3k9q1z_gg_9921"


@dataclass
class CheckResult:
    username: str
    site_name: str
    url: str
    found: bool
    error: str | None = None


async def check_single_site(
    client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
    site: Site,
    username: str,
    on_complete: Callable[[CheckResult], None] | None = None,
) -> CheckResult:
    """Checks a single platform for a given username under a concurrency semaphore."""
    target_url = site.url.format(username=username)

    async with semaphore:
        try:
            response = await client.get(target_url, follow_redirects=True)
            is_found = evaluate_response(response, site)
            result = CheckResult(
                username=username,
                site_name=site.name,
                url=target_url,
                found=is_found,
            )
        except httpx.TimeoutException:
            result = CheckResult(
                username=username,
                site_name=site.name,
                url=target_url,
                found=False,
                error="Timeout",
            )
        except httpx.RequestError as exc:
            result = CheckResult(
                username=username,
                site_name=site.name,
                url=target_url,
                found=False,
                error=type(exc).__name__,
            )

    if on_complete:
        on_complete(result)

    return result


async def scan_username(
    username: str,
    sites: list[Site],
    concurrency: int = 20,
    timeout: float = 10.0,
    on_complete: Callable[[CheckResult], None] | None = None,
) -> list[CheckResult]:
    """Scans a username across all configured sites concurrently."""
    semaphore = asyncio.Semaphore(concurrency)

    async with httpx.AsyncClient(
        headers=DEFAULT_HEADERS,
        timeout=httpx.Timeout(timeout),
    ) as client:
        tasks = [
            check_single_site(client, semaphore, site, username, on_complete)
            for site in sites
        ]
        results = await asyncio.gather(*tasks)

    return list(results)


async def pre_flight_check(
    sites: list[Site],
    concurrency: int = 20,
    timeout: float = 10.0,
) -> tuple[list[Site], list[str]]:
    """
    Runs a control scan using a gibberish username to filter out sites
    returning false positives. Returns (valid_sites, dropped_site_names).
    """
    control_results = await scan_username(
        username=CONTROL_USERNAME,
        sites=sites,
        concurrency=concurrency,
        timeout=timeout,
    )
    false_positive_names = {r.site_name for r in control_results if r.found}

    valid_sites = [s for s in sites if s.name not in false_positive_names]
    dropped_sites = [s.name for s in sites if s.name in false_positive_names]

    return valid_sites, dropped_sites