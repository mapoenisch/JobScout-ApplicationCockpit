/* Optionaler Einrichtungsassistent und kurze Bereichstouren. */
"use strict";

const EINR = { stand: null, e: null, profil: null, werte: {}, timer: null, entwurf: null, busy: false,
  abgleichLauf: 0, abgleichTimer: null, draftRequest: Promise.resolve(), tour: "", tourOffen: false, agenten: [], lokal: null };
const EINR_SCHRITTE = ["Willkommen", "Mein Profil", "Präferenzen", "Suchprofil", "KI", "Stellensuche"];
const EINR_QUELLEN = { arbeitsagentur: "Bundesagentur für Arbeit", arbeitnow: "Arbeitnow", adzuna: "Adzuna", himalayas: "Himalayas" };
const EINR_TOUREN = {
  stellen: ["Filtere die Treffer nach Rolle, Quelle und Score. Der Score zeigt, wie gut die Anzeige zu deinen Regeln passt.", "Öffne eine Stelle, um ihre Bewertungsgründe zu sehen.", "Wähle passende Stellen aus, um die Bewerbung vorzubereiten. Du kannst auch eigene Anzeigen hineinziehen."],
  analyse: ["Wähle eine Stelle aus, um Anforderungen mit deinem Profil abzugleichen.", "Prüfe die Ergebnisse und ergänze fehlende Fakten, bevor du Unterlagen erstellst."],
  pipeline: ["Ziehe eine Bewerbung in die passende Stufe oder öffne ihre Details.", "Trage Gesprächs- und Rückmeldetermine ein. JobScout erinnert dich an fällige Schritte."],
  lebenslauf: ["Ergänze deine tatsächlichen Stationen, Fähigkeiten und Nachweise.", "Nutze die Vorschau, um das Layout zu prüfen und den Lebenslauf als PDF auszugeben."],
  dokumente: ["Hier findest du deine Unterlagen pro Bewerbung und kannst sie öffnen.", "Prüfe alle Dokumente vor dem Export. Die Bewerbungsmappe verbindet ausgewählte Dateien."],
  interview: ["Wähle Firma und Position, um das Gespräch vorzubereiten.", "Übe mit deiner Storybank und halte belegbare Beispiele für deine Erfahrungen fest."],
  skills: ["Das Skill-Radar vergleicht Anforderungen aus Stellen mit deinen vorhandenen Fähigkeiten.", "Markiere echte Lernfortschritte und priorisiere die Lücken zu deinen Wunschrollen."],
};

async function einrichtungLaden() {
  try { EINR.stand = await api("/api/einrichtung"); einrKiStatus(); }
  catch { /* Das bisherige Cockpit bleibt erreichbar. */ }
  return EINR.stand;
}

function einrKiStatus() {
  if (state.status && EINR.stand?.ki_modus) state.status.ki = {...state.status.ki, modus:EINR.stand.ki_modus};
}

function einrListe(text) { return [...new Set(String(text || "").split(/[,\n]/).map(w => w.trim()).filter(Boolean))]; }
function einrText(liste) { return (liste || []).join(", "); }
function einrPositiv(p, gruppe) {
  return Object.entries(p.gruppen[gruppe]).map(([k, v]) => [k, v === "ausschluss" ? v : (p.handwerte[gruppe]?.[k] ?? v)])
    .filter(([, v]) => typeof v === "number" && v > 0).sort((a, b) => b[1] - a[1]).map(([k]) => k);
}
function einrFeld(name, label, wert, typ = "text", zusatz = "") {
  const autocomplete = {vorname:"given-name", nachname:"family-name", email:"email", telefon:"tel", ort:"address-level2"}[name] || "off";
  const eingabe = typ === "number" ? 'inputmode="numeric"' : typ === "email" ? 'spellcheck="false"' : "";
  return `<label class="feld">${label}<input name="${name}" type="${typ}" autocomplete="${autocomplete}" ${eingabe} value="${esc(String(wert ?? ""))}" ${zusatz}></label>`;
}
function einrTextfeld(name, label, wert) {
  return `<label class="feld voll">${label}<textarea name="${name}" autocomplete="off" rows="3" maxlength="4000">${esc(wert || "")}</textarea></label>`;
}
function einrJahresgehalt(wert) {
  const text = String(wert || "").trim();
  const m = text.match(/^(\d{1,3}(?:[. ]\d{3})+|\d+)(?:\s*(?:EUR|€))?(?:\s*\/\s*Jahr)?$/i);
  if (!m) return 0;
  const zahl = Number(m[1].replace(/[. ]/g, ""));
  return zahl <= 1000000 ? zahl : 0;
}
function einrOptionen(wert) {
  const optionen = [[0,"Egal"], [10,"Gut"], [20,"Sehr wichtig"], [-10,"Lieber nicht"], ["ausschluss","Ausschluss"]];
  if (!optionen.some(([v]) => v === wert)) optionen.push([wert, `Individuell (${wert})`]);
  return optionen.map(([v, l]) => `<option value="${esc(String(v))}" ${v === wert ? "selected" : ""}>${esc(l)}</option>`).join("");
}
function einrCheck(name, label, wert, deaktiviert = false) {
  return `<label class="check"><input type="checkbox" name="${name}" ${wert ? "checked" : ""} ${deaktiviert ? "disabled" : ""}>${esc(label)}</label>`;
}

function einrVorgaben(schritt) {
  const p = EINR.profil, e = EINR.e, pra = e?.praeferenzen;
  if (schritt === 2) return { vorname: p.persoenlich.vorname, nachname: p.persoenlich.nachname,
    email: p.kontakt.email, telefon: p.kontakt.telefon, ort: p.kontakt.ort,
    wunschrollen: p.beruf.wunschrollen, gehaltswunsch: p.beruf.gehaltswunsch, kurzprofil: p.kurzprofil };
  if (schritt === 3) {
    const modelle = Object.fromEntries(["Vor Ort", "Hybrid", "100 % Remote"].map(m => {
      const v = pra.gruppen.arbeitsmodell[m] ?? 0;
      return [m, v === "ausschluss" ? v : (pra.handwerte.arbeitsmodell?.[m] ?? v)];
    }));
    const gespeichert = EINR.stand.schritte["3"] === "erledigt";
    const rollen = einrPositiv(pra,"titel"), orte = einrPositiv(pra,"ort");
    return { titel: gespeichert || rollen.length ? rollen : p.beruf.wunschrollen,
      orte: gespeichert || orte.length ? orte : (p.kontakt.ort ? [p.kontakt.ort] : []),
      arbeitsmodell: modelle, umkreis_km: pra.umkreis_km,
      gehalt_wunsch: gespeichert ? pra.gehalt.wunsch : (pra.gehalt.wunsch || einrJahresgehalt(p.beruf.gehaltswunsch)),
      no_gos: pra.no_gos };
  }
  if (schritt === 4) {
    const rollen = pra.aktiv ? einrPositiv(pra,"titel") : p.beruf.wunschrollen;
    const orte = pra.aktiv ? einrPositiv(pra,"ort") : [];
    const uebnehmen = EINR.stand.schritte["4"] !== "erledigt" &&
      (!EINR.stand.bestandsnutzer || EINR.stand.schritte["3"] === "erledigt");
    return {suchbegriffe: uebnehmen && rollen.length ? rollen : e.profil.suchbegriffe,
      ort: uebnehmen ? (orte[0] || p.kontakt.ort || e.profil.ort) : e.profil.ort,
      umkreis_km: uebnehmen && pra.aktiv ? pra.umkreis_km : e.profil.umkreis_km,
      remote_suche: e.profil.remote_suche, quellen: e.profil.quellen};
  }
  if (schritt === 5) return { modus: e.ki.modus };
  return {};
}

async function renderEinrichtung(reqId) {
  await einrEntwurfFlush();
  if (reqId !== state.routeSeq) return;
  EINR.busy = false;
  setHeader("Einrichtung", "Dein Bewerbungs-Cockpit vorbereiten", "");
  $("#view").innerHTML = '<div class="card leer">Einrichtung wird geladen …</div>';
  try {
    const s = await api("/api/einrichtung");
    if (reqId !== state.routeSeq) return;
    EINR.stand = s;
    if (s.abgeschlossen) {
      $("#view").innerHTML = `<section class="card einr-abschluss"><h2>Einrichtung abgeschlossen</h2><p>Du kannst den Assistenten erneut aufrufen oder direkt zum Dashboard gehen.</p><div class="einr-aktionen"><a class="btn btn-primary" href="#dashboard">Zum Dashboard</a><button type="button" class="btn" id="einr-neu">Erneut einrichten</button></div></section>`;
      $("#einr-neu").onclick = einrichtungNeustart;
      return;
    }
    if (s.schritt >= 2 && s.schritt <= 6) {
      const [e, cv] = await Promise.all([api("/api/einstellungen"), api("/api/cv")]);
      if (reqId !== state.routeSeq) return;
      EINR.e = e; EINR.profil = cv.profil;
    }
    if (s.schritt === 5) {
      const [agenten, lokal] = await Promise.all([api("/api/agent/status"), api("/api/ki/status").catch(() => null)]);
      if (reqId !== state.routeSeq) return;
      EINR.agenten = agenten.agenten; EINR.lokal = lokal;
    }
    EINR.werte = {...einrVorgaben(s.schritt), ...(s.entwuerfe[String(s.schritt)] || {})};
    einrZeichne();
  } catch (e) {
    if (reqId !== state.routeSeq) return;
    $("#view").innerHTML = `<div class="card leer">${esc(e.message)}<p><button class="btn" id="einr-wiederholen">Erneut laden</button></p></div>`;
    $("#einr-wiederholen").onclick = () => route();
  }
}

function einrSchrittHtml(n, w) {
  if (n === 1) return `<h2>Deinen nächsten Job finden</h2><p>JobScout hilft dir, Stellen nach deinen Wünschen zu bewerten, Unterlagen vorzubereiten und Bewerbungen im Blick zu behalten.</p><p>Deine Profildaten und Unterlagen bleiben auf diesem Rechner. Falls du später einen externen KI-Dienst auswählst, können die dafür benötigten Angaben an diesen Dienst übermittelt werden.</p><div class="einr-notiz"><b>Dein Ziel</b><span>Deine ersten passenden Stellen mit nachvollziehbarer Bewertung sehen.</span></div>`;
  if (n === 2) return `<h2>Mein Profil</h2><p>Ergänze deine Angaben oder lege einen Lebenslauf für den späteren Import bereit. Die automatische Übernahme benötigt eine KI, die du erst in Schritt 5 auswählst.</p>
    <label class="dropzone" id="einr-drop"><span aria-hidden="true">${ICON.doc}</span><span><b>Lebenslauf hierher ziehen</b> oder Datei auswählen<br><span class="small">PDF, Word, Text oder Bild · max. 15&nbsp;MB</span></span><input type="file" id="einr-datei" name="lebenslauf" class="dropzone-input" accept=".pdf,.docx,.doc,.md,.txt,.png,.jpg,.jpeg"></label>
    ${EINR.stand.upload ? `<div class="einr-datei"><span>${esc(EINR.stand.upload)} · lokal bereit</span><button type="button" class="btn btn-sm" id="einr-datei-weg">Entfernen</button></div>` : ""}
    <div class="form-grid">${einrFeld("vorname","Vorname",w.vorname)}${einrFeld("nachname","Nachname",w.nachname)}${einrFeld("email","E-Mail",w.email,"email")}${einrFeld("telefon","Telefon",w.telefon,"tel")}${einrFeld("ort","Wohnort",w.ort)}${einrFeld("gehaltswunsch","Gehaltswunsch (EUR brutto/Jahr)",w.gehaltswunsch)}${einrTextfeld("wunschrollen","Wunschrollen (durch Kommas getrennt)",einrText(w.wunschrollen))}${einrTextfeld("kurzprofil","Kurzprofil",w.kurzprofil)}</div>`;
  if (n === 3) return `<h2>Was soll zu dir passen?</h2><p>Diese Angaben bestimmen die persönliche Bewertung. Weitere Wünsche und Feinwerte findest du später in der Scoring-Engine.</p><div class="form-grid">
    ${einrTextfeld("titel","Wunschrollen (durch Kommas getrennt)",einrText(w.titel))}${einrTextfeld("orte","Wunschorte (durch Kommas getrennt)",einrText(w.orte))}
    ${einrFeld("umkreis_km","Umkreis (km)",w.umkreis_km,"number",'min="0" max="500" required')}${einrFeld("gehalt_wunsch","Wunschgehalt (EUR brutto/Jahr)",w.gehalt_wunsch || "","number",'min="0" max="1000000"')}
    ${["Vor Ort","Hybrid","100 % Remote"].map((m,i)=>`<label class="feld">${m}<select name="modell${i}">${einrOptionen(w.arbeitsmodell?.[m] ?? 0)}</select></label>`).join("")}${einrTextfeld("no_gos","No-Gos (durch Kommas getrennt)",einrText(w.no_gos))}</div>`;
  if (n === 4) return `<h2>Wo und wonach suchen?</h2><p>Prüfe Rollen und Suchort. Für eine Suche ohne festen Ort aktiviere die bundesweite Remote-Suche. Passe die Suchbegriffe und Quellen an.</p><div class="form-grid">
    ${einrTextfeld("suchbegriffe","Suchbegriffe (durch Kommas getrennt)",einrText(w.suchbegriffe))}${einrFeld("ort","Suchort",w.ort)}${einrFeld("umkreis_km","Umkreis (km)",w.umkreis_km,"number",'min="0" max="500" required')}
    <div class="voll">${einrCheck("remote_suche","Bundesweit nach Remote-Stellen suchen",w.remote_suche)}</div><fieldset class="einr-quellen voll"><legend>Quellen</legend>${Object.entries(EINR_QUELLEN).map(([k,v])=>einrCheck(`quelle_${k}`,v,w.quellen?.[k])).join("")}</fieldset></div><div id="einr-abgleich" aria-live="polite"></div>`;
  if (n === 5) return `<h2>KI nach Bedarf wählen</h2><p>Stellensuche, Scoring, Pipeline und manuelle Unterlagen funktionieren ohne KI. Automatisches Auslesen, Analyse und Textentwürfe nutzen das ausgewählte Werkzeug.</p><fieldset class="einr-ki"><legend>Verfügbare Modi</legend>${EINR.agenten.map(a=>{
      const bereit = a.id === "lokal" ? !!EINR.lokal?.modell_vorhanden && !!EINR.lokal?.dienst_erreichbar : a.installiert;
      const hinweis = a.id === "lokal" ? (EINR.lokal?.ollama_installiert ? (bereit ? "Ollama und Modell bereit · lokal" : "Ollama installiert · Modell oder Dienst fehlt") : "Ollama nicht installiert") : a.id === "aus" ? "Manuelle Erfassung" : a.id === "handoff" ? "Prompts zur manuellen Übergabe" : a.installiert ? "Installiert · Anbieter kann Daten erhalten" : "Nicht installiert";
      return `<label class="einr-ki-option"><input type="radio" name="modus" value="${esc(a.id)}" ${w.modus === a.id ? "checked" : ""} ${bereit || a.id === "handoff" || a.id === "aus" ? "" : "disabled"}><span><b>${esc(a.name)}</b><small>${esc(hinweis)}</small></span></label>`;
    }).join("")}</fieldset><p class="small muted">Ein Werkzeug lässt sich später unter <a href="#einstellungen?tab=ki" data-einr-pause-link>KI-Einstellungen</a> einrichten.</p>
    ${EINR.stand.upload ? `<div class="einr-notiz"><b>${esc(EINR.stand.upload)}</b><span>Die Datei ist lokal bereit. Wenn du sie auslesen lässt, verarbeitet das gewählte Werkzeug ihren Inhalt. Anschließend prüfst du die gefundenen Angaben vor der Übernahme.</span><button type="button" class="btn" id="einr-cv-import">Mit gewählter KI auslesen</button><button type="button" class="btn btn-sm" id="einr-datei-weg">Datei entfernen</button></div>` : ""}`;
  const profil = EINR.e.profil;
  if (!profil.suchbegriffe.length || (!profil.ort && !profil.remote_suche) || !Object.values(profil.quellen).some(Boolean)) {
    return `<h2>Deine erste Stellensuche</h2><p>Gehe mit „Zurück“ zum Suchprofil. Wähle eine Rolle, mindestens eine Quelle und einen Ort oder die bundesweite Remote-Suche.</p><p>Mit „Suche später“ kannst du direkt eigene Anzeigen aufnehmen und Bewerbungen verwalten.</p>`;
  }
  return `<h2>Deine erste Stellensuche</h2><p>Suche nach ${esc(profil.suchbegriffe.join(", "))} · ${esc(profil.ort || "bundesweit")}${profil.ort && profil.remote_suche ? " und bundesweit remote" : ""}.</p><div id="einr-suchfortschritt" aria-live="polite"></div><button type="button" class="btn btn-primary" data-task="scout"><span aria-hidden="true">${ICON.refresh}</span>Suche starten</button><div id="einr-erste-treffer"></div>`;
}

function einrSammle() {
  const form = $("#einr-form");
  if (!form) return EINR.werte;
  const f = new FormData(form), n = EINR.stand.schritt;
  const text = k => String(f.get(k) || "");
  if (n === 2) return {...Object.fromEntries(["vorname","nachname","email","telefon","ort","gehaltswunsch","kurzprofil"].map(k=>[k,text(k)])), wunschrollen:einrListe(text("wunschrollen"))};
  if (n === 3) return {titel:einrListe(text("titel")), orte:einrListe(text("orte")), no_gos:einrListe(text("no_gos")), umkreis_km:Number(text("umkreis_km")), gehalt_wunsch:Number(text("gehalt_wunsch")), arbeitsmodell:Object.fromEntries(["Vor Ort","Hybrid","100 % Remote"].map((m,i)=>{const v=text(`modell${i}`); return [m,v === "ausschluss" ? v : Number(v)];}))};
  if (n === 4) return {suchbegriffe:einrListe(text("suchbegriffe")), ort:text("ort"), umkreis_km:Number(text("umkreis_km")), remote_suche:!!f.get("remote_suche"), quellen:Object.fromEntries(Object.keys(EINR_QUELLEN).map(k=>[k,!!f.get(`quelle_${k}`)]))};
  if (n === 5) return {modus:text("modus") || "aus"};
  return {};
}

function einrZeichne() {
  const s = EINR.stand, n = s.schritt;
  $("#view").innerHTML = `<div class="einr-layout"><aside class="einr-schritte" aria-label="Einrichtungsschritte"><div class="einr-schrittstand">Schritt ${n} von 6</div><ol>${EINR_SCHRITTE.map((l,i)=>`<li ${i+1===n?'aria-current="step"':""} class="${s.schritte[String(i+1)] ? "bearbeitet" : ""}"><span class="einr-nummer">${i+1}</span><span>${esc(l)}${s.schritte[String(i+1)] === "uebersprungen" ? '<small>Übersprungen</small>' : s.schritte[String(i+1)] === "erledigt" ? '<small>Erledigt</small>' : ""}</span></li>`).join("")}</ol></aside>
    <section class="card einr-inhalt"><form id="einr-form" autocomplete="off">${einrSchrittHtml(n,EINR.werte)}<p id="einr-fehler" class="einr-fehler" role="alert" tabindex="-1" hidden></p><p id="einr-wartet" class="small muted" role="status" hidden>Bitte warten …</p>
      <div class="einr-aktionen">${n>1?'<button type="button" class="btn" data-einr-aktion="zurueck">Zurück</button>':""}<button type="button" class="btn" data-einr-aktion="pausieren">Später fortsetzen</button><span class="spacer"></span><button type="button" class="btn" data-einr-aktion="ueberspringen">${n===5?"Später entscheiden":n===6?"Suche später":"Überspringen"}</button><button type="submit" class="btn btn-primary" ${n===6&&!s.erster_suchlauf?"hidden":""}>${n===6?"Einrichtung abschließen":n===1?"Los geht’s":"Speichern & weiter"}</button></div></form></section></div>`;
  const form = $("#einr-form");
  form.onsubmit = e => { e.preventDefault(); einrAktion("weiter"); };
  $$("[data-einr-aktion]", form).forEach(b=>b.onclick=()=>einrAktion(b.dataset.einrAktion));
  form.addEventListener("input", () => {
    planeEinrEntwurf();
    if (n === 4) planeEinrAbgleich();
    if (n === 5) einrImportKnopf();
  });
  $$("[data-einr-pause-link]", form).forEach(a=>a.onclick=async e=>{e.preventDefault();await einrAktion("pausieren",a.hash);});
  if (n===2) {
    const drop=$("#einr-drop");
    $("#einr-datei").onchange=e=>einrDatei(e.target.files[0]);
    drop.ondragover=e=>{e.preventDefault();drop.classList.add("aktiv");};
    drop.ondragleave=()=>drop.classList.remove("aktiv");
    drop.ondrop=e=>{e.preventDefault();drop.classList.remove("aktiv");einrDatei(e.dataTransfer.files[0]);};
  }
  if ($("#einr-datei-weg")) $("#einr-datei-weg").onclick=()=>einrDateiEntfernen();
  if (n===4) einrSuchabgleich();
  if (n===5) { einrImportKnopf(); if($("#einr-cv-import")) $("#einr-cv-import").onclick=einrCvImport; }
  if (n===6) einrichtungSuchfortschritt();
}

function einrFehler(meldung) {
  const feld = $("#einr-fehler");
  if (feld) { feld.hidden = false; feld.textContent = meldung; feld.focus(); }
}
function einrBusy(aktiv) {
  EINR.busy = aktiv;
  const form = $("#einr-form"), wartet = $("#einr-wartet");
  if (form) form.setAttribute("aria-busy", String(aktiv));
  if (wartet) wartet.hidden = !aktiv;
  $$("#einr-form button").forEach(b => { b.disabled = aktiv; });
  if (!aktiv) einrImportKnopf();
}
function planeEinrEntwurf() {
  EINR.werte = einrSammle();
  // Die Daten gehören zu diesem Schritt, auch wenn der Router das Formular
  // vor Ablauf des Debounce-Timers bereits ausgetauscht hat.
  EINR.entwurf = {aktion:"entwurf", schritt:EINR.stand.schritt, werte:EINR.werte};
  clearTimeout(EINR.timer);
  EINR.timer = setTimeout(einrEntwurfFlush, 350);
}
function einrEntwurfVerwerfen() {
  clearTimeout(EINR.timer);
  EINR.entwurf = null;
}
function einrEntwurfFlush() {
  clearTimeout(EINR.timer);
  const entwurf = EINR.entwurf;
  EINR.entwurf = null;
  if (entwurf) {
    EINR.draftRequest = EINR.draftRequest.then(() => api("/api/einrichtung", entwurf))
      .catch(e => toast(`Einrichtungsentwurf konnte nicht gespeichert werden – ${e.message}`, true));
  }
  return EINR.draftRequest;
}
async function einrAktion(aktion, ziel="#dashboard") {
  if(EINR.busy) return;
  einrEntwurfVerwerfen();
  const schritt=EINR.stand.schritt, werte=einrSammle(), routeId=state.routeSeq;
  einrBusy(true);
  try {
    await EINR.draftRequest;
    const stand = await api("/api/einrichtung", {aktion,schritt,werte});
    if (routeId !== state.routeSeq) return;
    EINR.stand = stand;
    einrKiStatus();
    if (aktion === "weiter" || aktion === "ueberspringen") {
      if (typeof EINST === "object" && !istUngespeichert()) {
        EINST.daten = null; EINST.vorschau = null; EINST.suchabgleich = null; scoringPruefungAktualisieren();
      }
      if (schritt === 2 && typeof CV === "object") CV.profil = null;
    }
    if(aktion==="pausieren" || EINR.stand.abgeschlossen) { location.hash=ziel; return; }
    if(schritt===5) await ladeAlles();
    await route();
  } catch(e) {
    if (routeId === state.routeSeq) { einrFehler(e.message); einrBusy(false); }
  }
}

async function einrDatei(datei) {
  if (!datei || EINR.busy) return;
  if (datei.size > 15 * 1024 * 1024) { einrFehler("Die Datei darf höchstens 15 MB groß sein."); return; }
  const routeId = state.routeSeq, werte = einrSammle();
  EINR.werte = werte;
  einrEntwurfVerwerfen();
  einrBusy(true);
  try {
    await EINR.draftRequest;
    await api("/api/einrichtung", {aktion:"entwurf",schritt:2,werte});
    const b64 = await new Promise((ok,err) => {
      const reader = new FileReader();
      reader.onload = () => ok(String(reader.result).split(",")[1]);
      reader.onerror = () => err(new Error("Datei konnte nicht gelesen werden"));
      reader.readAsDataURL(datei);
    });
    const stand = await api("/api/einrichtung", {aktion:"cv_upload",schritt:2,name:datei.name,b64});
    if (routeId !== state.routeSeq) {
      toast("Lebenslauf lokal für die Einrichtung bereitgelegt");
      return;
    }
    EINR.stand = stand;
    einrZeichne();
  } catch (e) {
    if (routeId === state.routeSeq) einrFehler(e.message);
    else toast(e.message, true);
  } finally {
    if (routeId === state.routeSeq) einrBusy(false);
  }
}
async function einrDateiEntfernen() {
  if (EINR.busy) return;
  const routeId = state.routeSeq, schritt = EINR.stand.schritt;
  EINR.werte = einrSammle();
  einrBusy(true);
  try {
    await einrEntwurfFlush();
    const stand = await api("/api/einrichtung", {aktion:"cv_entfernen",schritt});
    if (routeId !== state.routeSeq) return;
    EINR.stand = stand;
    einrZeichne();
  } catch (e) {
    if (routeId === state.routeSeq) einrFehler(e.message);
    else toast(e.message, true);
  } finally {
    if (routeId === state.routeSeq) einrBusy(false);
  }
}
function einrImportKnopf() {
  const b=$("#einr-cv-import"); if(!b)return;
  b.disabled=EINR.busy || ["aus","handoff"].includes(einrSammle().modus);
}
async function einrCvImport() {
  if(EINR.busy)return;
  const modus=einrSammle().modus, routeId=state.routeSeq; einrEntwurfVerwerfen(); einrBusy(true);
  $("#einr-cv-import").textContent="Lebenslauf wird ausgelesen …";
  try {
    await EINR.draftRequest;
    const r=await api("/api/einrichtung",{aktion:"cv_auslesen",schritt:5,modus});
    if(routeId!==state.routeSeq)return;
    await ensureScripts(["/lebenslauf.js"]); if(!(await ladeCv(true))) throw new Error("Profil konnte nicht geladen werden");
    if(state.status) state.status.ki={...state.status.ki,modus};
    if(routeId!==state.routeSeq)return;
    importErgebnis(r, async ()=>{EINR.stand=await api("/api/einrichtung",{aktion:"cv_entfernen",schritt:5});});
  } catch(e){if(routeId===state.routeSeq)einrFehler(e.message);} finally {if(routeId===state.routeSeq){einrBusy(false);const b=$("#einr-cv-import");if(b)b.textContent="Mit gewählter KI auslesen";}}
}

function planeEinrAbgleich(){clearTimeout(EINR.abgleichTimer);EINR.abgleichLauf++;EINR.abgleichTimer=setTimeout(einrSuchabgleich,220);}
async function einrSuchabgleich() {
  const lauf=++EINR.abgleichLauf, box=$("#einr-abgleich"); if(!box)return;
  const werte=einrSammle();
  try {
    const r=await api("/api/einstellungen/suchprofil_abgleich",{profil:{...EINR.e.profil,...werte},score_regeln:EINR.e.score_regeln,praeferenzen:EINR.e.praeferenzen});
    if(lauf!==EINR.abgleichLauf || !box.isConnected)return;
    const remote=$('[name="remote_suche"]',$("#einr-form"));
    if(r.vorschlaege.remote_ausgeschlossen){remote.checked=false;remote.disabled=true;}
    const konflikte=r.konflikte.filter(k=>k.typ==="suchbegriff");
    box.innerHTML=`${r.vorschlaege.remote_ausgeschlossen?'<p class="muted small">Remote ist ausgeschlossen. Die bundesweite Suche und Himalayas werden ausgesetzt.</p>':""}${konflikte.length?`<div class="einr-notiz"><b>Konflikte mit dem Scoring</b>${konflikte.map((k,i)=>`<div class="einr-konflikt"><span>${esc(k.suchbegriff)} · ${esc(k.begriff)} (${k.wert==="ausschluss"?"Ausschluss":"Abwertung"})</span><button class="btn btn-sm" type="button" data-einr-konflikt="${i}">Nicht suchen</button></div>`).join("")}<a href="#einstellungen?tab=scoring" id="einr-regeln-link">Regeln in der Scoring-Engine ändern</a></div>`:'<p class="small muted">Keine Konflikte mit den aktiven Regeln gefunden.</p>'}${r.vorschlaege.zusammengefasst.length<werte.suchbegriffe.length?'<p class="small muted">Ähnliche Suchbegriffe werden im Suchlauf automatisch zusammengefasst.</p>':""}`;
    $$("[data-einr-konflikt]",box).forEach(b=>b.onclick=()=>{const k=konflikte[Number(b.dataset.einrKonflikt)];$('[name="suchbegriffe"]',$("#einr-form")).value=einrText(einrSammle().suchbegriffe.filter(w=>w!==k.suchbegriff));planeEinrEntwurf();einrSuchabgleich();});
    if($("#einr-regeln-link")) $("#einr-regeln-link").onclick=async e=>{e.preventDefault();await einrAktion("pausieren",e.currentTarget.hash);};
  }catch(e){if(box.isConnected&&lauf===EINR.abgleichLauf)box.textContent=e.message;}
}

function einrichtungSuchfortschritt() {
  const box=$("#einr-suchfortschritt");if(!box)return;
  const info=state.tasks.scout || {}, progress=info.fortschritt || {}, infos=Object.entries(progress);
  box.innerHTML=`${infos.length?`<div class="einr-progress">${infos.map(([q,v])=>`<div><span>${esc(EINR_QUELLEN[q] || q)}</span><progress max="${Math.max(1,v.gesamt)}" value="${v.fertig}" aria-label="${esc(EINR_QUELLEN[q] || q)}"></progress><span class="small">${v.fehler?"Nicht alle Abfragen erreichbar":`${v.fertig} / ${v.gesamt}`}</span></div>`).join("")}</div>`:""}${info.status?.startsWith("fehler")?'<p class="einr-fehler">Die Suche konnte nicht abgeschlossen werden. Prüfe deine Internetverbindung und versuche es erneut. Deine Angaben bleiben gespeichert.</p>':""}`;
  const treffer=$("#einr-erste-treffer");if(!treffer)return;
  if(info.status==="läuft") {treffer.innerHTML="";return;}
  const jobs=[...state.jobs].sort((a,b)=>b.score-a.score).slice(0,5);
  if(EINR.stand.erster_suchlauf || info.status==="fertig") {
    treffer.innerHTML=`<h3>${jobs.length === 1 ? "Dein erster Treffer" : jobs.length ? `Deine ersten ${jobs.length} Treffer` : "Keine passenden Stellen gefunden"}</h3>${jobs.length?`<div class="liste">${jobs.map(j=>`<div class="zeile"><div class="score ${scoreKlasse(j.score)}">${j.score}</div><div class="zeile-main"><div class="zeile-titel">${esc(j.titel)}</div><div class="zeile-meta">${esc(j.firma)} · ${esc(j.ort)}</div><p class="small muted">${esc(j.gruende.slice(0,3).join(" · ") || "Bewertet mit deinen aktiven Regeln")}</p></div></div>`).join("")}</div>`:`<p class="muted">${infos.some(([,v])=>v.fehler)?"Die Quellen waren teilweise nicht erreichbar. Prüfe die Internetverbindung und starte die Suche erneut.":"Es wurden keine passenden Stellen gefunden. Passe dein Suchprofil an oder versuche es erneut."}</p>`}`;
    const b=$('#einr-form button[type="submit"]');if(b)b.hidden=false;
  }
}

async function einrichtungNeustart() {
  if (typeof EINST === "object" && istUngespeichert()) {
    if (!await bestaetige("Du hast ungespeicherte Einstellungen. Möchtest du sie verwerfen und den Assistenten erneut starten?", "Einrichtung starten")) return;
    EINST.daten = null;
    EINST.vorschau = null;
    EINST.suchabgleich = null;
    scoringPruefungAktualisieren();
  }
  try {
    EINR.stand = await api("/api/einrichtung", {aktion:"neustart"});
    if (location.hash === "#einrichtung") await route();
    else location.hash = "#einrichtung";
  } catch (e) { toast(e.message, true); }
}
async function einrichtungFortsetzen(){try{EINR.stand=await api("/api/einrichtung",{aktion:"fortsetzen"});location.hash="#einrichtung";}catch(e){toast(e.message,true);}}

function einrichtungDashboard() {
  const s = EINR.stand;
  if (!s || s.bestandsnutzer || state.jobs.length) return false;
  const suchfehler = Object.values(state.tasks.scout?.fortschritt || {}).some(q => q.fehler)
    || state.tasks.scout?.status?.startsWith("fehler");
  const schonGesucht = s.abgeschlossen && s.erster_suchlauf;
  const naechster = !s.abgeschlossen ? EINR_SCHRITTE[s.schritt - 1]
    : schonGesucht ? (suchfehler ? "Suche erneut starten" : "Suchprofil anpassen") : "Starte deine erste Stellensuche.";
  setHeader("Dashboard", "Deine Stellensuche vorbereiten");
  $("#view").innerHTML = `<section class="card einr-startseite">
    <h2>${schonGesucht ? "Noch keine passenden Stellen" : "Dein Bewerbungsstart"}</h2>
    <p>${schonGesucht ? (suchfehler ? "Einige Quellen waren nicht erreichbar. Deine Angaben bleiben gespeichert." : "Passe deine Suchbegriffe und Quellen an, um weitere Stellen zu finden.")
      : "Richte JobScout ein, um anschließend passende Stellen zu finden und deine Bewerbungen vorzubereiten."}</p>
    ${!schonGesucht ? `<div class="einr-meter"><progress max="5" value="${s.vorbereitung}" aria-label="Einrichtungsstand"></progress><b>${s.vorbereitung} von 5 erledigt</b></div>` : ""}
    <div class="einr-notiz"><b>Nächster Schritt</b><span>${esc(naechster)}</span></div>
    ${!s.abgeschlossen ? '<button type="button" class="btn btn-primary" id="einr-fortsetzen">Einrichtung fortsetzen</button>'
      : schonGesucht && !suchfehler ? '<a href="#einstellungen?tab=suchprofil" class="btn btn-primary">Suchprofil öffnen</a>'
      : `<button type="button" class="btn btn-primary" data-task="scout">${schonGesucht ? "Suche erneut starten" : "Erste Suche starten"}</button>`}
    </section>`;
  if ($("#einr-fortsetzen")) $("#einr-fortsetzen").onclick = einrichtungFortsetzen;
  return true;
}
function einrichtungMeilensteinHtml(){
  if(!EINR.stand || EINR.stand.bestandsnutzer || !state.jobs.length)return "";
  const basis = new Set(EINR.stand.tracker_basis || []);
  const neueBewerbungen = state.tracker.filter(r => !basis.has([r.Firma, r.Position, r["Erstellt am"]].join("\n")));
  const bewerbung = neueBewerbungen.length > 0;
  const abgeschickt = neueBewerbungen.some(r => r["Beworben am"]);
  if(abgeschickt)return `<section class="card einr-meilenstein"><b>Erste Bewerbung abgeschickt</b><a href="#pipeline">Pipeline öffnen →</a></section>`;
  if(bewerbung)return `<section class="card einr-meilenstein"><b>Erste Bewerbung vorbereitet</b><a href="#pipeline">Bewerbung weiterführen →</a></section>`;
  return `<section class="card einr-meilenstein"><b>Erste Stellen gefunden</b><a href="#stellen">Erste Bewerbung vorbereiten →</a></section>`;
}

function einrichtungHilfeButton() {
  const view=$(".topbar").dataset.view;
  if(!EINR_TOUREN[view])return;
  const btn=document.createElement("button");btn.id="bereich-hilfe";btn.type="button";btn.className="btn btn-sm";
  btn.setAttribute("aria-label","Bereichshinweise anzeigen");btn.textContent="?";
  btn.onclick=()=>einrichtungTour(view,true);$("#topbar-actions").append(btn);
}
async function einrichtungTour(view, manuell=false) {
  const panel=$("#bereich-tour"), button=$("#bereich-hilfe"); if(!panel)return;
  if(EINR.tour!==view){EINR.tour=view;EINR.tourOffen=false;panel.hidden=true;}
  if(!EINR_TOUREN[view] || !EINR.stand || !button)return;
  if(!manuell && (EINR.tourOffen || !EINR.stand.touren_aktiv || EINR.stand.touren_gesehen.includes(view)))return;
  EINR.tourOffen=true;
  panel.hidden=false;panel.innerHTML=`<div class="einr-tour-kopf"><h2>So nutzt du diesen Bereich</h2><button class="icon-btn" type="button" id="einr-tour-schliessen" aria-label="Hinweise schließen"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button></div><ul>${EINR_TOUREN[view].map(t=>`<li>${esc(t)}</li>`).join("")}</ul><button class="btn btn-sm" data-einr-tour-aus type="button">Automatische Hinweise ausschalten</button>`;
  $("#einr-tour-schliessen").onclick=()=>{panel.hidden=true;EINR.tourOffen=false;button.focus();};
  $("[data-einr-tour-aus]",panel).onclick=async()=>{try{EINR.stand=await api("/api/einrichtung",{aktion:"touren_aktiv",aktiv:false});panel.hidden=true;EINR.tourOffen=false;button.focus();}catch(e){toast(e.message,true);}};
  if(!EINR.stand.touren_gesehen.includes(view)){
    EINR.stand.touren_gesehen.push(view);
    try{EINR.stand=await api("/api/einrichtung",{aktion:"tour_gesehen",tour:view});}catch{ /* Hinweis wurde lokal angezeigt. */ }
  }
}

window.addEventListener("pagehide", () => {
  if (EINR.busy || !$("#einr-form") || !EINR.stand || EINR.stand.abgeschlossen) return;
  clearTimeout(EINR.timer);
  const daten = {aktion:"entwurf", schritt:EINR.stand.schritt, werte:einrSammle()};
  const body = JSON.stringify(daten);
  if (body.length > 40_000) return;
  fetch("/api/einrichtung", {method:"POST", headers:{"Content-Type":"application/json", "X-JobScout":"1"}, body, keepalive:true}).catch(() => {});
});
