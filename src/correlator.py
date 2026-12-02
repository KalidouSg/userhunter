import asyncio
from dataclasses import dataclass
from io import BytesIO
import re
from urllib.parse import urljoin
from curl_cffi.requests import AsyncSession
import imagehash
from PIL import Image
from src.checker import CheckResult

OG_IMAGE_PATTERNS = [
    re.compile(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', re.IGNORECASE),
    re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', re.IGNORECASE),
]


@dataclass
class AvatarMatchGroup:
    phash: str
    accounts: list[CheckResult]


def extract_og_image(html: str, base_url: str) -> str | None:
    """Extracts and resolves the og:image URL from raw HTML."""
    for pattern in OG_IMAGE_PATTERNS:
        match = pattern.search(html)
        if match:
            raw_url = match.group(1).strip()
            if raw_url:
                return urljoin(base_url, raw_url)
    return None


async def _fetch_avatar_hash(
    session: AsyncSession,
    semaphore: asyncio.Semaphore,
    result: CheckResult,
    timeout: float,
) -> tuple[CheckResult, imagehash.ImageHash | None]:
    """Fetches a found profile page, extracts og:image, and computes its perceptual hash."""
    async with semaphore:
        try:
            page_resp = await session.get(result.url, timeout=timeout, allow_redirects=True)
            if page_resp.status_code >= 400:
                return result, None

            avatar_url = extract_og_image(page_resp.text, result.url)
            if not avatar_url:
                return result, None

            img_resp = await session.get(avatar_url, timeout=timeout, allow_redirects=True)
            if img_resp.status_code >= 400 or not img_resp.content:
                return result, None

            img = Image.open(BytesIO(img_resp.content)).convert("RGB")
            phash = imagehash.phash(img)
            return result, phash
        except Exception:
            return result, None


async def correlate_avatars(
    found_results: list[CheckResult],
    concurrency: int = 10,
    timeout: float = 10.0,
    max_hamming_distance: int = 4,
) -> list[AvatarMatchGroup]:
    """
    Downloads profile avatars for confirmed accounts and groups platforms
    that share visually identical or near-identical images (Hamming distance <= 4).
    """
    if len(found_results) < 2:
        return []

    semaphore = asyncio.Semaphore(concurrency)
    hashed_items: list[tuple[CheckResult, imagehash.ImageHash]] = []

    async with AsyncSession(impersonate="chrome") as session:
        tasks = [
            _fetch_avatar_hash(session, semaphore, res, timeout)
            for res in found_results
        ]
        for res, phash in await asyncio.gather(*tasks):
            if phash is not None:
                hashed_items.append((res, phash))

    # Cluster visually matching avatars using Hamming distance
    clusters: list[tuple[imagehash.ImageHash, list[CheckResult]]] = []
    for res, phash in hashed_items:
        placed = False
        for anchor_hash, group in clusters:
            if (phash - anchor_hash) <= max_hamming_distance:
                group.append(res)
                placed = True
                break
        if not placed:
            clusters.append((phash, [res]))

    # Only return clusters where 2 or more accounts share the same avatar
    return [
        AvatarMatchGroup(phash=str(anchor), accounts=group)
        for anchor, group in clusters
        if len(group) >= 2
    ]