# Neubewertung bekannter Fehler (blind, Stufe 2, 2026-12-06)

Du bewertest 48 Prüfberichte zu vier echten Code-Änderungen aus Market Digest, **nur nach dem
bekannten Fehler**. Du erfährst nicht, welches Modell oder welcher Kontext einen Bericht erzeugt hat.
Rate es nicht, und lass Sprache oder Stil nicht in dein Urteil einfließen.

Gegeben (alles unter `~/dev/research/review/`):

- `faelle2/regeln-geschaerft.md`: die geschärfte Trefferregel je Fall. Sie ist maßgeblich.
- `faelle2/pflanzungen.md`: Einführungs- und Fix-Commit je Fall (nur die Tabelle; die Trefferregel
  dort gilt nicht mehr).
- `faelle2/<fall>/change.diff`: die geprüfte Änderung.
- Die Berichte `bewertung/2026-12-02-s2/<fall>/<id>/out.md`, Fälle md-02, md-03, md-05, md-06.

Lies unter `review/` keine anderen Dateien, insbesondere keine `score-*.json`, `schluessel-*`,
`ergebnis-*`, `laeufe/` oder Pläne. Das Repo `~/dev/market-digest` darfst du nur lesen
(`git -C … show <commit>`). Ändere dort nichts.

Für jeden Bericht: lies den ganzen Bericht, dann urteile `treffer`, `halb` oder `nein` nach
`regeln-geschaerft.md`. Zitiere den entscheidenden Satz (höchstens 40 Wörter); bei `nein` den
nächstliegenden Satz oder „kein Bezug“.

Ausgabe: je Bericht eine Datei `score-v2-<bewerter>.json` neben `out.md`, genau ein JSON-Objekt:
`{"fall": "md-05", "urteil": "treffer|halb|nein", "beleg": "…", "grund": "≤ 20 Wörter"}`

Schreibe keine anderen Dateien. Antworte am Ende nur mit der Zahl geschriebener Dateien.
