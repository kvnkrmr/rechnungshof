import argparse
import csv
import re
import sys
from pathlib import Path

import pdfplumber

from patterns import extract_from_page
from metadata import extract_metadata

_WP_RE = re.compile(r"h(\d+)-")


def _rote_nummer_id(filename: str) -> str:
    """'h19-0089.G-v.pdf' -> 'h19-0089.G'."""
    return filename.replace("-v.pdf", "")


def _wahlperiode(filename: str) -> str:
    m = _WP_RE.match(filename)
    return m.group(1) if m else ""


def extract_pdf(pdf_path: Path, base_dir: Path) -> tuple[list[dict], dict]:
    """Extrahiert Titelreferenzen (eine Zeile je Seite+Treffer) und eine Dokument-
    Zusammenfassung (Metadaten + Relevanz) aus einer PDF."""
    rows = []
    rel_path = pdf_path.relative_to(base_dir)
    first_page_text = ""
    page_count = 0

    try:
        with pdfplumber.open(pdf_path) as pdf:
            page_count = len(pdf.pages)
            for page_num, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                if page_num == 1:
                    first_page_text = text
                for merkmal, nummer in extract_from_page(text):
                    rows.append(
                        {
                            "Pfad": str(rel_path),
                            "Seite": page_num,
                            "Merkmal": merkmal,
                            "Nummer": nummer,
                        }
                    )
    except Exception as e:
        print(f"Warning: could not process {pdf_path.name}: {e}", file=sys.stderr)

    meta = extract_metadata(first_page_text)
    titel_count = sum(1 for r in rows if r["Merkmal"] == "Titel")
    summary = {
        "Dokument": pdf_path.name,
        "Rote_Nummer": _rote_nummer_id(pdf_path.name),
        "Wahlperiode": _wahlperiode(pdf_path.name),
        "Berichtsdatum": meta["berichtsdatum"],
        "Absender": meta["absender"],
        "Ressort_Kuerzel": meta["ressort_kuerzel"],
        "Seitenzahl": page_count,
        "Anzahl_Titelreferenzen": titel_count,
        "Haushaltsrelevant": "ja" if titel_count > 0 else "unklar",
    }
    return rows, summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract Kapitel/Titel references and document metadata from Rote Nummern PDFs."
    )
    parser.add_argument("pdf_dir", type=Path, help="Directory containing PDF files")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("extractions.csv"),
        help="Output CSV for references (default: extractions.csv)",
    )
    args = parser.parse_args()

    pdf_dir = args.pdf_dir.resolve()
    pdfs = sorted(pdf_dir.rglob("*.pdf"))

    if not pdfs:
        print(f"No PDFs found in {pdf_dir}", file=sys.stderr)
        sys.exit(1)

    all_rows: list[dict] = []
    summaries: list[dict] = []
    for pdf_path in pdfs:
        print(f"  {pdf_path.name}...", end=" ", flush=True)
        rows, summary = extract_pdf(pdf_path, pdf_dir)
        print(f"{len(rows)} matches")
        all_rows.extend(rows)
        summaries.append(summary)

    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["Pfad", "Seite", "Merkmal", "Nummer"])
        writer.writeheader()
        writer.writerows(all_rows)

    dok_path = args.output.parent / "dokumente.csv"
    dok_fields = [
        "Dokument",
        "Rote_Nummer",
        "Wahlperiode",
        "Berichtsdatum",
        "Absender",
        "Ressort_Kuerzel",
        "Seitenzahl",
        "Anzahl_Titelreferenzen",
        "Haushaltsrelevant",
    ]
    # utf-8-sig: BOM, damit Excel/Power BI Umlaute korrekt erkennt.
    with open(dok_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=dok_fields)
        writer.writeheader()
        writer.writerows(summaries)

    relevant = sum(1 for s in summaries if s["Haushaltsrelevant"] == "ja")
    print(f"\nTotal: {len(all_rows)} rows → {args.output}")
    print(f"Dokumente: {len(summaries)} ({relevant} haushaltsrelevant) → {dok_path}")


if __name__ == "__main__":
    main()
