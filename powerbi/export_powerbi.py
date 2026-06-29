"""Erzeugt eine flache, Power-BI-fertige CSV aus Extraktions- und Haushaltsdaten.

Eine Zeile pro (Rote Nummer x referenziertem Titel). Soll-Beträge stehen als
Jahres-Spalten, damit jede Verknüpfung genau eine Zeile bleibt und die Budget-
Zeitreihe erhalten bleibt. Die Verknüpfungssemantik ist identisch zur Streamlit-App
(app/filters.py): ein Dokument gehört zu (Kapitel K, Titel T), wenn es beide nennt;
exportiert werden nur (K,T)-Paare, die real im Haushalt existieren.
"""

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(_ROOT / "app"))

from data_loader import (  # noqa: E402
    EXTRACTIONS_CSV,
    load_dokumente,
    load_extractions,
    load_haushalt,
)
from filters import extract_rn_id  # noqa: E402

_META_COLS = ["Berichtsdatum", "Absender", "Ressort_Kuerzel"]

DEFAULT_OUTPUT = _ROOT / "data" / "powerbi_export.csv"
_WP_RE = re.compile(r"h(\d+)-")


def _wahlperiode(rn_id: str) -> str:
    m = _WP_RE.match(rn_id)
    return m.group(1) if m else ""


def build_export(
    extractions: pd.DataFrame,
    haushalt: pd.DataFrame,
    dokumente: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Baut die flache Verknüpfungstabelle. Spalten: Stammdaten + Metadaten + Soll_<Jahr>.

    Wird `dokumente` übergeben, werden Berichtsdatum, Absender und Ressort_Kuerzel je
    Dokument ergänzt; sonst bleiben diese Spalten leer.
    """
    years = sorted(haushalt["Jahr"].dropna().unique())
    soll_cols = [f"Soll_{y}" for y in years]

    if dokumente is not None and not dokumente.empty:
        meta_lookup = {
            r["Dokument"]: {c: (r.get(c) or "") for c in _META_COLS}
            for _, r in dokumente.iterrows()
        }
    else:
        meta_lookup = {}
    empty_meta = {c: "" for c in _META_COLS}

    # Soll je (Kapitel, Titel, Jahr) -> pivot auf Jahres-Spalten.
    soll = (
        haushalt.groupby(["Kapitel", "Titel", "Jahr"])["Betrag"]
        .sum()
        .unstack("Jahr", fill_value=0)
        .reindex(columns=years, fill_value=0)
    )
    soll.columns = [f"Soll_{y}" for y in soll.columns]

    bez = haushalt.groupby(["Kapitel", "Titel"])[
        ["Kapitelbezeichnung", "Titelbezeichnung", "Einzelplanbezeichnung"]
    ].first()

    titel_info = bez.join(soll)
    # Schneller Lookup: (Kapitel, Titel) -> dict der Stammdaten.
    info_lookup = {idx: row.to_dict() for idx, row in titel_info.iterrows()}

    rows = []
    for pfad, doc in extractions.groupby("Pfad"):
        kapitel_set = set(doc.loc[doc["Merkmal"] == "Kapitel", "Nummer"])
        titel_rows = doc[doc["Merkmal"] == "Titel"]
        if not kapitel_set or titel_rows.empty:
            continue

        rn_id = extract_rn_id(pfad)
        wp = _wahlperiode(rn_id)
        dok_name = Path(pfad).name
        meta = meta_lookup.get(dok_name, empty_meta)

        for titel, tg in titel_rows.groupby("Nummer"):
            pages = ", ".join(str(p) for p in sorted(tg["Seite"].unique()))
            for kapitel in kapitel_set:
                info = info_lookup.get((kapitel, titel))
                if info is None:
                    continue  # kein realer Haushaltstitel -> kein Treffer
                rows.append(
                    {
                        "Rote_Nummer": rn_id,
                        "Dokument": dok_name,
                        "Wahlperiode": wp,
                        "Berichtsdatum": meta["Berichtsdatum"],
                        "Absender": meta["Absender"],
                        "Ressort_Kuerzel": meta["Ressort_Kuerzel"],
                        "Seiten": pages,
                        "Kapitel": kapitel,
                        "Kapitelbezeichnung": info["Kapitelbezeichnung"],
                        "Titel": titel,
                        "Titelbezeichnung": info["Titelbezeichnung"],
                        "Einzelplanbezeichnung": info["Einzelplanbezeichnung"],
                        **{c: info[c] for c in soll_cols},
                    }
                )

    columns = [
        "Rote_Nummer",
        "Dokument",
        "Wahlperiode",
        "Berichtsdatum",
        "Absender",
        "Ressort_Kuerzel",
        "Seiten",
        "Kapitel",
        "Kapitelbezeichnung",
        "Titel",
        "Titelbezeichnung",
        "Einzelplanbezeichnung",
        *soll_cols,
    ]
    df = pd.DataFrame(rows, columns=columns)
    return df.sort_values(["Kapitel", "Titel", "Rote_Nummer"]).reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Export Rote-Nummern-zu-Titel-Verknüpfungen als flache CSV für Power BI."
    )
    parser.add_argument(
        "-e",
        "--extractions",
        type=Path,
        default=EXTRACTIONS_CSV,
        help=f"Extraktions-CSV (Standard: {EXTRACTIONS_CSV})",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Ausgabe-CSV (Standard: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args()

    extractions = load_extractions(args.extractions)
    haushalt = load_haushalt()
    dokumente = load_dokumente()
    df = build_export(extractions, haushalt, dokumente)

    # utf-8-sig: BOM, damit Power BI Umlaute korrekt erkennt.
    df.to_csv(args.output, index=False, encoding="utf-8-sig")
    print(f"{len(df)} Verknüpfungen → {args.output}")


if __name__ == "__main__":
    main()
