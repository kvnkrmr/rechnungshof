from pathlib import Path

import pandas as pd


def get_rote_nummern_for_titel(
    extractions: pd.DataFrame, kapitel_nr: str, titel_nr: str
) -> pd.DataFrame:
    """Returns the Titel-rows from documents that reference BOTH the given Kapitel and
    Titel. A Titel number is only meaningful within a Kapitel, so we require the document
    to also mention the Kapitel; otherwise the same 5-digit Titel would match unrelated
    chapters."""
    titel_rows = extractions[
        (extractions["Merkmal"] == "Titel") & (extractions["Nummer"] == titel_nr)
    ]
    kapitel_docs = extractions.loc[
        (extractions["Merkmal"] == "Kapitel") & (extractions["Nummer"] == kapitel_nr),
        "Pfad",
    ].unique()
    result = titel_rows[titel_rows["Pfad"].isin(kapitel_docs)]
    return result[["Pfad", "Seite"]].reset_index(drop=True)


def get_budget_for_titel(haushalt: pd.DataFrame, kapitel_nr: str, titel_nr: str) -> dict:
    """Returns budget info for the given (Kapitel, Titel) pair. Empty dict if not found."""
    rows = haushalt[(haushalt["Kapitel"] == kapitel_nr) & (haushalt["Titel"] == titel_nr)]
    if rows.empty:
        return {}
    by_year = rows.groupby("Jahr")["Betrag"].sum()
    row = rows.iloc[0]
    result = {
        "Titelbezeichnung": row["Titelbezeichnung"],
        "Kapitelbezeichnung": row["Kapitelbezeichnung"],
        "Einzelplanbezeichnung": row["Einzelplanbezeichnung"],
    }
    for jahr, betrag in by_year.items():
        result[f"Betrag_Soll_{jahr}"] = betrag
    return result


def extract_rn_id(pfad: str) -> str:
    """'h19-0089.G-v.pdf' -> 'h19-0089.G', also handles full paths."""
    name = Path(pfad).name
    return name.replace("-v.pdf", "")
