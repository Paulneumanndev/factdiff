"""Command line: factdiff OLD NEW."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__, core

LABEL = {"figure": "FIGURE", "quote": "QUOTE", "name": "NAME", "negation": "NEGATION",
         "removed": "REMOVED", "added": "ADDED"}


def _short(text: str, n: int = 100) -> str:
    return text if len(text) <= n else text[: n - 1] + "\u2026"


def _where(c: core.Change) -> str:
    return f"{c.old_line or '–'}/{c.new_line or '–'}"


def render_text(report: core.Report) -> str:
    out = []
    for c in report.changes:
        head = f"{_where(c):<9} {LABEL[c.kind]:<9}"
        if c.kind in ("figure", "name"):
            out.append(f"{head} {c.old} -> {c.new}")
            out.append(f"    {_short(c.detail)}")
        elif c.kind == "quote":
            out.append(f"{head} \u201c{_short(c.old if c.old != '–' else c.new)}\u201d")
            out.append(f"    {c.detail}")
        elif c.kind == "negation":
            out.append(f"{head} {c.detail}")
            out.append(f"    was: {_short(c.old)}")
            out.append(f"    now: {_short(c.new)}")
        else:
            out.append(f"{head} {_short(c.old if c.kind == 'removed' else c.new)}")
            out.append(f"    facts: {c.detail}")
    s = report.summary
    n = lambda k, word: f"{s[k]} {word}{'' if s[k] == 1 else 's'}"
    out.append(f"\n{n('changes', 'fact change')} ({n('figure', 'figure')}, {n('quote', 'quote')}, {n('name', 'name')}, "
               f"{n('negation', 'negation')}, {s['removed']} removed, {s['added']} added); "
               f"{n('reworded_without_fact_change', 'sentence')} reworded without a fact change")
    return "\n".join(out)


def render_markdown(report: core.Report) -> str:
    s = report.summary
    lines = ["### Fact changes", "",
             f"{s['changes']} fact changes, {s['reworded_without_fact_change']} sentences reworded without one", "",
             "| Lines | Change | Before | After | Detail |", "|---|---|---|---|---|"]
    cell = lambda t: _short(t, 120).replace("|", "\\|").replace("\n", " ")
    for c in report.changes:
        lines.append(f"| {_where(c)} | {c.kind} | {cell(c.old)} | {cell(c.new)} | {cell(c.detail)} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="factdiff",
                                 description="Compare two versions of a text and list only the facts that changed.")
    ap.add_argument("--version", action="version", version=__version__)
    ap.add_argument("old", help="earlier version (file, or - for stdin)")
    ap.add_argument("new", help="later version (file)")
    ap.add_argument("-f", "--format", choices=("text", "markdown", "json"), default="text")
    ap.add_argument("--fail", action="store_true", help="exit 1 if any fact changed (for CI on AI edits)")
    a = ap.parse_args(argv)
    read = lambda p: sys.stdin.read() if p == "-" else Path(p).read_text(encoding="utf-8")
    report = core.diff(read(a.old), read(a.new))
    if a.format == "json":
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    else:
        print((render_markdown if a.format == "markdown" else render_text)(report))
    return 1 if a.fail and report.changes else 0


if __name__ == "__main__":
    sys.exit(main())
