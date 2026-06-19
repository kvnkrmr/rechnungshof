# Dokumentation der Prototypennutzung

## Voraussetzungen

- Python 3.11+ (getestet mit Python 3.14)
- [uv](https://docs.astral.sh/uv/) als Paketmanager (alternativ: pip)
- Die Roten Nummern als PDFs im Verzeichnis `rote_nummern_datengrundlage/Rote Nummern/`
- Die drei Haushaltsdateien unter `rote_nummern_datengrundlage/Haushaltsdaten/`:
  - `csv-opendata_doppelhaushalt_2024_2025.csv`
  - `opendata_doppelhaushalt_2022_2023.xlsx`
  - `opendata_doppelhaushalt_2020_2021.xlsx`

## Installation

```bash
# Im Projektverzeichnis — installiert exakt die Versionen aus uv.lock:
uv sync
```

Die Abhängigkeiten (streamlit, pandas, pdfplumber, openpyxl, pytest) sind in `pyproject.toml` deklariert und in `uv.lock` fixiert. Alle nachfolgenden Befehle werden mit `uv run <befehl>` oder direkt über `.venv/bin/<befehl>` ausgeführt.

---

## Prototyp 1: Informationsextraktion (`extractor/extractor.py`)

### Zweck

Liest alle PDFs in einem Verzeichnis und gibt eine CSV-Datei aus, die alle gefundenen Kapitel- und Titel-Referenzen mit Seitennummer enthält.

### Aufruf

```bash
python extractor/extractor.py <pdf-verzeichnis> -o <ausgabe.csv>
```

**Beispiel mit den bereitgestellten PDFs:**

```bash
python extractor/extractor.py "rote_nummern_datengrundlage/Rote Nummern" -o data/extractions.csv
```

**Ausgabe während der Verarbeitung:**

```
  h19-0015-v.pdf... 1 matches
  h19-0022-v.pdf... 3 matches
  h19-0023-v.pdf... 18 matches
  ...
Total: 1723 rows → data/extractions.csv
```

### Ausgabeformat

Die CSV-Datei folgt dem vorgegebenen Minimalformat:

```csv
Pfad,Seite,Merkmal,Nummer
h19-0089.G-v.pdf,2,Kapitel,0730
h19-0089.G-v.pdf,2,Titel,68235
h19-0022-v.pdf,1,Kapitel,1510
...
```

| Spalte | Beschreibung |
|---|---|
| `Pfad` | Relativer Pfad der PDF-Datei (relativ zum Eingabeverzeichnis) |
| `Seite` | Seitennummer im Dokument (1-basiert) |
| `Merkmal` | `Kapitel` oder `Titel` |
| `Nummer` | 4-stellige Kapitelnummer oder 5-stellige Titelnummer |

### Nutzung mit neuen Dokumenten

Der Extractor kann auf beliebige Verzeichnisse mit PDFs angewendet werden — die Verarbeitung ist nicht auf die bereitgestellten Beispieldokumente beschränkt:

```bash
python extractor/extractor.py /pfad/zu/neuen/pdfs -o neue_extractions.csv
```

---

## Prototyp 2: Streamlit-Dashboard (`app/app.py`)

### Zweck

Interaktive Web-App, die für einen ausgewählten Haushaltstitel alle zugehörigen Roten Nummern anzeigt — inklusive Budget-Information aus den Haushaltsdaten.

### Starten

```bash
uv run streamlit run app/app.py
```

Die App öffnet sich automatisch im Browser unter `http://localhost:8501`.

> Hinweis: Der erste Start dauert einige Sekunden, da alle drei Haushaltsdateien (eine 24-MB-CSV und zwei Excel-Dateien) eingelesen werden. Danach sind die Daten gecached.

### Bedienung

**1. Haushaltsplan wählen (Sidebar links)**

- Dropdown „Haushaltsplan": `2020/2021`, `2022/2023`, `2024/2025` oder `Alle (2020–2025)`
- Die Auswahl bestimmt, welche Titel auswählbar sind und für welche Jahre Soll-Beträge erscheinen
- Standard ist „Alle", damit auch Titel auffindbar sind, die nur in einem älteren Haushaltsplan existieren

**2. Titel suchen und auswählen**

- Im Suchfeld Titel-/Kapitelnummer oder Bezeichnung eingeben (z.B. `68235` oder `Zuschuss`)
- Die Titelliste filtert sich automatisch
- Aus dem Dropdown den gewünschten Titel auswählen (angezeigt als `Kap. XXXX / Titel YYYYY — Bezeichnung`)

**3. Haushaltsinformationen (Expander oben)**

- Zeigt Titelbezeichnung, Kapitel, Einzelplan
- Soll-Beträge als Kennzahlen — je nach gewähltem Haushaltsplan für die jeweiligen Jahre (bei „Alle" für 2020–2025)

**4. Treffertabelle (Hauptbereich)**

- Alle Roten Nummern, die das gewählte Paar (Kapitel, Titel) referenzieren
- Pro Zeile: Rote-Nummer-ID, Wahlperiode, Seiten (auf denen der Titel gefunden wurde)
- PDF-Download-Button für direkte Einsicht in das Originaldokument

### Datenquelle

Die App liest automatisch aus `data/extractions.csv` (Output des Extractors). Falls diese Datei nicht existiert, wird die synthetische Beispieldatei `data/sample_extractions.csv` verwendet.

Sobald eine neue Extraktion durchgeführt wurde, zeigt die App die aktualisierten Daten nach einem Seiten-Reload.

---

## Tests ausführen

```bash
uv run pytest tests/ -v
```

Alle 35 Tests sollten grün sein.

---

## Projektstruktur

```
rechnungshof/
├── app/
│   ├── app.py           # Streamlit-App
│   ├── data_loader.py   # Daten laden und normalisieren
│   └── filters.py       # Filterlogik
├── extractor/
│   ├── extractor.py     # CLI-Einstiegspunkt
│   └── patterns.py      # Regex-Patterns
├── tests/
│   ├── test_data_loader.py
│   ├── test_extractor.py
│   └── test_filters.py
├── data/
│   ├── extractions.csv          # Extraktions-Output (137 PDFs)
│   └── sample_extractions.csv   # Synthetische Beispieldaten
├── docs/                        # Dokumentation
├── pyproject.toml               # Abhängigkeiten
└── uv.lock                      # Gepinnte Versionen
```
