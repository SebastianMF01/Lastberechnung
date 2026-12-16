"""Stündlicher Haushaltsverbrauch in kWh, unabhängig von Streamlit."""  # Beschreibt den Zweck und die Einheit dieses Moduls.

from calendar import isleap  # Importiert die Schaltjahrprüfung.
from decimal import Decimal  # Lädt den Zahlentyp für exakte Dezimalwerte.
from math import cos, tau  # Importiert Kosinus und den Vollwinkel von zwei Pi.
from random import Random  # Lädt den Zufallsgenerator für stündliche Schwankungen.

import holidays  # Bindet den Feiertagskalender ein.
import pandas as pd  # Lädt Pandas für Zeitachse und Ergebnistabelle.


# 1. Die Zeitachse enthält für jeden Kalendertag genau 24 lokale Modellstunden.
def zeitachse_erstellen(jahr):  # Definiert die Erstellung aller Stunden eines Jahres.
    return pd.date_range(f"{jahr}-01-01", periods=24 * (365 + isleap(jahr)), freq="h")  # Erzeugt ab Neujahr 24 Stunden je Tag, im Schaltjahr für einen zusätzlichen Tag.


# 2. Bundesländer und Feiertagskalender
BUNDESLAENDER = {  # Verknüpft die Namen der Auswahlliste mit den Kennungen der Kalenderbibliothek.
    "Baden-Württemberg": "BW",  # Kalenderkennung für Baden-Württemberg.
    "Bayern": "BY",  # Kalenderkennung für Bayern.
    "Berlin": "BE",  # Kalenderkennung für Berlin.
    "Brandenburg": "BB",  # Kalenderkennung für Brandenburg.
    "Bremen": "HB",  # Kalenderkennung für Bremen.
    "Hamburg": "HH",  # Kalenderkennung für Hamburg.
    "Hessen": "HE",  # Kalenderkennung für Hessen.
    "Mecklenburg-Vorpommern": "MV",  # Kalenderkennung für Mecklenburg-Vorpommern.
    "Niedersachsen": "NI",  # Kalenderkennung für Niedersachsen.
    "Nordrhein-Westfalen": "NW",  # Kalenderkennung für Nordrhein-Westfalen.
    "Rheinland-Pfalz": "RP",  # Kalenderkennung für Rheinland-Pfalz.
    "Saarland": "SL",  # Kalenderkennung für Saarland.
    "Sachsen": "SN",  # Kalenderkennung für Sachsen.
    "Sachsen-Anhalt": "ST",  # Kalenderkennung für Sachsen-Anhalt.
    "Schleswig-Holstein": "SH",  # Kalenderkennung für Schleswig-Holstein.
    "Thüringen": "TH",  # Kalenderkennung für Thüringen.
}  # Ende der alphabetisch sortierten Auswahl.


def feiertagskalender(jahr, bundesland=None):  # Ohne Länderkennung gelten die bundesweiten Feiertage.
    return holidays.Germany(years=jahr, subdiv=bundesland)  # Lädt den Kalender für das Jahr und die gewählte Region.


# 3. Eigene dimensionslose Tagesgewichte von 00 bis 23 Uhr. Eine Grundlast
# bleibt nachts bestehen. Am Wochenende verschieben sich Frühstück und Mittag.
WERKTAG = (36, 30, 27, 26, 28, 41, 79, 105, 83, 66, 62, 70,  # Legt die relativen Werktagsgewichte für 0 bis 11 Uhr fest.
           85, 77, 69, 73, 89, 113, 140, 148, 129, 104, 76, 49)  # Ergänzt die Werktagsgewichte für 12 bis 23 Uhr.
SAMSTAG = (44, 36, 31, 28, 27, 30, 39, 61, 93, 112, 108, 116,  # Legt die Samstagsgewichte für 0 bis 11 Uhr fest.
           129, 109, 89, 83, 91, 108, 130, 139, 128, 109, 84, 61)  # Ergänzt die Samstagsgewichte für 12 bis 23 Uhr.
SONNTAG = (45, 37, 31, 28, 27, 28, 33, 48, 77, 105, 108, 120,  # Legt die Sonntagsgewichte für 0 bis 11 Uhr fest.
           142, 121, 97, 88, 92, 109, 128, 137, 121, 96, 68, 47)  # Ergänzt die Sonntagsgewichte für 12 bis 23 Uhr.


def profilgewichte(zeitachse, bundesland=None):  # Definiert die Gewichtung der Zeitstempel.
    """Erzeugt ein positives ganzzahliges Gewicht für jede Stunde."""  # Dokumentiert den Rückgabewert der Funktion.
    jahr = zeitachse[0].year  # Liest das Kalenderjahr aus dem ersten Zeitstempel.
    feiertage = feiertagskalender(jahr, bundesland)  # Holt die für diese Berechnung geltenden Feiertage.
    zufall = Random(jahr)  # Startet den Zufallsgenerator reproduzierbar mit der Jahreszahl.
    gewichte = []  # Bereitet die Liste für die Stundenfaktoren vor.
    for zeit in zeitachse:  # Verarbeitet die Stunden in ihrer zeitlichen Reihenfolge.
        if zeit.weekday() == 6 or zeit.date() in feiertage:  # Erkennt Sonntage und Feiertage der gewählten Region anhand des Datums.
            tag = SONNTAG  # Wählt für diese Tage das Sonntagsprofil.
        elif zeit.weekday() == 5:  # Erkennt einen Samstag anhand der Wochentagsnummer 5.
            tag = SAMSTAG  # Wählt das Samstagsprofil.
        else:  # Erfasst die übrigen Tage von Montag bis Freitag.
            tag = WERKTAG  # Wählt das Werktagsprofil.
        # Der Kosinus hebt den Winter um bis zu 15 % an und senkt den Sommer.
        saison = 1 + 0.15 * cos(tau * (zeit.dayofyear - 15) / (365 + isleap(jahr)))  # Berechnet den Saisonfaktor mit Maximum am 15. Januar und Minimum im Sommer.
        # Der Faktor 1000 erhält beim Runden die Feinheit der Gewichte.
        gewichte.append(round(1000 * tag[zeit.hour] * saison * zufall.uniform(0.9, 1.1)))  # Skaliert das Stundengewicht saisonal und zufällig um den Faktor 0,9 bis 1,1 und speichert es ganzzahlig.
    return gewichte  # Gibt alle Stundenfaktoren in chronologischer Reihenfolge zurück.


# 4. Jede Stunde erhält ihren Anteil am Jahresgewicht. Ganze Millionstel kWh
# und die Verteilung der größten Divisionsreste sichern die exakte CSV-Summe.
def lastprofil_berechnen(jahr, jahresverbrauch_kwh, bundesland=None, zeitschritt_minuten=60):  # Definiert die Berechnung für Kalenderjahr und Jahresenergie in kWh.
    menge = Decimal(str(jahresverbrauch_kwh))  # Liest den Jahresverbrauch über seine dezimale Schreibweise ein.
    if not menge.is_finite() or menge < 0:  # Prüft, ob der Verbrauch endlich und mindestens null ist.
        raise ValueError("Bitte einen endlichen, nichtnegativen Jahresverbrauch eingeben.")  # Bricht bei unzulässigen Werten mit einer Fehlermeldung ab.
    einheiten = menge * 1_000_000  # Rechnet kWh in Millionstel kWh um.
    if einheiten != int(einheiten):  # Prüft, ob ein Bruchteil eines Millionstels übrig bleibt.
        raise ValueError("Der Jahresverbrauch darf höchstens sechs Nachkommastellen haben.")  # Meldet eine für das CSV-Format zu feine Eingabe.
    zeiten = zeitachse_erstellen(jahr)  # Erzeugt alle Zeitstempel des Kalenderjahres.
    gewichte = profilgewichte(zeiten, bundesland)  # Berechnet den relativen Verbrauchsfaktor für jede Stunde.
    gesamtgewicht = sum(gewichte)  # Addiert die Gewichte als Bezugsgröße für die Verteilung.
    anteile, reste = zip(*(divmod(int(einheiten) * g, gesamtgewicht) for g in gewichte))  # Teilt die gewichteten Millionstel durch das Gesamtgewicht und sammelt Ganzzahlanteile und Reste.
    werte = list(anteile)  # Kopiert die abgerundeten Stundenanteile in eine veränderbare Liste.
    reihenfolge = sorted(range(len(werte)), key=reste.__getitem__, reverse=True)  # Sortiert die Stundenpositionen nach absteigendem Divisionsrest.
    for position in reihenfolge[:int(einheiten) - sum(werte)]:  # Wählt genau so viele Stunden mit großem Rest aus, wie noch Millionstel fehlen.
        werte[position] += 1  # Teilt der ausgewählten Stunde ein zusätzliches Millionstel kWh zu.
    return intervalltabelle(zeiten, werte, zeitschritt_minuten)  # Fasst die Energie im gewünschten Zeitraster zusammen.


# 5. Stundenenergie aufteilen und im gewählten Zeitschritt ausgeben.
def intervalltabelle(zeiten, werte, minuten):  # Erwartet Stundenanfänge und ganzzahlige Millionstel kWh je Stunde.
    if minuten not in (15, 30, 45, 60):  # Prüft den Zeitschritt auch bei direktem Aufruf aus Jupyter.
        raise ValueError("Der Zeitschritt muss 15, 30, 45 oder 60 Minuten betragen.")  # Benennt die zulässigen Raster.
    if minuten != 60:  # Für kürzere Intervalle bilden Viertelstunden das gemeinsame Grundraster.
        viertelwerte = []  # Sammelt die Energie jeder Viertelstunde in Millionstel kWh.
        for energie in werte:  # Verteilt jede bereits gerundete Stundenenergie separat.
            anteil, rest = divmod(energie, 4)  # Ermittelt vier gleiche Grundanteile und den ganzzahligen Rest.
            viertelwerte.extend(anteil + (i < rest) for i in range(4))  # Verteilt übrige Millionstel auf die ersten Viertelstunden.
        breite = minuten // 15  # Bestimmt die Anzahl der Viertelstunden je Ausgabeintervall.
        werte = [sum(viertelwerte[i:i + breite]) for i in range(0, len(viertelwerte), breite)]  # Addiert auch über Stundengrenzen hinweg.
        zeiten = pd.date_range(zeiten[0], periods=len(werte), freq=f"{minuten}min")  # Bildet den Beginn jedes Intervalls ab.
    return pd.DataFrame({"Zeitstempel": zeiten,  # Erstellt die Ergebnistabelle mit einer Zeitstempelspalte.
                         "Verbrauch_kWh": [Decimal(w).scaleb(-6) for w in werte]})  # Rechnet die ganzzahligen Millionstel als exakte Dezimalwerte in kWh zurück.
