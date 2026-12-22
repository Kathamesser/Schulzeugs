#!/usr/bin/env bash
# =====================================================================
#  Test für die Handy-App im Emulator (wird von android-apk.yml aufgerufen)
#  1. APK installieren und starten
#  2. warten, bis der Flask-Server in der App antwortet
#  3. Startseite abrufen, Fach speichern, App neu starten
#  4. Daten aus einer vokabeltrainer.db übernehmen (import-test.py)
#  5. Bildschirmfoto machen
# =====================================================================
set -euo pipefail

adb install -r Schulzeugs.apk
adb shell am start -n de.schulzeugs.vokabeltrainer/de.schulzeugs.MainActivity

# Port 5123 vom Emulator auf diesen Rechner "durchreichen", damit curl ihn erreicht
adb forward tcp:5123 tcp:5123

for i in $(seq 1 60); do
    if curl -sf http://127.0.0.1:5123/ -o startseite.html; then
        echo "Server antwortet nach etwa $((i * 2)) Sekunden."
        break
    fi
    sleep 2
done

if [ ! -s startseite.html ]; then
    echo "FEHLER: Die App hat den Server nicht gestartet. Log:"
    adb logcat -d | grep -iE "schulzeugs|python|chaquopy|AndroidRuntime" | tail -80
    exit 1
fi

grep -q "<title>Vokabeltrainer</title>" startseite.html
echo "Startseite lädt."

# Datenbank-Test: ein Fach anlegen (wie das Pop-up "Neues Fach") und prüfen, ob es danach da ist
curl -sf -X POST --data-urlencode "fach_name=Testfach" http://127.0.0.1:5123/fach/neu -o /dev/null
curl -sf http://127.0.0.1:5123/ | grep -q "Testfach"
echo "Speichern in der Datenbank funktioniert."

# Die App neu laden, damit das Bildschirmfoto das Fach zeigt
adb shell am force-stop de.schulzeugs.vokabeltrainer
adb shell am start -n de.schulzeugs.vokabeltrainer/de.schulzeugs.MainActivity
sleep 15
adb forward tcp:5123 tcp:5123
curl -sf http://127.0.0.1:5123/ | grep -q "Testfach"
echo "Fach ist nach dem Neustart der App noch da."

sleep 5   # dem WebView Zeit zum Zeichnen geben

# "Daten übernehmen" wie ein Mensch durchklicken
python3 .github/import-test.py
sleep 2
adb exec-out screencap -p > bildschirmfoto.png
adb logcat -d | grep -iE "schulzeugs|python" | tail -30 || true
