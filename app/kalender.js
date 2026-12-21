/* Kalender – lokale Termine und fällige Entscheidungen */
"use strict";
let kalenderMonat = new Date(new Date().getFullYear(), new Date().getMonth(), 1);
let kalenderAnzeige = window.matchMedia("(max-width: 640px)").matches ? "agenda" : "monat";
const kalenderDaten = () => state.kalender || { termine: [], regeln: {}, vorschlaege: [], meldungen: [], arten: [] };
const kalenderGeplant = () => kalenderDaten().termine.filter(t => t.zustand === "geplant");
function kalenderGefiltert() {
  const filter = state.pipelineFilter;
  if (filter === "alle") return kalenderDaten().termine;
  const ids = new Set(state.tracker.filter(r=>filter === "faellig" ? r.faellig : r.Status === filter).map(r=>r.id));
  return kalenderDaten().termine.filter(t=>ids.has(t.tracker_id));
}
const kalenderZeit = t => t.uhrzeit ? `${t.uhrzeit} Uhr` : "Ganztägig";

function kalenderTerminButton(t) {
  const zaehler = t.art === "Wiedervorlage";
  return `<button type="button" class="kalender-termin ${t.zustand === "abgesagt" ? "abgesagt" : ""}" ${zaehler ? `data-kalender-tracker="${t.tracker_id}"` : `data-kalender-termin="${esc(t.id)}"`}>
    <span class="small muted">${esc(kalenderZeit(t))} · ${esc(t.art)}${t.zustand !== "geplant" ? ` · ${esc(t.zustand)}` : ""}</span><b>${esc(t.Firma)}</b></button>`;
}
function kalenderHinweiseHtml() {
  const k = kalenderDaten();
  const texte = { einladung: "Einladung übernehmen?", beginn: "Interview beginnt heute", ende: "Hat das Gespräch stattgefunden?", wiedervorlage: "Hast du nachgefasst?" };
  const ueberfaellig = kalenderGeplant().filter(t=>t.art === "Rückmeldung zugesagt" && t.datum < isoDatum());
  return `${ueberfaellig.map(t=>`<div class="hinweis">${ICON.bell}<div><b>${esc(t.Firma)}</b> · zugesagte Rückmeldung überfällig. Nachfassen?</div><button class="btn btn-sm" data-kalender-termin="${esc(t.id)}">Termin öffnen</button></div>`).join("")}
  ${k.meldungen.map(m => `<div class="hinweis">${ICON.bell}<div>${esc(m.Firma)} · automatisch auf <b>${esc(pipelineStatusLabel(m.neu))}</b> gesetzt.</div><button class="btn btn-sm" data-kalender-aktion="rueckgaengig" data-termin-id="${esc(m.id)}">Rückgängig</button><button class="btn btn-sm" data-kalender-aktion="gelesen" data-termin-id="${esc(m.id)}">Gelesen</button></div>`).join("")}
  ${k.vorschlaege.map(v => `<div class="hinweis">${ICON.bell}<div><b>${esc(v.Firma)}</b> · ${esc(texte[v.phase])}</div><button class="btn btn-sm btn-primary" data-kalender-aktion="bestaetigen" data-termin-id="${esc(v.termin_id)}" data-phase="${esc(v.phase)}">Ja</button>${v.phase === "ende" ? `<button class="btn btn-sm" data-kalender-termin="${esc(v.termin_id)}">Verschoben</button><button class="btn btn-sm" data-kalender-aktion="absagen" data-termin-id="${esc(v.termin_id)}">Abgesagt</button>` : ""}</div>`).join("")}`;
}
function kalenderHtml() {
  const jahr = kalenderMonat.getFullYear(), monat = kalenderMonat.getMonth();
  const erster = isoDatum(kalenderMonat), letzter = isoDatum(new Date(jahr, monat + 1, 0));
  const alleTermine = kalenderGefiltert();
  const termine = alleTermine.filter(t => t.datum >= erster && t.datum <= letzter);
  const offset = (kalenderMonat.getDay() + 6) % 7;
  const anzahl = Math.ceil((offset + new Date(jahr, monat + 1, 0).getDate()) / 7) * 7;
  const tage = Array.from({length: anzahl}, (_, i) => new Date(jahr, monat, i - offset + 1));
  return `<section class="card kalender-card"><div class="kalender-toolbar">
    <div class="kalender-navigation"><button class="btn btn-sm" data-kalender-monat="-1" aria-label="Vorheriger Monat">‹</button><h2>${esc(kalenderMonat.toLocaleDateString("de-DE", {month:"long", year:"numeric"}))}</h2><button class="btn btn-sm" data-kalender-monat="1" aria-label="Nächster Monat">›</button><button class="btn btn-sm" data-kalender-monat="0">Heute</button></div>
    <div class="segment"><button data-kalender-ansicht="monat" aria-pressed="${kalenderAnzeige === "monat"}" class="${kalenderAnzeige === "monat" ? "an" : ""}">Monat</button><button data-kalender-ansicht="agenda" aria-pressed="${kalenderAnzeige === "agenda"}" class="${kalenderAnzeige === "agenda" ? "an" : ""}">Agenda</button></div>
    <div class="kalender-navigation"><button class="btn btn-primary" data-kalender-neu>${ICON.plus}Termin</button><a class="btn" href="/api/kalender.ics" download>ICS exportieren</a><button class="btn" data-kalender-regeln>Regeln</button></div></div>
    ${kalenderAnzeige === "monat" ? `<div class="kalender-raster">${["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"].map(t=>`<div class="kalender-wochentag muted">${t}</div>`).join("")}${tage.map(d => {
      const tag = isoDatum(d);
      return `<div class="kalender-tag ${d.getMonth() !== monat ? "fremd" : ""} ${tag === isoDatum() ? "heute" : ""}"><button class="kalender-tagnummer" data-kalender-neu="${tag}" aria-label="Termin am ${esc(d.toLocaleDateString("de-DE"))} hinzufügen">${d.getDate()}</button>${alleTermine.filter(t => t.datum === tag).map(kalenderTerminButton).join("")}</div>`;
    }).join("")}</div>` : `<div class="kalender-agenda">${termine.length ? [...new Set(termine.map(t=>t.datum))].map(d => `<div class="kalender-agenda-tag"><b>${fmtDatum(d)}</b><div>${termine.filter(t=>t.datum===d).map(kalenderTerminButton).join("")}</div></div>`).join("") : '<p class="leer">In diesem Monat sind keine Termine eingetragen.</p>'}</div>`}
    </section>`;
}
function kalenderDashboardHtml() {
  const grenze = new Date(); grenze.setDate(grenze.getDate() + 6);
  const termine = kalenderGeplant().filter(t=>t.datum >= isoDatum() && t.datum <= isoDatum(grenze));
  return `<section class="card kalender-card"><div class="card-head"><h2>Nächste 7 Tage</h2><a href="#pipeline?kalender=1">Kalender öffnen</a></div>${termine.length ? termine.map(t=>`<div class="kalender-agenda-tag"><span>${fmtDatum(t.datum)}</span>${kalenderTerminButton(t)}</div>`).join("") : '<p class="muted">Keine bevorstehenden Termine.</p>'}</section>`;
}
function kalenderNaechster(r) {
  const jetzt = new Date();
  const t = kalenderGeplant().find(t=>t.tracker_id === r.id && (t.datum > isoDatum(jetzt) || (t.datum === isoDatum(jetzt) && (!t.uhrzeit || new Date(`${t.datum}T${t.uhrzeit}`) >= jetzt))));
  return t ? `<span>${esc(t.art)}: ${fmtDatum(t.datum)} ${esc(t.uhrzeit || "")}</span>` : "";
}
async function kalenderSenden(daten) {
  try { await api("/api/kalender", daten); await ladeAlles(); await route(); return true; }
  catch(e) { toast(e.message, true); return false; }
}
function kalenderDialog(t = {}, row = null) {
  if (!state.tracker.length) { toast("Lege zuerst eine Bewerbung an.", true); return; }
  const auswahl = row || state.tracker.find(r => r.id === t.tracker_id) || state.tracker[0];
  dialog(`<form id="termin-form"><h2>${t.id ? "Termin bearbeiten" : "Termin hinzufügen"}</h2><div class="form-grid">
    <label class="feld voll">Bewerbung<select name="tracker_id">${state.tracker.map(r=>`<option value="${r.id}" ${r.id===auswahl.id?"selected":""}>${esc(r.Firma)} – ${esc(r.Position)}</option>`).join("")}</select></label>
    <label class="feld">Terminart<select name="art">${kalenderDaten().arten.map(a=>`<option ${a === (t.art || "Interview") ? "selected" : ""}>${esc(a)}</option>`).join("")}</select></label>
    <label class="feld">Datum<input type="date" name="datum" required value="${esc(t.datum || isoDatum())}"></label>
    <label class="feld">Uhrzeit<input type="time" name="uhrzeit" required value="${esc(t.uhrzeit || "09:00")}"></label>
    <label class="feld">Dauer in Minuten<input type="number" name="dauer" min="1" max="1440" required value="${esc(t.dauer || 60)}"></label>
    <label class="feld voll">Ort oder Videolink<input name="ort" value="${esc(t.ort || "")}"></label><label class="feld voll">Ansprechperson<input name="kontakt" value="${esc(t.kontakt || "")}"></label>
    <label class="feld voll">Notiz<textarea name="notiz">${esc(t.notiz || "")}</textarea></label></div><div class="dialog-foot">${t.id?'<button type="button" class="btn btn-danger" id="termin-loeschen">Löschen</button>':''}${t.id && t.zustand === "geplant" ? '<button type="button" class="btn" id="termin-absagen">Termin absagen</button>' : ""}<button type="button" class="btn" data-schliessen>Abbrechen</button><button type="submit" class="btn btn-primary">Speichern</button></div></form>`, d => {
    $("#termin-form",d).addEventListener("submit",async e=>{e.preventDefault(); const f=Object.fromEntries(new FormData(e.target)); const r=state.tracker.find(r=>r.id===+f.tracker_id); if(!r)return; if(await kalenderSenden({...f, Firma:r.Firma, Position:r.Position, id:t.id, aktion:"speichern"}))d.close();});
    $("#termin-absagen",d)?.addEventListener("click",async()=>{if(await bestaetige("Diesen Termin als abgesagt markieren?", "Termin absagen", "Absagen") && await kalenderSenden({aktion:"absagen",id:t.id}))d.close();});
    $("#termin-loeschen",d)?.addEventListener("click",async()=>{if(await bestaetige("Diesen Termin löschen?", "Termin löschen", "Löschen") && await kalenderSenden({aktion:"loeschen",id:t.id}))d.close();});
  });
}
function kalenderRegelnDialog() {
  const texte = {einladung:"Interview eingetragen", beginn:"Tag des Gesprächs erreicht", ende:"Gespräch vorbei", wiedervorlage:"Wiedervorlage fällig"};
  dialog(`<form id="kalender-regeln-form"><h2>Automatische Stufenwechsel</h2><div class="form-grid">${Object.entries(kalenderDaten().regeln).map(([k,v])=>`<label class="feld voll">${texte[k]}<select name="${esc(k)}">${["automatisch","bestätigen","aus"].map(o=>`<option ${o===v?"selected":""}>${esc(o)}</option>`).join("")}</select></label>`).join("")}</div><div class="dialog-foot"><button type="button" class="btn" data-schliessen>Abbrechen</button><button type="submit" class="btn btn-primary">Speichern</button></div></form>`, d=> $("#kalender-regeln-form",d).addEventListener("submit",async e=>{e.preventDefault(); if(await kalenderSenden({aktion:"regeln", regeln:Object.fromEntries(new FormData(e.target))})) d.close();}));
}
function kalenderBinden() {
  const root = $("#view");
  $$('[data-kalender-monat]',root).forEach(b=>b.onclick=()=>{const n=+b.dataset.kalenderMonat; kalenderMonat=n ? new Date(kalenderMonat.getFullYear(),kalenderMonat.getMonth()+n,1) : new Date(new Date().getFullYear(),new Date().getMonth(),1); renderPipeline({sprung:false});});
  $$('[data-kalender-ansicht]',root).forEach(b=>b.onclick=()=>{kalenderAnzeige=b.dataset.kalenderAnsicht; renderPipeline({sprung:false});});
  $$('[data-kalender-neu]',root).forEach(b=>b.onclick=()=>kalenderDialog({datum:b.dataset.kalenderNeu || isoDatum()}));
  $$('[data-kalender-termin]',root).forEach(b=>b.onclick=()=>{const t=kalenderDaten().termine.find(t=>t.id===b.dataset.kalenderTermin); if(t)kalenderDialog(t);});
  $$('[data-kalender-tracker]',root).forEach(b=>b.onclick=()=>eintragDialog(state.tracker.find(r=>r.id===+b.dataset.kalenderTracker)));
  $$('[data-kalender-bewerbung]',root).forEach(b=>b.onclick=()=>kalenderDialog({},state.tracker.find(r=>r.id===+b.dataset.kalenderBewerbung)));
  $$('[data-kalender-aktion]',root).forEach(b=>b.onclick=()=>kalenderSenden({aktion:b.dataset.kalenderAktion,id:b.dataset.terminId,phase:b.dataset.phase}));
  $('[data-kalender-regeln]',root)?.addEventListener('click',kalenderRegelnDialog);
}
