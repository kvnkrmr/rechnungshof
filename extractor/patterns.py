import re
from typing import List, Tuple

KAPITEL_RE = re.compile(r"\bKapitel\s+(\d{3,4})\b", re.IGNORECASE)
EINZEL_KAP_RE = re.compile(r"\bEinzelplan[/-]Kapitel\s+\d+[/-](\d{3,4})\b", re.IGNORECASE)
TITEL_RE = re.compile(r"\bTitel\s+(\d{5})((?:[/]\d{5})*)", re.IGNORECASE)


def extract_from_page(text: str) -> List[Tuple[str, str]]:
    """Returns deduplicated list of (Merkmal, Nummer) found in page text."""
    results: List[Tuple[str, str]] = []
    seen: set = set()

    def add(merkmal: str, nummer: str) -> None:
        key = (merkmal, nummer)
        if key not in seen:
            seen.add(key)
            results.append(key)

    for m in KAPITEL_RE.finditer(text):
        add("Kapitel", m.group(1).zfill(4))

    for m in EINZEL_KAP_RE.finditer(text):
        add("Kapitel", m.group(1).zfill(4))

    for m in TITEL_RE.finditer(text):
        add("Titel", m.group(1))
        for extra in m.group(2).split("/"):
            if extra:
                add("Titel", extra)

    return results
