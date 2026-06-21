# Technische Notizen — Entwicklungserkenntnisse

Dieses Dokument hält Erkenntnisse fest, die während der Implementierung gewonnen wurden und nicht in den Konzeptionsdokumenten stehen. Gedacht als Übergabe-/Weiterentwicklungsdokumentation.

---

## Datencharakteristika

### Extraktionsergebnisse (19. Wahlperiode, 137 PDFs)

| Kennzahl | Wert |
|---|---|
| Gesamtzeilen in extractions.csv | 1.723 |
| PDFs mit mindestens einem Treffer | 106 |
| PDFs ohne Treffer | 31 |
| Median Treffer pro Dokument (wenn > 0) | 4 |

**Ausreißer (sehr viele Treffer):**
- `h19-0167-v.pdf` — 458 Matches (enthält vermutlich tabellarische Haushaltsübersichten)
- `h19-2400.J-v.pdf` — 375 Matches (umfangreiches Dokument mit vielen Titelreferenzen)
- `h19-0173-v.pdf` — 137 Matches

**Mögliche Ursache für 0 Matches:** Viele Dokumente sind reine Sachstandsberichte oder Informationsvorlagen ohne explizite Haushaltsbuchstellen (z.B. `h19-0024.A`, `h19-0096.A`, `h19-0124`).

### Haushaltsdaten — drei Dateien, drei Strukturen

Es gibt **drei** Doppelhaushalte mit **unterschiedlichen Formaten**, die `load_haushalt()` in ein einheitliches Langformat überführt (`Kapitel, Kapitelbezeichnung, Einzelplanbezeichnung, Titel, Titelbezeichnung, Jahr, Betrag` + abgeleitete Spalte `Haushaltsplan`):

| Datei | Plan | Format | Besonderheit |
|---|---|---|---|
| `csv-opendata_doppelhaushalt_2024_2025.csv` | 2024/25 | CSV, Latin-1, `;` | Langformat (`Jahr`/`BetragTyp`/`Betrag`) |
| `opendata_doppelhaushalt_2022_2023.xlsx` | 2022/23 | Excel | Langformat, zusätzlich `ID`-Spalte |
| `opendata_doppelhaushalt_2020_2021.xlsx` | 2020/21 | Excel | **Breitformat** (`Ansatz 2020 in €`, `Ansatz 2021 in €`) → muss entpivotiert werden |

- **Encoding CSV:** Latin-1 (Windows-1252) — wichtig beim Öffnen mit pandas oder anderen Tools
- **Separator CSV:** Semikolon (`;`), nicht Komma
- **Excel:** benötigt `openpyxl`
- **BetragTyp:** Nur `Soll` (kein Ist-Wert vorhanden)
- **Kapitel-Format:** in der CSV 3-stellig ohne führende Null (`730`), in den Excel-Dateien bereits 4-stellig — überall auf 4 Stellen normalisiert
- **Titel-Format:** 5-stellig (z.B. `68235`)
- **Performance:** Das Einlesen aller drei Dateien dauert mehrere Sekunden; die App cached es via `@st.cache_data`, die Tests via modul-weiter Fixture.

**Kombinierte Kennzahlen:** ~139.000 Zeilen gesamt, **13.321** distinkte (Kapitel, Titel)-Paare über alle Pläne (2024/25 allein: 11.394). Rund 1.900 Paare existieren nur in älteren Haushaltsplänen und wären ohne das Mehrjahres-Laden in der App unauffindbar.

### Normalisierung Kapitel

In den **Roten Nummern** werden Kapitel immer 4-stellig mit führender Null geschrieben (`Kapitel 0730`).
In den **Haushaltsdaten** ist Kapitel eine ganze Zahl ohne führende Null (`730`).

→ Die App und der Extractor normalisieren alles auf 4-stellig mit `zfill(4)`, sodass der Join funktioniert.

### Titel ist nur innerhalb eines Kapitels eindeutig (Schlüssel = (Kapitel, Titel))

Eine 5-stellige Titelnummer ist **nicht global eindeutig** — dieselbe Nummer kommt in vielen Kapiteln vor. In den Haushaltsdaten:

- **1.983** verschiedene Titelnummern, aber **11.394** verschiedene (Kapitel, Titel)-Paare
- **731** Titelnummern (≈ 37 %) erscheinen in mehr als einem Kapitel — z.B. Titel `11961` in 25 Kapiteln

**Konsequenz für die App:** Alle Verknüpfungen müssen über das Paar (Kapitel, Titel) laufen, nicht über die Titelnummer allein:

- `get_titel_list` dedupliziert auf `["Kapitel", "Titel"]` (sonst gingen 9.411 gültige Kombinationen verloren)
- `get_budget_for_titel(haushalt, kapitel, titel)` filtert auf beide Schlüssel (sonst Soll-Betrag fälschlich über mehrere Kapitel summiert)
- `get_rote_nummern_for_titel(extractions, kapitel, titel)` verlangt, dass das Dokument **beide** Nummern nennt (sonst Zuordnung zu fremden Kapiteln)

**Offene Grenze:** Die Extraktion paart Kapitel und Titel nicht innerhalb eines Dokuments (separate Zeilen). Die App nutzt daher Ko-Vorkommen auf Dokumentebene. Eine seitengenaue Paarung im Extractor wäre die tiefere Lösung (siehe Ausblick in `01_konzeption_extraktion.md`).

---

## Regex: Warum die Pattern funktionieren

### Keine Verwechslung Einzelplan/Kapitel

Die Schreibweise `Einzelplan/Kapitel 15/1510` könnte dazu führen, dass `15` (Einzelplan) fälschlicherweise als Kapitel erkannt wird. Das passiert **nicht**, weil:

- `KAPITEL_RE = r'\bKapitel\s+(\d{3,4})\b'` — 3 bis 4 Ziffern
- Einzelplan-Nummern sind 1-2-stellig (z.B. `1`, `7`, `15`)
- `15` hat nur 2 Ziffern → `\d{3,4}` matcht nicht → kein Fehlalarm

`EINZEL_KAP_RE` extrahiert die korrekte 4-stellige Kapitelnummer aus dieser Notation.

**Obergrenze 4 statt 5 Ziffern:** Kapitel sind laut Aufgabe stets 4-stellig. Eine ursprüngliche Variante `\d{3,5}` ließ 5-stellige Zahlen nach „Kapitel" zu, die `zfill(4)` nicht kürzt — das erzeugte 33 ungültige 5-stellige Kapitel-Einträge (z.B. `01010`, `70100`), die nie zu den 4-stelligen Kapiteln der Haushaltsdaten passen können. Mit `\d{3,4}` werden solche Zahlen gar nicht erst als Kapitel erkannt (kein Wortgrenzen-Match), wodurch die Gesamtzeilen von 1.756 auf 1.723 sanken — alle entfernten Zeilen waren Fehlerkennungen.

### Slash-Notation für Titel

`Titel 54004/42701` — der Regex `r'\bTitel\s+(\d{5})((?:[/]\d{5})*)'` matcht:
- Gruppe 1: `54004`
- Gruppe 2: `/42701`

Die zweite Gruppe wird per `.split("/")` aufgetrennt. So werden beliebig viele Slash-getrennte Titel korrekt extrahiert.

### Deduplication

`extract_from_page()` dedupliziert **pro Seite**: dasselbe Kapitel/Titel-Paar wird auf einer Seite nur einmal in die CSV geschrieben, kann aber auf mehreren Seiten desselben Dokuments vorkommen.

---

## Bekannte Implementierungsdetails

### pandas 3.0 StringDtype

`pandas 3.0+` verwendet `StringDtype(na_value=nan)` statt `object` für String-Spalten. Tests die `dtype == object` prüfen, schlagen damit fehl.

**Lösung:** `pd.api.types.is_string_dtype(df["Spalte"])` statt `dtype == object`.

### pdfplumber vs. pdftotext: Seitenzählung

`pdftotext` (CLI) gibt den gesamten Text als einen Block aus — Seitentrennungen werden anders behandelt als bei pdfplumber. Deshalb kann eine Textstelle bei `pdftotext` auf "Seite 3" liegen, bei `pdfplumber` aber auf Seite 2 (0-basierter Index = 1).

**Konsequenz:** Beim Entwickeln von Integrationstests immer pdfplumber direkt verwenden — nicht pdftotext-Output als Referenz.

### Streamlit-Cache nach Datenaktualisierung

`@st.cache_data` cached die geladenen DataFrames. Wenn `data/extractions.csv` durch eine neue Extraktion aktualisiert wird, zeigt die App noch die alten Daten bis:
- Der Streamlit-Server neu gestartet wird (`Ctrl+C` + `streamlit run app/app.py`)
- Oder in der App-Sidebar auf "Clear cache" geklickt wird (falls vorhanden)

### Automatisches Fallback auf Sample-Daten

`app/app.py` prüft ob `data/extractions.csv` existiert:
```python
extractions_path = EXTRACTIONS_CSV if EXTRACTIONS_CSV.exists() else SAMPLE_CSV
```
Wenn die echte Datei nicht existiert (z.B. frische Installation ohne Extraktion), läuft die App trotzdem mit den synthetischen Beispieldaten.

---

## Entwicklungsumgebung

### uv-Projektkonfiguration

Das Projekt nutzt `uv` mit `pyproject.toml` und gepinnten Versionen in `uv.lock`. Die wichtigsten Dateien:
- `pyproject.toml` — deklarierte Abhängigkeiten (`streamlit`, `pandas`, `pdfplumber`, `openpyxl`, `pytest`)
- `uv.lock` — exakt gepinnte Versionen (reproduzierbare Installation)
- `.python-version` — fixiert Python 3.14
- `.venv/` — lokale virtuelle Umgebung (nicht im Archiv)

**Pakete installieren:** `uv sync`
**Paket hinzufügen:** `uv add <paket>`
**Tests ausführen:** `uv run pytest tests/ -v`

Es gibt bewusst **keine** `requirements.txt` — die Versionen werden ausschließlich über `uv.lock` reproduziert.

### Installierte Versionen (gepinnt in uv.lock)

- `streamlit 1.58.0`
- `pandas 3.0.3`
- `pdfplumber 0.11.10`
- `openpyxl 3.1.5`
- `pytest 9.1.1`

---

## Offene Punkte / Nächste Schritte

1. **Power BI Datenprodukt** (umgesetzt): flacher CSV-Export `powerbi/export_powerbi.py` → `data/powerbi_export.csv`, Aufbauanleitung in `06_powerbi_anleitung.md`
2. **Metadaten-Extraktion** (umgesetzt): `extractor/metadata.py` extrahiert Berichtsdatum, Absender und Ressort-Kürzel; Ausgabe in `data/dokumente.csv`
3. **Haushaltsrelevanz-Flag** (umgesetzt): Dokumente ohne Titel-Treffer als `unklar` markiert (konservativ); Spalte `Haushaltsrelevant` in `dokumente.csv`
4. **Extractor auf weitere Wahlperioden ausweiten**: Schema ist kompatibel, WP wird bereits aus dem Dateinamen abgeleitet — es liegen jedoch nur WP-19-PDFs vor
5. **Relevanz-Verfeinerung**: Schlüsselwort-Scan für `unklar`-Dokumente zur Unterscheidung „Extraktion verfehlt" vs. „nicht relevant"
6. **Tabellen-Extraktion**: `pdfplumber.extract_tables()` für Dokumente mit tabellarischen Titelauflistungen (statt Fließtext)
