import asyncio
from dataclasses import dataclass, field
import re
from urllib.parse import urlparse
from curl_cffi.requests import AsyncSession
from src.checker import CheckResult

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
URL_REGEX = re.compile(r'https?://[^\s"\'<>()]+')

# Filter out common non-personal/asset domains and placeholder emails
IGNORED_EMAIL_DOMAINS = {
    "example.com", "domain.com", "email.com", "sentry.io", "wixpress.com",
    "w3.org", "schema.org", "github.com", "users.noreply.github.com",
}
IGNORED_URL_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".css", ".js", ".ico", ".woff", ".woff2")


@dataclass
class PivotFindings:
    emails: set[str] = field(default_factory=set)
    external_links: set[str] = field(default_factory=set)
    source_map: dict[str, list[str]] = field(default_factory=dict)


def extract_email_prefix(email: str) -> str:
    """Extracts the username prefix before '@' from an email address."""
    return email.strip().split("@", 1)[0].lower()


def _is_valid_email(email: str) -> bool:
    lower = email.lower()
    if any(lower.endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".svg", ".webp")):
        return False
    domain = lower.split("@", 1)[-1]
    return domain not in IGNORED_EMAIL_DOMAINS


def _is_interesting_link(url: str, source_url: str) -> bool:
    lower = url.lower()
    if any(lower.split("?")[0].endswith(ext) for ext in IGNORED_URL_EXTENSIONS):
        return False
    src_host = urlparse(source_url).netloc.lower().removeprefix("www.")
    dst_host = urlparse(url).netloc.lower().removeprefix("www.")
    if not dst_host or dst_host == src_host:
        return False
    # Skip common CDN/static infrastructure links
    noisy_hosts = ("googleapis.com", "gstatic.com", "cloudflare.com", "w3.org", "schema.org", "fontawesome.com")
    return not any(dst_host.endswith(h) for h in noisy_hosts)


async def _scrape_profile_artifacts(
    session: AsyncSession,
    semaphore: asyncio.Semaphore,
    result: CheckResult,
    timeout: float,
) -> tuple[CheckResult, list[str], list[str]]:
    """Fetches a found profile page and extracts visible emails and external bio links."""
    async with semaphore:
        try:
            resp = await session.get(result.url, timeout=timeout, allow_redirects=True)
            if resp.status_code >= 400:
                return result, [], []

            html = resp.text
            emails = sorted({e for e in EMAIL_REGEX.findall(html) if _is_valid_email(e)})
            links = sorted({u.rstrip(".,;:") for u in URL_REGEX.findall(html) if _is_interesting_link(u, result.url)})
            return result, emails, links
        except Exception:
            return result, [], []


async def harvest_pivot_artifacts(
    found_results: list[CheckResult],
    concurrency: int = 10,
    timeout: float = 10.0,
) -> PivotFindings:
    """Scans confirmed profile pages for exposed email addresses and external links."""
    findings = PivotFindings()
    if not found_results:
        return findings

    semaphore = asyncio.Semaphore(concurrency)

    async with AsyncSession(impersonate="chrome") as session:
        tasks = [
            _scrape_profile_artifacts(session, semaphore, res, timeout)
            for res in found_results
        ]
        for res, emails, links in await asyncio.gather(*tasks):
            for email in emails:
                findings.emails.add(email)
                findings.source_map.setdefault(email, []).append(f"{res.site_name} ({res.url})")
            for link in links[:15]:  # Cap per-page links to avoid noise
                findings.external_links.add(link)
                findings.source_map.setdefault(link, []).append(res.site_name)

    return findings