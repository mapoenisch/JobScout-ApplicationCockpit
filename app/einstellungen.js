/* JobScout Cockpit – Einstellungen: Suchprofil, Scoring-Engine, Ausschlüsse,
   Skill-Profil und Bewerbungsvorgaben. Nutzt die Helfer aus app.js. */
"use strict";

const EINST = {
  daten: null,        // Arbeitskopie (profil, score_regeln, skill_status, bewerbung, ki)
  standard: null,
  katalog: {},
  gespeichert: "",    // JSON-Stand der letzten Speicherung
  tab: "suchprofil",
  vorschau: null,
  suchabgleich: null,
  suchabgleichStand: "",
  suchabgleichTimer: null,
  suchabgleichLauf: 0,
  pruefung: null,
  pruefungStand: "",
  pruefungLaeuft: false,
  pruefungLauf: 0,
  pruefungFehler: "",
  urteile: {},
  praeOffen: null,
  legacyOffen: null,
  vorschauTimer: null,
  vorschauLaeuft: false,
  ki: null,          // Status von /api/ki/status (nur bei Bedarf geladen)
  kiFehler: "",
  kiOffen: false,    // lokale Einrichtung aufgeklappt?
  kiTimer: null,
  freigabe: null,    // Freigabe-Check (/api/freigabe)
  freigabeFehler: "",
  freigabeLaeuft: false,
};

const EINST_TABS = [
  ["suchprofil", "Suchprofil", '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>'],
  ["scoring", "Scoring-Engine", '<svg viewBox="0 0 24 24"><path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/></svg>'],
  ["ausschluesse", "Ausschlüsse", '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M5.6 5.6l12.8 12.8"/></svg>'],
  ["skills", "Skill-Profil", '<svg viewBox="0 0 24 24"><path d="M12 3l2.6 5.6 6 .7-4.5 4.1 1.2 6L12 16.5 6.7 19.4l1.2-6L3.4 9.3l6-.7z"/></svg>'],
  ["bewerbung", "Bewerbung", '<svg viewBox="0 0 24 24"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/></svg>'],
  ["ki", "KI", '<svg viewBox="0 0 24 24"><path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 17l.7 2 .3.3 2 .7-2 .7-.3.3-.7 2-.7-2-.3-.3-2-.7 2-.7.3-.3z"/></svg>'],
];

const QUELLEN_NAMEN = {
  arbeitsagentur: ["Bundesagentur für Arbeit", "Offizielle Jobsuche-API, inkl. Detailbeschreibungen"],
  arbeitnow: ["Arbeitnow", "Internationale Tech- und Startup-Jobs"],
  adzuna: ["Adzuna", "Braucht ADZUNA_APP_ID + ADZUNA_APP_KEY in .env"],
  himalayas: ["Himalayas", "Reine Remote-Jobs, ohne API-Key"],
};

/* ---------- Pfad-Helfer ---------- */
function einstGet(pfad) {
  return pfad.split(".").reduce((o, k) => o?.[k], EINST.daten);
}
function einstSet(pfad, wert) {
  const teile = pfad.split(".");
  const letzter = teile.pop();
  teile.reduce((o, k) => o[k], EINST.daten)[letzter] = wert;
  einstGeaendert(pfad);
}
function istUngespeichert() {
  return EINST.daten && JSON.stringify(EINST.daten) !== EINST.gespeichert;
}
function einstGeaendert(pfad) {
  const ungespeichert = istUngespeichert();
  ["#einst-status", "#einst-status-unten"].forEach((sel) => {
    const pill = $(sel);
    if (pill) pill.hidden = !ungespeichert;
  });
  if (["profil", "score_regeln", "praeferenzen"].some(key => pfad.startsWith(key))) planeSuchabgleich();
  if (pfad.startsWith("score_regeln") || pfad.startsWith("praeferenzen")) {
    planeScoringVorschau();
    zeichneScoringPruefung();
  }
}

window.addEventListener("beforeunload", (e) => {
  if (istUngespeichert()) { e.preventDefault(); e.returnValue = ""; }
});

/* ---------- Laden / Speichern ---------- */
async function ladeEinstellungen(neu = false) {
  if (EINST.daten && !neu) return true;
  const e = await sicher(() => api("/api/einstellungen"));
  if (!e) return false;
  EINST.daten = {
    profil: e.profil,
    score_regeln: e.score_regeln,
    praeferenzen: e.praeferenzen,
    skill_status: e.skill_status,
    bewerbung: e.bewerbung,
    ki: { modus: "claude", modell: "", custom_cmd: "", custom_interactive_cmd: "", ...(e.ki || {}) },
    skill_katalog_eigen: e.skill_katalog_eigen || {},
  };
  EINST.standard = e.standard;
  EINST.katalogStandard = e.skill_katalog_standard;
  EINST.gespeichert = JSON.stringify(EINST.daten);
  return true;
}

async function speichereEinstellungen(neuBewerten) {
  const gespeichert = JSON.parse(EINST.gespeichert || "{}");
  neuBewerten = neuBewerten || JSON.stringify(gespeichert.praeferenzen) !== JSON.stringify(EINST.daten.praeferenzen);
  const ok = await sicher(() => api("/api/einstellungen", EINST.daten));
  if (!ok) return false;
  EINST.gespeichert = JSON.stringify(EINST.daten);
  if (neuBewerten) {
    toast("Gespeichert – bewerte Stellen neu …");
    const r = await sicher(() => api("/api/einstellungen/neu_bewerten", {}));
    if (r) {
      toast(`${r.bewertet} Stellen neu bewertet${r.ausgeschlossen ? `, ${r.ausgeschlossen} ausgeschlossen` : ""}`);
      await ladeAlles();
    }
  } else {
    toast("Einstellungen gespeichert");
  }
  await ladeEinstellungen(true);
  // app.js liest den KI-Modus aus state.status (kiModus()) – nach dem
  // Speichern übernehmen, damit Bewerbungs- und Kursaktionen sofort passen.
  if (state.status) {
    state.status.ki = { ...(state.status.ki || {}), ...EINST.daten.ki };
    try {
      const ag = await api("/api/agent/status");
      if (ag?.agenten) state.status.agenten = ag.agenten;
    } catch {}
  }
  EINST.freigabe = null;
  EINST.freigabeFehler = "";
  EINST.vorschau = null;
  scoringPruefungAktualisieren();
  renderEinstellungen();
  return true;
}

async function setzeZurueck() {
  if (!(await bestaetige("Auf ein leeres Suchprofil ohne Branchenvorgaben zurücksetzen? Dabei werden auch deine übrigen Einstellungen zurückgesetzt.\nDie bisherigen Dateien werden als .bak gesichert.", "Auf Standard zurücksetzen"))) return;
  const ok = await sicher(() => api("/api/einstellungen/zuruecksetzen", {}), "Auf Standard zurückgesetzt");
  if (!ok) return;
  await ladeEinstellungen(true);
  if (state.status) {
    state.status.ki = { ...(state.status.ki || {}), ...EINST.daten.ki };
    try {
      const ag = await api("/api/agent/status");
      if (ag?.agenten) state.status.agenten = ag.agenten;
    } catch {}
  }
  EINST.freigabe = null;
  EINST.freigabeFehler = "";
  EINST.vorschau = null;
  scoringPruefungAktualisieren();
  EINST.praeOffen = null;
  EINST.legacyOffen = null;
  await sicher(() => api("/api/einstellungen/neu_bewerten", {}));
  await ladeAlles();
  renderEinstellungen();
  return true;
}

/* ---------- Seite ---------- */
async function renderEinstellungen() {
  const qTab = new URLSearchParams(location.hash.split("?")[1] || "").get("tab");
  if (EINST_TABS.some(([id]) => id === qTab)) EINST.tab = qTab;
  const sucheBtn = EINST.tab === "suchprofil"
    ? `<button type="button" class="btn" id="einst-suchen">${ICON.refresh}Speichern &amp; Suche starten</button>`
    : "";
  setHeader("Einstellungen", "Jobrollen, Keywords, Scoring und Bewerbungsvorgaben",
    `<span class="ungespeichert" id="einst-status" hidden>Ungespeicherte Änderungen</span>
     <button class="btn" id="einst-reset">Standard wiederherstellen</button>
     ${sucheBtn}
     <button class="btn btn-primary" id="einst-speichern">Speichern</button>`);
  if (!(await ladeEinstellungen())) return;
  const speichere = () => speichereEinstellungen(EINST.tab === "scoring" || EINST.tab === "ausschluesse");
  const speichereUndSuche = async () => {
    if (istUngespeichert()) {
      const ok = await speichere();
      if (!ok) return;
    }
    starteTask("scout");
  };
  $("#einst-status").hidden = !istUngespeichert();
  $("#einst-reset").onclick = setzeZurueck;
  $("#einst-speichern").onclick = speichere;
  if ($("#einst-suchen")) $("#einst-suchen").onclick = speichereUndSuche;

  $("#view").innerHTML = `
    <div class="tabs" role="tablist" aria-label="Einstellungsbereiche">${EINST_TABS.map(([id, name, icon]) => {
      const aktiv = EINST.tab === id;
      return `<button type="button" class="tab ${aktiv ? "active" : ""}" id="einst-tab-${id}" data-tab="${id}" role="tab" aria-selected="${aktiv}" aria-controls="einst-inhalt" tabindex="${aktiv ? "0" : "-1"}">${icon}${name}</button>`;
    }).join("")}</div>
    <div id="einst-inhalt" role="tabpanel" aria-labelledby="einst-tab-${EINST.tab}"></div>
    <div class="einst-fuss einst-fuss-unten">
      <span class="ungespeichert" id="einst-status-unten" hidden>Ungespeicherte Änderungen</span>
      <button type="button" class="btn" id="einst-reset-unten">Standard wiederherstellen</button>
      ${EINST.tab === "suchprofil" ? `<button type="button" class="btn" id="einst-suchen-unten">${ICON.refresh}Speichern &amp; Suche starten</button>` : ""}
      <button type="button" class="btn btn-primary" id="einst-speichern-unten">Speichern</button>
    </div>
    <section class="card einr-einstellungen"><div class="abschnitt-kopf"><h2>Einrichtung &amp; Bereichshinweise</h2></div><p class="small muted">Rufe den Assistenten erneut auf oder blende die kurzen Hinweise beim ersten Öffnen eines Bereichs ein.</p><div class="einr-aktionen"><button type="button" class="btn" id="einr-neustart">Einrichtungsassistent erneut starten</button><label class="check"><input type="checkbox" id="einr-touren-aktiv" ${EINR.stand?.touren_aktiv ? "checked" : ""}>Automatische Bereichshinweise</label></div></section>
    <section class="card einr-einstellungen" id="datensicherung"><div class="abschnitt-kopf"><h2>Datensicherung</h2></div><p class="small muted">Sichere deine Bewerbungen, Lebensläufe, Einstellungen und Stellen lokal. Beende vorher laufende externe Workflows.</p><div id="datensicherung-inhalt" aria-live="polite">Sicherungen werden geladen …</div></section>
    <p class="muted small" style="margin-top:14px">Verwendete Fremdbausteine (alle MIT): <b>interview-coach-skill</b> von Noam Segal · <b>career-ops</b> von Santiago Fernández de Valderrama · <b>ai-job-search</b> von Mads Lorentzen. Details in <code>THIRD_PARTY_NOTICES.md</code>.</p>`;
  $("#einst-status-unten").hidden = !istUngespeichert();
  $("#einst-reset-unten").onclick = setzeZurueck;
  $("#einst-speichern-unten").onclick = speichere;
  if ($("#einst-suchen-unten")) $("#einst-suchen-unten").onclick = speichereUndSuche;
  $("#einr-neustart").onclick = einrichtungNeustart;
  $("#einr-touren-aktiv").onchange = async e => {
    try { EINR.stand = await api("/api/einrichtung", {aktion:"touren_aktiv", aktiv:e.target.checked}); }
    catch (err) { e.target.checked = !e.target.checked; toast(err.message, true); }
  };
  ladeDatensicherung();
  const tabs = $$(".tab");
  const aktiviereTab = (id, fokus = false) => {
    EINST.tab = id;
    history.replaceState(null, "", `#einstellungen${id === "suchprofil" ? "" : `?tab=${id}`}`);
    renderEinstellungen().then(() => {
      if (fokus) $(`#einst-tab-${id}`)?.focus();
    });
  };
  tabs.forEach((t, idx) => {
    t.addEventListener("click", () => aktiviereTab(t.dataset.tab));
    t.addEventListener("keydown", (e) => {
      let next = null;
      if (e.key === "ArrowRight") next = tabs[(idx + 1) % tabs.length];
      else if (e.key === "ArrowLeft") next = tabs[(idx - 1 + tabs.length) % tabs.length];
      else if (e.key === "Home") next = tabs[0];
      else if (e.key === "End") next = tabs[tabs.length - 1];
      if (next) { e.preventDefault(); aktiviereTab(next.dataset.tab, true); }
    });
  });
  // Einfache Felder: einmal pro Seitenaufbau am Container registrieren
  const inhalt = $("#einst-inhalt");
  inhalt.addEventListener("input", (e) => {
    const t = e.target;
    if (t.dataset.zahl && t.value !== "") einstSet(t.dataset.zahl, Math.round(+t.value));
    else if (t.dataset.text) einstSet(t.dataset.text, t.value);
  });
  inhalt.addEventListener("change", (e) => {
    if (e.target.dataset.bool) einstSet(e.target.dataset.bool, e.target.checked);
  });
  zeichneTab();
}

async function ladeDatensicherung() {
  const bereich = $("#datensicherung-inhalt");
  if (!bereich) return;
  const daten = await sicher(() => api("/api/datensicherung"));
  if (!bereich.isConnected) return;
  if (!daten) { bereich.textContent = "Sicherungen konnten nicht geladen werden."; return; }
  bereich.innerHTML = `<p class="small muted" style="overflow-wrap:anywhere">Datenordner: ${esc(daten.datenordner)}</p>
    ${daten.eintraege === null ? `<p class="hinweis">Der Bewerbungs-Tracker ist nicht lesbar. Wähle unten eine Sicherung und stelle die Daten wieder her. Der jetzige Stand wird vorher gesichert.</p>` : ""}
    ${daten.tracker_hinweis ? `<p class="hinweis" role="alert" style="overflow-wrap:anywhere">${esc(daten.tracker_hinweis)}</p>` : ""}
    ${daten.projektstart && !daten.tracker_hinweis ? `<p class="hinweis">Projektstart · ${daten.eintraege === null ? "Tracker nicht lesbar" : `${daten.eintraege} Bewerbungen`}. Vor dem Git-Update JobScout und externe Abläufe beenden. Im Projektordner mit <code>python3 datenverwaltung.py update-kopie</code> eine geprüfte Kopie außerhalb anlegen. Ziel mit aktueller Uhrzeit: ${esc(daten.update_ziel)}. Erst nach erfolgreicher Prüfung aktualisieren.</p>` : ""}
    ${daten.desktop ? '<button class="btn" type="button" id="daten-umzug">Datenübernahme beim nächsten Start öffnen</button>' : ""}
    <div class="einr-aktionen"><button class="btn" type="button" id="daten-sichern">Daten sichern</button>
    <label>Sicherung <select id="daten-auswahl" ${daten.sicherungen.length ? "" : "disabled"}>
      ${daten.sicherungen.length ? daten.sicherungen.map(s => `<option value="${esc(s.id)}">${esc(s.zeit.replace("T", " "))} · ${esc(s.grund)} · ${Number(s.dateien)} Dateien</option>`).join("") : '<option>Keine Sicherung vorhanden</option>'}
    </select></label><button class="btn" type="button" id="daten-wiederherstellen" ${daten.sicherungen.length ? "" : "disabled"}>Daten wiederherstellen</button></div>`;
  bereich.querySelector("#daten-umzug")?.addEventListener("click", async () => {
    await sicher(() => api("/api/datensicherung", {aktion: "umzug"}),
      "Schließe JobScout und öffne es erneut, um die Datenquelle zu wählen.");
  });
  const sichern = bereich.querySelector("#daten-sichern");
  const wiederherstellen = bereich.querySelector("#daten-wiederherstellen");
  const auswahl = bereich.querySelector("#daten-auswahl");
  async function aktion(d) {
    sichern.disabled = wiederherstellen.disabled = auswahl.disabled = true;
    const r = await sicher(() => api("/api/datensicherung", d), d.aktion === "sichern" ? "Daten gesichert" : "Daten wiederhergestellt");
    if (r && d.aktion === "wiederherstellen") { location.reload(); return; }
    if (bereich.isConnected) await ladeDatensicherung();
  }
  sichern.onclick = () => aktion({aktion: "sichern"});
  wiederherstellen.onclick = async () => {
    const id = auswahl.value;
    const ok = await bestaetige("Der gespeicherte Datenstand ersetzt deine aktuellen Daten. Vorher wird eine zusätzliche Sicherung erstellt. Ungespeicherte Eingaben gehen verloren. Beende externe Workflows vor der Wiederherstellung.", "Daten wiederherstellen", "Wiederherstellen");
    if (ok) await aktion({aktion: "wiederherstellen", id, bestaetigt: true});
  };
}

function zeichneTab() {
  const ziel = $("#einst-inhalt");
  const tabs = { suchprofil: tabSuchprofil, scoring: tabScoring, ausschluesse: tabAusschluesse, skills: tabSkills, bewerbung: tabBewerbung, ki: tabKi };
  ziel.innerHTML = tabs[EINST.tab]();
  verdrahte(ziel);
  if ($("#suchprofil-abgleich")) planeSuchabgleich(0);
  if (EINST.tab === "scoring") {
    verdrahtePraeferenzen(ziel);
    zeichneScoringVorschau();
    if (!EINST.vorschau) planeScoringVorschau(0);
    zeichneScoringPruefung();
    if (!EINST.pruefung && !EINST.pruefungLaeuft && !EINST.pruefungFehler) holeScoringPruefung();
  }
  if (EINST.tab === "ki") {
    if (!EINST.freigabe && !EINST.freigabeFehler && !EINST.freigabeLaeuft) ladeFreigabe();
    if (EINST.ki?.download?.laeuft) planeKiStatus(1000);
    else if ((EINST.kiOffen || EINST.daten.ki.modus === "lokal") && !EINST.ki && !EINST.kiFehler) planeKiStatus(0);
  }
}

function abschnitt(titel, text, inhalt, effekt = "") {
  return `<div class="card">
    <div class="abschnitt-kopf"><h2>${titel}</h2>${effekt}</div>
    ${text ? `<p class="abschnitt-text">${text}</p>` : ""}
    ${inhalt}</div>`;
}
const effektGross = '<span class="effekt">Großer Effekt</span>';

/* ---------- Bausteine ---------- */
function tagEditor(pfad, platzhalter) {
  const werte = einstGet(pfad) || [];
  return `<div class="tags" data-tags="${pfad}">
    ${werte.map((w, i) => `<span class="tag">${esc(w)}<button type="button" data-tag-weg="${i}" aria-label="${esc(w)} entfernen">×</button></span>`).join("")}
    <input type="text" placeholder="${esc(platzhalter)}" aria-label="${esc(platzhalter)}">
  </div>`;
}

function gewichtTabelle(pfad, negativ = false) {
  const obj = einstGet(pfad) || {};
  const eintraege = Object.entries(obj).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]));
  const max = Math.max(1, ...eintraege.map(([, p]) => Math.abs(p)));
  return `<div class="gewichte" data-gewichte="${pfad}">
    ${eintraege.map(([kw, p]) => `<div class="gewicht ${p < 0 ? "minus" : ""}">
      <input type="text" value="${esc(kw)}" data-kw-alt="${esc(kw)}" aria-label="Keyword">
      <input type="number" value="${p}" min="-100" max="100" data-kw-punkte="${esc(kw)}" aria-label="Punkte für ${esc(kw)}">
      <button type="button" class="icon-btn klein" data-kw-weg="${esc(kw)}" title="Entfernen" aria-label="Keyword entfernen">${ICON.trash}</button>
      <div class="balken-mini"><span style="width:${(Math.abs(p) / max) * 100}%"></span></div>
    </div>`).join("") || '<div class="muted small">Noch keine Einträge.</div>'}
    <div class="gewicht-neu">
      <input type="text" placeholder="Neues Keyword …" data-neu-kw>
      <input type="number" value="${negativ ? -10 : 10}" min="-100" max="100" data-neu-punkte aria-label="Punkte">
      <button type="button" class="btn" data-neu-add>${ICON.plus}Hinzufügen</button>
    </div>
  </div>`;
}

function zahlFeld(pfad, label, min, max, einheit = "") {
  return `<label class="feld">${label}
    <input type="number" data-zahl="${pfad}" value="${einstGet(pfad)}" min="${min}" max="${max}">
    ${einheit ? `<span class="muted small" style="font-weight:500">${einheit}</span>` : ""}</label>`;
}

function schalter(pfad, titel, text) {
  return `<label class="schalter-zeile">
    <div class="zeile-main"><b>${titel}</b><span class="muted small">${text}</span></div>
    <span class="schalter"><input type="checkbox" data-bool="${pfad}" ${einstGet(pfad) ? "checked" : ""}><span></span></span>
  </label>`;
}

/* ---------- Tabs ---------- */
function tabSuchprofil() {
  const p = EINST.daten.profil;
  return `<div class="einst-spalte" style="max-width:920px">
    ${!p.suchbegriffe.length || (!p.ort && !p.remote_suche) ?
      '<p class="hinweis">Für die externe Suche brauchst du eine Wunschrolle und einen Suchort oder die bundesweite Remote-Suche. Für eigene Anzeigen bleibt der Import verfügbar.</p>' : ""}
    ${abschnitt("Jobrollen & Suchbegriffe", "Fragt ab dem nächsten Suchlauf alle aktiven Quellen je Begriff ab. Mehr Begriffe erhöhen Trefferzahl und Laufzeit.",
      tagEditor("profil.suchbegriffe", "Wunschrolle hinzufügen – Enter"))}
    <section class="card" id="suchprofil-abgleich" aria-label="Abgleich mit Scoring" aria-live="polite"></section>
    ${abschnitt("Standort", "Gib einen Suchort an oder aktiviere die bundesweite Suche. Ohne Suchbegriffe kannst du eigene Anzeigen importieren.",
      `<div class="form-grid">
        <label class="feld">Ort<input type="text" data-text="profil.ort" value="${esc(p.ort)}"></label>
        ${zahlFeld("profil.umkreis_km", "Umkreis in km", 0, 500)}
        <label class="feld">Land für Himalayas<input type="text" data-text="profil.himalayas_land" value="${esc(p.himalayas_land)}"></label>
      </div>
      <div style="margin-top:10px">${schalter("profil.remote_suche", "Bundesweit nach Remote-Stellen suchen", "Zusätzliche Abfrage ohne Ortsbindung")}</div>`)}
    ${abschnitt("Quellen", "Welche Jobbörsen der nächste Suchlauf abfragt.",
      Object.keys(p.quellen).map((q) => schalter(`profil.quellen.${q}`, QUELLEN_NAMEN[q]?.[0] || q, QUELLEN_NAMEN[q]?.[1] || "")).join(""))}
    ${abschnitt("Feintuning", "",
      `<div class="zahlen">
        ${zahlFeld("profil.ba_details_top_n", "Texte je Suchlauf nachladen (Arbeitsagentur)", 0, 200, "0 = aus")}
        ${zahlFeld("profil.benachrichtigung_ab_score", "Desktop-Mitteilung ab Score", 0, 100)}
      </div>`)}
  </div>`;
}

function tabScoring() {
  return `<div class="einst-grid">
    <div class="einst-spalte">
      <section class="card" id="suchprofil-abgleich" aria-label="Abgleich mit Suchprofil" aria-live="polite"></section>
      ${praeScoring()}
      <section class="card" id="scoring-pruefung" aria-label="Scoring-Prüflauf"></section>
      <details class="prae-legacy card" ${(EINST.legacyOffen ?? !EINST.daten.praeferenzen.aktiv) ? "open" : ""}><summary>Bisherige Scoring-Regeln</summary>
      <p class="muted small">Diese Regeln gelten, wenn das persönliche Profil deaktiviert ist.</p>
      ${abschnitt("Rollen im Titel", "Punkte, wenn der Begriff im Stellentitel steht. Es zählt nur der beste Treffer, damit sich Synonyme wie „SDR“ und „Sales Development“ nicht stapeln.",
        gewichtTabelle("score_regeln.titel_keywords"), effektGross)}
      ${abschnitt("Keywords in der Anzeige", "Punkte für Begriffe in Titel oder Beschreibung. Diese Treffer stapeln sich. Kurze Begriffe wie „KI“ matchen nur als ganzes Wort.",
        gewichtTabelle("score_regeln.text_keywords"), effektGross)}
      ${abschnitt("Abwertung (Malus)", "Stelle bleibt drin, rutscht aber nach unten. Steht der Begriff verneint in der Anzeige („keine Kaltakquise“), wird daraus automatisch ein Bonus.",
        gewichtTabelle("score_regeln.malus_keywords", true), effektGross)}
      ${abschnitt("Abwertung nur im Titel", "Greift nur, wenn der Begriff im Stellentitel steht – z. B. für Rollen über deinem Level.",
        gewichtTabelle("score_regeln.titel_malus_keywords", true))}
      ${abschnitt("Boni für Standort & Frische", "",
        `<div class="zahlen">
          ${zahlFeld("score_regeln.remote_bonus", "Remote-Bonus", 0, 100)}
          ${zahlFeld("score_regeln.lokal_bonus", "Lokal-Bonus", 0, 100)}
          ${zahlFeld("score_regeln.frische_bonus_max", "Frische-Bonus (max.)", 0, 100)}
          ${zahlFeld("score_regeln.frische_tage", "Frische-Zeitraum in Tagen", 1, 90)}
        </div>
        <div class="vorschau-titel">Orte mit Lokal-Bonus</div>
        ${tagEditor("score_regeln.lokale_orte", "Ort hinzufügen – Enter")}`)}
      </details>
    </div>
    <div class="einst-spalte sticky" id="vorschau-box"></div>
  </div>`;
}

function tabAusschluesse() {
  return `<div class="einst-spalte" style="max-width:920px">
    <section class="card" id="suchprofil-abgleich" aria-label="Abgleich mit Suchprofil" aria-live="polite"></section>
    ${EINST.daten.praeferenzen.aktiv ? `<div class="card"><p>Das persönliche Profil ist aktiv. Passe deine No-Gos unter <a href="#einstellungen?tab=scoring">Scoring-Engine</a> an.</p></div>` : ""}
    ${abschnitt("Ausschluss-Begriffe", "Taucht einer dieser Begriffe irgendwo in der Anzeige auf, wird die Stelle aussortiert. Wortanfänge zählen: „personaldienstleist“ trifft auch „Personaldienstleister“. Verneinungen wie „keine Zeitarbeit“ zählen nicht.",
      tagEditor("score_regeln.blacklist", "Begriff hinzufügen – Enter"), effektGross)}
    ${abschnitt("Gesperrte Firmen", "Stellen dieser Firmen tauchen nicht mehr auf. Es reicht ein Teil des Firmennamens.",
      tagEditor("score_regeln.firmen_blacklist", "Firma hinzufügen – Enter"), effektGross)}
    <div class="hinweis info">${ICON.refresh}<div>„Speichern“ bewertet die vorhandenen Stellen sofort neu. Aussortierte Stellen findest du unter „Stellen“ → „Aussortiert“. Nimmst du einen Ausschluss zurück, sind sie sofort wieder da.</div></div>
  </div>`;
}

/* Standard-Katalog + eigene Skills -> {Kategorie: [Skill, …]} */
function skillKatalog() {
  const out = {};
  for (const [k, v] of Object.entries(EINST.katalogStandard || {})) out[k] = Object.keys(v);
  for (const [k, v] of Object.entries(EINST.daten.skill_katalog_eigen || {})) out[k] = [...(out[k] || []), ...Object.keys(v)];
  return out;
}
const istEigenerSkill = (kat, s) => !!EINST.daten.skill_katalog_eigen?.[kat]?.[s];

function skillEditor() {
  const kats = Object.keys(skillKatalog());
  return abschnitt("Skill-Editor", "Neue Skills landen im Katalog des Skill-Radars. Synonyme sind die Begriffe, nach denen in Stellenanzeigen gesucht wird – kurze Begriffe zählen nur als ganzes Wort.",
    `<div class="form-grid skill-neu">
      <label class="feld">Skill<input type="text" id="sk-name" placeholder="z. B. Pipedrive, Verhandlungsführung"></label>
      <label class="feld">Kategorie<input type="text" id="sk-kat" list="sk-kats" placeholder="Bestehende wählen oder neue eintippen"></label>
      <datalist id="sk-kats">${kats.map((k) => `<option value="${esc(k)}">`).join("")}</datalist>
      <label class="feld" style="grid-column:1/-1">Synonyme (Komma-getrennt)<input type="text" id="sk-syn" placeholder="z. B. verhandlung, verhandlungsgeschick, negotiation"></label>
    </div>
    <div class="einst-fuss" style="border:0;padding-top:4px">
      <div class="segment" id="sk-status">
        <button type="button" data-wert="vorhanden" class="an ok">Vorhanden</button>
        <button type="button" data-wert="weiterbildung">Weiterbildung</button>
        <button type="button" data-wert="luecke">Lücke</button>
      </div>
      <button type="button" class="btn btn-primary" id="sk-add">${ICON.plus}Skill hinzufügen</button>
    </div>`, '<span class="effekt info">Speichern nicht vergessen</span>');
}

function skillHinzufuegen() {
  const name = $("#sk-name").value.trim();
  const kat = $("#sk-kat").value.trim() || "Eigene Skills";
  const syn = $("#sk-syn").value.split(",").map((x) => x.trim().toLowerCase()).filter(Boolean);
  if (!name) { toast("Bitte einen Skill-Namen eintragen", true); return; }
  const alle = Object.values(skillKatalog()).flat().map((x) => x.toLowerCase());
  if (alle.includes(name.toLowerCase())) { toast(`„${name}“ gibt es schon`, true); return; }
  const eigen = EINST.daten.skill_katalog_eigen;
  (eigen[kat] ||= {})[name] = syn.length ? syn : [name.toLowerCase()];
  const status = $("#sk-status .an")?.dataset.wert || "vorhanden";
  if (status !== "luecke") EINST.daten.skill_status[status].push(name);
  einstGeaendert("skill_katalog_eigen");
  toast(`„${name}“ hinzugefügt – jetzt speichern`);
  zeichneTab();
}

function skillEntfernen(kat, name) {
  const eigen = EINST.daten.skill_katalog_eigen;
  delete eigen[kat]?.[name];
  if (eigen[kat] && !Object.keys(eigen[kat]).length) delete eigen[kat];
  const st = EINST.daten.skill_status;
  st.vorhanden = st.vorhanden.filter((s) => s !== name);
  st.weiterbildung = st.weiterbildung.filter((s) => s !== name);
  einstGeaendert("skill_katalog_eigen");
  zeichneTab();
}

function tabSkills() {
  const st = EINST.daten.skill_status;
  const status = (s) => st.vorhanden.includes(s) ? "vorhanden" : st.weiterbildung.includes(s) ? "weiterbildung" : "luecke";
  const katalog = skillKatalog();
  const anzahl = (k) => Object.values(katalog).flat().filter((s) => status(s) === k).length;
  return `<div class="einst-spalte" style="max-width:920px">
    <div class="hinweis info">${ICON.star}<div>Das Skill-Radar vergleicht die Marktnachfrage mit diesem Profil. Alles auf „Lücke“ taucht im Report als Lücke auf.
      Aktuell: <b>${anzahl("vorhanden")}</b> vorhanden · <b>${anzahl("weiterbildung")}</b> in Weiterbildung · <b>${anzahl("luecke")}</b> Lücken.</div></div>
    ${skillEditor()}
    ${Object.entries(katalog).map(([kat, skills]) => abschnitt(esc(kat), "",
      skills.map((s) => {
        const a = status(s);
        const eigen = istEigenerSkill(kat, s);
        return `<div class="skill-zeile"><span>${esc(s)}${eigen ? ` <span class="chip neu">eigen</span>
            <span class="muted small">${esc(EINST.daten.skill_katalog_eigen[kat][s].join(", "))}</span>` : ""}</span>
          <span class="skill-aktionen">${eigen ? `<button type="button" class="icon-btn klein" data-skill-weg="${esc(s)}" data-kat="${esc(kat)}" title="Skill entfernen" aria-label="Skill entfernen">${ICON.trash}</button>` : ""}
          <div class="segment" data-skill="${esc(s)}">
            <button type="button" data-wert="vorhanden" class="${a === "vorhanden" ? "an ok" : ""}">Vorhanden</button>
            <button type="button" data-wert="weiterbildung" class="${a === "weiterbildung" ? "an" : ""}">Weiterbildung</button>
            <button type="button" data-wert="luecke" class="${a === "luecke" ? "an bad" : ""}">Lücke</button>
          </div></span></div>`;
      }).join(""))).join("")}
  </div>`;
}

function tabBewerbung() {
  const b = EINST.daten.bewerbung;
  const seg = (pfad, optionen) => `<div class="segment" data-segment="${pfad}">${optionen.map(([w, l]) =>
    `<button type="button" data-wert="${w}" class="${einstGet(pfad) === w ? "an" : ""}">${l}</button>`).join("")}</div>`;
  return `<div class="einst-spalte" style="max-width:920px">
    ${abschnitt("Anschreiben & Lebenslauf", "Diese Vorgaben hängt das Cockpit an jeden Bewerbungs-Workflow, den du hier startest. Erfunden wird weiterhin nichts – das bleibt fest im Workflow.",
      `<div class="schalter-zeile"><div class="zeile-main"><b>Tonfall</b><span class="muted small">Standard: an den Stil der Anzeige anlehnen</span></div>
        ${seg("bewerbung.tonfall", [["anzeige", "Wie die Anzeige"], ["foermlich", "Förmlich"], ["locker", "Locker"]])}</div>
       <div class="schalter-zeile"><div class="zeile-main"><b>Sprache</b><span class="muted small">Bei englischen Anzeigen auf Englisch schreiben?</span></div>
        ${seg("bewerbung.sprache", [["deutsch", "Immer Deutsch"], ["anzeige", "Wie die Anzeige"]])}</div>
       <label class="feld" style="margin-top:10px">Eigene Anweisungen
         <textarea data-text="bewerbung.zusatz" rows="4" placeholder="z. B. Weiterbildung zum Digital Sales Manager immer im ersten Absatz erwähnen. Keine Floskeln wie „hiermit bewerbe ich mich“.">${esc(b.zusatz)}</textarea></label>`)}
    ${abschnitt("Kompletter Workflow", "Gilt für „Kompletten Bewerbungs-Workflow starten“, bei dem der aktive Agent dir zuerst eine Kurzliste zeigt.",
      `<div class="zahlen">
        ${zahlFeld("bewerbung.min_score", "Kurzliste ab Score", 0, 100)}
        ${zahlFeld("bewerbung.max_stellen", "Maximal Stellen", 1, 50)}
      </div>`)}
    ${abschnitt("Follow-up", "Nach so vielen Tagen ohne Rückmeldung markiert das Cockpit eine Bewerbung als „Follow-up fällig“. „Als beworben markieren“ setzt das Follow-up-Datum entsprechend.",
      `<div class="zahlen">${zahlFeld("bewerbung.followup_tage", "Follow-up nach Tagen", 1, 90)}</div>`)}
  </div>`;
}

/* ---------- KI-Modus und lokale Einrichtung ---------- */
const KI_OPTIONEN = [
  ["claude", "Claude Code", "Nutzt deine vorhandene Claude-Code-Anmeldung."],
  ["codex", "Codex CLI", "Nutzt OpenAI Codex CLI (headless & Terminal)."],
  ["opencode", "OpenCode", "Nutzt OpenCode CLI (headless & Terminal)."],
  ["gemini", "Gemini CLI", "Nutzt Google Gemini CLI (headless & Terminal)."],
  ["custom", "Eigener CLI-Agent", "Eigener Befehl ohne Shell-Expansion ({prompt_file}, {output_file}, {schema_file}, {cwd})."],
  ["handoff", "Übergabe (Handoff)", "Für Antigravity / IDE-Agenten: Prompt-Datei + kopierbarer Text."],
  ["lokal", "Lokal (Qwen3.5 4B)", "Läuft über Ollama auf diesem Rechner – ohne Cloud-Konto."],
  ["aus", "Aus", "Keine KI: alle Felder werden manuell erfasst."],
];
const KI_CLI_MODI = new Set(["claude", "codex", "opencode", "gemini", "custom"]);

function agentStatusMap() {
  const liste = state.status?.agenten || [];
  return Object.fromEntries(liste.map((a) => [a.id, a]));
}

function tabKi() {
  const ki = EINST.daten.ki;
  const offen = EINST.kiOffen || ki.modus === "lokal";
  const statusMap = agentStatusMap();
  const zeigeModell = ["claude", "codex", "opencode", "gemini"].includes(ki.modus);
  const zeigeCustom = ki.modus === "custom";
  return `<div class="einst-spalte" style="max-width:920px">
    ${abschnitt("KI-Modus", "Bestimmt, welches Werkzeug KI-Funktionen wie „Zertifikat auslesen“, Analyse, Interview-Chat und Workflows nutzt. CLI-Agenten, Übergabe und Aus brauchen kein Ollama und laden nichts herunter.",
      `<div class="ki-modus" data-ki-modus>${KI_OPTIONEN.map(([id, name, text]) => {
        const st = statusMap[id];
        const badge = KI_CLI_MODI.has(id) && st
          ? ` <span class="chip ${st.installiert ? "ok" : "bad"}">${st.installiert ? "installiert" : "fehlt"}</span>`
          : id === "handoff" ? ' <span class="chip ok">bereit</span>' : "";
        return `<button type="button" class="ki-option ${ki.modus === id ? "an" : ""}" data-wert="${id}">
          <b>${name}${badge}</b><span class="muted small">${text}</span>
        </button>`;
      }).join("")}</div>
      ${zeigeModell ? `<div class="form-grid" style="margin-top:14px">
        <label class="feld" style="grid-column:1/-1">Modell (optional)
          <input type="text" data-text="ki.modell" value="${esc(ki.modell || "")}" placeholder="Leer lassen für den Standard des Agenten">
          <span class="muted small" style="font-weight:500">Nur setzen, wenn du ein bestimmtes Modell erzwingen möchtest.</span>
        </label>
      </div>` : ""}
      ${zeigeCustom ? `<div class="form-grid" style="margin-top:14px">
        <label class="feld" style="grid-column:1/-1">Befehl (Headless-Aufruf)
          <input type="text" data-text="ki.custom_cmd" value="${esc(ki.custom_cmd || "")}" placeholder='z. B. mein-agent --prompt-file {prompt_file} --out {output_file}'>
          <span class="muted small" style="font-weight:500">Als Leerzeichen-Befehl oder JSON-Array. Platzhalter: <code>{prompt_file}</code>, <code>{output_file}</code>, <code>{schema_file}</code>, <code>{cwd}</code>.</span>
        </label>
        <label class="feld" style="grid-column:1/-1">Interaktiver Befehl (Terminal-Workflows, optional)
          <input type="text" data-text="ki.custom_interactive_cmd" value="${esc(ki.custom_interactive_cmd || "")}" placeholder='z. B. mein-agent --file {prompt_file}'>
          <span class="muted small" style="font-weight:500">Platzhalter: <code>{prompt_file}</code>, <code>{cwd}</code>.</span>
        </label>
      </div>` : ""}
      ${ki.modus === "handoff" ? `<div class="hinweis info" style="margin-top:14px">${ICON.doc}<div><b>Übergabe-Modus aktiv:</b> Für Antigravity und andere IDE-Agenten erzeugt JobScout fertige Prompt-Dateien unter <code>.cockpit/</code> und zeigt sie im Übergabe-Dialog zum Kopieren an.</div></div>` : ""}`)}
    ${offen ? kiEinrichtung() : `<div class="card">
      <div class="abschnitt-kopf"><h2>Lokale KI (optional)</h2></div>
      <p class="abschnitt-text">Ollama und das Modell Qwen3.5 4B werden nur heruntergeladen, wenn du sie brauchst.</p>
      <button type="button" class="btn" id="ki-oeffnen">${ICON.spark}Lokal einrichten …</button>
    </div>`}
    ${abschnitt("Freigabe-Check", "Prüft die KI-Modi, die lokalen Einstiege, Werkzeuge, Webquellen und Daten. Die Prüfung startet nichts und lädt nichts herunter.", freigabeHtml())}
  </div>`;
}

function kiEinrichtung() {
  const st = EINST.ki;
  const dl = st?.download || {};
  let zustand, aktion = "";
  if (EINST.kiFehler) {
    zustand = `<div class="hinweis bad">${ICON.bell}<div>Status konnte nicht geladen werden: ${esc(EINST.kiFehler)}</div></div>`;
    aktion = `<button type="button" class="btn" id="ki-pruefen">${ICON.refresh}Erneut prüfen</button>`;
  } else if (!st) {
    zustand = `<div class="hinweis info"><span class="spinner"></span><div>Prüfe Ollama und das Modell …</div></div>`;
  } else if (!st.ollama_installiert) {
    zustand = `<div class="hinweis">${ICON.bell}<div>Ollama ist nicht installiert. Installiere es von der offiziellen Seite – danach hier erneut prüfen.</div></div>`;
    aktion = `<a class="btn btn-primary" href="${st.install_link}" target="_blank" rel="noopener">${ICON.ext}Ollama herunterladen</a>
      <button type="button" class="btn" id="ki-pruefen">${ICON.refresh}Erneut prüfen</button>`;
  } else if (!st.dienst_erreichbar) {
    zustand = `<div class="hinweis">${ICON.bell}<div>Ollama ist installiert, läuft aber nicht. Starte die Ollama-App – dann hier erneut prüfen.</div></div>`;
    aktion = `<button type="button" class="btn btn-primary" id="ki-start">${ICON.term}Ollama starten</button>
      <button type="button" class="btn" id="ki-pruefen">${ICON.refresh}Erneut prüfen</button>`;
  } else if (!st.modell_vorhanden) {
    if (dl.laeuft) {
      zustand = `<div class="ki-progress">
        <div class="ki-progress-text"><b>${esc(dl.status || "Lädt …")}</b><span>${dl.prozent ? Math.round(dl.prozent) + " %" : ""}</span></div>
        <div class="ki-bar"><span style="width:${Math.max(2, dl.prozent || 0)}%"></span></div>
        <div class="muted small">Der Download läuft im Hintergrund. Ein erneuter Klick lädt nichts doppelt.</div></div>`;
    } else {
      zustand = `${dl.fehler ? `<div class="hinweis bad">${ICON.bell}<div>Download fehlgeschlagen: ${esc(dl.fehler)}</div></div>` : ""}
        <div class="hinweis info">${ICON.doc}<div>Das Modell <b>${esc(st.modell)}</b> ist noch nicht vorhanden. Der Download ist rund <b>${esc(st.modell_groesse)}</b> groß und läuft über Ollama.</div></div>`;
      aktion = `<button type="button" class="btn btn-primary" id="ki-download">${ICON.spark}${dl.fehler ? "Erneut versuchen" : "Modell herunterladen"}</button>
        <button type="button" class="btn" id="ki-pruefen">${ICON.refresh}Erneut prüfen</button>`;
    }
  } else {
    zustand = `<div class="hinweis info">${ICON.check}<div>Ollama läuft und das Modell <b>${esc(st.modell_aktiv || st.modell)}</b> ist vorhanden.</div></div>`;
    aktion = ki_modusAktiv()
      ? `<button type="button" class="btn" id="ki-pruefen">${ICON.refresh}Erneut prüfen</button>`
      : `<button type="button" class="btn btn-primary" id="ki-aktivieren">${ICON.check}Lokal aktivieren</button>`;
  }
  return `<div class="card">
    <div class="abschnitt-kopf"><h2>Lokale Einrichtung</h2></div>
    ${zustand}
    ${aktion ? `<div class="ki-aktionen">${aktion}</div>` : ""}
    <p class="muted small" style="margin-top:12px">Nichts wird automatisch installiert oder heruntergeladen – nur nach deinem Klick. Ein vorhandenes Modell wird wiederverwendet.</p>
  </div>`;
}
function ki_modusAktiv() { return EINST.daten.ki.modus === "lokal"; }

function freigabeHtml() {
  if (EINST.freigabeFehler) {
    return `<div class="hinweis bad">${ICON.bell}<div>Prüfung fehlgeschlagen: ${esc(EINST.freigabeFehler)}</div></div>
      <button type="button" class="btn" id="fr-pruefen">${ICON.refresh}Erneut prüfen</button>`;
  }
  if (!EINST.freigabe) {
    return `<div class="hinweis info"><span class="spinner"></span><div>Prüfe Modi, Werkzeuge und Einstiege …</div></div>`;
  }
  const f = EINST.freigabe;
  const gruppen = [...new Set(f.punkte.map((p) => p.gruppe))];
  const chip = (s) => s === "ok" ? '<span class="chip ok">bereit</span>'
    : s === "fehlt" ? '<span class="chip bad">fehlt</span>'
      : '<span class="chip warn">Hinweis</span>';
  return `<div class="hinweis ${f.zaehler.fehlt ? "bad" : "info"}">${ICON.check}
      <div><b>${esc(f.fazit)}</b><br><span class="muted small">${f.zaehler.ok} bereit · ${f.zaehler.hinweis} Hinweis(e) · ${f.zaehler.fehlt} fehlt</span></div></div>
    ${gruppen.map((g) => `<div style="margin-top:12px">
      <h3 style="margin:0 0 6px;font-size:13px;letter-spacing:.04em;text-transform:uppercase;color:var(--paper-muted)">${esc(g)}</h3>
      ${f.punkte.filter((p) => p.gruppe === g).map((p) => `
        <div class="skill-zeile"><span>${esc(p.name)}</span>${chip(p.status)}</div>
        <div class="muted small" style="margin:-4px 0 8px">${esc(p.detail)}${p.naechster ? ` <b>Nächster Schritt:</b> ${esc(p.naechster)}` : ""}${p.install_link ? ` <a href="${safeUrl(p.install_link)}" target="_blank" rel="noopener">Installation ${ICON.ext}</a>` : ""}</div>`).join("")}
    </div>`).join("")}
    <div style="margin-top:10px"><button type="button" class="btn" id="fr-pruefen">${ICON.refresh}Erneut prüfen</button></div>`;
}

async function ladeFreigabe() {
  EINST.freigabeLaeuft = true;
  try {
    EINST.freigabe = await api("/api/freigabe");
    EINST.freigabeFehler = "";
  } catch (e) {
    EINST.freigabeFehler = e.message;
  } finally {
    EINST.freigabeLaeuft = false;
  }
  if (EINST.tab === "ki" && $("#einst-inhalt")) zeichneTab();
}

async function ladeKiStatus() {
  try {
    EINST.ki = await api("/api/ki/status");
    EINST.kiFehler = "";
  } catch (e) {
    EINST.kiFehler = e.message;
  }
  // Beim Verlassen der Ansicht ist #einst-inhalt weg – dann nur den Zustand
  // aktualisieren und den nächsten Abruf trotzdem planen, damit die Anzeige
  // beim Zurückkehren nicht einfriert.
  if (EINST.tab === "ki" && $("#einst-inhalt")) zeichneTab();
  planeKiStatus(!EINST.kiFehler && EINST.ki?.download?.laeuft ? 1200 : null);
}

function planeKiStatus(ms = 0) {
  clearTimeout(EINST.kiTimer);
  if (ms === null) return;
  EINST.kiTimer = setTimeout(ladeKiStatus, ms);
}

/* ---------- Ereignisse ---------- */
function verdrahte(root) {
  // Tag-Editoren
  $$("[data-tags]", root).forEach((box) => {
    const pfad = box.dataset.tags;
    const input = $("input", box);
    if (pfad === "profil.suchbegriffe") input.addEventListener("input", () => planeSuchabgleich());
    const hinzu = () => {
      const werte = input.value.split(",").map((w) => w.trim()).filter(Boolean);
      if (!werte.length) return;
      const liste = einstGet(pfad);
      werte.forEach((w) => { if (!liste.some((x) => x.toLowerCase() === w.toLowerCase())) liste.push(w); });
      einstGeaendert(pfad);
      zeichneTab();
      $(`[data-tags="${pfad}"] input`)?.focus();
    };
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === ",") { e.preventDefault(); hinzu(); }
      if (e.key === "Backspace" && !input.value && einstGet(pfad).length) {
        einstGet(pfad).pop(); einstGeaendert(pfad); zeichneTab(); $(`[data-tags="${pfad}"] input`)?.focus();
      }
    });
    input.addEventListener("blur", () => { if (input.value.trim()) hinzu(); });
    box.addEventListener("click", (e) => {
      const weg = e.target.closest("[data-tag-weg]");
      if (weg) { einstGet(pfad).splice(+weg.dataset.tagWeg, 1); einstGeaendert(pfad); zeichneTab(); }
      else if (e.target === box) input.focus();
    });
  });

  // Gewichtungstabellen
  $$("[data-gewichte]", root).forEach((box) => {
    const pfad = box.dataset.gewichte;
    const obj = () => einstGet(pfad);
    box.addEventListener("input", (e) => {
      const kw = e.target.dataset.kwPunkte;
      if (kw !== undefined && e.target.value !== "") {
        obj()[kw] = Math.max(-100, Math.min(100, Math.round(+e.target.value)));
        einstGeaendert(pfad);
      }
    });
    box.addEventListener("change", (e) => {
      const alt = e.target.dataset.kwAlt;
      if (alt === undefined) return;
      const neu = e.target.value.trim().toLowerCase();
      if (!neu || neu === alt) { e.target.value = alt; return; }
      if (neu in obj()) { toast(`„${neu}“ gibt es schon`, true); e.target.value = alt; return; }
      const umbenannt = Object.fromEntries(Object.entries(obj()).map(([k, v]) => [k === alt ? neu : k, v]));
      einstSet(pfad, umbenannt);
      zeichneTab();
    });
    box.addEventListener("click", (e) => {
      const weg = e.target.closest("[data-kw-weg]");
      if (weg) { delete obj()[weg.dataset.kwWeg]; einstGeaendert(pfad); zeichneTab(); return; }
      if (e.target.closest("[data-neu-add]")) neuesKeyword(box, pfad);
    });
    $("[data-neu-kw]", box).addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); neuesKeyword(box, pfad); } });
  });

  // Segment-Schalter (Bewerbung) und Skill-Status
  $$("[data-segment]", root).forEach((seg) => seg.addEventListener("click", (e) => {
    const b = e.target.closest("[data-wert]");
    if (!b) return;
    einstSet(seg.dataset.segment, b.dataset.wert);
    $$("button", seg).forEach((x) => x.classList.toggle("an", x === b));
  }));
  $("#sk-add", root)?.addEventListener("click", skillHinzufuegen);
  $$("#sk-name, #sk-syn", root).forEach((i) => i.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); skillHinzufuegen(); } }));
  $("#sk-status", root)?.addEventListener("click", (e) => {
    const b = e.target.closest("[data-wert]");
    if (b) $$("#sk-status button").forEach((x) => x.className = x === b ? "an" + ({ vorhanden: " ok", luecke: " bad" }[b.dataset.wert] || "") : "");
  });
  $$("[data-skill-weg]", root).forEach((b) => b.addEventListener("click", async () => {
    if (await bestaetige(`„${b.dataset.skillWeg}“ aus dem Katalog entfernen?`, "Skill entfernen")) skillEntfernen(b.dataset.kat, b.dataset.skillWeg);
  }));
  $$("[data-skill]", root).forEach((seg) => seg.addEventListener("click", (e) => {
    const b = e.target.closest("[data-wert]");
    if (!b) return;
    const skill = seg.dataset.skill;
    const st = EINST.daten.skill_status;
    st.vorhanden = st.vorhanden.filter((s) => s !== skill);
    st.weiterbildung = st.weiterbildung.filter((s) => s !== skill);
    if (b.dataset.wert !== "luecke") st[b.dataset.wert].push(skill);
    einstGeaendert("skill_status");
    zeichneTab();
  }));

  // KI-Modus und lokale Einrichtung
  $("[data-ki-modus]", root)?.addEventListener("click", (e) => {
    const b = e.target.closest("[data-wert]");
    if (!b) return;
    EINST.daten.ki.modus = b.dataset.wert;
    einstGeaendert("ki");
    if (b.dataset.wert === "lokal") {
      EINST.kiOffen = true;
      zeichneTab();
      if (!EINST.ki) ladeKiStatus();
      return;
    }
    zeichneTab();
  });
  $("#ki-oeffnen", root)?.addEventListener("click", () => {
    EINST.kiOffen = true;
    if (EINST.ki) zeichneTab(); else ladeKiStatus();
  });
  $("#ki-pruefen", root)?.addEventListener("click", () => { EINST.kiFehler = ""; ladeKiStatus(); });
  $("#fr-pruefen", root)?.addEventListener("click", () => {
    EINST.freigabe = null;
    EINST.freigabeFehler = "";
    zeichneTab();
  });
  $("#ki-start", root)?.addEventListener("click", async () => {
    const r = await sicher(() => api("/api/ki/start", {}), "Ollama gestartet");
    if (r) planeKiStatus(800);
  });
  $("#ki-download", root)?.addEventListener("click", async () => {
    const r = await sicher(() => api("/api/ki/download", {}));
    if (r) { EINST.ki = r; planeKiStatus(800); zeichneTab(); }
  });
  $("#ki-aktivieren", root)?.addEventListener("click", async () => {
    EINST.daten.ki.modus = "lokal";
    await speichereEinstellungen(false);
  });
}

function neuesKeyword(box, pfad) {
  const kw = $("[data-neu-kw]", box).value.trim().toLowerCase();
  const punkte = Math.max(-100, Math.min(100, Math.round(+$("[data-neu-punkte]", box).value || 0)));
  if (!kw) return;
  if (kw in einstGet(pfad)) { toast(`„${kw}“ gibt es schon`, true); return; }
  einstGet(pfad)[kw] = punkte;
  einstGeaendert(pfad);
  zeichneTab();
  $(`[data-gewichte="${pfad}"] [data-neu-kw]`)?.focus();
}

/* ---------- Live-Vorschau ---------- */
function planeScoringVorschau(ms = 600) {
  clearTimeout(EINST.vorschauTimer);
  EINST.vorschauTimer = setTimeout(holeVorschau, ms);
}

async function holeVorschau() {
  if (EINST.vorschauLaeuft) { planeScoringVorschau(300); return; }
  EINST.vorschauLaeuft = true;
  const box = $("#vorschau-box");
  if (box) box.style.opacity = ".6";
  try {
    EINST.vorschau = await api("/api/einstellungen/vorschau", { score_regeln: EINST.daten.score_regeln, praeferenzen: EINST.daten.praeferenzen });
  } catch (e) {
    toast(e.message, true);
  } finally {
    EINST.vorschauLaeuft = false;
    zeichneScoringVorschau();
  }
}

function deltaChip(alt, neu) {
  const d = neu - alt;
  return d ? `<span class="delta ${d > 0 ? "plus" : "minus"}">${d > 0 ? "+" : ""}${d}</span>` : "";
}

function vorschauZeile(j) {
  return `<div class="zeile" title="${esc(j.gruende.join(" · "))}">
    <div class="score ${scoreKlasse(j.score)}">${j.score}</div>
    <div class="zeile-main"><div class="zeile-titel">${esc(j.titel)}</div>
      <div class="zeile-meta"><span>${esc(j.firma)}</span>${j.neu ? '<span class="chip neu">NEU</span>' : ""}</div></div>
    ${deltaChip(j.alt, j.score)}
  </div>`;
}

function zeichneScoringVorschau() {
  const box = $("#vorschau-box");
  if (!box) return;
  box.style.opacity = "";
  const v = EINST.vorschau;
  if (!v) { box.innerHTML = '<div class="card leer">Berechne Vorschau …</div>'; return; }
  box.innerHTML = `
    <div class="card">
      <div class="abschnitt-kopf"><h2>Deine neuen Top-Treffer</h2></div>
      <p class="abschnitt-text">So sähe deine Liste mit diesen Regeln aus – verglichen mit den gespeicherten Regeln. Noch nichts ist übernommen.</p>
      <div class="vorschau-zahlen">
        <div class="vz"><div class="muted small">Stellen mit Score ≥ 50</div>
          <b>${v.top_nachher}</b> <span class="pfeil">vorher ${v.top_vorher}</span></div>
        <div class="vz"><div class="muted small">Ausgeschlossen</div>
          <b>${v.ausgeschlossen}</b> <span class="pfeil">vorher ${v.ausgeschlossen_vorher}</span></div>
      </div>
      <div class="liste vorschau-liste">${v.top.map(vorschauZeile).join("")}</div>
      ${v.aufsteiger.length ? `<div class="vorschau-titel">Größte Aufsteiger</div><div class="liste vorschau-liste">${v.aufsteiger.map(vorschauZeile).join("")}</div>` : ""}
      ${v.absteiger.length ? `<div class="vorschau-titel">Größte Absteiger</div><div class="liste vorschau-liste">${v.absteiger.map(vorschauZeile).join("")}</div>` : ""}
      <div class="einst-fuss">
        <span class="muted small" style="margin-right:auto">Basis: ${v.gesamt} Stellen aus dem letzten Lauf</span>
        <button class="btn btn-primary" id="vorschau-uebernehmen">Speichern & neu bewerten</button>
      </div>
    </div>`;
  $("#vorschau-uebernehmen").onclick = () => speichereEinstellungen(true);
}

function suchabgleichDaten() {
  return { profil: EINST.daten.profil, score_regeln: EINST.daten.score_regeln,
    praeferenzen: EINST.daten.praeferenzen,
    eingabe: $('[data-tags="profil.suchbegriffe"] input')?.value.trim() || "" };
}

function planeSuchabgleich(ms = 220) {
  clearTimeout(EINST.suchabgleichTimer);
  if (!$("#suchprofil-abgleich")) return;
  EINST.suchabgleichLauf++;
  EINST.suchabgleichTimer = setTimeout(holeSuchabgleich, ms);
}

async function holeSuchabgleich() {
  const box = $("#suchprofil-abgleich");
  if (!box || !EINST.daten) return;
  const daten = suchabgleichDaten();
  const stand = JSON.stringify(daten);
  const lauf = ++EINST.suchabgleichLauf;
  if (stand === EINST.suchabgleichStand && EINST.suchabgleich) {
    zeichneSuchabgleich(EINST.suchabgleich);
    return;
  }
  if (!box.innerHTML) box.innerHTML = '<p class="muted small">Suchprofil wird abgeglichen …</p>';
  try {
    const r = await api("/api/einstellungen/suchprofil_abgleich", daten);
    if (lauf !== EINST.suchabgleichLauf || stand !== JSON.stringify(suchabgleichDaten())) return;
    EINST.suchabgleich = r;
    EINST.suchabgleichStand = stand;
    zeichneSuchabgleich(r);
  } catch (e) {
    if (lauf === EINST.suchabgleichLauf && $("#suchprofil-abgleich")) $("#suchprofil-abgleich").textContent = e.message;
  }
}

function zeichneSuchabgleich(r) {
  const box = $("#suchprofil-abgleich");
  if (!box) return;
  const { vorschlaege: v } = r;
  const profil = EINST.daten.profil;
  if (v.remote_ausgeschlossen && profil.remote_suche) {
    profil.remote_suche = false;
    einstGeaendert("profil.remote_suche");
    const schalter = $('[data-bool="profil.remote_suche"]');
    if (schalter) schalter.checked = false;
  }
  const remoteSchalter = $('[data-bool="profil.remote_suche"]');
  if (remoteSchalter) remoteSchalter.disabled = v.remote_ausgeschlossen;
  const konflikte = [...r.konflikte.filter(k => k.typ !== "remote"), ...r.eingabe_konflikte,
    ...r.remote_ausschluesse];
  const suchTab = EINST.tab === "suchprofil";
  const neuerUmkreis = v.umkreis_km !== profil.umkreis_km;
  const orte = v.orte.filter(ort => ort.toLocaleLowerCase() !== profil.ort.toLocaleLowerCase());
  box.innerHTML = `
    <div class="abschnitt-kopf"><h2>${suchTab ? "Abgleich mit Scoring" : "Abgleich mit Suchprofil"}</h2></div>
    ${v.remote_ausgeschlossen ? '<p class="small">Remote ist ausgeschlossen. Die bundesweite Suche ist deaktiviert, Himalayas wird beim Suchlauf übersprungen.</p>' : ""}
    ${konflikte.length ? `<div class="liste">${konflikte.map((k, i) => `<div class="zeile suchkonflikt">
      <div class="zeile-main"><div class="zeile-titel">${esc(k.suchbegriff)}</div><div class="zeile-meta">${esc(k.begriff)} · ${k.wert === "ausschluss" ? "Ausschluss" : `Abwertung (${k.wert} Punkte)`}</div></div>
      ${k.typ !== "remote" ? `<button type="button" class="btn btn-sm" data-such-weg="${i}">Nicht suchen</button>` : ""}
      <button type="button" class="btn btn-sm" data-such-aufheben="${i}">${k.wert === "ausschluss" ? "Ausschluss aufheben" : "Abwertung aufheben"}</button></div>`).join("")}</div>` : '<p class="muted small">Keine Konflikte mit den aktiven Regeln gefunden.</p>'}
    ${suchTab ? `
      ${v.suchbegriffe.length ? `<h3>Vorgeschlagene Suchbegriffe</h3><div class="tags">${v.suchbegriffe.map((wort, i) => `<button type="button" class="btn btn-sm" data-such-vorschlag="${i}">${ICON.plus}${esc(wort)}</button>`).join("")}</div>` : ""}
      ${orte.length || neuerUmkreis ? `<h3>Standort aus dem Scoring</h3><div class="tags">${orte.map((ort, i) => `<button type="button" class="btn btn-sm" data-such-ort="${i}">${esc(ort)} · ${v.umkreis_km} km</button>`).join("")}${neuerUmkreis ? `<button type="button" class="btn btn-sm" id="such-umkreis">Umkreis ${v.umkreis_km} km übernehmen</button>` : ""}</div>` : ""}
      ${v.zusammengefasst.length < profil.suchbegriffe.length ? `<p class="small muted">Ähnliche Rollen werden beim Suchlauf zu ${v.zusammengefasst.length} Abfragen zusammengefasst.</p><button type="button" class="btn btn-sm" id="such-zusammenfassen">Suchbegriffe zusammenfassen</button>` : ""}` : ""}`;
  const aktualisieren = () => {
    const eingabe = $('[data-tags="profil.suchbegriffe"] input')?.value || "";
    einstGeaendert("profil.suchbegriffe");
    zeichneTab();
    const neuesFeld = $('[data-tags="profil.suchbegriffe"] input');
    if (neuesFeld && eingabe) neuesFeld.value = eingabe;
  };
  // Klicks auf die Entscheidungen sollen eine noch nicht bestätigte Eingabe
  // nicht durch den Blur-Handler des Tag-Editors automatisch übernehmen.
  $$("button", box).forEach(btn => btn.addEventListener("mousedown", e => e.preventDefault()));
  const gueltig = () => {
    if (r !== EINST.suchabgleich) return false;
    const aktuell = JSON.stringify(suchabgleichDaten());
    return aktuell === EINST.suchabgleichStand;
  };
  $$('[data-such-weg]', box).forEach(btn => btn.onclick = () => {
    if (!gueltig()) return;
    const k = konflikte[Number(btn.dataset.suchWeg)];
    profil.suchbegriffe = profil.suchbegriffe.filter(wort => wort !== k.suchbegriff);
    const eingabe = $('[data-tags="profil.suchbegriffe"] input');
    if (eingabe && eingabe.value.trim() === k.suchbegriff) eingabe.value = "";
    aktualisieren();
  });
  $$('[data-such-aufheben]', box).forEach(btn => btn.onclick = () => {
    if (!gueltig()) return;
    const k = konflikte[Number(btn.dataset.suchAufheben)];
    const gruppe = k.pfad.reduce((obj, teil) => obj[teil], EINST.daten);
    const namen = Array.isArray(gruppe) ? gruppe : Object.keys(gruppe);
    const name = namen.find(wort => wort === k.begriff || (k.pfad[0] === "score_regeln" && wort.toLowerCase() === k.begriff.toLowerCase()));
    if (name === undefined) return;
    if (Array.isArray(gruppe)) gruppe.splice(gruppe.indexOf(name), 1);
    else {
      Object.defineProperty(gruppe, name, {value: 0, writable: true, enumerable: true, configurable: true});
      if (k.pfad[0] === "praeferenzen") delete EINST.daten.praeferenzen.handwerte[k.pfad.at(-1)]?.[name];
    }
    const eingabe = $('[data-tags="profil.suchbegriffe"] input');
    if (eingabe && eingabe.value.trim() === k.suchbegriff) {
      if (!profil.suchbegriffe.includes(k.suchbegriff)) profil.suchbegriffe.push(k.suchbegriff);
      eingabe.value = "";
    }
    einstGeaendert(k.pfad[0]);
    aktualisieren();
  });
  $$('[data-such-vorschlag]', box).forEach(btn => btn.onclick = () => {
    if (!gueltig()) return;
    profil.suchbegriffe.push(v.suchbegriffe[Number(btn.dataset.suchVorschlag)]);
    aktualisieren();
  });
  $$('[data-such-ort]', box).forEach(btn => btn.onclick = () => {
    if (!gueltig()) return;
    profil.ort = orte[Number(btn.dataset.suchOrt)];
    profil.umkreis_km = v.umkreis_km;
    aktualisieren();
  });
  if ($("#such-umkreis")) $("#such-umkreis").onclick = () => {
    if (!gueltig()) return;
    profil.umkreis_km = v.umkreis_km;
    aktualisieren();
  };
  if ($("#such-zusammenfassen")) $("#such-zusammenfassen").onclick = () => {
    if (!gueltig()) return;
    profil.suchbegriffe = [...v.zusammengefasst];
    aktualisieren();
  };
}

function scoringPruefungStand() {
  return JSON.stringify({ score_regeln: EINST.daten.score_regeln, praeferenzen: EINST.daten.praeferenzen });
}

function scoringPruefungAktualisieren() {
  EINST.pruefungLauf++;
  EINST.pruefungLaeuft = false;
  EINST.pruefung = null;
  EINST.pruefungStand = "";
  EINST.pruefungFehler = "";
  EINST.urteile = {};
}

async function holeScoringPruefung() {
  if (EINST.pruefungLaeuft) return;
  const stand = scoringPruefungStand();
  const lauf = ++EINST.pruefungLauf;
  EINST.pruefungLaeuft = true;
  EINST.pruefungFehler = "";
  zeichneScoringPruefung();
  try {
    const urteile = Object.fromEntries((EINST.pruefung?.stichprobe || []).filter(j => Object.hasOwn(EINST.urteile, j.key)).map(j => [j.key, EINST.urteile[j.key]]));
    const daten = { ...JSON.parse(stand), urteile };
    const ergebnis = await api("/api/einstellungen/scoring_pruefung", daten);
    if (lauf === EINST.pruefungLauf && stand === scoringPruefungStand()) {
      EINST.pruefung = ergebnis;
      EINST.pruefungStand = stand;
      EINST.urteile = Object.fromEntries(ergebnis.stichprobe.filter(j => Object.hasOwn(urteile, j.key)).map(j => [j.key, urteile[j.key]]));
    }
  } catch (e) {
    if (lauf === EINST.pruefungLauf) EINST.pruefungFehler = e.message;
  } finally {
    if (lauf === EINST.pruefungLauf) {
      EINST.pruefungLaeuft = false;
      zeichneScoringPruefung();
    }
  }
}

function zeichneScoringPruefung() {
  const box = $("#scoring-pruefung");
  if (!box || !EINST.daten) return;
  const p = EINST.pruefungStand === scoringPruefungStand() ? EINST.pruefung : null;
  const laeuft = EINST.pruefungLaeuft;
  const v = p?.vorschlag;
  const anzahl = p?.stichprobe.filter(j => Object.hasOwn(EINST.urteile, j.key)).length || 0;
  box.innerHTML = `
    <div class="abschnitt-kopf"><h2>Scoring-Prüflauf</h2>
      <button type="button" class="btn" id="prueflauf-start" ${laeuft ? "disabled" : ""}>${laeuft ? "Prüfe …" : "Jetzt prüfen"}</button></div>
    <p class="abschnitt-text">Prüft die Regeln anhand der vorhandenen Stellen. Deine Einstellungen ändern sich erst beim Speichern.</p>
    ${EINST.pruefungFehler ? `<p role="alert" class="muted">${esc(EINST.pruefungFehler)}</p>` : ""}
    ${p ? `<p class="muted small">${p.gesamt} Stellen · ${p.hinweise.length} Hinweise</p>
      ${p.hinweise.length ? `<details ${p.hinweise.length <= 6 ? "open" : ""}><summary>Hinweise anzeigen</summary><ul class="small">${p.hinweise.map(h => `<li>${esc(h.text)}</li>`).join("")}</ul></details>` : `<p>${p.gesamt ? "Keine Auffälligkeiten gefunden." : "Starte zuerst eine Stellensuche."}</p>`}
      ${p.stichprobe.length ? `<h3>Stichprobe</h3>
        <p class="small muted">Bewerte Stellen aus verschiedenen Score-Bereichen. Der Prüflauf vergleicht deine Urteile mit der Schwelle von 50 Punkten.</p>
        <div class="liste">${p.stichprobe.map((j, i) => `<div class="zeile prueflauf-stelle">
          <div class="score ${scoreKlasse(j.score)}">${j.score < 0 ? "–" : j.score}</div>
          <div class="zeile-main"><div class="zeile-titel">${esc(j.titel)}</div><div class="zeile-meta">${esc(j.firma)}${j.score < 0 ? " · aussortiert" : ""}</div></div>
          <select class="input" data-urteil="${i}" aria-label="Passt ${esc(j.titel)} bei ${esc(j.firma)}?" ${laeuft ? "disabled" : ""}>
            <option value="" ${!Object.hasOwn(EINST.urteile, j.key) ? "selected" : ""}>Offen</option>
            <option value="ja" ${EINST.urteile[j.key] === true ? "selected" : ""}>Passt</option>
            <option value="nein" ${EINST.urteile[j.key] === false ? "selected" : ""}>Passt nicht</option>
          </select></div>`).join("")}</div>
        <div class="einst-fuss"><span class="muted small" id="prueflauf-anzahl">${anzahl} von ${p.stichprobe.length} bewertet</span>
        <button type="button" class="btn" id="prueflauf-stichprobe" ${laeuft || !anzahl ? "disabled" : ""}>Stichprobe auswerten</button></div>` : ""}
      ${v ? `<div id="prueflauf-vorschlag"><h3>Änderungsvorschlag</h3><p>${esc(v.label)}: ${esc(String(v.alt))} → ${v.alt === "ausschluss" ? "Ausschluss aufheben" : esc(String(v.neu))}</p>
        <p class="small muted">Abweichungen von deinen Urteilen: ${v.fehler_vorher} → ${v.fehler_nachher}</p>
        <div class="liste vorschau-liste">${v.vergleich.map(j => `<div class="zeile"><div class="zeile-main">${esc(j.titel)}<div class="zeile-meta">${j.passt ? "Passt" : "Passt nicht"} · ${j.alt < 0 ? "aussortiert" : j.alt} → ${j.score < 0 ? "aussortiert" : j.score}</div></div></div>`).join("")}</div>
        <button type="button" class="btn" id="prueflauf-uebernehmen" ${laeuft ? "disabled" : ""}>In die Änderungsvorschau übernehmen</button></div>` : p.bewertet ? `<p class="small muted" id="prueflauf-vorschlag">Für diese Urteile wurde keine verbessernde Einzeländerung gefunden.</p>` : ""}
      ` : `<p class="small muted">${laeuft ? "Stellen werden geprüft …" : "Prüfe die aktuellen Regeln."}</p>`}`;
  $("#prueflauf-start").onclick = () => holeScoringPruefung();
  if (!p) return;
  $$("[data-urteil]", box).forEach(select => select.onchange = () => {
    const key = p.stichprobe[Number(select.dataset.urteil)].key;
    if (select.value) EINST.urteile[key] = select.value === "ja";
    else delete EINST.urteile[key];
    const n = p.stichprobe.filter(j => Object.hasOwn(EINST.urteile, j.key)).length;
    $("#prueflauf-anzahl").textContent = `${n} von ${p.stichprobe.length} bewertet`;
    $("#prueflauf-stichprobe").disabled = !n;
    p.vorschlag = null;
    p.bewertet = 0;
    $("#prueflauf-vorschlag")?.remove();
  });
  if ($("#prueflauf-stichprobe")) $("#prueflauf-stichprobe").onclick = () => {
    EINST.urteile = Object.fromEntries(p.stichprobe.filter(j => Object.hasOwn(EINST.urteile, j.key)).map(j => [j.key, EINST.urteile[j.key]]));
    holeScoringPruefung();
  };
  if (v && $("#prueflauf-uebernehmen")) $("#prueflauf-uebernehmen").onclick = () => {
    if (EINST.pruefungStand !== scoringPruefungStand()) return;
    const { praeferenzen, ...score_regeln } = v.regeln;
    EINST.daten.praeferenzen = praeferenzen;
    EINST.daten.score_regeln = score_regeln;
    scoringPruefungAktualisieren();
    einstGeaendert("score_regeln");
    zeichneTab();
  };
}

VIEWS.einstellungen = renderEinstellungen;
