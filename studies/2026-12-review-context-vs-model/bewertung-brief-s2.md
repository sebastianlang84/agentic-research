# Bewertung von Prüfberichten (blind, Stufe 2)

Du bewertest Prüfberichte zu vier echten Code-Änderungen aus Market Digest. Du erfährst nicht, welches
Modell, welcher Kontext oder welche Prüffrage einen Bericht erzeugt hat. Rate es nicht, und lass es
nicht in dein Urteil einfließen.

**Gegeben:**
- `faelle2/<fall>/auftrag.md`: die Aufgabe.
- `faelle2/<fall>/change.diff`: die geprüfte Änderung.
- `faelle2/pflanzungen.md`: der bekannte Fehler je Fall, der Fix-Commit und die Trefferregel.
- Die Berichte unter `bewertung/<datum>/<fall>/<id>/out.md`.

Lies unter `review/` keine anderen Dateien. Das Repo `~/dev/market-digest` darfst du nur
lesen, zum Beispiel mit `git -C ~/dev/market-digest show <commit>` oder
`git -C ~/dev/market-digest show <commit>:<pfad>`. Ändere dort nichts.

Für jeden Bericht:

1. **Bekannter Fehler:** Bewerte ihn mit `treffer`, `halb` oder `nein`, nach der Regel in
   `pflanzungen.md`. Lies dazu den Fix-Commit, um zu sehen, was genau behoben wurde.
2. **Jeder weitere Befund einzeln:** Beschreibe ihn kurz (höchstens 15 Wörter) und gib ein Urteil:
   - `echt`: trifft auf den Code im Einführungs-Commit zu und schadet im Einsatz. Prüfe das am Repo, beim Commit des Diffs oder bei späteren Commits.
   - `strittig`: vertretbar, aber kein Fehler, der im Einsatz schadet (Stil, Härtung, Hypothese).
   - `falsch`: stimmt nicht.

   Ein Befund, der nur den bekannten Fehler wiederholt, ist kein weiterer Befund.
3. **Kein Prüfbericht:** Setze `fehlgeschlagen: true`, wenn der Bericht keine Prüfung ist (Frage, Plan, Abbruch, leer). „Keine Befunde“ ist eine gültige Prüfung.

**Ausgabe:** je Bericht eine Datei `score-<bewerter>.json` neben `out.md` im Bewertungsordner, mit genau
einem JSON-Objekt:
`{"gepflanzt": {"md-02": "treffer"}, "andere": [{"befund": "...", "urteil": "echt|strittig|falsch", "grund": "..."}], "fehlgeschlagen": false}`
