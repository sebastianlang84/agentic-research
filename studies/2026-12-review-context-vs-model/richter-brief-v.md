# Befunde beurteilen (Vortest, 2026-12-08)

Zwei Prüfer haben denselben Commit unabhängig geprüft. Du entscheidest je Befund, ob er ein **echter
Fehler** ist. Du erfährst nicht, wer welchen Bericht schrieb; rate es nicht.

Gegeben (unter `~/dev/research/review/`):

- `faelle4/<fall>/change.diff`: der geprüfte Commit (erste Zeile: voller Hash).
- `faelle4/<fall>/quelle.json`: Repo und Commit.
- `richter/<fall>/A.md` und `richter/<fall>/B.md`: die beiden Berichte.

Repos unter `~/dev/<repo>` darfst du nur lesen (`git show`, `git log`, `rg`, Dateien lesen).
Nie Branch wechseln, nie schreiben außer deiner Ausgabedatei. Lies sonst nichts unter `review/`.

Vorgehen:

1. Sammle alle Befunde beider Berichte. Fasse Befunde zusammen, die denselben Mechanismus an derselben
   Stelle meinen. Reine Stil-, Doku- oder Testwünsche ohne falsches Verhalten sind keine Befunde;
   nimm sie nicht auf.
2. Prüfe jeden Befund am Code des Commits. Spätere Commits (`git log <hash>..HEAD -- <datei>`) sind ein
   starkes Indiz: Wurde die Stelle später so repariert, ist der Befund echt.
3. Urteil je Befund:
   - `echt`: Der Code verhält sich bei einer realistischen Eingabe falsch; du kannst Eingabe und falsches
     Ergebnis nennen.
   - `nicht_echt`: Der Befund ist falsch (der Code tut das Richtige) oder rein hypothetisch.
   - `unklar`: Du kannst es mit vertretbarem Aufwand nicht entscheiden.
   Schwere: `hoch` (falsches Ergebnis, Datenverlust, stiller Ausfall im Normalbetrieb) oder `niedrig`.

Ausgabe: `richter/<fall>/urteil-<richter>.json`, genau ein JSON-Objekt:

```json
{"fall": "v-01", "befunde": [
  {"nr": 1, "stelle": "datei::funktion", "mechanismus": "1 Satz", "in_A": true, "in_B": false,
   "urteil": "echt|nicht_echt|unklar", "schwere": "hoch|niedrig", "beleg": "≤ 40 Wörter"}]}
```

Antworte am Ende nur mit der Zahl der Befunde je Urteil.
