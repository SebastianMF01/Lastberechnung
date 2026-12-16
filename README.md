# Lastberechnung

## Lastprofilgenerator V0.1

Die lokale Streamlit-Anwendung verteilt einen Jahresstromverbrauch in kWh auf die Stunden eines Kalenderjahres. Jeder Tag enthält 24 Stunden, auch bei der Zeitumstellung. Ein Schaltjahr hat 8 784 Stunden.

### Start in VS Code

Den Ordner mit `app.py` öffnen. Über die Befehlspalette **Python: Create Environment** eine virtuelle Umgebung (Venv) mit Python 3.11 oder neuer erstellen, diese als Interpreter auswählen und ein neues Terminal öffnen. In der aktivierten Umgebung ausführen:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Im Browser Jahresverbrauch und Kalenderjahr eingeben, Bundesland und Zeitschritt auswählen, **Berechnen** wählen und die Intervallwerte über **CSV herunterladen** speichern. Die CSV enthält UTF-8-Text mit Semikolon als Feldtrenner und Dezimalpunkt.

Der Schieber bietet 15, 30, 45 und 60 Minuten (Voreinstellung). Jeder Zeitstempel bezeichnet den Intervallbeginn. Das Modell verteilt die Stundenenergie gleichmäßig auf vier Viertelstunden und fasst diese im gewählten Raster zusammen. So enthält etwa das Intervall 00:45 bis 01:30 eine Viertelstunde aus der ersten und zwei aus der zweiten Stunde. Rundungsreste werden in Millionsteln kWh innerhalb der jeweiligen Stunde verteilt.

### Modell und Anpassung

Die Unterscheidung nach Tagesart und der saisonale Verlauf orientieren sich methodisch am Haushaltsprofil H0. Alle Stundenfaktoren, die Saisonamplitude und die Zufallsstreuung sind eigene Modellannahmen. Die Ausgabe enthält synthetische Werte. [BDEW-Dokumentation zum Haushaltsprofil H0](https://www.bdew.de/media/documents/2000131_Anwendung-repraesentativen_Lastprofile-Step-by-step.pdf)

In `lastprofil.py` stehen die 24 relativen Stundenwerte je Tagesart. Werktage haben eine frühe Morgenspitze, Samstage einen späteren Anstieg und Sonntage eine ausgeprägte Mittagsspitze. Bundesweite Feiertage und Feiertage des ausgewählten Bundeslandes verwenden das Sonntagsprofil. Maßgeblich ist der Bundeslandkalender der Bibliothek `holidays`; örtliche Sonderregeln einzelner Gemeinden werden nicht gesondert erfasst. Ein jährlicher Kosinus moduliert die Gewichte um ±15 % mit Maximum Mitte Januar. Jede Stunde erhält zusätzlich einen gleichverteilten Zufallsfaktor zwischen 0,9 und 1,1. Das Kalenderjahr als Startwert macht das Ergebnis reproduzierbar.

Für ein anderes Modell genügt es, `profilgewichte(zeitachse)` auszutauschen. Die Funktion liefert je Stunde ein positives ganzzahliges Gewicht. `lastprofil_berechnen` multipliziert den Jahresverbrauch mit dem jeweiligen Anteil am Gesamtgewicht. Sie verteilt verbleibende Millionstel kWh auf die Stunden mit den größten Rundungsresten. Dadurch bleibt die Summe auch bei sechs Nachkommastellen exakt. Beim Einlesen für eine exakte Summenprüfung die Verbrauchsspalte als Dezimalzahlen lesen.

In Jupyter mit dem Projektordner als Arbeitsverzeichnis:

```python
from lastprofil import lastprofil_berechnen

profil = lastprofil_berechnen(2026, 5700, bundesland="BY", zeitschritt_minuten=45)  # Beispiel für Bayern.
profil.head()
```

`app.py` verarbeitet die Eingaben und zeigt die Kennzahlen und die Tabelle an. `export.py` serialisiert dasselbe berechnete Profil für den Download. Die benötigten Bibliotheken stehen in `requirements.txt`.
