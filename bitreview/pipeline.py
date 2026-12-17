"""End-to-end triage of one submission."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .checks import ChangedFile, Finding, from_code, is_test_path, parse_diff, run_checks
from .reviewer import draft_feedback
from .router import Decision, decide
from .similarity import CopyResult, check_copy

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


@dataclass
class Report:
    findings: list[Finding]
    copy: CopyResult
    decision: Decision
    feedback: str
    feedback_source: str


def load_references(folder: Path = SAMPLES / "references") -> dict[str, str]:
    return {p.name: p.read_text() for p in sorted(folder.glob("*.py"))}


def read_input(text: str) -> list[ChangedFile]:
    """Accept either a unified diff or a plain Python file."""
    is_diff = text.startswith(("diff --git ", "--- ")) and "\n+++ " in text
    return parse_diff(text) if is_diff else from_code(text)


def triage(text: str, task: str = "", references: dict[str, str] | None = None) -> Report:
    files = read_input(text)
    findings = run_checks(files)

    python = "\n".join(f.code for f in files if f.path.endswith(".py") and not is_test_path(f.path))
    if references is None:
        copy = CopyResult(False, note="no reference solutions for this task")
    elif not python.strip():
        copy = CopyResult(False, note="no Python code to compare")
    else:
        copy = check_copy(python, references)

    decision = decide(findings, copy)
    feedback, source = draft_feedback(task, files, findings, decision)
    return Report(findings, copy, decision, feedback, source)
