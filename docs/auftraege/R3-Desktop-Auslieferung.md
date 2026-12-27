# R3 – Desktop-App installieren, Daten übernehmen und Updates prüfen

[Gesamtplan](../Plan-Produktroadmap-1-5.md) · Als Nächstes · essenziell · Nutzen 5/5 · Aufwand L

**Nutzerziel:** Ich lade das passende Paket herunter, starte JobScout ohne Terminal und sehe nach einem Update meine bisherigen Bewerbungen.

## Ausgangslage und Freigabegrenzen

[T10](T10-Desktop-App.md) liefert bereits ein eigenes Fenster, eingebettetes Python, Einzelinstanz, Paketierung und automatisierte Startprüfungen. Derzeit beschreibt die Anleitung für Bestandsnutzer einen Umzug per Terminal vor dem Erststart. [T9](T9-Datenordner.md) stellt die geprüfte Kopie und die Sicherung vor Versionswechseln bereit.

Zielsysteme sind macOS auf Apple Silicon und Windows x64. Der Quellstart bleibt als eigener Weg verfügbar. Die allgemeine Freigabe erfordert einen vollständig geprüften Download je unterstütztem Zielsystem. Die Verfügbarkeit von Zertifikaten und Geräten ist vor dem Release festzuhalten.

## Umsetzung

### A. Ersten Start und Umzug im Fenster ermöglichen

1. In [desktop/start.py](../../desktop/start.py) nach der Instanzsperre und vor der ersten Anlage von Nutzerdaten zwischen bestehendem Bestand, leerem Ziel und abgebrochenem Umzug unterscheiden. Eine Sperrdatei oder ein Startprotokoll allein gilt nicht als Nutzerbestand.
2. Bei leerem Bestand „Mit leerem Datenordner beginnen“ und „Vorhandene Daten übernehmen“ anbieten. Ordnerauswahl über [plattform.py](../../plattform.py) kapseln. Zuerst Quelle, Ziel, Umfang und benötigten Platz anzeigen. Auf enthaltene persönliche Unterlagen und mögliche Zugangsdaten hinweisen. Das Kopieren beginnt erst nach Auswahl und Bestätigung.
3. [datenverwaltung.migriere](../../datenverwaltung.py) verlangt ein noch nicht existierendes Ziel. Die Reihenfolge von Sperre, Anlage des Zielordners, Versionssicherung und Serverstart darauf abstimmen. Eine stabile, vom Kopiervorgang getrennte Sperre verwenden. Ein vorhandener Bestand bleibt geschützt, auch bei einem zweiten gleichzeitigen Start.
4. Laufendes altes Cockpit und externe Workflows vorab beenden lassen. Während des Kopierens Fortschritt zeigen und Änderungen an der Quelle erkennen. Bei Abbruch, Lesefehler oder zu wenig Platz den Zwischenstand verwerfen und die Quelle erhalten.
5. Nach erfolgreicher Prüfung den neuen Bestand öffnen. Anzahl der Bewerbungen, Lebensläufe und Termine sowie den aktiven Datenordner bestätigen. Bei befülltem Ziel einen getrennten Zielordner oder den bestehenden Bestand anbieten. Die Ordnerwahl muss nach Neustart wieder gelten.
6. In den Einstellungen einen späteren Import ermöglichen, falls der erste Start übersprungen wurde. Vor einem Wechsel sichern, den aktiven Server geordnet beenden und den ausgewählten Bestand beim Neustart laden. R1 beschreibt den Sonderfall einer früher versionierten Tracker-Datei.

### B. Installationspakete für die Weitergabe vorbereiten

1. In [Build](../../desktop/build.py) und [Release-Workflow](../../.github/workflows/release.yml) Testpakete und zur Veröffentlichung bestimmte Pakete unterscheiden. Version, Commit und Prüfergebnis je Paket festhalten.
2. Für macOS Anwendung einschließlich eingebetteter Komponenten signieren, Notarisierung durchführen und das ausgelieferte Paket prüfen. Für Windows die ausgelieferten eigenen ausführbaren Dateien sowie den fertigen Installer signieren und die Signatur nach der Installation prüfen.
3. Zertifikate, Anbieterzugänge und Kosten vor der Beschaffung mit Marc klären. Signierung ausschließlich im autorisierten Release-Ablauf ausführen. Bei fehlender Signatur oder fehlgeschlagener Prüfung die allgemeine Freigabe sperren. Lokale Testpakete eindeutig kennzeichnen.
4. Die [Installationsanleitung](../Installationsguide.md) mit Download, Erststart, Datenübernahme, optionalen Werkzeugen und Rückkehr zur vorherigen Version aktualisieren. Benötigte Zusatzprogramme beim jeweiligen Arbeitsschritt mit passender Anleitung anzeigen.

## Geräteabnahme

Für beide Zielsysteme den tatsächlich heruntergeladenen Kandidaten mit frischem Benutzerkonto ohne separat installiertes Python prüfen. Gerät, Betriebssystemversion, Paketversion, Ergebnis und offene Einschränkungen festhalten.

| Prüffall | Abnahmekriterium |
|---|---|
| Installieren, öffnen, erneut starten, beenden | Ein Fenster, eindeutige Fehlermeldung bei fehlender Laufzeit, sauberer Neustart |
| Quellbestand mit Leerzeichen und Umlauten im Pfad übernehmen | Profil, Tracker, Termine, CV, Bilder und Nachweise funktionieren nach Neustart ohne Zugriff auf den alten Ordner |
| Abbruch, gesperrtes Ziel, voller Datenträger, zweiter Start | Quelle und bestehendes Ziel bleiben verwendbar, Wiederholung gelingt |
| Offline starten, eigene Stelle importieren, danach eine freigegebene externe Quelle prüfen | Lokales Arbeiten möglich, Fehler der Quelle erkennbar, erneuter Suchlauf möglich |
| R2-Unterlagen exportieren, mit und ohne PDF-Werkzeug | PDFs öffnen korrekt oder die App erklärt den fehlenden Schritt und behält den Entwurf |
| Vorversion aktualisieren, Sicherung einspielen, App deinstallieren | Datenstand und Wiederherstellung überprüfbar, persönliche Dateien bleiben erhalten |

[Desktop-Tests](../../tests/test_desktop.py), [Umzugstests](../../tests/test_datenverwaltung.py) und den vorhandenen Pakettest `python desktop/build.py --smoke-test --paket` ergänzen. Externe Suchläufe nur im bewusst gewählten Gerätecheck ausführen. Bei einem fehlgeschlagenen Update das letzte abgenommene Paket und die vorab geprüfte Sicherung verwenden. Keine automatische Rückmigration in einen belegten Ordner.
