# Konzeption: Informationsextraktion aus Roten Nummern

## Problemanalyse

Die Roten Nummern des Berliner Hauptausschusses liegen als maschinenlesbare PDFs vor. Eine direkte, automatisierte Verknüpfung zu den Haushaltstiteln existiert bisher nicht. Die zentrale Herausforderung ist dabei dreigliedrig:

1. **Varianz der Schreibweisen**: Kapitel- und Titelreferenzen erscheinen in verschiedenen Formaten (explizit, inline, als Tabelle, mit Schrägstrich-Notation etc.)
2. **Fehlende Haushaltsrelevanz**: Nicht jede Rote Nummer enthält eine Titelreferenz — manche dienen lediglich der Information ohne konkrete Haushaltsbuchstelle
3. **Skalierbarkeit**: Die Lösung muss auf neue Dokumente anwendbar sein, ohne manuelle Anpassung

## Gewählter Ansatz: Regelbasierte Extraktion mit pdfplumber

### Architektur

```
PDF-Verzeichnis
      │
      ▼
 pdfplumber          ← Seitenweise Textextraktion
      │
      ▼
 Regex-Patterns      ← Strukturerkennung
      │
      ▼
 CSV-Output          ← Pfad, Seite, Merkmal, Nummer
```

### Begründung der Technologiewahl

**pdfplumber statt pdftotext:** pdfplumber ermöglicht die seitenweise Verarbeitung und liefert sauberen Text auch aus komplexen Layouts. Die Seitennummer ist für das Ausgabeformat zwingend erforderlich und lässt sich mit pdfplumber direkt erfassen.

**Regex statt LLM:** Da keine externe API genutzt werden sollte, wurde ein regelbasierter Ansatz gewählt. Dieser ist vollständig deterministisch, auditierbar und benötigt keine Internetverbindung. Die in den Dokumenten vorkommenden Muster sind hinreichend strukturiert für eine regex-basierte Erkennung.

### Erkannte Muster

Aus der Analyse der vorliegenden PDFs wurden folgende Schreibweisen identifiziert:

| Schreibweise | Beispiel |
|---|---|
| Explizit | `Kapitel 0730, Titel 68235` |
| Getrennte Zeilen | `Kapitel 0730\nTitel 68235` |
| Inline | `aus dem Kapitel 0510/Titel 54010` |
| Slash-Notation (mehrere Titel) | `Titel 54004/42701/67112` |
| Einzelplan/Kapitel | `Einzelplan/Kapitel 15/1510` |
| Nur Titel | `Titel 54004` |

Die Regex-Patterns wurden so gestaltet, dass:
- Kapitelangaben stets auf 4 Stellen mit führender Null normalisiert werden (z.B. `730` → `0730`)
- Die Einzelplan-Notation korrekt verarbeitet wird (nur die Kapitelnummer, nicht die 2-stellige Einzelplannummer, wird extrahiert)
- Mehrfachvorkommen auf derselben Seite dedupliziert werden

### Implementierungsdetails

**`extractor/patterns.py`** enthält ausschließlich die Pure-Function `extract_from_page(text)` — keine Seiteneffekte, vollständig testbar.

**`extractor/extractor.py`** ist der CLI-Einstiegspunkt:
```bash
python extractor/extractor.py <pdf-verzeichnis> -o output.csv
```

**`extractor/metadata.py`** enthält die Pure-Function `extract_metadata(text)`, die aus dem
Text der ersten Seite dokumentbezogene Angaben gewinnt (siehe nächster Abschnitt).

### Zweite Ausgabe: Dokument-Metadaten und Haushaltsrelevanz

Im selben Durchlauf erzeugt der Extractor neben der zeilenbasierten `extractions.csv` eine
zweite, dokumentbezogene Datei `dokumente.csv` (eine Zeile je PDF):

| Spalte | Inhalt |
|---|---|
| `Dokument`, `Rote_Nummer`, `Wahlperiode` | Identität aus Dateiname |
| `Berichtsdatum` | aus dem Kopf, ISO-normalisiert (`2022-03-04`) |
| `Absender` | „Senatsverwaltung für …" / „Bezirksamt …" |
| `Ressort_Kuerzel` | aus der E-Mail-Domain (`SENFIN`, `SENUMVK`) |
| `Seitenzahl`, `Anzahl_Titelreferenzen` | Umfang und Trefferdichte |
| `Haushaltsrelevant` | `ja` bei ≥1 Titelreferenz, sonst `unklar` |

Das **Berichtsdatum** wird sowohl in numerischer (`04.03.2022`) als auch in ausgeschriebener
Form (`20. April 2022`) erkannt und nach ISO normalisiert. Der **Absender** wird aus den
ersten Kopfzeilen gewonnen (inkl. umgebrochener zweizeiliger Behördennamen). Das
**Ressort-Kürzel** stammt aus der E-Mail-Domain und ist über Dokumente hinweg gut
vergleichbar. Diese Angaben sind best-effort; nicht erkennbare Felder bleiben leer
(gemessen: Datum 122/136, Kürzel 101/136, Absender ~114/136).

Das Feld **`Haushaltsrelevant`** ist eine bewusst konservative Heuristik: Dokumente ohne
erkannte Titelreferenz werden als `unklar` markiert (statt fälschlich als „nicht relevant"),
da sie auch eine nicht abgedeckte Darstellungsform enthalten können. Die Spalte
`Anzahl_Titelreferenzen` erlaubt Nutzenden eine eigene Einschätzung.

### Ergebnisse auf dem Datensatz

Auf den 137 vorliegenden PDFs der 19. Wahlperiode wurden **1.723 Titelreferenzen** in **106 von 137 Dokumenten** gefunden. 31 Dokumente enthielten keine expliziten Kapitel/Titel-Referenzen — diese sind entweder nicht haushaltsrelevant oder verwenden eine andere Darstellungsform (z.B. Tabellen ohne Textreferenz, die von pdfplumber nicht erkannt werden).

## Herausforderungen und Grenzen

**Nicht abgedeckte Fälle:**
- Implizite Kapitelzuordnung: Manche Dokumente benennen das Kapitel nur in der Betreffzeile und nicht im Text
- Tabellen in komplexem Layout: PDFs mit mehrspaltigen Tabellen können durch pdfplumber falsch geparst werden
- Gescannte PDFs: Nicht-durchsuchbare PDFs (z.B. eingescannte Papierdokumente) liefern leeren Text

**Bewusste Designentscheidung:** Die Extraktionszeilen (`extractions.csv`) werden **nicht**
nach Haushaltsrelevanz gefiltert — alle gefundenen Treffer werden ausgegeben. Stattdessen
liefert die dokumentbezogene `dokumente.csv` ein konservatives `Haushaltsrelevant`-Flag (s.o.),
das die Filterung in App und Datenprodukt ermöglicht, ohne potenziell relevante Dokumente
vorab zu verwerfen.

## Ausblick: Mögliche Erweiterungen

### Umgesetzt (siehe `dokumente.csv`)
- **Metadaten-Extraktion**: Berichtsdatum, Absender und Ressort-Kürzel aus dem Dokumentenkopf
- **Haushaltsrelevanz-Flag**: konservative Markierung von Dokumenten ohne Titelreferenz

### Kurzfristig realisierbar
- **Erweiterte Pattern-Abdeckung**: Erkennung von Abkürzungen (`Kap.`, `Tit.`) und tabellarischen Darstellungen
- **Art des Vorgangs**: Klassifikation in Auflage, Bericht, Antrag aus dem Dokumentenkopf
- **Relevanz-Verfeinerung**: Schlüsselwort-Scan (Euro-Beträge, „Kapitel"/„Titel"/„Ansatz") für `unklar`-Dokumente, um „Extraktion verfehlt" von „nicht relevant" zu unterscheiden
- **Konfidenz-Score**: Bewertung der Extraktionsqualität je Dokument (z.B. anhand der Dichte strukturierter Referenzen)

### Mittelfristig
- **Automatischer Download**: Crawler, der neue Rote Nummern von der Parlamentsdatenbank herunterlädt und verarbeitet
- **Inkrementelle Verarbeitung**: Nur neue/geänderte PDFs werden neu extrahiert
- **LLM-Fallback**: Für Dokumente ohne explizite Referenzen könnte ein lokales Sprachmodell (z.B. via Ollama) eine inhaltliche Zuordnung zu Haushaltstiteln versuchen

### Langfristig
- **Referenzlisten-Abgleich**: Automatischer Abgleich mit einer Referenzliste zur Qualitätsbewertung
- **Multi-Wahlperioden-Unterstützung**: Verarbeitung von Dokumenten aus WP 17–19 mit einheitlichem Schema
- **Named Entity Recognition**: Erkennung von Projektnamen und Behörden zur Anreicherung der Metadaten
