"""Git history, diff status, and embedded registration provenance helpers."""
from __future__ import annotations

import ast
import os
import subprocess
from pathlib import Path

from ._facade import get_attr

GIT_TEXT_ENCODING = "utf-8"


class GitOutputDecodeError(RuntimeError):
    """Git output that is not valid UTF-8, so no verdict can be read from it.

    `subprocess(text=True)` decodes with the *locale* codec: UTF-8 on CI, GBK on
    a default Windows console. The same bytes that decode on CI raised
    UnicodeDecodeError on GBK, the reader thread died, `stdout` arrived as None,
    and the caller read "I could not decode this" as "this file does not exist"
    (DM-10 asserted a file absent from an approved version it had never read;
    AID-173 crashed outright on `git show`). Decoding is therefore always
    explicit UTF-8, and a failure raises this exception, whose message says
    "decode" and nothing that sounds like a content finding.
    """


def decode_git_output(raw: bytes, what: str) -> str:
    """Decode Git's stdout as UTF-8, never through the console's locale codec."""
    try:
        return raw.decode(GIT_TEXT_ENCODING)
    except UnicodeDecodeError as exc:
        raise GitOutputDecodeError(
            f"git output decode failed ({GIT_TEXT_ENCODING}) while reading "
            f"{what}: {exc}"
        ) from None


def _git_log_output(*args: str) -> str:
    """Read repository history for registration provenance checks.

    The bytes are decoded by decode_git_output(), so a non-UTF-8 object raises
    GitOutputDecodeError instead of arriving as None or as a crash.
    """
    result = get_attr("subprocess", subprocess).run(
        ["git", *args], cwd=get_attr("ROOT"), check=True, capture_output=True
    )
    return decode_git_output(result.stdout, "git " + " ".join(args)).strip()


SHALLOW_HISTORY_ERROR = (
    "cannot verify registration provenance on a shallow clone; "
    "run git fetch --unshallow"
)


class ShallowRepositoryError(RuntimeError):
    """Raised when provenance cannot be established from incomplete history."""


def _require_full_git_history() -> None:
    """Fail closed before deriving provenance from a potentially shallow log."""
    result = get_attr("subprocess", subprocess).run(
        ["git", "rev-parse", "--is-shallow-repository"],
        cwd=get_attr("ROOT"),
        check=True,
        capture_output=True,
        encoding=GIT_TEXT_ENCODING,
        errors="replace",
    )
    shallow = result.stdout.strip().lower()
    if shallow == "true":
        raise ShallowRepositoryError(SHALLOW_HISTORY_ERROR)
    if shallow != "false":
        raise RuntimeError(
            "Unable to determine whether the Git repository has complete history: "
            f"unexpected rev-parse output {result.stdout!r}"
        )


def _file_add_commit(source: str) -> str | None:
    """Return the newest commit that added this path (full history required)."""
    _require_full_git_history()
    commits = _git_log_output(
        "log", "--diff-filter=A", "--format=%H", "-1", "HEAD", "--", source
    )
    return commits or None


def _embedded_sources_in_revision(revision: str, gate_path: str) -> set[str]:
    """Return keys in EMBEDDED_BILINGUAL_SOURCES at one Git revision."""
    content = _git_log_output("show", f"{revision}:{gate_path}")
    tree = ast.parse(content)
    for node in tree.body:
        target = None
        value = None
        if isinstance(node, ast.AnnAssign):
            target, value = node.target, node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1:
            target, value = node.targets[0], node.value
        if isinstance(target, ast.Name) and target.id == "EMBEDDED_BILINGUAL_SOURCES":
            literal = ast.literal_eval(value)
            return set(literal)
    return set()


def _registration_add_commit(source: str) -> str | None:
    """Return the registration commit; full Git history is required."""
    _require_full_git_history()
    gate_path = "scripts/check_bilingual_docs.py"
    commits = _git_log_output(
        "log", "--format=%H", "-S", f'"{source}"', "HEAD", "--", gate_path
    )
    for commit in commits.splitlines():
        try:
            current_sources = _embedded_sources_in_revision(commit, gate_path)
            parent = _git_log_output("rev-parse", f"{commit}^")
            previous_sources = _embedded_sources_in_revision(parent, gate_path)
        except subprocess.CalledProcessError:
            previous_sources = set()
            current_sources = _embedded_sources_in_revision(commit, gate_path)
        if source in current_sources and source not in previous_sources:
            return commit
    return None


def check_embedded_registration_history() -> list[str]:
    """Require exemption registration to post-date file creation.

    The only same-commit cases accepted are the three explicitly identified
    legacy self-registrations above, pinned to their measured creation SHAs.
    """
    try:
        _require_full_git_history()
    except ShallowRepositoryError as exc:
        return [str(exc)]
    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        return [f"Unable to determine Git history completeness: {exc}"]

    errors: list[str] = []
    for source in sorted(get_attr("EMBEDDED_BILINGUAL_SOURCES")):
        try:
            file_commit = _file_add_commit(source)
            registration_commit = _registration_add_commit(source)
        except (OSError, subprocess.CalledProcessError) as exc:
            errors.append(
                f"Unable to verify embedded bilingual registration history for "
                f"{source}: {exc}"
            )
            continue
        if not file_commit or not registration_commit:
            errors.append(
                f"Unable to identify both file-creation and exemption-registration "
                f"commits for {source}; full Git history is required."
            )
            continue
        if file_commit == registration_commit:
            if get_attr("SELF_REGISTERED_AT_CREATION").get(source) != file_commit:
                errors.append(
                    f"Embedded bilingual source {source} was registered in the "
                    f"same commit that added the file ({file_commit[:8]}). "
                    "Register it in a later commit with independent review."
                )
        elif source in get_attr("SELF_REGISTERED_AT_CREATION"):
            errors.append(
                f"SELF_REGISTERED_AT_CREATION record for {source} does not match "
                f"its actual same-commit creation/registration SHA ({file_commit}, "
                f"{registration_commit})."
            )
    return errors



def changed_status() -> dict[str, str]:
    """Return changed paths and their A/M/D status without rename collapsing."""
    base = os.environ.get("BASE_SHA", "")
    head = os.environ.get("HEAD_SHA", "")
    if not base or not head:
        raise RuntimeError("BASE_SHA and HEAD_SHA are required")
    raw = subprocess.check_output(
        ["git", "diff", "--name-status", "--no-renames", f"{base}...{head}"],
        cwd=get_attr("ROOT"),
        encoding=GIT_TEXT_ENCODING,
        errors="replace",
    )
    result: dict[str, str] = {}
    for line in raw.splitlines():
        fields = line.split("\t", 1)
        if len(fields) != 2 or fields[0] not in {"A", "M", "D"}:
            raise RuntimeError(f"Unexpected name-status record: {line!r}")
        result[fields[1]] = fields[0]
    return result


def changed_paths() -> set[str]:
    """Compatibility set view for existing callers."""
    return set(changed_status())


def _is_verified_empty_push_range() -> bool:
    """Return True only for a verified empty-diff merge push range.

    Requires GITHUB_EVENT_NAME == "push", distinct valid BASE_SHA and HEAD_SHA
    commits, BASE_SHA as an ancestor of HEAD_SHA (rejecting force-push
    rollbacks and non-fast-forward ranges), an empty two-dot diff
    BASE_SHA..HEAD_SHA, and a merge HEAD_SHA (>= 2 parents, rejecting non-merge
    `git commit --allow-empty` commits).
    """
    if os.environ.get("GITHUB_EVENT_NAME", "").strip() != "push":
        return False
    base = os.environ.get("BASE_SHA", "").strip()
    head = os.environ.get("HEAD_SHA", "").strip()
    if not base or not head:
        return False
    try:
        base_commit = subprocess.check_output(
            ["git", "rev-parse", "--verify", f"{base}^{{commit}}"],
            cwd=get_attr("ROOT"),
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
            stderr=subprocess.DEVNULL,
        ).strip()
        head_commit = subprocess.check_output(
            ["git", "rev-parse", "--verify", f"{head}^{{commit}}"],
            cwd=get_attr("ROOT"),
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
            stderr=subprocess.DEVNULL,
        ).strip()
        if not base_commit or not head_commit or base_commit == head_commit:
            return False
        ancestry = subprocess.run(
            ["git", "merge-base", "--is-ancestor", base_commit, head_commit],
            cwd=get_attr("ROOT"),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if ancestry.returncode != 0:
            return False
        two_dot_diff = subprocess.check_output(
            [
                "git",
                "diff",
                "--name-status",
                "--no-renames",
                base_commit,
                head_commit,
            ],
            cwd=get_attr("ROOT"),
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
            stderr=subprocess.DEVNULL,
        )
        if two_dot_diff.strip():
            return False
        parents_line = subprocess.check_output(
            ["git", "rev-list", "--parents", "-n", "1", head_commit],
            cwd=get_attr("ROOT"),
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return False
    tokens = parents_line.split()
    return len(tokens) >= 3 and tokens[0] == head_commit



def _blob_at(revision: str, path: str) -> str | None:
    """Return the git blob id of path at revision, or None when absent."""
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--verify", f"{revision}:{path}"],
            cwd=get_attr("ROOT"),
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
            stderr=subprocess.DEVNULL,
        ).strip() or None
    except subprocess.CalledProcessError:
        return None



def _text_at(revision: str, path: str) -> str | None:
    """Return file contents from a Git revision, or None when absent."""
    try:
        return subprocess.check_output(
            ["git", "show", f"{revision}:{path}"],
            cwd=get_attr("ROOT"),
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
            stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError:
        return None
