// =====================================================================
//  lernen.js – Lernmodus
// =====================================================================
//  Eingebunden in: templates/lernen.html
//
//  Bekommt die Karten über die Variable KARTEN, die lernen.html vorher setzt:
//      KARTEN = [{id, set_id, vorderseite, rueckseite}, ...]
//  (kommt ursprünglich aus lernen() in main.py → db.karten_von_set())
//
//  Bedienung:
//      Klick auf Karte / Leertaste   → umdrehen
//      Buttons / Pfeiltasten ← →     → vorherige / nächste Karte
//  Nach der letzten Karte geht es wieder mit der ersten weiter.
// =====================================================================

const karten = KARTEN;
let index = 0;  // Nummer der aktuell angezeigten Karte (0 = erste)

// Elemente aus lernen.html
const karte = document.getElementById("karte");
const vorne = document.getElementById("vorne");
const hinten = document.getElementById("hinten");
const fortschritt = document.getElementById("fortschritt");

// Zeigt die Karte mit der Nummer "index" an (immer mit der Vorderseite nach oben)
function anzeigen() {
    karte.classList.remove("umgedreht");
    vorne.textContent = karten[index].vorderseite;
    hinten.textContent = karten[index].rueckseite;
    // Lange Texte (Definitionen, Zusammenhänge) kleiner und linksbündig anzeigen
    // → CSS-Klasse "lang" in style.css
    for (const seite of [vorne, hinten]) {
        seite.classList.toggle("lang", seite.textContent.length > 60 || seite.textContent.includes("\n"));
    }
    fortschritt.textContent = `Karte ${index + 1} von ${karten.length}`;
}

function weiter() {
    index = (index + 1) % karten.length;  // % = nach der letzten wieder bei 0 anfangen
    anzeigen();
}

function zurueck() {
    index = (index - 1 + karten.length) % karten.length;  // vor der ersten → zur letzten
    anzeigen();
}

// Umdrehen: Klasse "umgedreht" an/aus → CSS dreht die Karte um 180° (siehe style.css)
karte.addEventListener("click", () => karte.classList.toggle("umgedreht"));
document.getElementById("weiter").addEventListener("click", weiter);
document.getElementById("zurueck").addEventListener("click", zurueck);

// Tastatur-Steuerung
document.addEventListener("keydown", (e) => {
    if (e.key === "ArrowRight") weiter();
    if (e.key === "ArrowLeft") zurueck();
    if (e.key === " ") { e.preventDefault(); karte.classList.toggle("umgedreht"); }  // preventDefault: Seite nicht scrollen
});

// Beim Laden der Seite die erste Karte anzeigen
anzeigen();
