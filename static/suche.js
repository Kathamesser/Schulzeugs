// =====================================================================
//  suche.js – Suchleiste mit Vorschlägen auf der Startseite
// =====================================================================
//  Eingebunden in: templates/index.html
//
//  Ablauf:
//    1. User tippt ins Suchfeld (#suche_feld)
//    2. Kurz warten (bis er aufhört zu tippen), dann im Hintergrund
//       /suche?q=Begriff abrufen → suche() in main.py → liefert JSON
//    3. Vorschläge in der Liste #suche_vorschlaege anzeigen
//    4. Klick auf einen Vorschlag (oder Pfeiltasten + Enter) → Lernset öffnen
//
//  Die Seite wird dabei NICHT neu geladen.
// =====================================================================

const sucheFeld = document.getElementById("suche_feld");
const vorschlagListe = document.getElementById("suche_vorschlaege");

let warteTimer = null;   // für die kurze Pause nach dem Tippen
let markiert = -1;       // welcher Vorschlag per Pfeiltaste ausgewählt ist (-1 = keiner)

// ---------------------------------------------------------------------
//  Hilfsfunktionen
// ---------------------------------------------------------------------

// Text kürzen und Zeilenumbrüche durch Leerzeichen ersetzen (für die Kartenvorschau)
function kuerzen(text, laenge = 50) {
    text = text.replace(/\s+/g, " ").trim();
    return text.length > laenge ? text.slice(0, laenge).trim() + "…" : text;
}

// Text in ein Element schreiben und den Suchbegriff darin mit <mark> hervorheben.
// Wichtig: Alles wird mit textContent / createTextNode eingefügt, NIE als HTML.
// So kann ein Karteninhalt wie "<b>" die Seite nicht kaputt machen.
function mitMarkierung(element, text, begriff) {
    const stelle = text.toLowerCase().indexOf(begriff.toLowerCase());
    if (stelle === -1) {
        element.append(text);
        return;
    }
    const mark = document.createElement("mark");
    mark.textContent = text.slice(stelle, stelle + begriff.length);
    element.append(text.slice(0, stelle), mark, text.slice(stelle + begriff.length));
}

// Den Ausschnitt einer langen Karte so wählen, dass der Treffer sichtbar ist
function ausschnitt(text, begriff) {
    text = text.replace(/\s+/g, " ").trim();
    const stelle = text.toLowerCase().indexOf(begriff.toLowerCase());
    if (stelle > 25) text = "…" + text.slice(stelle - 15);
    return kuerzen(text);
}

function listeSchliessen() {
    vorschlagListe.hidden = true;
    markiert = -1;
}

// ---------------------------------------------------------------------
//  Vorschläge anzeigen
// ---------------------------------------------------------------------
function anzeigen(vorschlaege, begriff) {
    vorschlagListe.replaceChildren();  // alte Vorschläge entfernen
    markiert = -1;

    if (vorschlaege.length === 0) {
        const li = document.createElement("li");
        li.className = "leer";
        li.textContent = "Kein Lernset gefunden.";
        vorschlagListe.append(li);
    }

    for (const v of vorschlaege) {
        // Aufbau eines Vorschlags:
        //   <li><a href="/set/3">
        //         <span class="kopf"><span class="fach">Englisch</span><strong>Unit 1</strong></span>
        //         <span class="karte">house – Haus</span>      ← nur wenn eine Karte passt
        //   </a></li>
        const link = document.createElement("a");
        link.href = v.url;

        const kopf = document.createElement("span");
        kopf.className = "kopf";
        const fach = document.createElement("span");
        fach.className = "fach";
        fach.textContent = v.fach;
        const name = document.createElement("strong");
        mitMarkierung(name, v.name, begriff);
        kopf.append(fach, name);
        link.append(kopf);

        if (v.karte) {
            const karte = document.createElement("span");
            karte.className = "karte";
            mitMarkierung(karte, ausschnitt(v.karte.vorderseite, begriff), begriff);
            karte.append(" – ");
            mitMarkierung(karte, ausschnitt(v.karte.rueckseite, begriff), begriff);
            link.append(karte);
        }

        const li = document.createElement("li");
        li.append(link);
        vorschlagListe.append(li);
    }
    vorschlagListe.hidden = false;
}

// ---------------------------------------------------------------------
//  Beim Tippen: kurz warten, dann Vorschläge vom Server holen
// ---------------------------------------------------------------------
sucheFeld.addEventListener("input", () => {
    clearTimeout(warteTimer);
    const begriff = sucheFeld.value.trim();
    if (!begriff) {
        listeSchliessen();
        return;
    }
    // 200 ms warten: Tippt der User weiter, wird der Timer neu gestartet.
    // So wird nicht bei JEDEM Buchstaben eine Anfrage geschickt.
    warteTimer = setTimeout(async () => {
        const url = sucheFeld.dataset.url + "?q=" + encodeURIComponent(begriff);
        const antwort = await fetch(url);
        const vorschlaege = await antwort.json();
        // Hat der User inzwischen etwas anderes eingegeben? Dann diese Antwort verwerfen.
        if (sucheFeld.value.trim() === begriff) anzeigen(vorschlaege, begriff);
    }, 200);
});

// ---------------------------------------------------------------------
//  Tastatur: ↓ ↑ zum Auswählen, Enter zum Öffnen, Esc zum Schließen
// ---------------------------------------------------------------------
sucheFeld.addEventListener("keydown", (e) => {
    const links = [...vorschlagListe.querySelectorAll("a")];
    if (e.key === "Escape") {
        listeSchliessen();
        return;
    }
    if (vorschlagListe.hidden || links.length === 0) return;

    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();  // Cursor im Textfeld nicht verschieben
        markiert += e.key === "ArrowDown" ? 1 : -1;
        markiert = (markiert + links.length) % links.length;  // am Ende wieder oben anfangen
        links.forEach((a, i) => a.classList.toggle("markiert", i === markiert));
        links[markiert].scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter") {
        e.preventDefault();
        // Enter ohne Auswahl öffnet den ersten Vorschlag
        window.location.href = links[Math.max(markiert, 0)].href;
    }
});

// Klick irgendwo außerhalb der Suche schließt die Liste
document.addEventListener("click", (e) => {
    if (!e.target.closest(".suche")) listeSchliessen();
});

// Wieder ins Feld klicken: vorhandene Vorschläge erneut zeigen
sucheFeld.addEventListener("focus", () => {
    if (sucheFeld.value.trim() && vorschlagListe.children.length) vorschlagListe.hidden = false;
});
