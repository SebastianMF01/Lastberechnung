"""CSV-Ausgabe für berechnete Lastprofile."""  # Beschreibt die Aufgabe des Exportmoduls.


# 1. Die Dezimalwerte behalten auch bei Null ihre sechs Nachkommastellen.
def csv_erstellen(profil):  # Definiert den CSV-Export für eine berechnete Profiltabelle.
    ausgabe = profil.assign(Verbrauch_kWh=profil["Verbrauch_kWh"].map("{:.6f}".format))  # Formatiert jede Energiemenge mit sechs Nachkommastellen in einer Tabellenkopie.
    return ausgabe.to_csv(index=False, sep=";", date_format="%Y-%m-%d %H:%M",  # Schreibt CSV ohne Index, mit Semikolon und minutengenauem Zeitstempel.
                          lineterminator="\n").encode("utf-8")  # Verwendet einen einheitlichen Zeilenumbruch und liefert UTF-8-Bytes für den Download.
