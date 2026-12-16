# Third-Party Notices

JobScout enthält Versatzstücke aus den folgenden Open-Source-Projekten. Alle
stehen unter der **MIT-Lizenz**; die Copyright-Hinweise der Autoren bleiben
erhalten.

## 1. interview-coach-skill

- **Autor:** Noam Segal (© 2026)
- **Lizenz:** MIT
- **Verwendet in:** `skills/interview-coach-cockpitversion/` (Cockpit-Version),
  gestartet über `interview_coach.py` und den Tab `#interview`
- **Übernommen:** Coaching-Skill (`CLAUDE.md` → `SKILL.md`) und der komplette
  `references/`-Ordner; die Referenzdateien sind unverändert
- **Details:** `skills/interview-coach-cockpitversion/ATTRIBUTION.md` und
  `LICENSE` in demselben Ordner

## 2. career-ops

- **Autor:** Santiago Fernández de Valderrama (© 2026)
- **Lizenz:** MIT
- **Verwendet in:**
  - `posting_guard.py` – Python-Port von `posting-guard.mjs`
  - `cv_formulieren.py` – Verb-Drift-Gate (Idea/SCOPE_VERB_STUFEN aus
    `verify-cv-facts.mjs`), gesperrte Claims (`story-provenance-check.mjs`)
  - `pipeline_log.py` – append-only Statusverlauf und Score-Kalibrierung
    (`status-log.tsv`, `calibrate.mjs`, `analyze-patterns.mjs`)

## 3. ai-job-search

- **Autor:** Mads Lorentzen
- **Lizenz:** MIT
- **Verwendet in:** `posting_guard.py` – die ursprüngliche Idee und Logik von
  `tools/posting_guard.py`, über `career-ops` nach Python zurückportiert

---

## MIT License (gemeinsamer Lizenztext)

Copyright (c) 2026 Noam Segal (interview-coach-skill)
Copyright (c) 2026 Santiago Fernández de Valderrama (career-ops)
Copyright (c) Mads Lorentzen (ai-job-search)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
