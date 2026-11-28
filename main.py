"""
=====================================================================
 VOKABELTRAINER – Hauptprogramm (Flask)
=====================================================================

 So hängt alles zusammen:

    Browser  ──Anfrage (URL)──▶  main.py (Route)  ──Funktionsaufruf──▶  database.py  ──SQL──▶  vokabeltrainer.db
    Browser  ◀──fertiges HTML──  templates/*.html ◀──Variablen────────  main.py      ◀──Daten──

 1. Der Browser ruft eine URL auf (z. B. "/set/3").
 2. Flask sucht die passende Route (@app.route) und führt die Funktion darunter aus.
 3. Die Funktion holt/speichert Daten über database.py.
 4. Danach entweder:
      - render_template("x.html", variable=wert)  → HTML-Seite mit diesen Variablen bauen und anzeigen
      - redirect(url_for("funktionsname"))        → Browser auf eine andere Seite weiterleiten

 Übersicht aller Routen:

    URL                          Methode     Funktion          Ergebnis
    ---------------------------------------------------------------------------------------
    /                            GET         index()           index.html (Startseite)
    /fach/neu                    POST        fach_neu()        → Weiterleitung zur Startseite
    /fach/<id>/loeschen          POST        fach_loeschen()   → Weiterleitung zur Startseite
    /set/neu                     GET/POST    set_neu()         set_formular.html  bzw. → Startseite
    /set/<id>                    GET         set_anzeigen()    set.html (ein Lernset ansehen)
    /set/<id>/bearbeiten         GET/POST    set_bearbeiten()  set_formular.html  bzw. → set.html
    /set/<id>/loeschen           POST        set_loeschen()    → Weiterleitung zur Startseite
    /set/<id>/lernen             GET         lernen()          lernen.html (Karten durchgehen)

 GET  = Seite anzeigen (z. B. Link anklicken)
 POST = Daten abschicken (z. B. Formular absenden, etwas löschen)

 Hinweis zu "set": Im Code heißen Lernsets kurz "set" (set_id, sets-Tabelle).
 Die Variable heißt "set_" mit Unterstrich, weil "set" in Python schon ein Befehl ist.
=====================================================================
"""

from flask import Flask, abort, flash, redirect, render_template, request, url_for

import database as db  # alle Datenbank-Funktionen, aufrufbar als db.funktionsname()

app = Flask(__name__)
app.secret_key = "vokabeltrainer-geheim"  # wird für flash-Nachrichten benötigt

# Beim Start: Tabellen anlegen, falls die Datenbank noch leer ist
db.init_db()


# =====================================================================
#  STARTSEITE
# =====================================================================

@app.route("/")
def index():
    """Startseite: Fächer-Leiste + alle Lernsets (optional nach Fächern gefiltert).

    EINGANG:  URL-Parameter ?fach=ID (beliebig oft), z. B. /?fach=1&fach=3
              → kommt von den Fach-Buttons auf der Startseite
    AUSGANG:  index.html mit den Variablen
              - sets          Liste der Lernsets (id, name, fach, fach_id, anzahl)
              - faecher       Liste von Dictionaries (siehe unten)
              - filter_aktiv  True, wenn mindestens ein Fach ausgewählt ist
    """
    # Welche Fächer sind gerade ausgewählt? → Liste von IDs, z. B. [1, 3]
    ausgewaehlt = request.args.getlist("fach", type=int)

    # Für jedes Fach ein Dictionary bauen, das das Template direkt benutzen kann.
    # "link" ist die URL, die beim Klick auf das Fach aufgerufen wird:
    #   - Fach ist ausgewählt     → Link OHNE dieses Fach (abwählen)
    #   - Fach ist nicht gewählt  → Link MIT diesem Fach (hinzufügen)
    faecher = []
    for f in db.alle_faecher():
        aktiv = f["id"] in ausgewaehlt
        if aktiv:
            neue_auswahl = [i for i in ausgewaehlt if i != f["id"]]
        else:
            neue_auswahl = ausgewaehlt + [f["id"]]
        faecher.append({
            "id": f["id"],
            "name": f["name"],
            "anzahl_sets": f["anzahl_sets"],      # für die Warnung beim Löschen
            "anzahl_karten": f["anzahl_karten"],  # für die Warnung beim Löschen
            "aktiv": aktiv,                       # Button hervorheben?
            "link": url_for("index", fach=neue_auswahl),
        })

    return render_template(
        "index.html",
        sets=db.alle_sets(ausgewaehlt),  # leere Liste = keine Einschränkung = alle Lernsets
        faecher=faecher,
        filter_aktiv=bool(ausgewaehlt),
    )


# =====================================================================
#  FÄCHER
# =====================================================================

@app.route("/fach/neu", methods=["POST"])
def fach_neu():
    """Legt ein neues Fach an.

    EINGANG:  Formularfeld "fach_name"
              → aus dem Pop-up "Neues Fach anlegen" in index.html
    AUSGANG:  Weiterleitung zur Startseite + Meldung (flash)
    """
    name = request.form.get("fach_name", "").strip()
    if not name:
        flash("Bitte gib einen Namen für das Fach ein.")
    elif any(f["name"].lower() == name.lower() for f in db.alle_faecher()):
        # Doppelte Fächer verhindern, Groß-/Kleinschreibung egal ("Mathe" = "mathe")
        flash(f"Das Fach „{name}“ gibt es schon.")
    else:
        db.fach_holen_oder_anlegen(name)
        flash(f"Fach „{name}“ wurde angelegt.")
    return redirect(url_for("index"))


@app.route("/fach/<int:fach_id>/loeschen", methods=["POST"])
def fach_loeschen(fach_id):
    """Löscht ein Fach – und damit automatisch alle seine Lernsets und Karteikarten.

    EINGANG:  fach_id aus der URL
              → vom Lösch-Fenster (loeschen.js), ausgelöst durch das × am Fach in index.html
    AUSGANG:  Weiterleitung zur Startseite + Meldung
    """
    db.fach_loeschen(fach_id)
    flash("Fach wurde gelöscht.")
    return redirect(url_for("index"))


# =====================================================================
#  LERNSETS – Hilfsfunktionen
# =====================================================================

def formular_auswerten():
    """Liest das Lernset-Formular (set_formular.html) aus und prüft es.
    Wird von set_neu() UND set_bearbeiten() benutzt, damit die Prüfung nur einmal existiert.

    EINGANG (Formularfelder aus set_formular.html):
        set_name      Name des Lernsets
        fach_id       ID eines Fachs ODER "neu"
        neues_fach    Name des neuen Fachs (nur wenn fach_id == "neu")
        vorderseite   kommt MEHRFACH vor (ein Feld pro Karte) → Liste
        rueckseite    kommt MEHRFACH vor (ein Feld pro Karte) → Liste

    RÜCKGABE: (eingaben, karten, fehler)
        eingaben  Dictionary mit allen Eingaben – wird bei Fehlern ans Formular
                  zurückgegeben, damit der User nichts neu tippen muss.
                  Ist alles ok, steht in eingaben["fach_id"] die echte Fach-ID (int).
        karten    Liste der vollständigen Karten: [(vorderseite, rueckseite), ...]
        fehler    Fehlermeldung als Text, oder None wenn alles passt
    """
    set_name = request.form.get("set_name", "").strip()
    fach_auswahl = request.form.get("fach_id", "")
    neues_fach = request.form.get("neues_fach", "").strip()

    # getlist() statt get(): liefert ALLE Felder mit diesem Namen als Liste.
    # Die n-te Vorderseite gehört zur n-ten Rückseite → mit zip() paarweise durchgehen.
    vorderseiten = request.form.getlist("vorderseite")
    rueckseiten = request.form.getlist("rueckseite")
    karten = []
    halb_ausgefuellt = False
    for v, r in zip(vorderseiten, rueckseiten):
        # Zeilenumbrüche vereinheitlichen (Browser schicken \r\n)
        v = v.replace("\r\n", "\n").strip()
        r = r.replace("\r\n", "\n").strip()
        if v and r:
            karten.append((v, r))        # vollständige Karte → übernehmen
        elif v or r:
            halb_ausgefuellt = True      # nur eine Seite ausgefüllt → Fehler
        # beide leer → Zeile wird einfach ignoriert

    # Erst alles prüfen, dann speichern – sonst entstünde z. B. ein Fach ohne Lernset
    fehler = None
    if not set_name:
        fehler = "Bitte gib einen Namen für das Lernset ein."
    elif fach_auswahl == "neu" and not neues_fach:
        fehler = "Bitte gib einen Namen für das neue Fach ein."
    elif fach_auswahl != "neu" and not fach_auswahl.isdigit():
        fehler = "Bitte wähle ein Fach aus."
    elif fach_auswahl != "neu" and int(fach_auswahl) not in [f["id"] for f in db.alle_faecher()]:
        # z. B. wenn das Fach in einem anderen Tab gelöscht wurde
        fehler = "Das gewählte Fach gibt es nicht mehr. Bitte wähle ein anderes."
    elif halb_ausgefuellt:
        fehler = "Bitte fülle bei jeder Karteikarte Vorder- und Rückseite aus."
    elif not karten:
        fehler = "Ein Lernset braucht mindestens eine Karteikarte."

    # Eingaben aufheben, damit bei einem Fehler nichts verloren geht
    eingaben = {
        "set_name": set_name,
        "fach_id": fach_auswahl,
        "neues_fach": neues_fach,
        "karten": list(zip(vorderseiten, rueckseiten)),
    }
    if not fehler:
        # Fach erst jetzt anlegen, wenn sicher ist, dass auch das Lernset gespeichert wird
        eingaben["fach_id"] = (db.fach_holen_oder_anlegen(neues_fach)
                               if fach_auswahl == "neu" else int(fach_auswahl))
    return eingaben, karten, fehler


def karten_text(anzahl):
    """Hilfsfunktion für Meldungen: 1 → "1 Karteikarte", 5 → "5 Karteikarten"."""
    return f"{anzahl} Karteikarte{'' if anzahl == 1 else 'n'}"


# =====================================================================
#  LERNSETS – Routen
# =====================================================================

@app.route("/set/neu", methods=["GET", "POST"])
def set_neu():
    """Neues Lernset anlegen.

    GET  (Klick auf "+ Lernset anlegen" in index.html):
         → leeres set_formular.html anzeigen (modus="neu")
    POST (Klick auf "Lernset erstellen" im Formular):
         → Formular prüfen (formular_auswerten)
           - Fehler: Formular erneut anzeigen, mit den bisherigen Eingaben
           - ok:     Lernset + Karten speichern, Weiterleitung zur Startseite

    Variablen an set_formular.html:
        modus     "neu"
        faecher   alle Fächer für die Auswahlliste
        eingaben  {} (leer) oder die Eingaben nach einem Fehler
    """
    if request.method == "GET":
        return render_template("set_formular.html", modus="neu", faecher=db.alle_faecher(), eingaben={})

    # --- ab hier: POST, also Formular wurde abgeschickt ---
    eingaben, karten, fehler = formular_auswerten()
    if fehler:
        flash(fehler)
        return render_template("set_formular.html", modus="neu", faecher=db.alle_faecher(), eingaben=eingaben)

    db.set_mit_karten_anlegen(eingaben["set_name"], eingaben["fach_id"], karten)
    flash(f"Lernset „{eingaben['set_name']}“ wurde mit {karten_text(len(karten))} angelegt.")
    return redirect(url_for("index"))


@app.route("/set/<int:set_id>/bearbeiten", methods=["GET", "POST"])
def set_bearbeiten(set_id):
    """Bestehendes Lernset bearbeiten (Name, Fach, Karten hinzufügen/ändern/löschen).

    GET  (Klick auf "✎ Bearbeiten" in set.html):
         → set_formular.html anzeigen, vorausgefüllt mit den gespeicherten Daten
    POST (Klick auf "Änderungen speichern"):
         → prüfen wie bei set_neu(), dann speichern und zurück zur Lernset-Seite

    Variablen an set_formular.html:
        modus     "bearbeiten"
        set       das Lernset (für Zurück-Pfeil und Abbrechen-Link)
        faecher   alle Fächer für die Auswahlliste
        eingaben  die gespeicherten Daten bzw. die Eingaben nach einem Fehler
    """
    set_ = db.set_holen(set_id)
    if set_ is None:
        abort(404)  # Lernset existiert nicht → Fehlerseite "Not Found"

    if request.method == "GET":
        # Gespeicherte Daten in dasselbe Format bringen, das auch formular_auswerten() liefert
        eingaben = {
            "set_name": set_["name"],
            "fach_id": str(set_["fach_id"]),  # als Text, weil das Template mit f.id|string vergleicht
            "karten": [(k["vorderseite"], k["rueckseite"]) for k in db.karten_von_set(set_id)],
        }
        return render_template("set_formular.html", modus="bearbeiten", set=set_,
                               faecher=db.alle_faecher(), eingaben=eingaben)

    # --- ab hier: POST ---
    eingaben, karten, fehler = formular_auswerten()
    if fehler:
        flash(fehler)
        return render_template("set_formular.html", modus="bearbeiten", set=set_,
                               faecher=db.alle_faecher(), eingaben=eingaben)

    db.set_aktualisieren(set_id, eingaben["set_name"], eingaben["fach_id"], karten)
    flash(f"Lernset „{eingaben['set_name']}“ wurde gespeichert ({karten_text(len(karten))}).")
    return redirect(url_for("set_anzeigen", set_id=set_id))


@app.route("/set/<int:set_id>")
def set_anzeigen(set_id):
    """Ein Lernset ansehen (Karten-Tabelle + Buttons Lernen/Bearbeiten/Löschen).

    EINGANG:  set_id aus der URL → Klick auf eine Kachel in index.html
    AUSGANG:  set.html mit den Variablen
              - set     das Lernset (id, name, fach_id, fach)
              - karten  Liste der Karteikarten (id, set_id, vorderseite, rueckseite)
    """
    set_ = db.set_holen(set_id)
    if set_ is None:
        abort(404)
    return render_template("set.html", set=set_, karten=db.karten_von_set(set_id))


@app.route("/set/<int:set_id>/loeschen", methods=["POST"])
def set_loeschen(set_id):
    """Löscht ein Lernset samt Karteikarten.

    EINGANG:  set_id aus der URL → vom Lösch-Fenster (loeschen.js), Button "Lernset löschen" in set.html
    AUSGANG:  Weiterleitung zur Startseite + Meldung
    """
    db.set_loeschen(set_id)
    flash("Lernset wurde gelöscht.")
    return redirect(url_for("index"))


@app.route("/set/<int:set_id>/lernen")
def lernen(set_id):
    """Lernmodus: Karten einzeln anzeigen und umdrehen.

    EINGANG:  set_id aus der URL → Button "▶ Lernen" in set.html
    AUSGANG:  lernen.html mit den Variablen
              - set     das Lernset
              - karten  Liste von Dictionaries → wird im Template mit |tojson an
                        JavaScript (static/lernen.js) übergeben. Das Umdrehen und
                        Blättern passiert komplett im Browser, ohne neue Anfrage.
    """
    set_ = db.set_holen(set_id)
    if set_ is None:
        abort(404)
    # dict(k): Datenbank-Zeilen in normale Dictionaries umwandeln, damit |tojson sie versteht
    karten = [dict(k) for k in db.karten_von_set(set_id)]
    if not karten:
        flash("Dieses Lernset hat noch keine Karteikarten.")
        return redirect(url_for("set_anzeigen", set_id=set_id))
    return render_template("lernen.html", set=set_, karten=karten)


# Nur wenn die Datei direkt gestartet wird (python main.py), nicht beim Import
if __name__ == "__main__":
    app.run(debug=True)  # debug=True: Server startet bei Code-Änderungen neu, zeigt Fehlerdetails
