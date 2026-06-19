import argparse
import csv
import sys
from pathlib import Path

import pdfplumber

from patterns import extract_from_page


def extract_pdf(pdf_path: Path, base_dir: Path) -> list[dict]:
    """Extracts all Kapitel/Titel references from one PDF, one row per page+match."""
    rows = []
    rel_path = pdf_path.relative_to(base_dir)

    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                for merkmal, nummer in extract_from_page(text):
                    rows.append({
                        "Pfad": str(rel_path),
                        "Seite": page_num,
                        "Merkmal": merkmal,
                        "Nummer": nummer,
                    })
    except Exception as e:
        print(f"Warning: could not process {pdf_path.name}: {e}", file=sys.stderr)

    return rows


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract Kapitel/Titel references from Rote Nummern PDFs."
    )
    parser.add_argument("pdf_dir", type=Path, help="Directory containing PDF files")
    parser.add_argument(
        "-o", "--output", type=Path, default=Path("extractions.csv"),
        help="Output CSV file (default: extractions.csv)"
    )
    args = parser.parse_args()

    pdf_dir = args.pdf_dir.resolve()
    pdfs = sorted(pdf_dir.rglob("*.pdf"))

    if not pdfs:
        print(f"No PDFs found in {pdf_dir}", file=sys.stderr)
        sys.exit(1)

    all_rows: list[dict] = []
    for pdf_path in pdfs:
        print(f"  {pdf_path.name}...", end=" ", flush=True)
        rows = extract_pdf(pdf_path, pdf_dir)
        print(f"{len(rows)} matches")
        all_rows.extend(rows)

    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["Pfad", "Seite", "Merkmal", "Nummer"])
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"\nTotal: {len(all_rows)} rows → {args.output}")


if __name__ == "__main__":
    main()
