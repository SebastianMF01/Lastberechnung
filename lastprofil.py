"""BDEW-Intervallenergie in kWh, unabhängig von Streamlit."""  # Beschreibt den Zweck und die Einheit dieses Moduls.

from calendar import isleap  # Importiert die Schaltjahrprüfung.
from decimal import Decimal  # Lädt den Zahlentyp für exakte Dezimalwerte.
from functools import lru_cache  # Hält die einmal gelesene CSV im Speicher.
from pathlib import Path  # Findet die CSV relativ zu diesem Modul.

import holidays  # Bindet den Feiertagskalender ein.
import pandas as pd  # Lädt Pandas für Zeitachse und Ergebnistabelle.


# 1. Die Zeitachse enthält für jeden Kalendertag genau 24 lokale Modellstunden.
def zeitachse_erstellen(jahr, minuten=60):  # Definiert die Erstellung des Zeitrasters eines Jahres.
    return pd.date_range(f"{jahr}-01-01", periods=(1440 // minuten) * (365 + isleap(jahr)), freq=f"{minuten}min")  # Erzeugt ab Neujahr 24 Stunden je Tag, im Schaltjahr für einen zusätzlichen Tag.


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


# 3. BDEW-Tabellenwerte laden und auf vollständige, eindeutige Schlüssel prüfen.
PROFILE = ("H25", "P25", "S25", "G25", "L25")  # Reihenfolge im Auswahlfeld, beginnend mit dem Haushaltsprofil.
SCHLUESSEL = ["Profil", "Monat", "Tagestyp", "Uhrzeit"]  # Diese vier Merkmale bestimmen einen Tabellenwert.


@lru_cache(maxsize=1)  # Alle Berechnungen im selben Prozess verwenden dieselbe geprüfte Tabelle.
def profildaten_laden():  # Lädt und prüft die vollständige BDEW-Tabelle.
    pfad = Path(__file__).parent / "Datenaufbereitung_Lastprofile" / "bdew_lastprofile.csv"  # Projektbezogener Datenpfad.
    daten = pd.read_csv(pfad, sep=";", usecols=SCHLUESSEL + ["Wert"], dtype={"Wert": str})  # Liest Dezimalwerte ohne binäre Rundung.
    index = pd.MultiIndex.from_frame(daten[SCHLUESSEL])  # Bildet die Schlüssel unabhängig von der Zeilenreihenfolge.
    if index.has_duplicates:  # Jeder Profilschlüssel darf nur einmal vorkommen.
        raise ValueError(f"Doppelter BDEW-Eintrag: {index[index.duplicated()][0]}")  # Nennt den ersten mehrfach vorhandenen Schlüssel.
    uhrzeiten = [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 15, 30, 45)]  # 96 Intervallanfänge pro Tag.
    erwartet = pd.MultiIndex.from_product([PROFILE, range(1, 13), ("WT", "SA", "FT"), uhrzeiten])  # Bildet alle benötigten Kombinationen aus den vier Schlüsselspalten.
    fehlend = erwartet.difference(index)  # Prüft alle Profile und Monate bereits beim Einlesen.
    if len(fehlend):  # Erkennt Lücken in der Profiltabelle.
        raise ValueError(f"Fehlender BDEW-Eintrag: {fehlend[0]}")  # Nennt die erste fehlende Zuordnung.
    if not daten["Wert"].str.fullmatch(r"[0-9]+(?:\.[0-9]+)?").fillna(False).all():  # Prüft auch leere Felder und ungültige Zahlen vor der Umrechnung.
        raise ValueError("Die Spalte Wert muss nichtnegative Dezimalzahlen enthalten.")  # Meldet einen ungültigen Ausgangswert.
    werte = daten["Wert"].map(Decimal)  # Liest die Dezimalstellen der Originaldatei exakt.
    stellen = max(-wert.as_tuple().exponent for wert in werte)  # Gemeinsame Skala für die ganzzahlige Verteilung.
    daten["Wert"] = [int(wert.scaleb(stellen)) for wert in werte]  # Der gemeinsame Faktor kürzt sich bei der Normierung.
    return daten  # Stellt die geprüften Tabellenwerte zur weiteren Verwendung bereit.


# 4. Viertelstunden nach Profil, Monat, Tagestyp und Uhrzeit zuordnen und dynamisieren.
def profilgewichte(zeitachse, bundesland=None, profil="H25"):  # Berechnet das relative Jahresprofil auf Basis der CSV.
    feiertage = feiertagskalender(zeitachse[0].year, bundesland)  # Verwendet den Kalender des gewählten Bundeslands.
    kalender = pd.DataFrame({"Profil": profil, "Monat": zeitachse.month, "Tagestyp": "WT",  # Übernimmt Profil und Monat und setzt zunächst den Tagestyp Werktag.
                             "Uhrzeit": zeitachse.strftime("%H:%M")})  # Verwendet den Intervallbeginn als Uhrzeit.
    kalender.loc[zeitachse.weekday == 5, "Tagestyp"] = "SA"  # Samstage erhalten das Samstagsprofil.
    freie_tage = (zeitachse.weekday == 6) | zeitachse.normalize().isin(pd.to_datetime(list(feiertage)))  # Erkennt Sonntage und Feiertage unabhängig von der Uhrzeit.
    kalender.loc[freie_tage, "Tagestyp"] = "FT"  # Feiertage überschreiben auch die Samstagszuordnung.
    tabelle = kalender.merge(profildaten_laden(), on=SCHLUESSEL, how="left", validate="many_to_one")  # Ordnet jedem Intervall genau eine Tabellenzeile zu.
    if tabelle["Wert"].isna().any():  # Verhindert eine Berechnung mit unzugeordneten Viertelstunden.
        raise ValueError(f"Kein BDEW-Wert für {profil} im angeforderten Kalender.")  # Meldet einen fehlgeschlagenen Abgleich mit dem Kalender.
    gewichte = tabelle["Wert"].tolist()  # Python-Ganzzahlen vermeiden Überläufe bei der Multiplikation.
    if profil in ("H25", "P25", "S25"):  # Wählt die drei dynamisierten Haushaltsprofile.
        # BDEW 2025, Anwendungshilfe Abschnitt 2.1: Tagespolynom mal 10^12.
        # Die gemeinsame Skalierung fällt bei der anschließenden Normierung heraus.
        faktoren = {t: -392*t**4 + 320000*t**3 - 70200000*t**2 + 2100000000*t + 1240000000000  # Wertet das skalierte BDEW-Polynom mit ganzzahligen Koeffizienten aus.
                    for t in range(1, 367)}  # Der 1. Januar hat Tagesnummer 1, Schaltjahre reichen bis 366.
        gewichte = [wert * faktoren[tag] for wert, tag in zip(gewichte, zeitachse.dayofyear)]  # Multipliziert jeden Viertelstundenwert mit seinem Tagesfaktor.
    return gewichte  # Liefert die Gewichte in zeitlicher Reihenfolge.


# 5. Viertelstunden auf die Jahresenergie normieren und Rundungsreste verteilen.
def lastprofil_berechnen(jahr, jahresverbrauch_kwh, bundesland=None, zeitschritt_minuten=60, profil="H25"):  # Normiert das gewählte Profil und erzeugt die Ausgabetabelle.
    menge = Decimal(str(jahresverbrauch_kwh))  # Liest den Jahresverbrauch über seine dezimale Schreibweise ein.
    if not menge.is_finite() or menge < 0:  # Prüft, ob der Verbrauch endlich und mindestens null ist.
        raise ValueError("Bitte einen endlichen, nichtnegativen Jahresverbrauch eingeben.")  # Bricht bei unzulässigen Werten mit einer Fehlermeldung ab.
    einheiten = menge * 1_000_000  # Rechnet kWh in Millionstel kWh um.
    if einheiten != int(einheiten):  # Prüft, ob ein Bruchteil eines Millionstels übrig bleibt.
        raise ValueError("Der Jahresverbrauch darf höchstens sechs Nachkommastellen haben.")  # Meldet eine für das CSV-Format zu feine Eingabe.
    zeiten = zeitachse_erstellen(jahr, 15)  # Erzeugt alle Viertelstundenanfänge des Kalenderjahres.
    gewichte = profilgewichte(zeiten, bundesland, profil)  # Berechnet den relativen Verbrauchsfaktor für jede Viertelstunde.
    gesamtgewicht = sum(gewichte)  # Addiert die Gewichte als Bezugsgröße für die Verteilung.
    if gesamtgewicht <= 0:  # Ein Nullprofil lässt sich nicht auf einen Verbrauch normieren.
        raise ValueError(f"Das BDEW-Profil {profil} hat kein positives Jahresgewicht.")  # Meldet einen ungültigen Nenner für die Normierung.
    anteile, reste = zip(*(divmod(int(einheiten) * g, gesamtgewicht) for g in gewichte))  # Teilt die gewichteten Millionstel durch das Gesamtgewicht und sammelt Ganzzahlanteile und Reste.
    werte = list(anteile)  # Kopiert die abgerundeten Viertelstundenanteile in eine veränderbare Liste.
    reihenfolge = sorted(range(len(werte)), key=reste.__getitem__, reverse=True)  # Sortiert die Viertelstundenpositionen nach absteigendem Divisionsrest.
    for position in reihenfolge[:int(einheiten) - sum(werte)]:  # Wählt genau so viele Viertelstunden mit großem Rest aus, wie noch Millionstel fehlen.
        werte[position] += 1  # Teilt der ausgewählten Viertelstunde ein zusätzliches Millionstel kWh zu.
    return intervalltabelle(zeiten, werte, zeitschritt_minuten)  # Fasst die Energie im gewünschten Zeitraster zusammen.


# 6. Viertelstundenenergien ohne weitere Rundung im Ausgaberaster summieren.
def intervalltabelle(zeiten, werte, minuten):  # Fasst Viertelstunden zu Ausgabeintervallen zusammen.
    if minuten not in (15, 30, 45, 60):  # Unterstützt dieselben Raster wie der Schieber.
        raise ValueError("Der Zeitschritt muss 15, 30, 45 oder 60 Minuten betragen.")  # Meldet ein nicht unterstütztes Zeitraster.
    breite = minuten // 15  # Eine Ausgabestunde enthält vier Viertelstundenenergien.
    energien = [Decimal(sum(werte[i:i + breite])).scaleb(-6) for i in range(0, len(werte), breite)]  # Addiert Millionstel kWh je Intervall und rechnet in kWh um.
    return pd.DataFrame({"Zeitstempel": zeiten[::breite], "Verbrauch_kWh": energien})  # Energie in kWh je Intervall.
