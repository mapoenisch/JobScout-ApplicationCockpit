/* Persönliche Scoring-Präferenzen im bestehenden Einstellungsbereich. */
"use strict";

const PRAE_GRUPPEN = [
  ["titel", "Welche Rollen suchst du?", "Jobtitel hinzufügen", []],
  ["taetigkeiten", "Welche Tätigkeiten magst du?", "Tätigkeit hinzufügen", []],
  ["branche", "Welche Branchen und Tätigkeitsfelder passen zu dir?", "Branche oder Tätigkeitsfeld hinzufügen", []],
  ["arbeitsmodell", "Wie möchtest du arbeiten?", "", ["Vor Ort", "Hybrid", "100 % Remote"]],
  ["ort", "Wo möchtest du arbeiten?", "Ort hinzufügen", []],
  ["arbeitszeit", "Welche Arbeitszeit passt?", "", ["Vollzeit", "Teilzeit", "Schicht", "Wochenende"]],
  ["vertrag", "Welche Vertragsformen passen?", "", ["Unbefristet", "Befristet", "Zeitarbeit", "Freelance"]],
  ["erfahrung", "Welche Erfahrungsstufe suchst du?", "", ["Einstieg", "Quereinstieg", "Erfahren", "Führung"]],
];
const PRAE_STUFEN = [["ausschluss", "Ausschluss"], [-10, "Lieber nicht (−10)"],
  [0, "Egal (0)"], [10, "Gut (+10)"], [20, "Sehr wichtig (+20)"]];

function praeOptionen(wert, nurNegativ = false) {
  const stufen = PRAE_STUFEN.filter(([v]) => !nurNegativ || v === "ausschluss" || v <= 0);
  if (!stufen.some(([v]) => v === wert)) stufen.push([wert, `Individuell (${wert})`]);
  return stufen.map(([v, label]) => `<option value="${esc(v)}" ${v === wert ? "selected" : ""}>${esc(label)}</option>`).join("");
}

function praeZeile(gruppe, name, wert, fest) {
  const handwerte = EINST.daten.praeferenzen.handwerte[gruppe] || {};
  const vonHand = Object.hasOwn(handwerte, name) ? handwerte[name] : undefined;
  const fein = vonHand ?? (typeof wert === "number" ? wert : 0);
  return `<div class="prae-zeile" data-prae-name="${esc(name)}" data-prae-gruppe="${gruppe}">
    <div class="prae-begriff"><b>${esc(name)}</b>
      ${fest ? "" : `<button type="button" class="icon-btn klein" data-prae-weg aria-label="${esc(name)} entfernen">${ICON.trash}</button>`}</div>
    <label class="feld">Bewertung für ${esc(name)}
      <select data-prae-wert>${praeOptionen(wert)}</select>
    </label>
    <details class="prae-fein" ${vonHand !== undefined ? "open" : ""}>
      <summary>Fein einstellen${vonHand !== undefined ? " · von Hand" : ""}</summary>
      <label class="feld">Punkte für ${esc(name)} <output>${fein}</output>
        <input type="range" min="-20" max="20" value="${fein}" data-prae-fein ${wert === "ausschluss" ? "disabled" : ""}>
      </label>
      <button type="button" class="btn btn-sm" data-prae-fein-reset ${vonHand === undefined ? "hidden" : ""}>Fragebogenwert verwenden</button>
    </details>
  </div>`;
}

function praeGruppe(gruppe, titel, platzhalter, vorgaben) {
  const p = EINST.daten.praeferenzen;
  const namen = [...new Set([...vorgaben, ...Object.keys(p.gruppen[gruppe])])];
  let zusatz = "";
  if (gruppe === "arbeitsmodell") zusatz = praeZahl("max_buerotage", "Maximale Bürotage pro Woche", 0, 5, true);
  if (gruppe === "ort") zusatz = `<div class="zahlen">${praeZahl("umkreis_km", "Umkreis je Ort (km)", 0, 500)}</div>
    ${schalter("praeferenzen.remote_ort_egal", "Bei 100 % Remote ist der Ort egal", "")}
    <p class="muted small">Der Umkreis zählt bei Anzeigen mit gelieferter Entfernung. Sonst wird nur der angegebene Ort geprüft.</p>`;
  if (gruppe === "arbeitszeit") zusatz = `<div class="zahlen">${praeZahl("stunden_min", "Mindestens Stunden pro Woche", 1, 60, true)}${praeZahl("stunden_max", "Höchstens Stunden pro Woche", 1, 60, true)}</div>`;
  return abschnitt(titel, "", `<div class="prae-gruppe" data-prae-box="${gruppe}">
    ${namen.map(name => praeZeile(gruppe, name, p.gruppen[gruppe][name] ?? 0, vorgaben.includes(name))).join("")}
    ${platzhalter ? `<div class="prae-hinzufuegen">
      <input type="text" data-prae-neu maxlength="120" placeholder="${esc(platzhalter)}" aria-label="${esc(platzhalter)}" ${gruppe === "titel" ? 'list="prae-rollen"' : ""}>
      ${gruppe === "titel" ? '<datalist id="prae-rollen"></datalist>' : ""}
      <button type="button" class="btn" data-prae-add>${ICON.plus}Hinzufügen</button></div>` : ""}
    ${zusatz}</div>`);
}

function praeZahl(pfad, label, min, max, optional = false) {
  const wert = einstGet(`praeferenzen.${pfad}`);
  return `<label class="feld">${label}<input type="number" min="${min}" max="${max}" data-prae-zahl="${pfad}" ${optional ? 'data-prae-optional placeholder="Keine Vorgabe"' : ""} value="${wert ?? ""}"></label>`;
}

function praeScoring() {
  const p = EINST.daten.praeferenzen;
  return `${abschnitt("Persönliche Scoring-Engine", "Bewerte deine Wünsche auf einer einheitlichen Skala. Wenn du das Profil aktivierst und speicherst, werden die Stellen danach bewertet.",
    schalter("praeferenzen.aktiv", "Persönliches Profil verwenden", "Änderungen erscheinen zuerst in der Vorschau. Erst Speichern übernimmt das Profil."))}
    <details class="prae-fragebogen" ${(EINST.praeOffen ?? p.aktiv) ? "open" : ""}>
    <summary class="card">Persönliche Präferenzen bearbeiten</summary>
    ${PRAE_GRUPPEN.map(args => praeGruppe(...args)).join("")}
    ${abschnitt("Welches Jahresgehalt passt?", "Beträge in Euro brutto pro Jahr. Gehaltsangaben anderer Währungen und Zeiträume bleiben neutral.",
      `<div class="zahlen">${praeZahl("gehalt.wunsch", "Wunschgehalt", 0, 1000000)}
        ${praeZahl("gehalt.untergrenze", "Untergrenze", 0, 1000000)}
        ${praeZahl("gehalt.spielraum", "Verhandlungsspielraum (%)", 0, 100)}
        <label class="feld">Unter der Untergrenze<select data-prae-gehalt>${praeOptionen(p.gehalt.untergrenze_wert, true)}</select></label></div>`)}
    ${abschnitt("Was kommt nicht infrage?", "Diese Begriffe und Firmen werden ausgeschlossen.",
      `<div class="vorschau-titel">Begriffe</div>${tagEditor("praeferenzen.no_gos", "Begriff hinzufügen – Enter")}
      <div class="vorschau-titel">Firmen</div>${tagEditor("praeferenzen.firmen", "Firma hinzufügen – Enter")}`)}
    ${abschnitt("Höchstpunkte je Gruppe", "Die Gruppe kann höchstens so viele Punkte hinzufügen oder abziehen.",
      `<div class="zahlen">${[...PRAE_GRUPPEN.map(([id, label]) => [id, label.split("?")[0]]), ["gehalt", "Gehalt"]].map(([id, label]) => praeZahl(`deckel.${id}`, label, 0, 100)).join("")}</div>`)}
    </details>`;
}

function verdrahtePraeferenzen(root) {
  const p = EINST.daten.praeferenzen;
  const fragebogen = $(".prae-fragebogen", root);
  if (fragebogen) fragebogen.ontoggle = () => { EINST.praeOffen = fragebogen.open; };
  const legacy = $(".prae-legacy", root);
  if (legacy) legacy.ontoggle = () => { EINST.legacyOffen = legacy.open; };
  const aktiv = $('[data-bool="praeferenzen.aktiv"]', root);
  if (aktiv) aktiv.addEventListener("change", () => {
    EINST.praeOffen = aktiv.checked;
    EINST.legacyOffen = !aktiv.checked;
    if (fragebogen) fragebogen.open = aktiv.checked;
    if (legacy) legacy.open = !aktiv.checked;
  });
  const aenderung = () => einstGeaendert("praeferenzen");
  const werteZahl = (wert) => wert === "ausschluss" ? wert : Number(wert);
  const neuHinzufuegen = box => {
    const eingabe = $("[data-prae-neu]", box);
    const gruppe = box.dataset.praeBox;
    const name = eingabe.value.trim();
    if (!name) return;
    if (Object.keys(p.gruppen[gruppe]).some(k => k.toLowerCase() === name.toLowerCase())) {
      toast("Dieser Eintrag ist bereits vorhanden", true);
      return;
    }
    Object.defineProperty(p.gruppen[gruppe], name, { value: 10, enumerable: true, writable: true, configurable: true });
    aenderung();
    zeichneTab();
    $(`[data-prae-box="${gruppe}"] [data-prae-neu]`, root)?.focus();
  };
  $$('[data-prae-box]', root).forEach(box => {
    const eingabe = $("[data-prae-neu]", box);
    if (eingabe) {
      $("[data-prae-add]", box).onclick = () => neuHinzufuegen(box);
      eingabe.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); neuHinzufuegen(box); } };
      if (box.dataset.praeBox === "titel") {
        let timer;
        eingabe.oninput = () => {
          clearTimeout(timer);
          const wert = eingabe.value.trim();
          timer = setTimeout(async () => {
            if (!eingabe.isConnected || wert !== eingabe.value.trim()) return;
            const liste = $("#prae-rollen", box);
            if (!wert) { liste.replaceChildren(); return; }
            try {
              const r = await api("/api/praeferenzen/vorschlaege", { eingabe: wert });
              if (!eingabe.isConnected || wert !== eingabe.value.trim()) return;
              liste.replaceChildren(...r.vorschlaege.map(v => {
                const opt = document.createElement("option"); opt.value = v.variante; opt.label = v.begriff; return opt;
              }));
            } catch { liste.replaceChildren(); }
          }, 200);
        };
      }
    }
  });
  $$('[data-prae-name]', root).forEach(zeile => {
    const { praeGruppe: gruppe, praeName: name } = zeile.dataset;
    const wertSetzen = (obj, wert) => Object.defineProperty(obj, name, { value: wert, enumerable: true, writable: true, configurable: true });
    const auswahl = $("[data-prae-wert]", zeile);
    const fein = $("[data-prae-fein]", zeile);
    const reset = $("[data-prae-fein-reset]", zeile);
    auswahl.onchange = () => {
      const wert = werteZahl(auswahl.value);
      wertSetzen(p.gruppen[gruppe], wert);
      fein.disabled = wert === "ausschluss";
      if (!Object.hasOwn(p.handwerte[gruppe] || {}, name) && typeof wert === "number") {
        fein.value = wert;
        $("output", zeile).value = wert;
      }
      aenderung();
    };
    fein.oninput = () => {
      if (!Object.hasOwn(p.gruppen[gruppe], name)) wertSetzen(p.gruppen[gruppe], 0);
      if (!p.handwerte[gruppe]) p.handwerte[gruppe] = {};
      wertSetzen(p.handwerte[gruppe], Number(fein.value));
      $("output", zeile).value = fein.value;
      $("summary", zeile).textContent = "Fein einstellen · von Hand";
      reset.hidden = false;
      aenderung();
    };
    reset.onclick = () => {
      delete p.handwerte[gruppe][name];
      const wert = p.gruppen[gruppe][name];
      fein.value = typeof wert === "number" ? wert : 0;
      $("output", zeile).value = fein.value;
      $("summary", zeile).textContent = "Fein einstellen";
      reset.hidden = true;
      aenderung();
    };
    const weg = $("[data-prae-weg]", zeile);
    if (weg) weg.onclick = () => {
      delete p.gruppen[gruppe][name];
      if (p.handwerte[gruppe]) delete p.handwerte[gruppe][name];
      aenderung(); zeichneTab();
    };
  });
  $$('[data-prae-zahl]', root).forEach(el => {
    el.onchange = () => {
      if (!el.value && el.hasAttribute("data-prae-optional")) einstSet(`praeferenzen.${el.dataset.praeZahl}`, null);
      else if (el.value && el.checkValidity()) einstSet(`praeferenzen.${el.dataset.praeZahl}`, Math.round(Number(el.value)));
      else { el.reportValidity(); el.value = einstGet(`praeferenzen.${el.dataset.praeZahl}`) ?? ""; }
    };
  });
  const gehalt = $("[data-prae-gehalt]", root);
  if (gehalt) gehalt.onchange = () => einstSet("praeferenzen.gehalt.untergrenze_wert", werteZahl(gehalt.value));
}
