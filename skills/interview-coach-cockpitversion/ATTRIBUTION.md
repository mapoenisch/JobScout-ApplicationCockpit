# Herkunft und Lizenz

Dieser Skill ist eine **Cockpit-Version** von **interview-coach-skill** von
**Noam Segal** (MIT-Lizenz, © 2026).

## Was übernommen wurde
- `CLAUDE.md` des Originals → `SKILL.md` (Regeln und Command-Registry),
  ergänzt um den Abschnitt „JobScout-Anbindung“ (gemeinsamer Zustand unter
  `interview/coaching_state.md`, Datenquellen im JobScout-Projektordner).
- Alle Dateien unter `references/` – unverändert übernommen.

## Was diese Version anders macht
- Der gemeinsame Zustand liegt in `interview/coaching_state.md` statt im
  Wurzelverzeichnis.
- Die Cockpit-Anfrage übergibt die bereits analysierte Stellenanzeige,
  Tracker-Daten, Profil und Lebenslauf als Datenblock – der Coach fragt sie
  nicht erneut ab.
- Positionierung, Einwände und Story-Kurzfassungen können per Knopfdruck
  nach `profil.json` zurückfließen.

## Lizenz
MIT – siehe `LICENSE` in diesem Ordner. Die Copyright-Hinweise des Originals
bleiben erhalten. Weitere Angaben: `THIRD_PARTY_NOTICES.md` im Projektordner.
