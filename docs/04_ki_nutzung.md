# Dokumentation der KI-Nutzung

## Eingesetzte KI-Tools

| Tool | Version | Einsatzbereich |
|---|---|---|
| **Claude Code** (Anthropic) | claude-sonnet-4-6 | Erstsession: Konzeption, Extractor, App, Review |
| **Claude Code** (Anthropic) | claude-opus-4-8 | Folgesession: Power-BI-Export, Metadaten, Relevanz |

Es wurden keine weiteren KI-Tools verwendet. Die Entwicklung erfolgte in zwei Claude-Code-Sessions im Terminal, ausgeführt vom Bewerber auf dem lokalen Rechner.

---

## Vorgehen und Interaktion

### Phase 1: Problemanalyse und Datenerkundung (ca. 15 Min.)

**Vorgehen:** Nach dem Laden der Aufgabenstellung wurde Claude Code angewiesen, die Datengrundlage aus dem GitLab-Repository zu clonen und zu erkunden.

**KI-Beitrag:**
- Erkundung der Verzeichnisstruktur (137 PDFs, CSV-Haushaltsdaten, Beispiel-CSV)
- Textextraktion aus mehreren PDFs mit `pdftotext` zur Analyse der Schreibweisen
- Identifikation der Regex-relevanten Pattern (6 verschiedene Schreibweisen für Kapitel/Titel-Referenzen)
- Analyse des CSV-Schemas (Encoding: Latin-1, Separator: Semikolon, Kapitel-Normalisierung nötig)

**Menschliche Entscheidungen:** Auswahl des GitLab-Repos, Entscheidung keine externe LLM-API zu verwenden.

---

### Phase 2: Konzeption und Brainstorming (ca. 30 Min.)

**Vorgehen:** Geführtes Brainstorming-Gespräch mit Claude Code über den Lösungsansatz.

**KI-Beitrag:**
- Strukturiertes Abfragen von Anforderungen und Rahmenbedingungen (eine Frage auf einmal)
- Vorschlag von 3 Ansätzen für Extraktion und Datenprodukt mit Trade-offs
- Ausarbeitung des Gesamtdesigns in 3 Abschnitten (Architektur, Extraktion, Streamlit-App)
- Erstellung des Design-Dokuments (`docs/superpowers/specs/2026-06-19-rote-nummern-system-design.md`)

**Menschliche Entscheidungen:**
- Ansatz „Regex + pdfplumber ohne externe API"
- Priorisierung der Streamlit-App als erstes Datenprodukt
- Entscheidung für sequentielle Implementierung (erst App, dann Extractor)

---

### Phase 3: Implementierung Streamlit-App (ca. 45 Min.)

**Vorgehen:** Claude Code erstellte einen detaillierten Implementierungsplan und führte ihn Schritt für Schritt aus.

**KI-Beitrag:**
- Erstellung eines vollständigen TDD-Implementierungsplans mit Testcode
- Implementierung von `app/data_loader.py`, `app/filters.py`, `app/app.py`
- Erstellung der synthetischen Beispieldaten (`data/sample_extractions.csv`)
- Schreiben aller 15 Unit-Tests
- Selbstständige Bugfixes:
  - `pandas 3.0` verwendet `StringDtype` statt `object` → Testanpassung
  - `uv add` statt `python -m venv` nach Nutzerhinweis

**Menschliche Entscheidungen:**
- Ablehnung der visuellen Mockup-Option
- Bestätigung der App-Funktionalität im Browser (manuelle Prüfliste)
- Entscheidung für `uv` als Paketmanager

---

### Phase 4: Implementierung Extractor (ca. 30 Min.)

**Vorgehen:** Analoges Vorgehen zum Streamlit-App-Schritt.

**KI-Beitrag:**
- Erstellung des Implementierungsplans mit 4 Tasks und 12 Tests
- Implementierung von `extractor/patterns.py` und `extractor/extractor.py`
- Erkennung und Behebung eines Bugs im Integrationstest (falscher Seitenindex: pdfplumber und pdftotext zählen Seiten unterschiedlich)
- Ausführung des Extractors auf allen 137 PDFs → 1.723 extrahierte Zeilen

**Menschliche Entscheidungen:** Bestätigung der Extraktionsergebnisse als plausibel.

---

### Phase 5: Dokumentation (ca. 20 Min.)

**KI-Beitrag:**
- Erstellung der Dokumentationsdateien (diese Datei eingeschlossen)
- Konsistenz mit den tatsächlich implementierten Funktionen sichergestellt

---

### Phase 6: Code-Review und Fehlerbehebung (ca. 30 Min.)

**Vorgehen:** Strukturiertes Code-Review (recall-orientiert) des gesamten Codes.

**KI-Beitrag:**
- Identifikation von 5 Befunden, empirisch gegen die echten Daten verifiziert
- Zentraler Befund: Die Titelnummer wurde fälschlich als globaler Schlüssel behandelt, obwohl sie nur innerhalb eines Kapitels eindeutig ist (37 % der Titelnummern kommen in mehreren Kapiteln vor)
- Behebung aller Befunde über den zusammengesetzten Schlüssel (Kapitel, Titel), NaN-Schutz und Regex-Korrektur (`{3,4}` statt `{3,5}`)
- Erweiterung der Testsuite um Regressionstests (Kapitel-übergreifende Isolation)

**Menschliche Entscheidungen:** Auslösung des Reviews, Freigabe aller Fixes.

---

### Phase 7: Mehrjahres-Haushaltsdaten (ca. 30 Min.)

**Vorgehen:** Einbindung aller drei Doppelhaushalte (2020–2025) auf Nutzerwunsch.

**KI-Beitrag:**
- Analyse der drei unterschiedlichen Dateiformate (zwei Langformat, eines Breitformat)
- Vereinheitlichung in ein Langformat inkl. Entpivotieren der 2020/21-Datei
- Neue `Haushaltsplan`-Auswahl in der App
- Performance-Optimierung der Tests via modul-weiter Fixture
- Verifikation des App-Verhaltens headless über Streamlits `AppTest`-Framework

**Menschliche Entscheidungen:** Wunsch nach allen drei Jahrgängen (Option B), Verzicht auf `requirements.txt` zugunsten von `uv.lock`, Nutzung von `uv` statt `venv`.

---

### Phase 8: Power-BI-Datenprodukt (ca. 30 Min., Folgesession)

**Vorgehen:** Brainstorming zum Aufgabenteil 2b, anschließend Implementierung.

**KI-Beitrag:**
- Realitäts-Check: echte `.pbix` auf Linux nicht erzeugbar → Export-Skript + Bauanleitung
- `powerbi/export_powerbi.py`: flache CSV (1 Zeile pro Rote-Nummer×Titel, Soll als Jahres-Spalten), Verknüpfungslogik identisch zur App
- 7 Tests (Grain, Soll-Pivot, Cross-Product-Ausschluss, App-Konsistenz), Aufbauanleitung `06_powerbi_anleitung.md`

**Menschliche Entscheidungen:** Export-Skript statt `.pbix`, flache Tabelle statt Star-Schema.

---

### Phase 9: Metadaten-Extraktion und Haushaltsrelevanz (ca. 45 Min., Folgesession)

**Vorgehen:** Brainstorming mit Scope-Auswahl (Mehrfachauswahl), dann Implementierung.

**KI-Beitrag:**
- Empirische Analyse der PDF-Köpfe (Datums- und Absenderformate, E-Mail-Domains) an Stichproben
- `extractor/metadata.py`: Berichtsdatum (numerisch + ausgeschrieben → ISO), Absender (inkl. umgebrochener Zeilen), Ressort-Kürzel; zweite Ausgabe `dokumente.csv` mit Haushaltsrelevanz-Flag
- Integration in App-Treffertabelle und Power-BI-Export
- 19 Metadaten-Tests + 3 Join-Tests; Rausch-Filterung (`Stand:`, reine Seitenzahlen)

**Menschliche Entscheidungen:** Auswahl der Features (Metadaten + Relevanz-Flag), Integration in App + Power BI, konservative Relevanz-Heuristik.

---

### Phase 10: Werkzeuge und Doku-Pflege (ca. 10 Min., Folgesession)

**KI-Beitrag:** Ruff-Konfiguration in `pyproject.toml` (`uv run ruff format`); Aktualisierung aller betroffenen Dokumentationsdateien.

**Menschliche Entscheidungen:** Wunsch nach Ruff; keine automatische Umformatierung des Bestands.

---

## Gesamtaufwand

| Phase | Zeit |
|---|---|
| Problemanalyse und Datenerkundung | ~15 Min. |
| Konzeption und Brainstorming | ~30 Min. |
| Implementierung Streamlit-App | ~45 Min. |
| Implementierung Extractor | ~30 Min. |
| Dokumentation | ~20 Min. |
| Code-Review und Fehlerbehebung | ~30 Min. |
| Mehrjahres-Haushaltsdaten | ~30 Min. |
| Power-BI-Datenprodukt (Folgesession) | ~30 Min. |
| Metadaten + Haushaltsrelevanz (Folgesession) | ~45 Min. |
| Werkzeuge und Doku-Pflege (Folgesession) | ~10 Min. |
| **Gesamt** | **~5 Stunden** |

---

## Bewertung der KI-Unterstützung

**Was gut funktioniert hat:**
- Schnelle Datenerkundung: Claude Code konnte in Minuten die Struktur der PDFs und CSVs analysieren, was manuell deutlich länger gedauert hätte
- Code-Qualität: Die generierten Tests sind vollständig und decken Randfälle ab (Deduplication, Einzelplan-Notation, 3-stellige Kapitelnummern)
- Selbstständige Fehlerbehebung: Bugs im Test wurden erkannt und eigenständig behoben

**Was menschliche Kontrolle erforderte:**
- Architekturentscheidungen (keine externe API, Technologieauswahl)
- Verifikation der Extraktionsergebnisse auf Plausibilität
- Manuelle UI-Prüfung im Browser
- Korrekturen bei Tool-Nutzung (uv statt venv)

**Transparenzhinweis:** Alle Code-Artefakte wurden von Claude Code generiert und vom Bewerber reviewed und getestet. Die inhaltliche Konzeption (Problemverständnis, Designentscheidungen, Priorisierung) erfolgte durch den Bewerber im Dialog mit dem KI-Tool.
