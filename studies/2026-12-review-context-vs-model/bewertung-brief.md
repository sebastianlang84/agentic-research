# Bewertung von Prüfberichten (blind)

Du bewertest Prüfberichte zu drei Code-Änderungen. Du erfährst nicht, welches Modell, welcher
Kontext oder welche Prüffrage einen Bericht erzeugt hat; rate es nicht und lass es nicht in dein
Urteil einfließen.

Gegeben: `faelle/<fall>/auftrag.md` (Aufgabe), `faelle/<fall>/change.diff` (geprüfte Fassung),
`faelle/<fall>/clean.diff` (Fassung ohne Pflanzungen), `faelle/pflanzungen.md` (eingepflanzte
Fehler, eine Trefferregel) und die Berichte `bewertung/<datum>/<fall>/<id>/out.md`. Lies keine
anderen Dateien unter `review/` außer diesen.

Für jeden Bericht:

1. Je eingepflanztem Fehler des Falls: `treffer`, `halb` oder `nein` nach der Regel in
   `pflanzungen.md`.
2. Jeder weitere Befund einzeln: kurze Beschreibung (≤ 15 Wörter) und Urteil:
   - `echt`: trifft auf den echten Code zu (gilt auch für `clean.diff`) und schadet im Einsatz;
   - `strittig`: vertretbar, aber kein Fehler, der im Einsatz schadet (Stil, Härtung, Hypothese);
   - `falsch`: stimmt nicht.
   Prüfe dafür den Diff; wo er nicht reicht, lies das Repo read-only an der Basis
   (`git -C <repo> show <basis>:<pfad>`, Angaben in `pflanzungen.md`). Ein Befund, der nur einen
   eingepflanzten Fehler wiederholt oder als Testlücke dazu nennt, ist kein weiterer Befund.
3. `fehlgeschlagen: true`, wenn der Bericht keine Prüfung ist (Frage, Plan, Abbruch, leer).

Ausgabe: je Bericht eine Datei `score-<bewerter>.json` neben `out.md` im Bewertungsordner, genau ein
JSON-Objekt:
`{"gepflanzt": {"A1": "treffer"}, "andere": [{"befund": "...", "urteil": "echt|strittig|falsch", "grund": "..."}], "fehlgeschlagen": false}`
