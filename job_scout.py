#!/usr/bin/env python3
"""
Job Scout – findet und priorisiert Stellenanzeigen passend zum eigenen Profil.

Quellen: Bundesagentur für Arbeit, Arbeitnow, Adzuna, Himalayas (alle
offiziell/öffentlich, kein Scraping). Weitere Quellen lassen sich als
zusätzliche Fetcher-Funktionen ergänzen.

Nutzung:
    python3 job_scout.py
    (optional: pip install requests; ohne requests nutzt JobScout urllib)

Ausgabe:
    jobs_ranked.csv   – alle Treffer, sortiert nach Score
    jobs_aussortiert.csv – per Ausschluss entfernte Stellen mit Grund
    jobs_report.html  – klickbarer Report für den Browser
"""

from __future__ import annotations

import base64
import csv
import html
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import begriffe
import plattform
import praeferenzen

try:
    import requests  # type: ignore
except ModuleNotFoundError:
    class _RequestException(Exception):
        pass

    class _UrllibResponse:
        def __init__(self, status_code: int, body: bytes):
            self.status_code = status_code
            self._body = body
            self.text = body.decode("utf-8", errors="replace")

        def json(self):
            return json.loads(self.text)

        def raise_for_status(self):
            if self.status_code >= 400:
                raise _RequestException(f"HTTP {self.status_code}")

    class _UrllibRequestsFallback:
        RequestException = _RequestException

        @staticmethod
        def get(url: str, headers: dict | None = None,
                params: dict | None = None, timeout: float = 15):
            if params:
                qs = urllib.parse.urlencode(
                    {k: v for k, v in params.items() if v is not None},
                    doseq=True,
                )
                if qs:
                    sep = "&" if "?" in url else "?"
                    url = f"{url}{sep}{qs}"
            req = urllib.request.Request(url, headers=headers or {}, method="GET")
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    return _UrllibResponse(resp.status, resp.read())
            except urllib.error.HTTPError as e:
                body = e.read() if hasattr(e, "read") else b""
                return _UrllibResponse(e.code, body)
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                raise _RequestException(str(e)) from e

    requests = _UrllibRequestsFallback()


def lade_env(pfad: str | Path | None = None):
    """Liest KEY=VALUE-Zeilen aus einer .env-Datei in os.environ."""
    p = Path(pfad) if pfad is not None else plattform.arbeits_ordner() / ".env"
    if not p.exists():
        return
    for zeile in p.read_text(encoding="utf-8").splitlines():
        zeile = zeile.strip()
        if zeile and not zeile.startswith("#") and "=" in zeile:
            k, _, v = zeile.partition("=")
            os.environ.setdefault(k.strip(), v.strip())


# ============================================================
# 1. KONFIGURATION – hier dein Profil anpassen
# ============================================================

PROFIL = {
    # Suchbegriffe, mit denen die API abgefragt wird (je Begriff eine Abfrage)
    "suchbegriffe": [
        "Sales Development Representative",
        "SDR",
        "Inside Sales",
        "Vertriebsinnendienst SaaS",
        "Business Development Representative",
        "Digital Sales",
        "Account Manager",
        "Kundenberater",
        "Customer Success Manager",
    ],
    # Wunsch-Standort + Umkreis in km (für Vor-Ort-/Hybrid-Stellen)
    "ort": "Leipzig",
    "umkreis_km": 50,
    # Auch bundesweit nach Remote-Stellen suchen?
    "remote_suche": True,
    # Länderfilter für die Himalayas-Suche (liefert Landes- + Weltweit-Treffer)
    "himalayas_land": "Germany",
    # Quellen an-/abschalten
    "quellen": {
        "arbeitsagentur": True,
        "arbeitnow": True,
        "adzuna": True,  # benötigt ADZUNA_APP_ID + ADZUNA_APP_KEY in .env
        "himalayas": True,  # kostenlos, kein API-Key nötig, reine Remote-Jobs
    },
    # Für die besten N BA-Treffer die Beschreibung nachladen (0 = aus)
    "ba_details_top_n": 40,
    # macOS-Benachrichtigung bei neuen Stellen ab diesem Score
    "benachrichtigung_ab_score": 60,
}

# Scoring: Welche Begriffe im Titel/Beschreibung sind wie viel wert?
SCORE_REGELN = {
    "titel_keywords": {
        # keyword (kleingeschrieben): punkte
        # SDR/BDR bewusst niedriger: ok, wenn inbound-lastig (siehe text_keywords/malus),
        # aber kein automatischer Top-Score mehr allein über den Titel.
        "sales development": 20,
        "sdr": 20,
        "sdm": 18,
        "business development representative": 16,
        "bdr": 16,
        "inside sales": 25,
        "vertriebsinnendienst": 22,
        "digital sales": 20,
        "customer success": 26,
        "account executive": 22,
        "account manager": 24,
        "kundenberater": 24,
        "sales manager": 8,
    },
    "text_keywords": {
        "saas": 15,
        "hubspot": 14,
        "salesforce": 14,
        "linkedin sales navigator": 12,
        "chatgpt": 10,
        "claude": 10,
        "quereinsteiger": 10,
        "inbound": 10,
        "bestandskunden": 10,
        # KI/AI: "ki"/"ai" matchen dank Wortgrenzen-Regex bereits alle
        # Schreibweisen wie "KI-Tools", "KI-gestützt", "AI-powered" etc.
        "ki": 10,
        "künstliche intelligenz": 10,
        "microsoft 365": 10,
        "office 365": 10,
        "m365": 8,
        "crm": 8,
        "b2b": 8,
        "ai": 8,
        "e-commerce": 6,
        "tech": 4,
    },
    # Abwertung (Stelle bleibt drin, rutscht aber nach unten)
    "malus_keywords": {
        "kaltakquise": -18,
        "cold calling": -15,
        "hunter": -15,
        "outbound": -12,
        "ote": -10,
        "uncapped commission": -12,
        "provisionsbasiert": -10,
    },
    # Abwertung nur bei Treffern im Titel (nicht in der Beschreibung)
    "titel_malus_keywords": {
        "senior": -20,
        "head of": -25,
        "lead": -15,
        "teamleiter": -15,
        "director": -25,
    },
    "remote_bonus": 20,          # Stelle ist (teilweise) remote
    # Lokal = genauso viel wert wie Remote (Leipzig, Leipziger Land, Halle,
    # Schkeuditz und nähere Umgebung)
    "lokale_orte": [
        "leipzig", "halle", "schkeuditz", "markkleeberg", "borna", "wurzen",
        "grimma", "delitzsch", "taucha", "naunhof", "böhlen", "zwenkau",
        "markranstädt",
    ],
    "lokal_bonus": 20,
    "frische_bonus_max": 10,     # max. Bonus für sehr neue Anzeigen
    "frische_tage": 14,          # innerhalb dieser Frist gibt es Frische-Bonus
    # Ausschlusskriterien: Treffer → Stelle fliegt raus
    "blacklist": [
        "zeitarbeit",
        "personaldienstleist",
        "arbeitnehmerüberlassung",
        "provision ohne fixum",
        "d2d",
        "door to door",
    ],
    # Firmen, die nie wieder auftauchen sollen (Teilstring im Firmennamen)
    "firmen_blacklist": [],
}

# ------------------------------------------------------------
# Überschreibungen aus einstellungen.json (gepflegt im Cockpit).
# Die Werte oben bleiben die Standardwerte; die JSON-Datei ersetzt
# nur die Schlüssel, die sie enthält.
# ------------------------------------------------------------

EINSTELLUNGEN_PFAD = plattform.arbeits_ordner() / "einstellungen.json"
STANDARD_PROFIL = json.loads(json.dumps(PROFIL))
STANDARD_SCORE_REGELN = json.loads(json.dumps(SCORE_REGELN))


def startwerte(daten: dict, basis: Path | None = None):
    """Erhalte bisherige Teilprofile. Leere Installationen verwenden neutrale Regeln."""
    alt = basis is not None and (
        "profil" in daten or "score_regeln" in daten or any(
            (basis / name).is_file() for name in
            ("jobs_ranked.csv", "jobs_gesehen.db", "praeferenzen.json",
             "profil.json", "lebenslauf.json")
        )
    )
    if alt:
        return STANDARD_PROFIL, STANDARD_SCORE_REGELN
    profil = {**STANDARD_PROFIL, "suchbegriffe": [], "ort": "", "remote_suche": False}
    regeln = {**STANDARD_SCORE_REGELN, "titel_keywords": {}, "text_keywords": {},
              "malus_keywords": {}, "titel_malus_keywords": {}, "blacklist": [],
              "lokale_orte": [], "lokal_bonus": 0, "remote_bonus": 0}
    return profil, regeln


def suchhinweis(profil: dict) -> str:
    if not any(profil["quellen"].values()):
        return "Aktiviere im Suchprofil mindestens eine Quelle für die externe Suche."
    if not any(w.strip() for w in profil["suchbegriffe"]):
        return "Bitte unter Einstellungen → Suchprofil mindestens eine Wunschrolle eintragen."
    if not profil["ort"].strip() and not profil["remote_suche"]:
        return "Trage im Suchprofil einen Suchort ein oder wähle ausdrücklich die überregionale Suche."
    return ""


def lade_einstellungen(pfad: Path = EINSTELLUNGEN_PFAD) -> dict:
    if not pfad.exists():
        return {}
    try:
        return json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"[Einstellungen] {pfad.name} nicht lesbar, nutze Standard: {e}")
        return {}


def wende_einstellungen_an(daten: dict):
    """Übernimmt bekannte Schlüssel aus der JSON in PROFIL/SCORE_REGELN."""
    for ziel, schluessel in ((PROFIL, "profil"), (SCORE_REGELN, "score_regeln")):
        for k, v in (daten.get(schluessel) or {}).items():
            if k in ziel:
                ziel[k] = v


def initialisiere_suche():
    daten = lade_einstellungen()
    profil, regeln = startwerte(daten, EINSTELLUNGEN_PFAD.parent)
    wende_einstellungen_an({"profil": profil, "score_regeln": regeln})
    wende_einstellungen_an(daten)


initialisiere_suche()
SCORE_REGELN = praeferenzen.erzeuge_regeln(praeferenzen.lade_praeferenzen(), SCORE_REGELN)

# ============================================================
# 2. DATENMODELL
# ============================================================


@dataclass
class Job:
    titel: str
    firma: str
    ort: str
    veroeffentlicht: str  # ISO-Datum
    url: str
    quelle: str
    remote: bool = False
    beschreibung: str = ""  # sofern die Quelle sie liefert
    neu: bool = False       # erster Lauf, in dem diese Stelle auftaucht
    score: int = 0
    score_gruende: list = field(default_factory=list)
    behalten: bool = False  # Ausschluss im Cockpit aufgehoben
    gehalt_min: int | None = None  # EUR brutto pro Jahr
    gehalt_max: int | None = None
    gehalt_geschaetzt: bool = False
    arbeitsmodell: str = ""
    arbeitszeit: str = ""
    vertrag: str = ""
    branche: str = ""
    erfahrung: str = ""
    buerotage: int | None = None
    stunden: int | None = None
    suchort: str = ""
    entfernung_km: float | None = None
    score_treffer: dict = field(default_factory=dict, repr=False)
    score_beitraege: dict = field(default_factory=dict, repr=False)

    @property
    def key(self) -> str:
        """Schlüssel zur Duplikat-Erkennung (Titel + Firma, normalisiert)."""
        norm = lambda s: re.sub(r"\W+", "", (s or "").lower())
        return f"{norm(self.titel)}|{norm(self.firma)}"


# ============================================================
# 3. FETCHER – Bundesagentur für Arbeit
# ============================================================

BA_URL = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v6/jobs"
BA_HEADERS = {"X-API-Key": "jobboerse-jobsuche"}  # öffentlicher Key der BA

# Die BA hat den Such-Endpoint von v4 auf v6 umgestellt (Stand 08/2026) und dabei
# alle Feldnamen geändert (v4: stellenangebote/titel/arbeitgeber/refnr/arbeitsort;
# v6: ergebnisliste/stellenangebotsTitel/firma/referenznummer/stellenlokationen).
# Der Detail-Endpoint (jobdetails) blieb auf v4 und lieferte weiter 200 -- nur der
# Such-Endpoint gab mit den alten Feldern/URL einen 403 zurück.

# Der frühere Filter arbeitszeit=ho liefert in v6 ohne Fehlermeldung 0 Treffer.
# prozentual_100 = nur Stellen mit 100 % Homeoffice. Die bundesweite Suche soll
# keine Hybrid-Stellen liefern; dafür gibt es die Suche rund um den Wunschort.
# Breiter wäre "prozentual_0;nv_true" (beliebiger Anteil, auch "nach Vereinbarung").
BA_HOMEOFFICE_FILTER = "prozentual_100"


def fetch_arbeitsagentur(was: str, wo: str | None, umkreis: int | None,
                         nur_remote: bool = False, max_seiten: int = 3) -> list[Job]:
    """Fragt die BA-Jobsuche-API (v6) ab und liefert Job-Objekte zurück."""
    jobs = []
    for seite in range(1, max_seiten + 1):
        params = {
            "was": was,
            "page": seite,
            "size": 50,
            "angebotsart": 1,  # 1 = Arbeitsstellen
        }
        if wo:
            params["wo"] = wo
            params["umkreis"] = umkreis or 25
        if nur_remote:
            params["homeoffice"] = BA_HOMEOFFICE_FILTER

        try:
            r = requests.get(BA_URL, headers=BA_HEADERS, params=params, timeout=15)
            r.raise_for_status()
        except requests.RequestException as e:
            print("[SUCHFEHLER] arbeitsagentur", flush=True)
            print(f"  [WARN] BA-API-Fehler bei '{was}' (Seite {seite}): {e}",
                  file=sys.stderr)
            break

        data = r.json()
        angebote = data.get("ergebnisliste", [])
        if not angebote:
            break

        for a in angebote:
            ref = a.get("referenznummer", "")
            lokationen = a.get("stellenlokationen") or []
            ort = (lokationen[0].get("adresse", {}).get("ort", "")
                   if lokationen else "")
            jobs.append(Job(
                titel=a.get("stellenangebotsTitel") or a.get("hauptberuf", ""),
                firma=a.get("firma", "unbekannt"),
                ort=ort,
                veroeffentlicht=a.get("datumErsteVeroeffentlichung", ""),
                url=f"https://www.arbeitsagentur.de/jobsuche/jobdetail/{ref}",
                quelle="Arbeitsagentur",
                remote=nur_remote or bool(a.get("homeofficemoeglich")),
                arbeitsmodell="100 % Remote" if nur_remote else "",
                arbeitszeit=", ".join(label for label, schluessel in (
                    ("Vollzeit", ("arbeitszeitVollzeit",)),
                    ("Teilzeit", ("arbeitszeitTeilzeitAbend", "arbeitszeitTeilzeitFlexibel",
                                  "arbeitszeitTeilzeitNachmittag", "arbeitszeitTeilzeitVormittag")),
                ) if any(a.get(k) is True for k in schluessel)),
                vertrag={"BEFRISTET": "Befristet", "UNBEFRISTET": "Unbefristet"}.get(
                    a.get("vertragsdauer"), ""),
                erfahrung="Quereinstieg" if a.get("quereinstiegGeeignet") is True else "",
                suchort=wo or "",
                entfernung_km=a.get("entfernung") if wo and type(a.get("entfernung")) in (int, float) else None,
            ))
    return jobs


# ============================================================
# 3b. FETCHER – Arbeitnow (kostenlos, kein API-Key)
# ============================================================

ARBEITNOW_URL = "https://www.arbeitnow.com/api/job-board-api"


def fetch_arbeitnow(max_seiten: int = 3) -> list[Job]:
    """Holt Stellen von Arbeitnow (Deutschland-Fokus, ATS-Quellen).

    Die API hat keinen Keyword-Parameter – gefiltert wird lokal über
    das Scoring. Remote-Flag und Tags liefert die API direkt mit.
    """
    jobs = []
    for seite in range(1, max_seiten + 1):
        try:
            r = requests.get(ARBEITNOW_URL, params={"page": seite}, timeout=15)
            r.raise_for_status()
        except requests.RequestException as e:
            print("[SUCHFEHLER] arbeitnow", flush=True)
            print(f"  [WARN] Arbeitnow-Fehler (Seite {seite}): {e}",
                  file=sys.stderr)
            break

        for a in r.json().get("data", []):
            ts = a.get("created_at")
            datum = (datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
                     if ts else "")
            jobs.append(Job(
                titel=a.get("title", ""),
                firma=a.get("company_name", "unbekannt"),
                ort=a.get("location", ""),
                veroeffentlicht=datum,
                url=a.get("url", ""),
                quelle="Arbeitnow",
                remote=bool(a.get("remote")),
                beschreibung=re.sub(r"<[^>]+>", " ",
                                    a.get("description", ""))[:3000],
                **praeferenzen.jobtypen(a.get("job_types"), a.get("tags")),
            ))
    return jobs


# ============================================================
# 3c. FETCHER – Adzuna (kostenloser API-Key nötig)
# ============================================================

ADZUNA_URL = "https://api.adzuna.com/v1/api/jobs/de/search/{page}"


def fetch_adzuna(was: str, wo: str | None, umkreis_km: int | None,
                 max_seiten: int = 2) -> list[Job]:
    """Fragt die Adzuna-API (Deutschland) ab.

    Benötigt in der .env-Datei:
        ADZUNA_APP_ID=deine_app_id
        ADZUNA_APP_KEY=dein_app_key
    Beides gibt es nach Registrierung unter developer.adzuna.com
    (Dashboard -> API Access Details).
    """
    lade_env()
    app_id = os.environ.get("ADZUNA_APP_ID")
    app_key = os.environ.get("ADZUNA_APP_KEY")
    if not app_id or not app_key:
        print("[SUCHFEHLER] adzuna", flush=True)
        print("  [INFO] Adzuna übersprungen: ADZUNA_APP_ID/ADZUNA_APP_KEY "
              "fehlen in der .env-Datei.", file=sys.stderr)
        return []

    jobs = []
    for seite in range(1, max_seiten + 1):
        params = {
            "app_id": app_id,
            "app_key": app_key,
            "what": was,
            "results_per_page": 50,
            "sort_by": "date",
            "content-type": "application/json",
        }
        if wo:
            params["where"] = wo
            params["distance"] = umkreis_km or 25

        try:
            r = requests.get(ADZUNA_URL.format(page=seite),
                             params=params, timeout=15)
            r.raise_for_status()
        except requests.RequestException as e:
            print("[SUCHFEHLER] adzuna", flush=True)
            print(f"  [WARN] Adzuna-Fehler bei '{was}' (Seite {seite}): {e}",
                  file=sys.stderr)
            break

        ergebnisse = r.json().get("results", [])
        if not ergebnisse:
            break

        for a in ergebnisse:
            jobs.append(Job(
                titel=a.get("title", "").replace("<strong>", "")
                                         .replace("</strong>", ""),
                firma=(a.get("company") or {}).get("display_name",
                                                   "unbekannt"),
                ort=(a.get("location") or {}).get("display_name", ""),
                veroeffentlicht=a.get("created", ""),
                url=a.get("redirect_url", ""),
                quelle="Adzuna",
                beschreibung=a.get("description", "")[:3000],
                **praeferenzen.adzuna_merkmale(a),
            ))
    return jobs


# ============================================================
# 3d. FETCHER – Himalayas (kostenlos, kein API-Key, Remote-Jobs)
# ============================================================

HIMALAYAS_URL = "https://himalayas.app/jobs/api/search"


def fetch_himalayas(was: str, land: str | None = "Germany",
                    max_seiten: int = 2) -> list[Job]:
    """Fragt die offizielle Himalayas-Remote-Jobs-API ab (kein API-Key nötig).

    Der 'country'-Filter der API liefert laut Dokumentation sowohl
    landesspezifische als auch uneingeschränkte ('worldwide') Treffer –
    ein Aufruf pro Suchbegriff deckt damit automatisch auch Remote-Stellen
    ab, die für Bewerber aus 'land' offen sind, ohne eine zweite Abfrage
    zu benötigen. Alle Himalayas-Stellen sind per Definition remote.
    """
    jobs = []
    for seite in range(1, max_seiten + 1):
        params = {"q": was, "limit": 20, "page": seite}
        if land:
            params["country"] = land

        try:
            r = requests.get(HIMALAYAS_URL, params=params, timeout=15)
            r.raise_for_status()
        except requests.RequestException as e:
            print("[SUCHFEHLER] himalayas", flush=True)
            print(f"  [WARN] Himalayas-Fehler bei '{was}' (Seite {seite}): {e}",
                  file=sys.stderr)
            break

        daten = r.json()
        eintraege = daten.get("jobs", [])
        if not eintraege:
            break

        for a in eintraege:
            restr = a.get("locationRestrictions") or []
            ts = a.get("pubDate")
            datum = (datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
                     if ts else "")
            jobs.append(Job(
                titel=a.get("title", ""),
                firma=a.get("companyName", "unbekannt"),
                ort=", ".join(restr) if restr else "Weltweit (Remote)",
                veroeffentlicht=datum,
                url=a.get("applicationLink") or a.get("guid", ""),
                quelle="Himalayas",
                remote=True,  # Himalayas listet ausschließlich Remote-Stellen
                beschreibung=re.sub(
                    r"<[^>]+>", " ",
                    a.get("description") or a.get("excerpt") or "")[:3000],
                **praeferenzen.himalayas_merkmale(a),
            ))

        if len(eintraege) < params["limit"]:
            break  # letzte Seite erreicht
    return jobs


# ============================================================
# 3e. FETCHER – LinkedIn (manuell, via linkedin_bridge.py)
# ============================================================

LINKEDIN_TREFFER_PFAD = str(plattform.arbeits_ordner() / "linkedin_treffer.json")


def lade_linkedin_datei(pfad: str | Path | None = None) -> list[Job]:
    """Liest LinkedIn-Treffer ein, die Claude zuvor manuell über den
    LinkedIn-MCP geholt und via linkedin_bridge.py in eine JSON-Datei
    geschrieben hat (siehe linkedin_bridge.py für den Ablauf).

    job_scout.py ruft den MCP nie selbst auf -- das kann nur eine laufende
    Claude-Session. Die Datei wird nach dem Einlesen gelöscht, damit ein
    späterer, rein automatischer Lauf (z.B. der launchd-Zeitplan) keine
    veralteten LinkedIn-Daten nochmal verwendet.
    """
    pfad = pfad if pfad is not None else LINKEDIN_TREFFER_PFAD
    p = Path(pfad)
    if not p.exists():
        return []

    try:
        eintraege = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"  [WARN] LinkedIn-Datei '{pfad}' konnte nicht gelesen "
              f"werden: {e}", file=sys.stderr)
        return []

    jobs = [
        Job(
            titel=a.get("titel", ""),
            firma=a.get("firma", "unbekannt"),
            ort=a.get("ort", ""),
            veroeffentlicht=a.get("veroeffentlicht", ""),
            url=a.get("url", ""),
            quelle="LinkedIn",
            remote=bool(a.get("remote")),
            beschreibung=a.get("beschreibung", ""),
            **praeferenzen.lese_merkmale(a),
        )
        for a in eintraege
    ]

    p.unlink()
    return jobs


# ============================================================
# 3f. BA-DETAILS – Beschreibung für Top-Treffer nachladen
# ============================================================

BA_DETAIL_URL = ("https://rest.arbeitsagentur.de/jobboerse/"
                 "jobsuche-service/pc/v4/jobdetails/{ref}")


def lade_ba_beschreibung(job: Job) -> bool:
    """Lädt die Stellenbeschreibung einer BA-Anzeige nach.

    Die Detail-API erwartet die Referenznummer base64-kodiert.
    Setzt nebenbei job.remote, falls die BA explizit "homeofficemoeglich"
    meldet (verlässlicher als das Text-Keyword-Raten im Scoring).
    Gibt True zurück, wenn eine Beschreibung gefunden wurde.
    """
    refnr = job.url.rstrip("/").rsplit("/", 1)[-1]
    if not refnr:
        return False
    ref_b64 = base64.b64encode(refnr.encode()).decode()
    try:
        r = requests.get(BA_DETAIL_URL.format(ref=ref_b64),
                         headers=BA_HEADERS, timeout=15)
        r.raise_for_status()
        daten = r.json()
        text = daten.get("stellenangebotsBeschreibung", "")
        if daten.get("homeofficemoeglich"):
            job.remote = True
        if text:
            job.beschreibung = re.sub(r"<[^>]+>", " ", text)[:3000]
            return True
    except (requests.RequestException, ValueError):
        pass
    return False


# ============================================================
# 3f. GESEHEN-SPEICHER – SQLite merkt sich jede Stelle
# ============================================================

DB_PFAD = str(plattform.arbeits_ordner() / "jobs_gesehen.db")
AUSSORTIERT_PFAD = str(plattform.arbeits_ordner() / "jobs_aussortiert.csv")
BEHALTEN_PFAD = str(plattform.arbeits_ordner() / "jobs_behalten.json")
EIGENE_PFAD = str(plattform.arbeits_ordner() / "eigene_stellen.json")


def lade_eigene(pfad: str | Path | None = None) -> list[Job]:
    """Lädt manuell aufgenommene eigene Stellen (bleiben bei Suchläufen erhalten)."""
    pfad = pfad if pfad is not None else EIGENE_PFAD
    try:
        daten = json.loads(Path(pfad).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(daten, list):
        return []
    jobs = []
    for item in daten:
        if not isinstance(item, dict):
            continue
        titel = str(item.get("titel") or "").strip()
        if not titel:
            continue
        jobs.append(Job(
            titel=titel,
            firma=str(item.get("firma") or "").strip(),
            ort=str(item.get("ort") or "").strip(),
            veroeffentlicht=str(item.get("datum") or item.get("veroeffentlicht") or "").strip(),
            url=str(item.get("link") or item.get("url") or "").strip(),
            quelle="Eigene",
            remote=bool(item.get("remote")),
            beschreibung=str(item.get("beschreibung") or item.get("text") or ""),
            **praeferenzen.lese_merkmale(item),
        ))
    return jobs


def lade_behalten(pfad: str | Path | None = None) -> set[str]:
    """Schlüssel der Stellen, die trotz Ausschluss in der Liste bleiben sollen."""
    pfad = pfad if pfad is not None else BEHALTEN_PFAD
    try:
        daten = json.loads(Path(pfad).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    return {k for k in daten if isinstance(k, str)} if isinstance(daten, list) else set()


def ergaenze_gespeicherte_texte(jobs: list[Job]):
    """Übernimmt bereits früher geladene Beschreibungen samt Remote-Angabe
    aus den BA-Details. So rückt mit jedem Lauf die nächste Gruppe von
    BA-Stellen beim Nachladen auf. Nur bei gleicher URL: Titel und Firma
    können auch zu einer neuen, anderen Anzeige gehören."""
    if not Path(DB_PFAD).exists():
        return
    con = sqlite3.connect(DB_PFAD)
    try:
        # Ältere Datenbanken haben noch nicht alle Spalten
        spalten = {r[1] for r in con.execute("PRAGMA table_info(gesehen)")}
        texte = {}
        if {"beschreibung", "url"} <= spalten:
            remote = "remote" if "remote" in spalten else "0"
            texte = {(key, url): (text, bool(ist_remote))
                     for key, url, text, ist_remote in con.execute(
                         f"SELECT key, url, beschreibung, {remote} FROM gesehen "
                         "WHERE COALESCE(beschreibung, '') <> ''")}
    finally:
        con.close()
    for j in jobs:
        if not j.beschreibung and (j.key, j.url) in texte:
            j.beschreibung, ist_remote = texte[j.key, j.url]
            j.remote = j.remote or ist_remote


def markiere_neue_jobs(jobs: list[Job]) -> int:
    """Gleicht Jobs mit der lokalen Datenbank ab.

    Noch unbekannte Stellen bekommen job.neu = True und werden mit allen
    Daten gespeichert. Bekannte Stellen werden aktualisiert (Score immer,
    Beschreibung nur, wenn die neue länger ist). Steht hinter einer
    BA-Stelle eine neue Anzeige, ersetzt sie die alten Angaben ganz.
    Die gespeicherten
    Beschreibungen sind die Datenbasis für skill_radar.py.
    Rückgabe: Anzahl neuer Stellen.
    """
    con = sqlite3.connect(DB_PFAD)
    con.execute("""CREATE TABLE IF NOT EXISTS gesehen (
        key TEXT PRIMARY KEY,
        erster_lauf TEXT,
        titel TEXT,
        firma TEXT)""")

    # Migration: fehlende Spalten in älteren Datenbanken ergänzen
    spalten = {r[1] for r in con.execute("PRAGMA table_info(gesehen)")}
    for spalte, typ in [("ort", "TEXT"), ("url", "TEXT"), ("quelle", "TEXT"),
                        ("score", "INTEGER"), ("beschreibung", "TEXT"),
                        ("remote", "INTEGER")]:
        if spalte not in spalten:
            con.execute(f"ALTER TABLE gesehen ADD COLUMN {spalte} {typ}")

    bekannt = dict(con.execute("SELECT key, url FROM gesehen"))

    neue = 0
    jetzt = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for j in jobs:
        if j.key not in bekannt:
            j.neu = True
            neue += 1
            con.execute(
                "INSERT OR IGNORE INTO gesehen "
                "(key, erster_lauf, titel, firma, ort, url, quelle, "
                "score, beschreibung, remote) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (j.key, jetzt, j.titel, j.firma, j.ort, j.url,
                 j.quelle, j.score, j.beschreibung, int(j.remote)))
        elif j.quelle == "Arbeitsagentur" and bekannt[j.key] != j.url:
            con.execute(
                "UPDATE gesehen SET ort = ?, url = ?, quelle = ?, score = ?, "
                "beschreibung = ?, remote = ? WHERE key = ?",
                (j.ort, j.url, j.quelle, j.score, j.beschreibung,
                 int(j.remote), j.key))
        else:
            con.execute(
                "UPDATE gesehen SET score = ?, beschreibung = CASE "
                "WHEN length(COALESCE(beschreibung, '')) < length(?) "
                "THEN ? ELSE beschreibung END, "
                "remote = MAX(COALESCE(remote, 0), ?) WHERE key = ?",
                (j.score, j.beschreibung, j.beschreibung, int(j.remote), j.key))
    con.commit()
    con.close()
    return neue


def desktop_benachrichtigung(titel: str, text: str):
    """Zeigt eine Desktop-Mitteilung (macOS/Linux; auf Windows still übersprungen)."""
    plattform.benachrichtige(titel, text)


macos_benachrichtigung = desktop_benachrichtigung


# ============================================================
# 4. SCORING
# ============================================================


def enthaelt_wort(kw: str, text: str) -> bool:
    """Prüft auf ganze Wörter/Phrasen statt Substrings.

    Verhindert Fehltreffer wie 'ki' in 'Logistik' oder
    'hunter' in 'Headhunter'.
    """
    return re.search(rf"(?<!\w){re.escape(kw)}(?!\w)", text) is not None


VERNEINUNGEN = ("kein", "keine", "keinen", "keiner", "keinem", "nicht",
                "ohne", "no ", "not ", "without", "zero ")


def ist_verneint(kw: str, text: str) -> bool | None:
    """Prüft, ob Vorkommen von kw verneint sind ("keine Kaltakquise",
    "no cold calling") -- so ein Satz ist für uns ein Plus, kein Minus.

    Gibt True zurück, wenn ALLE Vorkommen von kw verneint sind (Malus soll
    umgedreht werden), False wenn mindestens ein unverneintes Vorkommen
    existiert (normaler Malus bleibt), None wenn kw gar nicht vorkommt.
    """
    treffer = list(re.finditer(rf"(?<!\w){re.escape(kw)}(?!\w)", text))
    if not treffer:
        return None
    for m in treffer:
        vorlauf = text[max(0, m.start() - 25):m.start()]
        if not any(neg in vorlauf for neg in VERNEINUNGEN):
            return False
    return True


trifft_ausschluss = begriffe.trifft_ausschluss


# "Lead" als Vertriebsbegriff (Interessent), nicht als Führungsrolle
_LEAD_FACHBEGRIFF = begriffe.LEAD_FACHBEGRIFF


def alter_in_tagen(wert: str, jetzt: datetime | None = None) -> int | None:
    """Datumswerte und Zeitangaben ohne Offset gelten in der lokalen Zeitzone."""
    try:
        datum = datetime.fromisoformat(wert.replace("Z", "+00:00"))
        tag = datum.astimezone().date() if datum.tzinfo else datum.date()
        return ((jetzt or datetime.now()).astimezone().date() - tag).days
    except (ValueError, AttributeError, OSError, OverflowError):
        return None


def score_job(job: Job, regeln: dict | None = None) -> Job:
    """Bewertet einen Job nach den angegebenen oder aktiven Regeln (0–100, gekappt)."""
    regeln = SCORE_REGELN if regeln is None else regeln
    job.score_treffer = {}
    job.score_beitraege = {}
    if regeln.get("praeferenzen", {}).get("aktiv"):
        return praeferenzen.bewerte(job, regeln, trifft_ausschluss)
    titel_roh = f"{job.titel} {job.firma}"
    voll_roh = f"{titel_roh} {job.beschreibung}"
    titel_text = titel_roh.lower()
    voll_text = voll_roh.lower()
    punkte = 0
    gruende = []

    # Ausschlüsse zuerst (eigene Stellen erhalten nur eine Warnung)
    for bad in regeln["blacklist"]:
        if trifft_ausschluss(bad, voll_text):
            job.score_treffer["blacklist", bad] = "ausschluss"
            if job.behalten:
                gruende.append(f"Ausschluss aufgehoben: '{bad}'")
                continue
            if job.quelle == "Eigene":
                gruende.append(f"Warnung: Ausschluss '{bad}' (eigene Stelle)")
                continue
            job.score = -1
            job.score_gruende = [f"Ausschluss: '{bad}'"]
            return job
    firma_text = (job.firma or "").lower()
    for bad in regeln.get("firmen_blacklist", []):
        if bad and bad.lower() in firma_text:
            job.score_treffer["firmen_blacklist", bad] = "ausschluss"
            if job.behalten:
                gruende.append(f"Firmensperre aufgehoben: '{bad}'")
                continue
            if job.quelle == "Eigene":
                gruende.append(f"Warnung: Firma gesperrt '{bad}' (eigene Stelle)")
                continue
            job.score = -1
            job.score_gruende = [f"Firma gesperrt: '{bad}'"]
            return job

    # Titel-Keywords (nur der beste Treffer zählt, sonst stapeln sich Synonyme)
    titel_treffer = []
    for kw, p in regeln["titel_keywords"].items():
        gefunden = begriffe.trifft(kw, titel_roh)
        if gefunden:
            titel_treffer.append((kw, p, gefunden))
            job.score_treffer["titel_keywords", kw] = p
    best = max(titel_treffer, key=lambda x: x[1], default=None)
    if best:
        punkte += best[1]
        job.score_beitraege["titel_keywords", best[0]] = best[1]
        grund = f"Titel-Match '{best[0]}' (+{best[1]})"
        if best[2].strip().lower() != best[0].strip().lower():
            grund += f", gefunden als {best[2]}"
        gruende.append(grund)

    # Kontext-Keywords (stapeln sich; durchsuchen auch die Beschreibung)
    for kw, p in regeln["text_keywords"].items():
        gefunden = begriffe.trifft(kw, voll_roh)
        if gefunden:
            punkte += p
            job.score_treffer["text_keywords", kw] = p
            job.score_beitraege["text_keywords", kw] = p
            grund = f"Keyword '{kw}' (+{p})"
            if gefunden.strip().lower() != kw.strip().lower():
                grund += f", gefunden als {gefunden}"
            gruende.append(grund)

    # Malus-Keywords (Abwertung, kein Ausschluss) -- verneinte Vorkommen wie
    # "keine Kaltakquise" oder "no cold calling" werden zum Bonus gedreht,
    # statt Stellen zu bestrafen, die explizit das Gegenteil versprechen.
    for kw, p in regeln["malus_keywords"].items():
        verneint = ist_verneint(kw, voll_text)
        if verneint is True:
            bonus = -p
            punkte += bonus
            job.score_treffer["malus_keywords", kw] = bonus
            job.score_beitraege["malus_keywords", kw] = bonus
            gruende.append(f"Verneint '{kw}' -> Bonus (+{bonus})")
        elif verneint is False:
            punkte += p
            job.score_treffer["malus_keywords", kw] = p
            job.score_beitraege["malus_keywords", kw] = p
            gruende.append(f"Malus '{kw}' ({p})")

    # Titel-Malus (nur wenn der Begriff im Stellentitel steht)
    for kw, p in regeln["titel_malus_keywords"].items():
        text = (_LEAD_FACHBEGRIFF.sub(" ", titel_text) if kw == "lead"
                else titel_text)
        if enthaelt_wort(kw, text):
            punkte += p
            job.score_treffer["titel_malus_keywords", kw] = p
            job.score_beitraege["titel_malus_keywords", kw] = p
            gruende.append(f"Titel-Malus '{kw}' ({p})")

    # Remote
    if regeln["remote_bonus"] and (job.remote or enthaelt_wort("remote", voll_text)
            or "home office" in voll_text or "homeoffice" in voll_text):
        punkte += regeln["remote_bonus"]
        job.score_treffer["bonus", "remote_bonus"] = regeln["remote_bonus"]
        job.score_beitraege["bonus", "remote_bonus"] = regeln["remote_bonus"]
        gruende.append(f"Remote (+{regeln['remote_bonus']})")

    # Standort (Leipzig, Leipziger Land, Halle, Schkeuditz & Umgebung -
    # zählt genauso viel wie Remote)
    ort_text = (job.ort or "").lower()
    lokal_treffer = next(
        (o for o in regeln["lokale_orte"] if o in ort_text), None)
    if lokal_treffer and regeln["lokal_bonus"]:
        punkte += regeln["lokal_bonus"]
        job.score_treffer["bonus", "lokal_bonus"] = regeln["lokal_bonus"]
        job.score_beitraege["bonus", "lokal_bonus"] = regeln["lokal_bonus"]
        gruende.append(f"Lokal: {lokal_treffer.title()} (+{regeln['lokal_bonus']})")

    # Kalenderdaten und Zeitstempel auf denselben lokalen Tag beziehen.
    alter = alter_in_tagen(job.veroeffentlicht)
    frist = regeln["frische_tage"]
    if alter is None:
        if job.quelle == "Eigene":
            gruende.append("Veröffentlichung unbekannt, kein Frischebonus")
    elif alter < 0:
        gruende.append("Veröffentlichung in der Zukunft, bitte Datum prüfen")
    elif alter < frist:
        maximum = max(0, regeln["frische_bonus_max"])
        bonus = min(maximum, round(maximum * (1 - alter / frist)))
        if bonus > 0:
            punkte += bonus
            job.score_treffer["bonus", "frische_bonus_max"] = bonus
            job.score_beitraege["bonus", "frische_bonus_max"] = bonus
            gruende.append(f"Neu ({alter} Tage, +{bonus})")

    if not regeln["titel_keywords"] and not regeln["text_keywords"]:
        gruende.insert(0, "Vorläufige Bewertung – lege deine Wunschrollen fest.")
    job.score = max(min(punkte, 100), 0)
    job.score_gruende = gruende
    return job


# ============================================================
# 5. AUSGABE
# ============================================================


def schreibe_csv(jobs: list[Job], pfad: str | Path | None = None):
    pfad = pfad if pfad is not None else plattform.arbeits_ordner() / "jobs_ranked.csv"
    with open(pfad, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Neu", "Score", "Titel", "Firma", "Ort", "Remote",
                    "Veröffentlicht", "Gründe", "Link", "Quelle", "Text", "Merkmale"])
        for j in jobs:
            w.writerow(["NEU" if j.neu else "", j.score, j.titel, j.firma,
                        j.ort, "ja" if j.remote else "?",
                        j.veroeffentlicht[:10],
                        " | ".join(j.score_gruende), j.url, j.quelle,
                        "ja" if j.beschreibung else "nein",
                        json.dumps(praeferenzen.job_merkmale(j), ensure_ascii=False)])
    print(f"  CSV geschrieben: {pfad}")


def schreibe_html(jobs: list[Job], pfad: str | Path | None = None):
    pfad = pfad if pfad is not None else plattform.arbeits_ordner() / "jobs_report.html"
    zeilen = []
    for j in jobs:
        farbe = "#1D9E75" if j.score >= 60 else "#BA7517" if j.score >= 35 else "#888"
        neu_badge = ('<span style="background:#185FA5;color:#fff;'
                     'border-radius:12px;padding:2px 8px;font-size:11px;'
                     'font-weight:700">NEU</span>' if j.neu else "")
        zeilen.append(f"""
        <tr>
          <td>{neu_badge}</td>
          <td><span style="background:{farbe};color:#fff;border-radius:12px;
              padding:2px 10px;font-weight:600">{j.score}</span></td>
          <td><a href="{html.escape(j.url)}" target="_blank">
              {html.escape(j.titel)}</a></td>
          <td>{html.escape(j.firma)}</td>
          <td>{html.escape(j.ort)}</td>
          <td>{j.veroeffentlicht[:10]}</td>
          <td style="font-size:12px;color:#666">
              {html.escape(', '.join(j.score_gruende))}</td>
        </tr>""")
    anzahl_neu = sum(1 for j in jobs if j.neu)
    doc = f"""<!doctype html><html lang="de"><head><meta charset="utf-8">
<title>Job Scout Report – {datetime.now():%d.%m.%Y}</title>
<style>
 body{{font-family:system-ui,sans-serif;margin:2rem;max-width:1100px}}
 table{{border-collapse:collapse;width:100%}}
 th,td{{padding:8px 10px;border-bottom:1px solid #ddd;text-align:left;
       vertical-align:top}}
 th{{background:#f5f5f0;position:sticky;top:0}}
 tr:hover{{background:#fafaf5}}
 a{{color:#185FA5;text-decoration:none}} a:hover{{text-decoration:underline}}
</style></head><body>
<h1>Job Scout – {len(jobs)} Treffer, davon {anzahl_neu} NEU
    ({datetime.now():%d.%m.%Y %H:%M})</h1>
<table><thead><tr><th></th><th>Score</th><th>Titel</th><th>Firma</th>
<th>Ort</th><th>Datum</th><th>Bewertungsgründe</th></tr></thead>
<tbody>{''.join(zeilen)}</tbody></table></body></html>"""
    with open(pfad, "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"  HTML-Report geschrieben: {pfad}")


# ============================================================
# 6. MAIN
# ============================================================


def main():
    plattform.arbeits_ordner().mkdir(parents=True, exist_ok=True)
    alle: dict[str, Job] = {ej.key: ej for ej in lade_eigene()}
    hinweis = suchhinweis(PROFIL)
    if hinweis and (any(PROFIL["quellen"].values()) or not alle):
        raise SystemExit(hinweis)
    lade_env()
    print("Job Scout startet...\n")
    q = PROFIL["quellen"]
    suchbegriffe = praeferenzen.suchbegriffe_zusammenfassen(PROFIL["suchbegriffe"])
    remote_gesperrt = bool(praeferenzen.remote_ausschluesse(SCORE_REGELN))
    remote_suche = PROFIL["remote_suche"] and not remote_gesperrt
    if len(suchbegriffe) < len(PROFIL["suchbegriffe"]):
        print(f"Suchprofil: {len(PROFIL['suchbegriffe'])} ähnliche Suchbegriffe zu {len(suchbegriffe)} Abfragen zusammengefasst.")
    if remote_gesperrt:
        print("Suchprofil: Bundesweite Remote-Suche und Himalayas wegen Remote-Ausschluss ausgesetzt.")

    anzahl = len(suchbegriffe)
    geplant = {"arbeitsagentur": anzahl * (2 if remote_suche else 1),
               "adzuna": anzahl * (2 if remote_suche else 1),
               "himalayas": anzahl if not remote_gesperrt else 0, "arbeitnow": 1}
    geplant = {quelle: n for quelle, n in geplant.items() if q.get(quelle) and n}
    abgeschlossen = dict.fromkeys(geplant, 0)

    def fortschritt(quelle):
        abgeschlossen[quelle] += 1
        print(f"[SUCHFORTSCHRITT] {quelle} {abgeschlossen[quelle]}/{geplant[quelle]}", flush=True)

    for quelle, n in geplant.items():
        print(f"[SUCHFORTSCHRITT] {quelle} 0/{n}", flush=True)

    for begriff in suchbegriffe:
        if q.get("arbeitsagentur"):
            print(f"[BA] Suche: '{begriff}' rund um {PROFIL['ort']}...")
            for job in fetch_arbeitsagentur(begriff, PROFIL["ort"],
                                            PROFIL["umkreis_km"]):
                alle.setdefault(job.key, job)
            fortschritt("arbeitsagentur")

            if remote_suche:
                print(f"[BA] Suche: '{begriff}' remote (bundesweit)...")
                for job in fetch_arbeitsagentur(begriff, wo=None,
                                                umkreis=None,
                                                nur_remote=True):
                    vorhanden = alle.setdefault(job.key, job)
                    if (SCORE_REGELN.get("praeferenzen", {}).get("aktiv")
                            and vorhanden.url == job.url and vorhanden.quelle == job.quelle):
                        vorhanden.remote = True
                        vorhanden.arbeitsmodell = "100 % Remote"
                fortschritt("arbeitsagentur")

        if q.get("adzuna"):
            print(f"[Adzuna] Suche: '{begriff}'...")
            for job in fetch_adzuna(begriff, PROFIL["ort"],
                                    PROFIL["umkreis_km"]):
                alle.setdefault(job.key, job)
            fortschritt("adzuna")
            if remote_suche:
                for job in fetch_adzuna(f"{begriff} remote", wo=None,
                                        umkreis_km=None):
                    alle.setdefault(job.key, job)
                fortschritt("adzuna")

        if q.get("himalayas") and not remote_gesperrt:
            print(f"[Himalayas] Suche: '{begriff}'...")
            for job in fetch_himalayas(begriff,
                                       land=PROFIL.get("himalayas_land")):
                alle.setdefault(job.key, job)
            fortschritt("himalayas")

    if q.get("arbeitnow"):
        print("[Arbeitnow] Lade aktuelle Stellen (Filter über Scoring)...")
        for job in fetch_arbeitnow():
            alle.setdefault(job.key, job)
        fortschritt("arbeitnow")

    # LinkedIn läuft nie automatisch mit -- nur wenn Claude vorher manuell
    # linkedin_bridge.py benutzt und linkedin_treffer.json geschrieben hat.
    linkedin_jobs = lade_linkedin_datei()
    if linkedin_jobs:
        print(f"[LinkedIn] {len(linkedin_jobs)} manuell geholte Treffer "
              f"eingelesen...")
        for job in linkedin_jobs:
            alle.setdefault(job.key, job)

    print(f"\n{len(alle)} eindeutige Stellen gefunden. Bewerte...")
    ergaenze_gespeicherte_texte(list(alle.values()))
    behalten = lade_behalten()
    for j in alle.values():
        j.behalten = j.key in behalten
    bewertet = [score_job(j) for j in alle.values()]

    # BA-Beschreibungen nachladen und neu bewerten. Die Suche liefert bei der
    # BA keinen Text, deshalb zählt hier die Rangfolge innerhalb der BA: Gegen
    # Stellen mit Text aus anderen Quellen kämen sie nie in die Top N.
    top_n = PROFIL.get("ba_details_top_n", 0)
    if top_n:
        kandidaten = sorted(
            (j for j in bewertet if j.quelle == "Arbeitsagentur"
             and j.score >= 0 and not j.beschreibung),
            key=lambda j: j.score, reverse=True)[:top_n]
        if kandidaten:
            print(f"Lade Beschreibungen für {len(kandidaten)} "
                  f"BA-Stellen nach...")
            for j in kandidaten:
                if lade_ba_beschreibung(j):
                    score_job(j)  # mit Beschreibung neu bewerten
                time.sleep(0.2)  # API nicht fluten

    relevant = sorted((j for j in bewertet if j.score >= 0),
                      key=lambda j: j.score, reverse=True)
    aussortiert = [j for j in bewertet if j.score < 0]
    if aussortiert:
        print(f"  {len(aussortiert)} Stellen durch Ausschlüsse aussortiert.")

    # Mit Gesehen-Datenbank abgleichen. Aussortierte werden mitgespeichert,
    # damit ihr Text da ist, wenn ein Ausschluss zurückgenommen wird.
    markiere_neue_jobs(relevant + aussortiert)
    anzahl_neu = sum(j.neu for j in relevant)
    print(f"  {anzahl_neu} Stellen sind NEU seit dem letzten Lauf.")

    schreibe_csv(relevant)
    schreibe_csv(aussortiert, AUSSORTIERT_PFAD)
    schreibe_html(relevant)

    import scoring_pruefung
    pruefung = scoring_pruefung.pruefe(bewertet, SCORE_REGELN, score_job)
    print(f"\nScoring-Prüflauf: {len(pruefung['hinweise'])} Hinweise – Details in den Einstellungen.")
    for hinweis in pruefung["hinweise"]:
        print(f"  {hinweis['text']}")

    # Benachrichtigung bei neuen Top-Treffern
    schwelle = PROFIL.get("benachrichtigung_ab_score", 60)
    top_neu = [j for j in relevant if j.neu and j.score >= schwelle]
    if top_neu:
        bester = top_neu[0]
        macos_benachrichtigung(
            f"Job Scout: {len(top_neu)} neue Top-Treffer",
            f"[{bester.score}] {bester.titel[:60]} – {bester.firma[:40]}")

    print("\nTop 5:")
    for j in relevant[:5]:
        marker = " NEU" if j.neu else ""
        print(f"  [{j.score:3d}]{marker} {j.titel} – {j.firma} ({j.ort})")


if __name__ == "__main__":
    main()
