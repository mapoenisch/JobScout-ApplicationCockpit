(function importStudie(faelle) {
  // Der Studienserver hängt diesen Code nur an seine temporäre Kopie von app.js an.
  const box = document.createElement("section");
  box.className = "card";
  box.setAttribute("aria-label", "Importstudie");
  box.style.cssText = "position:fixed;inset:auto 16px 16px auto;width:min(460px,90vw);max-height:88vh;overflow:auto;z-index:100;padding:18px";
  document.body.append(box);
  let index = 0, start = 0, korrekturen = new Set(), hilfe = false;
  const protokoll = [];

  function knopf(text, fn) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "btn";
    b.textContent = text;
    b.onclick = fn;
    box.append(b, " ");
    return b;
  }

  function anzeigen(text) {
    const p = document.createElement("p");
    p.textContent = text;
    p.style.cssText = "white-space:pre-line;overflow-wrap:anywhere;user-select:text";
    box.replaceChildren(p);
    return p;
  }

  function bereit() {
    start = 0;
    hilfe = false;
    korrekturen = new Set();
    if (index >= faelle.length) {
      anzeigen("Durchlauf beendet. Zeiten in Sekunden. Das Protokoll vor dem Schließen übernehmen.");
      const ausgabe = document.createElement("textarea");
      ausgabe.setAttribute("aria-label", "Anonymes Protokoll");
      ausgabe.rows = 7;
      ausgabe.readOnly = true;
      ausgabe.value = JSON.stringify(protokoll);
      box.append(ausgabe);
      ausgabe.focus();
      return;
    }
    const f = faelle[index];
    anzeigen(`Aufgabe ${index + 1} von 6 · ${f.art} · Weg ${f.weg}\nÜbernimm Titel, Firma, Ort (sofern angegeben), Link und Aufgaben. Prüfe alles vor dem Speichern.`);
    knopf("Anzeige öffnen", () => {
      const anzeige = anzeigen(f.text);
      start = performance.now();
      if (f.weg === "A") {
        knopf("Text markieren", () => {
          const bereich = document.createRange();
          bereich.selectNodeContents(anzeige);
          window.getSelection().removeAllRanges();
          window.getSelection().addRange(bereich);
        });
        box.append("Kopiere den Text in „Text einfügen“. ");
      } else {
        knopf("In JobScout prüfen", () => {
          if ($("#dialog").open) return;
          stellenImportDialog("text");
          const textPayload = {text:f.text, titel:f.titel, firma:f.firma, ort:f.ort, link:f.link};
          stellenImportVorbereiten({ textPayload }, $("#dialog"));
        });
      }
      knopf("Hilfe genutzt", e => { hilfe = true; e.currentTarget.disabled = true; });
      knopf("Aufgabe abbrechen", () => ende("abbruch"));
    }).focus();
  }

  function ende(status) {
    const {weg, fall} = faelle[index++];
    protokoll.push({weg, fall, status, sekunden:Math.max(.001, Math.round(performance.now()-start)/1000),
      korrekturen:korrekturen.size, hilfe});
    bereit();
  }

  document.addEventListener("input", e => {
    if (start && e.target.dataset.siFeld) korrekturen.add(e.target.dataset.siFeld);
  });

  // Erst bei bestätigtem Speichern zählen. Den normalen Dialog, die Prüfung und die Dublettenlogik beibehalten.
  const originalFetch = window.fetch;
  window.fetch = async (...args) => {
    const fallIndex = index;
    const antwort = await originalFetch(...args);
    if (start && index === fallIndex && antwort.ok && args[0] === "/api/stellen/import/speichern") {
      const r = await antwort.clone().json();
      if (r.gespeichert && index === fallIndex && start) {
        const f = faelle[index];
        const e = JSON.parse(args[1].body).eintraege.find(x => x.uebernehmen);
        const korrekt = r.gespeichert === 1 && e && ["titel", "firma", "ort", "link"].every(k => (e[k] || "").trim() === f[k])
          && e.text.includes(f.kern);
        ende(korrekt ? "korrekt" : "fehler");
      }
    }
    return antwort;
  };
  bereit();
})
