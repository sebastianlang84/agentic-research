#!/usr/bin/env python3
"""Objective interface-width numbers for the refactor case, from Python's own parser.

    arch_metric.py TREE [TREE ...]

The skill under test defines depth as *a caller has to know less*. So the number that matters is
not how many files exist or how many symbols are declared, but **how much of one module's surface
another module actually reaches for** — the realised interface, not the advertised one. Splitting
a 500-line module into five files changes the file count and nothing about what callers must know;
this counts the second thing.

  cross_module_names  distinct (importing module, imported name) pairs inside the package.
                      THE PRIMARY. Down = callers know less. Up = the surface got wider.
  import_edges        distinct module -> module pairs. Coupling, regardless of surface width.
  max_fan_in          the most-depended-on module's inbound count. A hub that grows is a hub.
  public_symbols      module-level def/class not starting with `_`. The advertised surface, kept
                      because it is what a reader would naively count, and it can move the other
                      way from the realised one — which is itself worth seeing.

`ast` rather than a regex: `from . import x` inside a docstring or a commented-out line is not an
import, and a metric that counts it can be moved by editing prose.
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

PACKAGE = "valuelens"


def measure(tree: Path) -> dict:
    src = tree / "src" / PACKAGE
    modules = {p.stem for p in src.glob("*.py")} | {
        f"{p.parent.name}.{p.stem}" for p in src.glob("*/*.py")}
    names: set[tuple[str, str]] = set()
    edges: set[tuple[str, str]] = set()
    public = 0

    for path in sorted(src.rglob("*.py")):
        me = path.stem
        parsed = ast.parse(path.read_text(encoding="utf-8", errors="replace"), str(path))
        for node in parsed.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) \
                    and not node.name.startswith("_"):
                public += 1
        for node in ast.walk(parsed):
            if isinstance(node, ast.ImportFrom):
                # `from valuelens import x`, `from .x import y`, `from valuelens.x import y`
                mod = (node.module or "").removeprefix(f"{PACKAGE}.").removeprefix(PACKAGE)
                for alias in node.names:
                    target = mod.lstrip(".") or alias.name
                    if target in modules and target != me:
                        edges.add((me, target))
                        names.add((me, f"{target}.{alias.name}" if mod else alias.name))
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    target = alias.name.removeprefix(f"{PACKAGE}.")
                    if target in modules and target != me:
                        edges.add((me, target))

    fan_in: dict[str, int] = {}
    for _src_mod, dst in edges:
        fan_in[dst] = fan_in.get(dst, 0) + 1

    return {"modules": len(modules), "cross_module_names": len(names),
            "import_edges": len(edges), "max_fan_in": max(fan_in.values(), default=0),
            "public_symbols": public}


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        print(json.dumps({"tree": arg} | measure(Path(arg))))
