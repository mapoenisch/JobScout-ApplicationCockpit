# R5 · Lokaler Vergleich des Stellenimports

[Auftrag und Entscheidungskriterien](../../docs/auftraege/R5-Browser-Import-validieren.md)

## Für die Moderation

1. Plane fünf getrennte Sitzungen. Frage vorab nach der Häufigkeit externer Funde, verwendeten Browsern und aufwendigen Feldern. Verwende P1 bis P5 in dieser Reihenfolge. Erhebe ausschließlich die anonymen Testwerte. Namen, Konten und echte Anzeigen werden nicht benötigt.
2. Starte im Projektordner pro Person einmal `python3 tests/importstudie/start.py 1` (Windows: `py -3 tests/importstudie/start.py 1`). Ersetze die Zahl durch die jeweilige Nummer. Öffne den ausgegebenen lokalen Link in einem frischen privaten Fenster. Lass die Person ausschließlich mit den sechs eingeblendeten Anzeigen arbeiten.
3. Der Server verwendet einen leeren temporären Ordner und einen freien lokalen Port. Der normale Import prüft und speichert jeden Datensatz. Bei Weg B simuliert der Versuch die Erkennung von Titel, Firma, Ort und Link anhand bekannter Felder. Beide Wege nutzen dieselbe Korrekturansicht. Die Zeit läuft ab „Anzeige öffnen“. Ein korrigiertes Feld zählt einmal. Bei einer falschen Speicherung endet die Aufgabe als Fehler. Bei Abbruch zuerst den Dialog schließen und dann „Aufgabe abbrechen“ wählen.
4. Übernimm nach sechs Aufgaben den Inhalt des Protokollfelds in eine lokale Datei `P1.json` außerhalb des Projekts. Wiederhole die Sitzung mit der nächsten Kennung. Vermeide während des Durchlaufs ein Neuladen, der Zwischenstand lebt im Browserfenster. Mit Strg+C beendest du den Test und entfernst den temporären Bestand.
5. Frage danach, welchen Weg die Person wieder nutzen würde und warum. Notiere häufig korrigierte Felder, verwendete Seiten und die Präferenz anonym getrennt von den Messdateien. Prüfe Dubletten und verworfene Anzeigen in einem zweiten technischen Durchgang. Dafür eine gespeicherte Anzeige erneut öffnen und vor dem Speichern abbrechen. Die Zahl der Stellen muss gleich bleiben.

## Auswerten

```sh
python3 tests/importstudie/auswerten.py P1.json P2.json P3.json P4.json P5.json
```

Die Auswertung verwendet je Weg die mittlere der drei sortierten Zeiten (Median). Wer eine Aufgabe abbricht oder falsch speichert, zählt für diese Person ohne nachgewiesenen Zeitvorteil. Fehler und Abbrüche bleiben in den 15 Aufgaben je Weg enthalten. Die Schwellen für „Prototyp prüfen“ sind mindestens vier vollständige Paare mit mindestens 30 Prozent Gewinn, mindestens 14 korrekte Übernahmen auf B und höchstens so viele falsche Übernahmen wie bei A. Die Entscheidung setzt außerdem voraus, dass externe Stellen für die Befragten relevant sind.

## Technische Vorprüfung

In einem automatisierten Chrome-Durchgang mit den sechs synthetischen Anzeigen ließ sich je Weg dreimal korrekt speichern. Bei A ergänzte der Test jeweils den Link. B erhielt ihn durch die Simulation. Bei der Wiederholung erkannte JobScout die Dublette und ließ sie abgewählt. Nach Abbruch blieben sechs gespeicherte Anzeigen erhalten. Diese Prüfung belegt die Bedienbarkeit des Versuchsaufbaus. Für die Produktentscheidung fehlen die fünf menschlichen Durchläufe. Die reguläre App lädt das Studienskript ausschließlich im separat gestarteten Testprozess.
