"""Text heuristic: does a judge's evidence possibly cite a later fix of the same place?

True when the evidence names a commit hash other than the reviewed commit's own, says "Folge-Commit"
(follow-up commit) or "später ... repariert" (later ... fixed), and does not negate it. It checks no
order, place or cause, and nobody checked its hits by hand. The judges wrote German."""
import re

HX = re.compile(r'\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*[0-9])[0-9a-f]{7,40}\b')
NEG = re.compile(r'(nicht|nie|kein\w*)\s+(\w+\s+){0,3}(repariert|behoben|gefixt|korrigiert|geändert|angefasst)'
                 r'|unverändert|bis HEAD', re.I)
LATER = re.compile(r'Folge-?[Cc]ommit|später\w*\s+(\w+\s+){0,3}'
                   r'(repariert|behoben|gefixt|korrigiert|ersetzt|entfernt|geändert)')


def later_fix(evidence, own):
    other = [h for h in HX.findall(evidence) if not own.startswith(h)]
    return bool(other or LATER.search(evidence)) and not NEG.search(evidence)
