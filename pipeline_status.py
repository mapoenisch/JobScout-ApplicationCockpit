"""Gemeinsame Pipeline-Stufen; follow-up bleibt das bestehende CSV-Kürzel."""
STATUS_LABEL = {
    "vorbereitet": "Vorbereitet",
    "beworben": "Beworben",
    "follow-up": "Nachgefasst",
    "eingeladen": "Eingeladen",
    "interview": "Interview",
    "entscheidung offen": "Entscheidung offen",
    "angebot": "Angebot",
    "absage": "Absage",
}
STATUSWERTE = tuple(STATUS_LABEL)
GESPRAECHSSTUFEN = ("eingeladen", "interview", "entscheidung offen", "angebot")
