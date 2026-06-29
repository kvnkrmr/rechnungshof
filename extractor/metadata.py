"""Extraktion von Dokument-Metadaten aus dem PDF-Kopf einer Roten Nummer.

Reine Funktionen ohne pdfplumber-Abhängigkeit, damit sie isoliert testbar sind:
`extract_metadata(text)` erwartet den Text der ersten Seite und liefert Berichtsdatum
(ISO), Absender und Ressort-Kürzel. Alle Felder sind best-effort; nicht erkennbare
Angaben bleiben leer.
"""

import re

_MONATE = {
    "januar": 1,
    "februar": 2,
    "märz": 3,
    "maerz": 3,
    "april": 4,
    "mai": 5,
    "juni": 6,
    "juli": 7,
    "august": 8,
    "september": 9,
    "oktober": 10,
    "november": 11,
    "dezember": 12,
}

_DATUM_NUM = re.compile(r"\b(\d{1,2})\.\s?(\d{1,2})\.\s?(\d{4})\b")
_DATUM_TEXT = re.compile(r"\b(\d{1,2})\.\s?([A-Za-zäöüÄÖÜ]+)\s+(\d{4})\b")
_MAIL = re.compile(r"@([A-Za-z0-9]+)\.berlin\.de", re.IGNORECASE)
# Bricht die Kopf-Continuation an Telefon-/Adress-/Aktenzeichen-Tokens ab.
_CONT_STOP = re.compile(r"(\d|Tel\.|Telefon|App\.|–|@)")


def _parse_datum(fragment: str) -> str:
    """Findet das erste Datum (numerisch oder ausgeschrieben) und gibt es als ISO zurück."""
    m = _DATUM_NUM.search(fragment)
    if m:
        tag, monat, jahr = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= monat <= 12 and 1 <= tag <= 31:
            return f"{jahr:04d}-{monat:02d}-{tag:02d}"
    m = _DATUM_TEXT.search(fragment)
    if m:
        monat = _MONATE.get(m.group(2).lower())
        if monat:
            tag, jahr = int(m.group(1)), int(m.group(3))
            if 1 <= tag <= 31:
                return f"{jahr:04d}-{monat:02d}-{tag:02d}"
    return ""


def _extract_datum(text: str) -> str:
    """Bevorzugt das Datum nach 'Berlin, den' bzw. 'Stand:', sonst das erste im Kopf."""
    for anker in ("Berlin, den", "Stand:"):
        idx = text.find(anker)
        if idx != -1:
            datum = _parse_datum(text[idx + len(anker) : idx + len(anker) + 40])
            if datum:
                return datum
    return _parse_datum(text[:500])


def _extract_absender(text: str) -> str:
    """Organisationsname aus den ersten Kopfzeilen (vor 'Berlin, den' / Datum)."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return ""
    first = lines[0]
    # Alles ab 'Berlin, den' bzw. dem ersten Datum abschneiden.
    first = re.split(r"Berlin, den|\bBerlin,", first)[0].strip()
    first = _DATUM_NUM.split(first)[0]
    first = _DATUM_TEXT.split(first)[0].strip().rstrip(",").strip()

    if not (first.startswith("Senatsverwaltung") or first.startswith("Bezirksamt")):
        # Unbekannter Absendertyp: erste Zeile, aber Rausch-Token verwerfen
        # (z.B. 'Stand:' bei Abghs-Statuslisten oder eine reine Seitenzahl '1').
        first = re.sub(r"^Stand:\s*", "", first).strip()
        if not re.search(r"[A-Za-zÄÖÜäöü]", first) or len(first) < 3:
            return ""
        return first

    # Umgebrochener Name: Zeile 1 endete vor 'Berlin' mit Komma -> 2. Zeile anhängen.
    raw_first = lines[0]
    before_berlin = re.split(r"Berlin", raw_first)[0].rstrip()
    if before_berlin.endswith(",") and len(lines) > 1:
        cont = _CONT_STOP.split(lines[1])[0].strip()
        if cont:
            # first hatte sein Komma via rstrip verloren -> beim Zusammensetzen erhalten.
            first = f"{first}, {cont}".strip()
    return first


def extract_metadata(text: str) -> dict:
    """Liefert {berichtsdatum, absender, ressort_kuerzel} aus dem Seite-1-Text."""
    mail = _MAIL.search(text or "")
    return {
        "berichtsdatum": _extract_datum(text or ""),
        "absender": _extract_absender(text or ""),
        "ressort_kuerzel": mail.group(1).upper() if mail else "",
    }
