"""
=====================================================================
 VOKABELTRAINER – Datenbank (SQLite)
=====================================================================

 Alle Zugriffe auf die Datenbank stehen hier. main.py ruft diese
 Funktionen auf (als db.funktionsname) und bekommt Daten zurück.

 Aufbau der Datenbank (3 Tabellen, hängen hintereinander):

    faecher                 sets (= Lernsets)           karten (= Karteikarten)
    ----------              ------------------          -----------------------
    id    ◀──────────┐      id    ◀───────────┐         id
    name             └───── fach_id           └──────── set_id
                            name                        vorderseite
                                                        rueckseite

    Ein Fach hat viele Lernsets, ein Lernset hat viele Karteikarten.

 ON DELETE CASCADE: Wird ein Fach gelöscht, löscht die Datenbank automatisch
 alle Lernsets dieses Fachs – und dadurch auch alle Karten dieser Lernsets.

 Rückgabewerte: Abfragen liefern sqlite3.Row-Objekte. Man kann darauf wie auf ein
 Dictionary zugreifen: zeile["name"] (in Python) bzw. zeile.name (im Template).
=====================================================================
"""

import os
import sqlite3

# Datenbankdatei liegt im selben Ordner wie dieses Skript
DB_PFAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vokabeltrainer.db")


def verbindung():
    """Öffnet eine Verbindung zur Datenbank.

    Benutzung immer mit "with verbindung() as con:" – dann wird am Ende des
    with-Blocks automatisch gespeichert (commit), bei einem Fehler alles
    rückgängig gemacht (rollback).
    """
    con = sqlite3.connect(DB_PFAD)
    con.row_factory = sqlite3.Row             # Zeilen verhalten sich wie Dictionaries
    con.execute("PRAGMA foreign_keys = ON")   # nötig, damit ON DELETE CASCADE funktioniert
    return con


def init_db():
    """Legt die Tabellen an, falls sie noch nicht existieren.
    Wird einmal beim Start von main.py aufgerufen."""
    with verbindung() as con:
        con.executescript("""
            CREATE TABLE IF NOT EXISTS faecher (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS sets (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                name    TEXT NOT NULL,
                fach_id INTEGER NOT NULL,
                FOREIGN KEY (fach_id) REFERENCES faecher(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS karten (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                set_id      INTEGER NOT NULL,
                vorderseite TEXT NOT NULL,
                rueckseite  TEXT NOT NULL,
                FOREIGN KEY (set_id) REFERENCES sets(id) ON DELETE CASCADE
            );
        """)


# =====================================================================
#  FÄCHER
# =====================================================================

def alle_faecher():
    """Alle Fächer, alphabetisch sortiert.

    Rückgabe pro Fach: id, name, anzahl_sets, anzahl_karten
    (die Anzahlen braucht die Warnung im Lösch-Fenster)

    Benutzt von: index(), set_neu(), set_bearbeiten(), fach_neu(), formular_auswerten()
    """
    with verbindung() as con:
        # LEFT JOIN: auch Fächer ohne Lernsets werden gelistet (dann mit Anzahl 0)
        return con.execute("""
            SELECT faecher.id, faecher.name,
                   COUNT(DISTINCT sets.id) AS anzahl_sets,
                   COUNT(karten.id)        AS anzahl_karten
            FROM faecher
            LEFT JOIN sets   ON sets.fach_id = faecher.id
            LEFT JOIN karten ON karten.set_id = sets.id
            GROUP BY faecher.id
            ORDER BY faecher.name
        """).fetchall()


def fach_loeschen(fach_id):
    """Löscht das Fach. Seine Sets und deren Karten werden automatisch mitgelöscht (ON DELETE CASCADE).

    Benutzt von: fach_loeschen() in main.py
    """
    with verbindung() as con:
        con.execute("DELETE FROM faecher WHERE id = ?", (fach_id,))


def fach_holen_oder_anlegen(name):
    """Gibt die ID des Fachs mit diesem Namen zurück. Existiert es noch nicht, wird es angelegt.

    Rückgabe: die Fach-ID (int)
    Benutzt von: fach_neu(), formular_auswerten() (wenn "+ Neues Fach anlegen" gewählt wurde)
    """
    name = name.strip()
    with verbindung() as con:
        zeile = con.execute("SELECT id FROM faecher WHERE name = ?", (name,)).fetchone()
        if zeile:
            return zeile["id"]
        cur = con.execute("INSERT INTO faecher (name) VALUES (?)", (name,))
        return cur.lastrowid  # ID des gerade eingefügten Datensatzes


# =====================================================================
#  LERNSETS (Tabelle "sets")
# =====================================================================

def alle_sets(fach_ids=None):
    """Alle Lernsets, optional nur die der angegebenen Fächer.

    fach_ids: Liste von Fach-IDs, z. B. [1, 3]. Leer oder None = alle Lernsets.
    Rückgabe pro Lernset: id, name, fach (Name des Fachs), fach_id, anzahl (Karten)

    Benutzt von: index()
    """
    sql = """
        SELECT sets.id, sets.name, faecher.name AS fach, faecher.id AS fach_id,
               COUNT(karten.id) AS anzahl
        FROM sets
        JOIN faecher ON faecher.id = sets.fach_id
        LEFT JOIN karten ON karten.set_id = sets.id
    """
    parameter = ()
    if fach_ids:
        # Für jede ID ein Fragezeichen: [1, 3] → "IN (?, ?)".
        # Die Werte selbst werden sicher über "parameter" eingesetzt (Schutz vor SQL-Injection).
        platzhalter = ", ".join("?" for _ in fach_ids)
        sql += f" WHERE sets.fach_id IN ({platzhalter})"
        parameter = tuple(fach_ids)
    sql += " GROUP BY sets.id ORDER BY faecher.name, sets.name"
    with verbindung() as con:
        return con.execute(sql, parameter).fetchall()


def set_holen(set_id):
    """Ein einzelnes Lernset mit dem Namen seines Fachs.

    Rückgabe: Zeile mit id, name, fach_id, fach – oder None, wenn es die ID nicht gibt
    Benutzt von: set_anzeigen(), set_bearbeiten(), lernen()
    """
    with verbindung() as con:
        return con.execute("""
            SELECT sets.id, sets.name, sets.fach_id, faecher.name AS fach
            FROM sets JOIN faecher ON faecher.id = sets.fach_id
            WHERE sets.id = ?
        """, (set_id,)).fetchone()


def set_mit_karten_anlegen(name, fach_id, karten):
    """Legt ein Lernset samt Karteikarten in EINER Transaktion an.

    karten: Liste von (vorderseite, rueckseite), mindestens ein Eintrag.
    Geht etwas schief, wird nichts gespeichert (weder Lernset noch Karten).
    Rückgabe: die ID des neuen Lernsets
    Benutzt von: set_neu()
    """
    if not karten:
        raise ValueError("Ein Lernset braucht mindestens eine Karteikarte.")
    with verbindung() as con:
        cur = con.execute("INSERT INTO sets (name, fach_id) VALUES (?, ?)", (name.strip(), fach_id))
        set_id = cur.lastrowid
        # executemany: dieselbe Anweisung für jede Karte in der Liste ausführen
        con.executemany(
            "INSERT INTO karten (set_id, vorderseite, rueckseite) VALUES (?, ?, ?)",
            [(set_id, v.strip(), r.strip()) for v, r in karten],
        )
        return set_id


def set_aktualisieren(set_id, name, fach_id, karten):
    """Speichert Name, Fach und Karteikarten eines Lernsets in EINER Transaktion.

    Die alten Karten werden komplett gelöscht und durch die neue Liste ersetzt.
    So muss man nicht einzeln herausfinden, welche Karte geändert/gelöscht/neu ist.
    Benutzt von: set_bearbeiten()
    """
    if not karten:
        raise ValueError("Ein Lernset braucht mindestens eine Karteikarte.")
    with verbindung() as con:
        con.execute("UPDATE sets SET name = ?, fach_id = ? WHERE id = ?", (name.strip(), fach_id, set_id))
        con.execute("DELETE FROM karten WHERE set_id = ?", (set_id,))
        con.executemany(
            "INSERT INTO karten (set_id, vorderseite, rueckseite) VALUES (?, ?, ?)",
            [(set_id, v.strip(), r.strip()) for v, r in karten],
        )


def set_loeschen(set_id):
    """Löscht ein Lernset. Seine Karten werden automatisch mitgelöscht (ON DELETE CASCADE).

    Benutzt von: set_loeschen() in main.py
    """
    with verbindung() as con:
        con.execute("DELETE FROM sets WHERE id = ?", (set_id,))


# =====================================================================
#  KARTEIKARTEN
# =====================================================================

def karten_von_set(set_id):
    """Alle Karteikarten eines Lernsets in der Reihenfolge, in der sie angelegt wurden.

    Rückgabe pro Karte: id, set_id, vorderseite, rueckseite
    Benutzt von: set_anzeigen(), set_bearbeiten(), lernen()
    """
    with verbindung() as con:
        return con.execute(
            "SELECT * FROM karten WHERE set_id = ? ORDER BY id", (set_id,)
        ).fetchall()
