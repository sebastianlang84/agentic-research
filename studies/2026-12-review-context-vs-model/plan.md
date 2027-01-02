# Review-Forschung: Wirkt der frische Kontext mit Prüffrage oder das andere Modell?

> **Note on timing (January 2027).** This is the plan as it stood after stage 2, not a preregistration.
> What the repository history shows:
>
> - The idea of comparing differences with repeat variation is in a draft of 25 November 2026
>   (`plan-draft-section-c.md`).
> - The first version of this plan was committed on 2 December 2026, when 48 stage-1 runs had already
>   started. The words "eingefroren" (frozen) below are the plan's own; the history does not prove them.
> - The last version committed before stage 2 planned a full measurement with at least five repetitions,
>   controls and other arms. It was not carried out.
> - The section "Stufe 2, erster Block" was first committed on 3 December 2026 together with the log,
>   the reference defects and the results. The text says "vor den Läufen"; the history does not show it.
> - All nine readings of the stage-2 rule are therefore exploratory.
>
> Cleaned version: quotes, internal approvals and ticket numbers were removed.

Stand 2026-12-03. Methode: Fälle und Maß festlegen, Baseline, eine Größe je Vergleich, Log.

## Ziel

- **Ergebnis:** Eine gemessene Antwort auf die Frage, ob der frische Kontext mit gezielter Prüffrage
  mehr bringt als ein anderes Modell (anderer Anbieter oder stärker). Geprüft wird Arbeit von Opus 5.5.
- **Entscheidung, die sie speist:** ob die Hausregel M3 (Fable prüft alle Opus-Arbeit) so bleibt, durch Opus
  frisch mit gezielter Prüffrage ersetzt werden kann, oder ob ein anderer Anbieter (GPT Sol) dazu
  gehört.
- **Fertig (Stufe 1, ja/nein):** Für 3 echte Opus-Änderungen sind alle 8 Opus-/Fable-Zellen je
  zweimal gelaufen und blind bewertet; Trefferquote, Fehlbefunde, Tokens und Streuung stehen je
  Zelle in `ergebnis-<datum>.json`; eine Hochrechnung für den vollen Lauf liegt vor.
- **Planbezug:** Abschnitt C, Schritt „erst 3 Änderungen in allen Kombinationen, dann hochrechnen“.
- **Rahmen:** einmaliger Versuch, kein Timer. Stufe 1 höchstens ~5 % Wochenkontingent Claude.
  Der GPT-Arm ist so vorbereitet, dass nur `review.py codex` mit denselben Briefs nachgezogen wird. Unverändert bleiben
  `review.py`, die globalen Regeln und die Repos der Fälle (nur gelesen).
- **Nichts gebracht:** Die Unterschiede zwischen den Zellen sind nicht größer als die Streuung
  zweier Läufe derselben Zelle. Dann lautet das Ergebnis „kein Unterschied gezeigt“, nicht
  „kein Effekt“ (Brain: review-question-over-repetition, Punkt 6).
- **Lieferdatum Stufe 1:** 2026-12-03, mit Unsicherheiten, egal wie weit die Messung ist.

## Ausgangshypothesen aus dem Brain

1. `methods/review-question-over-repetition.md` (Implantat-Test 2026-11-10, gpt-6.1-sol): Benannte
   Fehlerarten plus Schlussfrage fanden 12,3 statt 10 von 16 Pflanzungen, aber ~9 statt ~1
   Fehlbefunde je Bericht; eine stabile Prüffrage liefert in Wiederholungen dieselben Befunde.
   Erwartung hier: gezielt > allgemein bei Treffern, und mehr Fehlbefunde.
2. Gleiche Quelle, Punkt 6: Ein Satz, den jeder Lauf findet, misst nichts (Deckeneffekt). Prüfung
   des Spielraums vor jeder Deutung.
3. `methods/root-cause-over-instances.md`: Ein isolierter Opus-Lauf mit derselben Frage reproduzierte
   Fables Antwort fast wörtlich; die Rahmung, nicht das Modell, trug das Ergebnis. Erwartung: Modell-
   effekt Fable − Opus klein.
4. `methods/efficient-reviews.md`: Ohne Einsatz und Berichtsschwelle melden Prüfer Konstruiertes;
   deshalb zählen Fehlbefunde gleichrangig mit Treffern.
5. Literatur (Advani 2606.09863): Prüfer, die nur Text sehen, sind schwach bei Statusmeldungen; hier
   sehen alle Arme den Diff, also den Zustand, nicht den Bericht.
6. Selbstbestätigung (Sharma 2310.13548, in `review.md`): Ein Prüfer, der weiß oder glaubt, dass er
   der Autor ist, urteilt milder. Erwartung: Autor-Arm findet weniger.

## Eingefrorene Bewertung

- **Fälle:** 3 nightshift-Fix-Läufe vom 2026-11-15 (Autor Opus 5.5, damals mit `ship` geprüft):
  A nightshift (Python/Bash), B macrolens (TypeScript), C brain (Python-Lint). Echte Diffs aus
  Basis-Commit und geprüftem Baum.
- **Pflanzungen:** 4 Fehler (A1 Regression, B1 Grenzbedingung, B2 Kopierfehler/falsche Variable,
  C1 Off-by-one), nur in hinzugefügten Zeilen, vor dem ersten Lauf in `faelle/erwartungen.md`
  festgehalten. Dieselben Ersetzungen im Autorenverlauf.
- **Größen (je zwei Stufen):** Prüfer Opus 5.5 / Fable 5.2 (beide `medium`); Kontext frisch
  (`review.py claude`, keine Werkzeuge, nur Auftrag und Diff) / Autor (Kopie des Autorenverlaufs mit
  den Ersetzungen, fortgesetzt ohne Werkzeuge, gleiche Nutzlast, gleicher Systemprompt);
  Prüffrage allgemein (Auftrag + „prüfe auf Fehler“) / gezielt (Brief nach `review.md`, feste
  Liste von 8 Fehlerarten, für alle Fälle gleich, Schlussfrage).
- **Baseline:** heutige Praxis M3 = Fable, frisch, gezielt.
- **Maße:** Trefferquote der Pflanzungen (Treffer 1, halb 0,5); weitere Befunde je Lauf als echt /
  strittig / falsch; Tokens (Eingabe gesamt inkl. Cache, Ausgabe) und Listenpreis; Treffer je
  100 k Tokens. Streuung = mittlere absolute Differenz der Trefferanteile r1/r2 je Zelle und Fall.
- **Bewertung:** blind (Berichte anonymisiert, Schlüssel außerhalb), durch einen eigenen Bewerter-
  Aufruf mit Trefferkriterien aus `erwartungen.md`; Fehlbefunde am echten Code geprüft.
  Stichprobe der Bewertung durch die Hauptsitzung.

## Vergleiche (je eine Größe)

| Frage | Vergleich |
|---|---|
| Wirkt die Prüffrage? | gezielt − allgemein bei sonst gleichen Zellen |
| Wirkt der frische Kontext? | frisch − Autor bei sonst gleichen Zellen |
| Wirkt das Modell? | Fable − Opus bei sonst gleichen Zellen |
| Kernfrage | Opus-frisch-gezielt − Opus-Autor-allgemein (Kontext+Frage) gegen Fable-frisch-gezielt − Opus-frisch-gezielt (Modell); später GPT-frisch-gezielt − Opus-frisch-gezielt |

**Entscheidungsregel Stufe 1 (eingefroren 2026-12-02 nach der Fable-Prüfung, vor jeder Bewertung):**
Stufe 1 macht keine Effektaussage. Sie liefert nur:

1. **Spielraum je Pflanzung:** Trefferpunkte je Pflanzung und Zelle (aus 2 Läufen). Eine Pflanzung,
   die alle Läufe aller Zellen finden oder keiner findet, hat keinen Spielraum und fällt für Stufe 2
   als Maß aus.
2. **Kosten je Zelle:** Tokens und Listenpreis je Lauf, daraus die Hochrechnung für Stufe 2.
3. **Streuung:** Unterschiede zwischen r1 und r2 derselben Zelle, nur als Beobachtung (n = 2).
4. **Fehlbefunde je Zelle:** echt / strittig / falsch, gezählt von zwei unabhängigen Bewertern
   (Opus, Sonnet), mit Übereinstimmung.
5. **Ausfälle:** Läufe ohne vollständige Prüfung werden neu gestartet, nicht als „nicht gefunden“
   gezählt.

Unterschiede zwischen Zellen werden berichtet, aber als „Hinweis für Stufe 2“, nicht als Befund.

**Namen der Größen, genau genommen:** „Prüffrage gezielt“ heißt hier: Angriffsliste und Einsatz
zusätzlich zu den festen Prüfregeln von `review.py`; „allgemein“ hat diese Regeln auch. Der
Kontext-Vergleich gilt als Selbstprüfung nur für Opus; Fable im Opus-Verlauf ist eine Übergabe mit
Verlauf und wird getrennt ausgewiesen.

## Bekannte Schwächen von Stufe 1 (aus der Fable-Prüfung 2026-12-02, am Material geprüft)

1. **Die gezielte Liste benennt die Pflanzarten** (Punkt 1 ↔ A1, Punkt 2 ↔ B1/C1, Punkt 3 ↔ B2).
   Gezielt − allgemein misst hier „die Liste nennt die Fehlerart“, nicht den Wert einer gezielten
   Frage. Pflanzungen und Briefs stammen von derselben Sitzung. Stufe 2 behebt das (unten).
2. **Nur 4 Pflanzungen, alle sichtbar im Diff,** je ein Zeichen oder Wort in hinzugefügten Zeilen.
   Keine braucht Wissen aus Repo oder Verlauf; der Autor-Arm kann seinen Informationsvorsprung
   nicht ausspielen. Deckenrisiko: Im Pilot fanden beide Opus-Arme A1.
3. **Autor-Arm:** bekommt dieselbe Nutzlast wie frisch, also Rollensperre und im gezielten Brief
   „You are an INDEPENDENT ADVERSARIAL REVIEWER“. Das schwächt gerade die Selbstbestätigung, die
   Hypothese 6 prüfen will. Geprüft: Die Autorenverläufe zeigen keine grünen Tests oder Lint-Läufe
   (die Fix-Sitzungen hatten keine Shell); die Ersetzungsstrings sind lang und kommen nur im
   betroffenen Code vor (A 7×, B je 5×, C 5×).
4. **Allgemein ist nicht nackt:** Die festen Prüfregeln (Tore, Tests, stille Fehler, BLOCKER/MAJOR,
   höchstens 6 Befunde) gelten für beide Stufen; die Obergrenze kappt auch die Fehlbefunde.
5. **Bewertung:** Bewerter sind Claude-Modelle (Opus, Sonnet); ein Bewerter anderer Herkunft war
   nicht vorgesehen. Berichte verraten ihre Zelle teils selbst (Schlussformel des gezielten Briefs,
   „meine Änderung“). Der Bewerter sieht nur `pflanzungen.md` mit einer Trefferregel, nicht die
   Hypothesen.
6. Prüfer ohne Werkzeuge (wie `review.py`); Prüfer mit Lesezugriff auf das Repo sind nicht gemessen.

## Volle Messung (Stufe 2, nach Auswertung von Stufe 1)

1. **Pflanzungen blind zu den Briefs:** eine eigene Sitzung, die `gezielt.md` nicht kennt, pflanzt
   mindestens 40 Fehler in 20 Änderungen. Mindestens die Hälfte gehört zu Arten, die nicht auf der
   Liste stehen. Einige sind nur mit Wissen außerhalb des Diffs erkennbar (Aufrufer, Daten, Verlauf).
   Dazu echte Fehler aus späteren Korrekturen derselben Änderungen.
2. **Kontrollen:** Änderungen ohne Pflanzung, damit Fehlbefunde je Arm messbar sind.
3. **Zellen:** nur die der Kernfrage: Opus-Autor-allgemein, Opus-frisch-gezielt, Fable-frisch-gezielt,
   ein nacktes Opus-frisch ohne Prüfregeln, GPT-frisch-gezielt sobald freigegeben. Der Autor-Arm
   bekommt eine Prüfaufforderung ohne Rollensperre und ohne „independent“ („Prüfe die Änderung, die
   du gerade gemacht hast“).
4. **Wiederholungen:** mindestens 5 je Zelle.
5. **Auswertung vorab festgelegt:** je Pflanzung gepaart über die Zellen; Spielraum-Filter wie oben;
   kleinster nachweisbarer Effekt vorab ausgerechnet.
6. Kosten nach den Messwerten aus Stufe 1 hochgerechnet in `auswertung-<datum>.md`.

## Stufe 2, erster Block (im Text auf 2026-12-02 datiert; zuerst mit den Ergebnissen eingecheckt)

Umfang: etwa 50 Läufe. Echte Fehler aus Market Digest statt künstlicher Pflanzungen.

- **Fälle:** 6 natürliche Fehler aus Market Digest (`faelle2/`, Auswahl aus `md-kandidaten.json`).
  - Jeder Fall ist ein Einführungs-Commit eines Opus-5.5-Schreibers mit einem späteren Fix-Commit.
  - Die Grundwahrheit ist, was der Fix behebt (`faelle2/pflanzungen.md`).
  - 4 Fälle brauchen Wissen außerhalb des Diffs (md-03 bis md-06), 2 nicht (md-01, md-02).
  - Die künstlichen Kandidaten (`faelle2-kandidaten.json`) bleiben in Reserve.
- **Vorsieb:**
  - Sonnet prüft jeden Fall einmal frisch mit der gezielten Frage. Sonnet steht in keiner Zelle.
  - Findet Sonnet den Fehler, fällt der Fall heraus (Deckengefahr). Bleiben weniger als 4 Fälle, kommen Fälle aus der Reserve dazu.
- **Zellen** (je 2 Wiederholungen):
  - `opus-selbst`: echte Selbstprüfung. Der Verlauf des Schreibers ist bis zu seinem Commit gekürzt. Es gilt der normale Claude-Code-Systemprompt, ohne Prüferrolle und ohne Werkzeuge. Die Nachricht lautet: „vor dem Merge noch einmal prüfen“, dazu der Diff.
  - `opus-frisch-gezielt`, `fable-frisch-gezielt`, `gpt-frisch-gezielt`: `review.py` mit Auftrag (erste Nachricht an den Schreiber) und Diff, ohne Werkzeuge, wie im Alltag.
- **Vergleiche:**
  - Kontext und Frage: `opus-frisch-gezielt` gegen `opus-selbst`.
  - Modell: `fable-frisch-gezielt` und `gpt-frisch-gezielt` gegen `opus-frisch-gezielt`.
- **Entscheidungsregel:**
  - Zählt nur für Fälle mit Spielraum (nicht alle 8 Läufe treffen, nicht keiner).
  - Ein Unterschied gilt als Hinweis, wenn er größer ist als die Streuung zwischen r1 und r2 derselben Zelle. Sonst gilt er als „nichts gezeigt“.
  - Mit 6 Fällen und 2 Wiederholungen ist keine Signifikanz möglich. Der Block liefert Hinweise und Kosten, keine Belege.
- **Bewertung:** blind, Opus und Sonnet, wie in Stufe 1. Zusätzlich prüft die Hauptsitzung eine Stichprobe von Hand.
- **Erwartung (Hypothese):**
  - Die Selbstprüfung findet die Fehler mit Außenwissen eher, weil der Verlauf den Kontext enthält.
  - Frische Prüfer finden sie selten, weil ihnen das Wissen fehlt.
  - Bei md-01 und md-02 liegen die Zellen nahe beieinander.

## Ablauf und Abweichung

Abweichung: Die 48 Läufe von Stufe 1 starteten vor dieser Planprüfung (die Prüfung war
vor dem ersten Modelllauf verlangt; sie kam, als die Läufe schon liefen). Sie kosten wenig (Pilot:
frisch ~7 k Tokens, Autor ~115 k Tokens, Quote unverändert 69 %). Findet die Planprüfung einen
Fehler, der die Läufe unbrauchbar macht, wird Stufe 1 nach Korrektur wiederholt.

## Log

- 2026-12-02: Vorstudie alte Prüfläufe (`alte-pruefläufe-2026-12-02.md`): für die Modellfrage
  unbrauchbar (Prüfer mit Zeit, Autor, Repo vermischt; keine Paare, keine Grundwahrheit).
- 2026-12-02: Pilot A/Opus/gezielt frisch und Autor: beide A1 gefunden; 5,5 k vs 112 k Eingabe.
- 2026-12-02: Stufe 1 gestartet (`alle.sh`, Log `alle-2026-12-02.log`).
- 2026-12-02: Fable-Prüfung des Plans (2 BLOCKER, 4 MAJOR, Ergebnis `planpruefung-2026-12-02.md`).
  Übernommen: keine Effektaussage aus Stufe 1, Regel eingefroren, Bewerter sieht nur die Pflanzungen,
  zweiter Bewerter, Ausfälle werden neu gestartet statt als Fehlschlag gezählt, Stufe 2 umgebaut.
  Widerlegt: Teil 3a (Autorenverlauf zeigt keine grünen Tests; die Sitzungen hatten keine Shell).
- 2026-12-02: GPT-Sol-frisch-Zellen nachgezogen (12 Läufe), alle 60 Läufe blind von
  Opus und Sonnet bewertet. Ergebnis `auswertung-2026-12-02.md`: alle Pflanzungen in allen Zellen
  gefunden (Decke, kein Spielraum), keine Effektaussage. Belastbar nur Kosten: Autorenverlauf ~15×
  Tokens eines frischen Laufs ohne Mehrertrag. Stufe 2 braucht schwerere Pflanzungen mit Vorsieb.
- 2026-12-02: Fable-Prüfung der Auswertung (6 MAJOR) übernommen: „ohne mehr zu finden“ gestrichen
  (Effektaussage an der Decke), Autorenkosten kalt/warm getrennt, Vorsieb nicht mit einer Prüfzelle,
  Stichprobe von 10 Urteilen von Hand, zweiter Bewerter je Zelle in der JSON, Hochrechnung mit
  Kontrollen, Bewertung und Quotenspanne. Brain-Eintrag entsprechend korrigiert.
- 2026-12-02: Vorsieb Stufe 2 (Sonnet frisch gezielt, je Fall 1 Lauf): md-01 und md-04 gefunden →
  ausgeschieden; md-02, md-03, md-05, md-06 nicht gefunden → im Block. Testlauf Selbstprüfung md-04
  lief (118 k Tokens, 1,01 USD, Fehler gefunden). Mit 4 Fällen reichen 3 Wiederholungen für 48 Läufe.
- 2026-12-03: Stufe-2-Block fertig: 48 Läufe, keiner abgebrochen, 13,17 USD, Woche 72 → 73 %.
  Ein Lauf (md-06 opus-selbst r3) lief nach Mitternacht und wurde in `laeufe/2026-12-02-s2/` verschoben.
  Abweichung: 4 Fälle × 3 Wiederholungen statt 6 × 2; Spielraum über 12 Läufe, Streuung als Spanne über 3.
  Blind bewertet (Opus, Sonnet; 47/48 einig). Treffer je 12: selbst 8, Fable frisch 8, Opus frisch 5,5,
  GPT 1,5. Nach der Regel (Zellen, Streuung r1/r2) einziger Hinweis: GPT < Opus frisch; Kontext und
  Modell: nichts gezeigt. Nachträglich: selbst > Opus frisch bei md-05, hängt aber an der Halbtreffer-
  Bewertung (konsistent bewertet verschwindet er). Fable-Prüfung des Papers (1 BLOCKER, 4 MAJOR)
  übernommen. Bericht: `paper/2026-12-who-reviews-opus-fresh-context-vs-model-choice.html` und `paper/2026-12-who-reviews-opus-fresh-context-vs-model-choice.pdf`.
