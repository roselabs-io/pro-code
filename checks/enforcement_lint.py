#!/usr/bin/env python3
"""Enforcement lint — every rule of a domain profile names what enforces it.

A rule is a top-level bullet under a `## Conventions` or `## Special-lint` heading of
`profiles/<domain>/implement-profile.md`. It ends with a tag `enforced-by: <a>, <b>` in backticks,
where each entry is either

  - a row name of the deterministic tier in `checks/README.md` (`doctrine-lint`, `coverage`, ...), or
  - `review:<lens>`, a lens of `graders/review.md`, or `review:<unit>`, a lens unit that
    `profiles/<domain>/graders/<unit>.md` ships.

Findings: a rule without a tag and an entry that names no check or lens.
Notes: a check of `checks/` (a tier row whose spec is a file of this directory) that no rule names.
A note is printed with a `note:` prefix and does not change the exit status; it is listed for a person.

Usage: enforcement_lint.py [repository-root]
Exit 0 if there is no finding, 1 if any finding.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

TAG = re.compile(r"`enforced-by:\s*([^`]+)`")
ROW = re.compile(r"^\|\s*\d+\s*\|\s*([^|]+?)\s*\|\s*([^|]*?)\s*\|")
SPEC_LINK = re.compile(r"\]\(([^)/]+)\)")
LENS = re.compile(r"^## \d+\. ([A-Za-z-]+) —", re.M)
RULE_HEADING = ("## Conventions", "## Special-lint")


def tier(root: Path) -> tuple[set[str], set[str]]:
    """Return every tier row name and the names of the rows whose spec is a file of `checks/`."""
    names: set[str] = set()
    owned: set[str] = set()
    for line in (root / "checks" / "README.md").read_text().splitlines():
        row = ROW.match(line)
        if not row:
            continue
        names.add(row.group(1))
        if SPEC_LINK.search(row.group(2)):
            owned.add(row.group(1))
    return names, owned


def lenses(root: Path) -> set[str]:
    return {m.lower() for m in LENS.findall((root / "graders" / "review.md").read_text())}


def rules(path: Path) -> list[tuple[int, str]]:
    """Return the (line, text) of each top-level bullet of the rule sections, continuation lines joined."""
    found: list[tuple[int, str]] = []
    in_rules = False
    for number, line in enumerate(path.read_text().splitlines(), start=1):
        if line.startswith("## "):
            in_rules = line.startswith(RULE_HEADING)
        elif in_rules and line.startswith("- "):
            if not line.startswith("- *("):
                found.append((number, line))
        elif in_rules and found and line.startswith("  ") and line.strip():
            number0, text = found[-1]
            found[-1] = (number0, text + " " + line.strip())
    return found


def lint(root: Path) -> tuple[list[str], list[str]]:
    names, owned = tier(root)
    review = lenses(root)
    findings: list[str] = []
    notes: list[str] = []
    named: set[str] = set()
    for profile in sorted((root / "profiles").glob("*/implement-profile.md")):
        if profile.parent.name.startswith("_"):
            continue
        units = {p.stem for p in (profile.parent / "graders").glob("*.md")}
        for number, text in rules(profile):
            where = f"{profile.relative_to(root)}:{number}"
            tag = TAG.search(text)
            if not tag:
                findings.append(f"{where}: rule names no enforcement (`enforced-by: ...`)")
                continue
            for entry in (e.strip() for e in tag.group(1).split(",")):
                if entry in names:
                    named.add(entry)
                elif entry.startswith("review:") and entry[7:] in review | units:
                    continue
                else:
                    findings.append(f"{where}: `{entry}` is neither a check of the tier nor a review lens")
    for name in sorted(owned - named):
        notes.append(f"note: checks/README.md: check `{name}` is named by no rule")
    return findings, notes


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    findings, notes = lint(root)
    for line in findings + notes:
        print(line)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
