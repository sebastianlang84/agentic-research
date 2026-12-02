# Literatur zu Harness, Sessions, Subagents und Context Engineering (2026-12-02)

Frage (Sebastian, 01.12.): Gibt es Literatur dazu, wie man ein System wie unseres (Harness, Sessions,
Subsessions, Subagents, Context Engineering, AGENTS.md, Skills) optimal betreibt?
Gelesen von zwei Opus-Subagenten (Inhaltsverzeichnis plus passende Kapitel, nicht vollständig);
Stichproben von chief nachgeprüft: Johnson S. 113–115 („Traces to“, TRANSITIONAL mit Eigentümer,
Datum, Vertrag), MAST S. 8 (+15,6 % durch Zielprüfung), Fowler („the one missing fact“, „Cognitive
Locality“). Alle Quellen liegen in Paperless (ids 26–34).

## Urteil je Quelle

| Paperless | Quelle | Nützlich | Grund |
|---|---|---|---|
| 33 | Johnson, Harness Engineering (Leanpub, 866 S.) | teilweise, behalten | 2/3 Code- und Framework-Themen; Kap. 12, 16, 28, 30, 47–49, 56, 62 passen. Praxis des Autors, nicht gemessen. |
| 34 | García, Context Engineering (Manning MEAP v4, 363 S.) | wenig | Lehrbuch-Überblick; brauchbar S. 156 (Rückgabe-Vertrag), S. 183 (Drift), S. 311. S. 41 widerspricht unserer Regel „Ziel mit Grund“. |
| 30 | MAST, Why Do Multi-Agent LLM Systems Fail (NeurIPS 2025) | ja | Einzige empirische Quelle (1642 Traces, 14 Fehlermodi). Struktur schlägt Prompt. GPT-4-Generation. |
| 32 | Fowler/Garg, The Orchestrator's Tax (2026-07) | ja | Konkrete Regeln für Schnitt und Statusabfragen; Test „ein fehlender Fakt“. Ein Vorfall, nichts gemessen. |
| 29 | Anthropic, When to fold subagents (2026-10) | ja | Kriterien für Subagents; Eval-Methode für Regeländerungen. |
| 27 | Cognition, Don't Build Multi-Agents (2025-06) | teilweise | „Aktionen tragen implizite Entscheidungen“; Aussagen zu Claude Code veraltet. |
| 31 | Thoughtworks Radar, Subagents | teilweise | Bestätigt Fowler: 2–4 Subagents, Nutzen nicht gemessen. |
| 28 | Survey of Context Engineering | nein | Katalog, nichts Neues. |
| 26 | LangChain Deep Agents | nein | Framework-Werbung. |

## Ideen, nach unseren Problemen

Probleme: 1 Grund geht bei Übergaben verloren; 2 Form statt Zweck; 3 Regelballast, Wirkung ungetestet;
4 Aufteilen und Berichten; 5 falsche Statusmeldungen.

| # | Idee | Quelle | Problem | Bei uns |
|---|---|---|---|---|
| 1 | Jede Regel nennt ihren Zweck („Traces to“); befristete Regeln erlöschen, wenn der Zweck entfällt, nicht nur nach Datum | Johnson S. 113–115 | 1, 3 | Fehlt: Zwecke stehen seit 29.11. nur in regel-herkunft.md als Zitat; P3 kennt nur Datum. Hätte den Fall M1a verhindert. |
| 2 | Rückmeldung von Subs enthält getroffene Entscheidungen, Annahmen und Beleg je Behauptung | García S. 156; Cognition S. 3; MAST S. 8 | 1, 5 | parallel-agents verlangt Dateien, Änderungen, Checks, Offenes; Entscheidungen und Belege fehlen. |
| 3 | Vor einer neuen Regel fragen: Würde ein kompetenter Agent mit dem einen fehlenden Fakt richtig entscheiden? Dann nur den Fakt notieren | Fowler S. 8 | 3, 2 | Fehlt in context-engineering. |
| 4 | Jeder Fehlerfall wird ein Testfall; je Regel ein Fall; mehrfach laufen; gekippte Fälle ansehen; Baseline nur mit Grund verschieben | Johnson Kap. 28, 30; Anthropic S. 9, 12 | 3 | Teilweise (Baseline, Wiederholung); stehendes Set aus Fehlern fehlt. |
| 5 | Prüfung gegen das übergeordnete Ziel, nicht gegen Formmerkmale; Struktur (wer prüft, schließt) statt Prompt | MAST S. 8, 25, 27; Anthropic S. 13 | 5, 2 | M3 prüft fertige Arbeit; Statusmeldungen ungeprüft; kb close prüft nichts mechanisch. |
| 6 | Schnitt nach gemeinsamem Denkmodell, nicht nach Aufgabentyp; 2–4 Agenten je Welle; überlappende Dateien heißt zusammenlegen | Fowler S. 6–7; Anthropic S. 7; Thoughtworks S. 2 | 4 | Fehlt; parallel-agents regelt nur Dateibesitz. |
| 7 | Subagent nur bei messbarer Kontextaufblähung, echter Parallelität oder Tool-Konflikt; sonst Skill im Main | Anthropic S. 4, 6 | 4 | Gegengewicht zu W17/A12 fehlt. |
| 8 | Nie volle Transkripte für Statusabfragen laden | Fowler S. 3, 5, 7 | 4 | A12 verbietet Polling, nicht das Laden. |
| 9 | Skills an Subs ausdrücklich nennen (Pfad), sie werden nicht vererbt | Fowler S. 7–8 | 1 | Fehlt. |
| 10 | Offene Fragen in Briefs tragen immer einen Default; tragende Annahmen vor dem Start prüfen | Johnson S. 576–580 | 1 | Teilweise (W4, W24). |
| 11 | Korrektur in fünf Feldern weitergeben: Aktion, erwartet, tatsächlich mit Beleg, Herkunft, nächste Bedingung | Johnson S. 607 | 1 | Fehlt. |
| 12 | Regeln mit Rang: unbedingt / Standard mit genannter Ausnahme / Vorliebe; Standard ohne Ausnahme ist unfertig | Johnson S. 110–113 | 2, 3 | Fehlt; „never“ wird absolut gelesen (sources.md). |
| 13 | Fehler nach MAST-Modi zählen (call-doctor taggt), um Wirkung von Regeländerungen zu sehen | MAST S. 2, 6, 9 | 3, 5 | Fehlt. |
| 14 | Regelaudit je Regel: „Bildet das die Realität noch ab?“ | Johnson S. 116, 352, 733 | 1, 3 | Teilweise (P3, W27). |

Schon abgedeckt und bestätigt: „sei vorsichtiger“ ist kein Patch; Bestätigungs-Gates vor dem Spawn werden blind abgenickt (Fowler S. 8, deckt sich mit A4).
