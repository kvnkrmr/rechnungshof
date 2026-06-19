import streamlit as st
import pandas as pd
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from data_loader import load_extractions, load_haushalt, get_titel_list, EXTRACTIONS_CSV
from filters import get_rote_nummern_for_titel, get_budget_for_titel, extract_rn_id

ALLE_PLAENE = "Alle (2020–2025)"

st.set_page_config(
    page_title="Rote Nummern — Hauptausschuss Berlin",
    page_icon="📋",
    layout="wide",
)

PDF_DIR = Path(__file__).parent.parent / "rote_nummern_datengrundlage" / "Rote Nummern"


@st.cache_data
def load_data():
    extractions_path = EXTRACTIONS_CSV if EXTRACTIONS_CSV.exists() else (
        Path(__file__).parent.parent / "data" / "sample_extractions.csv"
    )
    extractions = load_extractions(extractions_path)
    haushalt = load_haushalt()
    return extractions, haushalt


extractions, haushalt = load_data()

# --- Sidebar ---
st.sidebar.title("Haushaltstitel auswählen")

plan_options = [ALLE_PLAENE] + sorted(haushalt["Haushaltsplan"].unique(), reverse=True)
selected_plan = st.sidebar.selectbox("Haushaltsplan", plan_options)
if selected_plan == ALLE_PLAENE:
    haushalt_view = haushalt
else:
    haushalt_view = haushalt[haushalt["Haushaltsplan"] == selected_plan]

titel_list = get_titel_list(haushalt_view)

search_term = st.sidebar.text_input("Suche (Nummer oder Bezeichnung)", "")

filtered_titel = titel_list
if search_term:
    mask = (
        titel_list["Titel"].str.contains(search_term, case=False, na=False)
        | titel_list["Titelbezeichnung"].str.contains(search_term, case=False, na=False)
        | titel_list["Kapitel"].str.contains(search_term, case=False, na=False)
        | titel_list["Kapitelbezeichnung"].str.contains(search_term, case=False, na=False)
    )
    filtered_titel = titel_list[mask]

if filtered_titel.empty:
    st.sidebar.warning("Kein Titel gefunden.")
    st.stop()

filtered_titel = filtered_titel.reset_index(drop=True)


def _format_titel(i: int) -> str:
    r = filtered_titel.iloc[i]
    bez = r["Titelbezeichnung"] if pd.notna(r["Titelbezeichnung"]) else ""
    return f"Kap. {r['Kapitel']} / Titel {r['Titel']} — {bez[:60]}"


selected_idx = st.sidebar.selectbox(
    "Titel", filtered_titel.index, format_func=_format_titel
)
selected_row = filtered_titel.iloc[selected_idx]
selected_kapitel_nr = selected_row["Kapitel"]
selected_titel_nr = selected_row["Titel"]

# --- Hauptbereich ---
st.title(f"Rote Nummern für Kapitel {selected_kapitel_nr}, Titel {selected_titel_nr}")

# --- Budget-Panel ---
budget = get_budget_for_titel(haushalt_view, selected_kapitel_nr, selected_titel_nr)

with st.expander("Haushaltsinformationen", expanded=True):
    bez = selected_row["Titelbezeichnung"] if pd.notna(selected_row["Titelbezeichnung"]) else "—"
    st.write(f"**Bezeichnung:** {bez}")
    st.write(f"**Kapitel:** {selected_row['Kapitel']} — {selected_row['Kapitelbezeichnung']}")
    st.write(f"**Einzelplan:** {selected_row['Einzelplanbezeichnung']}")
    if budget:
        betrag_keys = [k for k in budget if k.startswith("Betrag")]
        cols = st.columns(len(betrag_keys))
        for i, key in enumerate(betrag_keys):
            jahr = key.replace("Betrag_Soll_", "")
            cols[i].metric(f"Soll {jahr}", f"{budget[key]:,.0f} €".replace(",", "."))
    else:
        st.write("Keine Haushaltsdaten für diesen Titel verfügbar.")

# --- Treffertabelle ---
rn_rows = get_rote_nummern_for_titel(extractions, selected_kapitel_nr, selected_titel_nr)

if rn_rows.empty:
    st.info("Keine Roten Nummern in den vorliegenden Dokumenten für diesen Titel gefunden.")
else:
    grouped = (
        rn_rows.groupby("Pfad")["Seite"]
        .apply(lambda s: ", ".join(str(p) for p in sorted(s.unique())))
        .reset_index()
        .rename(columns={"Seite": "Seiten"})
    )
    grouped["Rote Nummer"] = grouped["Pfad"].apply(extract_rn_id)
    grouped["Wahlperiode"] = grouped["Rote Nummer"].str.extract(r"h(\d+)-")[0].apply(
        lambda x: f"WP {x}" if pd.notna(x) else "—"
    )

    st.metric("Gefundene Rote Nummern", len(grouped))
    st.divider()

    for _, row in grouped.iterrows():
        pdf_path = PDF_DIR / Path(row["Pfad"]).name
        col1, col2, col3, col4 = st.columns([3, 1, 2, 1])
        col1.write(f"**{row['Rote Nummer']}**")
        col2.write(row["Wahlperiode"])
        col3.write(f"Seite(n): {row['Seiten']}")
        if pdf_path.exists():
            with open(pdf_path, "rb") as f:
                col4.download_button(
                    label="PDF ↓",
                    data=f,
                    file_name=pdf_path.name,
                    mime="application/pdf",
                    key=row["Rote Nummer"],
                )
        else:
            col4.write("—")
