"""Lokale Browseroberfläche des Lastprofilgenerators."""  # Beschreibt die Aufgabe dieses Moduls.

import re  # Lädt die Musterprüfung für die Texteingabe.

import streamlit as st  # Bindet Streamlit für die Browseroberfläche ein.

from export import csv_erstellen  # Importiert die Umwandlung der Tabelle in CSV-Daten.
from lastprofil import BUNDESLAENDER, lastprofil_berechnen  # Importiert die Berechnung der Stundenwerte.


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

# 3. Zeitschritt der Ergebnisse
minuten = st.slider("Zeitschritt", 15, 60, value=60, step=15, format="%d min")  # Wählt die Dauer jedes Ausgabeintervalls.

# 4. Berechnung für die aktuellen Eingaben
if st.button("Berechnen"):  # Reagiert auf einen Klick auf die Berechnen-Schaltfläche.
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,6})?", verbrauch):  # Prüft die gesamte Eingabe auf Ziffern und optional bis zu sechs Dezimalstellen.
        st.error("Bitte eine nichtnegative Zahl mit höchstens sechs Nachkommastellen eingeben.")  # Zeigt bei ungültiger Eingabe einen Korrekturhinweis an.
    else:  # Verarbeitet die Eingabe, wenn das Zahlenformat gültig ist.
        st.session_state.regionales_ergebnis = ((jahr, verbrauch, kennung, minuten), lastprofil_berechnen(jahr, verbrauch, kennung, minuten))  # Speichert Jahr, Verbrauch und berechnetes Profil für weitere Seitenaufrufe der Sitzung.

# 5. Kennzahlen, Download und Tabelle stammen aus derselben Berechnung.
if "regionales_ergebnis" in st.session_state:  # Prüft, ob die Sitzung bereits ein berechnetes Profil enthält.
    eingaben, profil = st.session_state.regionales_ergebnis  # Liest die gespeicherten Eingaben und die zugehörige Tabelle aus.
    if (jahr, verbrauch, kennung, minuten) == eingaben:  # Zeigt das Ergebnis nur für die aktuell sichtbaren Eingaben.
        summe = profil["Verbrauch_kWh"].sum()  # Addiert alle Energiemengen der Intervalle in kWh.
        st.metric("Anzahl der Zeitintervalle", len(profil))  # Zeigt die Anzahl der Tabellenzeilen und damit der Intervalle.
        st.metric(f"Durchschnittlicher Verbrauch je {minuten} min", f"{summe / len(profil):.6f} kWh")  # Teilt die Jahresenergie durch die Intervallzahl und zeigt den Mittelwert an.
        st.metric("Summe des berechneten Jahresverbrauchs", f"{summe:.0f} kWh")  # Rundet die Jahressumme für die Anzeige auf ganze kWh.
        menge = format(summe, "f").rstrip("0").rstrip(".")  # Entfernt überflüssige Dezimalnullen und den verbleibenden Punkt für den Dateinamen.
        st.download_button("CSV herunterladen", csv_erstellen(profil),  # Übergibt die CSV-Daten an die Download-Schaltfläche.
                           file_name=f"Lastprofil_{jahr}_{menge}kWh.csv", mime="text/csv")  # Legt den Dateinamen aus Jahr und kWh sowie den CSV-Dateityp fest.
        st.dataframe(profil, hide_index=True)  # Zeigt die Intervallwerte ohne zusätzliche Indexspalte an.
st.caption(f"Synthetisches Wohngebäudeprofil mit dem Feiertagskalender für {land}. "  # Beschreibt das Modell und den verwendeten Feiertagskalender.
           "Methodische Orientierung am [Haushaltsprofil H0 des BDEW]"  # Ergänzt die sichtbare Bezeichnung der methodischen Quelle.
           "(https://www.bdew.de/energie/standardlastprofile-strom/).")  # Verlinkt die Quelle beim BDEW.
