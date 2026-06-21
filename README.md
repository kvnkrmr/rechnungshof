# Rote Nummern — Informationsextraktion und Dashboard

Bewerbungsaufgabe Rechnungshof von Berlin · Kennzeichen 09/26

## Überblick

Dieses Projekt ermöglicht es, Rote Nummern des Berliner Hauptausschusses automatisiert mit Haushaltstiteln zu verknüpfen. Es besteht aus zwei Komponenten:

1. **Extractor** — extrahiert Kapitel- und Titel-Referenzen aus PDFs und gibt eine CSV aus
2. **Streamlit-App** — zeigt für einen gewählten Haushaltstitel alle zugehörigen Roten Nummern an
3. **Power-BI-Export** — erzeugt eine flache, importfertige CSV als Datengrundlage für einen Power-BI-Bericht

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

# 3. Power-BI-Export erzeugen (extractions.csv → flache CSV)
uv run python powerbi/export_powerbi.py
# → data/powerbi_export.csv (Aufbauanleitung: docs/06_powerbi_anleitung.md)

# 4. Tests ausführen
uv run pytest tests/ -v

# Code formatieren (optional, Dev-Werkzeug)
uv run ruff format
```

## Projektstruktur

```
├── app/
│   ├── app.py           # Streamlit-Dashboard
│   ├── data_loader.py   # Laden + Vereinheitlichung der 3 Haushaltsdateien
│   └── filters.py       # Filterlogik (Kapitel, Titel)
├── extractor/
│   ├── extractor.py     # CLI: PDF → CSV (Referenzen + Dokument-Metadaten)
│   ├── patterns.py      # Regex-Extraktion der Kapitel/Titel-Referenzen
│   └── metadata.py      # Kopf-Metadaten (Datum, Absender, Ressort)
├── powerbi/
│   └── export_powerbi.py # CLI: extractions.csv → flache CSV für Power BI
├── tests/               # 64 Unit- und Integrationstests
├── data/
│   ├── extractions.csv          # Extraktions-Output (137 PDFs, 1.723 Zeilen)
│   ├── dokumente.csv            # Dokument-Metadaten + Haushaltsrelevanz (1 Zeile/PDF)
│   ├── powerbi_export.csv       # Flacher Power-BI-Export (Verknüpfungen + Soll + Metadaten)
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
| `docs/06_powerbi_anleitung.md` | Aufbauanleitung Power-BI-Bericht aus dem CSV-Export |
| `docs/03_prototyp_nutzung.md` | Installationsanleitung und Bedienungshinweise |
| `docs/04_ki_nutzung.md` | KI-Einsatz, Zeitaufwand, Transparenz |
| `docs/05_technische_notizen.md` | Datencharakteristika und Implementierungsdetails |

## Ergebnisse

- **137 PDFs** verarbeitet (19. Wahlperiode), **1.723 Titelreferenzen** in **106 Dokumenten**
- **Dokument-Metadaten** je PDF: Berichtsdatum, Absender/Ressort, Haushaltsrelevanz-Flag
- **3 Doppelhaushalte** (2020/21, 2022/23, 2024/25) vereinheitlicht, im Dashboard umschaltbar
- **64 automatisierte Tests**, alle grün
