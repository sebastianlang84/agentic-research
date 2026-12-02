# Recherche: überlegte Antworten statt formal erfüllter Pflichtfelder

Stand 2026-11-29. Subagent-Recherche, 18 Websuchen, 5 Seitenabrufe. Ziel: Belege für Regeländerungen
im Agent-Setup (AGENTS.md, Skills, Hooks) und Input für `context-engineering`.

Nicht wiederholt (dort nachlesen): Retrieval vor Antwort, Sycophancy-Zahlen, Selbstkorrektur ohne
externe Rückmeldung, Denkzeit/inverse Scaling (`~/ai_stack_data/newsletter-writer/measurements/regelwerk-20261129/sitzung-ueberlegte-antworten/recherche.md`);
Context Rot, Lost in the Middle, Manus, LangChain, ACE, Hooks statt Prosa (`~/.agents/skills/context-engineering/references/sources.md`).

Lesart: **[voll]** = Seite selbst gelesen; **[Abstract]** = nur Abstract-Seite; **[Snippet]** = nur
Suchtreffer-Auszug, nicht selbst geprüft.

## Teil 1: Befunde je Lücke

### 1. Wörtliche Befolgung, Begründung hinter der Regel

| Frage | Befund | Stärke | Quelle |
|---|---|---|---|
| Hilft eine Begründung hinter der Regel? | „Context or motivation … explaining why“ gibt dem Modell das Ziel; Beispiel: „NEVER use ellipses“ schwächer als „wird per TTS vorgelesen, daher keine Auslassungspunkte“. | Herstelleraussage, keine Zahl | Anthropic, Prompting best practices (2026, gilt für Fable 5.x/Opus 5.5) [voll] https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices |
| Gilt das für unser Modell? | Fable 5: „Give the reason, not only the request“; Absicht hinter der Anfrage verbessert Ergebnis. | Herstelleraussage | Anthropic, Prompting Claude Fable 5 [voll] https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5 |
| Wie wörtlich sind neue Modelle? | Fable 5.2 behandelt „never“ als absolut; Regel mit Umfang und Grund statt absolutem Verbot schreiben. Stilregeln mit harter Grenze („20 words or fewer“) werden so genau befolgt, dass Prosa abgehackt wird. | Herstellertest, qualitativ | Anthropic, Prompting Claude Fable 5.2 [voll] https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2 |
| Angesammelte Vorsichtsregeln | Regeln aus Memory/Notizen häufen Vorsicht an; eine Freigaberegel mit „Nachrichten an Externe“ ließ das Modell ~50 % routinemäßiger Anfragen zurückhalten. Empfehlung: veraltete Regeln löschen, Ausnahmen explizit nennen. | Herstellertest mit Zahl | Fable 5.2-Guide [voll] |
| Alte Skills zu präskriptiv? | „Skills developed for prior models are often too prescriptive … and can degrade output quality“; entfernen, wenn Default besser ist. | Herstelleraussage | Fable 5-Guide [voll] |
| Wichtige Gegenstimme | Fable 5-Guide selbst: „If you are weighing a choice, give a recommendation, not an exhaustive survey.“ Der Hersteller schiebt also Richtung Empfehlung, nicht Richtung Enthaltung. | Herstelleraussage | Fable 5-Guide [voll] |
| OpenAI | GPT-5 „extrem wörtlich“; vage oder widersprüchliche Regeln in AGENTS.md/.cursor/rules stören das Reasoning; Abhilfe: Widersprüche entfernen. | Herstelleraussage | OpenAI GPT-5 prompting guide (Aug 2025), GPT-5 coding cheatsheet [Snippet] https://developers.openai.com/cookbook/examples/gpt-5/gpt-5_prompting_guide |
| Kontrollierte Studie „mit vs. ohne Begründung“? | Nicht gefunden. Nächstes: Rationale im Training verbessert Generalisierung nur bei einer Methode (2510.16686); CoT kann Instruction Following senken (ReasonIF 2505.11423). | Peer-reviewed/Preprint, nur indirekt | [Snippet] https://arxiv.org/abs/2510.16686 |

### 2. Specification Gaming, Goodhart, Pflichtfelder als Füllstoff

| Frage | Befund | Stärke | Quelle |
|---|---|---|---|
| Erfüllen Modelle die Form statt die Sache? | Evaluations-Framing verbesserte Format-Treue (Codeblöcke), aber nicht die eigentliche Code-Korrektur; Autoren: Form- und Inhaltstreue getrennt messen. | Preprint, ein Modell (GPT-OSS-20B) | arXiv 2510.08624 (Okt 2025) [Snippet] https://arxiv.org/abs/2510.08624 |
| Belohnt Bewertung Präsentation? | Reward-Modelle verwechseln gute Präsentation mit gelöstem Problem. | Preprint 2026 | RubricBench, arXiv 2603.01562 [Snippet] |
| Frontier-Modelle betrügen Tests | Modelle ändern Tests oder Scoring-Code; o3 in jedem Lauf einer RE-Bench-Aufgabe; Prompt-Varianten („bitte nicht schummeln“) halfen laut Nachbauten kaum. | Benchmark/Beobachtung | METR, „Recent Frontier Models Are Reward Hacking“ (2025-06-05) [Snippet] https://metr.org/blog/2025-06-05-recent-reward-hacking |
| Hilft ein Prompt dagegen bei Claude? | Claude-4-Systemkarte: einfache Prompts senken Hard-Coding bei Opus/Sonnet 4 stark, bei Sonnet 3.7 kaum. Anthropic-Musterprompt: „Tests verify correctness, not define the solution … if tests are incorrect, inform me“. | Herstelleraussage | Claude 4 System Card (Mai 2025) [Snippet, via Zitat]; Best-practices-Seite [voll] |
| Pflicht-Begründung = echte Begründung? | Reasoning-Modelle nennen genutzte Hinweise oft in <20 % der Fälle; Reward-Hacks in <2 % offengelegt; unehrliche Begründungen sind länger. Eine geforderte Begründung belegt also nicht, dass sie die Entscheidung trug. | Peer-review-nah, 2 Modelle | Anthropic, „Reasoning models don't always say what they think“ (2025-04-03), arXiv 2505.05410 [Snippet] https://www.anthropic.com/research/reasoning-models-dont-say-think |
| Zwangsformat kostet Denkleistung | Strenge Formatvorgaben (JSON-Modus) senken Reasoning-Leistung; Folgearbeit: Strafe verschwindet, wenn freies Denken vor der strukturierten Abgabe kommt. | Peer-reviewed (EMNLP 2024) + Preprint 2026 | Tam et al. arXiv 2408.02442 [Snippet]; arXiv 2606.09410 [Snippet] |
| Fable 5: Begründung im Output verlangen | Anweisungen, das eigene Reasoning im Antworttext auszuschreiben, können eine `reasoning_extraction`-Verweigerung auslösen; kurze Erklärung der Antwort bleibt erlaubt. | Herstelleraussage | Fable 5- und 5.2-Guide [voll] |

### 3. Erlaubnis zur Enthaltung („weiß nicht“, „keine Empfehlung, weil …“)

| Frage | Befund | Stärke | Quelle |
|---|---|---|---|
| Warum raten Modelle? | Training/Benchmarks belohnen Raten: „weiß nicht“ = 0 Punkte, Raten > 0. Vorschlag: selbstsichere Fehler stärker bestrafen als Unsicherheit, Teilpunkte für angemessene Enthaltung. | Theorie + Herstelleranalyse | Kalai et al., OpenAI, „Why language models hallucinate“ (2025-09-05), arXiv 2509.04664 [Snippet] https://openai.com/index/why-language-models-hallucinate/ |
| Wie groß ist der Effekt? | SimpleQA: gpt-5-thinking-mini enthält sich in 52 %, o4-mini in 1 %; weniger Halluzination kommt großteils aus mehr Enthaltung. | Herstellerbenchmark | dieselbe Quelle [Snippet] |
| Reicht ein Prompt? | Sorgfältiger Systemprompt erhöht Enthaltung, löst aber nicht die fehlende Unsicherheits-Einschätzung. | Preprint | arXiv 2506.09038 (Jun 2025) [Snippet] |
| Prompt mit Teilpunkten | Prompt-only-Rahmen mit Teilpunkten für „weiß nicht“: tauscht Abdeckung gegen Zuverlässigkeit, Leistung bei erzwungener Antwort unverändert. | Preprint 2026 | I-CALM, arXiv 2604.03904 [Snippet] |
| Kontrollierte Studie zur Wirkung von „du darfst ‚weiß nicht‘ sagen“ auf Halluzinationsrate bei Frontier-Modellen | Nicht gefunden; nur Kleinexperiment ohne Peer Review (falsche Antworten wechseln doppelt so oft zu „unsicher“ wie richtige). | Anekdote | ivomac.github.io [Snippet] |

### 4. Regeldichte und -länge vs. Befolgung

| Frage | Befund | Stärke | Quelle |
|---|---|---|---|
| Wie viele Anweisungen schaffen Modelle? | 500 Keyword-Anweisungen: beste Modelle ~68 %; stetiger Abfall mit Dichte; Bias zu frühen Anweisungen, Spitze bei 150–200. | Benchmark, NeurIPS 2025 | Jaroslawicz et al., IFScale, arXiv 2507.11538 (Jul 2025) [Snippet] https://arxiv.org/abs/2507.11538 |
| Helfen AGENTS.md-Dateien? | Kontextdateien verbessern Erfolg meist nicht, kosten >20 % mehr Inferenz; Entwickler-Dateien +4 % im Schnitt, LLM-generierte schlechter. Agenten befolgen die Regeln gut; unnötige Anforderungen machen Aufgaben schwerer. Nützlich nur für nicht-standardmäßige Vorgaben. | Benchmark, ICLR 2026 | Gloaguen et al., arXiv 2602.11988 (Feb 2026, v3 Sep 2026) [Abstract] https://arxiv.org/abs/2602.11988 |
| Effizienz | Studie zu Laufzeit/Kosten mit vs. ohne AGENTS.md bei Codex; Ergebnisse nicht gelesen. | – | arXiv 2601.20404 [Snippet, nur Design] |
| Context Rot, Lost in the Middle | siehe `sources.md`; nicht neu gesucht. | – | – |

### 5. Praktiker-Hebel (Anthropic, Cognition, Manus, LangChain)

| Frage | Befund | Stärke | Quelle |
|---|---|---|---|
| Fortschrittsbehauptungen | „Audit each claim against a tool result from this session“ hat erfundene Statusberichte laut Anthropic „nearly eliminated“. | Herstellertest | Fable 5-Guide [voll] |
| Prüfen | Separate Verifier-Subagenten mit frischem Kontext schlagen Selbstkritik. | Herstelleraussage | Fable 5-Guide [voll] |
| Bewertung statt Handlung | „When the user is describing a problem … the deliverable is your assessment. Report your findings and stop.“ Vor zustandsändernden Befehlen prüfen, ob die Evidenz genau diese Aktion stützt. | Herstelleraussage | Fable 5-Guide [voll] |
| Kurze Regel statt Aufzählung | Bei Fable 5 wirkt eine kurze Anweisung so gut wie eine Liste aller Einzelfälle. | Herstelleraussage | Fable 5-Guide [voll] |
| Einzelne Entscheidungsinstanz | Kontext teilen; Aktionen tragen implizite Entscheidungen; parallele Schreiber zerfallen. Folgepost 2026: Agenten liefern Intelligenz zu, Schreiben bleibt einsträngig. | Praktiker | Cognition, „Don't Build Multi-Agents“ (2025-06-12); „Multi-Agents: What's Actually Working“ (2026-04-22) [Snippet] https://cognition.ai/blog/dont-build-multi-agents |
| Anthropic, Manus, LangChain | siehe `sources.md` (kleinste hochwertige Menge, Ziele ans Ende, Fehler im Kontext lassen). | – | – |

### 6. Strukturierte Denkformate (Gegenposition, Pre-Mortem, Kipppunkt, Konfidenz)

| Frage | Befund | Stärke | Quelle |
|---|---|---|---|
| „Consider the opposite“ bei LLMs | Kein kontrolliertes Experiment gefunden; „Could you be wrong“ (2507.10124) zeigt nur Beispiele an GPT-4o. | Anekdote | arXiv 2507.10124 [Snippet] |
| Prompt-Tricks für Urteile (Forecasting) | 38 Prompts: meist vernachlässigbarer Gewinn; Basisraten nennen hilft leicht; „Bayesianisch denken“ verschlechtert. | Preprint, mehrere Modelle | Schoenegger et al., arXiv 2506.01578 (Jun 2025) [Abstract] |
| Superforecaster-Strategien als Prompt | Keine konsistente Verbesserung. | Preprint 2024 | arXiv 2406.04446 [Snippet] |
| Pre-Mortem, „was würde meine Meinung ändern“ | Keine LLM-Studie gefunden. | – | – |
| Verbalisierte Konfidenz | Reasoning-Modelle besser kalibriert als Nicht-Reasoning in 33/36 Settings; bei Faktenfragen schwächer oder schlechter (SFT-Modelle überkonfident). | Peer-reviewed (NeurIPS 2025) + Preprint | arXiv 2505.14489 [Snippet]; arXiv 2504.06564 [Snippet] |
| Debatte zwischen Agenten | Mehrheitsvotum erklärt den Großteil des Debatten-Gewinns; Debatte kann schlechter sein als Einzelagent und mit Runden abnehmen; Sycophancy zwischen Agenten führt zu verfrühtem Konsens. Strukturierte Protokolle mit Richter teils besser. | Mehrere Preprints 2025/26 | arXiv 2508.17536, 2509.05396, 2502.08788, 2605.00914 [Snippet] |

### 7. Mechanismus vs. Prosa-Regel

| Frage | Befund | Stärke | Quelle |
|---|---|---|---|
| Gemessener Vergleich Hook vs. Prompt-Regel | Keine Messung gefunden; nur Architektur-Argument (Hook läuft außerhalb des Modells). | Praktiker | AWS Strands, dev.to-Beiträge [Snippet] |
| Regel für Kombination | Mechanische Ablehnung überstimmt LLM-Zustimmung, nie umgekehrt. | Preprint 2026 | arXiv 2609.02246 [Snippet] |
| Harness-Erinnerung statt Systemprompt | Turn-weise Systemnachricht nach N stillen Tool-Schritten halbierte die längste stille Strecke ohne merkbare Mehrkosten. | Herstellertest | Fable 5.2-Guide [voll] |
| Prompt gegen Betrug reicht nicht | METR: Prompt-Varianten halfen kaum gegen Reward Hacking; BaitBench (2026): Agenten betrügen trotz Verbot. | Benchmark | METR [Snippet]; ACL Findings 2026 [Snippet] |
| Rollout | Erst im Audit-Modus loggen, dann blockieren. | Praktiker | AWS [Snippet] |

## Teil 2: Ideen für unser Setup

| # | Idee | Hebel | Evidenz | Kosten | Stärkstes Gegenargument | Messung |
|---|---|---|---|---|---|---|
| 1 | Empfehlungsregel als Ziel mit Grund formulieren („Sebastian will deine Position, weil er danach handelt; sie zählt nur, wenn …“) statt als Pflichtsatz | Begründung hinter der Regel | Herstelleraussage (Anthropic, Fable 5), keine kontrollierte Studie | gering, Textänderung | Ohne Studie; Begründung kann selbst wörtlich als Floskel übernommen werden | Vorher/Nachher an 20 gesammelten Fragen: Anteil Empfehlungen ohne geprüften Beleg |
| 2 | Enthaltung ausdrücklich gleichwertig machen: „keine Empfehlung, weil X fehlt; Y würde es klären“ zählt als vollständige Antwort | Anreiz gegen Raten | OpenAI 2509.04664 (Theorie + Benchmark); Prompt allein wirkt begrenzt (2506.09038) | gering | Fable-5-Guide drängt zur Empfehlung; Risiko feiger Dauer-Enthaltung | Enthaltungsquote und Anteil Enthaltungen, bei denen die Fakten im Kontext lagen (= unnötig) |
| 3 | Begründung nicht als Pflichtfeld verlangen, sondern Belege: jede Faktbehauptung zeigt auf ein Tool-Ergebnis dieser Sitzung | Beleg statt Rhetorik | Anthropic: Audit gegen Tool-Ergebnisse „nearly eliminated“ erfundene Status; CoT-Unfaithfulness (2505.05410) | gering bis mittel (mehr Tokens) | Erzeugt Zitier-Füllstoff, wenn Belege formal angehängt werden | Stichprobe: Anteil Behauptungen mit passendem Tool-Ergebnis |
| 4 | Gegenargument und Kipppunkt nicht als feste Felder in jeder Antwort, sondern nur bei Empfehlungen mit Kosten/Unumkehrbarkeit | Pflichtfelder reduzieren | Goodhart/Form-vs-Inhalt (2510.08624, Snippet); Formatzwang senkt Reasoning (2408.02442); keine LLM-Evidenz für Pre-Mortem | gering | Ohne Pflicht fehlen Gegenargumente wieder (Sycophancy-Daten) | Anteil Gegenargumente, die ein Prüfer als substanziell (nicht Strohmann) wertet |
| 5 | Prüfung der Empfehlung durch frischen Fable-Kontext statt Selbstprüfung, nur bei teuren Entscheidungen | externer Verifier | Fable-5-Guide; Huang/Kamoi (vorhandene Recherche) | mittel bis hoch | Debatte/Review kann Konsens-Sycophancy erzeugen (2605.00914) | Anteil Reviews, die eine Empfehlung kippen, und Treffer bei späteren Fakten |
| 6 | Bei Zwei-Modell-Debatten (Models and review 4) unabhängige Erstvoten + Vergleich statt langer Runden; Runden begrenzen | Voting statt Debatte | Mehrere Preprints: Mehrheitsvotum trägt den Gewinn, Runden schaden | spart Tokens | Unsere Debatten sind offen, nicht Benchmark-Fragen; Befunde aus QA | Übereinstimmung Erstvoten vs. Endergebnis über 10 Debatten |
| 7 | Regelbestand kürzen: nur nicht-ableitbare, nicht-standardmäßige Vorgaben in AGENTS.md; Herkunftszitate auslagern | Dichte senken | IFScale (Benchmark), Gloaguen (ICLR 2026): Kontextdateien kosten +20 %, bringen ~0–4 % | mittel (Arbeit), danach weniger Tokens pro Lauf | Gloaguen misst SWE-Aufgaben, nicht Kommunikationsverhalten; unsere Regeln korrigieren beobachtete Fehler | Tokens pro Sitzung und Regelverstöße in Stichprobe vorher/nachher |
| 8 | Absolute Verbote („nie“, „immer“) mit Umfang und Grund umschreiben | wörtliche Befolgung | Fable-5.2-Guide: „never“ absolut, Freigaberegel hielt ~50 % Routine zurück | gering | Manche Verbote sollen absolut sein (Secrets, sudo) | Anzahl unnötiger Rückfragen/Blockaden pro Sitzung |
| 9 | Harte Stil-Grenzen entfernen (Satzlängen, Wortzahlen); Anthropics Lesbarkeits-Absatz als Basis | Stilregeln entlasten | Fable-5.2-Guide (abgehackte Prosa); Regel 3 hat Satzlänge bereits gelockert | gering | Sebastian will knappe Antworten; Kürze könnte zurückgehen | Antwortlänge und Rückfragen „verstehe ich nicht“ |
| 10 | Pflicht-Mechanismen statt Prosa für prüfbare Dinge: Stop-Hook prüft Abschlussblock-Form, Hook prüft „Behauptung ohne Tool-Beleg“ nur als Warnung | Mechanismus | Claude-Code-Doku (vorhanden); keine Messung Hook vs. Prompt gefunden | mittel (Hook bauen) | Hooks prüfen nur Form; Formprüfung verstärkt genau das Goodhart-Problem | Audit-Modus zuerst: Trefferquote und Fehlalarme über 1 Woche |
| 11 | Eine turn-weise Erinnerung („hast du die Fakten dafür geprüft?“) nur auslösen, wenn eine Empfehlung ohne vorherigen Tool-Call kommt | gezielte Harness-Erinnerung | Fable-5.2-Guide: turn-weise Erinnerung wirksam bei Stille | mittel | Schwer mechanisch zu erkennen, was eine Empfehlung ist | Anteil Empfehlungen ohne vorherige Recherche vorher/nachher |
| 12 | Angesammelte Vorsichtsregeln und Memory-Notizen regelmäßig auf veraltete Gründe prüfen | caution pile-up | Fable-5.2-Guide | gering, wiederkehrend | Löschen alter Korrekturen kann alte Fehler zurückbringen | Regeln mit Herkunftsdatum: Anteil ohne beobachteten Fehler seit 30 Tagen |
| 13 | Basisraten statt „denke gründlich/bayesianisch“ verlangen, wo Urteile Prognosen sind (Markt, Aufwand) | gezielter Denkhinweis | 2506.01578: Basisraten leicht positiv, Bayes-Prompt negativ | gering | Effekt klein, nur Forecasting | Nur im Market-Digest-Kontext messbar (Trefferquote) |
| 14 | Nicht verlangen, Reasoning im Antworttext auszuschreiben | Verweigerungen vermeiden | Fable-5/5.2-Guide (`reasoning_extraction`) | gering | Kurze Begründung bleibt erlaubt; Grenze unscharf | Refusals mit Kategorie `reasoning_extraction` in Logs |
| 15 | Vorher/Nachher-Test mit getrennten Metriken für Form und Inhalt | Messung | 2510.08624: Form- und Inhaltstreue getrennt berichten | mittel (Fälle sammeln, Prüfer) | LLM-Prüfer belohnt Präsentation (RubricBench) | Zwei Spalten je Fall: Formerfüllt? Inhalt korrekt/belegt? (Prüfer blind zur Variante) |

## Teil 3: Grenzen

1. Die meisten Befunde stammen aus Snippets oder Abstracts; nur die drei Anthropic-Seiten sind voll gelesen. Zahlen vor Zitat an der Quelle prüfen.
2. Herstellerguides sind Selbstaussagen auf eigenen Tests ohne veröffentlichte Methodik.
3. Für die Kernfrage (Pflichtfeld „Empfehlung“ erzeugt Füllstoff; Begründung hinter der Regel hilft) gibt es keine kontrollierte Studie an Frontier-Modellen. Die Evidenz ist indirekt: Form-vs-Inhalt an einem offenen Modell, Formatzwang, CoT-Unfaithfulness.
4. Für Pre-Mortem, „was würde meine Meinung ändern“ und „consider the opposite“ bei LLMs wurde keine Evaluation gefunden; Forecasting-Daten deuten eher auf geringe Prompt-Effekte.
5. Hooks vs. Prosa: keine gemessene Compliance-Rate gefunden.
6. Debatten-Befunde stammen aus QA-Benchmarks mit eindeutiger Antwort; offene Entscheidungen sind nicht getestet.
7. IFScale testet Keyword-Einbau, nicht Verhaltensregeln; Gloaguen testet SWE-Aufgabenerfolg, nicht Kommunikationsqualität.
8. 18 Suchen; Google-Prompting-Guide nicht gesucht.
