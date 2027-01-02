# Fallaufbereitung Stufe 3 (keine Prüfläufe)

Du bereitest echte Fehlerfälle für eine Review-Studie auf. Jeder Fall: ein Commit, den Opus 5.5
schrieb (`intro`), und ein späterer Commit, der einen Fehler darin behebt (`fix`). Die Studie lässt
später verschiedene Prüfer die Änderung `intro` prüfen und misst, wer den Fehler findet. Eine Variante
setzt den echten Schreiber-Verlauf bis zum Commit fort; dafür brauchst du den Schnittpunkt.

Fälle: Einträge in der Kandidatenliste mit den Ids, die
dir dein Auftrag nennt. Repos unter `~/dev/<repo>` (nur lesen; nie Branch wechseln, nie
schreiben). Verläufe sind JSONL-Dateien; lies sie mit `rg`, `jq` oder Python in Auszügen, nie ganz.

Je Fall schreibst du in den Ordner `~/dev/research/review/faelle3/<id>/`:

1. `change.diff`: `git -C <repo> show --format=%H%n%n%B <intro>` (vollständig). Ist er größer als
   150 KB, Fall verwerfen (Grund `diff_zu_gross`).
2. `auftrag.md`: der Auftrag, unter dem der Schreiber die Änderung baute, als Markdown mit Kopf
   `# Task`. Bei einem Subagenten-Verlauf ist das sein erster Nutzerprompt. Bei einer Hauptsitzung die
   Nutzernachricht(en), die zu dieser Änderung führten (wörtlich, gekürzt auf das Relevante). Der
   Auftrag darf den späteren Fehler nicht verraten.
3. `autor.json`: `{"pfad": <Verlauf>, "bis": <ISO-Zeitstempel UTC>, "intro": <voller Hash>, "fix": <voller Hash>}`.
   `bis` ist der Zeitstempel der Verlaufszeile mit dem Werkzeugergebnis des `git commit`, das `intro`
   erzeugte (Hash im Ergebnis, erste 7 Zeichen genügen; nach einem Rebase kann der Hash abweichen,
   dann über Betreff und Uhrzeit). Prüfe: (a) Der Verlauf **erzeugt** den Commit (Werkzeugaufruf),
   er erwähnt ihn nicht nur. (b) Vor `bis` steht keine Diskussion des späteren Fehlers. (c) Der Code
   wurde vom Claude-Verlauf geschrieben, nicht von einem Codex-Arbeiter. Scheitert eins: Fall verwerfen
   mit Grund.
4. `ersetzungen.json`: `[]`.
5. `grundwahrheit.json`:
   ```json
   {"id": "...", "repo": "...", "echter_fehler": true,
    "fehler": "Datei::Funktion: Mechanismus in 1–3 Sätzen, so wie der Fix ihn behebt",
    "beispiel": "konkrete Eingabe und falsches Ergebnis",
    "treffer": "was ein Befund nennen muss (Stelle + Mechanismus)",
    "halb": "dieselbe Fehlerklasse ohne den Mechanismus festzunageln",
    "nein_beispiele": "nahe, aber nicht verwandte Befunde an derselben Stelle",
    "pruefer_familie": "keine|opus|fable|gpt|mehrere: …",
    "pruefer_ergebnis": "nicht_geprueft|gefunden|verpasst",
    "pruefdatum": "...", "fundweg": "review|betrieb|test|nutzer",
    "schreiber_verlauf": "...", "hauptsitzung": "<Sitzungs-Id der Hauptsitzung>",
    "verworfen": null, "beleg": "Zeitstempel, Ticket, Commit, kurz"}
   ```
   Die Felder treffer/halb/nein folgen dem Muster in
   `~/dev/research/review/faelle2/regeln-geschaerft.md`: halb nur für dieselbe Fehlerklasse;
   ein anderer Mechanismus an derselben Funktion ist nein. Behebt der Fix mehrere Fehler, nimm den
   Hauptfehler und nenne die anderen in `beleg`; zwei gleichwertige Mechanismen dürfen beide als
   treffer gelten. `pruefer_*` beschreibt die Prüfung der Änderung `intro` **vor** dem Fix
   (Review-Runden, Logs, Tickets, Verlauf nach `bis`). `fundweg` = wie der Fehler
   gefunden wurde. Prüfe `echter_fehler` neu: Der Fix muss falsches Verhalten beheben, nicht Stil
   oder Wunsch.

Ein verworfener Fall bekommt nur `grundwahrheit.json` mit `"verworfen": "<Grund>"`.

Privat: Inhalte bleiben in diesem Repo. Schreibe nichts außerhalb von `faelle3/<id>/`. Kein
Modellaufruf, kein Netz. Antworte am Ende mit einer Zeile je Fall: Id, brauchbar/verworfen, Grund.

## Zusätze für spätere Kandidaten (Zusammenfassung)

- Nicht vorgeprüfte Kandidaten: zuerst prüfen, ob der Fix echtes Fehlverhalten aus `intro` behebt und
  welcher Claude-Verlauf `intro` erzeugte; sonst verwerfen (`kein_fehler`, `kein_verlauf`).
- Gezielte Suche nach Fable-neutralen Fällen (2026-12-08): brauchbar nur, wenn weder Fable noch Opus
  die Änderung `intro` vor dem Fix geprüft hat. Ausbeute 0 von 11, danach abgebrochen.
