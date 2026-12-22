# Schulzeugs – Vokabeltrainer & Notenverwaltung

Eine kleine Web-App für die Schule, die lokal im Browser läuft. Sie kann zwei Dinge:

- **Vokabeltrainer:** Lernsets mit Karteikarten nach Fächern anlegen, durchsuchen und im Lernmodus durchgehen.
- **Notenverwaltung:** Schulaufgaben und Kurzarbeiten pro Fach eintragen und die Durchschnitte ausrechnen lassen.

![Startseite](docs/startseite.png)

## Funktionen

**Vokabeltrainer**
- Fächer anlegen und löschen, Lernsets nach einem oder mehreren Fächern filtern
- Lernsets mit beliebig vielen Karteikarten anlegen und bearbeiten (Reihenfolge per Drag & Drop)
- Suche über Lernset-Namen und Karteninhalte, mit Vorschlägen beim Tippen
- Lernmodus: Karte anklicken oder Leertaste zum Umdrehen, Pfeiltasten ← → zum Blättern

**Notenverwaltung**
- Noten von 1 bis 6 eintragen, optional mit Notiz
- Schulaufgaben zählen doppelt, Kurzarbeiten einfach
- Durchschnitt pro Fach und Gesamtnote (Durchschnitt aller Fachnoten), gerundet auf zwei Nachkommastellen

## Installation und Start

Voraussetzung: [Python](https://www.python.org/downloads/) 3.9 oder neuer.

```bash
# 1. Repository herunterladen
git clone https://github.com/Kathamesser/Schulzeugs.git
cd Schulzeugs

# 2. Virtuelle Umgebung anlegen und aktivieren (empfohlen)
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Flask installieren
pip install -r requirements.txt

# 4. App starten
python main.py
```

Danach im Browser **http://127.0.0.1:5000** öffnen. Beenden mit `Strg + C` im Terminal.

Beim ersten Start wird die Datenbank `vokabeltrainer.db` automatisch im Projektordner angelegt. Sie enthält alle deine Daten und wird nicht mit hochgeladen (steht in `.gitignore`). Wenn du sie sichern willst, kopiere einfach diese Datei.

## Handy-App (Android)

Die App gibt es auch als Android-App (APK). Sie läuft komplett auf dem Handy, ohne PC: In der App steckt ein kleines Python, das `main.py` startet, und ein eingebautes Browserfenster zeigt die Seiten an. Es ist also derselbe Code wie auf dem PC. (Internet braucht sie nur für die Schriftarten von Google Fonts, ohne Internet sieht die Schrift etwas anders aus.)

**APK bekommen:** Bei jedem Push baut GitHub die APK automatisch (Reiter **Actions**, Workflow „Android-APK bauen“) und testet sie in einem Android-Emulator. Die fertige Datei liegt danach unter **Releases**:
- **Neueste Handy-App** – gebaut aus `main`
- **Vorschau der Handy-App** – gebaut aus dem zuletzt hochgeladenen anderen Branch

**Installieren:**
1. Auf dem Handy bei GitHub anmelden, das Release öffnen und `Schulzeugs.apk` herunterladen.
2. Die Datei öffnen (z. B. über die Download-Benachrichtigung).
3. Android fragt beim ersten Mal, ob der Browser Apps installieren darf: **Einstellungen → Diese Quelle zulassen** antippen, zurück, **Installieren**.
4. Bei einer Warnung von Play Protect: **Trotzdem installieren**. Die kommt, weil die App nicht aus dem Play Store stammt.

**Updates:** Neue APK genauso herunterladen und öffnen. Sie installiert sich über die alte, Lernsets und Noten bleiben erhalten (sie liegen im privaten Speicher der App, nicht im Programmordner). Die Daten auf dem Handy sind getrennt von der `vokabeltrainer.db` auf dem PC.

**Daten vom PC übernehmen:**
1. Die Datei `vokabeltrainer.db` aus dem Projektordner aufs Handy kopieren, zum Beispiel per USB-Kabel in den Ordner **Download** oder über Google Drive. Nicht auf GitHub hochladen, denn das Repo ist öffentlich und in der Datei stehen deine Noten.
2. In der Handy-App auf der Startseite ganz unten auf **Daten übernehmen** tippen, die Datei auswählen und **Übernehmen** tippen.

Dabei kommt nur dazu, was auf dem Handy noch fehlt. Vorhandene Einträge werden nicht gelöscht oder überschrieben. Ein automatischer Abgleich ist das nicht: Was du später auf dem PC änderst, musst du wieder übernehmen. Hast du ein Lernset inzwischen geändert, steht es danach in beiden Fassungen da.

Der Android-Teil liegt im Ordner `android/`:

```
android/
├── app/build.gradle.kts              Bauplan: Python-Version, Pakete, welche Dateien in die App kommen
├── app/schulzeugs.keystore           fester Schlüssel zum Signieren (nötig, damit Updates klappen)
└── app/src/main/
    ├── AndroidManifest.xml           Name, Symbol und Rechte der App
    ├── java/de/schulzeugs/MainActivity.java   startet Python und zeigt die Seite an
    └── python/android_start.py       startet die Flask-App auf dem Handy
```

## Aufbau des Projekts

```
Schulzeugs/
├── main.py            Flask-App: alle Routen (URLs) und die Notenberechnung
├── database.py        alle Zugriffe auf die SQLite-Datenbank
├── requirements.txt   benötigte Python-Pakete
├── templates/         HTML-Seiten (Jinja-Templates)
│   ├── base.html        Grundgerüst für alle Seiten
│   ├── index.html       Startseite (Lernsets + Noten)
│   ├── set.html         ein Lernset ansehen
│   ├── lernset.html     Lernset anlegen/bearbeiten
│   ├── lernen.html      Lernmodus
│   ├── noten.html       Noten eines Fachs
│   └── *_dialog.html    Pop-ups (Fach anlegen, Note eintragen, Daten übernehmen)
└── static/            CSS, JavaScript und Bilder
    ├── style.css
    ├── lernen.js        Karten umdrehen und blättern
    ├── suche.js         Suchleiste mit Vorschlägen
    └── loeschen.js      gemeinsames Lösch-Fenster
```

Wie die Teile zusammenhängen, steht ausführlich in den Kommentaren am Anfang von `main.py` und `database.py`.

## Hinweis

Die App ist für den Einsatz auf dem eigenen Rechner gedacht. `debug=True` und der feste `secret_key` in `main.py` sind dafür in Ordnung, sollten aber geändert werden, falls die App jemals im Internet erreichbar sein soll.
