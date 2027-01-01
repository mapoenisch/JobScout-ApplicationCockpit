/* JobScout Cockpit – Stellenanalyse: Lebenslauf-Bibliothek, Analyse-Ebene,
   CV-Vergleich, Vorschläge, Anschreiben, Abschluss.
   Nutzt Helfer aus app.js ($, $$, esc, api, sicher, toast, dialog, ICON)
   und lebenslauf.js (CV, ladeCv, cvDokument, alsBase64). */
"use strict";

const AN = {
  uebersicht: null, fall: null, tracker: null, tab: "analysen", schritt: 0,
  vergleichWahl: new Set(), cvCache: {}, vorschauCv: "", vorschauTab: "cv",
  cvTab: "vorschlaege", busy: "", fehler: "", saveTimer: null, cvZoom: 1,
  mappeQuellen: null, unterlagenWahl: new Set(),
  flushPromise: null, stelleSavePromise: null, cvSavePromise: null, briefSavePromise: null,
  stelleDirty: false, stelleBasis: null, cvDirty: false, briefDirty: false,
  fallRouteSeq: 0, entwuerfe: new Map(), erzwungenHash: null,
  saveFehler: false, restoredDraft: false,
  laufendeAktionen: new Map(), veraltetFaelle: new Set(), ki: null,
};

/* Aktiver KI-Modus für Hinweise und Formulierungen. */
const anKi = () => AN.ki || AN.uebersicht?.ki || { modus: "claude" };
const anKiName = () => {
  const m = anKi().modus || "claude";
  if (m === "lokal") return "Die lokale KI";
  return typeof kiName === "function" ? kiName(m) : "Der KI-Agent";
};
function anKiHinweis() {
  const k = anKi();
  if (k.modus === "aus") {
    return `<div class="hinweis">${ICON.bell}<div>Der KI-Modus ist <b>aus</b>: Wähle „Manuell vorbereiten“ bei der Stelle, um Lebenslauf und Anschreiben selbst zu bearbeiten. Unter <a href="#einstellungen?tab=ki">Einstellungen → KI</a> lässt sich ein Modus wählen.</div></div>`;
  }
  if (k.modus === "handoff") {
    return `<div class="hinweis info">${ICON.doc}<div>Der Übergabe-Modus ist aktiv: Bei KI-Aktionen erzeugt JobScout fertige Prompts unter <code>.cockpit/</code> für Antigravity oder andere IDE-Agenten.</div></div>`;
  }
  if (k.modus === "lokal" && !k.lokal_bereit) {
    return `<div class="hinweis">${ICON.bell}<div>Der lokale KI-Modus ist gewählt, aber Ollama oder das Modell ist noch nicht bereit. Unter <a href="#einstellungen?tab=ki">Einstellungen → KI</a> einrichten oder unter Einstellungen → KI einen anderen Modus wählen.</div></div>`;
  }
  return "";
}

const AN_SCHRITTE = [
  ["stelle", "Stelle"], ["analyse", "Analyse"], ["vergleich", "Vergleich"],
  ["lebenslauf", "Lebenslauf"], ["anschreiben", "Anschreiben"], ["abschluss", "Abschluss"],
];
const AN_QUELLE = { pdf: "PDF-Anzeige", suche: "Automatische Suche", text: "Eingefügter Text", eigene: "Eigene Stelle" };
const AN_ICON = {
  upload: '<svg viewBox="0 0 24 24"><path d="M12 15V3M7 8l5-5 5 5"/><path d="M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/></svg>',
  check: '<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
  x: '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>',
  undo: '<svg viewBox="0 0 24 24"><path d="M9 14L4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/></svg>',
  chart: '<svg viewBox="0 0 24 24"><path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/></svg>',
  back: '<svg viewBox="0 0 24 24"><path d="M15 6l-6 6 6 6"/></svg>',
  dl: '<svg viewBox="0 0 24 24"><path d="M12 3v12M7 10l5 5 5-5"/><path d="M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/></svg>',
};

const anUrl = (pfad) => `/api/analyse/download?pfad=${encodeURIComponent(pfad)}`;
const anTage = (iso) => (iso ? fmtDatum(iso) : "");

/* ---------- Daten ---------- */
async function anLadeUebersicht() {
  try {
    AN.uebersicht = await api("/api/analyse");
    return { ok: true };
  } catch (e) {
    return { ok: false, fehler: e.message || "Analyse konnte nicht geladen werden" };
  }
}

const ENTWURF_KEY = (fallId) => `jobscout_an_entwurf_${fallId}`;

function entwurfLaden(fallId) {
  if (AN.entwuerfe.has(fallId)) return AN.entwuerfe.get(fallId);
  try {
    const roh = sessionStorage.getItem(ENTWURF_KEY(fallId));
    if (!roh) return null;
    const daten = JSON.parse(roh);
    if (daten && typeof daten === "object") { AN.entwuerfe.set(fallId, daten); return daten; }
  } catch {}
  return null;
}

function entwurfMerken(fallId, feld, wert) {
  const aktuell = { ...(entwurfLaden(fallId) || {}), [feld]: wert, zeit: Date.now() };
  AN.entwuerfe.set(fallId, aktuell);
  try { sessionStorage.setItem(ENTWURF_KEY(fallId), JSON.stringify(aktuell)); } catch {}
}

function entwurfLoeschen(fallId, feld = null) {
  const aktuell = entwurfLaden(fallId);
  if (!aktuell) return;
  if (!feld) {
    AN.entwuerfe.delete(fallId);
    try { sessionStorage.removeItem(ENTWURF_KEY(fallId)); } catch {}
    return;
  }
  const rest = { ...aktuell };
  delete rest[feld];
  if (!rest.stelle && !rest.cv && rest.anschreiben === undefined) {
    entwurfLoeschen(fallId, null);
  } else {
    AN.entwuerfe.set(fallId, rest);
    try { sessionStorage.setItem(ENTWURF_KEY(fallId), JSON.stringify(rest)); } catch {}
  }
}

function entwurfSchnappschuss(f) {
  if (!f) return;
  if (AN.stelleDirty) {
    const firmaEl = $("#an-firma")?.dataset.fallId === f.id ? $("#an-firma") : null;
    const textEl = $("#an-text-feld")?.dataset.fallId === f.id ? $("#an-text-feld") : null;
    entwurfMerken(f.id, "stelle", {
      firma: firmaEl ? firmaEl.value : (f.firma || ""),
      text: textEl ? textEl.value : (f.text || ""),
    });
  }
  if (AN.cvDirty && f.cv) entwurfMerken(f.id, "cv", JSON.parse(JSON.stringify(f.cv)));
  if (AN.briefDirty) {
    const feld = $("#an-brief")?.dataset.fallId === f.id ? $("#an-brief") : null;
    entwurfMerken(f.id, "anschreiben", feld ? feld.value : (f.anschreiben?.text ?? ""));
  }
}

async function anLadeFall(id) {
  try {
    const d = await api(`/api/analyse/fall?id=${encodeURIComponent(id)}`);
    return { ok: true, data: d };
  } catch (e) {
    return { ok: false, fehler: e.message || "Analyse konnte nicht geladen werden" };
  }
}

function anQuery() {
  const q = (location.hash.split("?")[1] || "");
  return Object.fromEntries(new URLSearchParams(q));
}

async function anFlushSpeichern() {
  if (AN.flushPromise) return AN.flushPromise;
  clearTimeout(AN.saveTimer);
  clearTimeout(AN.rechtsTimer);
  AN.flushPromise = (async () => {
    let ok = true;
    if (AN.stelleDirty || AN.stelleSavePromise) ok = (await stelleJetztSpeichern()) && ok;
    if (AN.cvDirty || AN.cvSavePromise) ok = (await cvJetztSpeichern()) && ok;
    if (AN.briefDirty || AN.briefSavePromise) ok = (await briefSpeichern()) && ok;
    return ok;
  })();
  try {
    return await AN.flushPromise;
  } finally {
    AN.flushPromise = null;
  }
}

function anIstAktiv(fallId, routeSeq = AN.fallRouteSeq) {
  return AN.fall?.id === fallId
    && routeSeq === state.routeSeq
    && anQuery().fall === fallId
    && (location.hash || "").startsWith("#analyse");
}

function anHatUngespeicherteAenderung() {
  return !!(AN.fall && anIstAktiv(AN.fall.id) && (AN.stelleDirty || AN.cvDirty || AN.briefDirty || entwurfLaden(AN.fall.id)));
}

/* ================================================================
   EINSTIEG / ÜBERSICHT
   ================================================================ */
async function renderAnalyse(reqId = state.routeSeq) {
  const altFall = AN.fall;
  const altName = altFall?.titel || altFall?.firma || "Analyse";
  const flushOk = await anFlushSpeichern();
  if (reqId !== state.routeSeq) return;
  const q = anQuery();
  if (!flushOk && altFall && altFall.id !== q.fall) {
    toast(`Speichern fehlgeschlagen – Entwurf für „${altName}“ lokal gesichert`, true, {
      label: "Öffnen",
      fn: () => { location.hash = `#analyse?fall=${encodeURIComponent(altFall.id)}`; },
    });
  }
  if (q.fall) return renderFall(q.fall, reqId);
  if (q.tab === "cvs" || q.tab === "analysen") AN.tab = q.tab;
  AN.fall = null;
  AN.tracker = null;
  AN.ki = null;
  AN.stelleDirty = false;
  AN.stelleBasis = null;
  AN.cvDirty = false;
  AN.briefDirty = false;
  AN.fallRouteSeq = 0;
  setHeader("Analyse", "Stellen verstehen, Lebenslauf anpassen, Anschreiben erstellen",
    `<button class="btn" id="an-text">${ICON.doc}Text einfügen</button>
     <button class="btn btn-primary" id="an-pdf">${AN_ICON.upload}Stellenanzeige hochladen</button>`);
  $("#an-pdf").addEventListener("click", () => anzeigeDialog("pdf"));
  $("#an-text").addEventListener("click", () => anzeigeDialog("text"));
  const res = await anLadeUebersicht();
  if (reqId !== state.routeSeq) return;
  if (!res.ok) {
    $("#view").innerHTML = `<div class="card leer" role="alert">
      <b>Analysen konnten nicht geladen werden.</b><br>
      <span class="muted">${esc(res.fehler)}</span>
      <div style="margin-top:14px"><button type="button" class="btn btn-primary" id="an-retry">Erneut laden</button></div>
    </div>`;
    $("#an-retry").addEventListener("click", () => renderAnalyse());
    return;
  }
  zeichneUebersicht();
}

function zeichneUebersicht() {
  const u = AN.uebersicht;
  setHeader("Analyse", "Stellen verstehen, Lebenslauf anpassen, Anschreiben erstellen",
    `<button class="btn" id="an-text">${ICON.doc}Text einfügen</button>
     <button class="btn btn-primary" id="an-pdf">${AN_ICON.upload}Stellenanzeige hochladen</button>`);
  $("#view").innerHTML = `
    <div class="tabs" role="tablist" aria-label="Analyse-Bereiche">
      <button class="tab ${AN.tab === "analysen" ? "active" : ""}" id="an-tab-analysen" data-antab="analysen" role="tab" aria-selected="${AN.tab === "analysen"}" aria-controls="an-inhalt" tabindex="${AN.tab === "analysen" ? "0" : "-1"}">Analysen (${u.faelle.length})</button>
      <button class="tab ${AN.tab === "cvs" ? "active" : ""}" id="an-tab-cvs" data-antab="cvs" role="tab" aria-selected="${AN.tab === "cvs"}" aria-controls="an-inhalt" tabindex="${AN.tab === "cvs" ? "0" : "-1"}">Meine Lebensläufe (${u.cvs.length}/${u.max_cvs})</button>
    </div>
    ${anKiHinweis()}
    <div id="an-inhalt" role="tabpanel" aria-labelledby="an-tab-${AN.tab}"></div>`;
  $$("[data-antab]").forEach((b) => b.addEventListener("click", () => {
    AN.tab = b.dataset.antab;
    history.replaceState(null, "", `#analyse${AN.tab === "cvs" ? "?tab=cvs" : ""}`);
    zeichneUebersicht();
  }));
  tabTastatur($(".tabs"), "[data-antab]");
  $("#an-pdf").addEventListener("click", () => anzeigeDialog("pdf"));
  $("#an-text").addEventListener("click", () => anzeigeDialog("text"));
  AN.tab === "cvs" ? zeichneCvBibliothek() : zeichneFallListe();
}

function zeichneFallListe() {
  const u = AN.uebersicht;
  $("#an-inhalt").innerHTML = u.faelle.length ? `<div class="an-karten">${u.faelle.map((f) => `
    <div class="card an-fall">
      <div class="an-fall-kopf">
        <div>
          <div class="zeile-titel"><a class="an-fall-link" href="#analyse?fall=${encodeURIComponent(f.id)}">${esc(f.titel)}</a></div>
          <div class="muted small">${esc(f.firma || "Firma noch unbekannt")}</div>
        </div>
        <button type="button" class="btn btn-sm btn-danger an-fall-del" data-fall-loeschen="${f.id}" title="Analyse löschen" aria-label="Analyse löschen: ${esc(f.titel)}">${ICON.trash}</button>
      </div>
      <div class="an-bar"><i style="--wert:${f.fortschritt}"></i></div>
      <div class="an-fall-fuss">
        <span class="chip">${esc(AN_QUELLE[f.quelle] || f.quelle)}</span>
        <span class="chip info">${f.manuell ? "Manuell" : "Schritt " + (f.schritt + 1)} · ${AN_SCHRITTE[f.schritt][1]}</span>
        ${f.score != null ? `<span class="chip ok">CV-Passung ${f.score}</span>` : ""}
        ${entwurfLaden(f.id) ? `<span class="chip warn">Lokaler Entwurf</span>` : ""}
        <span class="muted small" style="margin-left:auto">${anTage(f.aktualisiert)}</span>
      </div>
    </div>`).join("")}</div>` : `
    <div class="card leer">
      <b>Noch keine Analyse.</b><br>
      Lade eine Stellenanzeige hoch (PDF, Word, Markdown oder Bild), füge einen Anzeigentext ein oder klicke bei einer Stelle aus der automatischen Suche auf <i>Analysieren</i>.
      <div style="margin-top:14px"><a class="btn btn-soft" href="#stellen">Zu den Stellen</a></div>
    </div>`;
  $$("[data-fall-loeschen]").forEach((b) => b.addEventListener("click", async () => {
    const seq = state.routeSeq;
    if (!(await bestaetige("Diese Analyse samt Lebenslauf-Anpassung und Anschreiben löschen?", "Analyse löschen", "Löschen"))) return;
    if (await sicher(() => api("/api/analyse/fall/loeschen", { id: b.dataset.fallLoeschen }), "Analyse gelöscht")) {
      if (seq !== state.routeSeq || !(location.hash || "").startsWith("#analyse") || anQuery().fall) return;
      const res = await anLadeUebersicht();
      if (!res.ok || seq !== state.routeSeq || !(location.hash || "").startsWith("#analyse") || anQuery().fall) return;
      zeichneUebersicht();
    }
  }));
}

/* ---------- Lebenslauf-Bibliothek ---------- */
function zeichneCvBibliothek() {
  const u = AN.uebersicht;
  const voll = u.cvs.length >= u.max_cvs;
  $("#an-inhalt").innerHTML = `
    <div class="card" style="margin-bottom:16px">
      <div class="card-head"><h2>Lebensläufe hochladen</h2><div class="spacer"></div>
        <span class="chip ${voll ? "warn" : ""}">${u.cvs.length} / ${u.max_cvs} belegt</span></div>
      <p class="muted" style="margin:0 0 12px">Lege bis zu ${u.max_cvs} Lebenslauf-Varianten an (z. B. „Vertrieb“, „RevOps“, „Quereinstieg“). In einer Analyse stellst du bis zu ${u.max_vergleich} davon der Stelle gegenüber.</p>
      ${(typeof istCliModus === "function" && istCliModus(anKi().modus) && ((typeof kiAgent === "function" ? kiAgent(anKi().modus)?.installiert : undefined) === false || (anKi().modus === "claude" && !u.claude))) ? `<div class="hinweis">${ICON.bell}<div>${esc(anKiName())} wurde nicht gefunden – das Auslesen hochgeladener Dateien braucht einen aktiven KI-Agenten oder <b>Lokal</b>.</div></div>` : ""}
      <div class="an-cv-aktion">
        <label class="dropzone" id="an-cv-drop" ${voll ? 'style="opacity:.5;pointer-events:none"' : ""}>${AN_ICON.upload}<span><b>PDF, Word, Markdown oder Bild hierher ziehen</b> oder klicken</span>
          <input type="file" id="an-cv-datei" class="dropzone-input" accept="application/pdf,.pdf,.docx,.doc,.md,.txt,.png,.jpg,.jpeg" multiple ${voll ? "disabled" : ""}></label>
        <button type="button" class="btn btn-soft" id="an-cv-master" ${voll || !u.master_vorhanden ? "disabled" : ""} title="${u.master_vorhanden ? "" : "Im Lebenslauf-Editor ist noch nichts hinterlegt"}">Master-Lebenslauf aus dem Editor übernehmen</button>
      </div>
      <div id="an-cv-status"></div>
    </div>
    ${u.cvs.length ? `<div class="an-karten">${u.cvs.map(cvKarte).join("")}</div>` : `<div class="card leer">Noch kein Lebenslauf in der Bibliothek.</div>`}`;
  const drop = $("#an-cv-drop");
  $("#an-cv-datei").addEventListener("change", (e) => cvHochladen([...e.target.files]));
  drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("aktiv"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("aktiv"));
  drop.addEventListener("drop", (e) => { e.preventDefault(); drop.classList.remove("aktiv"); cvHochladen([...e.dataTransfer.files]); });
  $("#an-cv-master").addEventListener("click", async () => {
    const seq = state.routeSeq;
    const r = await sicher(() => api("/api/analyse/cv/hinzufuegen", { master: true, name: "Master-Lebenslauf" }), "Master-Lebenslauf übernommen");
    if (r) {
      if (seq !== state.routeSeq || !(location.hash || "").startsWith("#analyse") || anQuery().fall) return;
      const res = await anLadeUebersicht();
      if (res.ok && seq === state.routeSeq && (location.hash || "").startsWith("#analyse") && !anQuery().fall) zeichneUebersicht();
    }
  });
  $$("[data-cv-ansehen]").forEach((b) => b.addEventListener("click", () => cvAnsehen(b.dataset.cvAnsehen)));
  $$("[data-cv-name]").forEach((b) => b.addEventListener("click", () => cvUmbenennen(b.dataset.cvName)));
  $$("[data-cv-loeschen]").forEach((b) => b.addEventListener("click", async () => {
    const seq = state.routeSeq;
    const c = u.cvs.find((x) => x.id === b.dataset.cvLoeschen);
    if (!(await bestaetige(`„${c.name}“ aus der Bibliothek löschen?`, "Lebenslauf löschen", "Löschen"))) return;
    if (await sicher(() => api("/api/analyse/cv/loeschen", { id: c.id }), "Lebenslauf gelöscht")) {
      delete AN.cvCache[c.id];
      if (seq !== state.routeSeq || !(location.hash || "").startsWith("#analyse") || anQuery().fall) return;
      const res = await anLadeUebersicht();
      if (res.ok && seq === state.routeSeq && (location.hash || "").startsWith("#analyse") && !anQuery().fall) zeichneUebersicht();
    }
  }));
}

function cvKarte(c) {
  return `<div class="card an-cv">
    <div class="an-fall-kopf"><div><div class="zeile-titel">${esc(c.name)}</div>
      <div class="muted small">${esc(c.headline || "Keine Überschrift")}</div></div>
      <span class="chip">${c.quelle === "master" ? "Editor" : "PDF"}</span></div>
    <div class="an-cv-zahlen"><span><b>${c.stationen}</b> Stationen</span><span><b>${c.skills}</b> Skills</span><span class="muted small">${anTage(c.erstellt)}</span></div>
    <div class="an-fall-fuss">
      <button class="btn btn-sm" data-cv-ansehen="${c.id}">Ansehen</button>
      <button class="btn btn-sm" data-cv-name="${c.id}">Umbenennen</button>
      <button class="btn btn-sm btn-danger" data-cv-loeschen="${c.id}" style="margin-left:auto">${ICON.trash}</button>
    </div></div>`;
}

async function cvHochladen(dateien) {
  const seq = state.routeSeq;
  const pdfs = dateien.filter((f) => /\.(pdf|docx?|md|txt|png|jpe?g)$/i.test(f.name));
  if (!pdfs.length) { toast("Bitte PDF, Word, Markdown oder Bilder wählen", true); return; }
  const status = $("#an-cv-status");
  const frei = AN.uebersicht.max_cvs - AN.uebersicht.cvs.length;
  if (pdfs.length > frei) toast(`Nur noch ${frei} Platz – die übrigen Dateien werden übersprungen`, true);
  let ok = 0;
  for (const f of pdfs.slice(0, frei)) {
    if (status?.isConnected) {
      status.innerHTML = `<div class="hinweis info"><span class="an-spin"></span><div>${anKiName()} liest „${esc(f.name)}“ … das dauert meist 30–90 Sekunden.</div></div>`;
    }
    try {
      await api("/api/analyse/cv/hinzufuegen", { name: f.name, b64: await alsBase64(f) });
      ok++;
    } catch (e) {
      toast(`${f.name}: ${e.message}`, true);
    }
  }
  if (ok) toast(`${ok} Lebenslauf${ok > 1 ? "/Lebensläufe" : ""} hinzugefügt`);
  if (seq !== state.routeSeq || !(location.hash || "").startsWith("#analyse") || anQuery().fall) return;
  const res = await anLadeUebersicht();
  if (res.ok && seq === state.routeSeq && (location.hash || "").startsWith("#analyse") && !anQuery().fall) zeichneUebersicht();
}

async function anCvHolen(id) {
  if (!AN.cvCache[id]) {
    const r = await sicher(() => api("/api/analyse/cv/lesen", { id }));
    if (!r) return null;
    AN.cvCache[id] = r.cv;
  }
  return AN.cvCache[id];
}

async function cvAnsehen(id) {
  const c = await anCvHolen(id);
  if (!c || !(await ladeCv())) return;
  dialog(`<div class="dialog-body"><h2>${esc(c.name)}</h2>
      <div class="an-papier-rahmen" id="an-dlg-rahmen"></div></div>
    <div class="dialog-foot"><button class="btn" data-schliessen>Schließen</button></div>`,
    (d) => cvIframe($("#an-dlg-rahmen", d), c.lebenslauf, false));
}

function cvUmbenennen(id) {
  const c = AN.uebersicht.cvs.find((x) => x.id === id);
  dialog(`<div class="dialog-body"><h2>Lebenslauf umbenennen</h2>
    <label class="feld">Name<input type="text" id="an-neuer-name" value="${esc(c.name)}" maxlength="80"></label></div>
    <div class="dialog-foot"><button class="btn" data-schliessen>Abbrechen</button><button class="btn btn-primary" id="an-name-ok">Speichern</button></div>`, (d) => {
    $("#an-name-ok", d).addEventListener("click", async () => {
      const r = await sicher(() => api("/api/analyse/cv/aendern", { id, name: $("#an-neuer-name", d).value }));
      if (r) { d.close(); await anLadeUebersicht(); zeichneUebersicht(); }
    });
  });
}

/* ---------- Anzeige hinzufügen (PDF / Text) ---------- */
function anzeigeDialog(modus = "pdf") {
  dialog(`<div class="dialog-body">
    <h2>Stellenanzeige hinzufügen</h2>
    <div class="segment" id="an-modus"><button data-m="pdf" class="${modus === "pdf" ? "an" : ""}">Datei hochladen</button><button data-m="text" class="${modus === "text" ? "an" : ""}">Text einfügen</button></div>
    <div id="an-modus-inhalt"></div><div id="an-dlg-status"></div></div>
    <div class="dialog-foot"><button class="btn" data-schliessen>Abbrechen</button></div>`, (d) => {
    const zeige = (m) => {
      $$("#an-modus button", d).forEach((b) => b.classList.toggle("an", b.dataset.m === m));
      $("#an-modus-inhalt", d).innerHTML = m === "pdf" ? `
        <p class="muted" style="margin:0">Die Anzeige wird lokal ausgelesen und danach analysiert. Word-, Markdown- und Bilddateien werden automatisch in PDF umgewandelt (Bilder per Texterkennung ausgelesen).</p>
        <label class="dropzone" id="an-a-drop">${AN_ICON.upload}<span><b>PDF, Word, Markdown oder Bild hierher ziehen</b> oder klicken</span>
          <input type="file" id="an-a-datei" class="dropzone-input" accept="application/pdf,.pdf,.docx,.doc,.md,.txt,.png,.jpg,.jpeg"></label>` : `
        <div class="an-form-zeile"><label class="feld">Titel (optional)<input type="text" id="an-t-titel"></label>
          <label class="feld">Firma (optional)<input type="text" id="an-t-firma"></label></div>
        <label class="feld">Anzeigentext<textarea id="an-t-text" rows="9" placeholder="Text der Stellenanzeige hier einfügen …"></textarea></label>
        <div style="text-align:right"><button class="btn btn-primary" id="an-t-ok">Anzeige übernehmen</button></div>`;
      if (m === "pdf") {
        const drop = $("#an-a-drop", d);
        $("#an-a-datei", d).addEventListener("change", (e) => legeAn(d, e.target.files[0], null));
        drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("aktiv"); });
        drop.addEventListener("dragleave", () => drop.classList.remove("aktiv"));
        drop.addEventListener("drop", (e) => { e.preventDefault(); drop.classList.remove("aktiv"); legeAn(d, e.dataTransfer.files[0], null); });
      } else {
        $("#an-t-ok", d).addEventListener("click", () => legeAn(d, null, {
          art: "text", titel: $("#an-t-titel", d).value, firma: $("#an-t-firma", d).value, text: $("#an-t-text", d).value }));
      }
    };
    $$("#an-modus button", d).forEach((b) => b.addEventListener("click", () => zeige(b.dataset.m)));
    zeige(modus);
  });
}

async function legeAn(d, datei, daten) {
  const status = $("#an-dlg-status", d);
  try {
    if (datei) {
      if (/\.(gdoc|gsheet|gslides)$/i.test(datei.name)) {
        throw new Error("Google-Docs-Datei (.gdoc) enthält nur einen Link und keinen Text. In Google Docs als PDF oder Word herunterladen.");
      }
      if (!/\.(pdf|docx?|md|txt|png|jpe?g)$/i.test(datei.name)) throw new Error("Bitte PDF, Word, Markdown oder Bild (PNG/JPG) wählen");
      status.innerHTML = `<div class="hinweis info"><span class="an-spin"></span><div>Anzeige wird ausgelesen …</div></div>`;
      daten = { art: "pdf", name: datei.name, b64: await alsBase64(datei) };
    }
    const r = await api("/api/analyse/fall/anlegen", daten);
    d.close();
    location.hash = `#analyse?fall=${r.id}`;
  } catch (e) {
    status.innerHTML = `<div class="hinweis">${ICON.bell}<div>${esc(e.message)}</div></div>`;
  }
}

/* Aus der Stellen-Liste */
async function stelleAnalysieren(job) {
  const r = await sicher(() => api("/api/analyse/fall/anlegen", {
    art: "job", titel: job.titel, firma: job.firma, ort: job.ort, link: job.link, score: job.score, job_id: job.id, quelle: job.quelle }));
  if (r) location.hash = `#analyse?fall=${r.id}`;
}

/* ================================================================
   FALL (Analyse-Ebene im Referenz-Layout)
   ================================================================ */
async function renderFall(id, reqId = state.routeSeq, opts = {}) {
  AN.fallRouteSeq = reqId;
  const laufend = AN.laufendeAktionen.get(id);
  const laufendText = laufend?.text || "";
  if (!AN.fall || AN.fall.id !== id || AN.veraltetFaelle.has(id) || AN.busy !== laufendText) {
    AN.veraltetFaelle.delete(id);
    AN.fall = null;
    AN.tracker = null;
    AN.busy = laufendText; AN.fehler = ""; AN.flushFehler = null; AN.saveFehler = false; AN.restoredDraft = false; AN.vorschauCv = ""; AN.vorschauTab = "cv";
    AN.stelleDirty = false; AN.stelleBasis = null; AN.cvDirty = false; AN.briefDirty = false;
    AN.vergleichWahl = new Set(); AN.unterlagenWahl = new Set();
    setHeader("Analyse", "Wird geladen …", `<a class="btn" href="#analyse">${AN_ICON.back}Alle Analysen</a>`);
    const res = await anLadeFall(id);
    if (reqId !== state.routeSeq || anQuery().fall !== id) return;
    if (!res.ok) {
      AN.busy = "";
      setHeader("Analyse", "Analyse konnte nicht geladen werden", `<a class="btn" href="#analyse">${AN_ICON.back}Alle Analysen</a>`);
      $("#view").innerHTML = `<div class="card leer" role="alert">
        <b>Analyse konnte nicht geladen werden.</b><br>
        <span class="muted">${esc(res.fehler)}</span>
        <div class="an-fuss" style="justify-content:center">
          <button type="button" class="btn btn-primary" id="an-fall-retry">Erneut laden</button>
          <a class="btn" href="#analyse">Alle Analysen</a>
        </div>
      </div>`;
      $("#an-fall-retry").addEventListener("click", () => renderFall(id, state.routeSeq));
      return;
    }
    AN.fall = res.data.fall;
    AN.ki = res.data.ki || AN.ki;
    AN.tracker = res.data.tracker;
    AN.cvListe = res.data.cvs;
    const aktivLauf = AN.laufendeAktionen.get(id);
    AN.busy = aktivLauf?.text || "";
    AN.stelleBasis = { firma: AN.fall.firma || "", text: (AN.fall.text || "").trim() };
    AN.schritt = aktivLauf ? aktivLauf.schritt : (opts.schritt ?? Math.min(AN.fall.schritt || 0, 5));
    if (anManuell(AN.fall) && !aktivLauf) {
      AN.cvTab = "manuell";
      if (!schrittFrei(AN.schritt)) AN.schritt = AN.fall.cv ? 3 : 0;
    }
    AN.vorschauTab = AN.schritt === 4 ? "brief" : "cv";
    AN.vergleichWahl = new Set(AN.fall.vergleich?.cv_ids || []);
    const entwurf = entwurfLaden(id);
    if (entwurf) {
      let hatWiederherstellung = false;
      if (entwurf.stelle) {
        AN.fall.firma = entwurf.stelle.firma ?? AN.fall.firma;
        AN.fall.text = entwurf.stelle.text ?? AN.fall.text;
        AN.stelleDirty = true;
        AN.schritt = 0;
        hatWiederherstellung = true;
      }
      if (entwurf.cv && AN.fall.cv) {
        AN.fall.cv = entwurf.cv;
        AN.cvDirty = true;
        AN.cvTab = "manuell";
        AN.schritt = 3;
        hatWiederherstellung = true;
      }
      if (entwurf.anschreiben !== undefined && AN.fall.cv) {
        AN.fall.anschreiben ||= { text: "", bearbeitet: true };
        AN.fall.anschreiben.text = entwurf.anschreiben;
        AN.briefDirty = true;
        AN.schritt = 4;
        AN.vorschauTab = "brief";
        hatWiederherstellung = true;
      }
      if (hatWiederherstellung) AN.restoredDraft = true;
    }
  }
  await ladeCv();
  if (reqId !== state.routeSeq || anQuery().fall !== id) return;
  zeichneFall();
}

function anManuell(f) {
  return f.manuell || anKi().modus === "aus";
}

function anWeg(f) {
  return anManuell(f) ? [0, 3, 4, 5] : [0, 1, 2, 3, 4, 5];
}

function fallFortschritt() {
  if (anManuell(AN.fall)) {
    const f = AN.fall;
    return [f.titel, f.cv, f.anschreiben?.text?.trim(), f.abschluss?.mappe].filter(Boolean).length * 25;
  }
  const f = AN.fall;
  return Math.round(100 * [f.text || f.link, f.analyse, f.vergleich, f.cv, f.anschreiben, f.abschluss].filter(Boolean).length / 6);
}

function schrittFrei(i) {
  const f = AN.fall;
  if (anManuell(f)) {
    if (i === 4 || i === 5) return anCvBereit(f.cv) || !!f.anschreiben;
    return i === 0 || i === 3;
  }
  return [true, !!(f.text || f.link), !!f.analyse, !!f.analyse && !!f.cv || !!f.vergleich, !!f.cv, !!f.anschreiben][i];
}

function entwurfBannerHtml(f) {
  if (!f) return "";
  const hat = entwurfLaden(f.id);
  if (!AN.flushFehler && !AN.saveFehler && !(AN.restoredDraft && hat)) return "";
  const meldung = (AN.flushFehler || AN.saveFehler)
    ? "Speichern fehlgeschlagen – dein ungesicherter Entwurf bleibt lokal im Browser erhalten."
    : "Lokaler Entwurf wiederhergestellt – noch nicht auf dem Server gespeichert.";
  return `<div class="hinweis bad" id="an-flush-warnung" role="alert">
    ${ICON.bell}
    <div style="flex:1 1 220px"><b>${meldung}</b></div>
    <div style="display:flex;gap:6px;flex-wrap:wrap">
      <button type="button" class="btn btn-sm btn-primary" id="an-flush-retry">Erneut speichern</button>
      ${AN.flushFehler?.hash ? `<button type="button" class="btn btn-sm" id="an-flush-trotzdem">Trotzdem wechseln</button>` : ""}
      <button type="button" class="btn btn-sm" id="an-flush-verwerfen">Verwerfen</button>
    </div>
  </div>`;
}

function aktualisiereEntwurfBanner() {
  const slot = $("#an-entwurf-slot");
  const f = AN.fall;
  if (!slot || !f) return;
  const seq = AN.fallRouteSeq;
  slot.innerHTML = entwurfBannerHtml(f);
  $("#an-flush-retry", slot)?.addEventListener("click", async () => {
    const ok = await anFlushSpeichern();
    if (!anIstAktiv(f.id, seq)) return;
    if (ok) {
      AN.flushFehler = null; AN.saveFehler = false; AN.restoredDraft = false;
      toast("Entwurf gespeichert");
      zeichneFall();
    } else {
      aktualisiereEntwurfBanner();
    }
  });
  $("#an-flush-trotzdem", slot)?.addEventListener("click", () => {
    const ziel = AN.flushFehler?.hash;
    AN.flushFehler = null;
    if (ziel) {
      clearTimeout(AN.saveTimer);
      entwurfSchnappschuss(f);
      AN.fall = null;
      AN.stelleDirty = false; AN.cvDirty = false; AN.briefDirty = false;
      AN.saveFehler = false; AN.restoredDraft = false;
      location.hash = ziel;
    }
  });
  $("#an-flush-verwerfen", slot)?.addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    clearTimeout(AN.saveTimer);
    clearTimeout(AN.rechtsTimer);
    const res = await anLadeFall(f.id);
    if (!anIstAktiv(f.id, seq)) return;
    if (!res.ok) {
      btn.disabled = false;
      toast(res.fehler || "Serverstand konnte nicht geladen werden – lokaler Entwurf bleibt erhalten", true);
      return;
    }
    entwurfLoeschen(f.id, null);
    AN.stelleDirty = false; AN.cvDirty = false; AN.briefDirty = false;
    AN.flushFehler = null; AN.saveFehler = false; AN.restoredDraft = false;
    AN.fall = res.data.fall; AN.tracker = res.data.tracker; AN.cvListe = res.data.cvs;
    AN.stelleBasis = { firma: AN.fall.firma || "", text: (AN.fall.text || "").trim() };
    zeichneFall();
    toast("Serverstand wiederhergestellt");
  });
}

function zeichneFall({ fokusSchritt = null } = {}) {
  const f = AN.fall;
  if (!f) return;
  const seq = AN.fallRouteSeq;
  const p = fallFortschritt();
  setHeader("Analyse", `${f.titel}${f.firma ? " · " + f.firma : ""}`,
    `<a class="btn" href="#analyse">${AN_ICON.back}Alle Analysen</a>`);
  $("#view").innerHTML = `
    <div class="an-layout">
      <div class="an-links">
        <div class="card an-kopf">
          <input type="text" id="an-titel" value="${esc(f.titel)}" aria-label="Titel der Stelle" maxlength="160">
          <span class="an-prozent">${p}% erledigt</span>
          <div class="an-bar gross"><i style="--wert:${p}"></i></div>
        </div>
        <nav class="card an-schritte" aria-label="Analyseschritte">${anWeg(f).map((i, nummer) => {
          const l = AN_SCHRITTE[i][1];
          const aktiv = AN.schritt === i;
          const frei = schrittFrei(i);
          return `<button type="button" class="an-schritt ${aktiv ? "aktiv" : ""} ${frei ? "" : "gesperrt"}" data-schritt="${i}"${aktiv ? ' aria-current="step"' : ""}${frei ? "" : ' aria-disabled="true" title="Wird nach den vorherigen Schritten frei"'}>${nummer + 1}. ${l}</button>`;
        }).join("")}</nav>
        <div id="an-entwurf-slot"></div>
        <div class="card an-panel" id="an-panel"></div>
      </div>
      <div class="an-rechts" id="an-rechts"></div>
    </div>`;
  aktualisiereEntwurfBanner();
  $("#an-titel").addEventListener("change", async (e) => {
    const r = await sicher(() => api("/api/analyse/fall/text", { id: f.id, titel: e.target.value }));
    if (r && anIstAktiv(f.id, seq) && !AN.stelleDirty && !AN.cvDirty && !AN.briefDirty) AN.fall = r.fall;
  });
  $$("[data-schritt]").forEach((b) => b.addEventListener("click", async () => {
    const i = +b.dataset.schritt;
    if (!anIstAktiv(f.id, seq)) return;
    if (AN.laufendeAktionen.has(f.id)) { toast("Bitte warten, bis die laufende Aktion abgeschlossen ist", true); return; }
    if (!schrittFrei(i)) { toast("Dieser Schritt wird nach den vorherigen frei", true); return; }
    if (!(await anFlushSpeichern())) {
      if (anIstAktiv(f.id, seq)) zeichneFall();
      return;
    }
    if (!anIstAktiv(f.id, seq) || AN.laufendeAktionen.has(f.id)) return;
    gehZu(i, { fokus: true });
  }));
  $(".an-schritt.aktiv")?.scrollIntoView?.({ inline: "nearest", block: "nearest" });
  zeichnePanel();
  zeichneRechts();
  if (fokusSchritt !== null) $(`[data-schritt="${fokusSchritt}"]`)?.focus({ preventScroll: true });
}

function gehZu(i, { fokus = true } = {}) {
  AN.schritt = i;
  AN.busy = AN.laufendeAktionen.get(AN.fall?.id)?.text || "";
  AN.fehler = "";
  AN.vorschauTab = i === 4 ? "brief" : "cv";
  zeichneFall({ fokusSchritt: fokus ? i : null });
  if (!fokus) window.scrollTo(0, 0);
}

function zeichnePanel() {
  const el = $("#an-panel");
  if (!el) return;
  const f = AN.fall;
  const schritt = AN_SCHRITTE[AN.schritt];
  const busyText = AN.busy || AN.laufendeAktionen.get(f?.id)?.text || "";
  if (busyText) {
    el.innerHTML = `${panelKopf(schritt[1])}<div class="hinweis info"><span class="an-spin"></span><div>${esc(busyText)}</div></div>`;
    return;
  }
  const fehler = AN.fehler ? `<div class="hinweis">${ICON.bell}<div>${esc(AN.fehler)}</div></div>` : "";
  const render = [pStelle, pAnalyse, pVergleich, pLebenslauf, pAnschreiben, pAbschluss][AN.schritt];
  el.innerHTML = panelKopf(schritt[1]) + (anManuell(f) && AN.schritt > 0 ? "" : anKiHinweis()) + fehler + render(f);
  [vStelle, vAnalyse, vVergleich, vLebenslauf, vAnschreiben, vAbschluss][AN.schritt](el, f);
}

function panelKopf(titel) {
  const sub = ["Anzeige prüfen, bei Bedarf ergänzen.", "Rolle, Aufgaben, Anforderungen und Konditionen der Stelle.",
    "Stelle bis zu 3 eigenen Lebensläufen gegenüberstellen.", "Vorschläge prüfen oder den Text frei bearbeiten.",
    "Automatisch erzeugen, danach frei bearbeiten.", "Dokumente ablegen oder herunterladen."][AN.schritt];
  const weg = anWeg(AN.fall);
  const hinweis = anManuell(AN.fall) ? {
    3: "Wähle oder bearbeite deinen Lebenslauf.",
    4: "Füge deinen eigenen Text ein oder schreibe direkt hier.",
  }[AN.schritt] : null;
  return `<div class="an-panel-kopf"><h2>${titel} <small>Schritt ${weg.indexOf(AN.schritt) + 1} von ${weg.length}</small></h2><p class="muted">${hinweis || sub}</p></div>`;
}

/* Hilfen für KI-Aufrufe im Panel */
async function lauf(text, fn, danach) {
  const fallId = AN.fall?.id;
  const seq = AN.fallRouteSeq;
  const startSchritt = AN.schritt;
  if (fallId) AN.laufendeAktionen.set(fallId, { text, schritt: startSchritt });
  AN.busy = text; AN.fehler = "";
  zeichnePanel();
  try {
    const r = await fn();
    if (fallId) AN.laufendeAktionen.delete(fallId);
    if (!anIstAktiv(fallId, seq)) {
      if (fallId) {
        AN.veraltetFaelle.add(fallId);
        if (AN.fall?.id === fallId) { AN.fall = null; AN.busy = ""; AN.fehler = ""; }
        if ((location.hash || "").startsWith("#analyse") && anQuery().fall === fallId) {
          await renderFall(fallId, state.routeSeq, { schritt: startSchritt });
          if (r?.fall && AN.fall?.id === fallId && danach) {
            danach(r);
            zeichneFall();
          }
        }
      }
      return;
    }
    if (r?.fall) {
      AN.fall = r.fall;
      AN.stelleBasis = { firma: AN.fall.firma || "", text: (AN.fall.text || "").trim() };
      AN.stelleDirty = false;
      AN.cvDirty = false;
      AN.briefDirty = false;
      entwurfLoeschen(fallId, null);
    }
    AN.busy = "";
    if (danach) danach(r);
  } catch (e) {
    if (fallId) AN.laufendeAktionen.delete(fallId);
    if (!anIstAktiv(fallId, seq)) {
      if (fallId) {
        AN.veraltetFaelle.add(fallId);
        if (AN.fall?.id === fallId) { AN.fall = null; AN.busy = ""; AN.fehler = ""; }
        if ((location.hash || "").startsWith("#analyse") && anQuery().fall === fallId) {
          await renderFall(fallId, state.routeSeq, { schritt: startSchritt });
          if (AN.fall?.id === fallId) {
            AN.fehler = e.message;
            zeichneFall();
          }
        }
      }
      return;
    }
    AN.busy = ""; AN.fehler = e.message;
  }
  if (anIstAktiv(fallId, seq)) zeichneFall();
}

const weiterKnopf = (text, id = "an-weiter") => `<div class="an-fuss"><button class="btn btn-primary" id="${id}">${text}</button></div>`;

/* ---------- 1. Stelle ---------- */
function pStelle(f) {
  const textLos = !f.text;
  return `
    <div class="an-meta"><span class="chip">${esc(AN_QUELLE[f.quelle] || f.quelle)}</span>
      ${f.link ? `<a class="chip info" href="${safeUrl(f.link)}" target="_blank" rel="noopener">Original-Anzeige ${ICON.ext}</a>` : ""}
      ${f.text ? `<span class="chip">${f.text.length.toLocaleString("de-DE")} Zeichen</span>` : ""}
      <span class="muted small" id="an-stelle-status" role="status">${AN.stelleDirty ? "Ungespeichert …" : ""}</span></div>
    ${textLos ? `<div class="hinweis info">${ICON.bell}<div>Der Anzeigentext konnte nicht automatisch geladen werden (viele Jobportale blockieren das). ${anKi().modus === "claude" ? `${esc(anKiName())} versucht, die Seite direkt abzurufen – sicherer ist es, den Text hier einzufügen oder die Anzeige als PDF hochzuladen.` : "Im aktuellen Modus kann die KI die Seite nicht selbst abrufen – bitte den Text hier einfügen oder die Anzeige als PDF hochladen."}</div></div>` : ""}
    <div class="an-form-zeile">
      <label class="feld">Firma<input type="text" id="an-firma" data-fall-id="${esc(f.id)}" value="${esc(f.firma)}"></label>
    </div>
    <label class="feld">Anzeigentext ${textLos ? "(optional einfügen)" : "(bearbeitbar)"}
      <textarea id="an-text-feld" data-fall-id="${esc(f.id)}" rows="${textLos ? 8 : 12}" placeholder="Text der Stellenanzeige …">${esc(f.text || "")}</textarea></label>
    <div class="an-fuss">
      <button class="btn" id="an-text-speichern">Text speichern</button>
      <button type="button" class="btn" id="an-direkt">In Pipeline übernehmen</button>
      <button type="button" class="btn btn-primary" id="an-manuell">Manuell vorbereiten</button>
      ${anKi().modus !== "aus" ? `<button class="btn" id="an-weiter">${ICON.spark}${f.analyse ? "Neu analysieren" : "Stelle analysieren"}</button>` : ""}
      ${f.analyse && !anManuell(f) ? `<button class="btn" id="an-weiter-ohne">Weiter zur Analyse</button>` : ""}
    </div>`;
}

async function stelleJetztSpeichern() {
  if (AN.stelleSavePromise) return AN.stelleSavePromise;
  if (!AN.stelleDirty || !AN.fall) return true;
  AN.stelleSavePromise = (async () => {
    while (AN.stelleDirty && AN.fall) {
      const fall = AN.fall;
      const fallId = fall.id;
      const firmaEl = $("#an-firma")?.dataset.fallId === fallId ? $("#an-firma") : null;
      const textEl = $("#an-text-feld")?.dataset.fallId === fallId ? $("#an-text-feld") : null;
      const firma = firmaEl ? firmaEl.value : (fall.firma || "");
      const t = (textEl ? textEl.value : (fall.text || "")).trim();
      const daten = { id: fallId, firma };
      if (t !== (AN.stelleBasis?.text || "") && t) daten.text = t;
      const statusEl = $("#an-stelle-status");
      if (statusEl) statusEl.textContent = "Speichert …";
      AN.stelleDirty = false;
      const r = await sicher(() => api("/api/analyse/fall/text", daten));
      if (!r) {
        entwurfMerken(fallId, "stelle", { firma, text: textEl ? textEl.value : (fall.text || "") });
        if (AN.fall?.id === fallId) {
          AN.stelleDirty = true;
          AN.saveFehler = true;
          const curStatus = $("#an-stelle-status");
          if (curStatus) curStatus.textContent = "Speichern fehlgeschlagen";
          aktualisiereEntwurfBanner();
        }
        return false;
      }
      if (!AN.stelleDirty) entwurfLoeschen(fallId, "stelle");
      if (AN.fall?.id === fallId) {
        AN.stelleBasis = { firma: r.fall.firma || "", text: (r.fall.text || "").trim() };
        if (!AN.stelleDirty) {
          AN.fall = r.fall;
          AN.saveFehler = false; AN.restoredDraft = false; AN.flushFehler = null;
          aktualisiereEntwurfBanner();
        }
        const curStatus = $("#an-stelle-status");
        if (curStatus) curStatus.textContent = AN.stelleDirty ? "Ungespeichert …" : "Gespeichert";
      }
    }
    return true;
  })();
  try {
    return await AN.stelleSavePromise;
  } finally {
    AN.stelleSavePromise = null;
  }
}

function vStelle(el, f) {
  const seq = AN.fallRouteSeq;
  const firmaEl = $("#an-firma", el);
  const textEl = $("#an-text-feld", el);
  const markDirty = () => {
    if (!anIstAktiv(f.id, seq)) return;
    AN.stelleDirty = true;
    AN.fall.firma = firmaEl.value;
    AN.fall.text = textEl.value;
    entwurfMerken(f.id, "stelle", { firma: firmaEl.value, text: textEl.value });
    const statusEl = $("#an-stelle-status", el);
    if (statusEl) statusEl.textContent = "Ungespeichert …";
  };
  firmaEl.addEventListener("input", markDirty);
  textEl.addEventListener("input", markDirty);
  $("#an-text-speichern", el).addEventListener("click", async () => {
    AN.stelleDirty = true;
    AN.fall.firma = firmaEl.value;
    AN.fall.text = textEl.value;
    if (await stelleJetztSpeichern() && anIstAktiv(f.id, seq)) { toast("Gespeichert"); zeichneFall(); }
  });
  $("#an-direkt", el).onclick = async () => {
    if (await anFlushSpeichern() && anIstAktiv(f.id, seq)) anPipeline();
  };
  $("#an-manuell", el).onclick = async () => {
    if (!(await anFlushSpeichern()) || !anIstAktiv(f.id, seq)) return;
    if (AN.fall.manuell) { AN.cvTab = "manuell"; gehZu(3); return; }
    lauf("Arbeitskopie vorbereiten …", () => api("/api/analyse/fall/manuell", {id:f.id, manuell:true}),
      () => { AN.schritt = 3; AN.cvTab = "manuell"; });
  };
  $("#an-weiter", el)?.addEventListener("click", async () => {
    AN.stelleDirty = true;
    AN.fall.firma = firmaEl.value;
    AN.fall.text = textEl.value;
    if (!(await stelleJetztSpeichern()) || !anIstAktiv(f.id, seq)) return;
    if (AN.fall.manuell) {
      const r = await sicher(() => api("/api/analyse/fall/manuell", {id:f.id, manuell:false}));
      if (!r || !anIstAktiv(f.id, seq)) return;
      AN.fall = r.fall;
    }
    lauf(`${anKiName()} analysiert die Stelle … das dauert meist 20–60 Sekunden.`,
      () => api("/api/analyse/fall/analysieren", { id: f.id }), () => { AN.schritt = 1; });
  });
  $("#an-weiter-ohne", el)?.addEventListener("click", async () => {
    if (!(await stelleJetztSpeichern())) {
      if (anIstAktiv(f.id, seq)) zeichneFall();
      return;
    }
    if (anIstAktiv(f.id, seq)) gehZu(1, { fokus: true });
  });
}

/* ---------- 2. Analyse ---------- */
const MODELL_CHIP = { remote: "ok", hybrid: "info", "vor Ort": "warn", unklar: "" };
const GEWICHT_CHIP = { hoch: "bad", mittel: "warn", niedrig: "" };
const PASSUNG_CHIP = { passt: "ok", teilweise: "warn", "passt nicht": "bad", unklar: "" };
const KONFIDENZ_CHIP = { hoch: "ok", mittel: "info", niedrig: "warn", unklar: "warn" };

function liste(arr, leer = "–") {
  return arr?.length ? `<ul class="an-liste">${arr.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : `<div class="muted small">${leer}</div>`;
}

function pAnalyse(f) {
  const a = f.analyse;
  if (!a) {
    return `<div class="leer">Noch nicht analysiert.</div>
      <div class="an-fuss"><button class="btn btn-primary" id="an-analysieren">${ICON.spark}Jetzt analysieren</button></div>`;
  }
  const k = a.konditionen;
  const kv = [["Gehalt", k.gehalt], ["Vertragsart", k.vertragsart], ["Befristung", k.befristung], ["Arbeitszeit", k.arbeitszeit],
    ["Start", k.start], ["Urlaub", k.urlaub], ["Bewerbungsfrist", k.bewerbungsfrist], ["Ansprechpartner", k.ansprechpartner]].filter(([, v]) => v);
  return `
    <div class="an-meta">${[a.rolle, a.firma, a.ort, a.branche, a.senioritaet].filter(Boolean).map((x) => `<span class="chip neu">${esc(x)}</span>`).join("")}</div>
    ${f.posting_guard ? `<div class="hinweis ${String(f.posting_guard.urteil || "").startsWith("⚠") ? "" : "info"}" style="margin:10px 0">
      ${ICON.bell}<div><b>Anzeige geprüft (posting_guard)</b>
      <div class="muted small">${esc(f.posting_guard.urteil || "")}${f.posting_guard.versteckte_bloecke ? ` · ${f.posting_guard.versteckte_bloecke} versteckte HTML-Blöcke entfernt` : ""}${(f.posting_guard.anweisungszeilen || []).length ? ` · ${f.posting_guard.anweisungszeilen.length} anweisungsförmige Zeile(n)` : ""}${(f.posting_guard.manipulation || []).length ? ` · ${f.posting_guard.manipulation.length} Manipulationszeichen` : ""}</div></div></div>` : ""}
    ${a.zusammenfassung ? `<p class="an-lead">${esc(a.zusammenfassung)}</p>` : ""}

    <h3 class="an-h">Arbeitsmodell &amp; Konditionen</h3>
    <div class="an-kv">
      <div><span>Arbeitsmodell</span><b><span class="chip ${MODELL_CHIP[k.arbeitsmodell] || ""}">${esc(k.arbeitsmodell)}</span> ${esc(k.arbeitsmodell_detail)}</b></div>
      ${kv.map(([l, v]) => `<div><span>${l}</span><b>${esc(v)}</b></div>`).join("")}
    </div>
    ${k.benefits.length ? `<div class="an-meta" style="margin-top:8px">${k.benefits.map((b) => `<span class="chip">${esc(b)}</span>`).join("")}</div>` : ""}

    <h3 class="an-h">Wichtigste Fakten – nach Priorität</h3>
    <ol class="an-prio">${a.prioritaet.map((p) => `<li>
      <div class="an-prio-kopf"><b>${esc(p.fakt)}</b>
        <span class="chip ${GEWICHT_CHIP[p.gewicht] || ""}">${esc(p.gewicht)}</span>
        <span class="chip ${PASSUNG_CHIP[p.passung] || ""}">${esc(p.passung)}</span>
        ${p.kategorie ? `<span class="muted small">${esc(p.kategorie)}</span>` : ""}</div>
      ${p.warum ? `<div class="muted small">${esc(p.warum)}</div>` : ""}</li>`).join("") || '<li class="muted">–</li>'}</ol>

    <h3 class="an-h">Aufgaben – was du dort tust</h3>${liste(a.aufgaben)}
    <h3 class="an-h">Anforderungen</h3>
    <div class="an-spalten">
      <div><div class="an-sub">Muss</div>${liste(a.anforderungen.muss)}</div>
      <div><div class="an-sub">Kann / Plus</div>${liste(a.anforderungen.kann)}</div>
      <div><div class="an-sub">Persönlich</div>${liste(a.anforderungen.soft)}</div>
    </div>
    ${a.keywords.length ? `<h3 class="an-h">ATS-Schlüsselbegriffe</h3><div class="an-meta">${a.keywords.map((x) => `<span class="chip">${esc(x)}</span>`).join("")}</div>` : ""}
    ${a.ton ? `<h3 class="an-h">Tonalität der Anzeige</h3><p style="margin:0">${esc(a.ton)}</p>` : ""}
    ${a.warnsignale.length ? `<div class="hinweis" style="margin-top:14px">${ICON.bell}<div><b>Auffälligkeiten</b>${liste(a.warnsignale)}</div></div>` : ""}
    ${(a.subtext || []).length ? `<h3 class="an-h">Subtext – was zwischen den Zeilen steht</h3>
      <div class="an-subtext">${a.subtext.map((s) => `<div class="an-subtext-zeile">
        <div class="an-prio-kopf"><b>${esc(s.signal)}</b>
          <span class="chip ${KONFIDENZ_CHIP[s.konfidenz] || ""}">${esc(s.konfidenz || "unklar")}</span></div>
        <div>${esc(s.deutung)}</div>
        ${s.beleg ? `<div class="muted small">Beleg: ${esc(s.beleg)}</div>` : ""}
        ${s.rueckfrage ? `<div class="muted small">Rückfrage: ${esc(s.rueckfrage)}</div>` : ""}
      </div>`).join("")}</div>` : ""}
    ${(a.verifikationsfragen || []).length ? `<h3 class="an-h">Beim Recruiter klären</h3>
      <ol class="an-prio">${a.verifikationsfragen.map((x) => `<li>${esc(x)}</li>`).join("")}</ol>` : ""}
    <div class="an-fuss"><button class="btn" id="an-analysieren">${ICON.refresh}Neu analysieren</button>
      <button class="btn btn-primary" id="an-weiter">Weiter: Lebensläufe vergleichen</button></div>`;
}

function vAnalyse(el, f) {
  $("#an-analysieren", el)?.addEventListener("click", () => lauf(
    `${anKiName()} analysiert die Stelle …`, () => api("/api/analyse/fall/analysieren", { id: f.id })));
  $("#an-weiter", el)?.addEventListener("click", () => gehZu(2));
}

/* ---------- 3. Vergleich ---------- */
function pVergleich(f) {
  const u = AN.cvListe || [];
  if (!f.analyse) return `<div class="leer">Bitte zuerst die Stelle analysieren.</div>`;
  if (!u.length) {
    return `<div class="hinweis info">${ICON.bell}<div>Deine Bibliothek ist leer. Lade mindestens einen Lebenslauf hoch.</div></div>
      <div class="an-fuss"><a class="btn btn-primary" href="#analyse?tab=cvs" id="an-zur-bib">Lebensläufe verwalten</a></div>`;
  }
  const max = AN.uebersicht?.max_vergleich || 3;
  const v = f.vergleich;
  return `
    <div class="an-wahl-kopf"><b>Lebensläufe wählen</b><span class="chip" id="an-wahl-zahl">${AN.vergleichWahl.size} / ${max}</span></div>
    <div class="an-wahl">${u.map((c) => `
      <label class="an-wahl-zeile ${AN.vergleichWahl.has(c.id) ? "an" : ""}">
        <input type="checkbox" value="${c.id}" ${AN.vergleichWahl.has(c.id) ? "checked" : ""}>
        <div class="zeile-main"><div class="zeile-titel">${esc(c.name)}</div><div class="muted small">${esc(c.headline || "")} · ${c.stationen} Stationen · ${c.skills} Skills</div></div>
      </label>`).join("")}</div>
    <div class="an-fuss"><button class="btn btn-primary" id="an-vergleichen">${AN_ICON.chart}${v ? "Neu vergleichen" : "Vergleich starten"}</button></div>
    ${v ? ergebnisVergleich(v) : ""}`;
}

function ergebnisVergleich(v) {
  const sortiert = [...v.bewertungen].sort((a, b) => b.score - a.score);
  return `<h3 class="an-h">Ergebnis</h3>
    ${v.begruendung ? `<p class="an-lead">${esc(v.begruendung)}</p>` : ""}
    <div class="an-ranking">${sortiert.map((b) => `
      <div class="an-rang ${b.id === v.bester ? "bester" : ""}">
        <div class="an-rang-kopf"><div class="score ${scoreKlasse(b.score)}">${b.score}</div>
          <div class="zeile-main"><div class="zeile-titel">${esc(b.name)} ${b.id === v.bester ? '<span class="chip ok">Beste Passung</span>' : ""}</div>
            <div class="muted small">${esc(b.fazit)}</div></div></div>
        <div class="an-spalten zwei">
          <div><div class="an-sub plus">Passt</div>${liste(b.passt)}</div>
          <div><div class="an-sub minus">Lücken</div>${liste(b.luecken)}</div></div>
        <div class="an-fuss"><button class="btn btn-sm ${b.id === v.bester ? "btn-primary" : ""}" data-nimm="${b.id}">Diesen Lebenslauf anpassen</button>
          <button class="btn btn-sm" data-vorschau="${b.id}">Vorschau rechts</button></div>
      </div>`).join("")}</div>`;
}

function vVergleich(el, f) {
  const max = AN.uebersicht?.max_vergleich || 3;
  $$("input[type=checkbox]", el).forEach((cb) => cb.addEventListener("change", () => {
    if (cb.checked && AN.vergleichWahl.size >= max) { cb.checked = false; toast(`Maximal ${max} Lebensläufe`, true); return; }
    cb.checked ? AN.vergleichWahl.add(cb.value) : AN.vergleichWahl.delete(cb.value);
    cb.closest(".an-wahl-zeile").classList.toggle("an", cb.checked);
    $("#an-wahl-zahl", el).textContent = `${AN.vergleichWahl.size} / ${max}`;
  }));
  $("#an-vergleichen", el)?.addEventListener("click", () => {
    if (!AN.vergleichWahl.size) { toast("Bitte mindestens einen Lebenslauf wählen", true); return; }
    lauf(`${anKiName()} vergleicht die Lebensläufe mit der Stelle … ca. 30–90 Sekunden.`,
      () => api("/api/analyse/fall/vergleichen", { id: f.id, cv_ids: [...AN.vergleichWahl] }));
  });
  $$("[data-nimm]", el).forEach((b) => b.addEventListener("click", async () => {
    if (f.cv && f.cv_id !== b.dataset.nimm && !(await bestaetige("Die bisherige Anpassung (Vorschläge, manuelle Änderungen, Anschreiben) wird durch diesen Lebenslauf ersetzt. Fortfahren?", "Lebenslauf übernehmen"))) return;
    lauf("Lebenslauf wird übernommen …", () => api("/api/analyse/fall/cv_waehlen", { id: f.id, cv_id: b.dataset.nimm }),
      () => { AN.schritt = 3; AN.cvTab = "vorschlaege"; });
  }));
  $$("[data-vorschau]", el).forEach((b) => b.addEventListener("click", async () => {
    AN.vorschauCv = b.dataset.vorschau;
    zeichneRechts();
  }));
}

/* ---------- 4. Lebenslauf ---------- */
const PFAD_LABEL = { headline: "Überschrift", zusammenfassung: "Profil / Zusammenfassung" };

function pfadLabel(pfad, cvDaten) {
  if (PFAD_LABEL[pfad]) return PFAD_LABEL[pfad];
  const t = pfad.split(".");
  const [sek, i, feld, j] = [t[0], +t[1], t[2], t[3]];
  const e = cvDaten?.[sek]?.[i];
  if (sek === "erfahrung") {
    const wo = e ? `${e.rolle || "Station"} (${e.firma || "?"})` : "Station";
    return feld === "rolle" ? `Berufserfahrung › Rolle bei ${e?.firma || "?"}` : `Berufserfahrung › ${wo} › ${j !== undefined ? `Punkt ${+j + 1}` : "neuer Punkt"}`;
  }
  if (sek === "bildung") return `Ausbildung › ${e?.abschluss || "Eintrag"} › Punkt ${+j + 1}`;
  if (sek === "skills") return feld === "gruppe" ? "Skills › Gruppenname" : `Skills › ${e?.gruppe || "Gruppe"} › neuer Skill`;
  return pfad;
}

function pLebenslauf(f) {
  if (!f.cv) {
    if (anManuell(f)) {
      return `<p>Wähle eine Arbeitskopie oder lege einen Lebenslauf für diese Stelle an.</p>
        <div class="an-fuss">${(AN.cvListe || []).map(c =>
          `<button type="button" class="btn" data-nimm="${esc(c.id)}">${esc(c.name)} übernehmen</button>`).join("")}
          <button type="button" class="btn btn-primary" data-nimm="">Lebenslauf anlegen</button>
          <a class="btn" href="#analyse?tab=cvs">Bibliothek öffnen</a></div>`;
    }
    const best = f.vergleich?.bester;
    return `<div class="leer">Es ist noch kein Lebenslauf für diese Stelle gewählt.</div>
      <div class="an-fuss">${best ? `<button class="btn btn-primary" data-nimm="${best}">Besten Lebenslauf übernehmen</button>` : ""}
      <button class="btn" id="an-zum-vergleich">Zum Vergleich</button></div>`;
  }
  if (anManuell(f)) {
    AN.cvTab = "manuell";
    return `<p class="muted small">Du bearbeitest die Arbeitskopie dieser Stelle.</p>
      ${cvEditor(f.cv)}
      <div class="an-fuss"><button class="btn" id="an-einzel-cv">Lebenslauf als PDF</button>
      <button class="btn btn-primary" id="an-weiter">Weiter: Anschreiben</button></div>`;
  }
  const v = f.vorschlaege || [];
  const offen = v.filter((x) => x.status === "offen").length;
  return `
    <div class="an-meta"><span class="chip neu">${esc(AN.cvListe?.find((c) => c.id === f.cv_id)?.name || "Arbeitskopie")}</span>
      <span class="muted small">Änderungen betreffen nur diese Analyse – die Bibliothek bleibt unverändert.</span></div>
    <div class="tabs" role="tablist" aria-label="Lebenslauf-Ansicht" style="margin-top:12px"><button class="tab ${AN.cvTab === "vorschlaege" ? "active" : ""}" id="an-cvtab-vorschlaege" data-cvtab="vorschlaege" role="tab" aria-selected="${AN.cvTab === "vorschlaege"}" aria-controls="an-cv-inhalt" tabindex="${AN.cvTab === "vorschlaege" ? "0" : "-1"}">KI-Vorschläge${v.length ? ` (${offen} offen)` : ""}</button>
      <button class="tab ${AN.cvTab === "manuell" ? "active" : ""}" id="an-cvtab-manuell" data-cvtab="manuell" role="tab" aria-selected="${AN.cvTab === "manuell"}" aria-controls="an-cv-inhalt" tabindex="${AN.cvTab === "manuell" ? "0" : "-1"}">Manuell bearbeiten</button></div>
    <div id="an-cv-inhalt" role="tabpanel" aria-labelledby="an-cvtab-${AN.cvTab}">
    ${AN.cvTab === "vorschlaege" ? pVorschlaege(f, v) : cvEditor(f.cv)}
    </div>
    <div class="an-fuss"><button class="btn btn-primary" id="an-weiter">Weiter: Anschreiben</button></div>`;
}

function pVorschlaege(f, v) {
  return `
    <div class="an-fuss" style="margin:0 0 12px">
      <button class="btn btn-soft" id="an-vorschlaege">${ICON.spark}${v.length ? "Neue Vorschläge erzeugen" : `Vorschläge von ${anKiName()} holen`}</button>
      ${v.some((x) => x.status === "offen") ? `<button class="btn" id="an-alle-an">Alle offenen annehmen</button>` : ""}</div>
    ${v.length ? `<div class="an-vorschlaege">${v.map((x) => vorschlagKarte(x, f.cv)).join("")}</div>` : `<div class="leer-mini muted small" style="padding:10px 0">Noch keine Vorschläge. ${anKiName()} schlägt Umformulierungen vor – erfunden wird nichts, du entscheidest jeden einzelnen.</div>`}
    ${f.luecken?.length ? `<div class="hinweis" style="margin-top:14px">${ICON.bell}<div><b>Nicht belegte Anforderungen</b> (nicht in den Lebenslauf geschrieben)${liste(f.luecken)}</div></div>` : ""}`;
}

function vorschlagKarte(x, cvDaten) {
  const status = { offen: "", angenommen: "ok", abgelehnt: "bad" }[x.status];
  const neu = x.art === "ergaenzen" ? `+ ${esc(x.neu)}` : esc(x.neu);
  return `<div class="an-vorschlag ${x.status}">
    <div class="an-vorschlag-kopf"><span class="muted small">${esc(pfadLabel(x.pfad, cvDaten))}</span>
      <span class="chip ${status}">${x.status}</span></div>
    ${x.art === "ersetzen" ? `<div class="an-diff alt">${esc(x.alt)}</div>` : ""}
    <div class="an-diff neu">${neu}</div>
    <div class="muted small">${esc(x.grund)}</div>
    <div class="an-fuss" style="margin-top:8px">
      ${x.status === "offen" ? `<button class="btn btn-sm btn-primary" data-ent="annehmen" data-v="${x.id}">${AN_ICON.check}Annehmen</button>
        <button class="btn btn-sm" data-ent="ablehnen" data-v="${x.id}">${AN_ICON.x}Ablehnen</button>`
        : x.eingefroren ? `<span class="muted small">Danach manuell verändert – nicht mehr automatisch rückgängig zu machen</span>`
        : `<button class="btn btn-sm" data-ent="zuruecksetzen" data-v="${x.id}">${AN_ICON.undo}Rückgängig</button>`}
    </div></div>`;
}

/* Vollständiger manueller Editor für den Lebenslauf der Analyse */
const EDIT_SEKTIONEN = [
  ["erfahrung", "Berufserfahrung", [["rolle", "Rolle"], ["firma", "Firma"], ["ort", "Ort"], ["start", "Start"], ["ende", "Ende"]], "punkte", "Aufgaben / Erfolge (eine Zeile je Punkt)"],
  ["bildung", "Ausbildung & Weiterbildung", [["abschluss", "Abschluss"], ["institution", "Institution"], ["ort", "Ort"], ["start", "Start"], ["ende", "Ende"]], "punkte", "Punkte (eine Zeile je Punkt)"],
  ["skills", "Skills", [["gruppe", "Gruppe"]], "eintraege", "Skills (kommagetrennt oder eine Zeile je Skill)"],
  ["zertifikate", "Zertifikate", [["name", "Name"], ["aussteller", "Aussteller"], ["datum", "Datum"]], null, ""],
  ["projekte", "Projekte", [["name", "Name"]], "beschreibung", "Beschreibung"],
  ["eigene", "Eigene Abschnitte", [["titel", "Titel"]], "punkte", "Punkte (eine Zeile je Punkt)"],
];
const EDIT_LEER = { erfahrung: LEER.erfahrung, bildung: LEER.bildung, skills: LEER.skills, zertifikate: LEER.zertifikate, projekte: LEER.projekte, eigene: LEER.eigene };

function cvEditor(c) {
  return `<div class="an-editor">
    <label class="feld">Überschrift<input type="text" data-p="headline" value="${esc(c.headline)}"></label>
    <label class="feld">Profil / Zusammenfassung<textarea data-p="zusammenfassung" rows="6">${esc(c.zusammenfassung)}</textarea></label>
    ${EDIT_SEKTIONEN.map(([sek, titel, felder, lang, langLabel]) => `
      <div class="an-ed-sek"><div class="an-ed-kopf"><b>${titel}</b>
        <button class="btn btn-sm btn-soft" data-add="${sek}">${ICON.plus}Hinzufügen</button></div>
        ${c[sek].map((e, i) => `<div class="an-ed-eintrag">
          <div class="an-form-zeile">${felder.map(([k, l]) => `<label class="feld">${l}<input type="text" data-p="${sek}.${i}.${k}" value="${esc(e[k])}"></label>`).join("")}</div>
          ${lang ? `<label class="feld">${langLabel}<textarea data-p="${sek}.${i}.${lang}" data-liste="${Array.isArray(e[lang]) ? 1 : 0}" rows="${lang === "beschreibung" ? 2 : 4}">${esc(Array.isArray(e[lang]) ? e[lang].join(sek === "skills" ? ", " : "\n") : e[lang])}</textarea></label>` : ""}
          <button class="btn btn-sm btn-danger" data-del="${sek}.${i}">${ICON.trash}Entfernen</button></div>`).join("") || '<div class="muted small">Keine Einträge.</div>'}
      </div>`).join("")}</div>`;
}

function setzePfad(obj, pfad, wert) {
  const t = pfad.split(".").map((x) => (/^\d+$/.test(x) ? +x : x));
  const letzter = t.pop();
  const ziel = t.reduce((o, k) => o?.[k], obj);
  if (ziel) ziel[letzter] = wert;
}

function eingabeZuWert(el) {
  if (el.dataset.liste !== "1") return el.value;
  const skills = el.dataset.p.startsWith("skills.");
  return el.value.split(skills ? /[,\n]/ : /\n/).map((x) => x.trim()).filter(Boolean);
}

async function cvJetztSpeichern() {
  clearTimeout(AN.saveTimer);
  if (AN.cvSavePromise) return AN.cvSavePromise;
  if (!AN.cvDirty || !AN.fall) return true;
  AN.cvSavePromise = (async () => {
    while (AN.cvDirty && AN.fall) {
      const fall = AN.fall;
      const fallId = fall.id;
      const payload = JSON.parse(JSON.stringify(fall.cv));
      AN.cvDirty = false;
      const r = await sicher(() => api("/api/analyse/fall/cv_speichern", { id: fallId, lebenslauf: payload }));
      if (!r) {
        entwurfMerken(fallId, "cv", payload);
        if (AN.fall?.id === fallId) {
          AN.cvDirty = true;
          AN.saveFehler = true;
          aktualisiereEntwurfBanner();
        }
        return false;
      }
      if (!AN.cvDirty) entwurfLoeschen(fallId, "cv");
      if (AN.fall?.id === fallId && !AN.cvDirty) {
        AN.fall.vorschlaege = r.fall.vorschlaege;
        AN.fall.abschluss = r.fall.abschluss;
        AN.saveFehler = false; AN.restoredDraft = false; AN.flushFehler = null;
        aktualisiereEntwurfBanner();
      }
    }
    return true;
  })();
  try {
    return await AN.cvSavePromise;
  } finally {
    AN.cvSavePromise = null;
  }
}

function vLebenslauf(el, f) {
  const seq = AN.fallRouteSeq;
  $("#an-einzel-cv", el)?.addEventListener("click", async e => {
    const btn = e.currentTarget;
    if (!anCvBereit(AN.fall.cv)) {
      toast("Ergänze zuerst eine Station oder deinen Bildungsweg.", true);
      return;
    }
    btn.disabled = true;
    try {
      if (await anFlushSpeichern() && await anPdfs(true, false, f.id, seq)) {
        if (anIstAktiv(f.id, seq)) gehZu(5);
      }
    } finally { btn.disabled = false; }
  });
  $$("[data-nimm]", el).forEach((b) => b.addEventListener("click", () => lauf("Lebenslauf wird übernommen …",
    () => api("/api/analyse/fall/cv_waehlen", { id: f.id, cv_id: b.dataset.nimm, leer: !b.dataset.nimm }))));
  $("#an-zum-vergleich", el)?.addEventListener("click", () => gehZu(2, { fokus: true }));
  $$("[data-cvtab]", el).forEach((b) => b.addEventListener("click", async () => {
    if (!anIstAktiv(f.id, seq) || !(await cvJetztSpeichern()) || !anIstAktiv(f.id, seq)) return;
    AN.cvTab = b.dataset.cvtab;
    zeichnePanel();
  }));
  tabTastatur($("[data-cvtab]", el)?.closest(".tabs"), "[data-cvtab]");
  $("#an-weiter", el)?.addEventListener("click", async () => {
    if (!anIstAktiv(f.id, seq)) return;
    if (anManuell(f) && !anCvBereit(AN.fall.cv)) {
      toast("Trage eine berufliche Station oder einen Abschluss ein.", true);
      $("[data-p='erfahrung.0.rolle'], [data-p='bildung.0.abschluss'], [data-add]", el)?.focus();
      return;
    }
    if (!(await cvJetztSpeichern())) {
      if (anIstAktiv(f.id, seq)) zeichneFall();
      return;
    }
    if (anIstAktiv(f.id, seq)) gehZu(4, { fokus: true });
  });
  $("#an-vorschlaege", el)?.addEventListener("click", async () => {
    if (!anIstAktiv(f.id, seq) || !(await cvJetztSpeichern()) || !anIstAktiv(f.id, seq)) return;
    if (f.vorschlaege?.some((x) => x.status !== "offen") && !(await bestaetige("Neue Vorschläge ersetzen die bisherige Liste (bereits angenommene Änderungen bleiben im Lebenslauf). Fortfahren?", "Neue Vorschläge"))) return;
    lauf(`${anKiName()} prüft den Lebenslauf gegen die Stelle … ca. 30–90 Sekunden.`, () => api("/api/analyse/fall/vorschlaege", { id: f.id }));
  });
  const entscheide = async (id, ent) => {
    if (!anIstAktiv(f.id, seq) || !(await cvJetztSpeichern()) || !anIstAktiv(f.id, seq)) return;
    const r = await sicher(() => api("/api/analyse/fall/vorschlag", { id: f.id, vorschlag: id, entscheidung: ent }));
    if (r && anIstAktiv(f.id, seq)) { AN.fall = r.fall; zeichnePanel(); zeichneRechts(); }
  };
  $$("[data-ent]", el).forEach((b) => b.addEventListener("click", () => entscheide(b.dataset.v, b.dataset.ent)));
  $("#an-alle-an", el)?.addEventListener("click", async () => {
    for (const x of AN.fall.vorschlaege.filter((v) => v.status === "offen")) {
      if (!anIstAktiv(f.id, seq)) return;
      const r = await sicher(() => api("/api/analyse/fall/vorschlag", { id: f.id, vorschlag: x.id, entscheidung: "annehmen" }));
      if (!r || !anIstAktiv(f.id, seq)) break;
      AN.fall = r.fall;
    }
    if (anIstAktiv(f.id, seq)) { zeichnePanel(); zeichneRechts(); }
  });

  // Manueller Editor
  const aenderung = () => {
    if (!anIstAktiv(f.id, seq)) return;
    AN.cvDirty = true;
    entwurfMerken(f.id, "cv", JSON.parse(JSON.stringify(AN.fall.cv)));
    clearTimeout(AN.saveTimer);
    AN.saveTimer = setTimeout(cvJetztSpeichern, 900);
    zeichneRechts();
  };
  $$("[data-p]", el).forEach((inp) => inp.addEventListener("input", () => {
    if (!anIstAktiv(f.id, seq)) return;
    setzePfad(AN.fall.cv, inp.dataset.p, eingabeZuWert(inp));
    aenderung();
  }));
  $$("[data-add]", el).forEach((b) => b.addEventListener("click", () => {
    if (!anIstAktiv(f.id, seq)) return;
    AN.fall.cv[b.dataset.add].push(JSON.parse(JSON.stringify(EDIT_LEER[b.dataset.add])));
    aenderung(); zeichnePanel();
  }));
  $$("[data-del]", el).forEach((b) => b.addEventListener("click", () => {
    if (!anIstAktiv(f.id, seq)) return;
    const [sek, i] = b.dataset.del.split(".");
    AN.fall.cv[sek].splice(+i, 1);
    aenderung(); zeichnePanel();
  }));
}

/* ---------- 5. Anschreiben ---------- */
function pAnschreiben(f) {
  if (!f.cv) return `<div class="leer">Bitte zuerst den Lebenslauf festlegen.</div>`;
  const a = f.anschreiben || (anManuell(f) ? { text: "", bearbeitet: true } : null);
  if (!a) {
    return `<p>${anKiName()} schreibt ein Anschreiben (DIN 5008, Sie-Form, genau eine Seite) auf Basis der Stellenanalyse und deines angepassten Lebenslaufs. Länge, Absätze, Anrede und unbelegte Zahl-Angaben werden anschließend geprüft. Du kannst den gesamten Text frei ändern.</p>
      <div class="an-fuss"><button class="btn btn-primary" id="an-erzeugen">${ICON.spark}Anschreiben automatisch erstellen</button></div>`;
  }
  const woerter = a.text.trim().split(/\s+/).filter(Boolean).length;
  const zeilen = Math.max(8, Math.min(20, a.text.split("\n").length + 3));
  return `
    <div class="an-meta"><span class="chip ${a.bearbeitet ? "info" : "neu"}">${a.bearbeitet ? "manuell bearbeitet" : "automatisch erstellt"}</span>
      <span class="chip" id="an-woerter">${woerter} Wörter</span>
      <span class="muted small" id="an-brief-status" role="status">${AN.briefDirty ? "Ungespeichert …" : ""}</span>
      <button type="button" class="btn btn-sm an-sprung-vorschau" id="an-zur-vorschau">Zur Vorschau ↓</button></div>
    ${a.pruefung ? `<div class="hinweis ${a.pruefung.hinweise.length || a.pruefung.unbelegt.length ? "" : "info"}">${ICON.bell}<div>
      <b>Prüfung des Entwurfs:</b> ${a.pruefung.woerter} Wörter im Fließtext, ${a.pruefung.absaetze} Absätze, Anrede ${a.pruefung.anrede_ok ? "vorhanden" : "fehlt"}.
      ${a.pruefung.hinweise.length ? `<ul class="an-hinweis-liste">${a.pruefung.hinweise.map((h) => `<li>${esc(h)}</li>`).join("")}</ul>` : ""}
      ${a.pruefung.unbelegt.length ? `<div>Im Lebenslauf, in der Analyse und im Profil nicht belegt – bitte prüfen oder streichen: ${a.pruefung.unbelegt.map((x) => `<span class="chip warn">${esc(x)}</span>`).join(" ")}</div>` : ""}
    </div></div>` : ""}
    <label class="feld">Gesamter Text des Anschreibens
      <textarea id="an-brief" data-fall-id="${esc(f.id)}" rows="${zeilen}" class="an-brief">${esc(a.text)}</textarea></label>
    <ul class="an-hinweis-liste muted small">
      <li>Kopfdaten (Absender, Empfänger, Datum) setzt das Cockpit nach DIN 5008.</li>
      <li>Die erste Zeile mit „Betreff:“ wird fett gesetzt; Absätze mit Leerzeile trennen.</li>
    </ul>
    <div class="an-fuss"><button class="btn" id="an-neu-erzeugen" ${anManuell(f) ? "hidden" : ""}>${ICON.refresh}Neu erstellen</button>
      <button class="btn btn-primary" id="an-weiter">Weiter: Abschluss</button></div>`;
}

async function briefSpeichern() {
  clearTimeout(AN.saveTimer);
  if (AN.briefSavePromise) return AN.briefSavePromise;
  if (!AN.briefDirty || !AN.fall) return true;
  AN.briefSavePromise = (async () => {
    while (AN.briefDirty && AN.fall) {
      const fall = AN.fall;
      const fallId = fall.id;
      const feld = $("#an-brief")?.dataset.fallId === fallId ? $("#an-brief") : null;
      const text = feld ? feld.value : (fall.anschreiben?.text ?? "");
      const statusEl = $("#an-brief-status");
      if (statusEl && AN.fall?.id === fallId) statusEl.textContent = "Speichert …";
      AN.briefDirty = false;
      const r = await sicher(() => api("/api/analyse/fall/anschreiben_speichern", { id: fallId, text }));
      if (!r) {
        entwurfMerken(fallId, "anschreiben", text);
        if (AN.fall?.id === fallId) {
          AN.briefDirty = true;
          AN.saveFehler = true;
          const curStatus = $("#an-brief-status");
          if (curStatus) curStatus.textContent = "Speichern fehlgeschlagen";
          aktualisiereEntwurfBanner();
        }
        return false;
      }
      if (!AN.briefDirty) entwurfLoeschen(fallId, "anschreiben");
      if (AN.fall?.id === fallId) {
        if (!AN.briefDirty) {
          AN.fall.anschreiben = r.fall.anschreiben;
          AN.fall.abschluss = r.fall.abschluss;
          AN.saveFehler = false; AN.restoredDraft = false; AN.flushFehler = null;
          aktualisiereEntwurfBanner();
        }
        const curStatus = $("#an-brief-status");
        if (curStatus) curStatus.textContent = AN.briefDirty ? "Ungespeichert …" : "Gespeichert";
      }
    }
    return true;
  })();
  try {
    return await AN.briefSavePromise;
  } finally {
    AN.briefSavePromise = null;
  }
}

function vAnschreiben(el, f) {
  const seq = AN.fallRouteSeq;
  $("#an-erzeugen", el)?.addEventListener("click", () => lauf(`${anKiName()} schreibt das Anschreiben … ca. 20–60 Sekunden.`,
    () => api("/api/analyse/fall/anschreiben", { id: f.id }), () => { AN.vorschauTab = "brief"; }));
  $("#an-neu-erzeugen", el)?.addEventListener("click", async () => {
    if (!anIstAktiv(f.id, seq)) return;
    if ((f.anschreiben?.bearbeitet || AN.briefDirty) && !(await bestaetige("Dein manuell bearbeiteter Text wird überschrieben. Fortfahren?", "Anschreiben neu erzeugen"))) return;
    clearTimeout(AN.saveTimer);
    clearTimeout(AN.rechtsTimer);
    lauf(`${anKiName()} schreibt das Anschreiben neu …`, () => api("/api/analyse/fall/anschreiben", { id: f.id }),
      () => { AN.vorschauTab = "brief"; });
  });
  $("#an-zur-vorschau", el)?.addEventListener("click", () => {
    const reduziert = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    $("#an-rechts")?.scrollIntoView({ behavior: reduziert ? "auto" : "smooth", block: "start" });
  });
  $("#an-brief", el)?.addEventListener("input", (e) => {
    if (!anIstAktiv(f.id, seq)) return;
    AN.briefDirty = true;
    AN.fall.anschreiben ||= { text: "", bearbeitet: true };
    AN.fall.anschreiben.text = e.target.value;
    entwurfMerken(f.id, "anschreiben", e.target.value);
    $("#an-woerter", el).textContent = `${e.target.value.trim().split(/\s+/).filter(Boolean).length} Wörter`;
    const statusEl = $("#an-brief-status", el);
    if (statusEl) statusEl.textContent = "Ungespeichert …";
    clearTimeout(AN.saveTimer);
    AN.saveTimer = setTimeout(briefSpeichern, 900);
    clearTimeout(AN.rechtsTimer);
    AN.rechtsTimer = setTimeout(() => { if (anIstAktiv(f.id, seq)) zeichneRechts(); }, 900);
  });
  $("#an-weiter", el)?.addEventListener("click", async () => {
    if (!anIstAktiv(f.id, seq)) return;
    if (!$("#an-brief", el).value.trim()) {
      toast("Trage zuerst dein Anschreiben ein.", true);
      $("#an-brief", el).focus();
      return;
    }
    if (!(await briefSpeichern())) {
      if (anIstAktiv(f.id, seq)) zeichneFall();
      return;
    }
    if (anIstAktiv(f.id, seq)) gehZu(5, { fokus: true });
  });
}

/* ---------- 6. Abschluss ---------- */
function trackerTreffer() {
  const t = AN.fall;
  const rows = state.tracker || [];
  const verknuepft = rows.filter(r => r["Analyse-ID"] === t.id);
  if (verknuepft.length) return verknuepft;
  const link = (t.link || "").trim();
  const norm = wert => (wert || "").trim().toLowerCase();
  return rows.filter(r => {
    if (link && r.Link) return r.Link.trim() === link;
    return norm(t.firma) && norm(r.Firma) === norm(t.firma) && norm(r.Position) === norm(t.titel);
  });
}

function eindeutigerEintrag(treffer) {
  if (treffer.length !== 1) return null;
  const r = treffer[0];
  return r["Analyse-ID"] === AN.fall.id || (AN.fall.link && r.Link === AN.fall.link) ? r : null;
}

function anPipeline() {
  const f = AN.fall;
  const treffer = trackerTreffer();
  if (eindeutigerEintrag(treffer)) {
    location.hash = "#pipeline?id=" + treffer[0].id;
    return;
  }
  const neu = (separat = false) => eintragDialog(null, {
    ...AN.tracker, Firma: f.firma, Position: f.titel, fall_id: f.id, separat
  });
  if (!treffer.length) return neu();
  dialog(`<div class="dialog-body"><h2>Welche Bewerbung gehört zur Stelle?</h2>
    ${treffer.map(r => `<a class="btn" data-schliessen href="#pipeline?id=${r.id}">${esc(r.Firma)} · ${esc(r.Position)} · ${esc(r.Status)} · ${esc(r["Erstellt am"])} · ${esc(r.Link || r.Notizen || "")}</a>`).join("")}
    </div><div class="dialog-foot"><button class="btn" data-schliessen>Abbrechen</button>
    <button class="btn" id="an-separat">Separate Bewerbung anlegen</button></div>`, d => {
    $("#an-separat", d).onclick = () => { d.close(); neu(true); };
  });
}

function pAbschluss(f) {
  if (!f.cv) return `<div class="leer">Lebenslauf und Anschreiben müssen fertig sein.</div>`;
  const ab = f.abschluss || {};
  const q = (AN.mappeQuellen || []).filter((x) => /^unterlagen\//.test(x.pfad));
  const tr = eindeutigerEintrag(trackerTreffer());
  const dl = (pfad) => pfad ? `<a class="btn btn-sm" href="${anUrl(pfad)}">${AN_ICON.dl}Herunterladen</a>
    <button type="button" class="btn btn-sm" data-oeffnen="${esc(pfad)}">Öffnen</button>` : "";
  return `
    <div class="an-abschluss">
      <div class="an-ab-gruppe">
        <div class="an-ab-label">Standardexport</div>
        ${f.anschreiben?.text?.trim() ? "" : '<button type="button" class="btn" id="an-fehlt-brief">Für die Mappe zuerst Anschreiben ergänzen</button>'}
        <div class="an-ab-karte primaer mehrzeilig"><div class="an-ab-zeile"><div><b>Bewerbungsmappe</b><div class="muted small">${ab.mappe ? esc(ab.mappe) : "Deckblatt + Anschreiben + Lebenslauf + gewählte Nachweise in einer PDF"}</div></div>
          <div class="an-ab-akt">${dl(ab.mappe)}<button type="button" class="btn btn-sm btn-primary" id="an-mappe" ${f.anschreiben?.text?.trim() ? "" : "disabled"}>${ab.mappe ? "Mappe neu bauen" : "Mappe bauen"}</button></div></div>
          ${q.length ? `<div class="vorschau-titel" style="margin-top:8px">Zertifikate &amp; Nachweise beilegen</div>
            <div class="imp-liste">${q.map((x) => `<label class="check"><input type="checkbox" data-beilage="${esc(x.pfad)}" ${AN.unterlagenWahl.has(x.pfad) ? "checked" : ""}> ${esc(x.name)}</label>`).join("")}</div>` : ""}</div>
      </div>

      <div class="an-ab-gruppe">
        <div class="an-ab-label">Einzelne PDFs</div>
        <div class="an-ab-karte"><div><b>Lebenslauf</b><div class="muted small">${ab.cv_pdf ? esc(ab.cv_pdf) : "als PDF (ATS-lesbar) speichern"}</div></div>
          <div class="an-ab-akt">${dl(ab.cv_pdf)}<button type="button" class="btn btn-sm btn-soft" id="an-cv-pdf">${ab.cv_pdf ? "Neu erzeugen" : "PDF erzeugen"}</button></div></div>
        <div class="an-ab-karte"><div><b>Anschreiben</b><div class="muted small">${ab.anschreiben_pdf ? esc(ab.anschreiben_pdf) : "als PDF im Briefformat speichern"}</div></div>
          <div class="an-ab-akt">${dl(ab.anschreiben_pdf)}<button type="button" class="btn btn-sm btn-soft" id="an-br-pdf" ${f.anschreiben?.text?.trim() ? "" : "disabled"}>${ab.anschreiben_pdf ? "Neu erzeugen" : "PDF erzeugen"}</button></div></div>
      </div>

      <div class="an-ab-gruppe">
        <div class="an-ab-label">Nachverfolgung</div>
        <div class="an-ab-karte"><div><b>Tracker</b><div class="muted small">${tr ? `Bereits als „${esc(pipelineStatusLabel(tr.Status))}“ in der Pipeline erfasst` : "Eintrag „vorbereitet“ in der Pipeline anlegen"}</div></div>
          <div class="an-ab-akt">${tr
            ? `<span class="chip ok">Im Tracker</span><a class="btn btn-sm" href="#pipeline?id=${tr.id}">In Pipeline öffnen</a>`
            : `<button type="button" class="btn btn-sm" id="an-tracker">${ICON.pipe}Eintragen</button>`}</div></div>
      </div>

      <div class="an-ab-gruppe an-ab-trenn">
        <div class="an-ab-label">Master-Bibliothek (optional)</div>
        <div class="an-ab-karte nebensache"><div><b>Stammdaten aktualisieren</b><div class="muted small">Diesen Lebenslauf als Master im Editor übernehmen (Sicherung wird angelegt)</div></div>
          <div class="an-ab-akt"><button type="button" class="btn btn-sm" id="an-stamm">Als Stammdaten laden</button></div></div>
      </div>
    </div>`;
}

function anCvBereit(c) {
  return c?.erfahrung?.some(r => r.rolle?.trim() || r.firma?.trim())
    || c?.bildung?.some(r => r.abschluss?.trim() || r.institution?.trim());
}

async function anPdfs(brauchtCv, brauchtBrief, fallId, seq) {
  const f = AN.fall;
  if (!anIstAktiv(fallId, seq)) return null;
  if (brauchtCv && anManuell(f) && !anCvBereit(f.cv)) {
    toast("Ergänze zuerst eine Station oder deinen Bildungsweg.", true);
    return null;
  }
  const name = [CV.profil.persoenlich.vorname, CV.profil.persoenlich.nachname].filter(Boolean).join(" ");
  if (!name) { toast("Bitte zuerst im Profil deinen Namen eintragen", true); return null; }
  if (!CV.chrome) { toast("Für den PDF-Export wird Google Chrome gebraucht", true); return null; }
  const erg = {};
  if (brauchtCv) {
    const r = await sicher(() => api("/api/cv/pdf", { html: cvHtmlFuer(f.cv, AN.cvZoom), name, zusatz: f.firma || f.titel, eine_seite: f.cv.design.eine_seite }));
    if (!r || !anIstAktiv(fallId, seq)) return null;
    erg.cv_pdf = r.pfad;
  }
  if (brauchtBrief) {
    const r = await sicher(() => api("/api/analyse/fall/anschreiben_pdf", { id: fallId }));
    if (!r || !anIstAktiv(fallId, seq)) return null;
    erg.anschreiben_pdf = r.pfad;
  }
  const r = await sicher(() => api("/api/analyse/fall/abschluss", { id: fallId, ...erg }));
  if (!r || !anIstAktiv(fallId, seq)) return null;
  AN.fall = r.fall;
  return AN.fall.abschluss;
}

function vAbschluss(el, f) {
  $("#an-fehlt-brief", el)?.addEventListener("click", () => gehZu(4));
  const seq = AN.fallRouteSeq;
  if (!AN.mappeQuellen) {
    api("/api/unterlagen").then((u) => {
      AN.mappeQuellen = u.quellen;
      if (anIstAktiv(f.id, seq) && AN.schritt === 5 && !AN.busy) zeichnePanel();
    }).catch(() => { AN.mappeQuellen = []; });
  }
  const neu = async (cv, brief, btn) => {
    if (btn) btn.disabled = true;
    try {
      const ok = await anPdfs(cv, brief, f.id, seq);
      if (ok && anIstAktiv(f.id, seq)) { toast("PDF gespeichert in bewerbungen/"); zeichnePanel(); }
    } finally {
      if (btn?.isConnected) btn.disabled = false;
    }
  };
  $("#an-cv-pdf", el)?.addEventListener("click", (e) => neu(true, false, e.currentTarget));
  $("#an-br-pdf", el)?.addEventListener("click", (e) => neu(false, true, e.currentTarget));
  $$("[data-beilage]", el).forEach((cb) => cb.addEventListener("change", () => {
    cb.checked ? AN.unterlagenWahl.add(cb.dataset.beilage) : AN.unterlagenWahl.delete(cb.dataset.beilage);
  }));
  $("#an-mappe", el)?.addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    try {
      const ab = await anPdfs(true, true, f.id, seq);
      if (ab && anIstAktiv(f.id, seq)) {
        const teile = [{ art: "datei", pfad: ab.anschreiben_pdf, titel: "Anschreiben" }, { art: "datei", pfad: ab.cv_pdf, titel: "Lebenslauf" },
          ...[...AN.unterlagenWahl].map((pfad) => ({ art: "datei", pfad }))];
        const r = await sicher(() => api("/api/mappe", { firma: f.firma, rolle: f.titel, deckblatt: true, teile }));
        if (r && anIstAktiv(f.id, seq)) {
          const s = await sicher(() => api("/api/analyse/fall/abschluss", { id: f.id, mappe: r.pfad }));
          if (s && anIstAktiv(f.id, seq)) AN.fall = s.fall;
          toast(`Bewerbungsmappe fertig (${r.seiten} Seiten, ${(r.groesse / 1048576).toFixed(1)} MB)`);
          if (r.warnung) toast(r.warnung, true);
        }
      }
    } finally {
      if (anIstAktiv(f.id, seq)) zeichnePanel();
    }
  });
  $("#an-tracker", el)?.addEventListener("click", anPipeline);
  $("#an-stamm", el)?.addEventListener("click", async () => {
    if (!(await bestaetige("Den Master-Lebenslauf im Editor durch diese angepasste Version ersetzen? Der bisherige wird als lebenslauf.json.bak gesichert.", "Als Stammdaten übernehmen"))) return;
    if (await sicher(() => api("/api/analyse/fall/stammdaten", { id: f.id }), "Als Stammdaten übernommen")) await ladeCv(true);
  });
}

/* ================================================================
   RECHTE SEITE: VORSCHAU
   ================================================================ */
function cvHtmlFuer(c, zoom = 1) {
  const alt = CV.cv;
  CV.cv = c;
  try { return cvDokument(zoom); } finally { CV.cv = alt; }
}

/* Vorschau = das echte PDF (Seitenränder und Umbrüche wie im Export). */
async function pdfRahmen(rahmen, holen, danach = null) {
  const nr = (AN.vorschauNr = (AN.vorschauNr || 0) + 1);
  rahmen.style.height = "";
  rahmen.innerHTML = `<div class="small" style="padding:24px;color:var(--paper-muted)">Vorschau wird erstellt …</div>`;
  let r;
  try { r = await holen(); } catch (e) {
    if (nr === AN.vorschauNr && rahmen.isConnected) {
      const msg = !e.message || e.message === "Failed to fetch"
        ? "Verbindung zum Server unterbrochen – Vorschau konnte nicht erstellt werden."
        : e.message;
      rahmen.style.height = "";
      rahmen.innerHTML = `<div class="hinweis" style="margin:16px" role="alert">${ICON.bell}<div style="flex:1 1 200px"><b>PDF-Vorschau nicht verfügbar:</b> ${esc(msg)}</div><button type="button" class="btn btn-sm" data-pdf-retry>Erneut laden</button></div>`;
      $("[data-pdf-retry]", rahmen)?.addEventListener("click", () => pdfRahmen(rahmen, holen, danach));
    }
    return null;
  }
  if (nr !== AN.vorschauNr || !rahmen.isConnected) return null;   // neuere Anfrage läuft
  const bytes = Uint8Array.from(atob(r.pdf), (c) => c.charCodeAt(0));
  if (AN.pdfUrl) URL.revokeObjectURL(AN.pdfUrl);
  AN.pdfUrl = URL.createObjectURL(new Blob([bytes], { type: "application/pdf" }));
  const frame = document.createElement("iframe");
  frame.className = "an-iframe";
  frame.title = "PDF-Vorschau";
  frame.src = `${AN.pdfUrl}#toolbar=0&navpanes=0&view=FitH`;
  const h = Math.max(1, r.seiten) * A4_PX.h;
  frame.style.height = `${h}px`;
  const sk = Math.min(1, rahmen.clientWidth / A4_PX.b);
  frame.style.transform = `scale(${sk})`;
  rahmen.style.height = `${h * sk}px`;
  rahmen.innerHTML = "";
  rahmen.append(frame);
  if (danach) danach(r);
  return r;
}

function cvIframe(rahmen, c, passeAn = true) {
  return pdfRahmen(rahmen, () => api("/api/cv/vorschau", { html: cvHtmlFuer(c, 1), eine_seite: !!c.design.eine_seite }), (r) => {
    if (passeAn) AN.cvZoom = r.zoom;
    const info = $("#an-seiten");
    if (info && passeAn) {
      info.textContent = `${r.seiten} Seite${r.seiten > 1 ? "n" : ""} · A4`
        + (r.zoom < 1 ? ` · auf ${Math.round(r.zoom * 100)} % verkleinert` : "")
        + (r.seiten > 2 ? " – ein Lebenslauf sollte höchstens 2 Seiten haben" : "");
    }
  });
}

function briefIframe(rahmen, f) {
  return pdfRahmen(rahmen, () => api("/api/analyse/fall/anschreiben_vorschau", { id: f.id, text: f.anschreiben?.text || "" }), (r) => {
    const info = $("#an-seiten");
    if (info) info.textContent = r.seiten === 1 ? "1 Seite · A4 · DIN 5008" : `${r.seiten} Seiten – ein Anschreiben sollte genau eine Seite haben, bitte kürzen`;
  });
}

async function zeichneRechts({ fokusArt = null } = {}) {
  const el = $("#an-rechts");
  const f = AN.fall;
  if (!el || !f) return;
  const seq = AN.fallRouteSeq;
  const s = AN.schritt;
  let art = "anzeige";
  if (s === 2) art = AN.vorschauCv ? "cv" : "anzeige";
  else if (s >= 3) art = AN.vorschauTab === "brief" ? "brief" : "cv";
  if (art === "brief" && !f.anschreiben) art = f.cv ? "cv" : "anzeige";
  if (art === "cv" && !(s === 2 ? AN.vorschauCv : f.cv)) art = "anzeige";

  const titel = { anzeige: ["STELLENANZEIGE", f.titel], cv: ["LEBENSLAUF", s === 2 ? (AN.cvListe?.find((c) => c.id === AN.vorschauCv)?.name || "") : (AN.cvListe?.find((c) => c.id === f.cv_id)?.name || "Arbeitskopie")],
    brief: ["ANSCHREIBEN", f.firma || f.titel] }[art];
  el.innerHTML = `
    <div class="card an-r-kopf"><div class="an-r-titel"><span>${titel[0]}</span><b>${esc(titel[1])}</b></div>
      ${s >= 3 && f.cv && f.anschreiben ? `<div class="segment" role="group" aria-label="Dokumentvorschau wählen"><button type="button" data-rt="cv" class="${art === "cv" ? "an" : ""}" aria-pressed="${art === "cv"}">Lebenslauf</button><button type="button" data-rt="brief" class="${art === "brief" ? "an" : ""}" aria-pressed="${art === "brief"}">Anschreiben</button></div>` : ""}</div>
    ${art === "anzeige" ? "" : `<div class="card an-r-leiste"><span class="muted small" id="an-seiten"></span></div>`}
    <div class="an-r-papier" id="an-papier"></div>`;
  $$("[data-rt]", el).forEach((b) => b.addEventListener("click", () => { AN.vorschauTab = b.dataset.rt; zeichneRechts({ fokusArt: b.dataset.rt }); }));
  if (fokusArt) $(`[data-rt="${fokusArt}"]`, el)?.focus({ preventScroll: true });
  const papier = $("#an-papier", el);
  if (art === "anzeige") {
    papier.innerHTML = `<div class="an-anzeige">${f.text ? esc(f.text) : `<span class="muted">Der Anzeigentext ist noch nicht geladen.${f.link ? " Die Analyse versucht, die Seite direkt abzurufen." : ""}</span>`}</div>`;
  } else if (art === "cv") {
    let c = f.cv;
    if (s === 2) {
      const x = await anCvHolen(AN.vorschauCv);
      if (!anIstAktiv(f.id, seq) || !papier.isConnected) return;
      c = x?.lebenslauf;
    }
    if (!c) return;
    const rahmen = document.createElement("div");
    rahmen.className = "an-papier-rahmen";
    papier.append(rahmen);
    cvIframe(rahmen, c, s !== 2);
  } else {
    const rahmen = document.createElement("div");
    rahmen.className = "an-papier-rahmen";
    papier.append(rahmen);
    briefIframe(rahmen, f);
  }
}

if (!AN.navGuard) {
  AN.navGuard = true;
  window.addEventListener("pagehide", () => { if (AN.fall) entwurfSchnappschuss(AN.fall); });
  window.addEventListener("beforeunload", () => { if (AN.fall) entwurfSchnappschuss(AN.fall); });
  document.addEventListener("click", async (e) => {
    if (e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const link = e.target.closest("a[href^='#']");
    if (!link || !anHatUngespeicherteAenderung()) return;
    const zielHash = link.getAttribute("href");
    if (!zielHash || zielHash === location.hash) return;
    const aktuellId = AN.fall.id;
    const seq = AN.fallRouteSeq;
    if (!anIstAktiv(aktuellId, seq)) return;
    if (zielHash.startsWith(`#analyse?fall=${encodeURIComponent(aktuellId)}`)) return;
    e.preventDefault();
    const ok = await anFlushSpeichern();
    if (!anIstAktiv(aktuellId, seq)) return;
    if (ok) {
      location.hash = zielHash;
    } else {
      if (typeof setzeMenue === "function") setzeMenue(false);
      AN.flushFehler = { hash: zielHash };
      zeichneFall();
      $("#an-flush-retry")?.focus({ preventScroll: true });
    }
  });
}

VIEWS.analyse = renderAnalyse;
