import json
from pathlib import Path
import httpx

WMN_URL = "https://raw.githubusercontent.com/WebBreacher/WhatsMyName/main/wmn-data.json"


def sync_whatsmyname(target_path: Path, source_url: str = WMN_URL) -> tuple[int, int]:
    """
    Downloads the WhatsMyName JSON dataset, converts GET-compatible entries
    into UserHunter's Site schema, and merges them with existing sites.

    Returns (added_count, total_count).
    """
    response = httpx.get(source_url, timeout=20.0, follow_redirects=True)
    response.raise_for_status()
    raw_wmn = response.json()

    # Load existing sites so custom entries are preserved
    existing_sites: list[dict] = []
    if target_path.exists():
        existing_sites = json.loads(target_path.read_text(encoding="utf-8"))

    seen_names = {s["name"].strip().lower() for s in existing_sites}
    added_count = 0

    for entry in raw_wmn.get("sites", []):
        # Skip POST-only API endpoints
        if entry.get("post_body"):
            continue

        name = entry.get("name", "").strip()
        uri_check = entry.get("uri_check", "").strip()

        if not name or "{account}" not in uri_check:
            continue

        if name.lower() in seen_names:
            continue

        formatted_url = uri_check.replace("{account}", "{username}")
        e_string = (entry.get("e_string") or "").strip()
        m_string = (entry.get("m_string") or "").strip()

        site_obj: dict = {
            "name": name,
            "url": formatted_url,
        }

        if e_string:
            site_obj["check_type"] = "message"
            site_obj["found_keyword"] = e_string.replace("{account}", "{username}")
        elif m_string:
            site_obj["check_type"] = "message"
            site_obj["missing_keyword"] = m_string.replace("{account}", "{username}")
        else:
            site_obj["check_type"] = "status"

        existing_sites.append(site_obj)
        seen_names.add(name.lower())
        added_count += 1

    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_text(json.dumps(existing_sites, indent=2, ensure_ascii=False), encoding="utf-8")

    return added_count, len(existing_sites)