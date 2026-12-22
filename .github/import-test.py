"""
=====================================================================
 import-test.py – testet "Daten übernehmen" im Emulator
=====================================================================
 Wird von emulator-test.sh aufgerufen, während die App läuft.

 Macht dasselbe wie ein Mensch am Handy: auf "Daten übernehmen" tippen,
 in der Dateiauswahl von Android die Datei wählen, "Übernehmen" tippen.
 So wird auch der Java-Teil (onShowFileChooser in MainActivity.java) geprüft.
=====================================================================
"""

import os
import re
import subprocess
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

ORDNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TEST_DB = os.path.abspath("vokabeltrainer.db")


def adb(*befehl):
    return subprocess.run(["adb", *befehl], capture_output=True, text=True).stdout


def elemente():
    """Alles, was gerade auf dem Bildschirm steht: Liste von (Text, x, y)."""
    adb("shell", "rm", "-f", "/sdcard/ansicht.xml")
    adb("shell", "uiautomator", "dump", "/sdcard/ansicht.xml")
    xml = adb("exec-out", "cat", "/sdcard/ansicht.xml")
    if not xml.strip():
        return []
    gefunden = []
    for e in ET.fromstring(xml).iter("node"):
        x1, y1, x2, y2 = map(int, re.findall(r"-?\d+", e.get("bounds")))
        if x2 > x1 and y2 > y1:
            for text in (e.get("text"), e.get("content-desc")):
                if text:
                    gefunden.append((text.strip(), (x1 + x2) // 2, (y1 + y2) // 2))
    return gefunden


def tippen(*texte, wischen=False):
    """Tippt auf das erste Element mit einem dieser Texte. Wartet, bis es erscheint."""
    sichtbar = []
    for _ in range(12):
        sichtbar = elemente()
        for text, x, y in sichtbar:
            if text in texte:
                print(f"tippe auf: {text}")
                adb("shell", "input", "tap", str(x), str(y))
                time.sleep(3)
                return
        if wischen:  # weiter nach unten scrollen
            adb("shell", "input", "swipe", "160", "450", "160", "200", "300")
        time.sleep(2)
    with open("bildschirmfoto-fehler.png", "wb") as bild:
        bild.write(subprocess.run(["adb", "exec-out", "screencap", "-p"], capture_output=True).stdout)
    sys.exit(f"FEHLER: {texte} nicht gefunden. Auf dem Bildschirm steht: {[t for t, _, _ in sichtbar]}")


# ---------- Test-Datenbank anlegen, so wie sie auf dem PC entsteht ----------
os.environ["VOKABELTRAINER_DB"] = TEST_DB
sys.path.insert(0, ORDNER)
import database as db  # noqa: E402  (geht erst, wenn der Pfad oben gesetzt ist)

db.init_db()
fach = db.fach_holen_oder_anlegen("Latein vom PC")
db.set_mit_karten_anlegen("Lektion 1", fach, [("amare", "lieben"), ("videre", "sehen")])
db.note_anlegen(fach, "schulaufgabe", 2)
adb("push", TEST_DB, "/sdcard/Download/vokabeltrainer.db")

# ---------- Import durchklicken ----------
tippen("Daten übernehmen", wischen=True)
tippen("Datei: No file chosen")  # so meldet der WebView das leere Datei-Feld
if not any(text == "vokabeltrainer.db" for text, _, _ in elemente()):
    # Die Auswahl zeigt zuerst "Zuletzt verwendet" → über das Menü in den Ordner Downloads
    tippen("Show roots")
    tippen("Downloads", "Download")
tippen("vokabeltrainer.db")
tippen("Übernehmen")

seite = urllib.request.urlopen("http://127.0.0.1:5123/").read().decode()
for erwartet in ("Latein vom PC", "Lektion 1", "2 Karten", "<strong>2,00</strong>", "Testfach"):
    if erwartet not in seite:
        sys.exit(f"FEHLER: „{erwartet}“ fehlt nach dem Import auf der Startseite.")
print("Import über die Dateiauswahl funktioniert, vorhandene Daten sind noch da.")
