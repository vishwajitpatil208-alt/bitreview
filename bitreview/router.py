"""Turn findings into a queue decision. Plain rules, so a mentor can audit every one."""

from __future__ import annotations

from dataclasses import dataclass

from .checks import BLOCK, ESCALATE, WARN, Finding
from .similarity import CopyResult

RETURN = "Return to intern"
SENIOR = "Senior review"
QUICK = "Quick review"


@dataclass
class Decision:
    route: str
    reasons: list[str]


def decide(findings: list[Finding], copy: CopyResult, max_warnings: int = 3) -> Decision:
    blocks = [f.message for f in findings if f.severity == BLOCK]
    escalations = [f.message for f in findings if f.severity == ESCALATE]
    if copy.flagged:
        escalations.append(
            f"{copy.similarity:.0%} structural overlap with {copy.source} (flag level for this "
            f"task: {copy.threshold:.0%}). Compare the two before drawing a conclusion."
        )
    warnings = [f.message for f in findings if f.severity == WARN]
    if len(warnings) >= max_warnings:
        escalations.append(f"{len(warnings)} code-quality warnings in one pull request.")

    # Escalations win: a suspected injection or copy needs a person, even if the PR also fails a check.
    if escalations:
        return Decision(SENIOR, escalations + blocks)
    if blocks:
        return Decision(RETURN, blocks)
    return Decision(QUICK, warnings or ["All automated checks passed. Mentor confirms and merges."])
