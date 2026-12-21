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
│   └── *_dialog.html    Pop-ups (Fach anlegen, Note eintragen)
└── static/            CSS, JavaScript und Bilder
    ├── style.css
    ├── lernen.js        Karten umdrehen und blättern
    ├── suche.js         Suchleiste mit Vorschlägen
    └── loeschen.js      gemeinsames Lösch-Fenster
```

Wie die Teile zusammenhängen, steht ausführlich in den Kommentaren am Anfang von `main.py` und `database.py`.

## Hinweis

Die App ist für den Einsatz auf dem eigenen Rechner gedacht. `debug=True` und der feste `secret_key` in `main.py` sind dafür in Ordnung, sollten aber geändert werden, falls die App jemals im Internet erreichbar sein soll.
