#!/usr/bin/env python3
"""Check SKILL.md and rules sizes, plus relative Markdown links.

Exit 0 when every check passes, 1 when any check fails.
Usage: python3 scripts/check_skill_budgets.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RULES_BUDGET = 6200
SKILL_LIMIT = 10000  # every SKILL.md must stay below this

LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE_RE = re.compile(r"^(```|~~~)")


def size(path: Path) -> int:
    return len(path.read_bytes())


def core_profile() -> list[str]:
    lines = (line.strip() for line in (REPO / "profiles" / "core.txt").read_text(encoding="utf-8").splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def iter_links(md: Path):
    in_fence = False
    for lineno, line in enumerate(md.read_text(encoding="utf-8").splitlines(), 1):
        if FENCE_RE.match(line.strip()):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        # Drop inline code spans so `[x](y)` examples are not checked.
        line = re.sub(r"`[^`]*`", "", line)
        for m in LINK_RE.finditer(line):
            yield lineno, m.group(1)


def broken_links() -> list[str]:
    files = {REPO / "README.md", *REPO.glob("rules/**/*.md"), *REPO.glob("skills/**/*.md")}
    bad = []
    for md in sorted(files):
        for lineno, target in iter_links(md):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("#"):
                continue
            path = (md.parent / target.split("#", 1)[0]).resolve()
            # A link that leaves the repo works only on the author's machine.
            if not path.exists() or REPO not in path.parents:
                bad.append(f"{md.relative_to(REPO)}:{lineno} -> {target}")
    return bad


def main() -> int:
    failures: list[str] = []

    n = size(REPO / "rules" / "AGENTS.md")
    print(f"rules/AGENTS.md: {n} B (budget {RULES_BUDGET})")
    if n > RULES_BUDGET:
        failures.append(f"rules/AGENTS.md {n} B > {RULES_BUDGET}")

    names = core_profile()
    present = sorted(p.parent.name for p in REPO.glob("skills/*/SKILL.md"))
    if sorted(names) != present:
        failures.append(f"profiles/core.txt and skills/ differ: {sorted(set(names) ^ set(present))}")
    print(f"\nSKILL.md sizes ({len(names)} skills, limit {SKILL_LIMIT}):")
    for name in names:
        skill = REPO / "skills" / name / "SKILL.md"
        if not skill.exists():
            continue
        n = size(skill)
        print(f"  {name:<22} {n:>6} B")
        if n >= SKILL_LIMIT:
            failures.append(f"{name}/SKILL.md {n} B >= {SKILL_LIMIT}")

    bad = broken_links()
    print(f"\nbroken relative links: {len(bad)}")
    failures.extend(f"broken link {b}" for b in bad)

    vc = (REPO / "skills" / "verify-claim" / "SKILL.md").read_text(encoding="utf-8")
    if "robin-acceptance" not in vc:
        failures.append("verify-claim/SKILL.md does not point to robin-acceptance")
    if re.search(r"(完整需求验收|验收交接)[^。\n]*robin-code-review", vc):
        failures.append("verify-claim/SKILL.md routes full acceptance to robin-code-review")

    if failures:
        print("\nFAIL:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("\nPASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
