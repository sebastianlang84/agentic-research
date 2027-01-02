# Plan draft, section C (excerpt)

Excerpt from the draft first committed on 25 November 2026, in German. One paragraph on internal
approvals and one local path were removed; nothing else was changed.

**What this proves and what not.** The draft predates every run. It proposes, for planted defects, to
compare differences between reviewers with the spread between two runs of the same reviewer. It does
not say how ties count, has no headroom filter and no procedure for natural defects. The first
committed version of the concrete stage-2 rule accompanies the results (see `plan.md`).

---

### C. Review

- Frage: Bringt ein Prüfer eines anderen Anbieters mehr? Oder wirken vor allem der frische Kontext
  und die Prüffrage?
- Zuerst billig: alte Prüfläufe auswerten. Wie viele Befunde je Anbieter wurden bestätigt, wie viele
  verworfen? Die Läufe müssen
  aus den Sitzungsverläufen kommen, in denen eine Sitzung Befunde annimmt oder verwirft. Das kostet
  keine Modellaufrufe. Die Daten enthalten aber Störfaktoren: andere Aufgaben, andere Zeit.
- Danach der Versuch mit eingepflanzten Fehlern:
  - Material: 20 echte Änderungen aus den Repos, in jede 1 bis 3 bekannte Fehler eingebaut.
  - Größen, jeweils mit zwei Stufen: Prüfer (Claude oder Codex), Kontext (frisch oder der Verlauf des
    Autors), Prüffrage (allgemein oder gezielt).
  - Maß: Anteil gefundener eingepflanzter Fehler und Anteil falscher Befunde, jeweils pro Token.
  - Zuerst 3 Änderungen in allen 8 Kombinationen, dann hochrechnen. Erwartung: etwa 24 Läufe zu je
    50 bis 100 k Tokens. Das ist ungeprüft und wird mit den ersten drei gemessen.
- Nichts gebracht: Die Unterschiede zwischen den Prüfern sind kleiner als die Streuung zwischen zwei
  Läufen desselben Prüfers.
