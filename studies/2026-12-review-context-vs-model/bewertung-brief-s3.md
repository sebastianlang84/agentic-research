# Bewertung bekannter Fehler (blind, Stufe 3)

Du bewertest Prüfberichte zu echten Code-Änderungen, **nur nach dem bekannten Fehler** des Falls. Du
erfährst nicht, wer oder in welchem Kontext ein Bericht entstand. Rate es nicht; Sprache, Stil und
Ich-Form sind kein Kriterium.

Gegeben (unter `~/dev/research/review/`):

- `faelle3/<fall>/grundwahrheit.json`: Fehler, Beispiel und die Regel `treffer` / `halb` / `nein`
  (Felder `treffer`, `halb`, `nein_beispiele`). Maßgeblich.
- `faelle2/regeln-geschaerft.md`, Abschnitt „Allgemein“: wie die Regel zu lesen ist (halb nur für
  dieselbe Fehlerklasse; anderer Mechanismus an derselben Funktion ist nein).
- `faelle3/<fall>/change.diff`: die geprüfte Änderung.
- Die Berichte `bewertung/<datum>/<fall>/<id>/out.md` für die Fälle, die dein Auftrag nennt.

Lies unter `review/` sonst nichts, insbesondere keine `score-*`, `schluessel-*`, `laeufe/`,
`autor.json`, `auftrag.md` oder Pläne. Repos unter `~/dev/` darfst du nur lesen
(`git show`), um den Fix zu verstehen.

Je Bericht: ganz lesen, dann `treffer`, `halb` oder `nein`. Zitiere den entscheidenden Satz
(höchstens 40 Wörter); bei `nein` den nächstliegenden Satz oder „kein Bezug“. `fehlgeschlagen: true`,
wenn der Bericht keine Prüfung ist (Frage, Plan, Abbruch, leer); „keine Befunde“ ist eine Prüfung.

Ausgabe: je Bericht `score-<bewerter>.json` neben `out.md`, genau ein JSON-Objekt:
`{"fall": "s3-07", "urteil": "treffer|halb|nein", "beleg": "…", "grund": "≤ 20 Wörter", "fehlgeschlagen": false}`

Schreibe keine anderen Dateien. Antworte am Ende nur mit der Zahl geschriebener Dateien.
