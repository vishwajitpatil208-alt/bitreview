#!/usr/bin/env python3
"""Triage submissions from the terminal.

    python cli.py                      # run all bundled samples
    python cli.py path/to/file.py      # triage one Python file
    python cli.py path/to/pr.diff      # triage a unified diff
"""

import sys
from pathlib import Path

from bitreview.pipeline import SAMPLES, load_references, triage


def show(path: Path, task: str, refs: dict) -> None:
    r = triage(path.read_text(), task, refs)
    print(f"\n{path.name}  ->  {r.decision.route.upper()}")
    for reason in r.decision.reasons:
        print(f"   - {reason}")
    if r.copy.checked:
        print(f"   copy check: nearest {r.copy.source}, overlap {r.copy.similarity:.0%}, "
              f"threshold {r.copy.threshold:.0%}")
    else:
        print(f"   copy check skipped: {r.copy.note}")


def main() -> None:
    paths = [Path(p) for p in sys.argv[1:]] or sorted((SAMPLES / "submissions").glob("*.py"))
    task = (SAMPLES / "task.md").read_text()
    refs = load_references()
    for p in paths:
        show(p, task, refs)


if __name__ == "__main__":
    main()
