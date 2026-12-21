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
    name     ◀──┐    └───── fach_id           └──────── set_id
                │           name                        vorderseite
                │                                       rueckseite
                │       noten
                │       ------------------
                │       id
                └────── fach_id
                        art     "schulaufgabe" (zählt doppelt) oder "kurzarbeit" (zählt einfach)
                        wert    die Note, 1 bis 6
                        notiz   freiwillige Notiz (leer = NULL)

    Ein Fach hat viele Lernsets und viele Noten, ein Lernset hat viele Karteikarten.

 ON DELETE CASCADE: Wird ein Fach gelöscht, löscht die Datenbank automatisch
 alle Lernsets und Noten dieses Fachs – und dadurch auch alle Karten dieser Lernsets.

 Rückgabewerte: Abfragen liefern sqlite3.Row-Objekte. Man kann darauf wie auf ein
 Dictionary zugreifen: zeile["name"] (in Python) bzw. zeile.name (im Template).
 Die Funktionen holen alle Zeilen mit fetchall()/fetchone() noch INNERHALB des with-Blocks,
 deshalb kann man sie auch nach dem Schließen der Verbindung weiter benutzen.
=====================================================================
"""

import os
import sqlite3
from contextlib import contextmanager

# Datenbankdatei liegt im selben Ordner wie dieses Skript.
# Ausnahme: Ist die Umgebungsvariable VOKABELTRAINER_DB gesetzt, wird dieser Pfad benutzt.
# Das macht die Handy-App (android/app/src/main/python/android_start.py), damit die
# Datenbank im privaten Speicher der App liegt und ein App-Update sie nicht löscht.
DB_PFAD = os.environ.get(
    "VOKABELTRAINER_DB",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "vokabeltrainer.db"),
)


@contextmanager
def verbindung():
    """Öffnet eine Verbindung zur Datenbank und schließt sie am Ende wieder.

    Benutzung immer mit "with verbindung() as con:". Am Ende des with-Blocks passiert automatisch:
      1. alles gut   → speichern (commit)
         Fehler      → alles rückgängig machen (rollback)
      2. in BEIDEN Fällen → Verbindung schließen (close)

    Warum so umständlich? "with sqlite3.connect(...) as con:" allein speichert zwar,
    schließt die Verbindung aber NICHT. Offene Verbindungen sammeln sich dann an,
    bis Python sie irgendwann aufräumt.

    @contextmanager macht aus dieser Funktion etwas, das man mit "with" benutzen kann:
    Alles vor "yield" läuft am Anfang des with-Blocks, alles danach am Ende.
    """
    con = sqlite3.connect(DB_PFAD)
    con.row_factory = sqlite3.Row             # Zeilen verhalten sich wie Dictionaries
    con.execute("PRAGMA foreign_keys = ON")   # nötig, damit ON DELETE CASCADE funktioniert
    try:
        with con:       # commit bei Erfolg, rollback bei Fehler
            yield con   # hier läuft der Code im with-Block der aufrufenden Funktion
    finally:
        con.close()     # "finally" läuft IMMER – auch wenn ein Fehler aufgetreten ist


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

            CREATE TABLE IF NOT EXISTS noten (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                fach_id INTEGER NOT NULL,
                art     TEXT    NOT NULL CHECK (art IN ('schulaufgabe', 'kurzarbeit')),
                wert    INTEGER NOT NULL CHECK (wert BETWEEN 1 AND 6),
                notiz   TEXT,
                FOREIGN KEY (fach_id) REFERENCES faecher(id) ON DELETE CASCADE
            );
        """)

        # Ältere Datenbanken haben die Spalte "notiz" noch nicht
        # (CREATE TABLE IF NOT EXISTS ändert eine bestehende Tabelle nicht) → nachträglich hinzufügen.
        spalten = [zeile["name"] for zeile in con.execute("PRAGMA table_info(noten)")]
        if "notiz" not in spalten:
            con.execute("ALTER TABLE noten ADD COLUMN notiz TEXT")


# =====================================================================
#  FÄCHER
# =====================================================================

def alle_faecher():
    """Alle Fächer, alphabetisch sortiert.

    Rückgabe pro Fach: id, name, anzahl_sets, anzahl_karten, anzahl_noten
    (die Anzahlen braucht die Warnung im Lösch-Fenster)

    Benutzt von: index(), set_neu(), set_bearbeiten(), fach_neu(), formular_auswerten()
    """
    with verbindung() as con:
        # LEFT JOIN: auch Fächer ohne Lernsets werden gelistet (dann mit Anzahl 0)
        return con.execute("""
            SELECT faecher.id, faecher.name,
                   COUNT(DISTINCT sets.id) AS anzahl_sets,
                   COUNT(karten.id)        AS anzahl_karten,
                   -- Unterabfrage statt JOIN, sonst würden sich die Zeilen mit den Karten vervielfachen
                   (SELECT COUNT(*) FROM noten WHERE noten.fach_id = faecher.id) AS anzahl_noten
            FROM faecher
            LEFT JOIN sets   ON sets.fach_id = faecher.id
            LEFT JOIN karten ON karten.set_id = sets.id
            GROUP BY faecher.id
            ORDER BY faecher.name
        """).fetchall()


def fach_holen(fach_id):
    """Ein einzelnes Fach (id, name) – oder None, wenn es die ID nicht gibt.

    Benutzt von: fach_noten(), note_neu()
    """
    with verbindung() as con:
        return con.execute("SELECT id, name FROM faecher WHERE id = ?", (fach_id,)).fetchone()


def fach_loeschen(fach_id):
    """Löscht das Fach. Seine Sets, deren Karten und seine Noten werden automatisch mitgelöscht (ON DELETE CASCADE).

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
        # COLLATE NOCASE: Groß-/Kleinschreibung egal → "latein" findet das vorhandene "Latein"
        zeile = con.execute("SELECT id FROM faecher WHERE name = ? COLLATE NOCASE", (name,)).fetchone()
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


def sets_suchen(begriff, maximal=8):
    """Sucht Lernsets, deren NAME oder deren KARTEIKARTEN (Vorder- oder Rückseite) den Begriff enthalten.

    Groß-/Kleinschreibung ist egal – auch bei Umlauten ("ä" findet "Ä").
    Dafür wird eine eigene Python-Funktion "enthaelt" in SQLite angemeldet, weil SQLites
    eingebautes LIKE nur bei A–Z die Groß-/Kleinschreibung ignoriert.

    Rückgabe pro Lernset: id, name, fach, name_passt (1/0),
        vorderseite, rueckseite   der ERSTEN passenden Karte (oder None, wenn keine Karte passt)
    Sortierung: zuerst Lernsets, deren Name passt, danach nach Fach und Name.
    Benutzt von: suche() in main.py
    """
    begriff = begriff.strip().casefold()
    with verbindung() as con:
        # enthaelt(text) → 1, wenn der Suchbegriff im Text vorkommt, sonst 0
        con.create_function("enthaelt", 1, lambda text: int(begriff in (text or "").casefold()))
        return con.execute("""
            SELECT s.id, s.name, s.fach, s.name_passt, karten.vorderseite, karten.rueckseite
            FROM (
                SELECT sets.id, sets.name, faecher.name AS fach,
                       enthaelt(sets.name) AS name_passt,
                       -- erste passende Karte dieses Lernsets (Unterabfrage, liefert max. 1 Zeile)
                       (SELECT id FROM karten
                        WHERE karten.set_id = sets.id
                          AND (enthaelt(vorderseite) OR enthaelt(rueckseite))
                        ORDER BY id LIMIT 1) AS karte_id
                FROM sets JOIN faecher ON faecher.id = sets.fach_id
            ) AS s
            LEFT JOIN karten ON karten.id = s.karte_id
            WHERE name_passt OR karte_id IS NOT NULL
            ORDER BY name_passt DESC, fach, name
            LIMIT ?
        """, (maximal,)).fetchall()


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


# =====================================================================
#  NOTEN
# =====================================================================

def alle_noten():
    """Alle Noten aller Fächer (für die Berechnung der Durchschnitte auf der Startseite).

    Rückgabe pro Note: id, fach_id, art, wert, notiz
    Benutzt von: index()
    """
    with verbindung() as con:
        return con.execute("SELECT * FROM noten ORDER BY id").fetchall()


def noten_von_fach(fach_id):
    """Alle Noten eines Fachs in der Reihenfolge, in der sie eingetragen wurden.

    Rückgabe pro Note: id, fach_id, art, wert, notiz
    Benutzt von: fach_noten()
    """
    with verbindung() as con:
        return con.execute(
            "SELECT * FROM noten WHERE fach_id = ? ORDER BY id", (fach_id,)
        ).fetchall()


def note_anlegen(fach_id, art, wert, notiz=None):
    """Trägt eine neue Note ein. art: "schulaufgabe" oder "kurzarbeit", wert: 1 bis 6.
    notiz: freiwilliger Text, None = keine Notiz.

    Benutzt von: note_neu()
    """
    with verbindung() as con:
        con.execute("INSERT INTO noten (fach_id, art, wert, notiz) VALUES (?, ?, ?, ?)",
                    (fach_id, art, wert, notiz))


def note_loeschen(note_id):
    """Löscht eine Note.

    Rückgabe: die Fach-ID der gelöschten Note (damit main.py zurück zur Fachseite leiten kann),
              oder None, wenn es die Note nicht gab
    Benutzt von: note_loeschen() in main.py
    """
    with verbindung() as con:
        zeile = con.execute("SELECT fach_id FROM noten WHERE id = ?", (note_id,)).fetchone()
        if zeile is None:
            return None
        con.execute("DELETE FROM noten WHERE id = ?", (note_id,))
        return zeile["fach_id"]
