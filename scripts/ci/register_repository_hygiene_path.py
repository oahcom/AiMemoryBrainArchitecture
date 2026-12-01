#!/usr/bin/env python3
"""Register one new file path in the repository-hygiene admission allowlist.

The admission policy lives in `scripts/ci/check_repository_hygiene.py` as
constants, and that is where a legitimate new file has to be registered. This
tool exists so the registration is one command with one verdict instead of a
trial-and-error loop against CI:

    python scripts/ci/register_repository_hygiene_path.py \
        --path scripts/ci/config/base-health-allowlist.yaml --class data

It prints the diff and changes nothing. `--apply` writes it.

It is an assistant, not a policy author. It refuses a glob, a prefix, an
absolute path, a `..` segment, a prohibited path, a root scratch file and any
working-copy or build-output directory; and it only ever produces a rule that
`is_allowed_new_path()` reads. `source` and `document` are suffix classes --
an existing suffix rule already admits those files, so the tool reports that
no registration is needed rather than adding a redundant exact path.

Exit codes: 0 registered / already admitted / already registered, 2 refused,
1 internal error (the produced rule did not admit the path).
"""

import argparse
import difflib
import importlib.util
import sys
import tempfile
from pathlib import Path

CHECKER_RELATIVE = Path("scripts") / "ci" / "check_repository_hygiene.py"

EXACT_PATH_CONSTANTS = {
    "config": "ALLOWED_CONFIG_PATHS",
    "data": "ALLOWED_DATA_PATHS",
}


def load_checker(path):
    spec = importlib.util.spec_from_file_location("hygiene_checker", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def insert_entry(text, constant, path):
    """Insert one quoted path into a frozenset literal, keeping it sorted."""
    opener = f"{constant} = frozenset({{\n"
    start = text.index(opener) + len(opener)
    end = text.index("\n})", start)
    body = text[start:end].splitlines()

    entry = f'    "{path}",'
    key = f'"{path}",'

    index = len(body)
    for position, line in enumerate(body):
        stripped = line.strip()
        if stripped.startswith('"') and stripped > key:
            index = position
            break

    new_body = body[:index] + [entry] + body[index:]
    return text[:start] + "\n".join(new_body) + text[end:]


def refusal(message):
    print(f"::error::registration refused: {message}", file=sys.stderr)
    return 2


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Register one exact new-file admission path."
    )
    parser.add_argument("--path", required=True, help="repository-relative path")
    parser.add_argument(
        "--class",
        dest="category",
        required=True,
        choices=["source", "document", "config", "data"],
    )
    parser.add_argument("--root", default=".", help="repository root (default: .)")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="write the rule; without it only the diff is printed",
    )
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    checker_path = root / CHECKER_RELATIVE
    if not checker_path.is_file():
        print(f"::error::no checker at {checker_path}", file=sys.stderr)
        return 1

    checker = load_checker(checker_path)

    try:
        path = checker.validate_new_path_registration(args.path, args.category)
    except checker.RegistrationRefused as exc:
        return refusal(str(exc))

    if checker.is_allowed_new_path(path):
        print(f"already admitted: '{path}' needs no registration")
        return 0

    constant = EXACT_PATH_CONSTANTS.get(args.category)
    if constant is None:
        return refusal(
            f"'{path}' is a {args.category} file but no suffix rule admits it"
        )

    original = checker_path.read_text(encoding="utf-8")
    updated = insert_entry(original, constant, path)

    # The produced rule must be one the gate itself reads. Verify on a copy
    # before printing or writing anything: a registration tool that can emit a
    # rule the checker ignores is a false green with a paper trail.
    with tempfile.TemporaryDirectory() as tempdir:
        candidate = Path(tempdir) / "candidate_checker.py"
        candidate.write_text(updated, encoding="utf-8")
        if not load_checker(candidate).is_allowed_new_path(path):
            print(
                f"::error::internal: the produced {constant} entry does not "
                f"admit '{path}'",
                file=sys.stderr,
            )
            return 1

    diff = difflib.unified_diff(
        original.splitlines(keepends=True),
        updated.splitlines(keepends=True),
        fromfile=str(CHECKER_RELATIVE),
        tofile=str(CHECKER_RELATIVE),
    )
    sys.stdout.writelines(diff)

    if not args.apply:
        print("\n(dry run; re-run with --apply to write the rule)")
        return 0

    checker_path.write_text(updated, encoding="utf-8")
    print(f"\nregistered '{path}' in {constant}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
