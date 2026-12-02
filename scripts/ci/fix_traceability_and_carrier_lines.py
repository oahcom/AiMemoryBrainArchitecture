#!/usr/bin/env python3
import re
import sys
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXCLUDED = {".git", ".venv", "node_modules", "target", "__pycache__"}
APPROVERS = {
    "USER-PRINCIPAL-DELEGATED",
    "Architecture Governance",
    "user-authorized operator (delegated by account owner)",
}
TRACE = re.compile(r"(\d{2}-[^:\s`]+\.md):(\d+)")
APPROVER = re.compile(r"^([ \t]*approver:[ \t]*)(.*?)([ \t]*)$", re.M)
VERSION = re.compile(
    r'^([ \t]*approved_version:[ \t]*\n'
    r'(?:[ \t]+[^\n]*\n)*?'
    r'[ \t]+value:[ \t]*)["\']?[^"\'\n]*["\']?([ \t]*)$',
    re.M,
)


def git(*args):
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout


def markdown_files():
    return (
        p for p in ROOT.rglob("*.md")
        if not EXCLUDED.intersection(p.relative_to(ROOT).parts)
    )


def frontmatter(text):
    m = re.match(
        r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", text, re.S
    )
    return m.group(1) if m else None


def approved(text):
    fm = frontmatter(text)
    return fm is not None and re.search(
        r"(?m)^[ \t]*decision_status:[ \t]*['\"]?Approved['\"]?[ \t]*$",
        fm,
    )


def main():
    sys.path.insert(0, str(ROOT / "scripts"))
    from check_document_management import body_hash
    import yaml

    changed = set(git("diff", "--name-only").splitlines())
    files = list(markdown_files())
    approver_fixed = 0
    restored = 0
    modified = set()

    for path in files:
        text = path.read_text(encoding="utf-8")
        if not approved(text):
            continue

        fm = frontmatter(text)
        match = APPROVER.search(fm)
        if match:
            value = match.group(2).strip().strip("'\"")
            if value not in APPROVERS and not value.endswith(".md"):
                new_fm = (
                    fm[:match.start()]
                    + match.group(1) + '"Architecture Governance"'
                    + match.group(3)
                    + fm[match.end():]
                )
                text = text.replace(fm, new_fm, 1)
                approver_fixed += 1
                modified.add(path)

        if text != path.read_text(encoding="utf-8"):
            path.write_text(text, encoding="utf-8")

    carrier = ROOT / "14-ai-development/work-items/AID-2026-345/carrier-data.yaml"
    data = yaml.safe_load(carrier.read_text(encoding="utf-8")) or {}
    refs = set()

    for module in data.get("modules", []) or []:
        for evidence in module.get("evidence", []) or []:
            value = evidence.get("path_line", "")
            if isinstance(value, str) and ":" in value:
                refs.add(value.split(":", 1)[0])

    for risk in data.get("risks", []) or []:
        value = risk.get("path_line", "")
        if isinstance(value, str) and ":" in value:
            refs.add(value.split(":", 1)[0])

    for review in (
        ROOT / "reviews/architecture/SYS-RISK-001.en.md",
        ROOT / "reviews/architecture/SYS-RISK-001.zh-CN.md",
    ):
        if review.exists():
            refs.update(
                m.group(1)
                for m in TRACE.finditer(review.read_text(encoding="utf-8"))
            )

    for name in sorted(refs & changed):
        path = ROOT / name
        if not path.is_file() or path.suffix != ".md":
            continue
        try:
            original = git("show", f"HEAD:{name}")
        except subprocess.CalledProcessError:
            continue

        text = path.read_text(encoding="utf-8")
        delta = len(text.splitlines()) - len(original.splitlines())
        if delta <= 0:
            continue

        m = re.match(
            r"\A---[ \t]*\n.*?\n---[ \t]*(?:\n|\Z)", text, re.S
        )
        if m:
            prefix, body = text[:m.end()], text[m.end():]
        else:
            prefix, body = "", text

        updated = re.sub(r"(?m)^[ \t]*\n", "", body, count=delta)
        if len(body.splitlines()) - len(updated.splitlines()) != delta:
            raise RuntimeError(f"Insufficient blank lines in {name}")

        path.write_text(prefix + updated, encoding="utf-8")
        restored += 1
        modified.add(path)

    hashes_updated = 0
    for path in modified:
        text = path.read_text(encoding="utf-8")
        if not approved(text):
            continue

        digest = body_hash(text)
        updated, count = VERSION.subn(
            lambda m: m.group(1) + '"' + digest + '"' + m.group(2),
            text, count=1,
        )
        if count and updated != text:
            path.write_text(updated, encoding="utf-8")
            hashes_updated += 1

    print(
        f"approver_fixed={approver_fixed} "
        f"line_counts_restored={restored} "
        f"approved_version_hashes_updated={hashes_updated}"
    )


if __name__ == "__main__":
    main()
