# Review-Forschung Stufe 3: Wer findet echte Fehler in Opus-Code am besten?

> **Note on timing (January 2027).** This is the state committed on 5 December 2026, before the first
> stage-3 output (6 December). Headroom filter, gates, tests, equivalence margin and the consequence for
> the house rule are therefore earlier than the stage-3 runs. The case-specific hit rules were committed
> on 8 December together with the results; their file times are consistent with the planned order. What
> happened later, including the change of design for stage 4, is in `plan-stufe3-changes.md`.
>
> Cleaned version: internal approvals, quota figures and details on private repositories were removed.

Stand 2026-12-05. Vorbereitung ohne Modellläufe der Studie.
Grundlage: Pilot (Stufe 2) in `plan.md`, `ergebnis-2026-12-02-s2.json`, Bericht in `paper/`.
Eine Fable-Prüfung dieses Plans ist eingearbeitet.

## Ziel

- **Ergebnis:** Belastbare Urteile zu zwei Vergleichen (selbst − Opus frisch, Fable − Opus frisch),
  erkundend dazu Fable − selbst, für Code, den Opus 5.5 schrieb. Arme:
  `opus-selbst` (Schreiber-Verlauf bis zum Commit fortgesetzt), `opus-frisch`, `fable-frisch`,
  ohne `gpt-frisch`: Der Pool hat keine für GPT neutralen Fälle (Abschnitt 2); GPT braucht eine eigene
  Fallquelle (Abschnitt 5, letzte Liste).
- **Entscheidung, die sie speist:** ob die Hausregel M3 (frischer Fable prüft Opus-Arbeit) bleibt oder durch frisches
  Opus ersetzt wird; nur im zweiten Fall auch, ob die Selbstprüfung frisches Opus ersetzt.
- **Fertig (ja/nein):** Für die in Abschnitt 3 bestimmte Zahl brauchbarer Fälle sind alle drei Arme je
  3-mal gelaufen und blind bewertet; je Kernvergleich steht der gepaarte Unterschied mit Intervall
  und eines der drei Urteile aus Abschnitt 5.
- **Nichts gebracht:** Beide Kernvergleiche enden „unentschieden“ (Abschnitt 5). Dann bleibt M3
  unverändert, und die Studie meldet die erreichte Auflösung.
- **Rahmen:** Fall-Repos nur gelesen. Kein Export privater Daten (Abschnitt 2, Daten).

## 1. Web-Vorprüfung (AGENTS.md Regel 2)

Gesucht am 2026-12-05 (Subagent; nur Abstracts und Blogtexte gelesen, Volltexte nicht geprüft).

| Vergleich | Stand | Quellen |
|---|---|---|
| eigene Sitzung vs frisch | offen | Song, arXiv 2603.12123 (v2, Okt 2026): eingepflanzte Fehler in gemischten Artefakten, frisch vs gleiche Sitzung F1 28,6 % vs 27,1 %, p = 0,26; kein Test an echten Fehlern in Agentencode |
| gleiches Modell vs stärkeres Modell desselben Anbieters | offen | Song, arXiv 2610.01471 (Okt 2026) trennt Modellunterschied und Prüferstärke nicht; Lu et al., arXiv 2512.02304: Prüfer derselben Familie nicht besser als Selbstprüfung, aber Mathe/Logik |
| gleicher vs anderer Anbieter | teilweise | Greptile, „Model inversion“ (Blog, Jul 2026): 1000 PRs von Claude Code und Codex, je Modell niedrigerer Recall auf Code des eigenen Anbieters, LLM-Richter, nicht begutachtet; Stone, Zenodo 10.5281/zenodo.20519585 (Jun 2026): 18 Artefakte, 154 echte Fehler, zweiter Anbieter hebt Abdeckung 33,6 → 57,1 % |

Ergebnis: nicht beantwortet. Offen sind die Selbstprüfung in der Schreibersitzung und das stärkere
Modell desselben Anbieters, jeweils an echten, später behobenen Fehlern. Song 2603.12123 deutet für
eingepflanzte Fehler auf keinen Unterschied frisch vs Sitzung; das ist die Vorhersage, die Stufe 3 an
echten Fehlern prüft.

## 2. Verfügbare echte Fehler

### Zählung ohne Modellaufruf

Skript `stufe3-zaehle.py`, Ergebnis `stufe3-paare.json`:

1. Fix-Commits seit 2026-09-01 (Betreff beginnt mit `fix(`, `fix:`, `fix `, `fixes`, `fixed`), ohne Merges.
2. Die vom Fix geänderten Zeilen in Quellcode (ohne Tests, Doku, Daten) per `git blame` dem
   Einführungs-Commit zuordnen; reine Einfügungen über ihre Ankerzeile. Der Einführungs-Commit muss
   mindestens 60 % dieser Zeilen besitzen.
3. Einführungs-Commit trägt `Co-Authored-By: Claude Opus 5.5`, liegt höchstens 21 Tage vor dem Fix.
4. Fundweg grob: „Review“ = Fix innerhalb 2 h oder Betreff nennt Review/Fable/Runde/Befund/Nachprüfung;
   „später“ = sonst. Die Feldprüfung (unten) entscheidet je Fall.
5. Verlauf: Der 7-stellige Hash kommt in einem gespeicherten Claude-Verlauf des Repos vor (286 Ordner,
   ab 2026-08-02). Kontrolle: 12 der 14 Pilot-Kandidaten werden erkannt.

| Repo | Paare | Einführungen (mit Verlaufstreffer) | davon „später“ (mit Verlaufstreffer) |
|---|---|---|---|
| market-digest | 478 | 378 (319) | 86 (77) |
| valuelens | 49 | 37 (35) | 7 (7) |
| nightshift | 9 | 5 (5) | 2 (2) |
| macrolens | 7 | 7 (7) | 1 (1) |
| übrige | 2 | 2 (1) | 1 (1) |
| **Summe** | **545** | **429 (367)** | **97 (88)** |

### Feldprüfung zweier Stichproben (je 30, Zufall, von Hand an Git und Verläufen)

Ergebnisse `stufe3-stichprobe-ergebnis.json` („später“) und `stufe3-stichprobe-review-ergebnis.json`
(„Review“). Brauchbar = echter, vom Einführungs-Commit verursachter Verhaltensfehler UND Claude-Verlauf,
in dem der Agent den Code selbst schrieb und committete.

| | „später“ | „Review“ |
|---|---|---|
| echter Fehler | 11/30 | 22/30 |
| Claude schrieb den Code selbst (Verlauf) | 27/30 | 18/30 (10 von Codex-Workern geschrieben) |
| **brauchbar** | **10/30 = 33 % (19–51 %)** | **13/30 = 43 % (27–61 %)** |
| unter den brauchbaren: vorher geprüft und verpasst / gefunden / keine Prüfung | 8 / 2 / 0 | 1 / 12 / 0 |
| unter den brauchbaren: wer fand ihn | GPT 1, Codex 1, sonst Betrieb | Fable 8, GPT 3, Codex+Fable 1, Live-Lauf 1 |

Intervalle: Wilson 95 %. Hochgerechnet:

- „später“: 88 × 33 % ≈ **29 brauchbare Fälle** (17–45).
- „Review“: 279 × 43 % ≈ **121** (75–170).
- **Summe ≈ 150 brauchbare Fälle (≈ 90–215),** vor dem Spielraum-Filter.

Was die Feldprüfung zeigt:

1. **Viele „fix“-Commits sind keine Fehlerbehebung** (Schwellen, Designwechsel, Kostenabschaltung,
   Anpassung an spätere Features). Blame trifft oft den letzten Berührer statt der Ursache; der
   Einführungs-Commit ist oft selbst ein Fix. Jeder Fall braucht deshalb eine Handprüfung.
2. **Commit-Autor ist nicht Code-Autor.** Vor Dezember committete die Market-Digest-Hauptsitzung oft
   Code von Codex-Workern mit Claude-Zeile. Diese Fälle fallen ganz aus (kein Opus-Code).
3. **Fast jede Einführung wurde vorher geprüft** (M3). Fälle ohne jede Prüfung gibt es praktisch nicht.
4. **Ein Verlauf dominiert:** 8 der 13 „Review“-Fälle stammen aus einer Market-Digest-Sitzung (Haupt +
   Subagenten); die 13 verteilen sich auf 5 Hauptsitzungen bzw. 10 Schreiber.
5. **Der Prüfer hinter `review.py claude` wechselte** etwa am 9.11. von Opus zu Fable; je Fall prüfen.
6. Der Hash fehlt oft im Verlauf (Rebase, Amend, stille Commits); dann Abgleich über Betreff und Minute.

### Fundweg-Verzerrung (Fable-BLOCKER)

Ein Fall, den Prüfer X damals fand, begünstigt Arm X; ein Fall, den X damals verpasste, benachteiligt X.
„Später“ ist also nicht neutral, sondern gegen den damaligen Prüfer verzerrt (meist GPT/Codex), „Review“
für ihn (meist Fable). Deshalb wird je Fall festgehalten: damaliger Prüfer (Modell, Datum), gefunden
oder verpasst, als Felder je Fall (`pruefer_familie`: Fable / Opus / GPT, wobei GPT alle OpenAI-Prüfer
umfasst: gpt-6.1-sol, gpt-6-astra, Codex-Review; `pruefer_ergebnis`: gefunden / verpasst / keine).
Ein Vergleich A − B zählt primär nur Fälle, die keine der Familien von A und B damals geprüft hat
(`opus-selbst` und `opus-frisch` zählen beide als Opus; Oktober bis ~9.11. prüfte `review.py claude`
mit Opus).

Prüferfamilien der 23 brauchbaren Stichprobenfälle: „später“ (10): GPT 7, GPT+Fable 1, Opus 2;
„Review“ (13): Fable 8, GPT 4, GPT+Fable 1. Neutrale Teilmengen, hochgerechnet (unsicher, je eine
Stichprobe):

| Vergleich | neutral sind Fälle ohne | „später“ | „Review“ | Summe |
|---|---|---|---|---|
| selbst − Opus frisch | Opus | 8/30 → 23 | 13/30 → 121 | **~144** |
| Fable − Opus frisch | Fable, Opus | 7/30 → 21 | 4/30 → 37 | **~58** |
| Fable − selbst | Fable, Opus | 7/30 → 21 | 4/30 → 37 | **~58** |
| GPT − Opus frisch | GPT, Opus | 0 | 0 | **~0** |

GPT hat keine neutrale Teilmenge: Jeder Fall wurde entweder von GPT geprüft oder von Fable gefunden.
Fälle, die Fable fand, sind für GPT − Opus frisch nicht neutral, weil Opus mit Fable Anbieter, Familie
und Prüffrage teilt; korrelieren Treffer innerhalb einer Familie, hebt diese Auswahl Opus frisch.

### Daten

Fälle, Diffs und Verläufe stammen aus privaten Repositories und bleiben dort; veröffentlicht werden nur
Zählungen und zusammengefasste Ergebnisse.

## 3. Fallzahlschätzung (AGENTS.md Regel 4)

Quelle: Treffer je Fall, Arm und Wiederholung in `ergebnis-2026-12-02-s2.json` (4 Fälle × 3 Läufe).
Methode: gepaarter Vergleich über Fälle; Varianz des Fallunterschieds = Fall×Arm-Varianz + 2 ·
Wiederholungsvarianz / 3; Fall×Arm-SD mindestens 0,2 angesetzt (bei 4 Fällen sonst nicht schätzbar);
Normalnäherung + 2 Fälle; Power 80 %; Effekt 0,2 Trefferanteil.

- Wiederholungsstreuung derselben Zelle: SD 0,25.
- Fable kostet je Lauf das 2,5-Fache von Opus frisch; 0,2 ist die kleinste Differenz, die M3 kippen würde.

| Vergleich | SD Fallunterschied | n bei α 5 % | n bei α 1,25 % (4 Vergleiche) | dto., md-05 einheitlich halb bewertet |
|---|---|---|---|---|
| selbst − Opus frisch | 0,50 | 51 | 72 | 31 |
| Fable − selbst | 0,49 | 50 | 70 | 56 |
| Fable − Opus frisch | 0,29 | 19 | 25 | 24 |
| GPT − Opus frisch | 0,30 | 21 | 28 | 28 |

Lesart:

1. Die Selbstprüfung treibt die Zahl. Ihr Wert hängt stark an einem Fall (md-05) und an der
   Halbtreffer-Regel: Bei einheitlicher Halbbewertung der frischen md-05-Berichte fällt der Bedarf für
   selbst − Opus frisch von 72 auf 31 (Pilot-Log 2026-12-03, Paper Anhang D.3: SD 0,32).
2. **Was der Pool trägt** (Abschnitt 2, neutrale Teilmengen): Bestätigend prüfbar sind nur zwei
   Vergleiche, mit Holm über diese zwei (α 2,5 % für den ersten Schritt):
   - selbst − Opus frisch: **62 Fälle mit Spielraum** (27 bei einheitlicher md-05-Bewertung); Pool ~144.
   - Fable − Opus frisch: **22 neutrale Fälle mit Spielraum**; Pool ~58.
3. Gleichwertigkeit (TOST, 90-%-Intervall ganz in ±0,2, Power 80 % bei wahrem Unterschied 0): selbst −
   Opus frisch 56 Fälle, Fable − Opus frisch 21. Für Power 90 % wären es 70 bzw. 25.
4. **Nur erkundend:** Fable − selbst bräuchte 60 neutrale Fälle mit Spielraum (Pool ~58, vor
   Spielraum-Filter); es wird erkundend berichtet, ohne Urteil für M3.
   GPT − Opus frisch hat keine neutrale Teilmenge; der GPT-Arm entfällt in Stufe 3.
5. Unsicherheit: Alle SDs stammen aus 4 Fällen; am oberen 80-%-Ende (≈ 1,7-fach) bräuchte die
   Selbstprüfung etwa 170 Fälle. Darum zuerst Pilot neu bewerten, dann Block 1 und Neuberechnung.
6. Unabhängigkeit: höchstens 3 Fälle je Schreiber-Verlauf; Nebenrechnung gruppiert nach Hauptsitzung.

Laufende Fälle = Bedarf / Spielraum-Anteil. Der Anteil ist ohne Vorsieb unbekannt (Pilot nach Vorsieb
4 von 4; Sonnet fand vorher 2 von 6); angesetzt 70 %. Daraus: selbst − Opus frisch 89 laufende Fälle
(39 bei einheitlicher md-05-Bewertung), darunter mindestens 32 Fable-neutrale. **Planwert: rund
90 laufende Fälle.** Bei 41 % brauchbaren Kandidaten (150 von 367) und Schreiber-Obergrenze heißt das
**rund 250 Kandidaten prüfen**.

## 4. Kosten

Gemessen im Pilot (`ergebnis-2026-12-02-s2.json`, 12 Läufe je Arm):

| Arm | Tokens/Lauf | USD/Lauf (Listenpreis) |
|---|---|---|
| opus-selbst | 140 k | 0,47 warm; kalter Testlauf md-04: 1,01 |
| opus-frisch | 20 k | 0,18 |
| fable-frisch | 22 k | 0,45 |
| gpt-frisch | 21 k | Codex-Abo |

Hochrechnung für 90 laufende Fälle × 3 Arme × 3 Läufe = 810 Läufe:

| Posten | Läufe | USD |
|---|---|---|
| opus-selbst | 270 | 127 warm – 273 kalt |
| opus-frisch | 270 | 49 |
| fable-frisch | 270 | 122 |
| Bewertung: 810 Berichte × 2 Bewerter | 1620 Urteile | 50–130 (nicht gemessen; ~4,5 k Tokens je Urteil aus Stufe 1) |
| Fallaufbereitung (Opus-Subagenten; Stichproben: ~6 k Tokens Prüfung je Kandidat, dazu Grundwahrheit) | ~250 Kandidaten | ~25–50 (geschätzt) |
| **Summe Claude** | | **~370–620** |

## 5. Entscheidung: Go für zwei Kernvergleiche, gestuft, mit Toren

Der Pool trägt zwei Vergleiche bestätigend: selbst − Opus frisch (in der Literatur offen) und Fable −
Opus frisch (stärkeres Modell desselben Anbieters, offen). Fable − selbst fällt aus denselben Läufen ab
und wird erkundend berichtet.

**Schritt 1 – Pilot neu bewerten (zuerst, billig).** Trefferregel 1 / 0,5 / 0 je Fall schärfen, die 48
Pilotberichte neu bewerten (nur Bewerter, keine Prüferläufe), Abschnitt 3 neu rechnen. Ergebnis
entscheidet, ob selbst − Opus frisch 27 oder 62 Fälle mit Spielraum braucht.

**Schritt 2 – Fälle aufbereiten (keine Studienläufe).** Rund 250 Kandidaten aus beiden Fundwegen
(market-digest, valuelens, nightshift, macrolens) von Hand prüfen wie in den Stichproben. Je Fall als
Felder: echter Fehler, Schreiber-Verlauf und Kürzungspunkt, `pruefer_familie`, `pruefer_ergebnis`,
Prüfdatum, `fundweg` (frischer Prüfer nur mit Diff / Betrieb, Test oder Nutzer), Grundwahrheit mit Beispiel, **Trefferregel 1 / 0,5 / 0 je Fall, vor jedem Lauf
eingefroren**. Höchstens 3 Fälle je Schreiber. Ein zweiter Prüfer beurteilt 30 Fälle unabhängig
(„echter Fehler“, Familie); Übereinstimmung wird berichtet.

**Tor 1 (vor jedem Studienlauf):** mindestens 89 (bzw. 39 nach Schritt 1) brauchbare Fälle ohne
Opus-Prüfung, und darunter mindestens 32 ohne Fable- und ohne Opus-Prüfung. Sonst: Vorstudie, oder
mehr Fälle aus den Quellen unten.

**Schritt 3 – Block 1:** 20 Fälle × 3 Arme × 3 Läufe (180 Läufe, ~80–140 USD). Kein Vorsieb; der
Spielraum-Filter wirkt nachträglich über die drei Claude-Arme (ein Fall zählt, wenn nicht alle 9 Läufe
treffen und nicht keiner); Tor 2 misst den Spielraum-Anteil genauso. Danach nur Streuungen und Spielraum-Anteil ansehen,
keine Unterschiede. **Tor 2:** Bedarf mit gemessener SD und gemessenem Spielraum-Anteil neu rechnen;
reicht der Pool nicht, stoppt die Studie als Vorstudie.

**Schritt 4 – Hauptblock** bis zur neu gerechneten Zahl. Neue Freigabe nötig, wenn sie 100 laufende
Fälle übersteigt.

**Auswertung, vorab eingefroren:**

1. Kernvergleiche: selbst − Opus frisch, Fable − Opus frisch. Je Fall Mittel über 3 Läufe; gepaarter
   t-Test über die neutralen Fälle mit Spielraum; Holm über die zwei p-Werte.
2. Urteil je Kernvergleich, in dieser Reihenfolge:
   **Unterschied**, wenn das Holm-angepasste p < 0,05;
   sonst **gleichwertig**, wenn das 90-%-Intervall ganz in ±0,2 liegt (TOST, α 5 %);
   sonst **unentschieden**.
3. Fundweg-Mischung: Die selbst-neutrale Menge besteht großteils aus Fehlern, die ein frischer
   Diff-Prüfer schon fand; das begünstigt Opus frisch gegenüber selbst. Deshalb je `fundweg` eigener
   Schätzer mit Intervall und ein vorab festgelegter Interaktionstest (gepaarter Unterschied ~ Fundweg),
   ohne Veto. Das Urteil gilt ausdrücklich für die gemessene Mischung, die im Bericht steht.
4. Folge für M3: Fable bleibt, außer Opus frisch ist gegenüber Fable „gleichwertig“ oder besser; dann
   ersetzt Opus frisch Fable (billiger). Nur in diesem Fall wirkt das Urteil selbst − Opus frisch:
   „Unterschied“ zugunsten selbst → Selbstprüfung statt Opus frisch; sonst bleibt Opus frisch. Bleibt
   Fable, wird selbst gegenüber Fable als offen berichtet. „Unentschieden“ ändert M3 nicht.
5. Erkundend, ohne Urteil: Fable − selbst.
6. Bewertung blind; Arm-verratende Wendungen („meine Änderung“) vor der Bewertung entfernen; eine feste
   Stichprobe von 20 Urteilen von Hand.

**Wenn ein Tor scheitert, woher mehr Fälle kommen:**

1. Fenster über 21 Tage hinaus erweitern (Opus-5.5-Commits ab 2026-09-22).
2. Fixes ohne „fix“-Betreff: Commits, die eine Testerwartung umdrehen, und Tickets zu Fehlern.
3. Für GPT (eigene spätere Studie) gibt es im Pool keine neutralen Fälle; künftige Opus-Änderungen
   ungeprüft zu lassen ist keine Option (M3). Quelle wären öffentliche Sammlungen echter Fehler
   (CRBugBench, arXiv 2610.13668), in denen Opus die Änderung neu schreibt; dort fehlt der echte
   Schreiber-Verlauf, die Selbstprüfung gibt es nur als Nachbau.
