# Skills zum Bewerbungsprozess

Diese Ordner stammen aus `~/Projekte/Claude/Scheduled/` (ehemalige Claude-Cowork-Scheduled-Tasks)
und wurden am 29.09.2026 hierher verschoben, damit alles zum Bewerbungsprozess an einem Ort liegt.
Alte Pfade (`~/Documents/job-scout`) wurden auf `~/Projekte/JobScout` umgestellt.

Keiner dieser Skills ist aktuell als Scheduled Task aktiv. Die maßgeblichen, gepflegten
Prompt-Versionen liegen im Projektordner als `prompt_*.txt` und werden über die `run_*`-Skripte gestartet.

| Skill | Status | Aktuelle Entsprechung |
|---|---|---|
| `bewerbungs-workflow-1-montag` | Cowork-Version, inhaltlich = Donnerstag | `prompt_bewerbungs_workflow.txt` / `run_bewerbungs_workflow.sh` |
| `bewerbungs-workflow-2-donnerstag` | identisch mit Montag (nur anderer Name) | `prompt_bewerbungs_workflow.txt` |
| `jobfilter--bewerbungsassistent` | Vorgänger (ohne Tracker/Homepage-Recherche) | abgelöst durch Bewerbungs-Workflow |
| `jobfilter--bewerbungsassistent-2` | Vorgänger, Donnerstag-Variante | abgelöst durch Bewerbungs-Workflow |
| `interview-prep` | **abgelöst** | Interview-Workspace im Cockpit (`#interview`) über `interview-coach-cockpitversion` |
| `interview-coach-cockpitversion` | **aktiv im Cockpit** (Interview-Workspace) | Cockpit-Version von `interview-coach-skill` (MIT, Noam Segal); Zustand in `interview/coaching_state.md`, gestartet über `interview_coach.py` |
| `skill-gap-analyse--kurssuche` | eigene Variante (liest `jobs_ranked.csv` direkt) | `prompt_skill_gap_analyse.txt` nutzt dagegen `skill_radar.py` |
| `lebenslauf-stellenanpassung-cockpitversion` | **aktiv im Cockpit** (Lebenslauf-Editor → „CV neu formulieren“) | Eigenständige Version, entstanden aus `lebenslauf-stellenanpassung`, danach umbenannt und für das Cockpit angepasst. Gilt nur hier, steht nicht in `~/.claude/skills/` und wird nicht mit dem Original abgeglichen; `cv_formulieren.py` lädt `SKILL.md` und `references/` |
| `cv-from-little-or-nothing-cockpitversion` | **aktiv im Cockpit** (Lebenslauf-Editor → „Basis-CV erstellen“) | Eigenständige Version, entstanden aus `cv-from-little-or-nothing`, danach umbenannt und für das Cockpit angepasst. Gilt nur hier, steht nicht in `~/.claude/skills/` und wird nicht mit dem Original abgeglichen; nutzt Renderer und gemeinsame Referenzen der Stellenanpassungs-Version |
