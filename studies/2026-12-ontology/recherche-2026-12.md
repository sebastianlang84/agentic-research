# Ontologie für unser Agenten-System: lohnt sie sich, und wie misst man das? (2026-12-02)

Auftrag: eine Recherche zu Ontologien, passend auf das eigene Agenten-System.
Umfang: nur recherchieren und bewerten; keine Regeln, Skills oder Brain-Einträge geändert.

Grundlage: Entscheidung `~/.agents/brain/decisions/no-formal-ontology.md` (14.08.2026, revidiert),
`type-vocabulary.md`, `brain-architecture.md`, `decisions/tool-candidates/graphiti.md` (25.08.),
`prompt-context/literatur-2026-12*.md`. Messungen am Brain und am kb-Board in dieser Session
(02.12.). Websuche Dezember 2026; drei Opus-Subagenten lasen Abstracts und Ergebnistabellen.
Tragende Zahlen hat diese Session im PDF-Text nachgeprüft (**geprüft**); Zahlen nur aus einem
Subagent-Bericht oder Abstract tragen **(u)**. Gegengelesen von Fable 5.2 (21 Befunde, alle
eingearbeitet; strittige Stellen im Quelltext nachgeprüft).

Belegstärke: **Ablation** = Struktur bei sonst gleichem System an/aus; **Systemvergleich** = ganze
Systeme gegeneinander; **korrelativ** = gemessen ohne Eingriff; **Hersteller** = Anbieter misst
eigenes Produkt; **Konzept** = ohne Messung.
Urteil je Quelle beantwortet: **Trägt die Quelle mit einer belastbaren Messung zu einer der drei
Leitfragen bei?** (ja / teilweise / nein). Es sagt nicht, ob die Quelle für oder gegen Struktur
spricht; das steht in der Spalte „Grund“.

## Ergebnis

**Die Ablehnung einer Domänen-Ontologie vom 14.08. bleibt richtig.** Keine der drei
Neubewertungs-Bedingungen ist nach Zählung eingetreten; zwei Teile sind aber weiter ungemessen
(Überblickbarkeit der Normen, Widerspruchsfreiheit). Für Graph-Gedächtnis ist der Gewinn dort, wo
der Graph bei sonst gleichem System an- und ausgeschaltet wird, klein oder negativ. Für
Ontologie-Grundierung gibt es einen positiven Gegenbefund (2604.00555), aber vom Plattformanbieter,
ohne Schicht-Ablation und in Domänen, in denen das Modell wenig weiß und kein Text vorliegt.

Nicht geprüft wurde, ob die **übernommenen** Mechanismen von damals stehen. Beobachtet: Das Brain
kennt nur `draft`/`stable`, nicht `draft → machine-confirmed → human-reviewed`; es gibt 10
`Attested Computation`-Konzepte, obwohl die Entscheidung Attestierung zurückgestellt hatte (laut
`type-vocabulary.md` als Prüfberichte ohne Attestierung); die Entscheidung selbst ist `draft` und
„machine-written and unverified“. Das gehört zum Brain-Eigentümer.

Was die Literatur stattdessen belegt, ist ein Feld-Thema: Eine typisierte, **korrekte**
Grenzangabe in Übergaben unterdrückt Weitergabe, Prosa-Hinweise nicht (Facts Without Rules). Ob
unsere Übergaben überhaupt Grenzen verletzen, ist ungemessen.

| # | Kandidat | Empfehlung | Kosten | Ergebnis, das zeigt: bringt nichts / kippt das Urteil |
|---|---|---|---|---|
| 1 | Gemeinsame Ontologie über Brain-Typen, kb, AGENTS.md, Skills, Hooks | **nicht bauen** | hoch (Schema, Pflege, Migration) | kippt, wenn ein Fehler (falsche Zuständigkeit, falscher Bericht) nachweislich an einem Synonym hing |
| 2 | Feste Fehler-Taxonomie (MAST u. a.) als Zähler | **nicht bauen**; stattdessen 1–3 Ja/Nein-Symptome je Regeländerung plus feste Szenarien | Taxonomie: ~30 Handlabel zur Kalibrierung, 20–40 min je Trace (u) → 10–20 h; Symptome: Stunden | bringt nichts, wenn im A/A-Vergleich zweier Wochen ohne Änderung die Symptomrate stärker schwankt als der erwartete Effekt |
| 3 | Übergabe-Schema zwischen Sessions | **erst prüfen**, dann ggf. klein bauen (Pflichtfeld Grenzen, typisiert) | Zählung: 30 Übergaben lesen, ~2 h; Vorlage: eine Änderung; Messung: 15 Szenarien × 2 Arme × 3 Wiederholungen = 90 Läufe | bringt nichts, wenn unter 2 von 30 echten Übergaben eine Grenze verloren geht (Basisrate zu klein), oder wenn im Szenario-Vergleich die Verletzungsrate mit Vorlage nicht um mehr als das A/A-Rauschen sinkt |
| 4 | Thesaurus DE→EN für Brain-Retrieval (SKOS-artig) | **nicht bauen**, erst Fehlschläge sortieren | Sortierung: 1 h; Liste: 1 h | bringt nichts, wenn die E1-Abdeckungsfehler (v. a. Codex visible 0,556) nicht an Begriffen liegen |
| 5 | KG-Gedächtnis (Graphiti, Mem0-Graph) | **nicht bauen** (Graphiti-Entscheidung 25.08. bestätigt) | Dienst, Graph-DB, Extraktion, zweite Autorität | kippt, wenn wiederkehrende Fragen nach historischer Wahrheit oder wechselnden Beziehungen die Markdown-Basis verfehlen (Pilot-Bedingung 25.08.) |
| 6 | Regeln als formales Modell mit Konfliktprüfung | **nicht bauen**; leichte Alternative siehe 7 | Formalisierung von ~70 Prosa-Regeln + 19 Working Agreements | kippt, wenn die Prüfung in 7 wiederholt Widersprüche findet, die Leser übersehen haben |
| 7 | Norm-Identität: Verweis Regel ↔ Brain-Konzept („Traces to“) plus Widerspruchsprüfung | **erst prüfen**: ein Modelllauf vergleicht die 19 Working Agreements und 28 Decisions paarweise mit AGENTS.md | ein Modelllauf (~250 KB Eingabe, unter W14-Grenze zu prüfen); Verweisfeld: Minuten je Regel | bringt nichts, wenn der Lauf keinen Widerspruch und keine veraltete Doppelung findet |

## Leitfrage 1: Ist eine Neubewertungs-Bedingung eingetreten?

Nach Zählung nein. Gemessen am Brain-Stand vom 02.12.2026 in dieser Session:

| Bedingung (14.08.) | Messung 02.12. | Eingetreten? |
|---|---|---|
| Zahl **normativer** Konzepte übersteigt, was ein Mensch überblickt | 47 (28 `Decision`, 19 `Working Agreement`) von 95 typisierten Konzepten; 43 `draft`, 4 `stable`; 3 Konzepte im ganzen Brain mit `human:`-Verifikation. Zugang je Monat: 25 (08), 11 (09), 7 (10), 4 (11). Text der 47: 218 KB. Dazu ~70 Regeln in `~/.agents/AGENTS.md`, die ebenfalls normativ sind. | **Nach Zählung nein** (Zugang flacht ab; „einige hundert“ nicht erreicht). **Ungemessen:** Überblickbarkeit und Widerspruchsfreiheit. Der Maßstab der Entscheidung ist Widerspruchsrisiko, nicht Titelzahl; 43 von 47 sind ungeprüfte Entwürfe, und die Normen stehen doppelt (siehe unten). Messbar mit Kandidat 7. |
| Retrieval wird Traversal statt Index-Lesen, **und** eine Messung zeigt, dass Struktur versagt | Retrieval ist weiter Index plus `rg`; das Link-Hop-Experiment ist eine offene, ungetestete Frage (`methods/graph-rag-patterns-without-a-graph-database.md`). E1 (`checks/brain-agentic-baseline.md`): Abdeckung@5 0,556 (Codex visible), 0,944, 0,889, 0,778; Gate-Fehler sind erfundene oder ungeöffnete Pfade. | **Nein**, weil der erste Teil der Und-Bedingung nicht eingetreten ist. Offen: Warum Codex visible 44 % der erwarteten Pfade verfehlt, ist unanalysiert; „falsche Retrieval normativer Konzepte“, das die Entscheidung als Messgröße nennt, wurde nie gemessen. |
| Schema kann eine benötigte Invariante nicht ausdrücken | Kein Konzept und kein Check meldet eine. Bekannte Grenze: automatische Widerspruchs- und Status-Drift-Erkennung fehlt (`brain-architecture.md`, Current limits). Die Kanten `supersedes`/`contradicts` wurden am 14.08. zurückgenommen. | **Offen.** Eine Widerspruchsprüfung braucht eine Beziehung zwischen Konzepten. Ob sie ohne solche Kante auskommt (Modell vergleicht Texte, Ergebnis als Bericht), oder ob sie das Ergebnis im Schema festhalten muss, hat niemand geprüft. Erst wenn Kandidat 7 Widersprüche findet und das Festhalten nötig wird, ist die Bedingung erfüllt. |

**Nebenbefund:** Dieselben Normen stehen an zwei Orten ohne Verknüpfung. Beispiele:
`never-assert-unchecked` ↔ W24, `finish-the-whole-job` ↔ W1, `parallel-agents-git` ↔ A5,
`long-work-runs-detached` ↔ A12. `~/chief/regel-herkunft.md` nennt Sebastians Zitate, keine
Brain-Konzepte. Das ist das reale Drift-Risiko bei Normen; daher Kandidat 7. Ob Regel und Konzept
sich heute widersprechen, ist ungeprüft.

Damit die Bedingungen künftig gemessen werden, bräuchte jede einen Bericht: (1) Zahl normativer
Konzepte und Zugang je Monat im Lint- oder Staleness-Bericht; (2) Retrieval-Modus und Anteil
falsch gezogener normativer Konzepte im nächsten E1-Lauf; (3) eine Liste der Invarianten, die ein
Check wollte, aber nicht ausdrücken konnte, als `## Open questions` im Vokabular. Das sind
Brain-Änderungen und gehören zum Brain-Eigentümer.

## Leitfrage 2: Wo würde eine Ontologie ein benennbares Problem lösen?

### 1 Gemeinsames Vokabular über Brain, kb, AGENTS.md, Skills, Hooks

Geprüft nur am kb-Board; Skills, Hooks und AGENTS.md-Begriffe wurden nicht untersucht (außer der
Normen-Doppelung, Kandidat 7).

- **Problem, gemessen (kb, 1066 Tickets, 423 mit Labels):** Label-Drift ist selten und trifft nur
  menschliche Labels: `prio-hoch`/`prio-mittel`/`prio-low` (je 1) neben `prio-0`…`prio-5`;
  `architecture` (2) neben `architektur` (1). Repo-Feld: `.agents` (73) neben `agents` (1); leer (17)
  neben `wasti` (43); ein absoluter Pfad. Maschinell genutzte Labels (`approval` 30, `sudo` 7,
  `backlog` 95) sind konsistent. Ticket-Typ und Status sind schon per `CHECK`-Constraint geschlossen.
- **Beleg aus der Literatur:** Keine gefundene Studie misst den Nutzen eines gemeinsamen Vokabulars
  über Tickets, Regeln, Skills und Wissen (Subagent-Suche 12/2026; Traceability-Arbeit 2606.17203
  ohne Zahlen (u)).
- **Urteil: nicht bauen.** Kein beobachteter Fehler geht auf fehlendes Vokabular zurück. Das
  Brain hat sein geschlossenes Typ-Vokabular; kb hat geschlossene Typen und Status. Wenn überhaupt:
  das kb-Repo-Feld beim Anlegen gegen die Repo-Liste prüfen (Minuten), weil `kb report` nach Repo
  zählt.

### 2 Fehler-Taxonomie für Agentenläufe zum Zählen

Idee 13 aus `literatur-2026-12.md` („Fehler nach MAST-Modi zählen“) wird damit **herabgestuft**.

- **Problem:** Die Wirkung von Regeländerungen ist ungemessen (Problem 3 der Literaturliste).
- **Beleg, getrennt nach Modus und Ursache:**
  - **Modus-Taggen geht nach Kalibrierung.** MAST (2503.13657, **geprüft**): Menschen κ 0,88 nach
    mehreren Kalibrierrunden, LLM-Judge κ 0,77. AgentRx (2602.02475, **geprüft**): Menschen
    κ 0,89. Pitre (2610.32060, **geprüft**): offen benannte Fehler passen zu 93,4 % auf ein Label,
    98,1 % auf eine Oberklasse.
  - **Ursache und Ort zuzuordnen ist unsicher.** Tang (2605.29442, Tab. 2, **geprüft**):
    Übereinstimmung zwischen Menschen bei der Ursache 0,65, LLM gegen Mensch 0,72, zwei LLMs
    untereinander 0,60; beim Schweregrad liegt LLM gegen Mensch mit 0,64 noch tiefer. AgentRx
    (**geprüft**): Kategorie automatisch 46–66 % je Datensatz, kritischer Schritt 42,7 % (τ-bench)
    bzw. 36,4 % (Magentic).
  - **Fehlerart ist instabil.** Repair or Resample (2608.25920, **geprüft**): Ein Neustart
    reproduziert den Fehler nur in 67,97 % der Fälle, und Neustarts scheitern oft anders; Reparatur
    durch Neustart nur 6,90 %. Das spricht gegen Fehlerart-Labels und für binäre Ergebnis-Symptome.
  - **Vorher/nachher gibt es nur in festen Szenarien**, nicht auf echten Traces: MAST App. H
    (n = 32 Aufgaben (u)); ClayBuddy (2606.19380, Tab. 1, **geprüft**): Verstoßrate S1 56 % mit
    Ballast → 26 % mit Truncation-Tool (Compaction allerdings 0 %), S2 70 % → 38 % (Compaction 54 %).
    Das ist ein Werkzeug-, kein Regeleingriff.
- **Rechnung für uns:** 99 gezählte Claude-Sessions in 14 Tagen (`kb report`, 02.12.). Je Modus
  fallen wenige Ereignisse an. Schluss, nicht gemessen.
- **Urteil: nicht bauen** als Mehr-Modus-Zähler. Der Grund ist nicht, dass Taggen unmöglich wäre,
  sondern: wenige Ereignisse je Modus, 10–20 h Kalibrierung, instabile Fehlerarten. **Stattdessen**,
  wenn eine Regeländerung gemessen werden soll: 1–3 beobachtbare Ja/Nein-Symptome, möglichst
  deterministisch aus dem Transkript (z. B. „fertig“ ohne vorausgehenden Testaufruf, Idee 18), plus
  ein fester Szenariensatz mit Wiederholungen (Ideen 4, 35). MAST-Oberklassen dienen nur zum
  Benennen.

### 3 Übergabe-Schema zwischen Sessions

- **Problem:** Grund und Grenzen gehen bei Übergaben verloren (Problem 1 der Literaturliste; Ideen
  2, 11, 20). **Ein lokaler Vorfall mit verlorener Grenze wurde in dieser Recherche nicht gezählt.**
- **Beleg:**
  - Facts Without Rules (2608.29028, Abstract und Einleitung, **geprüft**): Fakten überleben
    Übergaben fast vollständig, Grenzen nicht immer: unkomprimiert ≈ 0,80, bei 25-Wort-Budget
    ≈ 0,57. Vage Grenzen („use discretion“) lecken in 73 %/50 %/38 % der Fälle, explizite unter 15 %.
    Eine typisierte Empfänger-Liste senkt das Lecken auf 0/48; eine **verfälschte** Liste bringt es
    zurück auf 44/48 — es zählt die Korrektheit des Feldes, nicht die Struktur. Die Liste war aus
    Gold-Daten abgeleitet, also ein Bestfall. Judge gegen Menschen κ 0,74. Setting: Vertraulichkeit.
  - TalkHier (2502.11098, Tab. 3–4, **geprüft**): strukturiertes Protokoll 87,21 vs. normales
    Textprotokoll 84,43; ohne Feld „Hintergrund“ 78,30, ohne zwei Felder aber 82,25. Nicht monoton,
    ohne Streuung: Einzelfeld-Effekt nicht robust. Felder dort: Nachricht, Hintergrund,
    Zwischenergebnis — nicht Grenzen oder Fehlversuche.
  - Gleicher Inhalt als Freitext ergibt gleiche Genauigkeit (VST, 2609.07065, nur Abstract
    **geprüft**; ein Lauf, Finanzdomäne). Struktur bringt dort Prüfbarkeit.
  - Formatzwang kostet neue geschlossene Modelle wenig (2509.21791: kein kausaler Effekt in 43 von 48
    Szenarien (u); Format Tax 2604.03616: Verlust aus der Anweisung, nicht dem Decoder (u)).
- **Urteil: erst prüfen.** 30 echte Übergaben (Briefs an Subs, kb-Notizen, Berichte) lesen und
  zählen, wie oft eine Grenze fehlt oder verletzt wird. Nur bei nennenswerter Basisrate eine
  Pflicht-Überschrift „Grenzen“ mit expliziten Angaben (Pfade, die nicht angefasst werden; wer was
  nicht bekommt) einführen, kein JSON. Die Empfehlung ruht auf Übertragung aus einem
  Vertraulichkeits-Setting, nicht auf Messung in Coding-Übergaben.
- **Messung, falls gebaut:** 15 nachgestellte Übergaben mit eingebauter Grenze, je 3 Wiederholungen,
  mit und ohne Vorlage, vorher ein A/A-Lauf. Behalten nur, wenn die Verletzungsrate um mehr als das
  A/A-Rauschen sinkt. Bei Basisrate nahe null ist das nicht messbar — dann nicht bauen.

### 4 Thesaurus DE→EN für Brain-Retrieval

- **Problem, gemessen:** Deutsche Fragen gegen das englische Brain: CodeMap Recall@5 35 % vs.
  100 % mit Korpus-Begriffen (`checks/brain-retrieval-codemap-vs-rg.md`). Das war ein Werkzeugtest
  ohne Agent. Mit Agent (E1) liegt die Abdeckung@5 bei 0,556–0,944; ob die E1-Fragen deutsch sind,
  ist ungeprüft. Die Fragen des 20er-Sets: je fünf exakte Suche, Paraphrase, Beziehung, Architektur.
- **Beleg:** BMQExpander (2508.11784, Tab. 2–3, **geprüft**): auf TREC-COVID NDCG@10 BM25 0,656 →
  0,701 mit Ontologie-Begriffen allein → 0,801 mit LLM-erzeugten Definitionen und Relationen; auf
  SciFact 0,665 → 0,704, auf NFCorpus 0,325 → 0,363. Einsprachig, Biomedizin; zu sprachübergreifender
  Expansion keine Quelle gefunden.
- **Urteil: nicht bauen.** Zuerst die Abdeckungsfehler aus E1 (vor allem Codex visible) nach
  Ursache sortieren. Nur wenn Begriffe der Grund sind, eine kleine Liste testen.

### 5 KG-Gedächtnis (Graphiti/Zep, Mem0-Graph)

- **Ablationen (Graph an/aus bei sonst gleichem System):**
  - StructMemEval (2602.11243, Tab. 1, **geprüft**, gemini-3.1-pro): Mem0 0,30 → Mem0-G 0,22, ganz
    getrieben von Zustandsaufgaben (0,29 → 0,00); EMem 0,25 → EMem-G 0,26. Als Systemvergleich:
    Mem-agent (Markdown-Gedächtnis, Tekparmak & Kaya 2025, **geprüft**) 0,59; reines Retrieval
    0,06. Hinweis zur Speicherorganisation hilft: Mem-agent 64 % → 79 % (gemini-2.5-pro,
    Zustandsaufgaben, Tab. 7, kleine n).
  - Mem0 (2504.19413, **geprüft**, Hersteller): Mem0g 68,44 vs. Mem0 66,88 — kleiner, aber echter
    Gewinn (Intervalle ±0,17); p95-Latenz 2,59 s statt 1,44 s (1,8×). Full-Context 72,90 schlägt
    beide. LoCoMo-Zahlen sind zwischen Zep und Mem0 strittig (Zep-Blog 05/2025 (u)).
- **Systemvergleiche:**
  - Letta-Blog (08/2025, **geprüft**, Anbieter, ein Lauf): Dateisystem-Agent mit grep 74,0 % auf
    LoCoMo vs. 68,5 % für Mem0-Graph.
  - Zep (2501.13956, **geprüft**, Hersteller): LongMemEval 71,2 % vs. Full-Context 60,2 %, kein Lauf
    ohne Graph.
  - Han (2502.11371, Tab. 1, **geprüft**): NQ-F1 RAG 64,78; reine Tripel 34,28; bester Graph
    (Community-Local) 63,01; MultiHop-RAG: RAG 60,04, Community-Local 61,66, HippoRAG2 63,01. Nur
    65,8 % der Antwort-Entitäten landen im KG.
  - GraphRAG-Bench (2506.05690, ICLR 2026, Tab. 2, **geprüft**): Faktenabruf RAG+Rerank 60,92,
    HippoRAG2 60,14 (Gleichstand), MS-GraphRAG 49,29; komplexes Schließen HippoRAG2 53,38 vs. RAG
    42,93.
- **Lesart:** Gute Graph-Verfahren halten beim Faktenabruf Gleichstand und gewinnen bei
  Mehrschritt- und Zusammenfassungsfragen. Unser 20er-Set hat 5 Beziehungsfragen, die nächste
  Entsprechung; dort zeigt der Check vom 25.08. kein Versagen von `rg` mit Korpus-Begriffen.
  Widerspruchs- und Drift-Fragen wären Mehrschritt-Fragen; sie gibt es heute als Messung nicht.
- **Urteil: nicht bauen.** Bestätigt die Graphiti-Entscheidung vom 25.08.

### 6 Regeln als formales Modell mit Konfliktprüfung

- **Problem:** W19 verlangt, Regelkonflikte aufzulösen; heute findet sie nur ein Leser.
- **Beleg:** VEPA (2610.12813, **geprüft**): formale Policy mit deterministischem Konfliktprüfer;
  ohne Prüfer −0,13 F1, größter Ablationseffekt. Gilt für Allow/Refuse-Entscheidungen über
  Werkzeugaufrufe. Die Autoren nennen selbst: Was außerhalb der Ontologie liegt, ist ohne
  Schema-Erweiterung nicht darstellbar.
- **Urteil: nicht bauen.** Unsere Regeln sind überwiegend Urteilsregeln, keine Allow/Deny-Paare.
  Der Teil mit Allow/Deny-Form (A1, A3, A10, M2) ist kurz und überblickbar. Die leichte Alternative
  ist eine Widerspruchsprüfung durch ein Modell über Prosa (Kandidat 7); ihre Trefferquote ist
  ungemessen.

### 7 Norm-Identität und Widerspruchsprüfung

- **Problem:** ~70 Regeln und 47 normative Brain-Konzepte überschneiden sich ohne Verweis
  (Nebenbefund Leitfrage 1). Das ist die leichteste Form eines gemeinsamen Vokabulars: eine
  Kennung je Norm über beide Orte.
- **Beleg:** keine externe Messung; Idee 1 („Traces to“, Johnson S. 113–115, Praxis) aus
  `literatur-2026-12.md`.
- **Urteil: erst prüfen.** Ein Modelllauf vergleicht Working Agreements und Decisions mit
  AGENTS.md und listet Widersprüche und veraltete Doppelungen; Sebastian oder der Brain-Eigentümer
  bewertet die Treffer. Nur bei echten Funden den Verweis (Regel-ID im Konzept, Konzeptpfad in
  `regel-herkunft.md`) einführen.

## Leitfrage 3: Empirische Belege 2025–2026

**Kurz:**
- Graph-Gedächtnis: Wo der Graph allein an/aus geschaltet wird, bringt er +1,6 bis −8 Punkte
  (Mem0, StructMemEval). Markdown- oder Datei-Agenten schlagen Graph-Speicher im Systemvergleich.
- Ontologie-Grundierung: meist im Bündel gemessen. Ausnahme 2604.00555 (mit/ohne Ontologie,
  positiv, Effekt etwa doppelt so groß in vietnamesischen Domänen, **geprüft** im Abstract);
  Autoren aus dem Umfeld der eigenen Plattform, Schicht-Ablation nur als künftige Arbeit genannt.
  Übertragbarkeit auf uns gering: Dort fehlt dem Modell Domänenwissen; bei uns liest der Agent die
  Konzepttexte selbst. Ob eine Ontologie über den vorhandenen Text hinaus etwas bringt, misst die
  Arbeit nicht; 2511.05991 deutet an, dass ein Ontologie-KG ohne Originaltext einbricht (u).
- Leichte Formen: Organisation vorgeben hilft (StructMemEval); ein korrektes typisiertes
  Grenzfeld hilft (Facts Without Rules); Thesaurus-Expansion hilft lexikalischer Suche in einem
  Fachgebiet (BMQExpander).

### Urteil je Quelle

| Paperless | Quelle | Urteil | Belegstärke | Grund |
|---|---|---|---|---|
| 60 | Shutova et al., StructMemEval, arXiv 2602.11243 (v4 10/2026) | ja | Ablation Graph an/aus; Systemvergleich | Graph-Variante +0,01/−0,08; Markdown-Agent 0,59 vs. Mem0-G 0,22. Nächstes an unserem Aufbau. |
| 58 | Han et al., RAG vs. GraphRAG, arXiv 2502.11371 | ja | Systemvergleich, unabhängig, gleiche Pipeline | Bester Graph nahe RAG beim Faktenabruf, etwas besser bei MultiHop; Tripel-KG weit darunter. |
| 75 | Xiang et al., GraphRAG-Bench, arXiv 2506.05690 (ICLR 2026) | ja | Systemvergleich, unabhängig | Gleichstand beim Faktenabruf, Graph vorn beim Schließen. |
| 71 | Chhikara et al., Mem0, arXiv 2504.19413 | teilweise | Hersteller, Ablation Graph an/aus | +1,56 Punkte bei 1,8× Latenz; Full-Context besser; LoCoMo strittig. |
| 70 | Rasmussen et al., Zep, arXiv 2501.13956 | teilweise | Hersteller, Systemvergleich | Graphbeitrag nicht isoliert. |
| 78 | Letta, Benchmarking AI Agent Memory: Is a Filesystem All You Need? (Blog 08/2025) | teilweise | Anbieter, ein Lauf | grep-Agent schlägt Mem0-Graph; entspricht unserem Aufbau. |
| 59 | Luong Tuan/Sanyal, Ontology-Constrained Neural Reasoning, arXiv 2604.00555 (v5 06/2026) | teilweise | mit/ohne Ontologie, Plattform der Autoren | Positiver Gegenbefund; Übertragung gering (siehe oben). |
| 61 | Sharma et al., OG-RAG, arXiv 2412.15235 (Microsoft) | teilweise | Systemvergleich, keine Ablation | +55 % Recall, +40 % Korrektheit (**geprüft**, Abstract) im Bündel; kleine synthetische Fragen. |
| 76 | da Cruz et al., Ontology Learning and KG Construction, arXiv 2511.05991 | teilweise | gemessen, n = 20 Fragen | KG ohne Originaltext 3–4/20 vs. mit Text 18/20 (u). |
| 67 | Al Nazi et al., BMQExpander, arXiv 2508.11784 | teilweise | Ablation Thesaurus-Teile | Thesaurus allein +0,045, mit LLM +0,145 NDCG@10; einsprachig. |
| 77 | Wang et al., Facts Without Rules, arXiv 2608.29028 (08/2026) | ja | Ablation (Prompt, Redaktion, typisierte Liste, verfälschte Liste) | Korrektes Grenzfeld 0/48, verfälschtes 44/48. |
| 68 | Wang et al., TalkHier, arXiv 2502.11098 | teilweise | Ablation je Feld, ohne Streuung | Format +2,8 Punkte; Feld-Effekte nicht monoton. |
| 65 | Li et al., VST, arXiv 2609.07065 | teilweise | gemessen, ein Lauf (nur Abstract gelesen) | Gleicher Inhalt als Freitext gleich genau. |
| 72 | Quantifying the Impact of Structured Output Format, arXiv 2509.21791 | teilweise | gemessen (u) | 43/48 Szenarien ohne Effekt. |
| 74 | Lee et al., The Format Tax, arXiv 2604.03616 | teilweise | gemessen (u) | Formatverlust aus der Anweisung. |
| 62 | Nguyen et al., VEPA, arXiv 2610.12813 | teilweise | Ablation Prüfer | Konfliktprüfer wirkt, nur für Allow/Refuse-Policies. |
| 30 | MAST, arXiv 2503.13657 | ja | gemessen | Modus-Taggen nach Kalibrierung zuverlässig (κ 0,88/0,77). |
| 54 | Tang et al., arXiv 2605.29442 | ja | korrelativ; Übereinstimmung gemessen | Ursache und Schweregrad am unsichersten. |
| 69 | AgentRx, arXiv 2602.02475 (ICML 2026) | ja | gemessen | Kategorie 46–66 %, kritischer Schritt 36–43 %. |
| 64 | Repair or Resample?, arXiv 2608.25920 | ja | gemessen | Fehlerart beim Neustart instabil. |
| 73 | ClayBuddy, arXiv 2606.19380 | teilweise | gemessen in festen Szenarien | Vorher/nachher mit Fehlerrate; Werkzeug-, kein Regeleingriff. |
| 63 | Pitre et al., Communication Failures in MAS, arXiv 2610.32060 | teilweise | gemessen | Taxonomie deckt offene Fehler zu 93,4 % ab. |
| 66 | TRAIL, arXiv 2505.08638 | teilweise | gemessen | Automatische Kategorie-F1 ≤ 0,389 (u); Traces 263K–728K Token (u). |
| – | Gutiérrez et al., HippoRAG 2, arXiv 2502.14802 | teilweise | Systemvergleich, nur Abstract | Frühere Graph-RAG unter Dense-Retriever (u). Nicht abgelegt. |
| – | PACT, arXiv 2606.05304 | teilweise | nur Abstract | Aktionszustand statt Nachrichten spart Tokens (u). Nicht abgelegt. |
| – | Model or Harness?, arXiv 2607.28802 | teilweise | nur Abstract | 41 Modi, bester Judge κ 0,76 (u). Nicht abgelegt. |
| – | Who&When, arXiv 2505.00212 | teilweise | nur Abstract | Schritt-Zuordnung 14,2 % (u). Nicht abgelegt. |
| – | DoVer, arXiv 2512.06749 | teilweise | nur Abstract | Zuordnung zu einem Schritt oft schlecht gestellt (u). Nicht abgelegt. |
| – | AEGIS, arXiv 2509.14295 | nein | nur Abstract, synthetisch | Keine Zahl gelesen. |
| – | Konzeptpapiere 2606.04903, 2606.19464, 2606.17203 | nein | Konzept | Keine Messung. |
| – | Bereits ausgewertet: Palantir-Ontologie, klinische GraphRAG-Studie 2026 | – | – | Siehe Entscheidung vom 14.08. |

### Leicht gegen schwer

| Form | Belegter Nutzen | Für uns |
|---|---|---|
| Geschlossenes Typ-Vokabular | keine externe Messung; intern: lint wies den ersten `Pattern`-Eintrag ab, bevor der Typ begründet aufgenommen wurde (17.08.) | vorhanden, behalten |
| Korrektes typisiertes Grenzfeld in Übergaben | Facts Without Rules | Kandidat 3, erst Basisrate |
| Organisations-Hinweis für Gedächtnis | StructMemEval | entspricht Index-Dateien und Typen |
| Thesaurus/SKOS-Expansion | BMQExpander, ein Fachgebiet, einsprachig | Kandidat 4, erst Fehler sortieren |
| JSON-Schema-Zwang | neutral bei neuen Modellen (u) | nicht nötig |
| KG-Memory | klein bis negativ bei Ablation | nein |
| OWL/RDF/SPARQL, Ontologie-Grundierung | meist im Bündel; ein positiver Befund ohne Schicht-Ablation | nein |

## Wie man den Nutzen misst

Gilt für jeden Kandidaten, der doch gebaut wird:

1. Zuerst die Basisrate des Problems an echten Artefakten zählen; ohne Problem kein Bau.
2. Fester Fall-Satz aus echten Fehlschlägen, vorher eingefroren (Brain: E1-Gerät und 20-Fragen-Set
   existieren; Übergaben: nachgestellte Übergaben mit eingebauter Grenze).
3. A/A-Lauf zuerst, um das Rauschen zu kennen; dann mit und ohne Änderung, mehrfach (pass^k).
4. Ja/Nein-Symptome statt Ursachen-Tags; deterministisch, wo möglich.
5. Behalten nur, wenn der Effekt das A/A-Rauschen klar übersteigt; sonst verwerfen und das
   Verwerfen notieren (Brain-Methode `measured-improvement-loop`).

## Bücher

Keine neue Empfehlung. In der Bibliothek liegt bereits Negro et al., *Knowledge Graphs and LLMs in
Action* (Manning 2025, Paperless 24); die Brain-Methode `graph-rag-patterns-without-a-graph-database`
hat Kap. 13–14 ausgewertet und vermerkt: keine Benchmarks, keine Ablation. Über die Websuche hinaus
nicht nach Büchern gesucht.

## Ablage

21 Dokumente am 02.12. nach `~/.agents/state/paperless/consume` gelegt (20 arXiv-PDFs, Letta-Blog
per chrome-headless-shell); vorher mit ids 1–57 abgeglichen, keine Doppelung. Import am 02.12.
geprüft: alle 21 als ids 58–78 vorhanden; Titel setzt der Organizer. Schon vorhanden: MAST (30),
Tang (54), LongMemEval (10). Nur-Abstract-Quellen nicht abgelegt.
