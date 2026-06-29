import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "extractor"))
from patterns import extract_from_page

PDF_DIR = Path(__file__).parent.parent / "rote_nummern_datengrundlage" / "Rote Nummern"


def test_explicit_kapitel():
    result = extract_from_page("Kapitel 0730 – Verkehr")
    assert ("Kapitel", "0730") in result


def test_kapitel_normalized_to_4digits():
    result = extract_from_page("Kapitel 730 – Verkehr")
    assert ("Kapitel", "0730") in result
    assert ("Kapitel", "730") not in result


def test_kapitel_rejects_five_digits():
    # A 5-digit run after "Kapitel" is not a valid Kapitel (Kapitel are 4-digit).
    result = extract_from_page("Kapitel 12345 ist ungültig")
    assert not any(merkmal == "Kapitel" for merkmal, _ in result)


def test_explicit_titel():
    result = extract_from_page("Titel 68235 – Zuschuss")
    assert ("Titel", "68235") in result


def test_kapitel_and_titel_same_line():
    result = extract_from_page("Kapitel 1024, Titel 89360")
    assert ("Kapitel", "1024") in result
    assert ("Titel", "89360") in result


def test_kapitel_and_titel_separate_lines():
    result = extract_from_page("Kapitel 0730\nTitel 68235")
    assert ("Kapitel", "0730") in result
    assert ("Titel", "68235") in result


def test_slash_titel():
    result = extract_from_page("Titel 54004/42701")
    assert ("Titel", "54004") in result
    assert ("Titel", "42701") in result


def test_einzelplan_kapitel_notation():
    result = extract_from_page("Einzelplan/Kapitel 15/1510")
    assert ("Kapitel", "1510") in result
    assert ("Kapitel", "0015") not in result  # Einzelplan-Nummer darf nicht extrahiert werden


def test_inline_notation():
    result = extract_from_page("aus dem Kapitel 0510/Titel 54010 – Dienstleistungen")
    assert ("Kapitel", "0510") in result
    assert ("Titel", "54010") in result


def test_no_match():
    result = extract_from_page("Bericht über den Stand der Dinge.")
    assert result == []


def test_deduplication_within_page():
    result = extract_from_page("Kapitel 0730 und nochmals Kapitel 0730")
    kapitel_hits = [r for r in result if r == ("Kapitel", "0730")]
    assert len(kapitel_hits) == 1


def test_integration_h19_0089g():
    """h19-0089.G-v.pdf enthält Kapitel 0730 und Titel 68235 auf Seite 3."""
    import pdfplumber

    pdf_path = PDF_DIR / "h19-0089.G-v.pdf"
    if not pdf_path.exists():
        pytest.skip("PDF not available")
    with pdfplumber.open(pdf_path) as pdf:
        page_text = pdf.pages[1].extract_text() or ""  # index 1 = Seite 2
    result = extract_from_page(page_text)
    assert ("Kapitel", "0730") in result
    assert ("Titel", "68235") in result
