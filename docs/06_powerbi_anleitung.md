# Power BI Datenprodukt — Aufbauanleitung

Diese Anleitung beschreibt, wie aus dem bereitgestellten CSV-Export in wenigen Minuten
ein Power-BI-Bericht entsteht. Der Export ist die Power-BI-Variante des in
[02_konzeption_datenprodukt.md](02_konzeption_datenprodukt.md) beschriebenen
Datenprodukts (Streamlit-App) — gleiche Daten, gleiche Verknüpfungslogik, für Nutzende,
die Power BI bevorzugen oder den Bericht in bestehende Dashboards des Rechnungshofs
einbetten möchten.

## Warum ein CSV-Export statt einer fertigen `.pbix`?

Eine `.pbix`-Datei ist ein Power-BI-Desktop-spezifisches Binärformat und lässt sich nur
mit Power BI Desktop (Windows) erzeugen. Damit die Lösung in jeder Umgebung
reproduzierbar bleibt, liefert dieses Projekt stattdessen eine flache, importfertige CSV
plus diese Anleitung. Der Aufbau dauert wenige Minuten.

## Schritt 0 — Export erzeugen

```bash
uv run python powerbi/export_powerbi.py
# → data/powerbi_export.csv
```

Die Datei ist UTF-8 **mit BOM** kodiert, damit Power BI Umlaute korrekt erkennt. Jede
Zeile ist eine **Verknüpfung** zwischen einer Roten Nummer und einem referenzierten
Haushaltstitel:

| Spalte | Bedeutung |
|---|---|
| `Rote_Nummer` | Kennung der Roten Nummer, z. B. `h19-0173` |
| `Dokument` | PDF-Dateiname |
| `Wahlperiode` | z. B. `19` |
| `Berichtsdatum` | Datum aus dem Dokumentenkopf, ISO (`2022-03-04`) |
| `Absender` | Absendende Stelle, z. B. `Senatsverwaltung für Finanzen` |
| `Ressort_Kuerzel` | Ressort-Kürzel aus der E-Mail-Domain, z. B. `SENFIN` |
| `Seiten` | Fundstellen im Dokument (komma-separiert) |
| `Kapitel`, `Kapitelbezeichnung` | Haushaltskapitel |
| `Titel`, `Titelbezeichnung` | Haushaltstitel |
| `Einzelplanbezeichnung` | übergeordneter Einzelplan |
| `Soll_2020` … `Soll_2025` | Soll-Ansatz je Haushaltsjahr in € |

Da Soll-Beträge als Jahres-Spalten geführt werden, bleibt jede Verknüpfung **eine**
Zeile — die Tabelle kann ohne Beziehungs-Setup direkt importiert werden.

## Schritt 1 — Daten importieren

1. Power BI Desktop öffnen → **Daten abrufen** → **Text/CSV**.
2. `data/powerbi_export.csv` wählen.
3. Im Vorschaufenster prüfen, dass die Dateiursprungs-Codierung **65001: Unicode (UTF-8)**
   ist und Umlaute korrekt dargestellt werden. **Laden**.

## Schritt 2 — Datentypen prüfen

Im **Power Query Editor** (Daten transformieren) sicherstellen:

- `Kapitel`, `Titel`, `Wahlperiode`, `Seiten` → **Text** (führende Nullen erhalten,
  z. B. Kapitel `0100`).
- `Soll_2020` … `Soll_2025` → **Ganze Zahl** bzw. Dezimalzahl.
- Übrige Spalten → Text.

Schließen und übernehmen.

## Schritt 3 — Beispiel-Visualisierungen

### a) Slicer „Titel auswählen"

- Visual **Datenschnitt (Slicer)** auf das Feld `Titelbezeichnung` (oder `Titel`).
- Optional zweiter Slicer auf `Kapitelbezeichnung` zum Vorfiltern.
- Optional Slicer auf `Ressort_Kuerzel` oder `Berichtsdatum`, um nach absendender Stelle
  bzw. Zeitraum zu filtern.
- Damit wählt der/die Abgeordnete einen Haushaltstitel — der zentrale Anwendungsfall.

### b) Tabelle „Rote Nummern je Titel"

- Visual **Tabelle** mit Spalten `Rote_Nummer`, `Wahlperiode`, `Seiten`, `Dokument`.
- Reagiert auf den Slicer aus (a): zeigt alle Roten Nummern zum gewählten Titel.

### c) Soll-Kennzahlen / -Trend

- Variante Karte: **Karten** für `Soll_2024` und `Soll_2025` (Aggregation: Mittelwert
  oder Maximum — der Soll-Betrag ist je (Kapitel, Titel) konstant).
- Variante Trend: Soll-Spalten 2020–2025 über **Daten entpivotieren** im Power Query
  Editor in ein Jahr/Betrag-Langformat überführen und als **Liniendiagramm** (Achse
  Jahr, Wert Soll) darstellen, gefiltert auf den gewählten Titel.

### d) Kennzahl „Anzahl Roter Nummern"

- Measure: `Anzahl Rote Nummern = DISTINCTCOUNT(powerbi_export[Rote_Nummer])`
- Als **Karte** anzeigen — wie viele Vorgänge den gewählten Titel betreffen.

## Hinweise zur Verknüpfungslogik

Eine Rote Nummer wird einem Titel zugeordnet, wenn das Dokument **sowohl** die
Kapitel- **als auch** die Titelnummer nennt. Die Zuordnung ist identisch zur
Streamlit-App ([app/filters.py](../app/filters.py)). Bekannte Einschränkung: Die
Verknüpfung erfolgt auf Dokumentebene (Ko-Vorkommen), nicht seitengenau — siehe Ausblick
in [01_konzeption_extraktion.md](01_konzeption_extraktion.md).

## Aktualisierung

Bei neuen Roten Nummern: Extractor erneut laufen lassen, dann den Export neu erzeugen
und in Power BI **Aktualisieren** klicken.

```bash
uv run python extractor/extractor.py "rote_nummern_datengrundlage/Rote Nummern" -o data/extractions.csv
uv run python powerbi/export_powerbi.py
```
