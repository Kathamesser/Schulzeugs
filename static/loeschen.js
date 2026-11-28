// =====================================================================
//  loeschen.js – Gemeinsames Lösch-Fenster für Fächer, Lernsets und Karteikarten
// =====================================================================
//  Eingebunden in: templates/base.html (also auf JEDER Seite verfügbar)
//  Das Fenster selbst (<dialog id="loeschen_dialog">) steht ebenfalls in base.html.
//
//  Zwei Arten der Benutzung:
//
//  1) Per HTML – etwas auf dem SERVER löschen
//     Ein Button bekommt diese Attribute:
//         data-loeschen="URL"       wohin gesendet wird, z. B. /fach/3/loeschen
//         data-titel="Text"         Überschrift im Fenster
//         data-warnung="Text"       (optional) roter Warnkasten
//     Klick auf "Löschen" → Formular wird per POST an die URL geschickt
//     → main.py (z. B. fach_loeschen()) löscht und leitet weiter.
//     Benutzt in: index.html (× am Fach), set.html ("Lernset löschen")
//
//  2) Per JavaScript – nur NACHFRAGEN, nichts senden
//         loeschenBestaetigen(titel, warnung, beiJa)
//     Klick auf "Löschen" → die Funktion beiJa() wird ausgeführt.
//     Benutzt in: set_formular.html (✕ an einer Karteikarte)
// =====================================================================

// Elemente aus base.html
const loeschenDialog = document.getElementById("loeschen_dialog");
const loeschenForm = document.getElementById("loeschen_form");
const loeschenTitel = document.getElementById("loeschen_titel");
const loeschenWarnung = document.getElementById("loeschen_warnung");

// Merkt sich bei Art 2) die Funktion, die nach "Löschen" ausgeführt werden soll.
// null = Art 1), also Formular normal an den Server schicken.
let loeschenCallback = null;

// Fenster mit Titel und (optionaler) Warnung öffnen
function loeschenFensterOeffnen(titel, warnung) {
    loeschenTitel.textContent = titel || "Wirklich löschen?";
    loeschenWarnung.textContent = warnung || "";
    loeschenWarnung.hidden = !warnung;  // Warnkasten nur zeigen, wenn es eine Warnung gibt
    loeschenDialog.showModal();
}

// Art 2): von anderen Scripts aufrufbar
function loeschenBestaetigen(titel, warnung, beiJa) {
    loeschenCallback = beiJa;
    loeschenFensterOeffnen(titel, warnung);
}

// Art 1): alle Buttons mit data-loeschen auf der Seite verbinden
document.querySelectorAll("[data-loeschen]").forEach((button) => {
    button.addEventListener("click", () => {
        loeschenCallback = null;
        loeschenForm.action = button.dataset.loeschen;  // Ziel-URL des Formulars setzen
        loeschenFensterOeffnen(button.dataset.titel, button.dataset.warnung);
    });
});

// Klick auf "Löschen" (Formular wird abgeschickt)
loeschenForm.addEventListener("submit", (e) => {
    if (loeschenCallback) {
        // Art 2): nur bestätigen, nichts an den Server schicken
        e.preventDefault();
        loeschenCallback();
        loeschenCallback = null;
        loeschenDialog.close();
    }
    // Art 1): nichts tun → Browser schickt das Formular normal per POST ab
});

// Schließen ohne Löschen: "Abbrechen" oder Klick auf den abgedunkelten Hintergrund
document.getElementById("loeschen_abbrechen").addEventListener("click", () => loeschenDialog.close());
loeschenDialog.addEventListener("click", (e) => { if (e.target === loeschenDialog) loeschenDialog.close(); });
