#!/usr/bin/env python3
import re
import subprocess
from pathlib import Path

REVIEWS = [
    Path("reviews/architecture/SYS-RISK-001.en.md"),
    Path("reviews/architecture/SYS-RISK-001.zh-CN.md"),
]
REF = re.compile(r"(\d{2}-[^:\s`]+\.md):(\d+)")


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def lines(text):
    return len(text.splitlines())


def restore(path, delta):
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"(?m)^---[ \t]*\n", text, maxsplit=2)
    if len(parts) == 3:
        prefix = parts[0] + "---\n" + parts[1] + "---\n"
        body = parts[2]
    else:
        prefix, body = "", text

    remaining = delta
    while remaining:
        updated = re.sub(r"(?m)^[ \t]*\n", "", body, count=remaining)
        removed = lines(body) - lines(updated)
        if not removed:
            break
        body = updated
        remaining -= removed

    if remaining:
        raise RuntimeError(f"{path}: cannot remove {remaining} blank lines")

    path.write_text(prefix + body, encoding="utf-8")


def main():
    refs = set()
    for review in REVIEWS:
        if review.exists():
            refs.update(
                match.group(1)
                for match in REF.finditer(review.read_text(encoding="utf-8"))
            )

    modified = set(git("diff", "--name-only").splitlines())

    for name in sorted(refs & modified):
        path = Path(name)
        if not path.is_file():
            continue
        try:
            original = git("show", f"HEAD:{name}")
        except subprocess.CalledProcessError:
            continue

        delta = lines(path.read_text(encoding="utf-8")) - lines(original)
        if delta > 0:
            restore(path, delta)
            print(f"{name}: removed {delta} blank lines")


if __name__ == "__main__":
    main()
