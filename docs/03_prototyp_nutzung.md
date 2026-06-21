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

Liest alle PDFs in einem Verzeichnis und erzeugt **zwei** CSV-Dateien:
1. **`extractions.csv`** — alle gefundenen Kapitel- und Titel-Referenzen mit Seitennummer
2. **`dokumente.csv`** — eine Zeile je PDF mit Metadaten (Berichtsdatum, Absender, Ressort)
   und einem Haushaltsrelevanz-Flag

### Aufruf

```bash
python extractor/extractor.py <pdf-verzeichnis> -o <ausgabe.csv>
```

`dokumente.csv` wird automatisch im selben Verzeichnis wie die `-o`-Ausgabe abgelegt.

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
Dokumente: 136 (98 haushaltsrelevant) → data/dokumente.csv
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

### Zweite Ausgabe: `dokumente.csv`

Eine Zeile je PDF mit dokumentbezogenen Metadaten und Relevanz-Einschätzung:

```csv
Dokument,Rote_Nummer,Wahlperiode,Berichtsdatum,Absender,Ressort_Kuerzel,Seitenzahl,Anzahl_Titelreferenzen,Haushaltsrelevant
h19-0173-v.pdf,h19-0173,19,2022-03-04,Senatsverwaltung für Finanzen,SENFIN,179,137,ja
h19-0024.A-v.pdf,h19-0024.A,19,,,,1,0,unklar
```

| Spalte | Beschreibung |
|---|---|
| `Berichtsdatum` | Datum aus dem Kopf, ISO-normalisiert; leer wenn nicht erkennbar |
| `Absender` | Absendende Stelle (Senatsverwaltung/Bezirksamt) |
| `Ressort_Kuerzel` | Kürzel aus der E-Mail-Domain (`SENFIN`, `SENUMVK`); leer ohne Mail |
| `Seitenzahl` | Anzahl Seiten im PDF |
| `Anzahl_Titelreferenzen` | gefundene Titel-Treffer im Dokument |
| `Haushaltsrelevant` | `ja` bei ≥1 Titelreferenz, sonst `unklar` (konservativ) |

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
- Pro Zeile: Rote-Nummer-ID, **Berichtsdatum**, **Ressort**, Seiten (auf denen der Titel gefunden wurde)
- PDF-Download-Button für direkte Einsicht in das Originaldokument

> Berichtsdatum und Ressort stammen aus `data/dokumente.csv`. Fehlt die Datei (z.B. frische
> Installation ohne Extraktion), bleiben diese Spalten leer (`—`), die App funktioniert weiter.

### Datenquelle

Die App liest automatisch aus `data/extractions.csv` (Output des Extractors). Falls diese Datei nicht existiert, wird die synthetische Beispieldatei `data/sample_extractions.csv` verwendet.

Sobald eine neue Extraktion durchgeführt wurde, zeigt die App die aktualisierten Daten nach einem Seiten-Reload.

---

## Prototyp 3: Power-BI-Export (`powerbi/export_powerbi.py`)

### Zweck

Erzeugt aus `extractions.csv`, den Haushaltsdaten und `dokumente.csv` eine flache,
importfertige CSV (`data/powerbi_export.csv`) — eine Zeile pro Rote-Nummer×Titel mit
Soll-Beträgen je Jahr und den Dokument-Metadaten. Dient als Datengrundlage für einen
Power-BI-Bericht (Aufbauanleitung in `06_powerbi_anleitung.md`).

### Aufruf

```bash
uv run python powerbi/export_powerbi.py
# → 1672 Verknüpfungen → data/powerbi_export.csv
```

---

## Tests ausführen

```bash
uv run pytest tests/ -v
```

Alle 64 Tests sollten grün sein.

## Code formatieren (optional)

```bash
uv run ruff format
```

Ruff ist als Dev-Werkzeug in `pyproject.toml` konfiguriert (Zeilenlänge 100).

---

## Projektstruktur

```
rechnungshof/
├── app/
│   ├── app.py           # Streamlit-App
│   ├── data_loader.py   # Daten laden und normalisieren
│   └── filters.py       # Filterlogik
├── extractor/
│   ├── extractor.py     # CLI-Einstiegspunkt (Referenzen + Metadaten)
│   ├── patterns.py      # Regex-Patterns für Kapitel/Titel
│   └── metadata.py      # Kopf-Metadaten (Datum, Absender, Ressort)
├── powerbi/
│   └── export_powerbi.py # Flacher CSV-Export für Power BI
├── tests/
│   ├── test_data_loader.py
│   ├── test_extractor.py
│   ├── test_filters.py
│   ├── test_metadata.py
│   └── test_powerbi_export.py
├── data/
│   ├── extractions.csv          # Extraktions-Output (137 PDFs)
│   ├── dokumente.csv            # Dokument-Metadaten + Relevanz (1 Zeile/PDF)
│   ├── powerbi_export.csv       # Flacher Power-BI-Export
│   └── sample_extractions.csv   # Synthetische Beispieldaten
├── docs/                        # Dokumentation
├── pyproject.toml               # Abhängigkeiten + Ruff-Konfiguration
└── uv.lock                      # Gepinnte Versionen
```
