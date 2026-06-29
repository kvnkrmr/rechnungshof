import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "app"))
sys.path.insert(0, str(Path(__file__).parent.parent / "powerbi"))

from export_powerbi import build_export  # noqa: E402
from filters import get_rote_nummern_for_titel  # noqa: E402


@pytest.fixture
def sample_extractions():
    # h19-0250 nennt Kapitel {1024, 1140} und Titel {89360, 68356}. Nur die real
    # existierenden Paare (1024,89360) und (1140,68356) dürfen entstehen — die
    # Kreuzprodukt-Kombinationen (1024,68356)/(1140,89360) sind keine echten Titel.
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
    # (0730,68235) mit zwei Jahren; (1024,89360) nur 2024 -> Soll_2025 muss 0 sein.
    # Titel 68235 in zwei Kapiteln (0730/3300) => zusammengesetzter Schlüssel nötig.
    return pd.DataFrame(
        {
            "Kapitel": ["0730", "0730", "1024", "1140", "3300"],
            "Titel": ["68235", "68235", "89360", "68356", "68235"],
            "Kapitelbezeichnung": ["Verkehr", "Verkehr", "Bildung", "Arbeit", "Wissenschaft"],
            "Titelbezeichnung": [
                "Zuschuss Verkehr",
                "Zuschuss Verkehr",
                "Zuschuss FC Union",
                "Beschäftigung",
                "Anderer Zweck",
            ],
            "Einzelplanbezeichnung": ["SenUMVK", "SenUMVK", "SenBJF", "SenAS", "SenWGP"],
            "Jahr": ["2024", "2025", "2024", "2024", "2024"],
            "Betrag": [1000000, 1100000, 500000, 200000, 7000000],
        }
    )


def test_grain_one_row_per_rn_kapitel_titel(sample_extractions, sample_haushalt):
    df = build_export(sample_extractions, sample_haushalt)
    keys = df[["Rote_Nummer", "Kapitel", "Titel"]]
    assert not keys.duplicated().any()
    assert len(df) == 4  # 0089.G/0730/68235, 0250/1024/89360, 0250/1140/68356, 9999/3300/68235


def test_soll_pivot_columns_and_values(sample_extractions, sample_haushalt):
    df = build_export(sample_extractions, sample_haushalt)
    assert "Soll_2024" in df.columns and "Soll_2025" in df.columns
    row = df[(df["Kapitel"] == "0730") & (df["Titel"] == "68235")].iloc[0]
    assert row["Soll_2024"] == 1000000
    assert row["Soll_2025"] == 1100000


def test_missing_year_is_zero(sample_extractions, sample_haushalt):
    df = build_export(sample_extractions, sample_haushalt)
    row = df[(df["Kapitel"] == "1024") & (df["Titel"] == "89360")].iloc[0]
    assert row["Soll_2025"] == 0


def test_cross_product_invalid_pairs_excluded(sample_extractions, sample_haushalt):
    df = build_export(sample_extractions, sample_haushalt)
    pairs = set(zip(df["Kapitel"], df["Titel"]))
    assert ("1024", "68356") not in pairs
    assert ("1140", "89360") not in pairs


def test_only_haushalt_pairs_appear(sample_extractions, sample_haushalt):
    df = build_export(sample_extractions, sample_haushalt)
    valid = set(zip(sample_haushalt["Kapitel"], sample_haushalt["Titel"]))
    assert set(zip(df["Kapitel"], df["Titel"])).issubset(valid)


def test_metadata_columns(sample_extractions, sample_haushalt):
    df = build_export(sample_extractions, sample_haushalt)
    row = df[df["Rote_Nummer"] == "h19-0089.G"].iloc[0]
    assert row["Wahlperiode"] == "19"
    assert row["Seiten"] == "2"
    assert row["Dokument"] == "h19-0089.G-v.pdf"


@pytest.fixture
def sample_dokumente():
    return pd.DataFrame(
        {
            "Dokument": ["h19-0089.G-v.pdf", "h19-0250-v.pdf"],
            "Berichtsdatum": ["2022-11-30", "2022-04-20"],
            "Absender": ["Senatsverwaltung für Umwelt", "Senatsverwaltung für Finanzen"],
            "Ressort_Kuerzel": ["SENUMVK", "SENFIN"],
        }
    )


def test_metadata_joined_when_provided(sample_extractions, sample_haushalt, sample_dokumente):
    df = build_export(sample_extractions, sample_haushalt, sample_dokumente)
    row = df[df["Rote_Nummer"] == "h19-0089.G"].iloc[0]
    assert row["Berichtsdatum"] == "2022-11-30"
    assert row["Ressort_Kuerzel"] == "SENUMVK"
    assert row["Absender"] == "Senatsverwaltung für Umwelt"


def test_metadata_empty_when_missing(sample_extractions, sample_haushalt):
    # Ohne dokumente bleiben die Metadaten-Spalten vorhanden, aber leer.
    df = build_export(sample_extractions, sample_haushalt)
    assert "Berichtsdatum" in df.columns
    assert (df["Berichtsdatum"] == "").all()


def test_metadata_missing_document_is_empty(sample_extractions, sample_haushalt, sample_dokumente):
    # h19-9999 ist nicht in sample_dokumente -> leere Metadaten, kein Fehler.
    df = build_export(sample_extractions, sample_haushalt, sample_dokumente)
    row = df[df["Rote_Nummer"] == "h19-9999"].iloc[0]
    assert row["Berichtsdatum"] == ""
    assert row["Ressort_Kuerzel"] == ""


def test_consistency_with_app_linkage(sample_extractions, sample_haushalt):
    # Die je Titel exportierten Dokumente müssen mit der App-Verknüpfung übereinstimmen.
    df = build_export(sample_extractions, sample_haushalt)
    for kapitel, titel in [("0730", "68235"), ("3300", "68235"), ("1140", "68356")]:
        app_docs = {
            Path(p).name
            for p in get_rote_nummern_for_titel(sample_extractions, kapitel, titel)["Pfad"]
        }
        export_docs = set(df[(df["Kapitel"] == kapitel) & (df["Titel"] == titel)]["Dokument"])
        assert app_docs == export_docs
