"""
=====================================================================
 android_start.py – startet die Flask-App auf dem Handy
=====================================================================

 Wird von MainActivity.java aufgerufen (in einem eigenen Thread,
 weil serve_forever() nie zurückkehrt, solange die App läuft).

 Unterschied zum PC (python main.py):
   - Kein app.run(debug=True): Der Debug-Modus startet den Server bei
     Änderungen neu und das klappt in einer Android-App nicht.
     Stattdessen starten wir den Server direkt über werkzeug
     (das Paket, das Flask selbst zum Starten benutzt).
   - Die Datenbank kommt in den privaten Speicher der App
     (os.environ["HOME"]). Der Ordner mit dem Python-Code wird nämlich
     bei jedem App-Update ersetzt – die Noten und Lernsets wären sonst weg.
=====================================================================
"""

import os


def starten(port):
    # WICHTIG: zuerst den Pfad setzen, dann erst main importieren –
    # database.py liest die Variable beim Importieren.
    os.environ["VOKABELTRAINER_DB"] = os.path.join(os.environ["HOME"], "vokabeltrainer.db")

    import main  # führt main.py aus: Flask-App anlegen, Tabellen anlegen
    from werkzeug.serving import make_server

    # 127.0.0.1 = nur von diesem Handy aus erreichbar, nicht aus dem WLAN
    server = make_server("127.0.0.1", port, main.app, threaded=True)
    server.serve_forever()
