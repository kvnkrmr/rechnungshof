from pathlib import Path

import pandas as pd

_ROOT = Path(__file__).parent.parent
_HAUSHALT_DIR = _ROOT / "rote_nummern_datengrundlage" / "Haushaltsdaten"

# Kept for backward-compatible imports; the 2024/25 plan in long-CSV form.
HAUSHALT_CSV = _HAUSHALT_DIR / "csv-opendata_doppelhaushalt_2024_2025.csv"
EXTRACTIONS_CSV = _ROOT / "data" / "extractions.csv"
DOKUMENTE_CSV = _ROOT / "data" / "dokumente.csv"

_DOKUMENTE_COLS = [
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

# Columns the app relies on, in the unified long format.
_HAUSHALT_COLS = [
    "Kapitel",
    "Kapitelbezeichnung",
    "Einzelplanbezeichnung",
    "Titel",
    "Titelbezeichnung",
    "Jahr",
    "Betrag",
]


def load_extractions(path: Path = EXTRACTIONS_CSV) -> pd.DataFrame:
    df = pd.read_csv(path, dtype={"Nummer": str, "Seite": int})
    df["Nummer"] = df["Nummer"].str.strip()
    return df


def load_dokumente(path: Path = DOKUMENTE_CSV) -> pd.DataFrame:
    """Lädt die Dokument-Metadaten (Berichtsdatum, Ressort, Relevanz). Liefert einen
    leeren DataFrame mit allen Spalten, falls die Datei (noch) nicht existiert."""
    if not path.exists():
        return pd.DataFrame(columns=_DOKUMENTE_COLS)
    return pd.read_csv(path, dtype=str).fillna("")


def _read_long_csv(path: Path) -> pd.DataFrame:
    """2024/25 plan: semicolon-separated, latin-1, already long (Jahr/Betrag)."""
    df = pd.read_csv(path, sep=";", encoding="latin-1", dtype=str)
    return df[_HAUSHALT_COLS]


def _read_long_xlsx(path: Path) -> pd.DataFrame:
    """2022/23 plan: Excel, already long (Jahr/Betrag)."""
    df = pd.read_excel(path, dtype=str)
    return df[_HAUSHALT_COLS]


def _read_wide_xlsx(path: Path) -> pd.DataFrame:
    """2020/21 plan: Excel in WIDE form ('Ansatz 2020 in €', 'Ansatz 2021 in €').
    Unpivot the two amount columns into long (Jahr, Betrag) rows."""
    df = pd.read_excel(path, dtype=str)
    ansatz_cols = {c: c.split()[1] for c in df.columns if c.startswith("Ansatz")}
    id_cols = [
        "Kapitel",
        "Kapitelbezeichnung",
        "Einzelplanbezeichnung",
        "Titel",
        "Titelbezeichnung",
    ]
    long = df.melt(
        id_vars=id_cols,
        value_vars=list(ansatz_cols),
        var_name="_ansatz_col",
        value_name="Betrag",
    )
    long["Jahr"] = long["_ansatz_col"].map(ansatz_cols)
    return long[_HAUSHALT_COLS]


def _plan_for_year(jahr: str) -> str:
    """Maps a budget year to its Doppelhaushalt label, e.g. 2023 -> '2022/2023'."""
    y = int(jahr)
    start = y if y % 2 == 0 else y - 1
    return f"{start}/{start + 1}"


def load_haushalt() -> pd.DataFrame:
    """Loads and unifies all three Doppelhaushalt files (2020–2025) into one
    long-format DataFrame with a derived 'Haushaltsplan' column."""
    frames = [
        _read_long_csv(HAUSHALT_CSV),
        _read_long_xlsx(_HAUSHALT_DIR / "opendata_doppelhaushalt_2022_2023.xlsx"),
        _read_wide_xlsx(_HAUSHALT_DIR / "opendata_doppelhaushalt_2020_2021.xlsx"),
    ]
    df = pd.concat(frames, ignore_index=True)

    df["Kapitel"] = df["Kapitel"].str.strip().str.zfill(4)
    df["Titel"] = df["Titel"].str.strip().str.zfill(5)
    df["Jahr"] = df["Jahr"].str.strip()
    df["Betrag"] = pd.to_numeric(df["Betrag"], errors="coerce").fillna(0)

    # Drop rows that are not concrete titles (aggregates have no 5-digit Titel).
    df = df[df["Titel"].str.fullmatch(r"\d{5}")].copy()

    df["Haushaltsplan"] = df["Jahr"].map(_plan_for_year)
    return df.reset_index(drop=True)


def get_titel_list(haushalt: pd.DataFrame) -> pd.DataFrame:
    cols = ["Titel", "Titelbezeichnung", "Kapitel", "Kapitelbezeichnung", "Einzelplanbezeichnung"]
    # A Titel number is only unique within a Kapitel, so dedup on the (Kapitel, Titel) pair.
    return (
        haushalt[cols]
        .drop_duplicates(subset=["Kapitel", "Titel"])
        .sort_values(["Kapitel", "Titel"])
        .reset_index(drop=True)
    )
