import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "app"))
from filters import extract_rn_id, get_budget_for_titel, get_rote_nummern_for_titel


@pytest.fixture
def sample_extractions():
    # h19-0089.G references Kapitel 0730 + Titel 68235.
    # h19-0250 references Kapitel 1024 + Titel 89360, and Kapitel 1140 + Titel 68356.
    # h19-9999 references Titel 68235 but under a DIFFERENT Kapitel (3300) — must not
    # bleed into the 0730/68235 result.
    return pd.DataFrame(
        {
            "Pfad": [
                "h19-0089.G-v.pdf",
                "h19-0089.G-v.pdf",
                "h19-0250-v.pdf",
                "h19-0250-v.pdf",
                "h19-0250-v.pdf",
                "h19-0250-v.pdf",
                "h19-9999-v.pdf",
                "h19-9999-v.pdf",
            ],
            "Seite": [2, 2, 1, 1, 3, 3, 1, 1],
            "Merkmal": [
                "Kapitel",
                "Titel",
                "Kapitel",
                "Titel",
                "Kapitel",
                "Titel",
                "Kapitel",
                "Titel",
            ],
            "Nummer": [
                "0730",
                "68235",
                "1024",
                "89360",
                "1140",
                "68356",
                "3300",
                "68235",
            ],
        }
    )


@pytest.fixture
def sample_haushalt():
    # Titel 68235 exists in TWO Kapitel (0730 and 3300) with different budgets,
    # so the composite key must disambiguate.
    return pd.DataFrame(
        {
            "Titel": ["68235", "89360", "68356", "68235"],
            "Titelbezeichnung": [
                "Zuschuss an Verkehr",
                "Zuschuss FC Union",
                "Öffentl. Beschäftigung",
                "Anderer Zweck",
            ],
            "Kapitel": ["0730", "1024", "1140", "3300"],
            "Kapitelbezeichnung": ["Verkehr", "Bildung Zentral", "Arbeit", "Wissenschaft"],
            "Einzelplanbezeichnung": ["SenUMVK", "SenBJF", "SenAS", "SenWGP"],
            "Jahr": ["2024", "2024", "2024", "2024"],
            "Betrag": [1000000, 500000, 200000, 7000000],
        }
    )


def test_get_rote_nummern_finds_match_for_correct_kapitel(sample_extractions):
    result = get_rote_nummern_for_titel(sample_extractions, "0730", "68235")
    assert len(result) == 1
    assert result.iloc[0]["Pfad"] == "h19-0089.G-v.pdf"


def test_get_rote_nummern_excludes_other_kapitel(sample_extractions):
    # h19-9999 mentions Titel 68235 but under Kapitel 3300, not 0730 — must be excluded.
    result = get_rote_nummern_for_titel(sample_extractions, "0730", "68235")
    assert "h19-9999-v.pdf" not in result["Pfad"].values


def test_get_rote_nummern_matches_other_kapitel_for_same_titel(sample_extractions):
    result = get_rote_nummern_for_titel(sample_extractions, "3300", "68235")
    assert len(result) == 1
    assert result.iloc[0]["Pfad"] == "h19-9999-v.pdf"


def test_get_rote_nummern_no_match(sample_extractions):
    result = get_rote_nummern_for_titel(sample_extractions, "0730", "99999")
    assert len(result) == 0


def test_get_rote_nummern_requires_kapitel_cooccurrence(sample_extractions):
    # Titel 89360 exists, but not under Kapitel 9999 in any document.
    result = get_rote_nummern_for_titel(sample_extractions, "9999", "89360")
    assert len(result) == 0


def test_get_budget_for_titel_uses_composite_key(sample_haushalt):
    result = get_budget_for_titel(sample_haushalt, "0730", "68235")
    assert result["Titelbezeichnung"] == "Zuschuss an Verkehr"
    assert result["Betrag_Soll_2024"] == 1000000  # NOT 1000000 + 7000000


def test_get_budget_for_titel_other_kapitel(sample_haushalt):
    result = get_budget_for_titel(sample_haushalt, "3300", "68235")
    assert result["Titelbezeichnung"] == "Anderer Zweck"
    assert result["Betrag_Soll_2024"] == 7000000


def test_get_budget_for_titel_not_found(sample_haushalt):
    result = get_budget_for_titel(sample_haushalt, "0730", "00000")
    assert result == {}


def test_extract_rn_id():
    assert extract_rn_id("h19-0089.G-v.pdf") == "h19-0089.G"
    assert extract_rn_id("h19-0015-v.pdf") == "h19-0015"
    assert extract_rn_id("downloads/19/h19-0089.G-v.pdf") == "h19-0089.G"
