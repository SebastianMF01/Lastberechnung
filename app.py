"""Lokale Browseroberfläche des Lastprofilgenerators."""  # Beschreibt die Aufgabe dieses Moduls.

import re  # Lädt die Musterprüfung für die Texteingabe.

import streamlit as st  # Bindet Streamlit für die Browseroberfläche ein.

from export import csv_erstellen  # Importiert die Umwandlung der Tabelle in CSV-Daten.
from lastprofil import BUNDESLAENDER, PROFILE, lastprofil_berechnen  # Importiert die Berechnung der Stundenwerte.


# 1. Seitenkopf und Eingaben für Verbrauch und Jahr
st.set_page_config(page_title="Lastprofilgenerator V0.1")  # Setzt den Titel des Browser-Tabs.
st.title("Lastprofilgenerator V0.1")  # Zeigt die Überschrift auf der Seite an.
eingabe = st.text_input("Jahresstromverbrauch in kWh", value="5700",  # Öffnet ein frei beschreibbares Feld mit dem Startwert 5700.
                        help="Beispiel: 5700 oder 5700,25. Bitte ohne Tausendertrennzeichen eingeben.")  # Erklärt das erwartete Zahlenformat im Hilfetext.
verbrauch = eingabe.strip().replace(",", ".")  # Entfernt äußere Leerzeichen und vereinheitlicht das Dezimalzeichen.
jahr = st.number_input("Kalenderjahr", min_value=1900, max_value=2100, value=2026)  # Erfasst das Kalenderjahr und begrenzt die Auswahl auf 1900 bis 2100.

# 2. Standortauswahl für den Feiertagskalender
land = st.selectbox("Bundesland", list(BUNDESLAENDER))  # Zeigt die Namen aller 16 Bundesländer an.
kennung = BUNDESLAENDER[land]  # Übersetzt den ausgewählten Namen in die Kalenderkennung.

# 3. BDEW-Profil auswählen und die zugehörige Kurzbeschreibung daneben anzeigen.
profiltexte = {  # Ordnet jedem Profil den Menütext und die Erläuterung zu.
    "H25": ("Haushalt", "Typisches Verbrauchsprofil eines privaten Haushalts ohne/geringem enthaltenem PV-Einfluss."),  # Beschreibt den Haushaltsverbrauch für H25.
    "P25": ("Haushalt mit Photovoltaikanlage", "Typischer Netzbezug eines Haushalts mit Photovoltaikanlage unter Berücksichtigung der direkten PV-Eigenversorgung."),  # Beschreibt den Netzbezug mit PV für P25.
    "S25": ("Haushalt mit Photovoltaikanlage und Batteriespeicher", "Typischer Netzbezug eines Haushalts mit Photovoltaikanlage und Batteriespeicher unter Berücksichtigung der Eigenversorgung."),  # Beschreibt den Netzbezug mit PV und Speicher für S25.
    "G25": ("Gewerbe", "Typisches Stromverbrauchsprofil von Gewerbebetrieben."),  # Hinterlegt den Hinweis zum Gewerbeprofil.
    "L25": ("Landwirtschaft", "Typisches Stromverbrauchsprofil landwirtschaftlicher Betriebe."),  # Hinterlegt den Hinweis zum Landwirtschaftsprofil.
}  # Schließt die Zuordnung der fünf Beschreibungen ab.
auswahl, info = st.columns(2)  # Platziert die Erläuterung neben der Profilauswahl.
profilcode = auswahl.selectbox("BDEW-Standardlastprofil", PROFILE,  # Liefert den ausgewählten Profilcode an die Berechnung.
                               format_func=lambda code: f"{code} – {profiltexte[code][0]}")  # Zeigt neben dem Code die ausgeschriebene Bezeichnung.
info.info(profiltexte[profilcode][1])  # Aktualisiert den Hinweis bei jeder Auswahl.

# 4. Zeitschritt der Ergebnisse
minuten = st.slider("Zeitschritt", 15, 60, value=60, step=15, format="%d min")  # Wählt die Dauer jedes Ausgabeintervalls.

# 5. Berechnung für die aktuellen Eingaben
if st.button("Berechnen"):  # Reagiert auf einen Klick auf die Berechnen-Schaltfläche.
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,6})?", verbrauch):  # Prüft die gesamte Eingabe auf Ziffern und optional bis zu sechs Dezimalstellen.
        st.error("Bitte eine nichtnegative Zahl mit höchstens sechs Nachkommastellen eingeben.")  # Zeigt bei ungültiger Eingabe einen Korrekturhinweis an.
    else:  # Verarbeitet die Eingabe, wenn das Zahlenformat gültig ist.
        try:  # Zeigt Fehler in der lokalen Profiltabelle direkt an der Eingabe an.
            ergebnis = lastprofil_berechnen(jahr, verbrauch, kennung, minuten, profilcode)  # Berechnet das gewählte Profil für Standort, Jahr und Zeitraster.
        except (ValueError, OSError) as fehler:  # Fängt Datenfehler und Lesefehler der lokalen Datei ab.
            st.error(str(fehler))  # Zeigt den konkreten Fehler in der Oberfläche.
            st.stop()  # Beendet die Darstellung für diesen Berechnungsversuch.
        st.session_state.regionales_ergebnis = ((jahr, verbrauch, kennung, minuten, profilcode), ergebnis)  # Speichert die Eingaben zusammen mit der berechneten Tabelle.


# 6. Kennzahlen, Download und Tabelle stammen aus derselben Berechnung.
if "regionales_ergebnis" in st.session_state:  # Prüft, ob die Sitzung bereits ein berechnetes Profil enthält.
    eingaben, profil = st.session_state.regionales_ergebnis  # Liest die gespeicherten Eingaben und die zugehörige Tabelle aus.
    if (jahr, verbrauch, kennung, minuten, profilcode) == eingaben:  # Zeigt das Ergebnis nur für die aktuell sichtbaren Eingaben.
        summe = profil["Verbrauch_kWh"].sum()  # Addiert alle Energiemengen der Intervalle in kWh.
        st.metric("Anzahl der Zeitintervalle", len(profil))  # Zeigt die Anzahl der Tabellenzeilen und damit der Intervalle.
        st.metric(f"Durchschnittlicher Verbrauch je {minuten} min", f"{summe / len(profil):.6f} kWh")  # Teilt die Jahresenergie durch die Intervallzahl und zeigt den Mittelwert an.
        st.metric("Summe des berechneten Jahresverbrauchs", f"{summe:.0f} kWh")  # Rundet die Jahressumme für die Anzeige auf ganze kWh.
        menge = format(summe, "f").rstrip("0").rstrip(".")  # Entfernt überflüssige Dezimalnullen und den verbleibenden Punkt für den Dateinamen.
        st.download_button("CSV herunterladen", csv_erstellen(profil),  # Übergibt die CSV-Daten an die Download-Schaltfläche.
                           file_name=f"Lastprofil_{jahr}_{menge}kWh.csv", mime="text/csv")  # Legt den Dateinamen aus Jahr und kWh sowie den CSV-Dateityp fest.
        st.dataframe(profil, hide_index=True)  # Zeigt die Intervallwerte ohne zusätzliche Indexspalte an.

        # 7. Visuelle Ausgabe des monatlichen Verbrauchs
        monate = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"]  # Reihenfolge auf der X-Achse.
        summen = profil.groupby(profil["Zeitstempel"].dt.month)["Verbrauch_kWh"].sum()  # Addiert die exakten kWh je Kalendermonat.
        balken = [{"Monat": monate[nr - 1], "kWh": float(wert), "Anzeige": f"{wert:.0f}"}  # Rundet nur die sichtbare Beschriftung.
                  for nr, wert in summen.items()]  # Erstellt einen Balken je Monat.
        st.vega_lite_chart(balken, spec={  # Zeichnet Balken und Zahlen auf denselben Achsen.
            "title": f"Monatlicher Verbrauch - {profilcode}",  # Übernimmt das berechnete Profil in den Titel.
            "encoding": {  # Gemeinsame Koordinaten für beide Ebenen.
                "x": {"field": "Monat", "type": "ordinal", "sort": monate, "axis": {"labelAngle": 0}},  # Januar bis Dezember.
                "y": {"field": "kWh", "type": "quantitative", "title": "Verbrauch [kWh]"},  # Monatliche Energiemenge.
            },  # Ende der Achsendefinition.
            "layer": [  # Legt die Zahlen über die Balken.
                {"mark": "bar"},  # Balkenhöhe entspricht der ungerundeten Monatssumme.
                {"mark": {"type": "text", "dy": -8}, "encoding": {"text": {"field": "Anzeige", "type": "nominal"}}},  # Ganze kWh am Balkenende.
            ],  # Ende der Diagrammebenen.
        }, use_container_width=True)  # Nutzt die verfügbare Breite der Ergebnisseite.
st.caption(f"Feiertagskalender für {land}. [BDEW-Standardlastprofile Strom]"  # Nennt den verwendeten Feiertagskalender unter der Ausgabe.
           "(https://www.bdew.de/energie/standardlastprofile-strom/).")  # Verlinkt die Quelle der Profildaten.
