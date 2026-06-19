# Rote Nummern — Informationsextraktion und Dashboard

Bewerbungsaufgabe Rechnungshof von Berlin · Kennzeichen 09/26

## Überblick

Dieses Projekt ermöglicht es, Rote Nummern des Berliner Hauptausschusses automatisiert mit Haushaltstiteln zu verknüpfen. Es besteht aus zwei Komponenten:

1. **Extractor** — extrahiert Kapitel- und Titel-Referenzen aus PDFs und gibt eine CSV aus
2. **Streamlit-App** — zeigt für einen gewählten Haushaltstitel alle zugehörigen Roten Nummern an

## Schnellstart

**Voraussetzungen:** Python 3.11+ und [uv](https://docs.astral.sh/uv/)

```bash
# Abhängigkeiten installieren (exakte Versionen aus uv.lock)
uv sync

# 1. Extraktion starten (PDFs → CSV)
uv run python extractor/extractor.py "rote_nummern_datengrundlage/Rote Nummern" -o data/extractions.csv

# 2. Dashboard starten
uv run streamlit run app/app.py
# → öffnet http://localhost:8501 im Browser

# 3. Tests ausführen
uv run pytest tests/ -v
```

## Projektstruktur

```
├── app/
│   ├── app.py           # Streamlit-Dashboard
│   ├── data_loader.py   # Laden + Vereinheitlichung der 3 Haushaltsdateien
│   └── filters.py       # Filterlogik (Kapitel, Titel)
├── extractor/
│   ├── extractor.py     # CLI: PDF → CSV
│   └── patterns.py      # Regex-Extraktion
├── tests/               # 35 Unit- und Integrationstests
├── data/
│   ├── extractions.csv          # Extraktions-Output (137 PDFs, 1.723 Zeilen)
│   └── sample_extractions.csv   # Synthetische Beispieldaten
├── pyproject.toml       # Abhängigkeiten
├── uv.lock              # Gepinnte Versionen
└── docs/
    ├── 01_konzeption_extraktion.md
    ├── 02_konzeption_datenprodukt.md
    ├── 03_prototyp_nutzung.md
    ├── 04_ki_nutzung.md
    └── 05_technische_notizen.md
```

## Dokumentation

| Datei | Inhalt |
|---|---|
| `docs/01_konzeption_extraktion.md` | Ansatz, Pattern-Analyse, Ausblick Extraktion |
| `docs/02_konzeption_datenprodukt.md` | UI-Design, Technologiewahl, Ausblick Dashboard |
| `docs/03_prototyp_nutzung.md` | Installationsanleitung und Bedienungshinweise |
| `docs/04_ki_nutzung.md` | KI-Einsatz, Zeitaufwand, Transparenz |
| `docs/05_technische_notizen.md` | Datencharakteristika und Implementierungsdetails |

## Ergebnisse

- **137 PDFs** verarbeitet (19. Wahlperiode), **1.723 Titelreferenzen** in **106 Dokumenten**
- **3 Doppelhaushalte** (2020/21, 2022/23, 2024/25) vereinheitlicht, im Dashboard umschaltbar
- **35 automatisierte Tests**, alle grün
