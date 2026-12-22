"""Deterministischer Scoring-Prüflauf auf den bewerteten Stellen (T4)."""
from collections import Counter
from copy import copy, deepcopy
from itertools import combinations

import begriffe

SCHWELLE = 50
LEGACY_GRUPPEN = ("titel_keywords", "text_keywords", "malus_keywords", "titel_malus_keywords")
FIRMEN_GRUPPEN = ("firmen", "firmen_blacklist")
KI_BEGRIFFE = {begriffe.normalisiere(wort) for wort in (
    "ki", "ai", "künstliche intelligenz", "artificial intelligence")}
LABELS = {"remote_bonus": "Remote-Bonus", "lokal_bonus": "Standort-Bonus",
          "frische_bonus_max": "Frische-Bonus", "wunsch": "Wunschgehalt",
          "untergrenze": "Gehaltsuntergrenze"}


def _regeln(regeln):
    p = regeln.get("praeferenzen", {})
    if p.get("aktiv"):
        werte = {(g, k): (v if v == "ausschluss" else p["handwerte"].get(g, {}).get(k, v))
                 for g, gruppe in p["gruppen"].items() for k, v in gruppe.items()}
        werte.update({(g, k): "ausschluss" for g in ("no_gos", "firmen") for k in p[g]})
        if p["gehalt"]["wunsch"]:
            werte["gehalt", "wunsch"] = 10
        if p["gehalt"]["untergrenze"]:
            werte["gehalt", "untergrenze"] = p["gehalt"]["untergrenze_wert"]
        return werte
    werte = {(g, k): v for g in LEGACY_GRUPPEN for k, v in regeln[g].items()}
    werte.update({(g, k): "ausschluss" for g in ("blacklist", "firmen_blacklist") for k in regeln[g]})
    werte.update({("bonus", k): regeln[k] for k in LABELS if k.endswith("bonus") or k == "frische_bonus_max"})
    return werte


def _label(regel):
    g, k = regel
    return LABELS.get(k, k) + (" (Firma)" if g in FIRMEN_GRUPPEN else "")


def _aendere(regeln, regel, wert):
    neu = deepcopy(regeln)
    g, k = regel
    p = neu.get("praeferenzen", {})
    if p.get("aktiv"):
        if g in p["gruppen"]:
            p["gruppen"][g][k] = wert
            p["handwerte"].get(g, {}).pop(k, None)
        elif g in ("no_gos", "firmen"):
            p[g].remove(k)
        elif g == "gehalt":
            p["gehalt"][k] = 0
    elif g in LEGACY_GRUPPEN:
        neu[g][k] = wert
    elif g == "bonus":
        neu[k] = wert
    else:
        neu[g].remove(k)
    return neu


def _daten(job):
    return {"key": job.key, "titel": job.titel, "firma": job.firma, "score": job.score,
            "gruende": job.score_gruende}


def _stichprobe(jobs):
    top = sorted((j for j in jobs if j.score >= SCHWELLE), key=lambda j: -j.score)
    grenze = sorted((j for j in jobs if 0 <= j.score < SCHWELLE), key=lambda j: abs(j.score - SCHWELLE))
    aus = [j for j in jobs if j.score < 0]
    gruppen = [top, grenze, aus]
    auswahl = [j for gruppe in gruppen for j in gruppe[:4]]
    rest = [j for gruppe in gruppen for j in gruppe[4:]]
    return auswahl + rest[:12 - len(auswahl)]


def _vorschlag(jobs, urteile, regeln, werte, trefferspur, bewerte):
    auswahl = [j for j in jobs if j.key in urteile]
    if not auswahl:
        return None
    fehler = [j for j in auswahl if (j.score >= SCHWELLE) != urteile[j.key]]
    kandidaten = Counter()
    for j in fehler:
        for regel, wert in trefferspur[j.key].items():
            alt = werte.get(regel)
            if alt is None or regel[0] == "gehalt":
                continue
            if urteile[j.key] and (wert == "ausschluss" or wert < 0):
                kandidaten[regel, 0 if alt == "ausschluss" else int(alt / 2)] += 1
            elif not urteile[j.key] and type(wert) is int and wert > 0:
                kandidaten[regel, int(alt / 2)] += 1
            elif urteile[j.key] and type(wert) is int and wert > 0 and type(alt) is int:
                maximum = 20 if regeln.get("praeferenzen", {}).get("aktiv") else 100
                neu = max(-maximum, min(maximum, alt + (10 if alt > 0 else -10)))
                if neu != alt:
                    kandidaten[regel, neu] += 1
    bisher = len(fehler)
    best = None
    for (regel, neu), _ in kandidaten.most_common(20):
        alt = werte[regel]
        if neu == alt:
            continue
        geaendert = _aendere(regeln, regel, neu)
        nachher = [bewerte(copy(j), geaendert) for j in auswahl]
        fehler_neu = sum((j.score >= SCHWELLE) != urteile[j.key] for j in nachher)
        if fehler_neu >= bisher:
            continue
        bisher = fehler_neu
        best = {"gruppe": regel[0], "begriff": regel[1], "label": _label(regel),
                "alt": alt, "neu": neu, "fehler_vorher": len(fehler), "fehler_nachher": fehler_neu,
                "vergleich": [{**_daten(j), "alt": vorher.score, "passt": urteile[j.key]}
                              for vorher, j in zip(auswahl, nachher)],
                "regeln": geaendert}
    return best


def pruefe(jobs, regeln, bewerte, urteile=None):
    """Auswertung ohne Schreibzugriff; bewerte(job, regeln) ist der echte Evaluator."""
    jobs = list(jobs)
    werte = _regeln(regeln)
    urteile = urteile or {}
    funde = []

    def hinweis(typ, text, anzahl):
        funde.append({"typ": typ, "text": text, "anzahl": anzahl})

    # Bei Legacy-Ausschlüssen endet der Scorer beim ersten Treffer. Für die
    # Diagnose werten wir diese Stellen mit aufgehobenem Ausschluss zusätzlich aus.
    spur = {}
    for j in jobs:
        diagnose = j
        if j.score < 0:
            diagnose = copy(j)
            diagnose.behalten = True
            bewerte(diagnose, regeln)
        spur[j.key] = diagnose.score_treffer
    titel_regeln = {r for r, v in werte.items() if r[0] in ("titel", "titel_keywords")
                    and type(v) is int and v > 0}
    if titel_regeln:
        passende_titel = {j.key for j in jobs if any(begriffe.trifft(r[1], j.titel)
                         for r in titel_regeln.intersection(spur[j.key]))}
        verborgen = sum(j.score < SCHWELLE and j.key in passende_titel for j in jobs)
        falsch = sum(j.score >= SCHWELLE and j.key not in passende_titel for j in jobs)
        if verborgen:
            text = "Stelle mit Wunschtitel liegt" if verborgen == 1 else "Stellen mit Wunschtitel liegen"
            hinweis("verborgen", f"{verborgen} {text} unter {SCHWELLE} Punkten (einschließlich Ausschlüssen).", verborgen)
        if falsch:
            text = "Stelle passt" if falsch == 1 else "Stellen passen"
            hinweis("spitzenreiter", f"{falsch} {text} ab {SCHWELLE} Punkten zu keinem Wunschtitel.", falsch)
    vorkommen = Counter(r for j in jobs for r in spur[j.key])
    ausschluesse = Counter(r for j in jobs if j.score < 0 for r, v in spur[j.key].items() if v == "ausschluss")
    if jobs:
        for r, v in werte.items():
            if v and not vorkommen[r]:
                hinweis("wirkungslos", f"„{_label(r)}“ wurde in keiner verfügbaren Stellenangabe gefunden.", 0)
        for r, n in ausschluesse.most_common():
            if n / len(jobs) >= .2 or all(j.score < 0 for j in jobs):
                text = "aussortierte Stelle" if n == 1 else "aussortierte Stellen"
                hinweis("ausschluss", f"„{_label(r)}“ trifft auf {n} {text} ({n / len(jobs):.0%} aller Stellen).", n)
    if jobs and all(j.score < 0 for j in jobs):
        hinweis("keine_treffer", "Alle Stellen wurden aussortiert. Prüfe zuerst die häufigsten Ausschlüsse.", len(jobs))

    # Synonyme nur dann als Doppelzählung melden, wenn beide tatsächlich
    # als positive Beiträge in derselben Anzeige gewertet wurden.
    textregeln = [r for r, v in werte.items() if v and r[0] not in (*FIRMEN_GRUPPEN, "bonus", "gehalt")]
    varianten = {r: {begriffe.normalisiere(v) for v in begriffe.varianten(r[1])} for r in textregeln}
    for a, b in combinations(textregeln, 2):
        ki_synonyme = all(begriffe.normalisiere(r[1]) in KI_BEGRIFFE for r in (a, b))
        if not ki_synonyme and not varianten[a].intersection(varianten[b]):
            continue
        va, vb = werte[a], werte[b]
        if (va == "ausschluss" and type(vb) is int and vb > 0) or (vb == "ausschluss" and type(va) is int and va > 0):
            hinweis("widerspruch", f"„{_label(a)}“ und „{_label(b)}“ werden als Ausschluss und Wunsch bewertet.", 0)
        elif type(va) is int and type(vb) is int and va > 0 and vb > 0:
            n = sum(j.score >= 0 and j.score_beitraege.get(a, 0) > 0 and j.score_beitraege.get(b, 0) > 0 for j in jobs)
            if n:
                text = "Stelle" if n == 1 else "Stellen"
                hinweis("doppelt", f"„{_label(a)}“ und „{_label(b)}“ zählen bei {n} {text} beide positiv.", n)

    top = sorted((j for j in jobs if j.score >= SCHWELLE), key=lambda j: -j.score)[:10]
    if top:
        for regel in sorted({r for j in top for r, v in j.score_beitraege.items() if v > 0 and r in werte}):
            n = 0
            ohne = _aendere(regeln, regel, 0)
            for j in top:
                if j.score_beitraege.get(regel, 0) > 0 and bewerte(copy(j), ohne).score < SCHWELLE:
                    n += 1
            if n / len(top) >= .7:
                verb = "fällt" if n == 1 else "fallen"
                hinweis("dominant", f"Ohne „{_label(regel)}“ {verb} {n} von {len(top)} Top-Stellen unter {SCHWELLE} Punkte.", n)

    stichprobe = _stichprobe(jobs)
    return {"gesamt": len(jobs), "hinweise": funde, "stichprobe": [_daten(j) for j in stichprobe],
            "bewertet": len(urteile.keys() & {j.key for j in jobs}),
            "vorschlag": _vorschlag(jobs, urteile, regeln, werte, spur, bewerte)}
