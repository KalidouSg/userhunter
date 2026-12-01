import re


def generate_permutations(
    raw_input: str,
    extra_hints: list[str] | None = None,
    limit: int = 20,
) -> list[str]:
    """
    Generates OSINT handle permutations using structural patterns:
    name splitting, initials, truncations, character doubling,
    leetspeak, and optional user-supplied hints (years, keywords).
    """
    cleaned = raw_input.strip().lower()
    # Split by spaces, dots, underscores, or hyphens
    tokens = [t for t in re.split(r"[\s._-]+", cleaned) if t]

    candidates: list[str] = []

    if len(tokens) >= 2:
        first, last = tokens[0], tokens[-1]
        joined = "".join(tokens)

        # 1. Full name combinations & separators
        for sep in ("", ".", "_", "-"):
            candidates.append(f"{first}{sep}{last}")
            candidates.append(f"{last}{sep}{first}")

        # 2. Initials & shortcuts (e.g., ksaghouane, k.saghouane, khalids, ks)
        candidates.extend([
            f"{first[0]}{last}",
            f"{first[0]}.{last}",
            f"{first[0]}_{last}",
            f"{first}{last[0]}",
            f"{first}_{last[0]}",
            f"{last}{first[0]}",
            f"{first[:3]}{last[:3]}",
        ])

        # Also include standalone first and last names as base roots
        roots = [joined, first, last]
    else:
        root = tokens[0] if tokens else cleaned
        # Strip trailing digits to recover base handle (e.g., khalid99 -> khalid)
        alpha_root = re.sub(r"\d+$", "", root) or root
        roots = [root] if root == alpha_root else [root, alpha_root]

    # 3. Structural mutations on root handles (truncations, doubling, leetspeak)
    for r in roots:
        candidates.append(r)
        candidates.append(f"{r}_")
        candidates.append(f"_{r}")
        candidates.append(f"{r}{r[-1]}")  # Last-letter doubling (e.g., khalidd)

        # Shortened / truncated prefixes (4 to 6 chars if handle is long)
        if len(r) >= 6:
            candidates.append(r[:4])
            candidates.append(r[:5])

        # Subtle leetspeak swap (a->4, e->3, o->0)
        leet = r.translate(str.maketrans({"a": "4", "e": "3", "o": "0"}))
        if leet != r:
            candidates.append(leet)

    # 4. Combine primary root with any optional hints (e.g., birth year, location)
    if extra_hints and roots:
        primary = roots[0]
        for hint in extra_hints:
            h = hint.strip().lower()
            if h:
                candidates.extend([f"{primary}{h}", f"{primary}_{h}", f"{primary}.{h}"])

    # Deduplicate while preserving priority order
    seen: set[str] = set()
    result: list[str] = []
    for c in candidates:
        if len(c) >= 2 and c not in seen:
            seen.add(c)
            result.append(c)

    return result[:limit]