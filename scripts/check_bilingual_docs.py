#!/usr/bin/env python3
"""Conservative bilingual documentation gate for pull requests.

This checks changed-file pairing and explicit PR declarations. It does not
claim semantic translation parity; that remains a reviewer responsibility.
"""
from __future__ import annotations

import functools
import os
import subprocess
import sys
import types
from pathlib import Path

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from bilingual_baseline import (  # noqa: E402, F401
    BASELINE_COPIES,
    BASELINE_COPY_ENTRY_SHAPES,
    BASELINE_COPY_MARKER,
    BASELINE_COPY_MAX_BYTES,
    BASELINE_COPY_SNAPSHOT_DECLARATION,
    GIT_TEXT_ENCODING,
    GitOutputDecodeError,
    SHALLOW_HISTORY_ERROR,
    ShallowRepositoryError,
    _carries_chinese,
    _chinese_side,
    _copy_location,
    _copy_text,
    _display_path,
    _embedded_sources_in_revision,
    _file_add_commit,
    _git_log_output,
    _has_any_chinese,
    _registration_add_commit,
    _require_full_git_history,
    _side_by_side_bilingual,
    _tracked_paths,
    _undeclared_copies,
    check_baseline_copies_agree,
    check_embedded_registration_history,
    current_bilingual_gaps,
    decode_git_output,
    inventory_entries_in,
    read_baseline,
    read_baseline_entries,
    write_baseline,
)
from bilingual_config import (  # noqa: E402, F401
    BASELINE_PATH,
    CI_BASELINE_PATH,
    EMBEDDED_BILINGUAL_SOURCES,
    EXEMPT_SUFFIXES,
    NORMATIVE_ROOTS,
    OUTSIDE_ROOT_EXCLUSIONS,
    PAIR_ENFORCED_SUFFIXES,
    PAIR_EXEMPT_PREFIXES,
    PARTIAL_SIDE_BY_SIDE_PAIRS,
    ROOT,
    SELF_REGISTERED_AT_CREATION,
    _ACTIVE_FACADE,
    _has_registered_outside_root_exclusion,
    _is_existing_normative_mirror,
    _missing_roots,
    counterpart_14,
    mirror_partner,
    outside_root_additions,
    outside_root_markdown_paths,
    side_by_side_partner,
)
from bilingual_manifest_parser import (  # noqa: E402, F401
    approved_exception,
    manifest_status,
    parse_complete_manifest,
)
from bilingual_pairing import (  # noqa: E402, F401
    CATCH_UP_DECLARATION_RE,
    LINK_REPAIR_DECLARATION_RE,
    MARKDOWN_LINK_TARGET_RE,
    PUSH_DECLARATION_NOT_APPLICABLE,
    PUSH_DECLARATION_NOTICE,
    _blob_at,
    _is_normative_root_path,
    _normalised_link_repair_lines,
    _text_at,
    changed_paths,
    changed_status,
    check_counterpart_requirement,
    check_link_only_repair,
    check_normative_root_departures,
    check_side_by_side_catch_up,
    declaration_applicable,
    declaration_errors,
    normative_markdown_changes,
    parse_catch_up_declarations,
    parse_link_repair_declarations,
    valid_link_only_repair,
    valid_side_by_side_catch_up,
)
from bilingual_policy_checks import (  # noqa: E402, F401
    check_mirror_pairing,
    check_normative_pairing,
    check_policy_inheritance,
    check_prompt_library,
)

class _ModuleGlobalsFacade:
    def __init__(self, ns: dict[str, object]) -> None:
        self._ns = ns

    def __getattr__(self, name: str):
        if name in self._ns:
            return self._ns[name]
        raise AttributeError(name)


PARTIAL_SIDE_BY_SIDE_PAIRS = set(PARTIAL_SIDE_BY_SIDE_PAIRS)
NORMATIVE_ROOTS = set(NORMATIVE_ROOTS)
OUTSIDE_ROOT_EXCLUSIONS = dict(OUTSIDE_ROOT_EXCLUSIONS)
SELF_REGISTERED_AT_CREATION = dict(SELF_REGISTERED_AT_CREATION)
EMBEDDED_BILINGUAL_SOURCES = dict(EMBEDDED_BILINGUAL_SOURCES)

_FACADE_VIEW = _ModuleGlobalsFacade(globals())
_SUBMODULE_NAMES = frozenset(
    {
        "bilingual_baseline",
        "bilingual_config",
        "bilingual_pairing",
        "bilingual_policy_checks",
    }
)


def _bind_facade(fn, facade: _ModuleGlobalsFacade):
    @functools.wraps(fn)
    def _wrapped(*args, **kwargs):
        token = _ACTIVE_FACADE.set(facade)
        try:
            return fn(*args, **kwargs)
        finally:
            _ACTIVE_FACADE.reset(token)

    return _wrapped


for _export_name, _export_obj in list(globals().items()):
    if (
        isinstance(_export_obj, types.FunctionType)
        and _export_obj.__module__ in _SUBMODULE_NAMES
    ):
        globals()[_export_name] = _bind_facade(_export_obj, _FACADE_VIEW)


try:
    _parse_complete_manifest_impl = parse_complete_manifest
except NameError:
    def _parse_complete_manifest_impl(body):
        return ("BILINGUAL-MANIFEST: COMPLETE" in body), []


_parse_complete_manifest_for_gate = _parse_complete_manifest_impl


def parse_complete_manifest(body, *, trusted_main_sync_exempt=False):
    complete, errors = _parse_complete_manifest_impl(body)
    if trusted_main_sync_exempt:
        return False, errors
    return complete, errors


_check_normative_root_departures_impl = check_normative_root_departures


def check_normative_root_departures(exception, *, trusted_main_sync_exempt=False):
    if trusted_main_sync_exempt:
        return []
    return _check_normative_root_departures_impl(exception)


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
            cwd=ROOT,
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
            stderr=subprocess.DEVNULL,
        ).strip()
        head_commit = subprocess.check_output(
            ["git", "rev-parse", "--verify", f"{head}^{{commit}}"],
            cwd=ROOT,
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
            stderr=subprocess.DEVNULL,
        ).strip()
        if not base_commit or not head_commit or base_commit == head_commit:
            return False
        is_ancestor = subprocess.run(
            ["git", "merge-base", "--is-ancestor", base_commit, head_commit],
            cwd=ROOT,
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if is_ancestor.returncode != 0:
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
            cwd=ROOT,
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
            stderr=subprocess.DEVNULL,
        )
        if two_dot_diff.strip():
            return False
        parents_line = subprocess.check_output(
            ["git", "rev-list", "--parents", "-n", "1", head_commit],
            cwd=ROOT,
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return False
    tokens = parents_line.split()
    return len(tokens) >= 3 and tokens[0] == head_commit


def main() -> int:
    token = _ACTIVE_FACADE.set(_FACADE_VIEW)
    try:
        return _main_impl()
    finally:
        _ACTIVE_FACADE.reset(token)


def _main_impl() -> int:
    if len(sys.argv) == 2 and sys.argv[1] == "--write-baseline":
        try:
            return write_baseline()
        except Exception as exc:
            print(f"::error::Unable to write bilingual baseline: {exc}")
            return 2
    if len(sys.argv) == 2 and sys.argv[1] == "--trusted-main-sync-exempt":
        trusted_main_sync_exempt = True
    elif len(sys.argv) > 1:
        print("::error::Unknown argument. Supported options: --write-baseline, --trusted-main-sync-exempt")
        return 2
    trusted_main_sync_exempt = len(sys.argv) == 2 and sys.argv[1] == "--trusted-main-sync-exempt"

    def parse_complete_manifest(body):
        complete, errors = _parse_complete_manifest_impl(body)
        if trusted_main_sync_exempt:
            return False, errors
        return complete, errors

    def check_normative_root_departures(exception):
        if trusted_main_sync_exempt:
            return []
        return _check_normative_root_departures_impl(exception)

    # Refuse to make any gate judgment from a shallow checkout. This must run
    # before baseline/path checks so their unrelated diagnostics cannot mask
    # the fact that provenance is unverifiable.
    try:
        _require_full_git_history()
    except ShallowRepositoryError as exc:
        print(f"::error::{exc}")
        return 2
    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        print(f"::error::Unable to determine Git history completeness: {exc}")
        return 2

    try:
        statuses = changed_status()
        changed = set(statuses)
    except Exception as exc:
        print(f"::error::Unable to determine changed paths: {exc}")
        return 2

    if not changed:
        if trusted_main_sync_exempt:
            print(
                "::notice::TRUSTED_MAIN_SYNC_EXEMPT: BASE_SHA...HEAD_SHA contains "
                "zero changed paths for 5-proof verified main->release sync PR; "
                "continuing repository-wide bilingual baseline and prompt-library checks."
            )
        elif _is_verified_empty_push_range():
            print(
                "::notice::Push event range BASE_SHA...HEAD_SHA resolved cleanly "
                "between distinct commits with zero changed paths "
                "(e.g., empty-diff merge commit); continuing repository-wide "
                "bilingual baseline and prompt-library checks."
            )
        else:
            print(
                "::error::NOT_APPLICABLE: BASE_SHA...HEAD_SHA contains zero changed paths; "
                "no bilingual incremental verification was performed."
            )
            return 2

    baseline = read_baseline()
    if baseline is None:
        return 2
    copy_errors = check_baseline_copies_agree()
    if copy_errors:
        for message in copy_errors:
            print(f"::error::{message}")
        print(
            "::error::Every copy of the frozen inventory must hold the entries of "
            "scripts/ci/baselines/bilingual-docs.txt; shrink the copies in the "
            "same change, and mark a snapshot that is not a gate input."
        )
        return 2
    gap_now = current_bilingual_gaps()
    new_gaps = sorted(gap_now - baseline)
    resolved = sorted(baseline - gap_now)
    if new_gaps:
        for path in new_gaps:
            print(f"::error::New bilingual gap outside frozen baseline: {path}")
        return 2
    if resolved:
        for path in resolved:
            print(
                f"::error::Resolved bilingual gap must be removed from "
                f"scripts/bilingual-baseline.txt: {path}"
            )
        return 2
    print(f"bilingual baseline: {len(baseline)} frozen, 0 new gaps")

    body = os.environ.get("PR_BODY", "")
    errors: list[str] = check_prompt_library()
    try:
        history_errors = check_embedded_registration_history()
    except GitOutputDecodeError as exc:
        # A blob that cannot be decoded is not a clean history: the run is
        # incomplete, so it must not be reported as a content verdict (1).
        print(f"::error::{exc}")
        return 2
    if SHALLOW_HISTORY_ERROR in history_errors:
        print(f"::error::{SHALLOW_HISTORY_ERROR}")
        return 2
    if any(error.startswith("Unable to determine Git history completeness:") for error in history_errors):
        for error in history_errors:
            print(f"::error::{error}")
        return 2
    errors.extend(history_errors)
    catch_up_declarations, catch_up_errors = parse_catch_up_declarations(body)
    errors.extend(catch_up_errors)
    link_repair_declarations, link_repair_errors = (
        parse_link_repair_declarations(body)
    )
    errors.extend(link_repair_errors)
    # ADVISORY ONLY: the inheritance requirement originates from the unadopted
    # GOV-DOC-001 v1.2 draft. Reporting it as a blocking error would impose an
    # unapproved normative obligation through tooling, so it is emitted as a
    # notice until the requirement is formally adopted.
    for notice in check_policy_inheritance(body, changed):
        print(f"::notice::advisory (non-blocking): {notice}")
    exception = approved_exception(body)
    complete, manifest_errors = parse_complete_manifest(body)

    push_event = not declaration_applicable()
    if not push_event and complete and exception:
        errors.append(
            "PR body cannot declare both 'BILINGUAL-MANIFEST: COMPLETE' and "
            "'BILINGUAL-EXCEPTION: APPROVED'; choose one status."
        )
        exception = False

    # A language-pair change must update both sides in the same PR.
    errors.extend(check_mirror_pairing(changed, statuses, exception))

    if push_event:
        # A push has no PR body; report the declaration as not applicable.
        # Structural pairing checks remain enforced.
        print(PUSH_DECLARATION_NOTICE)
        print(PUSH_DECLARATION_NOT_APPLICABLE)
    elif trusted_main_sync_exempt:
        print(
            "::notice::TRUSTED_MAIN_SYNC_EXEMPT: PR-body bilingual declaration "
            "skipped for 5-proof verified zero-diff main->release sync PR; "
            "full-repo baseline and structural pairing remain enforced."
        )
    else:
        errors.extend(manifest_errors)
        errors.extend(declaration_errors(changed, complete, exception))

    if trusted_main_sync_exempt:
        complete, _ = _parse_complete_manifest_for_gate(body)

    # A normative source-spec change requires paired reader/spec documents
    # or a formally approved, time-bounded exception.
    normative_changes = normative_markdown_changes(changed)

    errors.extend(
        check_normative_pairing(
            normative_changes,
            changed,
            statuses,
            complete,
            exception,
            catch_up_declarations,
            link_repair_declarations,
        )
    )
    if not push_event:
        errors.extend(check_normative_root_departures(exception))

    additions_outside_roots = outside_root_additions(statuses, NORMATIVE_ROOTS)
    for path in additions_outside_roots:
        errors.append(
            f"{path}: new Markdown file is outside NORMATIVE_ROOTS; "
            "move it into a governed root, or register it as governed/excluded "
            "with a justification."
        )

    skipped = outside_root_markdown_paths(statuses, NORMATIVE_ROOTS)
    if skipped:
        sys.stderr.write(
            f"NOTE: {len(skipped)} changed .md path(s) outside NORMATIVE_ROOTS "
            "were not pairing-checked\n"
        )

    if exception:
        print("Approved bilingual exception declaration detected; human governance approval remains mandatory.")
    if errors:
        for error in errors:
            print(f"::error::{error}")
        print("Bilingual documentation gate: FAIL")
        return 1

    print(f"exemptions: {len(EMBEDDED_BILINGUAL_SOURCES)}")
    scope = (
        " PR-body declarations NOT_APPLICABLE (push event)."
        if push_event
        else (
            " PR-body declarations EXEMPTED (5-proof trusted main->release sync)."
            if trusted_main_sync_exempt
            else ""
        )
    )
    print(
        f"Bilingual documentation and prompt-library gate: PASS "
        f"({len(changed)} changed paths inspected).{scope}"
    )
    print("This is a structural gate only; semantic parity requires independent review.")
    return 0

# Preserve the push-event exemption when this gate is replayed onto branches
# whose check_normative_root_departures predates declaration_applicable().
_push_guard_impl = check_normative_root_departures

def check_normative_root_departures(exception, *args, **kwargs):
    if not declaration_applicable():
        return []
    return _push_guard_impl(exception, *args, **kwargs)


if __name__ == "__main__":
    sys.exit(main())
