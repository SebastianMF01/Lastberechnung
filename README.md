# Lastberechnung

## Lastprofilgenerator V0.1

Die lokale Streamlit-Anwendung verteilt einen Jahresstromverbrauch in kWh auf die Stunden eines Kalenderjahres. Jeder Tag enthält 24 Stunden, auch bei der Zeitumstellung. Ein Schaltjahr hat 8 784 Stunden.

### Start in VS Code

Den Ordner mit `app.py` öffnen. Über die Befehlspalette **Python: Create Environment** eine virtuelle Umgebung (Venv) mit Python 3.11 oder neuer erstellen, diese als Interpreter auswählen und ein neues Terminal öffnen. In der aktivierten Umgebung ausführen:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Im Browser Jahresverbrauch und Kalenderjahr eingeben, Bundesland, BDEW-Profil und Zeitschritt auswählen, **Berechnen** wählen und die Intervallwerte über **CSV herunterladen** speichern. Die CSV enthält UTF-8-Text mit Semikolon als Feldtrenner und Dezimalpunkt.

Der Schieber bietet 15, 30, 45 und 60 Minuten (Voreinstellung). Jeder Zeitstempel bezeichnet den Intervallbeginn. Zwei, drei oder vier aufeinanderfolgende Viertelstundenenergien ergeben den Wert für 30, 45 oder 60 Minuten.

### Profildaten und Berechnung

Die Anwendung liest `Datenaufbereitung_Lastprofile/bdew_lastprofile.csv` einmal je Python-Prozess. Jede Kombination aus Profil, Monat, Tagestyp und Viertelstundenbeginn muss genau einmal vorkommen. Sonntage und gesetzliche Feiertage im gewählten Bundesland erhalten den Tagestyp FT, übrige Samstage SA und übrige Wochentage WT. Die Werte beschreiben repräsentative Profile. Bei P25 und S25 bezieht sich die eingegebene Jahresenergie auf den Netzbezug nach Eigenversorgung.

Für H25, P25 und S25 multipliziert die Berechnung jeden Tabellenwert mit dem dimensionslosen Tagesfaktor `−3,92·10⁻¹⁰ t⁴ + 3,20·10⁻⁷ t³ − 7,02·10⁻⁵ t² + 2,10·10⁻³ t + 1,24`. Dabei zählt `t` ab 1 am 1. Januar bis einschließlich 365 bzw. 366. G25 und L25 verwenden die Tabellenwerte direkt. [BDEW-Anwendungshilfe 2025, Abschnitt 2.1](https://www.bdew.de/media/documents/2025-03-17_AWH_Aktualisierte_SLP_Strom_2025_Ver%C3%B6ffentlichung.pdf)

Jede Viertelstunde erhält die Jahresenergie in kWh multipliziert mit ihrem Anteil am gesamten Jahresgewicht. Die Verteilung verbleibender Millionstel kWh auf die größten Rundungsreste sichert die exakte CSV-Jahressumme. Größere Ausgabeintervalle summieren diese gerundeten Energiewerte.

In Jupyter mit dem Projektordner als Arbeitsverzeichnis:

```python
from lastprofil import lastprofil_berechnen

profil = lastprofil_berechnen(2026, 5700, bundesland="BY", zeitschritt_minuten=45, profil="P25")  # Beispiel für Bayern.
profil.head()
```

`app.py` verarbeitet die Eingaben und zeigt die Kennzahlen und die Tabelle an. `export.py` serialisiert dasselbe berechnete Profil für den Download. Die benötigten Bibliotheken stehen in `requirements.txt`.
