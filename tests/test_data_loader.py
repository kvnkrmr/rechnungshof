import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "app"))
from data_loader import get_titel_list, load_extractions, load_haushalt

SAMPLE_CSV = Path(__file__).parent.parent / "data" / "sample_extractions.csv"


@pytest.fixture(scope="module")
def haushalt():
    # Loading all three Doppelhaushalt files is expensive; do it once per module.
    return load_haushalt()


def test_load_extractions_columns():
    df = load_extractions(SAMPLE_CSV)
    assert set(["Pfad", "Seite", "Merkmal", "Nummer"]).issubset(df.columns)


def test_load_extractions_nummer_is_string():
    df = load_extractions(SAMPLE_CSV)
    assert pd.api.types.is_string_dtype(df["Nummer"])


def test_load_extractions_row_count():
    df = load_extractions(SAMPLE_CSV)
    assert len(df) == 16


def test_load_haushalt_columns(haushalt):
    for col in [
        "Kapitel",
        "Titel",
        "Titelbezeichnung",
        "Kapitelbezeichnung",
        "Einzelplanbezeichnung",
        "Jahr",
        "Betrag",
        "Haushaltsplan",
    ]:
        assert col in haushalt.columns, f"Missing column: {col}"


def test_load_haushalt_kapitel_zero_padded(haushalt):
    assert haushalt["Kapitel"].str.len().eq(4).all()


def test_load_haushalt_titel_zero_padded(haushalt):
    assert haushalt["Titel"].str.len().eq(5).all()


def test_load_haushalt_spans_all_six_years(haushalt):
    assert set(haushalt["Jahr"].unique()) == {"2020", "2021", "2022", "2023", "2024", "2025"}


def test_load_haushalt_has_three_haushaltsplaene(haushalt):
    assert set(haushalt["Haushaltsplan"].unique()) == {"2020/2021", "2022/2023", "2024/2025"}


def test_load_haushalt_wide_2020_file_melted_into_long_rows(haushalt):
    # The 2020/21 file is wide (Ansatz 2020 / Ansatz 2021 columns); it must be
    # unpivoted so that year 2020 carries real Soll amounts.
    rows_2020 = haushalt[haushalt["Jahr"] == "2020"]
    assert len(rows_2020) > 0
    assert (rows_2020["Betrag"] > 0).any()


def test_load_haushalt_betrag_numeric(haushalt):
    assert pd.api.types.is_numeric_dtype(haushalt["Betrag"])


def test_get_titel_list_composite_key_unique(haushalt):
    titel_list = get_titel_list(haushalt)
    # Titel numbers repeat across Kapitel; only the (Kapitel, Titel) pair is unique.
    assert not titel_list.duplicated(subset=["Kapitel", "Titel"]).any()


def test_get_titel_list_keeps_repeated_titel_numbers(haushalt):
    titel_list = get_titel_list(haushalt)
    # A Titel number that lives in multiple Kapitel must appear multiple times.
    assert not titel_list["Titel"].is_unique
    # And the row count must match the distinct (Kapitel, Titel) pairs in the source.
    expected = haushalt[["Kapitel", "Titel"]].drop_duplicates().shape[0]
    assert len(titel_list) == expected


def test_get_titel_list_columns(haushalt):
    titel_list = get_titel_list(haushalt)
    for col in [
        "Titel",
        "Titelbezeichnung",
        "Kapitel",
        "Kapitelbezeichnung",
        "Einzelplanbezeichnung",
    ]:
        assert col in titel_list.columns


def test_get_titel_list_accepts_year_filtered_subset(haushalt):
    # The app scopes the title list by Haushaltsplan; get_titel_list must work on a subset.
    subset = haushalt[haushalt["Haushaltsplan"] == "2020/2021"]
    titel_list = get_titel_list(subset)
    assert len(titel_list) > 0
    assert not titel_list.duplicated(subset=["Kapitel", "Titel"]).any()
