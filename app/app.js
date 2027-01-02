/* JobScout Cockpit – Frontend (Vanilla JS, keine Abhängigkeiten) */
"use strict";

const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const STATUS_CHIP = {
  vorbereitet: "", beworben: "info", "follow-up": "warn",
  eingeladen: "neu", interview: "neu", "entscheidung offen": "warn", absage: "bad", angebot: "ok",
};
const ICON = {
  doc: '<svg viewBox="0 0 24 24"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/></svg>',
  ext: '<svg viewBox="0 0 24 24"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg>',
  finder: '<svg viewBox="0 0 24 24"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>',
  plus: '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>',
  spark: '<svg viewBox="0 0 24 24"><path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 17l.7 2 .3.3 2 .7-2 .7-.3.3-.7 2-.7-2-.3-.3-2-.7 2-.7.3-.3z"/></svg>',
  send: '<svg viewBox="0 0 24 24"><path d="M22 2L11 13M22 2l-7 20-4-9-9-4z"/></svg>',
  check: '<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
  bell: '<svg viewBox="0 0 24 24"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.7 21a2 2 0 0 1-3.4 0"/></svg>',
  brief: '<svg viewBox="0 0 24 24"><rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>',
  star: '<svg viewBox="0 0 24 24"><path d="M12 3l2.6 5.6 6 .7-4.5 4.1 1.2 6L12 16.5 6.7 19.4l1.2-6L3.4 9.3l6-.7z"/></svg>',
  pipe: '<svg viewBox="0 0 24 24"><rect x="3" y="4" width="5" height="16" rx="1.5"/><rect x="10" y="4" width="5" height="11" rx="1.5"/><rect x="17" y="4" width="4" height="7" rx="1.5"/></svg>',
  term: '<svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9l3 3-3 3M13 15h4"/></svg>',
  refresh: '<svg viewBox="0 0 24 24"><path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/></svg>',
  chat: '<svg viewBox="0 0 24 24"><path d="M21 15a2 2 0 0 1-2 2H8l-5 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>',
  trash: '<svg viewBox="0 0 24 24"><path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/></svg>',
  upload: '<svg viewBox="0 0 24 24"><path d="M12 15V3M7 8l5-5 5 5"/><path d="M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/></svg>',
};

const STELLEN_FILTER = { q: "", min: 0, nurNeu: false, remote: false, quelle: "", ohneTracker: false };
const TOP_STELLEN_FILTER = { ...STELLEN_FILTER, min: 50, nurNeu: true, ohneTracker: true };
const TOP_STELLEN_ROUTE = "#stellen?filter=top";

const AUSWAHL_KEY = "jobscout.auswahl";
const allgemeineStellenFilter = { ...STELLEN_FILTER };
const state = {
  status: null, jobs: [], jobsStand: null, tracker: [], statuswerte: [],
  auswahl: new Map(), auswahlGeladen: false, offen: new Set(),
  filter: allgemeineStellenFilter, stellenRoute: "",
  stellenFilterMehrOffen: false, stellenDropAbort: null,
  pipelineFilter: "alle", pipelineAnsicht: null, pipelineMarkiert: null,
  limit: 60, taskPollTimers: {}, routeSeq: 0,
  dialogSeq: 0, claudeDialogLauf: null,
  ivFirma: "", ivPosition: "", ivDatum: "", ivPartner: "", ivLaeuft: null, ivDaten: null, ivChat: null,
  tasks: { scout: { status: "bereit", log: "" }, radar: { status: "bereit", log: "" } },
  followupTage: 12, ladeFehler: [],
};

const VIEW_SCRIPTS = {
  einstellungen: ["/praeferenzen.js", "/einstellungen.js"],
  profil: ["/lebenslauf.js"],
  lebenslauf: ["/lebenslauf.js"],
  dokumente: ["/lebenslauf.js"],
  analyse: ["/lebenslauf.js", "/analyse.js"],
  formulieren: ["/lebenslauf.js", "/formulieren.js"],
};
const _skriptCache = new Map();
function ladeSkript(src) {
  if (_skriptCache.has(src)) return _skriptCache.get(src);
  const p = new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = src;
    s.onload = resolve;
    s.onerror = () => {
      _skriptCache.delete(src);
      reject(new Error(`Modul ${src} konnte nicht geladen werden`));
    };
    document.body.append(s);
  });
  _skriptCache.set(src, p);
  return p;
}
async function ensureScripts(liste) {
  for (const src of liste) await ladeSkript(src);
}

/* ---------- API ---------- */
async function api(pfad, daten) {
  const opt = daten === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-JobScout": "1" },
    body: JSON.stringify(daten),
  };
  const res = await fetch(pfad, opt);
  const json = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (json.handoff) {
      // Übergabe-Modus: Der Prompt wurde erzeugt – nicht als Fehler oder
      // fertiges Ergebnis weiterreichen, sondern den Handoff-Dialog öffnen.
      zeigeHandoffDialog(json);
      const e = new Error(json.fehler || "Übergabe-Modus: Prompt wurde erstellt.");
      e.handoff = true;
      throw e;
    }
    const e = new Error(json.fehler || `Fehler ${res.status}`);
    e.konflikt = json.konflikt || null;
    throw e;
  }
  return json;
}

function toast(text, fehler = false, aktion = null) {
  const el = document.createElement("div");
  el.className = "toast" + (fehler ? " fehler" : "");
  const msg = document.createElement("span");
  msg.textContent = text;
  el.append(msg);
  let timer = null;
  const weg = () => {
    clearTimeout(timer);
    timer = null;
    document.removeEventListener("visibilitychange", sichtbar);
    if (el.classList.contains("weg")) return;
    el.classList.add("weg");
    el.addEventListener("transitionend", (e) => { if (e.target === el) el.remove(); });
    setTimeout(() => el.remove(), 300); // Fallback, falls kein transitionend kommt
  };
  if (aktion) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn btn-sm toast-btn";
    btn.textContent = aktion.label;
    btn.addEventListener("click", async () => {
      weg();
      await aktion.fn();
    });
    el.append(btn);
  }
  $("#toasts").append(el);
  // Restzeit merken: Timer pausiert bei Mauszeiger auf dem Toast und in verstecktem Tab
  let rest = aktion ? 8000 : fehler ? 6000 : 3500, start = 0;
  const lauf = () => { if (timer || document.hidden || el.matches(":hover") || el.classList.contains("weg")) return; start = Date.now(); timer = setTimeout(weg, rest); };
  const pause = () => { if (!timer) return; clearTimeout(timer); timer = null; rest -= Date.now() - start; };
  const sichtbar = () => (document.hidden ? pause() : lauf());
  el.addEventListener("mouseenter", pause);
  el.addEventListener("mouseleave", lauf);
  document.addEventListener("visibilitychange", sichtbar);
  lauf();
}

async function sicher(fn, erfolg) {
  try {
    const r = await fn();
    if (erfolg) toast(erfolg);
    return r;
  } catch (e) {
    if (!e.handoff) toast(e.message, true);
    return null;
  }
}

function zeichneLadeFehler() {
  const el = $("#lade-fehler");
  if (!el) return;
  if (!state.ladeFehler.length) {
    el.hidden = true;
    el.innerHTML = "";
    return;
  }
  el.hidden = false;
  el.innerHTML = `${ICON.bell}
    <div><b>Nicht alle Daten geladen:</b> ${state.ladeFehler.map(esc).join(" · ")}</div>
    <button type="button" class="btn btn-sm" id="neu-laden" style="margin-left:auto">Erneut laden</button>`;
  $("#neu-laden").addEventListener("click", async () => {
    await ladeAlles();
    await route();
  });
}

async function ladeAlles() {
  const namen = ["Status", "Stellen", "Tracker"];
  const antworten = await Promise.allSettled([
    api("/api/status"), api("/api/jobs"), api("/api/tracker"),
  ]);
  const fehler = [];
  const [status, jobs, tracker] = antworten.map((a, i) => {
    if (a.status === "fulfilled") return a.value;
    fehler.push(`${namen[i]} (${a.reason?.message || "nicht erreichbar"})`);
    return null;
  });
  if (status) {
    state.status = status;
    for (const [k, v] of Object.entries(status.tasks || {})) {
      state.tasks[k] = { ...(state.tasks[k] || {}), ...v };
      if (v?.status === "läuft" && !state.taskPollTimers[k]) {
        beobachteTask(k);
      }
    }
  }
  if (jobs) {
    state.jobs = jobs.jobs;
    state.aussortiert = jobs.aussortiert || [];
    state.jobsStand = jobs.stand;
    gleicheAuswahlAb();
  }
  if (tracker) {
    state.tracker = tracker.eintraege;
    state.trackerStand = tracker.stand;
    state.statuswerte = tracker.statuswerte;
    state.statuslabels = tracker.statuslabels;
    state.kalender = tracker.kalender;
    state.followupTage = tracker.followup_tage ?? state.followupTage;
    state.kalibrierung = tracker.kalibrierung || null;
  } else if (status?.followup_tage) {
    state.followupTage = status.followup_tage;
  }
  state.ladeFehler = fehler;
  if (state.status) {
    aktualisiereSidebar();
  } else {
    $("#lauf-dot").className = "dot bad";
    $("#lauf-text").textContent = "Status nicht geladen";
    aktualisiereTaskUI("scout");
    aktualisiereTaskUI("radar");
  }
  zeichneLadeFehler();
  return fehler;
}

function taskKlasse(status) {
  const s = String(status || "");
  if (s === "läuft") return "run";
  if (s.startsWith("fehler")) return "bad";
  if (s === "fertig") return "ok";
  return "bereit";
}

function aktualisiereTaskUI(name) {
  const info = state.tasks[name] || state.status?.tasks?.[name] || { status: "bereit", log: "" };
  const klasse = taskKlasse(info.status);
  if (name === "scout") {
    const dot = $("#lauf-dot");
    const txt = $("#lauf-text");
    if (dot && txt) {
      if (!state.status && klasse === "bereit") {
        dot.className = "dot bad";
        txt.textContent = "Status nicht geladen";
      } else if (klasse === "run") {
        dot.className = "dot run";
        txt.textContent = "Suche läuft …";
      } else if (klasse === "bad") {
        dot.className = "dot bad";
        txt.textContent = `Suche fehlgeschlagen`;
      } else if (klasse === "ok") {
        dot.className = "dot ok";
        txt.textContent = `Suche fertig · ${fmtDatumText(state.status?.letzter_lauf)}`;
      } else {
        dot.className = "dot ok";
        txt.textContent = `Letzter Lauf: ${fmtDatumText(state.status?.letzter_lauf)}`;
      }
    }
  }
  const chip = $(`[data-task-status="${name}"]`);
  if (chip) {
    chip.textContent = info.status;
    chip.className = `chip ${klasse === "run" ? "warn" : klasse === "bad" ? "bad" : "ok"}`;
  }
  const log = $(`[data-task-log="${name}"]`);
  if (log && info.log !== undefined) {
    log.textContent = info.log || "– noch kein Log –";
    log.scrollTop = log.scrollHeight;
  }
  $$(`[data-task="${name}"]`).forEach((btn) => {
    btn.dataset.idleHtml ??= btn.innerHTML;
    btn.classList.toggle("btn-danger", klasse === "bad");
    if (klasse === "run") {
      btn.disabled = true;
      btn.setAttribute("aria-busy", "true");
      btn.innerHTML = `<span class="an-spin" aria-hidden="true"></span>${name === "scout" ? "Suche läuft …" : "Radar läuft …"}`;
    } else if (klasse === "bad") {
      btn.disabled = false;
      btn.removeAttribute("aria-busy");
      btn.innerHTML = `${ICON.refresh}${name === "scout" ? "Suche fehlgeschlagen – erneut" : "Radar fehlgeschlagen – erneut"}`;
    } else if (klasse === "ok") {
      btn.disabled = false;
      btn.removeAttribute("aria-busy");
      btn.innerHTML = `${ICON.check}${name === "scout" ? "Suche fertig – neu suchen" : "Radar aktuell – neu berechnen"}`;
    } else {
      btn.disabled = false;
      btn.removeAttribute("aria-busy");
      btn.innerHTML = btn.dataset.idleHtml;
    }
  });
}

function aktualisiereSidebar() {
  const s = state.status;
  const topAnzahl = gefilterteJobs(TOP_STELLEN_FILTER).length;
  const badgeNeu = $("#badge-neu");
  badgeNeu.textContent = topAnzahl ? `${topAnzahl} Top` : "";
  if (topAnzahl) badgeNeu.title = `${topAnzahl} offene Top-Stellen (neu, Score ≥ 50)`;
  else badgeNeu.removeAttribute("title");
  const faelligAnzahl = s.faellig.length;
  const badgeFaellig = $("#badge-faellig");
  badgeFaellig.textContent = faelligAnzahl ? `${faelligAnzahl} fällig` : "";
  const meldung = $("#nav-meldung");
  if (meldung) {
    meldung.textContent = [topAnzahl ? `${topAnzahl} offene Top-Stellen` : "",
      faelligAnzahl ? `${faelligAnzahl} fällige Wiedervorlagen` : ""].filter(Boolean).join(", ");
  }
  aktualisiereTaskUI("scout");
  aktualisiereTaskUI("radar");
}

/* ---------- Hilfen ---------- */
function fmtDatumText(s) {
  if (!s) return "–";
  const [d, t] = String(s).split(" ");
  const [y, m, tag] = d.split("-");
  return tag ? `${tag}.${m}.${y}${t ? " " + t : ""}` : String(s);
}
function fmtDatum(s) {
  return esc(fmtDatumText(s));
}
function tageSeit(iso) {
  if (!iso) return null;
  return Math.floor((Date.now() - new Date(iso + "T00:00:00")) / 864e5);
}
function isoDatum(d = new Date()) {
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}
function inTagen(n) {
  const d = new Date();
  d.setDate(d.getDate() + n);
  return isoDatum(d);
}
const safeUrl = (u) => /^https?:\/\//i.test(u || "") ? esc(u) : "#";
function scoreKlasse(n) { return n >= 70 ? "hoch" : n >= 50 ? "mittel" : "niedrig"; }
function chipStatus(s) { return `<span class="chip ${STATUS_CHIP[s] ?? ""}">${esc(pipelineStatusLabel(s))}</span>`; }

function setHeader(titel, sub, aktionen = "", { subHtml = false } = {}) {
  $("#view-title").textContent = titel;
  const subEl = $("#view-sub");
  if (subHtml) subEl.innerHTML = sub;
  else subEl.textContent = sub;
  $("#topbar-actions").innerHTML = aktionen;
  einrichtungHilfeButton();
}

/* ---------- Router ---------- */
const VIEWS = {
  dashboard: () => { renderDashboard(); kalenderBinden(); }, stellen: renderStellen, pipeline: renderPipeline,
  dokumente: renderDokumente, interview: renderInterview, skills: renderSkills,
  automationen: renderAutomationen, einrichtung: renderEinrichtung,
};

async function route(navigation = false) {
  const reqId = ++state.routeSeq;
  await einrEntwurfFlush();
  if (reqId !== state.routeSeq) return;
  const altFall = typeof AN === "object" ? AN.fall : null;
  const flushOk = typeof anFlushSpeichern === "function" ? await anFlushSpeichern() : true;
  if (reqId !== state.routeSeq) return;
  const name = (location.hash || "#dashboard").slice(1).split("?")[0];
  const view = Object.hasOwn(VIEWS, name) || Object.hasOwn(VIEW_SCRIPTS, name) ? name : "dashboard";
  if (view !== "analyse" && typeof AN === "object" && AN.fall?.id) {
    if (!flushOk && altFall) {
      if (typeof entwurfSchnappschuss === "function") entwurfSchnappschuss(altFall);
      toast(`Speichern fehlgeschlagen – Entwurf für „${altFall.titel || altFall.firma || "Analyse"}“ lokal gesichert`, true, {
        label: "Öffnen",
        fn: () => { location.hash = `#analyse?fall=${encodeURIComponent(altFall.id)}`; },
      });
    }
    AN.veraltetFaelle?.add(AN.fall.id);
    AN.fall = null;
    AN.stelleDirty = false;
    AN.cvDirty = false;
    AN.briefDirty = false;
    AN.busy = "";
    AN.fehler = "";
  }
  const navView = view === "formulieren" ? "lebenslauf" : view === "einrichtung" ? "dashboard" : view;   // weitere Ebene des Editors
  $$("#nav a").forEach((a) => {
    const aktiv = a.dataset.view === navView;
    a.classList.toggle("active", aktiv);
    if (aktiv) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  $(".topbar").dataset.view = view;
  const scripts = VIEW_SCRIPTS[view] || [];
  if (scripts.length) {
    try {
      await ensureScripts(scripts);
    } catch (e) {
      if (reqId !== state.routeSeq) return;
      $("#view").innerHTML = `<div class="card leer">${esc(e.message)}<div style="margin-top:12px"><button class="btn" id="modul-retry">Erneut laden</button></div></div>`;
      $("#modul-retry")?.addEventListener("click", () => route(navigation));
      return;
    }
    if (reqId !== state.routeSeq) return;
  }
  const routeView = Object.hasOwn(VIEWS, view) ? view : "dashboard";
  if (routeView === "stellen") {
    const query = new URLSearchParams(location.hash.split("?")[1] || "");
    if (state.stellenRoute !== location.hash) {
      state.stellenRoute = location.hash;
      // Die allgemeine Liste arbeitet direkt auf allgemeineStellenFilter, damit Suche,
      // Score und Quelle beim Zurückkehren erhalten bleiben. Top-Stellen, die Auswahl
      // vom Dashboard und Links mit ?q= (z. B. aus der Analyse) bekommen eine Kopie und
      // verändern ihn nicht. Die Auswahl startet ohne Filter, damit jedes ausgewählte
      // Stellenangebot sichtbar ist, auch wenn der allgemeine Filter enger steht.
      if (location.hash === TOP_STELLEN_ROUTE) state.filter = { ...TOP_STELLEN_FILTER };
      else if (query.get("auswahl") === "1") state.filter = { ...STELLEN_FILTER };
      else if (query.get("q")) state.filter = { ...allgemeineStellenFilter, q: query.get("q") };
      else state.filter = allgemeineStellenFilter;
      state.nurAuswahl = query.get("auswahl") === "1";
      state.limit = 60;
    }
  } else {
    state.stellenRoute = "";
    state.nurAuswahl = false;
    state.stellenDropAbort?.abort();
    state.stellenDropAbort = null;
    $("#stellen-drop-overlay")?.remove();
  }
  await VIEWS[routeView](reqId);
  if (reqId !== state.routeSeq) return;
  aktualisiereTaskUI("scout");
  aktualisiereTaskUI("radar");
  einrichtungTour(routeView);
  if (navigation) {
    setzeMenue(false);
    if (routeView === "pipeline" && state.pipelineMarkiert != null && $(`[data-id="${state.pipelineMarkiert}"]`)) return;
    $("#view-title").focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }
}

/* ================================================================
   DASHBOARD
   ================================================================ */
function followupGrund(r) {
  const beworbenTage = tageSeit(r["Beworben am"]);
  const beworbenText = beworbenTage != null
    ? `beworben vor ${beworbenTage} ${beworbenTage === 1 ? "Tag" : "Tagen"}` : "";
  const fu = r["Follow-up am"];
  if (fu) {
    const fuTage = tageSeit(fu);
    if (fuTage != null) {
      const fuText = fuTage === 0 ? `Wiedervorlage heute (${fmtDatum(fu)})`
        : `Wiedervorlage fällig seit ${fmtDatum(fu)}`;
      return [fuText, beworbenText].filter(Boolean).join(", ");
    }
  }
  return beworbenText
    ? `${beworbenText} (Frist: ${state.followupTage} Tage)`
    : `Frist: ${state.followupTage} Tage`;
}

function stempelkarteInhaltHtml() {
  const schmal = window.matchMedia("(max-width: 640px)").matches;
  const kompakt = window.matchMedia("(max-width: 1150px)").matches;
  const maxZeilen = schmal ? 3 : kompakt ? 5 : 8;
  const karte = [...state.tracker].sort((a, b) =>
    (b["Erstellt am"] || "").localeCompare(a["Erstellt am"] || "")).slice(0, maxZeilen);
  const laengste = Math.max(1, ...karte
    .filter((r) => !["absage", "angebot"].includes(r.Status))
    .map((r) => tageSeit(r["Beworben am"] || r["Erstellt am"]) ?? 0));
  return `<div class="card-head"><h2>Stempelkarte · Bewerbungen</h2><span class="spacer"></span>
      <a href="#pipeline" class="small">Pipeline öffnen</a></div>
    ${karte.length ? `<div class="karten-scroll"><table class="stempelkarte">
      <caption class="sr-only">Bewerbungen mit Erstellt-, Beworben-, Wiedervorlage- und Ergebnis-Datum</caption>
      <thead><tr><th scope="col">Stelle</th><th scope="col">Erstellt</th><th scope="col">Beworben</th><th scope="col">Wiedervorlage</th><th scope="col">Ergebnis</th><th scope="col">Tage offen</th></tr></thead>
      <tbody>${karte.map((r) => stempelZeile(r, laengste)).join("")}</tbody></table></div>
      <div class="karten-legende"><span><span class="stempel">12.10.</span> gestempelt</span>
        ${karte.some((r) => r.Status === "absage") ? `<span><span class="stempel-rot">Absage</span> bleibt sichtbar</span>` : ""}
        <span><i class="legende-balken" aria-hidden="true"></i> Länge = Tage offen</span>
        ${state.tracker.length > karte.length ? `<a href="#pipeline" class="karten-alle">Alle ${state.tracker.length} in der Pipeline →</a>` : ""}</div>`
      : `<div class="leer">Noch keine Bewerbung erfasst. Wähle unter <a href="${TOP_STELLEN_ROUTE}">Stellen</a> passende Angebote für deine Unterlagen aus oder <a href="#pipeline?neu=1">füge in der Pipeline manuell eine Bewerbung hinzu</a>.</div>`}`;
}

function renderDashboard() {
  if (einrichtungDashboard()) return;
  const s = state.status || {
    jobs_gesamt: state.jobs.length, jobs_neu: 0, jobs_top: 0,
    pipeline: {}, faellig: [], letzter_lauf: state.jobsStand,
    tasks: { scout: { status: "bereit" }, radar: { status: "bereit" } },
  };
  const top = gefilterteJobs(TOP_STELLEN_FILTER);
  const heute = new Date().toLocaleDateString("de-DE", { day: "numeric", month: "long", year: "numeric" });
  setHeader(`Dashboard · ${heute}`,
    `<span class="nowrap">Stellen-Stand ${fmtDatum(s.letzter_lauf)}</span> <span aria-hidden="true">·</span> <span class="nowrap">${s.jobs_gesamt} Stellen bewertet</span>`,
    `<button class="btn" data-task="scout">${ICON.refresh}Neu suchen</button>
     <a class="btn" href="#stellen">${ICON.brief}Alle Stellen (${s.jobs_gesamt})</a>
     <a class="btn btn-primary" href="${TOP_STELLEN_ROUTE}">${ICON.brief}Top-Stellen ansehen (${top.length})</a>`,
    { subHtml: true });

  const aktiv = state.tracker.filter((r) => !["absage", "angebot"].includes(r.Status));
  const offenTage = aktiv.map((r) => tageSeit(r["Beworben am"])).filter((t) => t != null);
  const aeltester = offenTage.length ? Math.max(...offenTage) : null;
  const faelligeLinks = s.faellig.map((r) =>
    `<a href="#pipeline?id=${r.id}">${esc(r.Firma)}</a> (${followupGrund(r)})`
  ).join(", ");

  $("#view").innerHTML = `
    ${s.faellig.length ? `
      <div class="hinweis">${ICON.bell}
        <div><b>Wiedervorlage fällig:</b> ${faelligeLinks} – noch keine Rückmeldung</div>
        <a class="btn btn-sm" href="#pipeline?faellig=1" style="margin-left:auto">Fällige öffnen</a>
      </div>` : ""}

    ${einrichtungMeilensteinHtml()}
    <div class="zaehler">
      <div><small>Neue Stellen</small><b>${s.jobs_neu}</b><span>alle neuen seit letztem Lauf</span></div>
      <div><small>Score ≥ 50 (gesamt)</small><b>${s.jobs_top}</b><span>davon ${top.length} neu &amp; noch offen</span></div>
      <div><small>Laufende Bewerbungen</small><b>${aktiv.length}</b><span>${aeltester != null ? `älteste seit ${aeltester} ${aeltester === 1 ? "Tag" : "Tagen"}` : "noch keine abgeschickt"}</span></div>
      <div><small>Interviews</small><b>${s.pipeline.interview || 0}</b><span>${s.pipeline.angebot ? `${s.pipeline.angebot} Angebot` : "keins geplant"}</span></div>
    </div>

    ${kalenderHinweiseHtml()}
    ${kalenderDashboardHtml()}
    <div class="grid grid-karte">
      <div class="card karte-top">
        <div class="card-head"><h2>Top-Stellen</h2><span class="spacer"></span>
          <a href="#stellen" class="small">Alle ${s.jobs_gesamt} Stellen →</a></div>
        <div class="auswahl-vorschau" id="dash-auswahl" ${state.auswahl.size ? "" : "hidden"}>${dashAuswahlHtml()}</div>
        <div class="job-vorschau">
          ${top.length ? top.slice(0, 6).map(jobZeileKompakt).join("") :
            `<div class="leer">Keine neuen Stellen mit Score ab 50. Starte eine neue Suche oder sieh dir alle Stellen an.</div>`}
        </div>
      </div>
      <div class="card karte-stempel">${stempelkarteInhaltHtml()}</div>
      <div class="card karte-schnell">
        <div class="card-head"><h2>Schnellstart</h2></div>
        <div class="schnell">
          <button class="btn" data-workflow="bewerbung_komplett">${ICON.term}Bewerbungs-Workflow starten</button>
          <a class="btn" href="#interview">${ICON.chat}Interview vorbereiten</a>
          <a class="btn" href="#skills">${ICON.star}Skill-Lücken prüfen</a>
        </div>
      </div>
    </div>`;
}

function dashAuswahlHtml() {
  const n = state.auswahl.size;
  if (!n) return "";
  return `<span><b>${n}</b> Stelle${n > 1 ? "n" : ""} ausgewählt</span>
    <div class="auswahl-vorschau-akt">
      <button type="button" class="btn btn-sm btn-primary" data-dash-unterlagen>${ICON.spark}Unterlagen erstellen</button>
      <a class="btn btn-sm" href="#stellen?auswahl=1">Auswahl öffnen</a>
      <button type="button" class="btn btn-sm" data-dash-leeren>Leeren</button>
    </div>`;
}

function aktualisiereDashAuswahl() {
  const box = $("#dash-auswahl");
  if (!box) return;
  box.hidden = state.auswahl.size === 0;
  box.innerHTML = dashAuswahlHtml();
}

const kurzDatum = (iso) => {
  if (!iso) return null;
  const [y, m, d] = String(iso).split(" ")[0].split("-");
  return d ? esc(`${d}.${m}.`) : esc(iso);
};
function stempelFeld(iso) {
  const k = kurzDatum(iso);
  return k ? `<span class="stempel">${k}</span>`
    : `<span class="stempel leer"><span aria-hidden="true">—</span><span class="sr-only">noch offen</span></span>`;
}
/* Eine Zeile der Stempelkarte. Der Tracker kennt kein Datum für den Statuswechsel,
   deshalb tragen Absage, Interview und Angebot keinen eigenen Zeitstempel. */
function stempelZeile(r, laengste) {
  const gesendet = r["Beworben am"];
  const tage = tageSeit(gesendet || r["Erstellt am"]);
  const zu = ["absage", "angebot"].includes(r.Status);
  const ergebnis = r.Status === "absage" ? `<span class="stempel-rot">Absage</span>`
    : r.Status === "angebot" ? `<span class="stempel-gruen">Angebot</span>`
    : r.Status === "interview" ? `<span class="stempel">Interview</span>`
    : stempelFeld(null);
  const art = !gesendet ? "ruht" : r.faellig ? "faellig" : "";
  const text = tage == null ? "–"
    : zu ? "geschlossen"
    : `${tage} ${tage === 1 ? "Tag" : "Tage"}${gesendet ? "" : " · nicht abgeschickt"}`;
  const dauer = tage == null ? `<small>–</small>`
    : zu ? `<small>geschlossen</small>`
    : `<i class="${art}" style="width:${Math.max(4, tage / laengste * 100)}%"></i><small>${text}</small>`;
  return `<tr>
    <td class="wer"><b>${esc(r.Position)}</b><a class="stempel-firma" href="#pipeline?id=${r.id}">${esc(r.Firma)}</a></td>
    <td data-feld="Erstellt">${stempelFeld(r["Erstellt am"])}</td>
    <td data-feld="Beworben">${stempelFeld(gesendet)}</td>
    <td data-feld="Follow-up">${stempelFeld(r["Follow-up am"])}</td>
    <td data-feld="Ergebnis">${ergebnis}</td>
    <td class="tage" data-feld="Tage offen"><div class="dauer">${dauer}</div></td>
  </tr>`;
}

function kpi(icon, klasse, zahl, label) {
  return `<div class="card kpi"><div class="kpi-icon ${klasse}">${icon}</div>
    <div><div class="kpi-zahl">${zahl}</div><div class="kpi-label">${esc(label)}</div></div></div>`;
}

function kurzOrt(ort) {
  const teile = String(ort || "").split(",").map((t) => t.trim()).filter(Boolean);
  return teile.length > 3 ? `${teile.slice(0, 2).join(", ")} und ${teile.length - 2} weitere` : teile.join(", ");
}

const SCHREIBWEISE = {
  saas: "SaaS", crm: "CRM", b2b: "B2B", b2c: "B2C", ai: "KI", ki: "KI", hubspot: "HubSpot",
  salesforce: "Salesforce", "office 365": "Office 365", sdr: "SDR", bdr: "BDR", api: "API",
  dach: "DACH", erp: "ERP", linkedin: "LinkedIn", "sales navigator": "Sales Navigator",
};
function schreibweise(w) {
  return SCHREIBWEISE[w] ?? w.replace(/(^|\s)\p{Ll}/gu, (c) => c.toUpperCase());
}
function trefferWoerter(j) {
  const gruende = j.gruende || [];
  const kws = gruende.map((g) => /^Keyword '([^']+)' \(\+/.exec(g)?.[1])
    .filter(Boolean).map(schreibweise);
  const weitere = [];
  for (const g of gruende) {
    let m;
    if ((m = /^Titel-Match '([^']+)' \(\+/.exec(g))) weitere.push(schreibweise(m[1]));
    else if ((m = /^Verneint '([^']+)' -> Bonus/.exec(g))) weitere.push(`Ohne ${schreibweise(m[1])}`);
    else if (/^Remote \(\+/.test(g)) weitere.push("Remote");
    else if ((m = /^Lokal:\s*([^(]+)\s*\(\+/.exec(g))) weitere.push(m[1].trim());
    else if ((m = /^Neu \(([^,]+),\s*\+/.exec(g))) weitere.push(`Neu (${m[1]})`);
  }
  return [...new Set([...kws, ...weitere])].slice(0, 3);
}

function jobAuswahlLabel(j) {
  return `Auswählen: ${[j.titel, j.firma, kurzOrt(j.ort)].filter(Boolean).join(", ")}`;
}

function jobZeileKompakt(j) {
  const woerter = trefferWoerter(j);
  return `<div class="top-stelle">
    <div class="wert ${scoreKlasse(j.score)}" aria-label="Score ${j.score}">${j.score}</div>
    <div>
      <b>${esc(j.titel)}</b>
      <div class="ort">${[j.firma, kurzOrt(j.ort), j.remote ? "Remote" : ""].filter(Boolean).map(esc).join(" · ")}</div>
      ${woerter.length ? `<div class="treffer">${woerter.map((w) => `<em>${esc(w)}</em>`).join(" ")}</div>`
        : `<div class="treffer"><button type="button" class="link-btn" data-analyse="${j.id}">Score-Details ansehen</button></div>`}
    </div>
    <button class="btn btn-sm" data-merken="${j.id}" aria-pressed="${state.auswahl.has(j.id)}" aria-label="${esc(jobAuswahlLabel(j))}">${auswahlText(state.auswahl.has(j.id))}</button>
  </div>`;
}

/* ================================================================
   STELLEN
   ================================================================ */
function gefilterteJobs(f = state.filter, nurAuswahl = false) {
  const q = f.q.toLowerCase().trim();
  return state.jobs.filter((j) =>
    j.score >= f.min &&
    (!f.nurNeu || j.neu) &&
    (!f.remote || j.remote) &&
    (!f.quelle || j.quelle === f.quelle) &&
    (!f.ohneTracker || !j.im_tracker) &&
    (!nurAuswahl || state.auswahl.has(j.id)) &&
    (!q || `${j.titel} ${j.firma} ${j.ort}`.toLowerCase().includes(q))
  ).sort((a, b) => (b.neu - a.neu) || (b.score - a.score));
}

function istTopPreset(f) {
  return f.min === TOP_STELLEN_FILTER.min && f.nurNeu === TOP_STELLEN_FILTER.nurNeu &&
    f.ohneTracker === TOP_STELLEN_FILTER.ohneTracker && !f.remote && !f.quelle && !f.q.trim();
}

function zaehleExtraFilter(f) {
  return [f.remote, !!f.quelle, f.ohneTracker, !!state.nurAuswahl].filter(Boolean).length;
}

function renderStellen() {
  const quellen = [...new Set(state.jobs.map((j) => j.quelle))].filter(Boolean).sort();
  setHeader("Stellen", `Stand ${fmtDatum(state.jobsStand)}`,
    `<button class="btn" id="stelle-pdf">${ICON.plus}Stelle aufnehmen</button>
     <button class="btn btn-primary" data-task="scout">${ICON.refresh}Neue Suche starten</button>`);
  const f = state.filter;
  const extraAnzahl = zaehleExtraFilter(f);
  const mehrOffen = state.stellenFilterMehrOffen || !!state.nurAuswahl;
  $("#view").innerHTML = `
    <div class="card">
      <div class="filterbar">
        <input type="search" id="f-q" aria-label="Titel, Firma oder Ort suchen" placeholder="Titel, Firma oder Ort suchen …" value="${esc(f.q)}">
        <label class="range">Score ≥ <input type="range" id="f-min" min="0" max="100" step="5" value="${f.min}" aria-label="Mindest-Score"><b id="f-min-w" aria-hidden="true">${f.min}</b></label>
        <label class="toggle"><input type="checkbox" id="f-neu" ${f.nurNeu ? "checked" : ""}>Nur neue</label>
        <button type="button" class="btn btn-sm" id="filter-mehr-btn" aria-expanded="${mehrOffen}" aria-controls="filter-mehr">Weitere Filter${extraAnzahl ? ` (${extraAnzahl})` : ""}</button>
      </div>
      <div class="filterbar-extra" id="filter-mehr" ${mehrOffen ? "" : "hidden"}>
        <select id="f-quelle" aria-label="Quelle"><option value="">Alle Quellen</option>${quellen.map((q) =>
          `<option ${q === f.quelle ? "selected" : ""}>${esc(q)}</option>`).join("")}</select>
        <label class="toggle"><input type="checkbox" id="f-remote" ${f.remote ? "checked" : ""}>Remote</label>
        <label class="toggle"><input type="checkbox" id="f-tracker" ${f.ohneTracker ? "checked" : ""}>Firmen im Tracker ausblenden</label>
        <label class="toggle" id="f-nur-auswahl-wrap" ${state.auswahl.size || state.nurAuswahl ? "" : "hidden"}><input type="checkbox" id="f-nur-auswahl" ${state.nurAuswahl ? "checked" : ""}><span id="f-nur-auswahl-text">Nur ausgewählte (${state.auswahl.size})</span></label>
      </div>
      <div class="stellen-drop-strip">
        <label class="dropzone klein" id="stellen-dropzone">
          ${ICON.upload}
          <span><b>Stellenanzeigen überall ablegen</b> oder auswählen (PDF, Word, MD, TXT, PNG, JPG – auch mehrere)</span>
          <input type="file" id="stellen-datei-input" class="dropzone-input" accept="application/pdf,.pdf,.docx,.doc,.md,.markdown,.txt,.png,.jpg,.jpeg,.gdoc" multiple>
        </label>
        <button type="button" class="btn btn-sm" id="stellen-text-btn">${ICON.doc}Text einfügen</button>
      </div>
      <div class="treffer-info small">
        <strong id="treffer-zahl" role="status"></strong>
        <span id="treffer-filter" class="muted"></span>
        <button type="button" class="btn btn-sm" id="treffer-reset" hidden>Filter zurücksetzen</button>
        ${state.aussortiert?.length ? `<button type="button" class="btn btn-sm" id="aussortiert">Aussortiert (${state.aussortiert.length})</button>` : ""}
        <a class="small muted report-link" href="/report/jobs" target="_blank" rel="noopener">${ICON.ext}HTML-Report</a>
      </div>
      <div id="auswahl-bar"></div>
      <div id="job-liste"></div>
    </div>`;

  const neu = () => {
    state.limit = 60;
    const nExtra = zaehleExtraFilter(f);
    $("#filter-mehr-btn").textContent = `Weitere Filter${nExtra ? ` (${nExtra})` : ""}`;
    zeichneJobs();
  };
  $("#f-q").addEventListener("input", (e) => { f.q = e.target.value; neu(); });
  $("#f-min").addEventListener("input", (e) => { f.min = +e.target.value; $("#f-min-w").textContent = f.min; neu(); });
  $("#f-quelle").addEventListener("change", (e) => { f.quelle = e.target.value; neu(); });
  $("#f-neu").addEventListener("change", (e) => { f.nurNeu = e.target.checked; neu(); });
  $("#f-remote").addEventListener("change", (e) => { f.remote = e.target.checked; neu(); });
  $("#f-tracker").addEventListener("change", (e) => { f.ohneTracker = e.target.checked; neu(); });
  $("#f-nur-auswahl")?.addEventListener("change", (e) => { state.nurAuswahl = e.target.checked; neu(); });
  $("#filter-mehr-btn").addEventListener("click", (e) => {
    state.stellenFilterMehrOffen = !state.stellenFilterMehrOffen;
    $("#filter-mehr").hidden = !state.stellenFilterMehrOffen;
    e.currentTarget.setAttribute("aria-expanded", state.stellenFilterMehrOffen);
  });
  $("#treffer-reset").addEventListener("click", resetStellenFilter);
  $("#aussortiert")?.addEventListener("click", aussortiertDialog);
  $("#stelle-pdf").addEventListener("click", () => stellenImportDialog("dateien"));
  $("#stellen-text-btn").addEventListener("click", () => stellenImportDialog("text"));
  $("#stellen-datei-input").addEventListener("change", (e) => {
    const dateien = [...e.target.files];
    e.target.value = "";
    if (dateien.length) stellenImportVonDateien(dateien);
  });
  verdrahteStellenDrop();
  zeichneJobs();
}

function dateiAlsBase64(datei) {
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result).split(",", 2)[1] || "");
    r.onerror = () => reject(new Error(`${datei.name} konnte nicht gelesen werden`));
    r.readAsDataURL(datei);
  });
}

function verdrahteStellenDrop() {
  state.stellenDropAbort?.abort();
  const ac = new AbortController();
  state.stellenDropAbort = ac;
  let overlay = $("#stellen-drop-overlay");
  if (!overlay) {
    overlay = document.createElement("div");
    overlay.id = "stellen-drop-overlay";
    overlay.className = "stellen-drop-overlay";
    overlay.hidden = true;
    overlay.innerHTML = `${ICON.upload}<b>Dateien hier ablegen, um Stellen aufzunehmen</b>
      <span class="muted">PDF, Word (DOCX/DOC), Markdown, TXT, PNG oder JPG – auch mehrere zugleich</span>`;
    $(".main").append(overlay);
  }
  const hatDateien = (e) => [...(e.dataTransfer?.types || [])].includes("Files");
  let tiefe = 0;
  document.addEventListener("dragenter", (e) => {
    if (!hatDateien(e)) return;
    e.preventDefault();
    tiefe++;
    overlay.hidden = false;
  }, { signal: ac.signal });
  document.addEventListener("dragover", (e) => {
    if (!hatDateien(e)) return;
    e.preventDefault();
    if (e.dataTransfer) e.dataTransfer.dropEffect = "copy";
    overlay.hidden = false;
  }, { signal: ac.signal });
  document.addEventListener("dragleave", () => {
    tiefe = Math.max(0, tiefe - 1);
    if (!tiefe) overlay.hidden = true;
  }, { signal: ac.signal });
  document.addEventListener("drop", (e) => {
    if (!hatDateien(e)) return;
    e.preventDefault();
    tiefe = 0;
    overlay.hidden = true;
    const dateien = [...(e.dataTransfer?.files || [])];
    if (dateien.length) stellenImportVonDateien(dateien);
  }, { signal: ac.signal });
}

function stellenImportDialog(modus = "dateien") {
  dialog(`<div class="dialog-body">
    <h2>Stellenanzeigen aufnehmen</h2>
    <div class="segment" id="si-modus">
      <button type="button" data-m="dateien" class="${modus === "dateien" ? "an" : ""}">Dateien hochladen</button>
      <button type="button" data-m="text" class="${modus === "text" ? "an" : ""}">Text einfügen</button>
    </div>
    <div id="si-modus-inhalt"></div>
    <div id="si-status"></div>
  </div>
  <div class="dialog-foot"><button type="button" class="btn" data-schliessen>Abbrechen</button></div>`, (d) => {
    const zeige = (m) => {
      $$("#si-modus button", d).forEach((b) => b.classList.toggle("an", b.dataset.m === m));
      $("#si-modus-inhalt", d).innerHTML = m === "dateien" ? `
        <p class="muted" style="margin:0">Unterstützt PDF, DOCX, DOC, Markdown, TXT sowie Bilder (PNG, JPG) – auch mehrere Dateien auf einmal. Google-Docs-Dateien erst in Google Docs als PDF oder Word herunterladen.</p>
        <label class="dropzone" id="si-drop">${ICON.upload}<span><b>Dateien hierher ziehen</b> oder klicken</span>
          <input type="file" id="si-dateien" class="dropzone-input" accept="application/pdf,.pdf,.docx,.doc,.md,.markdown,.txt,.png,.jpg,.jpeg,.gdoc" multiple></label>` : `
        <div class="si-grid">
          <label class="feld">Titel (optional)<input type="text" id="si-t-titel" placeholder="Wird sonst automatisch erkannt"></label>
          <label class="feld">Firma (optional)<input type="text" id="si-t-firma"></label>
          <label class="feld">Ort (optional)<input type="text" id="si-t-ort"></label>
          <label class="feld">Veröffentlicht am (optional)<input type="date" id="si-t-datum"></label>
        </div>
        <label class="feld">Anzeigentext<textarea id="si-t-text" rows="8" placeholder="Text der Stellenanzeige hier einfügen …"></textarea></label>
        <div style="text-align:right;margin-top:8px"><button type="button" class="btn btn-primary" id="si-t-ok">Erkennen &amp; prüfen</button></div>`;
      if (m === "dateien") {
        const drop = $("#si-drop", d);
        $("#si-dateien", d).addEventListener("change", (e) => {
          const dateien = [...e.target.files];
          if (dateien.length) stellenImportVorbereiten({ dateien }, d);
        });
        drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("aktiv"); });
        drop.addEventListener("dragleave", () => drop.classList.remove("aktiv"));
        drop.addEventListener("drop", (e) => {
          e.preventDefault();
          drop.classList.remove("aktiv");
          const dateien = [...(e.dataTransfer?.files || [])];
          if (dateien.length) stellenImportVorbereiten({ dateien }, d);
        });
      } else {
        $("#si-t-ok", d).addEventListener("click", () => {
          stellenImportVorbereiten({
            textPayload: {
              text: $("#si-t-text", d).value,
              titel: $("#si-t-titel", d).value,
              firma: $("#si-t-firma", d).value,
              ort: $("#si-t-ort", d).value,
              datum: $("#si-t-datum", d).value,
            },
          }, d);
        });
      }
    };
    $$("#si-modus button", d).forEach((b) => b.addEventListener("click", () => zeige(b.dataset.m)));
    zeige(modus);
  });
}

async function stellenImportVonDateien(dateien) {
  dialog(`<div class="dialog-body">
    <h2>Stellenanzeigen werden ausgelesen …</h2>
    <div id="si-status"><div class="hinweis info"><span class="an-spin"></span><div>${dateien.length} Datei${dateien.length > 1 ? "en werden" : " wird"} geprüft und erkannt …</div></div></div>
  </div>
  <div class="dialog-foot"><button type="button" class="btn" data-schliessen>Abbrechen</button></div>`);
  await stellenImportVorbereiten({ dateien }, $("#dialog"));
}

async function stellenImportVorbereiten({ dateien, textPayload }, d) {
  const status = $("#si-status", d);
  const seq = state.dialogSeq;
  try {
    if (status) {
      status.innerHTML = `<div class="hinweis info"><span class="an-spin"></span><div>Anzeige${dateien?.length > 1 ? "n werden" : " wird"} ausgelesen und bewertet …</div></div>`;
    }
    let payload;
    if (dateien) {
      const kodiert = [];
      for (const f of dateien) {
        if (/\.(gdoc|gsheet|gslides)$/i.test(f.name)) {
          kodiert.push({ name: f.name, b64: dateiAlsBase64 ? await dateiAlsBase64(f) : "" });
        } else {
          kodiert.push({ name: f.name, b64: await dateiAlsBase64(f) });
        }
      }
      payload = { dateien: kodiert };
    } else {
      payload = textPayload;
    }
    const erg = await api("/api/stellen/import/vorbereiten", payload);
    if (seq !== state.dialogSeq || !d.open) return;
    zeichneStellenImportPruefung(erg);
  } catch (e) {
    if (seq !== state.dialogSeq || !d.open) return;
    if (status) status.innerHTML = `<div class="hinweis">${ICON.bell}<div>${esc(e.message)}</div></div>`;
    else toast(e.message, true);
  }
}

function siWarnungenHtml(e) {
  const teile = [];
  if (!e.datum && e.erfasst_am) {
    teile.push(`<p class="small muted">Erfasst am ${esc(e.erfasst_am)} · Veröffentlichung unbekannt. Kein Aktualitätsbonus.</p>`);
  }
  if (e.dublette?.vorhanden) {
    teile.push(`<div class="hinweis" style="margin:0">${ICON.bell}<div><b>Mögliche Dublette:</b> ${esc(e.dublette.grund)}</div></div>`);
  }
  if (e.ausschluss_warnungen?.length) {
    teile.push(`<div class="hinweis" style="margin:0">${ICON.bell}<div><b>Ausschluss-Hinweis:</b> ${e.ausschluss_warnungen.map(esc).join(" · ")} (eigene Stellen werden trotzdem aufgenommen)</div></div>`);
  }
  if (e.posting_guard?.urteil && String(e.posting_guard.urteil).startsWith("⚠")) {
    teile.push(`<div class="hinweis" style="margin:0">${ICON.bell}<div><b>Anzeige geprüft (posting_guard):</b> Verdächtige Inhalte wurden vor der Bewertung bereinigt.</div></div>`);
  }
  if (e.gruende?.length) {
    teile.push(`<div class="muted small">Bewertung: ${e.gruende.map(esc).join(" · ")}</div>`);
  }
  return teile.join("");
}

function zeichneStellenImportPruefung(erg) {
  const eintraege = (erg.eintraege || []).map((e) => ({ ...e }));
  const anzahlUebernehmen = () => eintraege.filter((e) => !e.fehler && e.uebernehmen).length;
  dialog(`<div class="dialog-body">
    <div class="card-head" style="margin:0">
      <h2>Erkannte Stellen prüfen</h2>
      <div class="spacer"></div>
      ${erg.ki_aktiv ? `<button type="button" class="btn btn-sm btn-soft" id="si-ki-btn">${ICON.spark}Mit KI genauer erkennen</button>` : ""}
    </div>
    <p class="muted" style="margin:0">Prüfe oder korrigiere Titel, Firma, Ort und Datum. Die Stellen werden mit Quelle „Eigene“ in deine Liste aufgenommen.</p>
    <div id="si-global-fehler"></div>
    <div class="si-liste">
      ${eintraege.map((e, i) => e.fehler ? `
        <div class="si-item hat-fehler" data-si-idx="${i}">
          <div class="si-kopf">
            <div class="si-kopf-meta"><b>${esc(e.dateiname || "Datei")}</b></div>
            <span class="chip bad">Nicht übernommen</span>
          </div>
          <div class="hinweis" style="margin:0">${ICON.bell}<div>${esc(e.fehler)}</div></div>
        </div>` : `
        <div class="si-item" data-si-idx="${i}">
          <div class="si-kopf">
            <label class="toggle si-kopf-meta">
              <input type="checkbox" data-si-uebernehmen="${i}" ${e.uebernehmen ? "checked" : ""}>
              <b>${esc(e.dateiname || "Eingefügter Text")}</b>
            </label>
            <div class="score ${scoreKlasse(e.score)}" data-si-score="${i}" title="Vorschau-Score">${e.score}</div>
          </div>
          <div data-si-warnungen="${i}" style="display:grid;gap:6px">${siWarnungenHtml(e)}</div>
          <div class="si-grid">
            <label class="feld">Titel *<input type="text" data-si-feld="titel" data-si-i="${i}" value="${esc(e.titel)}"></label>
            <label class="feld">Firma<input type="text" data-si-feld="firma" data-si-i="${i}" value="${esc(e.firma)}"></label>
            <label class="feld">Ort<input type="text" data-si-feld="ort" data-si-i="${i}" value="${esc(e.ort)}"></label>
            <label class="feld">Veröffentlicht am (falls bekannt)<input type="date" data-si-feld="datum" data-si-i="${i}" value="${esc(e.datum)}"></label>
            <label class="feld si-voll">Link (optional)<input type="url" data-si-feld="link" data-si-i="${i}" value="${esc(e.link)}" placeholder="https://…"></label>
          </div>
          <label class="toggle"><input type="checkbox" data-si-feld="remote" data-si-i="${i}" ${e.remote ? "checked" : ""}>Remote / Homeoffice</label>
          <details class="si-text-details">
            <summary>Erkannten Text prüfen (${(e.text_laenge || e.text?.length || 0).toLocaleString("de-DE")} Zeichen)</summary>
            <div class="si-text-preview">${esc(e.text)}</div>
          </details>
        </div>`).join("")}
    </div>
  </div>
  <div class="dialog-foot">
    <button type="button" class="btn" data-schliessen>Abbrechen</button>
    <button type="button" class="btn btn-primary" id="si-speichern" ${anzahlUebernehmen() ? "" : "disabled"}>${ICON.check}Stellen speichern (${anzahlUebernehmen()})</button>
  </div>`, (d) => {
    let pruefTimer = null;
    const aktualisiereSpeichernBtn = () => {
      const n = anzahlUebernehmen();
      const btn = $("#si-speichern", d);
      if (!btn) return;
      btn.disabled = n === 0;
      btn.innerHTML = `${ICON.check}Stellen speichern (${n})`;
    };
    const pruefeLive = async () => {
      try {
        const res = await api("/api/stellen/import/pruefen", { eintraege });
        for (let i = 0; i < (res.eintraege || []).length; i++) {
          const neu = res.eintraege[i];
          if (!neu || eintraege[i]?.fehler) continue;
          Object.assign(eintraege[i], {
            score: neu.score, gruende: neu.gruende,
            ausschluss_warnungen: neu.ausschluss_warnungen, dublette: neu.dublette,
          });
          const sc = $(`[data-si-score="${i}"]`, d);
          if (sc) {
            sc.textContent = neu.score;
            sc.className = `score ${scoreKlasse(neu.score)}`;
          }
          const warn = $(`[data-si-warnungen="${i}"]`, d);
          if (warn) warn.innerHTML = siWarnungenHtml(neu);
        }
      } catch { /* Vorschau-Prüfung nicht blockierend */ }
    };

    $$("[data-si-uebernehmen]", d).forEach((cb) => cb.addEventListener("change", () => {
      const i = +cb.dataset.siUebernehmen;
      eintraege[i].uebernehmen = cb.checked;
      aktualisiereSpeichernBtn();
    }));
    $$("[data-si-feld]", d).forEach((inp) => {
      const ev = inp.type === "checkbox" || inp.type === "date" ? "change" : "input";
      inp.addEventListener(ev, () => {
        const i = +inp.dataset.siI;
        const feld = inp.dataset.siFeld;
        eintraege[i][feld] = inp.type === "checkbox" ? inp.checked : inp.value;
        clearTimeout(pruefTimer);
        pruefTimer = setTimeout(pruefeLive, 300);
      });
    });

    $("#si-ki-btn", d)?.addEventListener("click", async (ev) => {
      const btn = ev.currentTarget;
      const errBox = $("#si-global-fehler", d);
      const altHtml = btn.innerHTML;
      btn.disabled = true;
      btn.innerHTML = `<span class="an-spin" aria-hidden="true"></span>KI liest Angaben …`;
      errBox.innerHTML = "";
      try {
        const res = await api("/api/stellen/import/verfeinern", { eintraege });
        zeichneStellenImportPruefung({ ...erg, eintraege: res.eintraege });
        toast("Angaben mit KI aktualisiert");
      } catch (e) {
        errBox.innerHTML = `<div class="hinweis" style="margin:0">${ICON.bell}<div>${esc(e.message)}</div></div>`;
        btn.disabled = false;
        btn.innerHTML = altHtml;
      }
    });

    $("#si-speichern", d)?.addEventListener("click", async (ev) => {
      const btn = ev.currentTarget;
      const errBox = $("#si-global-fehler", d);
      errBox.innerHTML = "";
      btn.disabled = true;
      try {
        const r = await api("/api/stellen/import/speichern", { eintraege });
        d.close();
        await ladeAlles();
        renderStellen();
        const f = state.filter;
        const minVersteckt = f.min > 0 && (r.stellen || []).some((s) => {
          const treffer = state.jobs.find((j) => j.quelle === "Eigene" && j.titel === s.titel && j.firma === s.firma);
          return treffer && treffer.score < f.min;
        });
        toast(
          `${r.gespeichert} eigene Stelle${r.gespeichert === 1 ? "" : "n"} gespeichert`,
          false,
          minVersteckt ? { label: "Alle Stellen zeigen", fn: resetStellenFilter } : null,
        );
      } catch (e) {
        errBox.innerHTML = `<div class="hinweis" style="margin:0">${ICON.bell}<div>${esc(e.message)}</div></div>`;
        btn.disabled = false;
      }
    });
  });
}

/* Per Ausschluss entfernte Stellen mit Grund – einzeln zurückholbar. */
function aussortiertDialog() {
  const liste = state.aussortiert;
  dialog(`<div class="dialog-body"><h2>Aussortierte Stellen (${liste.length})</h2>
    <p class="muted" style="margin:0">Diese Stellen treffen einen deiner <a href="#einstellungen?tab=ausschluesse" data-schliessen>Ausschlüsse</a>. „Trotzdem behalten“ gilt auch für spätere Suchläufe.</p>
    <div class="liste">${liste.map((j, i) => `<div class="zeile job">
      <div class="zeile-main">
        <div class="zeile-titel">${esc(j.titel)}</div>
        <div class="zeile-meta"><span>${esc(j.firma)}</span><span>${esc(kurzOrt(j.ort))}</span></div>
        <ul class="gruende">${j.gruende.map((g) => `<li class="minus">${esc(g)}</li>`).join("")}</ul>
      </div>
      <div class="job-aktionen">
        <button class="btn btn-sm btn-soft" data-behalten="${i}" aria-label="Trotzdem behalten: ${esc(j.titel)} bei ${esc(j.firma)}">Trotzdem behalten</button>
        <a class="btn btn-sm" href="${safeUrl(j.link)}" target="_blank" rel="noopener" aria-label="Original-Anzeige öffnen: ${esc(j.titel)} bei ${esc(j.firma)}">${ICON.ext}Anzeige</a>
      </div>
    </div>`).join("")}</div></div>
    <div class="dialog-foot"><button class="btn" data-schliessen>Schließen</button></div>`, (d) => {
    $$("[data-behalten]", d).forEach((b) => b.addEventListener("click", async () => {
      const j = liste[+b.dataset.behalten];
      b.disabled = true;
      const r = await sicher(() => api("/api/jobs/behalten", { titel: j.titel, firma: j.firma }),
        `„${j.titel}“ ist wieder in der Liste`);
      if (!r) { b.disabled = false; return; }
      await ladeAlles();
      renderStellen();
      if (state.aussortiert.length) aussortiertDialog(); else d.close();
    }));
  });
}

function resetStellenFilter() {
  Object.assign(allgemeineStellenFilter, STELLEN_FILTER);
  state.filter = allgemeineStellenFilter;
  state.nurAuswahl = false;
  history.replaceState(null, "", "#stellen");
  state.stellenRoute = "#stellen";
  state.limit = 60;
  renderStellen();
  $("#f-q")?.focus();
}

function zeichneJobs() {
  const jobs = gefilterteJobs(state.filter, state.nurAuswahl);
  const sichtbar = jobs.slice(0, state.limit);
  const f = state.filter;
  const filter = [
    f.q.trim() && `Suche „${f.q.trim()}“`, f.min > 0 && `Score ≥ ${f.min}`,
    f.nurNeu && "Nur neue", f.remote && "Remote", f.quelle,
    f.ohneTracker && "Firmen im Tracker ausgeblendet",
    state.nurAuswahl && "Nur ausgewählte",
  ].filter(Boolean);
  const prefix = istTopPreset(f) && !state.nurAuswahl ? "Vorauswahl „Top-Stellen“: " : filter.length ? "Aktive Filter: " : "";
  $("#treffer-zahl").textContent = `${jobs.length} Treffer`;
  $("#treffer-filter").textContent = filter.length ? `${prefix}${filter.join(" · ")}` : "";
  $("#treffer-reset").hidden = filter.length === 0 || sichtbar.length === 0;
  $("#job-liste").innerHTML = `
    <div class="liste">${sichtbar.length ? sichtbar.map(jobZeile).join("") :
      filter.length ? `<div class="leer stellen-leer">Keine Stellen für diese Filter.
        <button class="btn" id="filter-reset">Filter zurücksetzen</button></div>` :
        '<div class="leer">Noch keine Stellen vorhanden. Starte eine neue Suche.</div>'}</div>
    ${jobs.length > state.limit ? `<div class="mehr"><button class="btn" id="mehr">Weitere ${Math.min(60, jobs.length - state.limit)} laden</button></div>` : ""}`;
  $("#filter-reset")?.addEventListener("click", resetStellenFilter);
  $("#mehr")?.addEventListener("click", () => {
    const ersterNeuer = Math.min(state.limit, jobs.length);
    state.limit += 60;
    zeichneJobs();
    $$("#job-liste .job input[data-merken]")[ersterNeuer]?.focus();
  });
  zeichneAuswahl();
}

function jobZeile(j) {
  const gewaehlt = state.auswahl.has(j.id);
  const offen = state.offen.has(j.id);
  const n = state.auswahl.size;
  const woerter = trefferWoerter(j);
  return `<div class="zeile job ${gewaehlt ? "gewaehlt" : ""}" data-job="${j.id}">
    <label class="check-hit"><input type="checkbox" data-merken="${j.id}" ${gewaehlt ? "checked" : ""} aria-label="${esc(jobAuswahlLabel(j))}"></label>
    ${gewaehlt ? `<button type="button" class="btn btn-sm btn-primary auswahl-sprung" data-zur-auswahl>Zur Auswahlleiste (${n})</button>` : ""}
    <div class="score ${scoreKlasse(j.score)}">${j.score}</div>
    <div class="zeile-main">
      <div class="zeile-titel">${esc(j.titel)}</div>
      <div class="zeile-meta">
        <span>${esc(j.firma)}</span><span>${esc(j.ort)}</span>
        ${j.neu ? '<span class="chip neu">neu</span>' : ""}
        ${j.gruende?.some(g => g.startsWith("Vorläufige Bewertung")) ? '<a href="#einstellungen" class="chip info">Vorläufig · Suchprofil ergänzen</a>' : ""}
        ${j.remote ? '<span class="chip info">Remote</span>' : ""}
        ${j.im_tracker ? '<span class="chip warn">schon im Tracker</span>' : ""}
        <span class="chip">${esc(j.quelle)}</span>
        ${(j.gruende || []).some((g) => g.startsWith("Warnung:")) ? '<span class="chip warn">Ausschluss-Hinweis</span>' : ""}
        ${j.ohne_text ? '<span class="chip warn" title="Die Quelle hat keinen Anzeigentext geliefert. Der Score beruht nur auf Titel, Firma und Ort.">Bewertung unvollständig</span>' : ""}
        ${j.datum ? `<span>${fmtDatum(j.datum)}</span>` : ""}
      </div>
      ${woerter.length ? `<div class="treffer">${woerter.map((w) => `<em>${esc(w)}</em>`).join(" ")}</div>` : ""}
      <div class="gruende-wrap" id="gruende-${j.id}" ${offen ? "" : "hidden"}>
        <ul class="gruende">${j.gruende.map((g) =>
          `<li class="${/\(\+/.test(g) ? "plus" : /\(-/.test(g) || g.startsWith("Warnung:") ? "minus" : ""}">${esc(g)}</li>`).join("")}</ul>
        <div class="gruende-hinweis muted small">Score 0–100 (ab 50 Top-Stelle) · <a href="#einstellungen?tab=scoring">Gewichte anpassen</a></div>
      </div>
    </div>
    <div class="job-aktionen">
      ${j.gruende.length ? `<button class="btn btn-sm" data-gruende="${j.id}" aria-expanded="${offen}" aria-controls="gruende-${j.id}" aria-label="Score-Gründe für ${esc(j.titel)} bei ${esc(j.firma)}">Warum?</button>` : ""}
      <button class="btn btn-sm btn-soft" data-analyse="${j.id}" aria-label="Stelle analysieren: ${esc(j.titel)} bei ${esc(j.firma)}">Analysieren</button>
      ${/^https?:\/\//i.test(j.link || "") ? `<a class="btn btn-sm" href="${safeUrl(j.link)}" target="_blank" rel="noopener" aria-label="Original-Anzeige öffnen: ${esc(j.titel)} bei ${esc(j.firma)}">${ICON.ext}Anzeige</a>` : ""}
    </div>
  </div>`;
}

function aktualisiereSprungKnoepfe() {
  const n = state.auswahl.size;
  $$("#job-liste .job").forEach((row) => {
    const gewaehlt = row.classList.contains("gewaehlt");
    let sprung = $(".auswahl-sprung", row);
    if (gewaehlt) {
      if (!sprung) {
        sprung = document.createElement("button");
        sprung.type = "button";
        sprung.className = "btn btn-sm btn-primary auswahl-sprung";
        sprung.dataset.zurAuswahl = "";
        $(".check-hit", row).after(sprung);
      }
      sprung.textContent = `Zur Auswahlleiste (${n})`;
    } else if (sprung) {
      sprung.remove();
    }
  });
}

function aktualisiereAuswahlFilterUI() {
  const wrap = $("#f-nur-auswahl-wrap");
  if (!wrap) return;
  const n = state.auswahl.size;
  wrap.hidden = !(n || state.nurAuswahl);
  const txt = $("#f-nur-auswahl-text");
  if (txt) txt.textContent = `Nur ausgewählte (${n})`;
  const btn = $("#filter-mehr-btn");
  if (btn) {
    const nExtra = zaehleExtraFilter(state.filter);
    btn.textContent = `Weitere Filter${nExtra ? ` (${nExtra})` : ""}`;
  }
}

function zeichneAuswahl() {
  aktualisiereAuswahlFilterUI();
  const bar = $("#auswahl-bar");
  if (!bar) return;
  const n = state.auswahl.size;
  bar.innerHTML = n ? `<div class="auswahl-bar">
      <b>${n} Stelle${n > 1 ? "n" : ""} ausgewählt</b>
      <span class="small auswahl-firmen">${[...state.auswahl.values()].map((j) => esc(j.firma)).join(" · ")}</span>
      <button class="btn btn-sm" id="auswahl-leeren">Leeren</button>
      <button class="btn btn-primary" id="bewerbung-starten">${ICON.spark}Unterlagen mit ${esc(kiName())} erstellen</button>
    </div>` : "";
  $("#auswahl-leeren")?.addEventListener("click", () => {
    const gewaehlt = $('.job.gewaehlt input[data-merken]');
    state.auswahl.clear();
    speichereAuswahl();
    $$(".job.gewaehlt").forEach((job) => {
      job.classList.remove("gewaehlt");
      $("input[data-merken]", job).checked = false;
    });
    aktualisiereSprungKnoepfe();
    if (state.nurAuswahl) {
      zeichneJobs();
      $("#f-q")?.focus();
      return;
    }
    zeichneAuswahl();
    (gewaehlt || $("#f-q")).focus();
  });
  $("#bewerbung-starten")?.addEventListener("click", bewerbungStarten);
}

function speichereAuswahl() {
  try {
    const daten = [...state.auswahl.values()].map((j) => ({
      link: j.link || "",
      titel: j.titel || "",
      firma: j.firma || "",
      ort: j.ort || "",
      quelle: j.quelle || "",
    }));
    if (daten.length) sessionStorage.setItem(AUSWAHL_KEY, JSON.stringify(daten));
    else sessionStorage.removeItem(AUSWAHL_KEY);
  } catch { /* Speicher im Browser ggf. gesperrt */ }
}

function gleicheAuswahlAb() {
  let eintraege = [];
  if (!state.auswahlGeladen) {
    state.auswahlGeladen = true;
    try {
      const roh = sessionStorage.getItem(AUSWAHL_KEY);
      if (roh) eintraege = JSON.parse(roh);
    } catch { eintraege = []; }
  } else {
    eintraege = [...state.auswahl.values()];
  }
  state.auswahl.clear();
  if (!Array.isArray(eintraege)) eintraege = [];
  for (const s of eintraege) {
    const treffer = s.link
      ? state.jobs.find((j) => j.link === s.link)
      : state.jobs.find((j) => !j.link && j.titel === s.titel && j.firma === s.firma
          && (s.ort === undefined || j.ort === s.ort)
          && (s.quelle === undefined || j.quelle === s.quelle));
    if (treffer) state.auswahl.set(treffer.id, treffer);
  }
  speichereAuswahl();
}

function toggleAuswahl(id) {
  const j = state.jobs.find((x) => x.id === id);
  if (!j) return;
  if (state.auswahl.has(id)) state.auswahl.delete(id); else state.auswahl.set(id, j);
  speichereAuswahl();
}

function auswahlText(gewaehlt) {
  return gewaehlt ? "Ausgewählt" : "Auswählen";
}

/* Leert die Auswahl und aktualisiert die gerade sichtbare Ansicht (Stellen oder Dashboard). */
function auswahlLeeren() {
  state.auswahl.clear();
  speichereAuswahl();
  if ($("#treffer-zahl")) { zeichneJobs(); return; }
  $$("[data-merken]", $("#view")).forEach((b) => {
    b.setAttribute("aria-pressed", "false");
    b.textContent = auswahlText(false);
  });
  aktualisiereDashAuswahl();
}

function starteDialogAktion(btn, fehlerBox, fn, erfolg, aktionKey = "claude") {
  const dlg = btn.closest("dialog");
  const meineDlg = state.dialogSeq;
  const standardHtml = btn.innerHTML;
  const spiegelLauf = () => {
    const aktiv = !!state.claudeDialogLauf;
    btn.disabled = aktiv;
    if (aktiv) {
      btn.setAttribute("aria-busy", "true");
      btn.innerHTML = `<span class="an-spin" aria-hidden="true"></span>Startet bereits …`;
      fehlerBox.hidden = false;
      fehlerBox.className = "hinweis info";
      fehlerBox.innerHTML = `${ICON.bell}<div>Ein Startvorgang läuft bereits im Hintergrund …</div>`;
    } else {
      btn.removeAttribute("aria-busy");
      btn.innerHTML = standardHtml;
      if (fehlerBox.className === "hinweis info") {
        fehlerBox.hidden = true;
        fehlerBox.className = "hinweis bad";
        fehlerBox.innerHTML = "";
      }
    }
  };
  if (state.claudeDialogLauf) {
    spiegelLauf();
    state.claudeDialogLauf.warteCb?.push(() => {
      if (dlg?.isConnected && dlg.open && state.dialogSeq === meineDlg) spiegelLauf();
    });
  }
  btn.addEventListener("click", async () => {
    if (state.claudeDialogLauf) return;
    const lauf = { seq: meineDlg, key: aktionKey, warteCb: [] };
    state.claudeDialogLauf = lauf;
    btn.disabled = true;
    btn.setAttribute("aria-busy", "true");
    btn.innerHTML = `<span class="an-spin" aria-hidden="true"></span>Startet …`;
    fehlerBox.hidden = true;
    fehlerBox.className = "hinweis bad";
    fehlerBox.innerHTML = "";
    try {
      await fn();
      const selbeInstanz = !!(dlg?.isConnected && dlg.open && state.dialogSeq === meineDlg);
      erfolg(selbeInstanz);
    } catch (e) {
      if (e.handoff) return;   // Übergabe-Dialog wurde bereits geöffnet.
      const selbeInstanz = !!(dlg?.isConnected && dlg.open && state.dialogSeq === meineDlg);
      if (selbeInstanz) {
        btn.disabled = false;
        btn.removeAttribute("aria-busy");
        btn.innerHTML = `${ICON.refresh}Erneut versuchen`;
        fehlerBox.hidden = false;
        fehlerBox.className = "hinweis bad";
        fehlerBox.innerHTML = `${ICON.bell}<div><b>Start fehlgeschlagen:</b> ${esc(e.message || "Unbekannter Fehler")}</div>`;
      } else {
        toast(`Start fehlgeschlagen: ${e.message || "Unbekannter Fehler"}`, true);
      }
    } finally {
      if (state.claudeDialogLauf === lauf) state.claudeDialogLauf = null;
      lauf.warteCb.forEach((cb) => cb());
    }
  });
}

const CLI_MODI = new Set(["claude", "codex", "opencode", "gemini", "custom"]);
const KI_NAMEN = {
  claude: "Claude Code",
  codex: "Codex CLI",
  opencode: "OpenCode",
  gemini: "Gemini CLI",
  custom: "Eigener CLI-Agent",
  handoff: "Übergabe (Handoff)",
  lokal: "Lokale KI",
  aus: "KI aus",
};

function kiModus() { return state.status?.ki?.modus || "claude"; }
function istCliModus(m = kiModus()) { return CLI_MODI.has(m); }
function kiAgent(m = kiModus()) { return (state.status?.agenten || []).find((a) => a.id === m) || null; }
function kiName(m = kiModus()) { return kiAgent(m)?.name || KI_NAMEN[m] || m; }
function osName() { return state.status?.os || "macos"; }
function ordnerLabel() {
  const os = osName();
  return os === "windows" ? "Im Explorer zeigen" : os === "linux" ? "Im Ordner zeigen" : "Im Finder zeigen";
}

function zeigeHandoffDialog(r) {
  const pfad = r?.prompt_datei || "";
  const befehl = r?.befehl || "";
  const prompt = r?.prompt || "";
  const hinweis = r?.hinweis || "Der Prompt wurde gespeichert und kann direkt in Antigravity, einem IDE-Agenten oder im Terminal genutzt werden.";
  dialog(`
    <div class="dialog-body">
      <h2>Prompt zur Übergabe bereit</h2>
      <p class="muted" style="margin:0">${esc(hinweis)}</p>
      ${pfad ? `<div class="hinweis info">${ICON.doc}<div><b>Prompt-Datei:</b> <code>${esc(pfad)}</code></div></div>` : ""}
      ${befehl ? `<label class="feld">Terminal-Befehl (optional)<input type="text" readonly value="${esc(befehl)}" id="hf-befehl"></label>` : ""}
      ${prompt ? `<label class="feld">Prompt-Vorschau<textarea readonly rows="10" id="hf-prompt">${esc(prompt)}</textarea></label>` : ""}
    </div>
    <div class="dialog-foot">
      <button class="btn" data-schliessen>Schließen</button>
      ${befehl ? `<button class="btn" id="hf-copy-cmd">Befehl kopieren</button>` : ""}
      ${prompt ? `<button class="btn btn-primary" id="hf-copy-prompt">${ICON.doc}Prompt kopieren</button>` : ""}
    </div>`, (d) => {
    const kopiere = async (text, label) => {
      try {
        await navigator.clipboard.writeText(text);
        toast(`${label} in die Zwischenablage kopiert`);
      } catch {
        toast(`${label} konnte nicht automatisch kopiert werden – bitte manuell markieren`, true);
      }
    };
    $("#hf-copy-prompt", d)?.addEventListener("click", () => kopiere(prompt, "Prompt"));
    $("#hf-copy-cmd", d)?.addEventListener("click", () => kopiere(befehl, "Befehl"));
  });
}

function bewerbungStarten() {
  const stellen = [...state.auswahl.values()];
  const modus = kiModus();
  if (istCliModus(modus) || modus === "handoff") {
    const istHandoff = modus === "handoff";
    const name = kiName(modus);
    const btnText = istHandoff ? `${ICON.doc}Übergabe-Prompt erstellen` : `${ICON.term}Im Terminal starten`;
    dialog(`
      <div class="dialog-body">
        <h2>Bewerbungsunterlagen erstellen</h2>
        <p class="muted" style="margin:0"><b>Was passiert:</b> ${istHandoff
          ? `Es wird ein fertiger Übergabe-Prompt für ${stellen.length > 1 ? `die ${stellen.length} gewählten Stellen` : "die gewählte Stelle"} unter <code>.cockpit/</code> erstellt, den du in Antigravity oder einem anderen IDE-Agenten ausführen kannst.`
          : `${esc(name)} erstellt für ${stellen.length > 1 ? `die ${stellen.length} gewählten Stellen` : "die gewählte Stelle"} passende Lebenslauf- und Anschreiben-Entwürfe anhand deines Profils und trägt sie als vorbereitet in die Pipeline ein.`}</p>
        ${istHandoff ? "" : `<p class="muted" style="margin:0">Nach erfolgreichem Start im Terminal wird deine Stellenauswahl im Cockpit geleert.</p>`}
        <details class="muted small"><summary style="cursor:pointer">Verwendete Dateien im Projektordner</summary>
          <p style="margin:6px 0 0">Liest Profil (<code>profil.json</code>), Lebenslauf (<code>lebenslauf.json</code>), Vorgaben (<code>einstellungen.json</code>) und Tracker (<code>bewerbungen_tracker.csv</code>); schreibt Word-Dateien in <code>bewerbungen/</code> und ergänzt den Tracker.</p>
        </details>
        <div class="liste">${stellen.map((j) => `<div class="zeile"><div class="score ${scoreKlasse(j.score)}">${j.score}</div>
          <div class="zeile-main"><div class="zeile-titel">${esc(j.titel)}</div><div class="zeile-meta">${esc(j.firma)} · ${esc(j.ort)}</div></div></div>`).join("")}</div>
        <div id="dlg-fehler" class="hinweis bad" role="alert" hidden></div>
      </div>
      <div class="dialog-foot"><button class="btn" data-schliessen>Abbrechen</button>
        <button class="btn btn-primary" id="go">${btnText}</button></div>`, (d) => {
      let ergebnis = null;
      starteDialogAktion($("#go", d), $("#dlg-fehler", d),
        async () => { ergebnis = await api("/api/agent/bewerbung", { stellen }); },
        (selbeInstanz) => {
          if (selbeInstanz) {
            d.close();
            if (ergebnis?.gestartet !== false) auswahlLeeren();
          }
          if (ergebnis?.gestartet === false) {
            zeigeHandoffDialog(ergebnis);
          } else {
            toast(`${name} wurde im Terminal gestartet – Ergebnisse erscheinen in bewerbungen/ und im Tracker`);
          }
        }, "bewerbung");
    });
    return;
  }
  const lokal = modus === "lokal";
  dialog(`
    <div class="dialog-body">
      <h2>Bewerbungen im Cockpit vorbereiten</h2>
      <p class="muted" style="margin:0"><b>Was passiert:</b> Fällige Wiedervorlagen werden auf „Follow-up“ gesetzt, Firmen aus dem Tracker übersprungen und für ${stellen.length > 1 ? `die ${stellen.length} gewählten Stellen` : "die gewählte Stelle"} Analysefälle angelegt. Analyse, Lebenslauf, Anschreiben und Bewerbungsmappe bearbeitest du danach Schritt für Schritt im Cockpit.</p>
      <p class="muted" style="margin:0">${lokal ? "Die Entwürfe erstellt das lokale Modell (Qwen über Ollama)." : "KI ist aus: Die Fälle werden angelegt, die Entwürfe schreibst du selbst."}</p>
      <div class="liste">${stellen.map((j) => `<div class="zeile"><div class="score ${scoreKlasse(j.score)}">${j.score}</div>
        <div class="zeile-main"><div class="zeile-titel">${esc(j.titel)}</div><div class="zeile-meta">${esc(j.firma)} · ${esc(j.ort)}</div></div></div>`).join("")}</div>
      <div id="dlg-fehler" class="hinweis bad" role="alert" hidden></div>
    </div>
    <div class="dialog-foot"><button class="btn" data-schliessen>Abbrechen</button>
      <button class="btn btn-primary" id="go">${ICON.check}Fälle vorbereiten</button></div>`, (d) => {
    let ergebnis = null;
    starteDialogAktion($("#go", d), $("#dlg-fehler", d),
      async () => { ergebnis = await api("/api/bewerbungsablauf", { stellen }); },
      (selbeInstanz) => {
        if (selbeInstanz) d.close();
        if (ergebnis) zeigeAblaufErgebnis(ergebnis);
      }, "bewerbung");
  });
}

async function zeigeAblaufErgebnis(r) {
  const teile = [];
  if (r.followups?.length) teile.push(`${r.followups.length} Wiedervorlage(n) fällig`);
  if (r.faelle?.length) teile.push(`${r.faelle.length} Analysefall${r.faelle.length === 1 ? "" : "e"} vorbereitet`);
  if (r.uebersprungen?.length) teile.push(`${r.uebersprungen.length} übersprungen`);
  toast(teile.join(" · ") || "Nichts zu tun");
  (r.uebersprungen || []).slice(0, 3).forEach((x) =>
    toast(`${x.firma || x.titel}: ${x.grund}`, true));
  auswahlLeeren();
  // Pipeline und Dashboard nach dem Bewerbungsablauf aktualisieren.
  await ladeAlles();
  if (r.naechster) location.hash = `#analyse?fall=${encodeURIComponent(r.naechster)}`;
  else await route();
}

function bewerbungImCockpitHinweis() {
  const n = state.auswahl.size;
  const modus = kiModus();
  dialog(`
    <div class="dialog-body">
      <h2>Bewerbungsablauf im Cockpit</h2>
      <p class="muted" style="margin:0">${modus === "lokal"
        ? "Im lokalen Modus läuft der Ablauf im Cockpit: Stelle auswählen, Analyse und Entwürfe lokal erstellen, PDFs und Bewerbungsmappe bauen, Tracker-Eintrag anlegen."
        : "KI ist aus – der Ablauf legt nur die Fälle und Tracker-Einträge an; Texte bearbeitest du selbst."}</p>
      <p class="muted" style="margin:0">${n
        ? `${n} Stelle${n === 1 ? "" : "n"} ${n === 1 ? "ist" : "sind"} bereits in der Auswahl.`
        : "Wähle zuerst auf der Stellen-Seite die gewünschten Anzeigen aus."}</p>
      <div id="dlg-fehler" class="hinweis bad" role="alert" hidden></div>
    </div>
    <div class="dialog-foot"><button class="btn" data-schliessen>Abbrechen</button>
      <a class="btn" href="#stellen?auswahl=1" data-schliessen>Zur Stellenauswahl</a>
      ${n ? `<button class="btn btn-primary" id="wf-cockpit">Auswahl vorbereiten</button>` : ""}</div>`, (d) => {
    if (!n) return;
    const stellen = [...state.auswahl.values()];
    let ergebnis = null;
    starteDialogAktion($("#wf-cockpit", d), $("#dlg-fehler", d),
      async () => { ergebnis = await api("/api/bewerbungsablauf", { stellen }); },
      (selbeInstanz) => {
        if (selbeInstanz) d.close();
        if (ergebnis) zeigeAblaufErgebnis(ergebnis);
      }, "bewerbung");
  });
}

function workflowStarten(name) {
  if (name === "skill_gap") return skillGapStarten();
  const modus = kiModus();
  if (name === "bewerbung_komplett" && !istCliModus(modus) && modus !== "handoff") {
    return bewerbungImCockpitHinweis();
  }
  return workflowTerminal(name);
}

function workflowTerminal(name) {
  const modus = kiModus();
  const agentName = kiName(modus);
  const istHandoff = modus === "handoff";
  const texte = {
    bewerbung_komplett: {
      titel: istHandoff ? "Bewerbungs-Workflow übergeben" : "Bewerbungs-Workflow im Terminal starten",
      was: "Prüft offene Wiedervorlagen sowie neue Top-Stellen, schlägt eine Kurzliste vor und legt für deine Auswahl Anschreiben, Lebensläufe und vorbereitete Pipeline-Einträge an.",
      dateien: "Liest Tracker (<code>bewerbungen_tracker.csv</code>), Top-Stellen (<code>jobs_ranked.csv</code>), Profil (<code>profil.json</code>), Lebenslauf (<code>lebenslauf.json</code>) und Vorgaben (<code>einstellungen.json</code>); speichert in <code>bewerbungen/</code>.",
    },
    skill_gap: {
      titel: istHandoff ? "Skill-Gap-Prompt übergeben" : "Skill-Gap-Analyse & Kurssuche im Terminal starten",
      was: "Wertet die Marktanforderungen gegen dein Profil aus, aktualisiert das Skill-Radar und sucht passende Kursempfehlungen für deine drei größten Lücken.",
      dateien: "Liest <code>jobs_ranked.csv</code>, <code>profil.json</code> und <code>einstellungen.json</code>; schreibt das aktuelle Radar sowie <code>kurs_empfehlungen_JJJJ-MM.md</code> ins Projektverzeichnis.",
    },
  };
  const info = texte[name];
  if (!info) {
    sicher(async () => {
      const r = await api("/api/agent/workflow", { name });
      if (r?.gestartet === false) zeigeHandoffDialog(r);
      else toast(`${agentName} wurde im Terminal gestartet`);
      return r;
    });
    return;
  }
  dialog(`
    <div class="dialog-body">
      <h2>${info.titel}</h2>
      <p class="muted" style="margin:0"><b>Was passiert:</b> ${info.was}</p>
      <details class="muted small"><summary style="cursor:pointer">Verwendete Dateien im Projektordner</summary>
        <p style="margin:6px 0 0">${info.dateien}</p>
      </details>
      <div id="dlg-fehler" class="hinweis bad" role="alert" hidden></div>
    </div>
    <div class="dialog-foot"><button class="btn" data-schliessen>Abbrechen</button>
      <button class="btn btn-primary" id="wf-go">${istHandoff ? `${ICON.doc}Übergabe-Prompt erstellen` : `${ICON.term}Im Terminal starten`}</button></div>`, (d) => {
    let ergebnis = null;
    starteDialogAktion($("#wf-go", d), $("#dlg-fehler", d),
      async () => { ergebnis = await api("/api/agent/workflow", { name }); },
      (selbeInstanz) => {
        if (selbeInstanz) d.close();
        if (ergebnis?.gestartet === false) zeigeHandoffDialog(ergebnis);
        else toast(`${agentName} wurde im Terminal gestartet`);
      }, `workflow:${name}`);
  });
}

/* ================================================================
   PIPELINE (Kanban & Liste)
   ================================================================ */
function pipelineStatusLabel(st) {
  return state.statuslabels?.[st] || (st ? st.charAt(0).toUpperCase() + st.slice(1) : "");
}

function followupBeschreibung(r) {
  const d = r["Follow-up am"];
  if (r.Status === "follow-up") {
    if (!d) return "Nachgefasst (Kontaktdatum noch offen)";
    if (d === isoDatum()) return `Heute nachgefasst (${kurzDatum(d)})`;
    return d < isoDatum() ? `Nachgefasst: ${kurzDatum(d)}` : `Nächster Kontakt geplant: ${kurzDatum(d)}`;
  }
  if (!d) return "";
  return `Wiedervorlage: ${kurzDatum(d)}`;
}

function zeigePipelineFehler(id, nachricht, retryFn) {
  const ziel = $(`[data-id="${id}"]`);
  if (!ziel) return;
  $(".pipe-fehler", ziel)?.remove();
  const box = document.createElement("div");
  box.className = "pipe-fehler";
  box.setAttribute("role", "alert");
  box.innerHTML = `<span>Speichern fehlgeschlagen: ${esc(nachricht)}</span>
    <button type="button" class="btn btn-sm" data-pipe-retry>Wiederholen</button>`;
  $("[data-pipe-retry]", box).addEventListener("click", () => {
    box.remove();
    retryFn();
  });
  ziel.append(box);
}

async function trackerStatusAendern(r, zielStatus, { aktion = "update", meldung = null, aufFehler = null, fokusTyp = "status" } = {}) {
  const vorher = { Status: r.Status, "Beworben am": r["Beworben am"], "Follow-up am": r["Follow-up am"] };
  // Wechsel nach "follow-up" (Statusauswahl, Drag-and-drop) heißt: heute nachgefasst.
  // Sonst bliebe die alte Wiedervorlage stehen und würde als Kontaktdatum angezeigt.
  if (aktion === "update" && zielStatus === "follow-up" && r.Status !== "follow-up") {
    aktion = "nachgefasst";
    meldung ??= (eintrag) => `${r.Firma} → Heute nachgefasst (${fmtDatum(eintrag["Follow-up am"] || isoDatum())})`;
  }
  const payload = { aktion, ...trackerBasis(r) };
  if (aktion === "update") payload.Status = zielStatus;
  const altIdx = $$("#view [data-id]").findIndex((el) => +el.dataset.id === r.id);
  let res;
  try {
    res = await api("/api/tracker", payload);
  } catch (e) {
    aufFehler?.(e);
    if (e.konflikt) {
      // Kein „Wiederholen“: Erst den aktuellen Stand zeigen, dann neu entscheiden.
      toast(`${r.Firma}: nicht gespeichert. ${e.message} Die Ansicht zeigt jetzt den aktuellen Stand.`, true);
      await ladeAlles();
      await route();
      $(`[data-status-id="${r.id}"]`)?.focus({ preventScroll: true });
      return null;
    }
    zeigePipelineFehler(r.id, e.message, () => trackerStatusAendern(r, zielStatus, { aktion, meldung, aufFehler, fokusTyp }));
    toast(e.message, true);
    return null;
  }
  await ladeAlles();
  await route();
  if ($(".pipe-toolbar")) {
    const zielSel = $(`[data-status-id="${r.id}"]`);
    const zielKarte = $(`#view [data-id="${r.id}"]`);
    if (fokusTyp === "status" && zielSel) {
      zielSel.focus({ preventScroll: true });
    } else if (zielKarte) {
      ($(":is(select, button, a)", zielKarte) || zielKarte).focus({ preventScroll: true });
    } else {
      const alle = $$("#view [data-id]");
      if (alle.length && altIdx >= 0) {
        const nachbar = alle[Math.min(altIdx, alle.length - 1)];
        ($(":is(select, button, a)", nachbar) || nachbar).focus({ preventScroll: true });
      } else {
        $(".pipe-filter .btn-primary, #pipe-weitere-status")?.focus({ preventScroll: true });
      }
    }
  }
  const neu = res.eintrag || {};
  const text = meldung ? meldung(neu) : `${r.Firma} → ${pipelineStatusLabel(zielStatus)}`;
  toast(text, false, {
    label: "Rückgängig",
    fn: () => trackerUpdate({
      aktion: "update", ...trackerBasis(neu, res.stand), ...vorher, rueckgaengig: true,
    }, `${r.Firma}: zurückgesetzt`),
  });
  return res;
}

const PIPE_PRIMAER = ["beworben", "interview"];

function kalibrierungHtml() {
  const k = state.kalibrierung;
  if (!k) return "";
  const zeilen = (k.bereiche || []).filter((b) => b.bewerbungen);
  return `<details class="card kal-card">
    <summary><b>Kalibrierung – Score vs. Rücklauf</b> <span class="muted small">${k.gesamt ? `${k.gesamt} Statuswechsel im Verlauf` : "noch kein Verlauf"}</span></summary>
    ${zeilen.length ? `<div class="kal-tabelle">
      <div class="kal-kopf"><span>Score</span><span>Bewerbungen</span><span>Rückmeldung</span><span>Quote</span><span>Interview</span></div>
      ${zeilen.map((b) => `<div class="kal-zeile"><span class="chip">${b.bereich}</span><span>${b.bewerbungen}</span><span>${b.rueckmeldungen}</span><b>${b.quote === null ? "–" : b.quote + " %"}</b><span>${b.interviews}${b.interview_quote !== null ? ` (${b.interview_quote} %)` : ""}</span></div>`).join("")}
    </div>` : `<div class="muted small" style="padding:8px 2px">Noch keine beworbenen Stellen – die Kalibrierung füllt sich, sobald Bewerbungen raus sind.</div>`}
    <p class="muted small" style="margin:8px 0 0">Jeder Statuswechsel landet append-only in <code>pipeline_status_log.csv</code>. So siehst du, ab welchem Score Einladungen kommen, und kannst die Gewichte in den Einstellungen daran ausrichten.</p>
  </details>`;
}

function renderPipeline({ fokus = null, sprung = true } = {}) {
  const statuswerte = state.statuswerte;
  const query = new URLSearchParams(location.hash.split("?")[1] || "");
  if (sprung) {
    if (query.get("kalender") === "1") state.pipelineAnsicht = "kalender";
    if (query.get("faellig") === "1") state.pipelineFilter = "faellig";
    else if (query.get("status") && statuswerte.includes(query.get("status"))) state.pipelineFilter = query.get("status");
    else if (query.has("id")) state.pipelineFilter = "alle";
    const markiertId = query.has("id") ? +query.get("id") : null;
    state.pipelineMarkiert = Number.isFinite(markiertId) ? markiertId : null;
  }
  const oeffneNeu = sprung && query.get("neu") === "1";

  const ansicht = state.pipelineAnsicht || (window.matchMedia("(max-width: 820px)").matches ? "liste" : "board");
  setHeader("Bewerbungs-Pipeline",
    ansicht === "board"
      ? `${state.tracker.length} Einträge · Status direkt an der Karte ändern oder per Drag & Drop verschieben`
      : ansicht === "kalender" ? "Termine und Wiedervorlagen im Überblick"
      : `${state.tracker.length} Einträge · Status direkt in der Zeile ändern`,
    `<button class="btn btn-primary" id="neu-eintrag">${ICON.plus}Bewerbung hinzufügen</button>`);

  const faellig = state.tracker.filter((r) => r.faellig);
  const filter = state.pipelineFilter;
  const gezeigte = filter === "alle" ? state.tracker
    : filter === "faellig" ? faellig
    : state.tracker.filter((r) => r.Status === filter);
  const spalten = statuswerte.includes(filter) ? [filter] : statuswerte;
  const primaerStatus = statuswerte.filter((st) => PIPE_PRIMAER.includes(st));
  const weitereStatus = statuswerte.filter((st) => !PIPE_PRIMAER.includes(st));
  const kompakt = window.matchMedia("(max-width: 640px)").matches;
  const gezeigteStatusBtns = kompakt ? [] : primaerStatus;
  const auswahlStatusListe = kompakt ? statuswerte : weitereStatus;
  const auswahlAktiv = auswahlStatusListe.includes(filter);

  $("#view").innerHTML = `
    ${faellig.length ? `<div class="hinweis">${ICON.bell}<div><b>Wiedervorlage fällig bei ${faellig.length} Bewerbung${faellig.length > 1 ? "en" : ""}.</b>
      Nachfassen und mit „Nachgefasst“ festhalten – oder Wiedervorlage unter „Bearbeiten“ verschieben.</div></div>` : ""}
    <div class="pipe-toolbar">
      <div class="pipe-filter" role="group" aria-label="Statusfilter">
        <button type="button" class="btn btn-sm ${filter === "alle" ? "btn-primary" : ""}" data-pipe-filter="alle" aria-pressed="${filter === "alle"}">Alle (${state.tracker.length})</button>
        ${faellig.length ? `<button type="button" class="btn btn-sm ${filter === "faellig" ? "btn-primary" : ""}" data-pipe-filter="faellig" aria-pressed="${filter === "faellig"}">Fällig (${faellig.length})</button>` : ""}
        ${gezeigteStatusBtns.map((st) => {
          const cnt = state.tracker.filter((r) => r.Status === st).length;
          return `<button type="button" class="btn btn-sm ${filter === st ? "btn-primary" : ""}" data-pipe-filter="${st}" aria-pressed="${filter === st}">${esc(pipelineStatusLabel(st))} (${cnt})</button>`;
        }).join("")}
        ${auswahlStatusListe.length ? `<select id="pipe-weitere-status" class="pipe-weitere${auswahlAktiv ? " aktiv" : ""}" aria-label="${kompakt ? "Nach Status filtern" : "Weitere Status"}">
          <option value="">${kompakt ? "Status …" : "Weitere Status …"}</option>
          ${auswahlStatusListe.map((st) => {
            const cnt = state.tracker.filter((r) => r.Status === st).length;
            return `<option value="${st}" ${filter === st ? "selected" : ""}>${esc(pipelineStatusLabel(st))} (${cnt})</option>`;
          }).join("")}
        </select>` : ""}
      </div>
      <div class="segment pipe-ansicht" role="group" aria-label="Darstellung">
        <button type="button" data-pipe-ansicht="board" class="${ansicht === "board" ? "an" : ""}" aria-pressed="${ansicht === "board"}">Board</button>
        <button type="button" data-pipe-ansicht="liste" class="${ansicht === "liste" ? "an" : ""}" aria-pressed="${ansicht === "liste"}">Liste</button>
        <button type="button" data-pipe-ansicht="kalender" class="${ansicht === "kalender" ? "an" : ""}" aria-pressed="${ansicht === "kalender"}">Kalender</button>
      </div>
    </div>
    ${kalenderHinweiseHtml()}
    ${ansicht === "kalender" ? kalenderHtml() : kalibrierungHtml()}
    ${ansicht === "kalender" ? "" : ansicht === "liste" ? `
      <div class="card">
        <div class="liste pipe-liste">${gezeigte.length ? gezeigte.map(pipelineZeile).join("")
          : '<div class="leer">Keine Bewerbungen in diesem Filter.</div>'}</div>
      </div>` : `
      <div class="kanban ${spalten.length === 1 ? "kanban-einzel" : ""}" style="--kanban-spalten:${spalten.length}">${spalten.map((st) => {
        const karten = gezeigte.filter((r) => r.Status === st);
        return `<div class="spalte" data-status="${st}">
          <div class="spalte-kopf"><span class="farbe"></span>${esc(pipelineStatusLabel(st))}<span class="zahl">${karten.length}</span></div>
          ${karten.map(karte).join("") || '<div class="muted small" style="padding:8px 2px">Leer</div>'}
        </div>`;
      }).join("")}</div>`}`;

  kalenderBinden();
  $("#neu-eintrag").addEventListener("click", () => eintragDialog());
  const setzePipeFilter = (zielFilter, fokusZiel) => {
    state.pipelineFilter = zielFilter;
    state.pipelineMarkiert = null;
    const hash = zielFilter === "alle" ? "#pipeline"
      : zielFilter === "faellig" ? "#pipeline?faellig=1" : `#pipeline?status=${encodeURIComponent(zielFilter)}`;
    history.replaceState(null, "", hash);
    renderPipeline({ fokus: fokusZiel, sprung: false });
  };
  $$("[data-pipe-filter]").forEach((b) => b.addEventListener("click", () => {
    const f = b.dataset.pipeFilter;
    setzePipeFilter(f, `[data-pipe-filter="${f}"]`);
  }));
  $("#pipe-weitere-status")?.addEventListener("change", (e) => {
    setzePipeFilter(e.target.value || "alle", "#pipe-weitere-status");
  });
  $$("[data-pipe-ansicht]").forEach((b) => b.addEventListener("click", () => {
    const v = b.dataset.pipeAnsicht;
    state.pipelineAnsicht = v;
    renderPipeline({ fokus: `[data-pipe-ansicht="${v}"]`, sprung: false });
  }));
  $$(".karte").forEach((k) => {
    k.addEventListener("dragstart", (e) => e.dataTransfer.setData("text/plain", k.dataset.id));
  });
  $$(".spalte").forEach((sp) => {
    sp.addEventListener("dragover", (e) => { e.preventDefault(); sp.classList.add("drop"); });
    sp.addEventListener("dragleave", () => sp.classList.remove("drop"));
    sp.addEventListener("drop", async (e) => {
      e.preventDefault(); sp.classList.remove("drop");
      const id = +e.dataTransfer.getData("text/plain");
      const r = state.tracker.find((x) => x.id === id);
      if (!r || r.Status === sp.dataset.status) return;
      const res = await trackerStatusAendern(r, sp.dataset.status);
      if (res && ["eingeladen", "interview"].includes(sp.dataset.status)) kalenderDialog({}, r);
    });
  });
  $$("[data-status-id]").forEach((sel) => sel.addEventListener("change", async (e) => {
    const r = state.tracker.find((x) => x.id === +sel.dataset.statusId);
    if (!r || r.Status === e.target.value) return;
    await trackerStatusAendern(r, e.target.value, {
      aufFehler: () => { sel.value = r.Status; },
    });
  }));
  if (fokus) {
    $(fokus)?.focus({ preventScroll: true });
  } else if (sprung && state.pipelineMarkiert != null) {
    const ziel = $(`[data-id="${state.pipelineMarkiert}"]`);
    if (ziel) {
      ziel.classList.add("markiert");
      const reduziert = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      ziel.scrollIntoView({ behavior: reduziert ? "auto" : "smooth", block: "center" });
      ziel.focus({ preventScroll: true });
    }
  }
  if (oeffneNeu) {
    history.replaceState(null, "", "#pipeline");
    eintragDialog();
  }
}

function statusAuswahlHtml(r) {
  const werte = state.statuswerte;
  return `<select class="status-wahl" data-status-id="${r.id}" aria-label="Status für ${esc(r.Firma)}">
    ${werte.map((s) => {
      const label = s === "follow-up" && r.Status !== "follow-up" ? "Heute nachgefasst" : pipelineStatusLabel(s);
      return `<option value="${s}" ${s === r.Status ? "selected" : ""}>${esc(label)}</option>`;
    }).join("")}
  </select>`;
}

function karteAktionenHtml(r) {
  const brauchtKontakt = r.faellig || (r.Status === "follow-up" && (!r["Follow-up am"] || r["Follow-up am"] > isoDatum()));
  return `${r.Status === "vorbereitet" ? `<button class="btn btn-sm btn-primary" data-raus="${r.id}">${ICON.check}Als beworben markieren</button>` : ""}
    ${brauchtKontakt ? `<button class="btn btn-sm btn-primary" data-nachgefasst="${r.id}">${ICON.check}Nachgefasst</button>` : ""}
    ${statusAuswahlHtml(r)}
    ${r.dokumente.length ? `<button class="btn btn-sm" data-docs="${r.id}" aria-label="Unterlagen (${r.dokumente.length})">${ICON.doc}${r.dokumente.length}</button>` : ""}
    ${r.Link ? `<a class="btn btn-sm" href="${safeUrl(r.Link)}" target="_blank" rel="noopener" aria-label="Anzeige für ${esc(r.Firma)} öffnen" title="Anzeige">${ICON.ext}</a>` : ""}
    ${r["Analyse-ID"] ? `<a class="btn btn-sm" href="#analyse?fall=${encodeURIComponent(r["Analyse-ID"])}">Zur Stelle</a>` : ""}
    <button class="btn btn-sm" data-kalender-bewerbung="${r.id}">Termin</button>
    <button class="btn btn-sm" data-bearbeiten="${r.id}">Bearbeiten</button>`;
}

function karte(r) {
  const tage = tageSeit(r["Beworben am"]);
  const fu = followupBeschreibung(r);
  const istMarkiert = state.pipelineMarkiert === r.id;
  const markiert = istMarkiert ? " markiert" : "";
  const labelAttr = istMarkiert ? ` tabindex="-1" role="region" aria-label="Bewerbung: ${esc(r.Firma)}${r.Position ? ` – ${esc(r.Position)}` : ""}${r.faellig ? " (Wiedervorlage fällig)" : ""}"` : "";
  return `<div class="karte ${r.faellig ? "faellig" : ""}${markiert}" draggable="true" data-id="${r.id}"${labelAttr}>
    <div class="karte-firma">${esc(r.Firma)}</div>
    <div class="karte-pos">${esc(r.Position)}</div>
    <div class="karte-daten">
      <span title="Erstellt am ${fmtDatum(r["Erstellt am"])}">Erstellt: ${kurzDatum(r["Erstellt am"]) || "–"}</span>
      ${r["Beworben am"] ? `<span title="Beworben am ${fmtDatum(r["Beworben am"])}">Beworben: ${kurzDatum(r["Beworben am"])} (${tage} T.)</span>` : ""}
      ${fu ? `<span>${fu}</span>` : ""}
      ${kalenderNaechster(r)}
      ${r.faellig ? '<span class="chip warn" style="justify-self:start;margin-top:4px">Wiedervorlage fällig</span>' : ""}
      ${r.Notizen ? `<span class="notiz" style="margin-top:4px">${esc(r.Notizen)}</span>` : ""}
    </div>
    <div class="karte-aktionen">${karteAktionenHtml(r)}</div>
  </div>`;
}

function pipelineZeile(r) {
  const tage = tageSeit(r["Beworben am"]);
  const fu = followupBeschreibung(r);
  const istMarkiert = state.pipelineMarkiert === r.id;
  const markiert = istMarkiert ? " markiert" : "";
  const labelAttr = istMarkiert ? ` tabindex="-1" role="region" aria-label="Bewerbung: ${esc(r.Firma)}${r.Position ? ` – ${esc(r.Position)}` : ""}${r.faellig ? " (Wiedervorlage fällig)" : ""}"` : "";
  return `<div class="zeile pipe-zeile ${r.faellig ? "faellig" : ""}${markiert}" data-id="${r.id}"${labelAttr}>
    <div class="zeile-main">
      <div class="zeile-titel"><span>${esc(r.Firma)}</span>${r.Position ? `<span class="pipe-titel-sep"> – </span><span class="pipe-titel-pos">${esc(r.Position)}</span>` : ""}</div>
      <div class="zeile-meta">
        ${chipStatus(r.Status)}
        <span>Erstellt ${fmtDatum(r["Erstellt am"])}</span>
        ${r["Beworben am"] ? `<span>Beworben ${fmtDatum(r["Beworben am"])} (vor ${tage} T.)</span>` : ""}
        ${fu ? `<span>${fu}</span>` : ""}
        ${r.faellig ? '<span class="chip warn">Wiedervorlage fällig</span>' : ""}
        ${r.Notizen ? `<span>${esc(r.Notizen)}</span>` : ""}
      </div>
    </div>
    <div class="karte-aktionen">${karteAktionenHtml(r)}</div>
  </div>`;
}

/* Ausgangsstand eines Eintrags: Damit erkennt der Server Änderungen aus einem
   anderen Fenster und verschobene Zeilen. */
function trackerBasis(r, stand = state.trackerStand) {
  const { dokumente, faellig, ...basis } = r;
  return { id: r.id, basis, stand };
}

async function trackerUpdate(daten, meldung, aufKonflikt = null) {
  let r = null, konflikt = null;
  try {
    r = await api("/api/tracker", daten);
    if (meldung) toast(meldung);
  } catch (e) {
    konflikt = e.konflikt;
    if (!e.handoff && !(konflikt && aufKonflikt)) toast(e.message, true);
  }
  if (r || konflikt) { await ladeAlles(); await route(); }
  if (konflikt) aufKonflikt?.(konflikt);
  return r;
}

function inTagenAb(iso, n) {
  if (!iso) return "";
  const d = new Date(iso + "T00:00:00");
  if (Number.isNaN(d.getTime())) return "";
  d.setDate(d.getDate() + n);
  return isoDatum(d);
}

function eintragDialog(r, vorschlag = null) {
  const neu = !r;
  r = r || { Firma: "", Position: "", Link: "", Status: "vorbereitet", Notizen: "", Ergebnis: "", "Beworben am": "", "Follow-up am": "" };
  if (neu && vorschlag) Object.assign(r, vorschlag);
  const werte = state.statuswerte;
  const zeigeDatenInitial = !neu || r.Status !== "vorbereitet";
  const fuLabel = r.Status === "follow-up" ? "Follow-up / Kontakt am" : "Wiedervorlage (Follow-up ab)";
  dialog(`
    <form class="dialog-body" id="eintrag-form">
      <div id="eintrag-konflikt" class="konflikt" tabindex="-1" role="group" aria-labelledby="konflikt-titel" hidden></div>
      <h2>${neu ? "Bewerbung hinzufügen" : esc(r.Firma)}</h2>
      <div class="form-grid">
        <label class="feld">Firma<input name="Firma" required value="${esc(r.Firma)}"></label>
        <label class="feld">Position<input name="Position" value="${esc(r.Position)}"></label>
        <label class="feld voll">Link zur Anzeige<input name="Link" type="url" value="${esc(r.Link)}"></label>
        <label class="feld">Status<select name="Status">${werte.map((s) =>
          `<option value="${s}" ${s === r.Status ? "selected" : ""}>${esc(pipelineStatusLabel(s))}</option>`).join("")}</select></label>
        ${neu ? "" : `<label class="feld">Ergebnis<input name="Ergebnis" value="${esc(r.Ergebnis)}" placeholder="z. B. Absage per Mail"></label>`}
        <div class="form-grid voll" id="eintrag-daten-felder" ${zeigeDatenInitial ? "" : "hidden"}>
          <label class="feld">Beworben am<input name="Beworben am" type="date" value="${esc(r["Beworben am"])}" ${r.Status === "beworben" ? "required" : ""}></label>
          <label class="feld"><span id="eintrag-fu-label">${fuLabel}</span><input name="Follow-up am" type="date" value="${esc(r["Follow-up am"])}"></label>
        </div>
        <label class="feld voll">Notizen<textarea name="Notizen">${esc(r.Notizen)}</textarea></label>
      </div>
    </form>
    <div class="dialog-foot">
      ${neu ? "" : `<button class="btn btn-danger" id="loeschen" style="margin-right:auto">${ICON.trash}Löschen</button>`}
      <button class="btn" data-schliessen>Abbrechen</button>
      <button class="btn btn-primary" id="speichern">Speichern</button>
    </div>`, (d) => {
    const form = $("#eintrag-form", d);
    const statusSel = $('[name="Status"]', form);
    const datenWrap = $("#eintrag-daten-felder", form);
    const beworbenIn = $('[name="Beworben am"]', form);
    const fuIn = $('[name="Follow-up am"]', form);
    const fuLabelEl = $("#eintrag-fu-label", form);
    if (neu && !fuIn.value) fuIn.dataset.auto = "1";

    const syncAnzeige = () => {
      const st = statusSel.value;
      datenWrap.hidden = neu && st === "vorbereitet";
      beworbenIn.required = (st === "beworben");
      fuLabelEl.textContent = st === "follow-up" ? "Follow-up / Kontakt am" : "Wiedervorlage (Follow-up ab)";
    };
    const syncStatusFelder = () => {
      const st = statusSel.value;
      syncAnzeige();
      if (st === "beworben") {
        if (!beworbenIn.value) beworbenIn.value = isoDatum();
        if (!fuIn.value || fuIn.dataset.auto === "1") {
          fuIn.value = inTagenAb(beworbenIn.value, state.followupTage);
          fuIn.dataset.auto = "1";
        }
      } else if (neu && st === "vorbereitet") {
        beworbenIn.value = "";
        fuIn.value = "";
        fuIn.dataset.auto = "1";
      }
    };
    statusSel.addEventListener("change", syncStatusFelder);
    beworbenIn.addEventListener("input", () => {
      if (fuIn.dataset.auto === "1" || (!fuIn.value && statusSel.value === "beworben")) {
        fuIn.value = beworbenIn.value ? inTagenAb(beworbenIn.value, state.followupTage) : "";
        fuIn.dataset.auto = "1";
      }
    });
    fuIn.addEventListener("input", () => { fuIn.dataset.auto = ""; });

    // Formularwerte beim Öffnen: Gesendet wird nur, was davon abweicht.
    const formWerte = () => Object.fromEntries([...form.elements]
      .filter((el) => el.name in r).map((el) => [el.name, el.value]));
    let start = formWerte();
    let basis = neu ? null : trackerBasis(r);
    const knopf = $("#speichern", d);

    const zeigeKonflikt = (k, titel) => {
      const box = $("#eintrag-konflikt", d);
      box.hidden = false;
      const aktuell = k.eintrag;
      if (!aktuell) {
        // Gelöscht oder nicht eindeutig: Der Entwurf bleibt zum Kopieren stehen.
        knopf.disabled = true;
        const loeschen = $("#loeschen", d);
        if (loeschen) loeschen.disabled = true;
        box.innerHTML = `<h3 id="konflikt-titel">${esc(titel)}</h3>
          <p>${k.grund === "mehrdeutig"
            ? "Es gibt mehrere gleiche Einträge, und der Tracker wurde in einem anderen Fenster geändert."
            : "Der Eintrag wurde in einem anderen Fenster gelöscht oder umbenannt."}
            Kopiere bei Bedarf deine Eingaben, schließe den Dialog und öffne den Eintrag neu.</p>`;
        box.focus();
        return;
      }
      const entwurf = formWerte();
      const gruppe = ["Status", "Beworben am", "Follow-up am"];
      const gruppen = [gruppe, ...Object.keys(entwurf).filter((f) => !gruppe.includes(f)).map((f) => [f])];
      const offen = [], info = [];
      const setze = (werte, felder) => felder.forEach((f) => { form.elements[f].value = werte[f]; });
      // Die Anzeige kann vom gespeicherten Wert abweichen (Zeilenumbrüche, ungültiges Datum).
      setze(aktuell, Object.keys(entwurf));
      const jetzt = formWerte();
      for (const felder of gruppen) {
        const geaendert = felder.some((f) => entwurf[f] !== start[f]);
        const betroffen = felder.some((f) => k.felder.includes(f));
        if (geaendert) setze(entwurf, felder);
        if (geaendert && betroffen) offen.push(felder);
        else if (betroffen) info.push(...felder.filter((f) => k.felder.includes(f)));
      }
      start = jetzt;
      basis = trackerBasis(aktuell, k.stand);
      fuIn.dataset.auto = "";
      syncAnzeige();
      const lesbar = (f, w) => esc(!w ? "(leer)" : f === "Status" ? pipelineStatusLabel(w) : f.endsWith(" am") ? fmtDatum(w) : w);
      const liste = (felder, werte) => felder.map((f) =>
        `<span class="konflikt-wert">${felder.length > 1 ? `<b>${esc(f)}:</b> ` : ""}${lesbar(f, werte[f])}</span>`).join("");
      box.innerHTML = `<h3 id="konflikt-titel">${esc(titel)}</h3>
        <p>Der Eintrag wurde in einem anderen Fenster geändert.${offen.length ? " Entscheide, welcher Wert gelten soll, und speichere dann." : " Prüfe den aktuellen Stand, bevor du weitermachst."}</p>
        ${info.map((f) => `<p><b>${esc(f)}</b> ist jetzt: <span class="konflikt-wert">${lesbar(f, aktuell[f])}</span></p>`).join("")}
        ${offen.map((felder, i) => `<fieldset><legend>${felder.length > 1 ? "Status und Termine" : esc(felder[0])}</legend>
          <label><input type="radio" name="konflikt-${i}" value="aktuell"><span><span class="muted small">Gespeicherten Wert behalten</span>${liste(felder, jetzt)}</span></label>
          <label><input type="radio" name="konflikt-${i}" value="entwurf"><span><span class="muted small">Meinen Wert übernehmen</span>${liste(felder, entwurf)}</span></label>
        </fieldset>`).join("")}`;
      const pruefeAuswahl = () => { knopf.disabled = offen.some((_, i) => !$(`[name="konflikt-${i}"]:checked`, box)); };
      offen.forEach((felder, i) => $$(`[name="konflikt-${i}"]`, box).forEach((wahl) => wahl.addEventListener("change", () => {
        setze(wahl.value === "aktuell" ? jetzt : entwurf, felder);
        syncAnzeige();
        pruefeAuswahl();
      })));
      pruefeAuswahl();
      box.focus();
    };

    knopf.addEventListener("click", async () => {
      if (!form.reportValidity()) return;
      if (knopf.disabled) return;
      let daten = formWerte();
      if (!neu) {
        daten = Object.fromEntries(Object.entries(daten).filter(([f, w]) => w !== start[f]));
        if (!Object.keys(daten).length) { d.close(); toast("Keine Änderungen zu speichern"); return; }
      }
      let konflikt = null;
      knopf.disabled = true;
      try {
        if (neu && vorschlag) {
          daten.fall_id = vorschlag.fall_id;
          if (vorschlag.separat === true) daten.separat = true;
        }
        const ok = await trackerUpdate(neu ? { aktion: "neu", ...daten } : { aktion: "update", ...basis, ...daten },
          neu ? "Bewerbung angelegt" : "Gespeichert", (k) => { konflikt = k; });
        if (ok && knopf.isConnected) {
          d.close();
          if (vorschlag && location.hash.startsWith("#analyse?")) location.hash = "#pipeline?id=" + ok.id;
        }
      } finally { knopf.disabled = false; }
      if (konflikt && knopf.isConnected) zeigeKonflikt(konflikt, "Noch nicht gespeichert");
    });
    $("#loeschen", d)?.addEventListener("click", async () => {
      if (!(await bestaetige(`Eintrag „${r.Firma}“ wirklich aus dem Tracker löschen? Die Dokumente bleiben erhalten.`, "Eintrag löschen", "Löschen"))) return;
      const ok = await trackerUpdate({ aktion: "loeschen", ...basis }, "Eintrag gelöscht",
        (k) => { if (knopf.isConnected) zeigeKonflikt(k, "Nicht gelöscht"); });
      if (ok) d.close();
    });
  });
}

function dokumenteDialog(r) {
  dialog(`<div class="dialog-body"><h2>Unterlagen – ${esc(r.Firma)}</h2>
    <div>${r.dokumente.map(docZeile).join("")}</div></div>
    <div class="dialog-foot"><button class="btn" data-schliessen>Schließen</button></div>`);
}

/* ================================================================
   UNTERLAGEN
   ================================================================ */
async function renderDokumente() {
  setHeader("Unterlagen", "Lebensläufe, Anschreiben und Interview-Briefings aus dem Ordner bewerbungen/");
  $("#view").innerHTML = '<div class="leer">Lade …</div>';
  const d = await sicher(() => api("/api/dokumente"));
  if (!d) return;
  const firmen = Object.keys(d.gruppen).sort((a, b) => a.localeCompare(b, "de"));
  $("#view").innerHTML = `
    <div class="card" style="margin-bottom:18px">
      <div class="card-head"><h2>Stammdaten</h2><span class="spacer"></span>
        <span class="muted small">Grundlage für jede neue Bewerbung</span></div>
      <div class="doc-grid">${d.stamm.map(docZeile).join("")}</div>
    </div>
    <div class="doc-grid">
      ${firmen.length ? firmen.map((f) => {
        const t = state.tracker.find((r) => r.Firma.toLowerCase().replace(/\s/g, "") === f.toLowerCase().replace(/\s/g, ""));
        return `<div class="card"><div class="card-head"><h2>${esc(f)}</h2><span class="spacer"></span>${t ? chipStatus(t.Status) : ""}</div>
          ${d.gruppen[f].map(docZeile).join("")}</div>`;
      }).join("") : '<div class="card leer">Noch keine Unterlagen erstellt.</div>'}
    </div>`;
}

function docZeile(doc) {
  const pdf = doc.name.toLowerCase().endsWith(".pdf");
  const brief = doc.name.startsWith("Interview");
  return `<div class="doc">
    <div class="doc-icon ${pdf ? "pdf" : brief ? "brief" : ""}">${ICON.doc}</div>
    <div class="zeile-main"><div class="doc-name" title="${esc(doc.name)}">${esc(doc.name)}</div>
      <div class="muted small">${fmtDatum(doc.geaendert)} · ${Math.round(doc.groesse / 1024)} KB</div></div>
    <button class="btn btn-sm" data-oeffnen="${esc(doc.pfad)}">Öffnen</button>
    <button class="icon-btn" style="width:30px;height:30px" title="${ordnerLabel()}" aria-label="${ordnerLabel()}" data-finder="${esc(doc.pfad)}">${ICON.finder}</button>
  </div>`;
}

/* ================================================================
   INTERVIEW-PREP
   ================================================================ */
const ivNorm = (s) => (s || "").toLowerCase().replace(/[^a-z0-9äöüß]/g, "");

async function renderInterview() {
  setHeader("Interview-Workspace", "Vorbereitung, Übung und Nachbereitung pro Firma – auf Basis deiner analysierten Stellen",
    `<a class="btn" href="#pipeline">${ICON.plus}Zur Pipeline</a>`);
  const firma = state.ivFirma || "";
  const position = state.ivPosition || "";
  const seq = state.ivSeq = (state.ivSeq || 0) + 1;
  const d = await sicher(() => api(`/api/interview${firma ? `?firma=${encodeURIComponent(firma)}&position=${encodeURIComponent(position)}` : ""}`));
  if (!d || seq !== state.ivSeq || !(location.hash || "").startsWith("#interview")) return;
  state.ivDaten = d;
  const aktiv = d.aktiv || "";
  const aktivPosition = d.aktiv_position || "";
  state.ivFirma = aktiv;
  state.ivPosition = aktivPosition;
  if (aktiv) {
    try {
      state.ivChat = await api(`/api/interview/chat?firma=${encodeURIComponent(aktiv)}&position=${encodeURIComponent(aktivPosition)}`);
    } catch (e) {
      // Lesefehler sichtbar machen statt einen leeren Chat vorzutäuschen –
      // die Verlaufsdatei wird dabei nicht überschrieben.
      state.ivChat = { firma: aktiv, position: aktivPosition, nachrichten: [], ki: {},
        gespeichert: false, speicher_fehler: e.message };
    }
  } else {
    state.ivChat = null;
  }
  if (seq !== state.ivSeq || !(location.hash || "").startsWith("#interview")) return;
  const firmen = d.firmen || [];
  const info = firmen.find((x) => x.firma === aktiv && (x.position || "") === aktivPosition)
    || firmen.find((x) => x.firma === aktiv) || {};
  const optionen = firmen.slice();
  if (aktiv && !optionen.some((x) => x.firma === aktiv && (x.position || "") === aktivPosition)) {
    optionen.unshift({ firma: aktiv, position: aktivPosition, status: "", link: "", quelle: "manuell" });
  }
  const lauf = (d.laeufe || {})[ivNorm(aktiv)] || { schritte: {} };
  const schritteLauf = lauf.schritte || {};
  const z = d.zustand || {};
  const pos = z.positionierung || {};
  $("#view").innerHTML = `
    <div class="iv-layout">
      <div class="iv-spalte">
        <div class="card">
          <div class="card-head"><h2>Firma &amp; Stelle</h2></div>
          <label class="feld voll">Aus Tracker oder Analyse
            <select id="iv-firma">
              ${optionen.map((x) => {
                const wert = JSON.stringify([x.firma, x.position || ""]);
                const gewaehlt = x.firma === aktiv && (x.position || "") === aktivPosition;
                return `<option value="${esc(wert)}" ${gewaehlt ? "selected" : ""}>${esc(x.firma)}${x.position ? ` – ${esc(x.position)}` : ""}${x.status ? ` (${esc(x.status)})` : ""}</option>`;
              }).join("")}
              ${optionen.length ? "" : '<option value="">– keine Firma vorhanden –</option>'}
            </select></label>
          <div class="iv-frei">
            <input id="iv-firma-frei" placeholder="oder Firma direkt eingeben" value="${firmen.some((x) => x.firma === aktiv) ? "" : esc(aktiv)}">
            <button type="button" class="btn btn-sm" id="iv-firma-uebernehmen">Übernehmen</button>
          </div>
          ${info.status || info.link ? `<div class="an-meta" style="margin-top:8px">
            ${info.status ? `<span class="chip">${esc(info.status)}</span>` : ""}
            ${info.link ? `<a class="chip neu" href="${esc(info.link)}" target="_blank" rel="noopener">Anzeige</a>` : ""}
            ${info.quelle === "analyse" ? `<span class="chip ok">aus Analyse</span>` : ""}</div>` : ""}
          <div class="form-grid" style="margin-top:10px">
            <label class="feld">Gesprächsdatum<input id="iv-datum" type="date" value="${esc(state.ivDatum || "")}"></label>
            <label class="feld">Gesprächspartner<input id="iv-partner" placeholder="optional" value="${esc(state.ivPartner || "")}"></label>
          </div>
        </div>
        <div class="card">
          <div class="card-head"><h2>Coach-Schritte</h2><span class="muted small">${aktiv ? esc(aktiv) : "keine Firma"}</span></div>
          ${d.phasen.map((phase) => `<div class="iv-phase"><div class="iv-phase-titel">${phase}</div>
            ${d.schritte.filter((s) => s.phase === phase).map((s) => {
              const l = schritteLauf[s.id] || {};
              return `<div class="iv-schritt">
                <div class="zeile-main"><b>${s.titel}</b><div class="muted small">${s.text}</div>
                  ${l.gestartet ? `<div class="muted small">Gestartet: ${esc(l.gestartet)}${l.erledigt ? " · erledigt" : ""}</div>` : ""}</div>
                <button class="btn btn-sm iv-start-btn" data-iv-start="${s.id}" ${!aktiv || state.ivLaeuft ? "disabled" : ""}>Starten</button>
                <button class="icon-btn mini" title="${l.erledigt ? "Als offen markieren" : "Als erledigt markieren"}" aria-label="Erledigt umschalten" data-iv-erledigt="${s.id}" ${!aktiv ? "disabled" : ""}>${l.erledigt ? "✓" : "○"}</button>
              </div>`;
            }).join("")}
          </div>`).join("")}
        </div>
      </div>
      <div class="iv-spalte">
        <div class="card" id="iv-chat-karte">${ivChatInhalt()}</div>
        <div class="card">
          <div class="card-head"><h2>Gemeinsamer Zustand</h2>
            <button class="btn btn-sm" id="iv-oeffnen">Öffnen</button></div>
          <p class="muted small" style="margin:0 0 8px">interview/coaching_state.md${z.aktualisiert ? ` · Stand ${esc(z.aktualisiert)}` : ""}</p>
          ${pos.kern ? `<div class="iv-block"><div class="an-sub">Positionierung</div><p style="margin:0">${esc(pos.kern)}</p>${pos.hook ? `<p class="muted small" style="margin:4px 0 0">Hook: ${esc(pos.hook)}</p>` : ""}</div>` : ""}
          ${z.einwaende ? `<div class="iv-block"><div class="an-sub">Erwartete Einwände</div><div class="iv-text">${esc(z.einwaende)}</div></div>` : ""}
          ${z.loop ? `<div class="iv-block"><div class="an-sub">Interview-Loop: ${esc(aktiv)}</div><div class="iv-text">${esc(z.loop)}</div></div>` : ""}
          ${(z.stories || []).length ? `<div class="iv-block"><div class="an-sub">Storybank (${z.stories.length})</div>
            ${z.stories.slice(0, 8).map((s) => `<div class="iv-story"><b>${esc(s.id)}</b> ${esc(s.titel)}${s.skill ? ` <span class="chip">${esc(s.skill)}</span>` : ""}${s.secret ? `<div class="muted small">Earned Secret: ${esc(s.secret)}</div>` : ""}</div>`).join("")}</div>` : ""}
          ${!pos.kern && !z.loop && !(z.stories || []).length ? `<div class="leer">Noch keine Coaching-Daten. Starte links mit „Research“ oder „Decode“ – der Coach schreibt den Zustand hier fort.</div>` : ""}
          <div class="knopf-reihe" style="margin-top:10px">
            <button class="btn btn-sm" id="iv-aktualisieren">${ICON.refresh}Aktualisieren</button>
            <button class="btn btn-sm btn-primary" id="iv-sync" ${aktiv ? "" : "disabled"}>${ICON.spark}Erkenntnisse ins Profil</button>
          </div>
        </div>
        <div class="card">
          <div class="card-head"><h2>Letzte Coach-Sessions</h2></div>
          ${(z.sessions || []).length ? `<div class="iv-sessions">${z.sessions.map((s) => `<div class="iv-session"><span class="muted small">${esc(s.Date || "")}</span><div><b>${esc(s["Commands Run"] || "")}</b><div class="muted small">${esc(s["Key Outcomes"] || "")}</div></div></div>`).join("")}</div>` : '<div class="muted small">Noch keine Session im Zustand vermerkt.</div>'}
        </div>
        <div class="card iv-quellen">
          <div class="card-head"><h2>Verwendete Bausteine</h2></div>
          <p>Interview-Coaching basiert auf <b>interview-coach-skill</b> von Noam Segal (MIT). Posting-Guard, Verb-Drift-Check und Status-Kalibrierung sind Versatzstücke aus <b>career-ops</b> von Santiago Fernández de Valderrama (MIT); der Posting-Guard geht auf <b>ai-job-search</b> von Mads Lorentzen (MIT) zurück.</p>
          <p class="muted small" style="margin:6px 0 0">Lizenz- und Quellenangaben: <code>THIRD_PARTY_NOTICES.md</code> im Projektordner.</p>
        </div>
      </div>
    </div>`;
  const neu = () => { if ((location.hash || "").startsWith("#interview")) renderInterview(); };
  $("#iv-firma").addEventListener("change", (e) => {
    try {
      const [firma, position] = JSON.parse(e.target.value);
      state.ivFirma = firma;
      state.ivPosition = position || "";
    } catch {
      state.ivFirma = e.target.value;
      state.ivPosition = "";
    }
    neu();
  });
  $("#iv-firma-uebernehmen").addEventListener("click", () => {
    const wert = $("#iv-firma-frei").value.trim();
    if (!wert) return toast("Bitte eine Firma eingeben", true);
    state.ivFirma = wert;
    state.ivPosition = "";
    neu();
  });
  $("#iv-datum").addEventListener("input", (e) => { state.ivDatum = e.target.value; });
  $("#iv-partner").addEventListener("input", (e) => { state.ivPartner = e.target.value; });
  $("#iv-aktualisieren").addEventListener("click", neu);
  $("#iv-oeffnen").addEventListener("click", () => api("/api/oeffnen", {
    pfad: "interview/coaching_state.md" }).catch((e) => toast(e.message, true)));
  $("#iv-sync").addEventListener("click", async () => {
    try {
      // Eine offene Profiländerung zuerst sichern – nicht verwerfen, sonst
      // überschreibt der Sync den lokal editierten Stand mit dem alten von der Platte.
      if (typeof CV !== "undefined" && CV.saveTimer?.profil) {
        clearTimeout(CV.saveTimer.profil);
        delete CV.saveTimer.profil;
        await api("/api/profil", CV.profil);
      }
      const r = await api("/api/interview/profil", { firma: aktiv });
      // CV ist optional: lebenslauf.js lädt erst bei Profil-/Editor-Ansicht.
      if (typeof CV !== "undefined" && r.profil && CV.cv) CV.profil = r.profil;
      toast(`Ins Profil übernommen: ${(r.geschrieben || []).join(", ")}`);
    } catch (e) {
      toast(e.message || "Übernehmen fehlgeschlagen", true);
    }
  });
  $$("[data-iv-start]").forEach((b) => b.addEventListener("click", async () => {
    if (state.ivLaeuft) return;
    const schritt = b.dataset.ivStart;
    state.ivLaeuft = schritt;
    b.disabled = true;
    b.innerHTML = `<span class="an-spin" aria-hidden="true"></span>Startet …`;
    try {
      const r = await api("/api/interview/start", {
        firma: aktiv, position: info.position || "", schritt,
        datum: state.ivDatum || "", gespraechspartner: state.ivPartner || "",
      });
      if (r?.gestartet === false) zeigeHandoffDialog(r);
      else toast("Coach läuft im Terminal");
    } catch (e) {
      toast(e.message || "Coach konnte nicht gestartet werden", true);
    } finally {
      state.ivLaeuft = null;
      neu();
    }
  }));
  $$("[data-iv-erledigt]").forEach((b) => b.addEventListener("click", async () => {
    const schritt = b.dataset.ivErledigt;
    const l = schritteLauf[schritt] || {};
    try {
      const r = await api("/api/interview/erledigt", {
        firma: aktiv, position: info.position || "", schritt, erledigt: !l.erledigt });
      if (r.laeufe) state.ivLaeufe = r.laeufe;
      neu();
    } catch (e) {
      toast(e.message, true);
    }
  }));
  bindeChat();
}

/* ---------- Coach-Chat im Interview-Workspace ---------- */
const IV_BEREICH = { einwand: "Einwand", frage: "Frage", positionierung: "Positionierung", notiz: "Notiz" };

function ivChatHinweis() {
  const k = (state.ivChat || {}).ki || {};
  const modus = k.modus || kiModus();
  if (!modus) {
    return `<div class="hinweis">${ICON.bell}<div>Der KI-Zustand konnte nicht geladen werden – bitte unter <a href="#einstellungen?tab=ki">Einstellungen → KI</a> prüfen.</div></div>`;
  }
  if (modus === "aus") {
    return `<div class="hinweis">${ICON.bell}<div>Der KI-Modus ist <b>aus</b>. Chatten ist erst nach der Wahl eines KI-Agenten oder von <b>Lokal</b> unter <a href="#einstellungen?tab=ki">Einstellungen → KI</a> möglich – manuelle Arbeit bleibt offen.</div></div>`;
  }
  if (modus === "handoff") {
    return `<div class="hinweis info">${ICON.doc}<div style="flex:1">Der Übergabe-Modus ist aktiv. Starte links einen Coach-Schritt, um den Prompt für Antigravity / deinen IDE-Agenten zu kopieren.</div>
      <button type="button" class="btn btn-sm" id="iv-chat-handoff">${ICON.doc}Prompt erstellen</button></div>`;
  }
  if (modus === "lokal" && !k.lokal_bereit) {
    return `<div class="hinweis">${ICON.bell}<div>Der lokale Modus ist gewählt, aber Ollama oder das Modell ist noch nicht bereit. Unter <a href="#einstellungen?tab=ki">Einstellungen → KI</a> einrichten.</div></div>`;
  }
  if (istCliModus(modus)) {
    const ag = kiAgent(modus);
    if (ag && !ag.installiert) {
      return `<div class="hinweis">${ICON.bell}<div>${esc(kiName(modus))} ist nicht installiert. Bitte installieren oder unter <a href="#einstellungen?tab=ki">Einstellungen → KI</a> einen anderen Modus wählen.</div></div>`;
    }
  }
  return "";
}

function ivChatNachricht(n, i) {
  if (!n || typeof n !== "object") return "";
  const coach = n.rolle === "coach";
  const roh = Array.isArray(n.vorschlaege) ? n.vorschlaege : [];
  const vorschlaege = roh.map((v, j) => {
    if (!v || typeof v !== "object") return "";
    const status = v.status || "offen";
    const chip = status === "gespeichert" ? '<span class="chip ok">gespeichert</span>'
      : status === "fehler" ? '<span class="chip bad">nicht gespeichert</span>'
        : '<span class="chip">offen</span>';
    return `<div class="iv-vorschlag ${esc(status)}">
      <div class="iv-vorschlag-kopf"><span class="chip neu">${esc(IV_BEREICH[v.bereich] || v.bereich || "Erkenntnis")}</span>${chip}</div>
      <div class="iv-vorschlag-text">${esc(v.inhalt || "")}</div>
      ${v.meldung ? `<div class="muted small">${esc(v.meldung)}</div>` : ""}
      ${status !== "gespeichert" ? `<button class="btn btn-sm" data-iv-uebernehmen="${i}:${j}">${ICON.check}Übernehmen</button>` : ""}
    </div>`;
  }).join("");
  return `<div class="iv-msg ${coach ? "coach" : "nutzer"}">
    <div class="iv-msg-kopf"><b>${coach ? "Coach" : "Du"}</b><span class="muted small">${esc(n.zeit || "")}</span></div>
    <div class="${coach ? "md " : ""}iv-msg-text">${coach ? markdown(n.text || "") : esc(n.text || "").replace(/\n/g, "<br>")}</div>
    ${vorschlaege}
  </div>`;
}

function ivChatInhalt() {
  const c = state.ivChat;
  if (!c) {
    return `<div class="card-head"><h2>Coach-Chat</h2></div>
      <div class="muted small">Bitte zuerst links eine Firma auswählen – der Chat-Verlauf hängt an der Bewerbung.</div>`;
  }
  const nachrichten = Array.isArray(c.nachrichten) ? c.nachrichten : [];
  const k = c.ki || {};
  const modus = k.modus || kiModus();
  const cliBereit = istCliModus(modus) && (kiAgent(modus)?.installiert ?? true);
  const gesperrt = !((modus === "lokal" && k.lokal_bereit) || cliBereit);
  return `
    <div class="card-head"><h2>Coach-Chat</h2><span class="spacer"></span>
      <span class="muted small">${nachrichten.length} ${nachrichten.length === 1 ? "Nachricht" : "Nachrichten"}</span>
      <button class="btn btn-sm" id="iv-chat-neu" ${nachrichten.length ? "" : "disabled"}>${ICON.trash}Neu</button></div>
    ${ivChatHinweis()}
    <div class="iv-chat-verlauf" id="iv-chat-verlauf" aria-label="Chat-Verlauf">
      ${nachrichten.length ? nachrichten.map(ivChatNachricht).join("")
        : `<div class="leer">Noch kein Gespräch zu dieser Bewerbung. Fang mit einer Frage an oder starte z. B. mit „Mock-Interview“. Der Verlauf bleibt pro Bewerbung gespeichert.</div>`}
    </div>
    ${c.gespeichert === false ? `<div class="iv-chat-status fehler">${ICON.bell} Verlauf nicht gespeichert: ${esc(c.speicher_fehler || "Schreibfehler")}</div>`
      : c.kontextGekuerzt ? '<div class="iv-chat-status">Hinweis: Ältere Runden wurden dem Modell ausgeblendet – gespeichert bleibt alles.</div>' : ""}
    <div class="iv-chat-eingabe">
      <textarea id="iv-chat-text" rows="3" aria-label="Nachricht an den Coach" placeholder="Antwort oder Frage an den Coach … (Enter sendet, Shift+Enter neue Zeile)" ${gesperrt ? "disabled" : ""}></textarea>
      <button class="btn btn-primary" id="iv-chat-senden" ${gesperrt ? "disabled" : ""}>${ICON.send}Senden</button>
    </div>`;
}

function zeichneChat() {
  const karte = $("#iv-chat-karte");
  if (!karte) return;
  karte.innerHTML = ivChatInhalt();
  bindeChat();
  const verlauf = $("#iv-chat-verlauf");
  if (verlauf) verlauf.scrollTop = verlauf.scrollHeight;
}

async function ivChatSenden() {
  const c = state.ivChat;
  const feld = $("#iv-chat-text");
  const text = (feld?.value || "").trim();
  const btn = $("#iv-chat-senden");
  if (!c || !text || btn?.disabled) return;
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<span class="an-spin" aria-hidden="true"></span>Coach antwortet …`;
  }
  try {
    const r = await api("/api/interview/chat", { firma: c.firma, position: c.position || "", text });
    state.ivChat = { ...c, ...r, ki: r.ki || c.ki };
    if (feld) feld.value = "";
    zeichneChat();
    if (r.gespeichert === false) {
      toast(`Antwort angezeigt, aber nicht gespeichert: ${r.speicher_fehler || "Schreibfehler"}`, true);
    }
    if (r.hinweis) toast(r.hinweis);
  } catch (e) {
    toast(e.message, true);
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = `${ICON.send}Senden`;
    }
  }
}

async function ivChatUebernehmen(i, j) {
  const c = state.ivChat;
  if (!c) return;
  const btn = $(`[data-iv-uebernehmen="${i}:${j}"]`);
  if (btn) {
    btn.disabled = true;
    btn.textContent = "Speichert …";
  }
  try {
    const r = await api("/api/interview/chat/uebernehmen", {
      firma: c.firma, position: c.position || "", nachricht_index: i, vorschlag_index: j,
    });
    state.ivChat = { ...c, nachrichten: r.nachrichten };
    zeichneChat();
    const ok = r.ergebnis?.status === "gespeichert";
    toast(r.ergebnis?.meldung || (ok ? "Gespeichert" : "Nicht gespeichert"), !ok);
    if (r.verlauf_gespeichert === false) {
      toast(`Verlauf nicht gespeichert: ${r.verlauf_fehler || "Schreibfehler"}`, true);
    }
  } catch (e) {
    toast(e.message, true);
    if (btn) {
      btn.disabled = false;
      btn.textContent = "Übernehmen";
    }
  }
}

async function ivChatLeeren() {
  const c = state.ivChat;
  if (!c || !(c.nachrichten || []).length) return;
  if (!(await bestaetige("Den Chat-Verlauf dieser Bewerbung wirklich löschen?", "Chat löschen", "Löschen"))) return;
  try {
    await api("/api/interview/chat/leeren", { firma: c.firma, position: c.position || "" });
    state.ivChat = { ...c, nachrichten: [], aktualisiert: "" };
    zeichneChat();
    toast("Chat-Verlauf gelöscht");
  } catch (e) {
    toast(e.message, true);
  }
}

function bindeChat() {
  if (!state.ivChat) return;
  $("#iv-chat-senden")?.addEventListener("click", ivChatSenden);
  $("#iv-chat-text")?.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      ivChatSenden();
    }
  });
  $("#iv-chat-neu")?.addEventListener("click", ivChatLeeren);
  $("#iv-chat-handoff")?.addEventListener("click", async () => {
    const c = state.ivChat;
    if (!c) return;
    try {
      const r = await api("/api/interview/start", {
        firma: c.firma, position: c.position || "", schritt: "prep",
        datum: state.ivDatum || "", gespraechspartner: state.ivPartner || "",
      });
      if (r?.gestartet === false) zeigeHandoffDialog(r);
      else toast("Coach-Prompt erstellt");
    } catch (e) {
      toast(e.message || "Prompt konnte nicht erstellt werden", true);
    }
  });
  $$("[data-iv-uebernehmen]").forEach((b) => b.addEventListener("click", () => {
    const [i, j] = b.dataset.ivUebernehmen.split(":").map(Number);
    ivChatUebernehmen(i, j);
  }));
}

/* ================================================================
   SKILL-RADAR
   ================================================================ */
async function renderSkills() {
  const s = state.status || { skill_report: null };
  const hatReport = !!s.skill_report;
  const modus = kiModus();
  const istCli = istCliModus(modus);
  const agentName = kiName(modus);
  const headerButtons = [
    hatReport
      ? `<button class="btn" data-task="radar">${ICON.refresh}Radar neu berechnen</button>`
      : `<button class="btn" data-task="radar">${ICON.refresh}Radar berechnen</button>`,
    istCli
      ? `<button class="btn" id="sg-live-terminal">${ICON.term}Live-Kurssuche im Terminal</button>
         <button class="btn btn-primary" data-workflow="skill_gap">${ICON.spark}Kurse aus Katalog empfehlen</button>`
      : modus === "handoff"
        ? `<button class="btn btn-primary" data-workflow="skill_gap">${ICON.doc}Übergabe-Prompt erstellen</button>`
        : `<button class="btn btn-primary" data-workflow="skill_gap">${ICON.spark}${modus === "lokal" ? "Kurse lokal empfehlen" : "Kurse prüfen (KI aus)"}</button>`,
  ].join("");
  setHeader("Skill-Radar", hatReport ? `Letzte Auswertung: ${fmtDatum(s.skill_report)}` : "Noch keine Auswertung vorhanden", headerButtons);
  $("#sg-live-terminal")?.addEventListener("click", () => workflowTerminal("skill_gap"));
  const [d, sg] = await Promise.all([
    sicher(() => api("/api/dokumente")).then((x) => x || { kurse: [] }),
    sicher(() => api("/api/skill_gap")),
  ]);
  const luecken = sg?.luecken || [];
  const maxAnteil = Math.max(1, ...luecken.map((l) => l.anteil));
  $("#view").innerHTML = `
    <div class="hinweis info">${ICON.star}<div>Das Radar zählt, wie oft der Markt welche Skills fordert, und gleicht das mit deinem Profil ab.
      ${modus === "lokal"
        ? "„Kurse lokal empfehlen“ wählt daraus passende Kurse aus deinem Katalog – ohne Cloud-Abo."
        : istCli
          ? `„Kurse aus Katalog empfehlen“ nutzt ${esc(agentName)} im Cockpit für den Katalog. Optional recherchiert „Live-Kurssuche im Terminal“ aktuelle Zertifikate.`
          : modus === "handoff"
            ? "Im Übergabe-Modus erzeugt der Button einen Prompt für Antigravity / deinen IDE-Agenten."
            : "KI ist aus – das Radar zeigt die Lücken, Kurse musst du selbst heraussuchen."}</div></div>
    <div class="card" style="margin-bottom:18px">
      <div class="card-head"><h2>Top-Lücken</h2><span class="spacer"></span>
        <span class="chip ${modus === "lokal" || modus === "handoff" ? "ok" : "info"}">${esc(agentName)}</span></div>
      ${!sg ? `<p class="muted small">Lücken-Auswertung nicht abrufbar.</p>`
        : sg.fehler ? `<div class="hinweis">${ICON.bell}<div>${esc(sg.fehler)}</div></div>`
        : luecken.length ? luecken.map((l) => `
          <div class="skill-zeile"><span>${esc(l.skill)} <span class="muted">${esc(l.kategorie)}</span></span>
            <div class="ki-bar" style="width:160px"><span style="width:${Math.round(100 * l.anteil / maxAnteil)}%"></span></div>
            <span class="muted small">${l.anteil} % · ${l.anzahl}×</span></div>`).join("")
        : `<p class="muted small">Noch keine Lücken-Auswertung – berechne zuerst das Radar.</p>`}
      ${sg && !sg.fehler ? `<p class="muted small" style="margin-top:8px">Basis: ${sg.stellen} Stellen · Kurskatalog: ${sg.katalog_anzahl} Kurse</p>` : ""}
    </div>
    ${d.kurse.length ? `<div class="card" style="margin-bottom:18px">
      <div class="card-head"><h2>Kurs-Empfehlungen</h2><span class="spacer"></span>
        <select id="kurs-wahl">${d.kurse.map((k, i) => `<option value="${i}">${esc(k.name)}</option>`).join("")}</select></div>
      <div class="md" id="kurs-inhalt"></div></div>` : ""}
    ${hatReport ? '<iframe class="report-frame" src="/report/skills" title="Skill-Report"></iframe>' :
      `<div class="card leer">
        <b>Noch keine Skill-Auswertung vorhanden.</b><br>
        Berechne zuerst das Skill-Radar aus den gesammelten Stellen, um Marktnachfrage und Lücken zu sehen.
        <div style="margin-top:14px">
          <button type="button" class="btn btn-primary" data-task="radar">${ICON.refresh}Radar jetzt berechnen</button>
        </div>
      </div>`}`;
  if (d.kurse.length) {
    const zeige = (i) => { $("#kurs-inhalt").innerHTML = markdown(d.kurse[i].inhalt); };
    $("#kurs-wahl").addEventListener("change", (e) => zeige(+e.target.value));
    zeige(0);
  }
}

function skillGapStarten() {
  const modus = kiModus();
  if (modus === "handoff") return workflowTerminal("skill_gap");
  if (modus === "aus") {
    dialog(`<div class="dialog-body">
      <h2>Kursempfehlungen bei KI „Aus“</h2>
      <p class="muted" style="margin:0">Ohne KI werden keine Kurse ausgewählt. Das Radar zeigt dir die Lücken; vorhandene Empfehlungen stehen als Markdown auf dieser Seite, und du kannst Kurse selbst recherchieren.</p>
    </div>
    <div class="dialog-foot"><button class="btn" data-schliessen>OK</button></div>`);
    return;
  }
  const agentText = modus === "lokal" ? "Das lokale Modell" : kiName(modus);
  dialog(`
    <div class="dialog-body">
      <h2>Kurs-Empfehlungen aus Katalog erstellen</h2>
      <p class="muted" style="margin:0">${esc(agentText)} wählt für die Top-Lücken Kurse aus <code>skill_gap_kurse.csv</code>. Anbieter, Kosten, Dauer und Links werden aus dem Katalog übernommen – das Modell begründet nur die Auswahl.</p>
      <label class="feld" style="margin-top:10px">Eigene Kurs-Treffer einfügen (optional)
        <textarea id="sg-hits" rows="6" placeholder="Eine Zeile je Kurs: Lücke | Kurs | Anbieter | Kosten | Dauer | Link"></textarea>
        <span class="muted small" style="font-weight:500">Nur Lücke und Kurs sind Pflicht. Links werden auf http(s) geprüft.</span>
      </label>
      <div id="sg-fehler" class="hinweis bad" role="alert" hidden></div>
    </div>
    <div class="dialog-foot"><button class="btn" data-schliessen>Abbrechen</button>
      <button class="btn btn-primary" id="sg-go">${ICON.spark}Empfehlungen erstellen</button></div>`, (d) => {
    let ergebnis = null;
    starteDialogAktion($("#sg-go", d), $("#sg-fehler", d),
      async () => {
        ergebnis = await api("/api/skill_gap/erzeugen",
          { hits: $("#sg-hits", d).value });
      },
      (selbeInstanz) => {
        if (selbeInstanz) d.close();
        if (!ergebnis) return;
        toast(`Kurs-Empfehlungen gespeichert: ${ergebnis.pfad}`);
        (ergebnis.warnungen || []).forEach((w) => toast(w, true));
        if ((location.hash || "").startsWith("#skills")) renderSkills();
      }, "skill_gap");
  });
}

/* Minimaler Markdown-Renderer für die Kurs-Notizen (Text wird vorher escaped) */
function markdown(md) {
  const zeilen = esc(md).split("\n");
  let html = "", inListe = false, inTabelle = false;
  const inline = (t) => t
    .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
    .replace(/\*(.+?)\*/g, "<i>$1</i>")
    .replace(/`(.+?)`/g, "<code>$1</code>")
    .replace(/\[(.+?)\]\((https?:[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
  const schliessen = () => {
    if (inListe) { html += "</ul>"; inListe = false; }
    if (inTabelle) { html += "</table>"; inTabelle = false; }
  };
  for (const z of zeilen) {
    const h = z.match(/^(#{1,3})\s+(.*)/);
    if (h) { schliessen(); html += `<h${h[1].length}>${inline(h[2])}</h${h[1].length}>`; continue; }
    if (/^\s*[-*]\s+/.test(z)) {
      if (!inListe) { schliessen(); html += "<ul>"; inListe = true; }
      html += `<li>${inline(z.replace(/^\s*[-*]\s+/, ""))}</li>`; continue;
    }
    if (/^\s*\|/.test(z)) {
      if (/^\s*\|[\s:|-]+\|\s*$/.test(z)) continue;
      if (!inTabelle) { schliessen(); html += "<table>"; inTabelle = true; }
      html += "<tr>" + z.trim().replace(/^\||\|$/g, "").split("|").map((c) => `<td>${inline(c.trim())}</td>`).join("") + "</tr>";
      continue;
    }
    schliessen();
    if (z.trim()) html += `<p>${inline(z)}</p>`;
  }
  schliessen();
  return html;
}

/* ================================================================
   AUTOMATISIERUNGEN
   ================================================================ */
function renderAutomationen() {
  const t = state.status?.tasks || {
    scout: { status: "unbekannt", log: "" },
    radar: { status: "unbekannt", log: "" },
  };
  setHeader("Automatisierungen", "Alle Bausteine des Bewerbungsprozesses – direkt hier startbar");
  $("#view").innerHTML = `
    <div class="auto-grid">
      ${autoKarte(ICON.refresh, "", "Job-Scraping", "job_scout.py",
        "Holt Stellen von Arbeitsagentur, Adzuna, Arbeitnow und Himalayas, bewertet sie mit der Scoring-Engine und erkennt neue Treffer.",
        `<button class="btn btn-primary" data-task="scout">${ICON.refresh}Jetzt starten</button>
         <a class="btn" href="/report/jobs" target="_blank">${ICON.ext}Report</a>`, "scout", t.scout)}
      ${autoKarte(ICON.spark, "ok", "Bewerbungs-Workflow", (istCliModus() || kiModus() === "handoff") ? `${kiName()} · prompt_bewerbungs_workflow.txt` : "Cockpit · Bewerbungsablauf",
        "Follow-ups prüfen, Top-Stellen zeigen, Firma recherchieren, Lebenslauf + Anschreiben erstellen, Tracker ergänzen. Tipp: Stellen vorher unter „Stellen“ auswählen.",
        `<a class="btn btn-primary" href="#stellen">${ICON.brief}Stellen auswählen</a>
         <button class="btn" data-workflow="bewerbung_komplett">${kiModus() === "handoff" ? `${ICON.doc}Prompt übergeben` : istCliModus() ? `${ICON.term}Kompletter Ablauf` : `${ICON.check}Im Cockpit starten`}</button>`)}
      ${autoKarte(ICON.chat, "warn", "Interview-Workspace", "interview-coach-skill + JobScout-Daten",
        "Pro Firma: Research → Decode → Einwände → Fragen → Storybank → Mock/Drill → Debrief → Gehalt. Der Coach liest deine analysierten Stellen und schreibt den gemeinsamen Zustand fort.",
        `<a class="btn btn-primary" href="#interview">${ICON.chat}Workspace öffnen</a>`)}
      ${autoKarte(ICON.star, "info", "Skill-Radar", "skill_radar.py",
        "Misst die Marktnachfrage je Skill über alle gesammelten Stellen und zeigt Lücken samt Trend.",
        `<button class="btn btn-primary" data-task="radar">${ICON.refresh}Neu berechnen</button>
         <a class="btn" href="#skills">Ansehen</a>`, "radar", t.radar)}
      ${autoKarte(ICON.brief, "", "Skill-Gap + Kurssuche", kiModus() === "lokal" ? "skill_radar.py + lokales Modell" : (istCliModus() || kiModus() === "handoff") ? `${kiName()} · prompt_skill_gap_analyse.txt` : "skill_radar.py · KI aus",
        kiModus() === "lokal"
          ? "Wertet die Top-Lücken aus und lässt das lokale Modell passende Kurse aus dem Katalog auswählen; Fakten kommen aus dem Katalog."
          : "Startet das Radar, wählt passende Kurse für die Top-3-Lücken und schreibt kurs_empfehlungen_[Monat].md.",
        `<button class="btn btn-primary" data-workflow="skill_gap">${kiModus() === "handoff" ? `${ICON.doc}Prompt übergeben` : istCliModus() ? `${ICON.spark}Kurse empfehlen` : `${ICON.spark}Kurse prüfen`}</button>`)}
      ${autoKarte(ICON.bell, "warn", "Follow-up-Erinnerung", "bewerbungen_tracker.csv",
        `Bewerbungen ohne Rückmeldung nach ${state.followupTage} Tagen werden im Dashboard und in der Pipeline markiert. „Als beworben markieren“ setzt Datum und Wiedervorlage automatisch.`,
        `<a class="btn btn-primary" href="#pipeline">${ICON.pipe}Zur Pipeline</a>`)}
    </div>
    <p class="muted small" style="margin-top:18px">${istCliModus()
      ? `${esc(kiName())}-Workflows öffnen sich in einem neuen Terminal-Fenster (bzw. als Übergabe-Dialog auf Linux ohne GUI-Terminal).`
      : kiModus() === "handoff"
        ? "Im Übergabe-Modus erzeugt das Cockpit fertige Prompt-Dateien unter .cockpit/ zum Kopieren in Antigravity oder andere IDE-Agenten."
        : "Im lokalen Modus laufen die Abläufe im Cockpit; KI „Aus“ lässt nur die manuelle Bearbeitung offen."}
    Die zeitgesteuerten LaunchAgents sind derzeit stillgelegt (siehe <code>launchagents-archiv/</code>).</p>`;
}

function autoKarte(icon, klasse, titel, technik, text, buttons, taskName, task) {
  return `<div class="card auto">
    <div class="auto-kopf"><div class="kpi-icon ${klasse}">${icon}</div>
      <div><h2>${titel}</h2><div class="muted small">${esc(technik)}</div></div>
      ${task ? `<span class="chip ${task.status === "läuft" ? "warn" : task.status.startsWith("fehler") ? "bad" : "ok"}" style="margin-left:auto" data-task-status="${taskName}">${esc(task.status)}</span>` : ""}
    </div>
    <p>${text}</p>
    ${task ? `<details><summary class="small muted" style="cursor:pointer">Log anzeigen</summary><pre class="log" data-task-log="${taskName}">${esc(task.log || "– noch kein Log –")}</pre></details>` : ""}
    <div class="btn-reihe">${buttons}</div>
  </div>`;
}

/* ---------- Hintergrund-Aufgaben ---------- */
async function starteTask(name) {
  state.tasks[name] = { ...(state.tasks[name] || {}), status: "läuft", fortschritt: {} };
  aktualisiereTaskUI(name);
  if (name === "scout") einrichtungSuchfortschritt();
  let r;
  try {
    r = await api("/api/task", { name });
  } catch (e) {
    state.tasks[name] = { ...(state.tasks[name] || {}), status: `fehler (${e.message})` };
    aktualisiereTaskUI(name);
    if (name === "scout") {
      einrichtungSuchfortschritt();
      if (e.message.includes("Suchprofil")) {
        if (location.hash.startsWith("#einrichtung")) {
          const box = $("#einr-suchfortschritt");
          if (box) box.textContent = e.message + " Gehe zurück zu „Suchprofil“.";
        } else location.hash = "#einstellungen";
      }
    }
    toast(e.message, true);
    return;
  }
  toast(name === "scout" ? "Stellensuche gestartet – dauert ein paar Minuten" : "Skill-Radar gestartet");
  if (r) beobachteTask(name);
}

function beobachteTask(name) {
  clearInterval(state.taskPollTimers[name]);
  delete state.taskPollTimers[name];
  let fehlerZaehler = 0;
  state.taskPollTimers[name] = setInterval(async () => {
    const info = await api(`/api/task?name=${name}`).catch(() => null);
    if (!info) {
      fehlerZaehler++;
      if (fehlerZaehler >= 3) {
        clearInterval(state.taskPollTimers[name]);
        delete state.taskPollTimers[name];
        state.tasks[name] = { ...(state.tasks[name] || {}), status: "fehler (Status nicht abrufbar)" };
        aktualisiereTaskUI(name);
        toast(`${name === "scout" ? "Stellensuche" : "Skill-Radar"}: Status nicht abrufbar`, true);
      }
      return;
    }
    fehlerZaehler = 0;
    if (info.fehler && !info.status) info = { ...info, status: `fehler (${info.fehler})` };
    state.tasks[name] = info;
    if (state.status?.tasks) state.status.tasks[name] = info;
    aktualisiereTaskUI(name);
    if (name === "scout") einrichtungSuchfortschritt();
    if (info.status !== "läuft") {
      clearInterval(state.taskPollTimers[name]);
      delete state.taskPollTimers[name];
      if (info.status === "fertig") {
        toast(name === "scout" ? "Stellensuche fertig – Liste aktualisiert" : "Skill-Radar aktualisiert");
        if (name === "scout" && typeof scoringPruefungAktualisieren === "function") scoringPruefungAktualisieren();
        await ladeAlles();
        if (name === "scout") await einrichtungLaden();
        state.tasks[name] = { ...(state.tasks[name] || {}), ...info, status: "fertig" };
        await route();
      } else {
        toast(`${name === "scout" ? "Stellensuche" : "Skill-Radar"}: ${info.status}`, true);
        await ladeAlles();
        state.tasks[name] = { ...(state.tasks[name] || {}), ...info };
        aktualisiereTaskUI(name);
        if (name === "scout") einrichtungSuchfortschritt();
      }
    }
  }, 2500);
}

/* ---------- Dialog ---------- */
let _dialogRueckkehr = null;
$("#dialog").addEventListener("close", () => {
  const ziel = _dialogRueckkehr;
  _dialogRueckkehr = null;
  if (ziel?.isConnected) ziel.focus({ preventScroll: true });
});

function dialog(html, init) {
  state.dialogSeq++;
  const d = $("#dialog");
  if (!d.open) _dialogRueckkehr = document.activeElement;
  d.removeAttribute("aria-labelledby");
  d.removeAttribute("aria-label");
  d.innerHTML = html;
  const titel = $("h2, h1, h3", d);
  if (titel) {
    titel.id ||= "dialog-titel";
    d.setAttribute("aria-labelledby", titel.id);
  } else {
    d.setAttribute("aria-label", "Dialog");
  }
  $$("[data-schliessen]", d).forEach((b) => b.addEventListener("click", () => d.close()));
  init?.(d);
  if (!d.open) d.showModal();
}

/* Bestätigungsdialog als Promise-Ersatz für window.confirm() – eigenes <dialog>,
   damit er sich nicht mit einem bereits offenen Dialog überschneidet. */
function bestaetige(text, titel = "Bestätigen", okText = "OK") {
  const d = document.createElement("dialog");
  d.className = "dialog";
  d.setAttribute("aria-modal", "true");
  d.innerHTML = `<h2 id="bestaetigung-titel">${esc(titel)}</h2>
    <p class="muted" style="white-space:pre-line;margin:0 0 6px">${esc(text)}</p>
    <div class="dialog-foot"><button class="btn" value="nein">Abbrechen</button><button class="btn btn-danger" value="ja">${esc(okText)}</button></div>`;
  d.setAttribute("aria-labelledby", "bestaetigung-titel");
  document.body.append(d);
  return new Promise((resolve) => {
    d.addEventListener("click", (e) => {
      const b = e.target.closest("button");
      if (!b) return;
      d.dataset.antwort = b.value;
      d.close();
    });
    d.addEventListener("close", () => { resolve(d.dataset.antwort === "ja"); d.remove(); }, { once: true });
    d.showModal();
  });
}

/* Pfeiltasten/Home/End für Tablisten (ARIA-Tabs-Pattern). */
function tabTastatur(container, tabSelector = ".tab", aktivieren = true) {
  if (!container || container.dataset.tasten === "1") return;
  container.dataset.tasten = "1";
  container.addEventListener("keydown", (e) => {
    const tabs = $$(tabSelector, container).filter((t) => !t.disabled);
    const i = tabs.indexOf(document.activeElement);
    if (i < 0) return;
    let ziel = null;
    if (e.key === "ArrowRight" || e.key === "ArrowDown") ziel = tabs[(i + 1) % tabs.length];
    else if (e.key === "ArrowLeft" || e.key === "ArrowUp") ziel = tabs[(i - 1 + tabs.length) % tabs.length];
    else if (e.key === "Home") ziel = tabs[0];
    else if (e.key === "End") ziel = tabs[tabs.length - 1];
    if (!ziel) return;
    e.preventDefault();
    tabs.forEach((t) => t.tabIndex = t === ziel ? 0 : -1);
    ziel.focus();
    if (!aktivieren) return;
    const kennung = ziel.id || ziel.dataset.antab || ziel.dataset.cvtab || ziel.dataset.foSchritt || ziel.dataset.untTab;
    const warVerbunden = ziel.isConnected;
    ziel.click();
    // Wenn der Klick die Ansicht neu zeichnet, geht der Fokus verloren – zurückholen.
    setTimeout(() => {
      if (!warVerbunden || ziel.isConnected || document.activeElement !== document.body) return;
      $$(tabSelector).find((t) => (t.id || t.dataset.antab || t.dataset.cvtab || t.dataset.foSchritt || t.dataset.untTab) === kennung)?.focus();
    }, 0);
  });
}

/* ---------- Darstellung: Auto / Hell / Dunkel ---------- */
const THEMA_SCHLUESSEL = "jobscout-theme";
const systemDunkel = matchMedia("(prefers-color-scheme: dark)");
function setzeThema(wahl, speichern = true) {
  if (speichern) { try { localStorage.setItem(THEMA_SCHLUESSEL, wahl); } catch {} }
  document.documentElement.dataset.themeWahl = wahl;
  const dunkel = wahl === "dunkel" || (wahl === "auto" && systemDunkel.matches);
  document.documentElement.dataset.theme = dunkel ? "dark" : "light";
  $$("[data-thema]").forEach((b) => {
    const aktiv = b.dataset.thema === wahl;
    b.classList.toggle("an", aktiv);
    b.setAttribute("aria-pressed", aktiv);
  });
}
systemDunkel.addEventListener("change", () => {
  if (document.documentElement.dataset.themeWahl === "auto") setzeThema("auto", false);
});
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-thema]");
  if (b) setzeThema(b.dataset.thema);
});
setzeThema(document.documentElement.dataset.themeWahl || "auto", false);

/* Kurze In-App-Hilfe: Begriffe erklären, Details bleiben im README. */
$("#hilfe-btn")?.addEventListener("click", () => {
  dialog(`
    <div class="dialog-body">
      <h2>Hilfe</h2>
      <p class="muted" style="margin:0">Kurz erklärt, was die wichtigsten Begriffe bedeuten. Die vollständige Anleitung steht in der README.md im Projektordner.</p>
      <p style="margin:0"><b>Score und Trefferwörter</b><br>Der Score (0–100) bewertet eine Anzeige gegen dein Profil. Daneben stehen immer die Wörter, die die Bewertung tragen – kein Score ohne Begründung.</p>
      <p style="margin:0"><b>Wiedervorlage</b><br>Nach dem Bewerben zählt JobScout die eingestellte Frist in Tagen. Fällige Wiedervorlagen erscheinen als Badge in der Leiste und als Link auf dem Dashboard. Ob ein Follow-up geplant oder erledigt ist, pflegst du im Tracker nach.</p>
      <p style="margin:0"><b>Pipeline und Stempelkarte</b><br>Jede Bewerbung ist eine Zeile auf der Stempelkarte: Erstellt, Beworben, Wiedervorlage, Ergebnis. Absagen werden rot gestempelt und bleiben sichtbar stehen.</p>
      <p style="margin:0"><b>Unterlagen</b><br>Lebenslauf und Anschreiben entstehen aus profil.json und deinen bestätigten Eingaben – nichts wird erfunden. Jede Angabe wird vor dem Export geprüft.</p>
      <p style="margin:0"><b>Alles bleibt lokal</b><br>Das Cockpit läuft nur auf deinem Rechner (127.0.0.1). Profil, Tracker und Unterlagen liegen im Projektordner – keine Cloud, keine Konten.</p>
    </div>
    <div class="dialog-foot"><button class="btn" data-schliessen>Schließen</button></div>`);
});

/* ---------- Globale Klicks ---------- */
document.addEventListener("click", async (e) => {
  const el = e.target.closest("[data-merken],[data-gruende],[data-analyse],[data-task],[data-workflow],[data-oeffnen],[data-finder],[data-raus],[data-nachgefasst],[data-bearbeiten],[data-docs],[data-zur-auswahl],[data-dash-unterlagen],[data-dash-leeren]");
  if (!el) return;
  const ds = el.dataset;
  if (ds.merken !== undefined) {
    toggleAuswahl(+ds.merken);
    const gewaehlt = state.auswahl.has(+ds.merken);
    if (el.matches("input")) {
      el.closest(".job").classList.toggle("gewaehlt", gewaehlt);
      aktualisiereSprungKnoepfe();
      // Unter "Nur ausgewählte" ändert die Abwahl auch die Liste und die Trefferzahl.
      if (state.nurAuswahl) zeichneJobs(); else zeichneAuswahl();
    } else {
      el.setAttribute("aria-pressed", gewaehlt);
      el.textContent = auswahlText(gewaehlt);
      aktualisiereDashAuswahl();
    }
  } else if (ds.zurAuswahl !== undefined) {
    $("#bewerbung-starten")?.focus();
  } else if (ds.dashUnterlagen !== undefined) {
    bewerbungStarten();
  } else if (ds.dashLeeren !== undefined) {
    auswahlLeeren();
  } else if (ds.analyse !== undefined) {
    const job = state.jobs.find((x) => x.id === +ds.analyse);
    if (job) {
      await ensureScripts(["/lebenslauf.js", "/analyse.js"]);
      stelleAnalysieren(job);
    }
  } else if (ds.gruende !== undefined) {
    const id = +ds.gruende;
    const offen = !state.offen.has(id);
    if (offen) state.offen.add(id);
    else state.offen.delete(id);
    el.setAttribute("aria-expanded", offen);
    document.getElementById(el.getAttribute("aria-controls")).hidden = !offen;
  } else if (ds.task) {
    starteTask(ds.task);
  } else if (ds.workflow) {
    workflowStarten(ds.workflow);
  } else if (ds.oeffnen) {
    await sicher(() => api("/api/oeffnen", { pfad: ds.oeffnen }));
  } else if (ds.finder) {
    await sicher(() => api("/api/oeffnen", { pfad: ds.finder, finder: true }));
  } else if (ds.raus) {
    const r = state.tracker.find((x) => x.id === +ds.raus);
    if (r) {
      await trackerStatusAendern(r, "beworben", {
        aktion: "beworben",
        meldung: (eintrag) => `${r.Firma}: als beworben markiert – Follow-up am ${fmtDatum(eintrag["Follow-up am"] || inTagen(state.followupTage))}`,
      });
    }
  } else if (ds.nachgefasst) {
    const r = state.tracker.find((x) => x.id === +ds.nachgefasst);
    if (r) {
      await trackerStatusAendern(r, "follow-up", {
        aktion: "nachgefasst",
        meldung: (eintrag) => `${r.Firma}: Nachfassen am ${fmtDatum(eintrag["Follow-up am"] || isoDatum())} erfasst`,
      });
    }
  } else if (ds.bearbeiten) {
    eintragDialog(state.tracker.find((x) => x.id === +ds.bearbeiten));
  } else if (ds.docs) {
    dokumenteDialog(state.tracker.find((x) => x.id === +ds.docs));
  }
});

const sidebar = $("#sidebar");
const menue = $("#menu-btn");
const menueSchliessen = $("#menu-close");
const haupt = $(".main");

function setzeMenue(offen) {
  const aktiv = !!(offen && window.matchMedia("(max-width: 820px)").matches);
  sidebar.classList.toggle("offen", aktiv);
  menue.setAttribute("aria-expanded", aktiv);
  if (haupt) haupt.inert = aktiv;
}

menueSchliessen?.addEventListener("click", () => {
  setzeMenue(false);
  menue.focus({ preventScroll: true });
});

menue.addEventListener("click", () => {
  const offen = !sidebar.classList.contains("offen");
  setzeMenue(offen);
  if (offen) {
    void sidebar.offsetWidth;
    const ziel = $("#nav a[aria-current]") || $("#nav a");
    ziel?.focus({ preventScroll: true });
    requestAnimationFrame(() => {
      if (sidebar.classList.contains("offen") && !sidebar.contains(document.activeElement)) {
        ziel?.focus({ preventScroll: true });
      }
    });
  }
});
sidebar.addEventListener("focusout", (e) => {
  if (e.relatedTarget && !sidebar.contains(e.relatedTarget)) setzeMenue(false);
});
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape" || !sidebar.classList.contains("offen")) return;
  e.preventDefault();
  setzeMenue(false);
  menue.focus();
});
$("#nav").addEventListener("click", (e) => {
  if (e.target.closest("a")?.hash === location.hash && sidebar.classList.contains("offen")) {
    setzeMenue(false);
    $("#view-title").focus({ preventScroll: true });
  }
});
$("#skip-link").addEventListener("click", (e) => {
  e.preventDefault();
  $("#view").focus();
});
window.addEventListener("hashchange", () => {
  route(true);
});

for (const mq of ["(max-width: 640px)", "(max-width: 1150px)"]) {
  window.matchMedia(mq).addEventListener("change", () => {
    const karte = $(".karte-stempel");
    if (karte) {
      const aktivHref = document.activeElement?.closest(".karte-stempel a")?.getAttribute("href");
      karte.innerHTML = stempelkarteInhaltHtml();
      if (aktivHref) $(`.karte-stempel a[href="${aktivHref}"]`)?.focus({ preventScroll: true });
    }
    if (mq === "(max-width: 640px)" && $(".pipe-toolbar")) {
      renderPipeline({ fokus: false, sprung: false });
    }
  });
}
window.matchMedia("(max-width: 820px)").addEventListener("change", (e) => {
  if (!e.matches && sidebar.classList.contains("offen")) setzeMenue(false);
  if (state.pipelineAnsicht === null && $(".pipe-toolbar")) {
    renderPipeline({ fokus: false, sprung: false });
  }
});

(async function start() {
  await ladeAlles();
  if (!state.status && !state.jobs.length && !state.tracker.length && state.ladeFehler.length === 3) {
    $("#view").innerHTML = `<div class="card leer">Server nicht erreichbar.<br>Starte <code>python3 jobscout_app.py</code> und lade neu.</div>`;
    return;
  }
  await einrichtungLaden();
  if (EINR.stand?.anzeigen && (!location.hash || location.hash === "#dashboard")) {
    history.replaceState(null, "", "#einrichtung");
  }
  await route();
  setInterval(async () => {
    if (document.hidden || $("#dialog").open) return;
    const vorher = JSON.stringify(state.kalender);
    try {
      const tracker = await api("/api/tracker");
      if (JSON.stringify(tracker.kalender) === vorher) return;
      await ladeAlles();
      if (location.hash.startsWith("#pipeline") || location.hash.startsWith("#dashboard") || !location.hash) await route();
    } catch { /* Der nächste Abruf versucht es erneut. */ }
  }, 60000);
})();
