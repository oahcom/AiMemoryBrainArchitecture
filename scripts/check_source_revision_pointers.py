#!/usr/bin/env python3
"""Verify bilingual Source revision / 源版本 pointers against the current Git tree.

Exit 0 only when every live pointer resolves and matches its source blob, and
every DEREFERENCED record names an existing surviving counterpart.

"Every live pointer" includes the ones that do not name a blob. A value such as
`main`, `HEAD` or `v1.2` cannot be compared to anything, so it used to be
printed as NON_BLOB_REFERENCE and then dropped from the verdict: a movable
reference passed a gate whose docstring claims every pointer resolves. It is
now a failure like a stale SHA.

Each pointer is compared to the `Source:` line that belongs to it -- the n-th
live revision record with the n-th live source line, in document order. Before
this, every pointer in a document was compared against `links[0]`, so a
document with two pairs had its second pointer checked against the first
pointer's file: a correct pointer could be reported STALE, and a wrong one
could be confirmed by the wrong blob.
"""
from __future__ import annotations

import argparse
from collections import Counter
import posixpath
import re
import subprocess
import sys
from typing import Callable, Iterable
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
ZERO_SHA = "0" * 40
REVISION_RE = re.compile(
    r"^\s*-\s*(?:Source revision|源版本|源文件版本)[:：]\s*(.*?)\s*$",
    re.MULTILINE,
)
SOURCE_LINE_RE = re.compile(
    r"^\s*-\s*(?:Source:|源规范：|源规范:|对应完整源规范：|对应完整源规范:).*$",
    re.MULTILINE,
)
MARKDOWN_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
SHA_RE = re.compile(r"[0-9a-f]{40}\Z")

BadFinding = tuple[tuple[str, ...], str]


class BaseRefError(RuntimeError):
    """Raised when --base-ref cannot be resolved or read fail-closed."""


def doc_roots(root: Path) -> tuple[Path, Path]:
    return (root / "docs" / "en", root / "docs" / "zh-CN")


def git_blob(root: Path, path: str) -> str | None:
    result = subprocess.run(
        ["git", "rev-parse", f"HEAD:{path}"],
        cwd=root,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
    )
    if result.returncode:
        return None
    return result.stdout.strip()


def repo_relative(root: Path, doc: Path, raw_link: str) -> str | None:
    link = unquote(raw_link.strip()).split("#", 1)[0]
    if not link or "://" in link or link.startswith("//"):
        return None
    target = (doc.parent / link).resolve()
    try:
        return target.relative_to(root).as_posix()
    except ValueError:
        return None


def repo_relative_posix(rel_doc: str, raw_link: str) -> str | None:
    link = unquote(raw_link.strip()).split("#", 1)[0]
    if not link or "://" in link or link.startswith("//") or link.startswith("/"):
        return None
    doc_dir = posixpath.dirname(rel_doc)
    normalized = posixpath.normpath(posixpath.join(doc_dir, link))
    if normalized in ("", ".", "..") or normalized.startswith("../"):
        return None
    return normalized


def source_lines(text: str) -> list[str]:
    return SOURCE_LINE_RE.findall(text)


def _scan_documents(
    docs: Iterable[tuple[str, str]],
    blob_lookup: Callable[[str], str | None],
    link_resolver: Callable[[str, str], str | None],
) -> tuple[dict[str, int], list[str], list[BadFinding]]:
    totals = {
        "pointers": 0,
        "accurate": 0,
        "stale": 0,
        "unresolved": 0,
        "dereferenced": 0,
        "bad_dereference": 0,
        "non_blob_reference": 0,
    }
    details: list[str] = []
    bad_findings: list[BadFinding] = []

    for rel_doc, text in docs:
        # One entry per live revision record, in document order. Records
        # that carry their own replacement are handled in the DEREFERENCED
        # branch and are not paired with a source line.
        live_revisions: list[tuple[int, str]] = []
        for match in REVISION_RE.finditer(text):
            line_no = text.count("\n", 0, match.start()) + 1
            value = match.group(1).strip()

            if "DEREFERENCED" not in value:
                live_revisions.append((line_no, value))
                continue

            totals["pointers"] += 1
            candidates = [
                line for line in source_lines(text)
                if "DEREFERENCED" in line
            ]
            alt = None
            for line in candidates:
                links = MARKDOWN_LINK_RE.findall(line)
                if links:
                    alt = link_resolver(rel_doc, links[-1])
                    break
            if alt and blob_lookup(alt):
                totals["dereferenced"] += 1
                details.append(
                    f"DEREFERENCED {rel_doc}:{line_no} -> {alt}"
                )
            else:
                totals["bad_dereference"] += 1
                detail = (
                    f"BAD_DEREFERENCE {rel_doc}:{line_no} "
                    f"alternative_missing={alt or 'NO_LINK'}"
                )
                details.append(detail)
                bad_findings.append(
                    (("BAD_DEREFERENCE", rel_doc, alt or "NO_LINK"), detail)
                )

        live_sources = [
            line for line in source_lines(text) if "DEREFERENCED" not in line
        ]

        for index, (line_no, value) in enumerate(live_revisions):
            if not SHA_RE.fullmatch(value):
                # A movable reference (`main`, `HEAD`, a tag) is not a
                # verifiable pointer. Counting it in a category the verdict
                # ignores is how it used to pass.
                totals["non_blob_reference"] += 1
                detail = f"NON_BLOB_REFERENCE {rel_doc}:{line_no} -> {value}"
                details.append(detail)
                bad_findings.append(
                    (("NON_BLOB_REFERENCE", rel_doc, value), detail)
                )
                continue

            totals["pointers"] += 1
            paired = live_sources[index] if index < len(live_sources) else ""
            links = MARKDOWN_LINK_RE.findall(paired)
            source_path = link_resolver(rel_doc, links[0]) if links else None
            actual = blob_lookup(source_path) if source_path else None

            if not source_path or not actual:
                totals["unresolved"] += 1
                target = source_path or "NO_SOURCE_LINK"
                detail = f"UNRESOLVED {rel_doc}:{line_no} -> {target}"
                details.append(detail)
                bad_findings.append(
                    (("UNRESOLVED", rel_doc, target, value), detail)
                )
            elif actual != value:
                totals["stale"] += 1
                detail = (
                    f"STALE {rel_doc}:{line_no} -> {source_path} "
                    f"declared={value} actual={actual}"
                )
                details.append(detail)
                bad_findings.append(
                    (("STALE", rel_doc, source_path, value, actual), detail)
                )
            else:
                totals["accurate"] += 1
                details.append(
                    f"ACCURATE {rel_doc}:{line_no} -> {source_path} {actual}"
                )

    return totals, details, bad_findings


def _scan_working_tree(
    root: Path,
) -> tuple[dict[str, int], list[str], list[BadFinding]]:
    docs: list[tuple[str, str]] = []
    doc_paths: dict[str, Path] = {}
    for doc_root in doc_roots(root):
        if not doc_root.exists():
            continue
        for doc in sorted(doc_root.rglob("*.md")):
            rel_doc = doc.relative_to(root).as_posix()
            doc_paths[rel_doc] = doc
            docs.append((rel_doc, doc.read_text(encoding="utf-8")))

    return _scan_documents(
        docs,
        blob_lookup=lambda path: git_blob(root, path),
        link_resolver=lambda rel_doc, link: repo_relative(root, doc_paths[rel_doc], link),
    )


def scan(root: Path) -> tuple[dict[str, int], list[str]]:
    totals, details, _ = _scan_working_tree(root)
    return totals, details


def _resolve_git_commit(root: Path, ref: str) -> str:
    cleaned = ref.strip()
    if not cleaned or cleaned == ZERO_SHA:
        raise BaseRefError(f"empty or zero base ref {ref!r}")
    proc = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"{cleaned}^{{commit}}"],
        cwd=root,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
    )
    commit = proc.stdout.strip()
    if proc.returncode != 0 or not SHA_RE.fullmatch(commit):
        raise BaseRefError(f"cannot resolve base ref {ref!r} to a git commit")
    return commit


def _read_git_blobs(root: Path, shas: list[str]) -> list[str]:
    if not shas:
        return []
    payload = "".join(f"{sha}\n" for sha in shas).encode("utf-8")
    proc = subprocess.run(
        ["git", "cat-file", "--batch"],
        cwd=root,
        input=payload,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise BaseRefError("git cat-file --batch failed while reading base ref blobs")
    raw = proc.stdout
    pos = 0
    contents: list[str] = []
    for expected_sha in shas:
        nl = raw.find(b"\n", pos)
        if nl == -1:
            raise BaseRefError(f"truncated git cat-file header for {expected_sha}")
        header = raw[pos:nl].decode("utf-8", errors="replace").split()
        pos = nl + 1
        if len(header) != 3 or header[1] != "blob":
            raise BaseRefError(
                f"unexpected git cat-file header for {expected_sha}: {' '.join(header)}"
            )
        size = int(header[2])
        end = pos + size
        if end >= len(raw) or raw[end:end + 1] != b"\n":
            raise BaseRefError(f"truncated git cat-file payload for {expected_sha}")
        contents.append(raw[pos:end].decode("utf-8", errors="replace"))
        pos = end + 1
    return contents


def scan_git_ref(
    root: Path,
    ref: str,
) -> tuple[str, dict[str, int], list[str], list[BadFinding]]:
    commit = _resolve_git_commit(root, ref)
    proc = subprocess.run(
        ["git", "ls-tree", "-r", "-z", commit],
        cwd=root,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise BaseRefError(f"git ls-tree failed for base ref {ref!r} ({commit})")

    tree_blobs: dict[str, str] = {}
    for entry in proc.stdout.split(b"\0"):
        if not entry:
            continue
        meta_bytes, sep, path_bytes = entry.partition(b"\t")
        if not sep:
            raise BaseRefError(f"malformed git ls-tree entry for {commit}")
        parts = meta_bytes.decode("utf-8", errors="replace").split()
        if len(parts) != 3:
            raise BaseRefError(f"malformed git ls-tree metadata for {commit}")
        _, obj_type, obj_sha = parts
        if obj_type == "blob":
            tree_blobs[path_bytes.decode("utf-8", errors="replace")] = obj_sha

    doc_paths = [
        path for path in sorted(tree_blobs)
        if (path.startswith("docs/en/") or path.startswith("docs/zh-CN/"))
        and path.endswith(".md")
    ]
    doc_texts = _read_git_blobs(root, [tree_blobs[path] for path in doc_paths])
    totals, details, bad_findings = _scan_documents(
        zip(doc_paths, doc_texts),
        blob_lookup=tree_blobs.get,
        link_resolver=repo_relative_posix,
    )
    return commit, totals, details, bad_findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=ROOT,
        help="repository root to scan (default: the one containing this script)",
    )
    parser.add_argument(
        "--base-ref",
        default=None,
        help=(
            "optional base git commit/ref for PR ratchet mode: grandfather bad "
            "pointers identically present at --base-ref and fail closed on any "
            "new/regressed bad pointer or unreadable --base-ref"
        ),
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()

    base_commit: str | None = None
    base_bad: list[BadFinding] | None = None
    if args.base_ref is not None:
        try:
            base_commit, _, _, base_bad = scan_git_ref(root, args.base_ref)
        except BaseRefError as exc:
            print(
                f"ERROR: base-ref ratchet failed closed: {exc}",
                file=sys.stderr,
            )
            return 2

    totals, details, head_bad = _scan_working_tree(root)

    bad = (
        totals["stale"]
        + totals["unresolved"]
        + totals["bad_dereference"]
        + totals["non_blob_reference"]
    )
    print("SOURCE_POINTER_SCAN")
    for key in (
        "pointers", "accurate", "stale", "unresolved",
        "dereferenced", "bad_dereference", "non_blob_reference",
    ):
        print(f"{key.upper()}={totals[key]}")
    print(f"BAD={bad}")

    if base_bad is not None and base_commit is not None:
        remaining = Counter(key for key, _ in base_bad)
        grandfathered: list[str] = []
        new_bad: list[str] = []
        for key, detail in head_bad:
            if remaining[key] > 0:
                remaining[key] -= 1
                grandfathered.append(detail)
            else:
                new_bad.append(detail)
        print(f"BASE_REF={base_commit}")
        print(f"BASE_BAD={len(base_bad)}")
        print(f"GRANDFATHERED_BAD={len(grandfathered)}")
        print(f"NEW_BAD={len(new_bad)}")
        for detail in details:
            print(detail)
        for detail in grandfathered:
            print(f"GRANDFATHERED_BASE_DEBT {detail}")
        for detail in new_bad:
            print(f"NEW_BAD_POINTER {detail}")
        return 1 if new_bad else 0

    for detail in details:
        print(detail)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
