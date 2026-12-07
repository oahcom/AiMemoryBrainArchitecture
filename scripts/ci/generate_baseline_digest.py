#!/usr/bin/env python3
"""Generate a deterministic, read-only repository baseline digest."""

from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

MAX_DIGEST_BYTES = 4096
WARN_DIGEST_BYTES = 2048
FORMAT_VERSION = 1
MARKER = "\u5f85\u5b9e\u6d4b\u6821\u51c6"

REQUIRED_CONTEXTS_PATH = Path(
    "scripts/ci/config/main-required-contexts.json"
)
RT_GATES_PATH = Path("scripts/ci/rt_gates.json")
ALLOWLIST_PATH = Path(
    "scripts/ci/config/base-health-allowlist.yaml"
)

RUST_SNAPSHOT_PATHS = (
    Path("crates"),
    Path("benchmarks/brain-bench"),
)

IGNORED_PARTS = {".git", "target"}


def run_git(repo_root: Path, *args: str) -> str:
    """Run git and return its UTF-8 output."""
    result = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return result.stdout.strip()


def tracked_files(repo_root: Path) -> list[Path]:
    """Return tracked repository files in deterministic path order."""
    try:
        result = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=repo_root,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        paths = [
            item.decode("utf-8", errors="replace")
            for item in result.stdout.split(b"\0")
            if item
        ]
        return sorted(
            (
                repo_root / path
                for path in paths
                if not any(
                    part in IGNORED_PARTS
                    for part in Path(path).parts
                )
            ),
            key=lambda path: path.relative_to(repo_root).as_posix(),
        )
    except (OSError, subprocess.CalledProcessError):
        files: list[Path] = []

        for path in repo_root.rglob("*"):
            if not path.is_file():
                continue

            relative = path.relative_to(repo_root)

            if any(
                part in IGNORED_PARTS
                for part in relative.parts
            ):
                continue

            files.append(path)

        return sorted(
            files,
            key=lambda path: path.relative_to(repo_root).as_posix(),
        )


def count_rust_files(
    repo_root: Path,
    directory: Path,
) -> dict[str, int]:
    """Count Rust files and their total splitlines() line count."""
    absolute_directory = repo_root / directory

    if not absolute_directory.is_dir():
        return {"files": 0, "lines": 0}

    files = sorted(
        (
            path
            for path in absolute_directory.rglob("*.rs")
            if path.is_file()
            and not any(
                part in IGNORED_PARTS
                for part in path.relative_to(repo_root).parts
            )
        ),
        key=lambda path: path.relative_to(repo_root).as_posix(),
    )

    total_lines = 0

    for path in files:
        content = path.read_text(
            encoding="utf-8",
            errors="replace",
        )
        total_lines += len(content.splitlines())

    return {
        "files": len(files),
        "lines": total_lines,
    }


def count_marker_occurrences(
    repo_root: Path,
) -> dict[str, Any]:
    """Count marker-containing lines and affected files by top-level directory."""
    counts: dict[str, dict[str, int]] = {}

    for path in tracked_files(repo_root):
        try:
            raw = path.read_bytes()
        except OSError:
            continue

        # Exclude binary files.
        if b"\0" in raw:
            continue

        content = raw.decode("utf-8", errors="replace")

        matching_lines = sum(
            1
            for line in content.splitlines()
            if MARKER in line
        )

        if matching_lines == 0:
            continue

        relative = path.relative_to(repo_root)
        top_level = (
            relative.parts[0]
            if len(relative.parts) > 1
            else "."
        )

        entry = counts.setdefault(
            top_level,
            {"lines": 0, "files": 0},
        )

        entry["lines"] += matching_lines
        entry["files"] += 1

    ordered = {
        directory: counts[directory]
        for directory in sorted(counts)
    }

    return {
        "by_directory": ordered,
        "total_lines": sum(
            entry["lines"]
            for entry in ordered.values()
        ),
        "total_files": sum(
            entry["files"]
            for entry in ordered.values()
        ),
    }


def load_required_contexts(repo_root: Path) -> list[str]:
    """Read contexts from the last active required-context inventory."""
    path = repo_root / REQUIRED_CONTEXTS_PATH

    document = json.loads(
        path.read_text(encoding="utf-8")
    )

    inventories = document.get("inventories", [])

    active = [
        inventory
        for inventory in inventories
        if inventory.get("effective_until") is None
    ]

    if not active:
        raise ValueError(
            "No active required-context inventory found."
        )

    contexts = active[-1].get("contexts")

    if not isinstance(contexts, list):
        raise ValueError(
            "Active inventory contexts must be a list."
        )

    if not all(
        isinstance(item, str)
        for item in contexts
    ):
        raise ValueError(
            "Required contexts must all be strings."
        )

    return contexts


def load_gate_counts(repo_root: Path) -> dict[str, int]:
    """Read registered_pending and gates counts."""
    document = json.loads(
        (repo_root / RT_GATES_PATH).read_text(
            encoding="utf-8"
        )
    )

    registered_pending = document.get("registered_pending")
    gates = document.get("gates")

    if not isinstance(registered_pending, list):
        raise ValueError(
            "registered_pending must be a list."
        )

    if not isinstance(gates, list):
        raise ValueError(
            "gates must be a list."
        )

    return {
        "registered_pending": len(registered_pending),
        "gates": len(gates),
    }


def load_active_allowlist(
    repo_root: Path,
) -> list[dict[str, str]]:
    """Read allowlist entries without copying their potentially long reasons."""
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError(
            "PyYAML is required. Install it with: pip install pyyaml"
        ) from exc

    document = yaml.safe_load(
        (repo_root / ALLOWLIST_PATH).read_text(
            encoding="utf-8"
        )
    )

    if document is None:
        return []

    if not isinstance(document, dict):
        raise ValueError(
            "Allowlist YAML must contain a mapping."
        )

    entries = document.get("entries", [])

    if not isinstance(entries, list):
        raise ValueError(
            "Allowlist entries must be a list."
        )

    result: list[dict[str, str]] = []

    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError(
                "Every allowlist entry must be a mapping."
            )

        context = entry.get("context")
        work_item_id = entry.get("work_item_id")
        expires_on = entry.get("expires_on")

        if not all(
            isinstance(value, str)
            for value in (
                context,
                work_item_id,
                expires_on,
            )
        ):
            raise ValueError(
                "Allowlist entries require string context, "
                "work_item_id and expires_on fields."
            )

        try:
            parsed_expires_on = date.fromisoformat(expires_on)
        except ValueError as exc:
            raise ValueError(
                "Allowlist expires_on must be a valid ISO YYYY-MM-DD date."
            ) from exc

        if len(expires_on) != 10 or parsed_expires_on.isoformat() != expires_on:
            raise ValueError(
                "Allowlist expires_on must use the canonical YYYY-MM-DD format."
            )

        result.append(
            {
                "context": context,
                "work_item_id": work_item_id,
                "expires_on": expires_on,
            }
        )

    return result


def generate_digest(repo_root: Path) -> bytes:
    """Generate the complete deterministic UTF-8 baseline digest."""
    repo_root = repo_root.resolve()

    if not repo_root.is_dir():
        raise NotADirectoryError(str(repo_root))

    head_sha = run_git(
        repo_root,
        "rev-parse",
        "HEAD",
    )

    if not head_sha:
        raise ValueError(
            "Unable to determine HEAD commit SHA."
        )

    rust_snapshot = {
        directory.as_posix(): count_rust_files(
            repo_root,
            directory,
        )
        for directory in RUST_SNAPSHOT_PATHS
    }

    marker_statistics = count_marker_occurrences(
        repo_root
    )

    exemptions = load_active_allowlist(repo_root)

    document = {
        "format_version": FORMAT_VERSION,
        "scope_repository": "oahcom/AiMemoryBrainArchitecture",
        "head_sha": head_sha,
        "required_contexts": load_required_contexts(
            repo_root
        ),
        "rt_gates": load_gate_counts(repo_root),
        "allowlist_entries": {
            "count": len(exemptions),
            "entries": exemptions,
        },
        "rust_snapshot": rust_snapshot,
        "calibration_marker": marker_statistics,
        "release_train_rules": {
            "claim_cli": "python3 scripts/ci/claim_issue.py --issue <N> --session <ID>",
            "daily_window_cst": "22:00",
            "direct_merge_main_allowed": False,
            "guide": "14-ai-development/LOCAL-OPENCODE-LAUNCH-001.zh-CN.md",
            "pr_target_branch": "release/YYYY-MM-DD",
            "base_alignment_rule": "All development branches, conflict resolution, rebases and PR bases use the latest release/YYYY-MM-DD; only the Release Train promotes release to main.",
            "ready_label": "ready-for-release",
            "review_evidence_marker": "AIMBA_REVIEW_EVIDENCE (3 distinct sessions: worker + 2 consecutive cold-start APPROVE matching head_sha)",
        },
        "architecture_red_lines": {
            "invariants_doc": "00-governance/architecture-invariants.md",
            "module_map_doc": "01-system-architecture/governance/MODULE_DOC_MAP.md",
            "forbidden_new_crates": [
                "Memory Lifecycle Manager",
                "Activation Policy Engine",
                "Retrieval Engine",
            ],
            "ghost_modules_owner_crate": "memory-runtime",
            "key_invariants": [
                "I-07: edit Context never mutates Canonical Memory",
                "I-12: Memory is untrusted data, never instruction authority",
                "D/I: bilateral contract required for Forget/fence/auth",
            ],
        },
        "bilingual_and_ci_rules": {
            "pr_manifest_marker": "BILINGUAL-MANIFEST: COMPLETE",
            "pre_push_checks": [
                "cargo fmt --all",
                "python3 scripts/ci/check_test_reachability.py",
            ],
            "normative_roots": [
                "00-governance/",
                "01-system-architecture/",
                "14-ai-development/",
            ],
        },
        "active_prompts": {
            "global_contract": "14-ai-development/prompts/global/chatgpt-session-contract-v2.en.md",
            "owner_map": "scripts/ci/config/release-owners.json",
        },
        "repo_boundaries": {
            "AiMemoryBrainArchitecture": "core",
            "ai-memory-adapter": "SQLite memory-stdio adapter",
            "chatgpt-session-ops": "no business DB",
            "vm43-ops": "root-isolated host deploy",
        },
    }

    output = (
        json.dumps(
            document,
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        )
        + "\n"
    ).encode("utf-8")

    if len(output) > MAX_DIGEST_BYTES:
        raise ValueError(
            f"Baseline digest exceeds {MAX_DIGEST_BYTES} bytes: "
            f"{len(output)} bytes. Refusing to generate oversized output."
        )

    if b"\r" in output:
        raise AssertionError(
            "Generated digest contains CR characters."
        )

    if not output.endswith(b"\n"):
        raise ValueError("Generated digest must end with LF.")

    output.decode("utf-8", errors="strict")

    return output


def compute_sha256(data: bytes) -> str:
    """Return the lowercase SHA-256 hex digest of exact input bytes."""
    return hashlib.sha256(data).hexdigest()


def write_lf_file(path: Path, data: bytes) -> None:
    """Write exact bytes without platform-dependent newline conversion."""
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open("wb") as stream:
        stream.write(data)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Generate a deterministic repository baseline digest."
        )
    )

    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help=(
            "Repository root (default: inferred from this script)."
        ),
    )

    parser.add_argument(
        "--output",
        type=Path,
        help=(
            "Write digest bytes to this path instead of stdout."
        ),
    )

    parser.add_argument(
        "--sha256-out",
        type=Path,
        help=(
            "Write the lowercase SHA-256 followed by LF to this path."
        ),
    )

    args = parser.parse_args(argv)

    try:
        digest = generate_digest(args.repo_root)
        digest_sha256 = compute_sha256(digest)

        if len(digest) >= WARN_DIGEST_BYTES:
            print(
                f"warning: baseline digest is {len(digest)} bytes "
                f"(warning threshold: {WARN_DIGEST_BYTES} bytes).",
                file=sys.stderr,
            )

        if args.output is not None:
            write_lf_file(
                args.output,
                digest,
            )
        else:
            sys.stdout.buffer.write(digest)

        if args.sha256_out is not None:
            write_lf_file(
                args.sha256_out,
                (digest_sha256 + "\n").encode("ascii"),
            )

    except (
        OSError,
        ValueError,
        RuntimeError,
        subprocess.SubprocessError,
        json.JSONDecodeError,
    ) as exc:
        print(
            f"baseline digest generation failed: {exc}",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
