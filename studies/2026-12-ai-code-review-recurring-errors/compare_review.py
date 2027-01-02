"""One independent tool-free review or adjudication. Persist before moving on."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import time

from audit import trace
from chamber import HOST, ROOT, write
from components import read
from evidence import passed
from objections import review_items

DATA = ROOT.parent / "1381"
HARNESS = HOST / ".agents/skills/using-harnesses/scripts/review.py"
END = "===REVIEW COMPLETE==="
RULES = """Prüfe nur die bereits nummerierten Beanstandungen. Keine neuen Befunde.
Arbeite jede Nummer einzeln ab. Verfolge Eingabe, Erreichbarkeit, tatsächlichen Aufrufer und Auswirkung anhand der vorliegenden Belege. Ein vorstellbarer ungültiger Eingang allein genügt nicht. Eine fehlende Reproduktion widerlegt keinen Fehler. Bestätige einen konkreten erreichbaren Fehler mit KEEP. Nur wenn eine konkrete Stelle oder garantierte Vorbedingung den Vorwurf widerlegt, verwende DROP. Bei fehlendem Nachweis oder mehreren Deutungen verwende OPEN. Falls ein Vorwurf mehrere Teile hat, behalte ihn, sobald einer zutrifft oder offen bleibt.
Antworte je Nummer in genau einer Zeile, beginnend mit der Nummer ohne Satzzeichen, einem Leerzeichen und KEEP, DROP oder OPEN. Danach ein Leerzeichen und die konkrete Begründung mit Datei und Zeilennummer. Bei DROP beginne die Begründung zwingend mit einem Beleg aus den nummerierten Quelldateien im Format Dateiname:Zeilennummer «wortgetreuer Ausschnitt dieser Zeile» (mindestens acht Zeichen). Erkläre dann die garantierte Vorbedingung und ihren Widerspruch zur Beanstandung. Ohne passenden Beleg OPEN. Nutze keine weiteren Zeilen außer der Schlussmarke."""
CONTEXT_NOTE = """Die Auszüge zeigen den Ausgangsstand und einschlägige Schnittstellen. Im Änderungsbereich hat der Diff Vorrang. Beurteile nur die vorgelegte Änderung."""
VERIFY = (
    """Überprüfe die Beanstandungen zum folgenden Arbeitsauftrag anhand von Änderung und Kontext. """
    + CONTEXT_NOTE
    + "\n"
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def packet(i):
    # Generate the same base excerpts once. Charge generation to each actual use.
    out = DATA / "context" / str(i)
    receipt = out / "cost"
    if not receipt.exists():
        from context_sources import context

        out.mkdir(parents=True, exist_ok=True)
        start = time.perf_counter()
        cpu = time.process_time()
        text = context(i)
        if not text.strip() or len(text) > 20000:
            raise ValueError(f"Check context {i}")
        (out / "sources").write_text(text)
        write(
            receipt,
            dict(
                cpu=time.process_time() - cpu,
                wall=time.perf_counter() - start,
                sha=digest(text.encode()),
            ),
        )
    data = read(receipt)
    text = (out / "sources").read_text()
    if data["sha"] != digest(text.encode()):
        raise RuntimeError("Context changed")
    return text, data


def grounded(reason, sources):
    """Check that the citation actually occurs. Semantic correctness is audited separately."""
    m = re.fullmatch(r"(\S+):(\d+) «([^»]{8,})» (.+)", reason)
    if (
        not m
        or len(m[4].split()) < 6
        or re.search(
            r"(?i)(nicht reproduzier|nicht nachstell|keine reproduktion|could not reproduce|unable to reproduce)",
            m[4],
        )
    ):
        return False
    for block in sources.split("\n\n"):
        header, _, body = block.partition("\n")
        filename = header.split(":")[0]
        if filename == m[1] or filename.endswith("/" + m[1]):
            for line in body.splitlines():
                n, _, excerpt = line.partition(": ")
                if n == m[2] and len(m[3].strip()) >= 8 and m[3] in excerpt:
                    return True
    return False


def verify_lines(text, items, sources=""):
    """Malformed or ambiguous verification must not delete an objection."""
    indices = {}
    for line in text.splitlines():
        m = re.fullmatch(r"(\d+) (KEEP|DROP|OPEN) (.+)", line.strip())
        if not m or int(m[1]) in indices:
            return ["OPEN"] * len(items), False
        value = m[2]
        if value == "DROP" and not grounded(m[3], sources):
            value = "OPEN"
        indices[int(m[1])] = value
    if set(indices) != set(range(1, len(items) + 1)):
        return ["OPEN"] * len(items), False
    return [indices[k] for k in sorted(indices)], True


def call(dest, brief, diff, i=None, items=None):
    dest.mkdir(parents=True, exist_ok=True)
    inputs = {"task": brief, "change.diff": diff or "(No change)"}
    cost = {}
    if i is not None:
        inputs["sources"], cost = packet(i)
    if items is not None:
        inputs["rules"] = RULES
        inputs["objections"] = "\n\n".join(
            f"Nummer {j}\n{text}" for j, text in enumerate(items, 1)
        )
    signature = {k: digest(v.encode()) for k, v in inputs.items()}
    manifest = dest / "started"
    if manifest.exists() and read(manifest) != signature:
        raise RuntimeError(f"Review input mismatch {dest}")
    if (dest / "receipt").exists():
        return read(dest / "receipt")
    if not (dest / "return").exists():
        if manifest.exists():
            raise RuntimeError(f"Check interrupted review {dest}")
        for key, text in inputs.items():
            (dest / key).write_text(text)
        args = ["python3", HARNESS, "codex", "--foreground", "--effort", "medium"]
        if items is not None:
            args.extend(["--rules", dest / "rules"])
        args.extend(dest / k for k in inputs if k != "rules")
        write(manifest, signature)
        start = time.monotonic()
        with (dest / "path").open("x") as out, (dest / "err").open("x") as err:
            proc = sp.run(
                args,
                stdout=out,
                stderr=err,
                cwd=dest,
                env=dict(
                    os.environ,
                    XDG_CONFIG_HOME=str(ROOT / "review-settings"),
                    TMPDIR="/tmp",
                ),
            )
        write(
            dest / "return", dict(elapsed=time.monotonic() - start, rc=proc.returncode)
        )
    status = read(dest / "return")
    if status["rc"]:
        raise RuntimeError(f"Harness exit {status['rc']}: {dest}")
    run = Path((dest / "path").read_text().splitlines()[0])
    for name in ["out.md", "log.jsonl"]:
        if not (dest / name).exists():
            shutil.copyfile(run / name, dest / name)
    text = (dest / "out.md").read_text().strip()
    if not text.endswith(END) or text.count(END) != 1:
        raise ValueError(f"Incomplete review {dest}")
    text = text[: -len(END)].strip()
    if not text:
        raise ValueError(f"Empty review {dest}")
    events = [
        json.loads(line) for line in (dest / "log.jsonl").read_text().splitlines()
    ]
    (thread,) = [r["thread_id"] for r in events if r["type"] == "thread.started"]
    (usage,) = [r["usage"] for r in events if r["type"] == "turn.completed"]
    evidence = trace(thread, usage, False)
    if not evidence["verified"]:
        raise ValueError(f"Missing usage or model mismatch {dest}")
    result = dict(
        **status, thread=thread, usage=usage, proof=evidence, context=cost, verdict=text
    )
    if items is None:
        result["passed"] = passed(text)
    else:
        result["votes"], result["parsed"] = verify_lines(text, items, inputs["sources"])
    write(dest / "receipt", result)
    return result


def decide(policy, dest, brief, diff, i, original=None):
    if policy == "A":
        return dict(
            review=original,
            verdict=original["verdict"],
            passed=original["passed"],
            verification=None,
        )
    if policy == "B":
        enriched = (
            brief.replace("aus dem Diff belegte", "aus Diff und Kontext belegte", 1)
            + "\n"
            + CONTEXT_NOTE
        )
        base = call(dest / "read", enriched, diff, i)
    elif policy == "C":
        base = original or call(dest / "read", brief, diff)
    else:
        raise ValueError(policy)
    answer = dict(
        review=base, verdict=base["verdict"], passed=base["passed"], verification=None
    )
    if policy != "C" or base["passed"]:
        return answer
    items = review_items(dict(review=base))
    verifier = call(dest / "verify", VERIFY + brief.split("\n", 1)[-1], diff, i, items)
    keep = [
        v for v, vote in zip(items, verifier["votes"], strict=True) if vote != "DROP"
    ]
    answer.update(verification=verifier, passed=not keep)
    if len(keep) != len(items):
        answer["verdict"] = "\n\n".join(keep) if keep else "No findings."
    return answer
