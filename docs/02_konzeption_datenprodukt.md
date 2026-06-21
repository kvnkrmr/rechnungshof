# Konzeption: Datenprodukt — Interaktives Dashboard

## Zielgruppe und Nutzungskontext

Das Datenprodukt richtet sich an Mitglieder des Abgeordnetenhauses von Berlin sowie deren Mitarbeitende. Die Nutzenden haben in der Regel keinen technischen Hintergrund und erwarten eine intuitive, selbsterklärende Oberfläche. Der typische Anwendungsfall: Ein Abgeordneter oder eine Abgeordnete möchte wissen, welche Roten Nummern im Zusammenhang mit einem bestimmten Haushaltstitel behandelt wurden.

## Gewählter Ansatz: Streamlit-Web-App

### Architektur

```
extractions.csv          Haushaltsdaten CSV
(Extractor-Output)       (OpenData Berlin)
        │                       │
        └──────────┬────────────┘
                   ▼
            Streamlit App
            ├── Sidebar: Titelsuche und -auswahl
            ├── Hauptbereich: Treffertabelle
            └── Expander: Haushaltsinformationen
```

### Begründung der Technologiewahl

**Streamlit** wurde gewählt, weil:
- Es in der Zielumgebung (Python) verfügbar ist
- Es ohne Serverinfrastruktur lokal ausführbar ist (`streamlit run app/app.py`)
- Es eine professionelle, responsive Oberfläche mit minimalem Boilerplate-Code ermöglicht
- Es nativ CSV-Daten via pandas verarbeitet

Die Alternative **Power BI** wurde für eine spätere Phase geplant, da eine `.pbix`-Datei für Nicht-Entwickler einfacher zu öffnen ist, aber weniger flexibel in der Anpassung.

### UI-Design-Entscheidungen

**Suchfeld + Dropdown statt reiner Freitext-Suche:** Die Titelliste enthält über 10.000 Einträge. Ein vorgefiltertes Dropdown vermeidet Tippfehler und zeigt direkt die verfügbaren Optionen.

**Expander für Haushaltsinformationen:** Der Budget-Kontext (Soll-Betrag, Kapitel, Einzelplan) ist ergänzende Information — er ist standardmäßig aufgeklappt, kann aber weggeklappt werden um mehr Platz für die Treffertabelle zu schaffen.

**PDF-Download-Button statt Link:** Streamlit-Download-Buttons funktionieren ohne Browser-PDF-Viewer-Konfiguration und ermöglichen das direkte Öffnen des Dokuments.

**Seitenangabe in der Treffertabelle:** Mehrere Seiten eines Dokuments können denselben Titel referenzieren. Die Seitenanzeige ermöglicht gezieltes Nachschlagen ohne das ganze Dokument durchsuchen zu müssen.

**Haushaltsplan-Auswahl:** Die Roten Nummern der 19. Wahlperiode beziehen sich auf mehrere Doppelhaushalte. Über ein Dropdown lässt sich der Haushaltsplan wählen (2020/21, 2022/23, 2024/25 oder „Alle"). Die Auswahl bestimmt, welche Titel auswählbar sind und für welche Jahre Soll-Beträge angezeigt werden. Standard ist „Alle", damit kein referenzierter Titel unauffindbar ist — auch solche, die nur in einem älteren Haushaltsplan existieren.

### Datenmodell

Die App arbeitet mit zwei Datenquellen:

| Quelle | Format | Inhalt |
|---|---|---|
| `data/extractions.csv` | CSV (UTF-8) | Extrahierte Referenzen: Pfad, Seite, Merkmal, Nummer |
| Haushaltsdaten 2020–2025 | CSV + 2× Excel | Drei Doppelhaushalte (2020/21, 2022/23, 2024/25) mit Bezeichnungen und Soll-Beträgen |

Die drei Haushaltsdateien haben **unterschiedliche Strukturen** und werden in ein einheitliches Langformat überführt: die CSV (2024/25) und die Excel-Datei 2022/23 liegen bereits im Langformat (Spalten `Jahr`/`Betrag`) vor; die Excel-Datei 2020/21 ist im **Breitformat** (`Ansatz 2020 in €`, `Ansatz 2021 in €`) und wird entpivotiert. Aus dem Jahr wird eine `Haushaltsplan`-Spalte abgeleitet.

Die Verknüpfung erfolgt über das Paar **(Kapitel, Titel)**. Das ist zwingend, weil eine Titelnummer nur *innerhalb* eines Kapitels eindeutig ist — dieselbe 5-stellige Titelnummer kommt in vielen verschiedenen Kapiteln vor (in den Haushaltsdaten betrifft das rund 37 % der Titelnummern). Eine Verknüpfung allein über die Titelnummer würde Rote Nummern fälschlich fremden Kapiteln zuordnen und Soll-Beträge über mehrere Kapitel hinweg falsch aufsummieren. Kapitelangaben werden auf 4 Stellen, Titel auf 5 Stellen normalisiert (zero-padded).

Da die Extraktions-CSV Kapitel und Titel als *separate* Zeilen führt (keine direkte Paarung im Dokument), gilt eine Rote Nummer als zu (Kapitel K, Titel T) zugehörig, wenn das Dokument sowohl die Titelnummer T als auch die Kapitelnummer K nennt. Eine seitengenaue Paarung wäre eine mögliche Verfeinerung (siehe Ausblick).

### Caching

Streamlit's `@st.cache_data` Decorator verhindert, dass die Datendateien bei jedem Seitenaufruf neu eingelesen werden. Das ist hier besonders relevant, da das Einlesen aller drei Haushaltsdateien (eine 24-MB-CSV plus zwei Excel-Dateien) mehrere Sekunden dauert. Das Caching lädt die Daten einmal je Session; die Filterung nach Haushaltsplan und Titel erfolgt anschließend in-memory.

## Ausblick: Mögliche Erweiterungen

### Kurzfristig realisierbar
- **Volltextvorschau**: Auszug der relevanten Textstelle aus dem PDF (Seite N, Zeilen um die Fundstelle) direkt in der App anzeigen
- **Mehrfach-Titel-Ansicht**: Gleichzeitige Auswahl mehrerer Titel und Anzeige der jeweiligen Roten Nummern
- **Soll-Verlauf visualisieren**: Die bereits geladenen Jahre 2020–2025 als kleine Trendlinie je Titel darstellen
- **Export**: Download der gefilterten Ergebnistabelle als CSV oder Excel

### Mittelfristig
- **Power BI Datenprodukt** (prototypisch umgesetzt): Ein flacher CSV-Export (`powerbi/export_powerbi.py` → `data/powerbi_export.csv`) liefert dieselben Daten und dieselbe Verknüpfungslogik für Nutzende, die Power BI bevorzugen oder den Bericht in bestehende Dashboards des Rechnungshofs einbetten möchten. Eine `.pbix` lässt sich nur mit Power BI Desktop erzeugen; die Aufbauanleitung dazu steht in [06_powerbi_anleitung.md](06_powerbi_anleitung.md). Power BI ermöglicht erweiterte Drill-Down-Visualisierungen.
- **Umgekehrte Suche**: Ausgehend von einer Roten Nummer alle referenzierten Titel anzeigen
- **Kapitel-Drilldown**: Hierarchische Navigation von Einzelplan → Kapitel → Titel → Rote Nummern
- **Heatmap**: Visualisierung welche Titel besonders häufig Gegenstand von Hauptausschuss-Vorgängen sind

### Langfristig
- **Integration in bestehendes Dashboard**: Die Rote-Nummern-Verknüpfung als zusätzliche Ebene in das bestehende Landeshaushalt-Dashboard des Rechnungshofs einbetten
- **Benachrichtigungsfunktion**: Abgeordnete können Titel „abonnieren" und werden informiert, wenn eine neue Rote Nummer diesen Titel referenziert
- **Mehrsprachigkeit**: Englische Oberfläche für internationale Delegationen
- **Zugangskontrolle**: Optional einfache Authentifizierung (z.B. über bestehende Parlamentsinfrastruktur), falls nicht alle Inhalte öffentlich zugänglich sein sollen
