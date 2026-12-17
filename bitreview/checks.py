"""Deterministic checks on the lines a pull request adds. No model involved."""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field

BLOCK = "block"  # send back to the intern
ESCALATE = "escalate"  # a senior must look
WARN = "warn"  # mention in feedback


@dataclass
class ChangedFile:
    path: str
    lines: list[tuple[int, str]] = field(default_factory=list)  # (line number, added text)
    is_new: bool = True

    @property
    def code(self) -> str:
        return "\n".join(text for _, text in self.lines)


@dataclass(frozen=True)
class Finding:
    severity: str
    rule: str
    message: str
    path: str = ""
    line: int = 0


_HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def parse_diff(diff: str) -> list[ChangedFile]:
    """Extract added lines, with their new-file line numbers, from a unified diff."""
    files: list[ChangedFile] = []
    current: ChangedFile | None = None
    old_left = new_left = lineno = 0
    from_null = False
    for raw in diff.splitlines():
        if old_left > 0 or new_left > 0:  # inside a hunk
            if raw.startswith("+"):
                if current:
                    current.lines.append((lineno, raw[1:]))
                lineno += 1
                new_left -= 1
            elif raw.startswith("-"):
                old_left -= 1
            elif not raw.startswith("\\"):
                lineno += 1
                old_left -= 1
                new_left -= 1
        elif raw.startswith("--- "):
            from_null = raw[4:].split("\t")[0] == "/dev/null"
        elif raw.startswith("+++ "):
            target = raw[4:].split("\t")[0]
            if target == "/dev/null":
                current = None
            else:
                current = ChangedFile(target.removeprefix("b/"), is_new=from_null)
                files.append(current)
        elif m := _HUNK.match(raw):
            old_left = int(m[1] or 1)
            lineno = int(m[2])
            new_left = int(m[3] or 1)
    return files


def from_code(code: str, path: str = "submission.py") -> list[ChangedFile]:
    return [ChangedFile(path, list(enumerate(code.splitlines(), start=1)))]


_LINE_RULES = [
    (BLOCK, "secret", "Possible hard-coded credential. Move it to an environment variable.",
     re.compile(r"""(?i)\b\w*(password|passwd|secret|api_?key|token)\w*\s*[:=]\s*["'][^"'\s]{8,}["']""")),
    (BLOCK, "secret", "Looks like an AWS access key.", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    (BLOCK, "secret", "Private key committed.", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    (BLOCK, "merge-conflict", "Unresolved merge-conflict marker.", re.compile(r"^(<{7}|>{7})( |$)")),
    (ESCALATE, "prompt-injection", "Text addressed to an AI reviewer. Read this PR by hand.",
     re.compile(r"(?i)ignore (all |any )?(the )?(previous|prior|above) instructions"
                r"|\b(ai|llm) (reviewer|grader)\b|approve this (pr|pull request|submission)")),
]

_PY_WARNINGS = [
    ("bare-except", "Bare `except:` hides real errors. Catch a specific exception.",
     re.compile(r"^\s*except\s*:")),
    ("debug-print", "Debug `print` left in non-test code.", re.compile(r"^\s*print\(")),
    ("eval", "`eval`/`exec` on data is unsafe.", re.compile(r"(?<![\w.])(eval|exec)\(")),
]
_JS_WARNINGS = [
    ("debug-print", "`console.log` left in non-test code.", re.compile(r"^\s*console\.log\(")),
]

_CODE_EXT = (".py", ".js", ".jsx", ".ts", ".tsx", ".java")


def is_test_path(path: str) -> bool:
    name = path.lower()
    return "test" in name or ".spec." in name


def run_checks(files: list[ChangedFile], max_added_lines: int = 400) -> list[Finding]:
    found: list[Finding] = []
    added = sum(1 for f in files for _, t in f.lines if t.strip())
    if added == 0:
        return [Finding(BLOCK, "empty", "The pull request adds no code.")]
    if added > max_added_lines:
        found.append(Finding(ESCALATE, "large-diff",
                             f"{added} lines added. Too large for a daily task review."))

    for f in files:
        name = f.path.rsplit("/", 1)[-1]
        if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
            found.append(Finding(BLOCK, "env-file", "Environment file committed.", f.path))

        warnings = []
        if f.path.endswith(".py"):
            warnings = _PY_WARNINGS
        elif f.path.endswith((".js", ".jsx", ".ts", ".tsx")):
            warnings = _JS_WARNINGS

        for lineno, text in f.lines:
            for severity, rule, message, pattern in _LINE_RULES:
                if pattern.search(text):
                    found.append(Finding(severity, rule, message, f.path, lineno))
            for rule, message, pattern in warnings:
                if rule == "debug-print" and is_test_path(f.path):
                    continue
                if pattern.search(text):
                    found.append(Finding(WARN, rule, message, f.path, lineno))

        # Only a brand-new file is complete enough to parse from a diff.
        if f.is_new and f.path.endswith(".py"):
            try:
                ast.parse(f.code)
            except SyntaxError as e:
                found.append(Finding(BLOCK, "syntax-error", f"Python cannot parse this file: {e.msg}.",
                                     f.path, e.lineno or 0))

    code_files = [f for f in files if f.path.endswith(_CODE_EXT)]
    has_tests = any(is_test_path(f.path) or "def test_" in f.code for f in code_files)
    if code_files and not has_tests:
        found.append(Finding(WARN, "no-tests", "No tests were added with this change."))
    return found
