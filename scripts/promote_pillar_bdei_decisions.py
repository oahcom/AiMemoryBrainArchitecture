#!/usr/bin/env python3
import argparse
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PILLARS = (
    "01-system-architecture",
    "02-domain-model",
    "03-memory-brain",
    "04-memory-compiler",
    "09-security-governance",
    "10-storage-consistency",
)
MIRRORS = ("docs/en", "docs/zh-CN")
STATUS_FILES = {
    "core-entities.md",
    "phase-1-storage-trait-contract.md",
    "forget-fence-and-completion-contract.md",
}
SIGNOFF = "DECIDED (per 14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md)"

FRONTMATTER_RULES = (
    (r"^(\s*decision_status:\s*)Draft(\s*(?:#.*)?)$", r"\1DECIDED\2"),
    (r"^(\s*verification_status:\s*)Unverified(\s*(?:#.*)?)$", r"\1Verified\2"),
    (r"^(\s*normative_status:\s*)Informative(\s*(?:#.*)?)$", r"\1Normative\2"),
)

STATUS_PATTERN = re.compile(
    r"^(\s*Status:\s*)(.*(?:CANDIDATE|OPEN|ADR-BLOCKED).*)$",
    re.IGNORECASE,
)


def transform(text, filename):
    lines = text.splitlines(keepends=True)
    changed = False

    if lines and lines[0].strip() == "---":
        end = next(
            (i for i in range(1, len(lines)) if lines[i].strip() in ("---", "...")),
            None,
        )
        if end is not None:
            for i in range(1, end):
                for pattern, replacement in FRONTMATTER_RULES:
                    updated, count = re.subn(pattern, replacement, lines[i].rstrip("\r\n"))
                    if count:
                        ending = "\r\n" if lines[i].endswith("\r\n") else "\n" if lines[i].endswith("\n") else ""
                        lines[i] = updated + ending
                        changed = True
                        break

    if filename in STATUS_FILES:
        for i, line in enumerate(lines):
            match = STATUS_PATTERN.match(line.rstrip("\r\n"))
            if match:
                ending = "\r\n" if line.endswith("\r\n") else "\n" if line.endswith("\n") else ""
                lines[i] = match.group(1) + SIGNOFF + ending
                changed = True

    return "".join(lines), changed


def atomic_write(path, content, original_mode):
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, original_mode)
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def discover():
    for pillar in PILLARS:
        for directory in (
            ROOT / pillar,
            *(ROOT / mirror / pillar for mirror in MIRRORS),
        ):
            if directory.is_dir():
                yield from sorted(directory.rglob("*.md"))


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    changed_files = []
    errors = []

    for path in sorted(set(discover())):
        try:
            original = path.read_text(encoding="utf-8")
            updated, changed = transform(original, path.name)
            if not changed:
                continue

            changed_files.append(path)
            if args.apply:
                atomic_write(path, updated, path.stat().st_mode)
                print(f"UPDATED {path.relative_to(ROOT)}")
            else:
                print(f"WOULD UPDATE {path.relative_to(ROOT)}")
        except (OSError, UnicodeError) as exc:
            errors.append((path, exc))
            print(f"ERROR {path}: {exc}", file=sys.stderr)

    if errors:
        return 2

    if args.check:
        if changed_files:
            print(f"CHECK FAILED: {len(changed_files)} file(s) need promotion")
            return 1
        print("CHECK PASSED: all decisions already promoted")
        return 0

    print(f"APPLIED: {len(changed_files)} file(s) updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
