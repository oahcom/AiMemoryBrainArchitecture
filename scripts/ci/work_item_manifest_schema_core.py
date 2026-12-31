#!/usr/bin/env python3
"""Core constants, YAML/Stage-0 loaders, and text manifest validation."""
from __future__ import annotations

from dataclasses import dataclass
import datetime
import re
from pathlib import Path, PurePosixPath
import subprocess
import sys
from typing import Any

import yaml
from yaml.constructor import ConstructorError

ROOT = Path(__file__).resolve().parents[2]
GLOB = "14-ai-development/work-items/*/manifest.yaml"
SCHEMA_PATH = "14-ai-development/work-items/work-item-manifest.schema.yaml"
DEFAULT_COHORT = (
    "14-ai-development/reports/work-item-legacy-cohort.json"
)
DEFAULT_LEDGER = (
    "14-ai-development/reports/work-item-legacy-disposition.json"
)
LEDGER_GENERATED_BY = (
    "scripts/ci/check_work_item_manifest_schema.py --generate-ledger"
)
LEDGER_PLACEHOLDERS = {
    "rationale": (
        "TODO: describe why this legacy finding remains"
    ),
    "accountable_owner": "TODO: assign an accountable owner",
    "migration_plan": "TODO: specify a verifiable migration plan",
}
LEDGER_DISPOSITIONS = {"OPEN", "ACCEPTED_RISK", "MIGRATED"}
LEDGER_ENTRY_KEYS = {
    "finding_id", "manifest_path", "rule_id", "pointer", "disposition",
    "rationale", "accountable_owner", "migration_plan",
    "resolution_commit", "resolution_evidence",
}
COHORT_KEYS = {
    "schema_version", "baseline_commit", "baseline_tree",
    "cohort_tree", "manifest_paths",
}

# These constants intentionally remain only for the legacy compatibility path.
# --all-manifests and the legacy baseline comparison use the selected Git tree's
# schema rather than this compatibility rule set.
REQUIRED = (
    "work_item_id", "title", "class", "risk", "risk_rationale", "status",
    "id_status", "sponsor", "accountable_owner", "acceptance_authority",
    "attribution", "date", "repository", "base_branch",
    "scope", "evidence", "documentation", "session_evidence", "implementation",
)
DOC_RELATIONSHIPS = {
    "normative", "design", "implementation", "evidence",
    "reference", "code", "schema",
}
IMPL_STATUSES = {
    "NOT_STARTED", "IN_PROGRESS", "IMPLEMENTED", "BLOCKED", "NOT_APPLICABLE",
}

STAGE0_RECORD_TYPE = "STAGE_0_WORK_ITEM_REGISTRATION"
APPROVED_STAGE0_IDENTIFIER_STATUS = (
    "coordinator_verified_unique_see_identifier_evidence"
)
WORK_ITEM_ID_RE = re.compile(r"^AID-[0-9]{4}-[0-9]{3,4}$")
FIX_ID_RE = re.compile(r"^FIX-[0-9]{4}-[A-Z0-9]+(?:-[A-Z0-9]+)*$")

SCHEMA_ROOT_KEYS = {"schema_version", "required_top_level_keys", "fields"}
SCHEMA_FIELD_KEYS = {
    "documentation": {
        "kind", "required", "min_items", "item_required_keys", "path_kind",
        "path_must_exist_in_git_tree", "relationship_enum",
    },
    "session_evidence": {
        "kind", "required", "item_required_keys",
        "session_evidence_ref_pattern", "session_evidence_ref_exact_allowlist",
    },
    "implementation": {
        "kind", "required", "required_keys", "status_enum",
        "files_changed_kind", "tests_kind",
    },
}


_BASE_SAFE_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


class UniqueKeyLoader(_BASE_SAFE_LOADER):
    """Safe YAML loader that rejects duplicate mapping keys."""


def _mapping(loader, node, deep=False):
    loader.flatten_mapping(node)
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        try:
            duplicate = key in result
        except TypeError as exc:
            raise ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                "unhashable mapping key",
                key_node.start_mark,
            ) from exc
        if duplicate:
            raise ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                f"duplicate key {key!r}",
                key_node.start_mark,
            )
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _mapping,
)


class GitCommandError(RuntimeError):
    def __init__(self, command: list[str], returncode: int, stderr: str):
        self.command = command
        self.returncode = returncode
        self.stderr = stderr
        super().__init__(
            f"git command failed with exit {returncode}: "
            f"{' '.join(command)}: {stderr.strip()}"
        )


# Closed set of pre-De-Rust (GATE-GOV-RT-01, 2026-12-13) Rust workspace and
# Rust-only CI gate paths that historical manifests (< 2026-12-13) legitimately
# cited prior to pure-architecture de-rusting. Active manifests (>= 2026-12-13)
# and any path outside this closed set still fail closed.
_DERUST_CUTOFF_DATE = "2026-12-13"
_DERUST_CUTOFF_COMMIT = "858b0ca823d97bb715ff71c214cf31b658b41359"
_ISO_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_HEX_SHA_RE = re.compile(r"[0-9a-fA-F]{40}")
_HISTORICAL_TREE_CACHE: dict[tuple[str, str], frozenset[str] | None] = {}
_HISTORICAL_BLOB_CACHE: dict[tuple[str, str, str], bool] = {}
_RETIRED_DERUST_PREFIXES = (
    "crates/",
    "benchmarks/",
    "scripts/ci/api-snapshot/",
)
_RETIRED_DERUST_PATHS = frozenset({
    ".github/workflows/arch-gates.yml",
    ".github/workflows/bench.yml",
    ".github/workflows/rust-phase1.yml",
    "scripts/ci/check_fence_issuer.py",
    "scripts/ci/check_rt_contract.py",
    "scripts/ci/check_rt_gates.py",
    "scripts/ci/check_single_uow.py",
    "scripts/ci/libtest_stdout_parser.py",
    "scripts/ci/public_api_snapshot.py",
    "scripts/ci/rt_contract.json",
    "scripts/ci/rt_gates.json",
    "scripts/ci/test_check_fence_issuer.py",
    "scripts/ci/test_check_rt_contract.py",
    "scripts/ci/test_check_rt_gates.py",
    "scripts/ci/test_libtest_stdout_parser.py",
    "scripts/ci/test_rt_19_crate_layering.py",
    "scripts/ci/test_rt_20_crate_graph.py",
    "scripts/ci/test_rt_stdout_isolation_security.py",
})



def _run_git_utf8_via_facade(args: list[str], root: Path) -> str:
    facade = sys.modules.get("scripts.ci.check_work_item_manifest_schema")
    if facade is not None and hasattr(facade, "run_git_utf8"):
        return facade.run_git_utf8(args, root)
    result = subprocess.run(
        args, cwd=root, capture_output=True, text=False, check=False,
    )
    try:
        stdout = result.stdout.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise GitOutputDecodeError(args, "stdout", exc) from exc
    stderr = result.stderr.decode("utf-8", errors="replace")
    if result.returncode != 0:
        raise GitCommandError(args, result.returncode, stderr)
    return stdout


def git_tree_paths(root: Path, tree: str) -> set[str]:
    output = _run_git_utf8_via_facade(
        ["git", "ls-tree", "-r", "-z", "--name-only", tree], root,
    )
    return {item for item in output.split("\0") if item}


def git_show(root: Path, tree: str, path: str) -> str:
    return _run_git_utf8_via_facade(["git", "show", f"{tree}:{path}"], root)


def git_resolve_tree(root: Path, commit: str) -> str:
    output = _run_git_utf8_via_facade(
        ["git", "rev-parse", "--verify", f"{commit}^{{tree}}"], root,
    )
    return output.strip()

def _git_historical_tree_paths(root: Path, commit: str) -> frozenset[str] | None:
    key = (str(root.resolve()), commit)
    if key not in _HISTORICAL_TREE_CACHE:
        try:
            _HISTORICAL_TREE_CACHE[key] = frozenset(git_tree_paths(root, commit))
        except (GitCommandError, GitOutputDecodeError, OSError):
            _HISTORICAL_TREE_CACHE[key] = None
    return _HISTORICAL_TREE_CACHE[key]


def _git_path_existed_at_commit(root: Path, commit: str, ref: str) -> bool:
    key = (str(root.resolve()), commit, ref)
    if key not in _HISTORICAL_BLOB_CACHE:
        try:
            result = subprocess.run(
                ["git", "cat-file", "-e", f"{commit}:{ref}"],
                cwd=root,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            _HISTORICAL_BLOB_CACHE[key] = result.returncode == 0
        except OSError:
            _HISTORICAL_BLOB_CACHE[key] = False
    return _HISTORICAL_BLOB_CACHE[key]


def _is_retired_derust_doc_path(
    ref: str,
    data: dict,
    tree_paths: set[str],
    root: Path | None = None,
) -> bool:
    if "Cargo.toml" in tree_paths:
        return False
    raw_date = data.get("date")
    if isinstance(raw_date, datetime.date) and not isinstance(raw_date, datetime.datetime):
        manifest_date = raw_date.isoformat()
    elif isinstance(raw_date, str):
        manifest_date = raw_date
    else:
        return False
    if not _ISO_DATE_RE.fullmatch(manifest_date) or manifest_date >= _DERUST_CUTOFF_DATE:
        return False
    if not (ref.startswith(_RETIRED_DERUST_PREFIXES) or ref in _RETIRED_DERUST_PATHS):
        return False
    if root is None:
        return False
    cutoff_paths = _git_historical_tree_paths(root, _DERUST_CUTOFF_COMMIT)
    if cutoff_paths is not None and ref in cutoff_paths:
        return True
    base_sha = data.get("base_commit_sha")
    if isinstance(base_sha, str) and _HEX_SHA_RE.fullmatch(base_sha):
        return _git_path_existed_at_commit(root, base_sha, ref)
    return False


class GitOutputDecodeError(RuntimeError):
    def __init__(self, command: list[str], stream: str, error: UnicodeDecodeError):
        self.command = command
        self.stream = stream
        self.error = error
        super().__init__(
            f"git output decode failed: stream={stream} "
            f"encoding=utf-8 offset={error.start}"
        )


class SchemaConfigurationError(RuntimeError):
    pass


class LegacyConfigurationError(RuntimeError):
    pass


AC4 = "AC4"
OTHER_SCHEMA = "OTHER_SCHEMA"


@dataclass(frozen=True)
class Finding:
    """A validation message together with its structured rule category."""

    message: str
    category: str = OTHER_SCHEMA


def discover_manifest_paths(tree_paths: set[str]) -> list[str]:
    prefix = "14-ai-development/work-items/"
    suffix = "/manifest.yaml"
    return sorted(
        path for path in tree_paths
        if path.startswith(prefix) and path.endswith(suffix)
    )


def _parse_yaml(content: str, label: str) -> Any:
    try:
        return yaml.load(content, Loader=UniqueKeyLoader)
    except (UnicodeError, yaml.YAMLError) as exc:
        raise ValueError(f"{label}: {' '.join(str(exc).split())}") from exc


# ---------------------------------------------------------------------------
# Legacy validation path. Its rules and default invocation semantics remain.
# ---------------------------------------------------------------------------

def _valid_identity_candidate(value: Any) -> bool:
    return (
        isinstance(value, str)
        and (
            WORK_ITEM_ID_RE.fullmatch(value) is not None
            or FIX_ID_RE.fullmatch(value) is not None
        )
    )


def _stage0_identity_state(data: dict) -> tuple[bool, list[str]]:
    """
    Return whether a STAGE_0 identity declaration satisfies the legacy
    work_item_id requirement, together with explicit identity errors.

    Top-level work_item_id and aid remain identity declarations.
    Nested work_item.proposed_id is considered only when its sibling
    identifier_status has the exact coordinator-approved value.
    """
    if data.get("record_type") != STAGE0_RECORD_TYPE:
        return False, []

    work_item = data.get("work_item")
    if not isinstance(work_item, dict):
        work_item = {}

    top_level_candidates = [
        (key, data[key])
        for key in ("work_item_id", "aid")
        if data.get(key) is not None
    ]

    proposed_id = work_item.get("proposed_id")
    nested_declared = proposed_id is not None
    nested_approved = (
        nested_declared
        and work_item.get("identifier_status")
        == APPROVED_STAGE0_IDENTIFIER_STATUS
    )

    errors: list[str] = []

    if nested_declared and not nested_approved:
        errors.append(
            "STAGE_0 work_item.proposed_id is not an accepted identity: "
            "work_item.identifier_status must equal "
            f"{APPROVED_STAGE0_IDENTIFIER_STATUS!r}"
        )

    identity_declared = bool(top_level_candidates) or nested_approved

    candidates = list(top_level_candidates)
    if nested_approved:
        candidates.append(("work_item.proposed_id", proposed_id))

    # Preserve the historical behavior for a single top-level work_item_id.
    # When multiple declarations are populated, or a nested declaration is
    # approved, apply the registry's all-candidates-valid-and-identical rule.
    must_resolve_all_candidates = (
        len(candidates) > 1
        or (len(candidates) == 1 and candidates[0][0] == "aid")
        or nested_approved
    )

    if must_resolve_all_candidates:
        invalid_labels = [
            label
            for label, value in candidates
            if not _valid_identity_candidate(value)
        ]

        if invalid_labels:
            errors.append(
                "STAGE_0 manifest identity declarations contain invalid "
                "identifier(s): "
                + ", ".join(invalid_labels)
                + "; every populated identity declaration must be a valid "
                "AID or FIX identifier"
            )
        else:
            distinct_values = {value for _, value in candidates}
            if len(distinct_values) != 1:
                errors.append(
                    "STAGE_0 manifest identity declarations conflict: "
                    "work_item_id, aid, and an approved "
                    "work_item.proposed_id must all identify the same item"
                )

    return identity_declared, errors


def validate_text_findings(
    content: str,
    label: str = "<manifest>",
    tree_paths: set[str] | None = None,
    root: Path | None = None,
) -> list[Finding]:
    def add(message: str, category: str = OTHER_SCHEMA) -> None:
        findings.append(Finding(message, category))

    try:
        data = _parse_yaml(content, label)
    except ValueError as exc:
        return [Finding(f"YAML: {' '.join(str(exc).split())}")]

    findings: list[Finding] = []
    if not isinstance(data, dict):
        return [Finding("document root must be a mapping")]

    stage0_identity_declared, stage0_identity_errors = (
        _stage0_identity_state(data)
    )
    findings.extend(Finding(error) for error in stage0_identity_errors)

    for key in REQUIRED:
        if (
            key == "work_item_id"
            and stage0_identity_declared
        ):
            continue
        if key not in data:
            add(
                f"missing required top-level key: {key}",
                AC4 if key == "documentation" else OTHER_SCHEMA,
            )

    if "documentation" in data:
        docs = data["documentation"]
        if not isinstance(docs, list):
            add(
                "documentation must be a sequence of {path, relationship} mappings",
                AC4,
            )
        elif not docs:
            add("documentation must contain at least one reference", AC4)
        else:
            for i, item in enumerate(docs):
                if not isinstance(item, dict):
                    add(f"documentation[{i}] must be a mapping", AC4)
                    continue
                for key in ("path", "relationship"):
                    if key not in item:
                        add(f"documentation[{i}] missing {key}", AC4)
                if item.get("relationship") not in DOC_RELATIONSHIPS:
                    add(
                        f"documentation[{i}].relationship must be one of "
                        f"{sorted(DOC_RELATIONSHIPS)}",
                        AC4,
                    )
                ref = item.get("path")
                if not isinstance(ref, str) or not ref:
                    add(
                        f"documentation[{i}].path must be a non-empty "
                        "repository-relative path"
                    )
                else:
                    parsed = PurePosixPath(ref)
                    if (
                        parsed.is_absolute()
                        or ".." in parsed.parts
                        or "\\" in ref
                    ):
                        add(
                            "documentation"
                            f"[{i}].path must be repository-relative "
                            f"without '..': {ref}"
                        )
                    elif (
                        tree_paths is not None
                        and ref not in tree_paths
                        and not _is_retired_derust_doc_path(ref, data, tree_paths, root=root)
                    ):
                        add(
                            f"documentation[{i}].path not in git tree: {ref}"
                        )

    if "session_evidence" in data:
        records = data["session_evidence"]
        if not isinstance(records, list) or not records:
            add(
                "session_evidence must be a non-empty sequence of mappings"
            )
        else:
            for i, item in enumerate(records):
                if not isinstance(item, dict):
                    add(f"session_evidence[{i}] must be a mapping")
                    continue
                for key in (
                    "role", "issue_refs", "implementing_ai_session",
                    "session_evidence_ref",
                ):
                    if key not in item:
                        add(f"session_evidence[{i}] missing {key}")
                ref = item.get("session_evidence_ref")
                if isinstance(ref, str) and not (
                    (
                        PurePosixPath(ref).name.startswith("session-evidence")
                        and PurePosixPath(ref).name.endswith(".md")
                    )
                    or PurePosixPath(ref).name == "ac4-repair-evidence.md"
                ):
                    add(
                        f"session_evidence[{i}].session_evidence_ref "
                        "must match session-evidence*.md"
                    )

    if "implementation" in data:
        impl = data["implementation"]
        if not isinstance(impl, dict):
            add("implementation must be a mapping")
        else:
            for key in ("status", "summary", "files_changed", "tests"):
                if key not in impl:
                    add(f"implementation missing {key}")
            if impl.get("status") not in IMPL_STATUSES:
                add(
                    f"implementation.status must be one of "
                    f"{sorted(IMPL_STATUSES)}"
                )
            for key in ("files_changed", "tests"):
                if key in impl and not isinstance(impl[key], list):
                    add(f"implementation.{key} must be a sequence")
    return findings


def validate_text(
    content: str,
    label: str = "<manifest>",
    tree_paths: set[str] | None = None,
    root: Path | None = None,
) -> list[str]:
    return [
        finding.message
        for finding in validate_text_findings(content, label, tree_paths, root=root)
    ]


def validate_findings(
    path: Path, tree_paths: set[str] | None = None, root: Path | None = None,
) -> list[Finding]:
    try:
        return validate_text_findings(
            path.read_text(encoding="utf-8"), path.as_posix(), tree_paths, root=root,
        )
    except (OSError, UnicodeError) as exc:
        return [Finding(f"read error: {exc}")]


def validate(
    path: Path, tree_paths: set[str] | None = None, root: Path | None = None,
) -> list[str]:
    return [
        finding.message for finding in validate_findings(path, tree_paths, root=root)
    ]


def is_ac4(error: Finding | str) -> bool:
    return isinstance(error, Finding) and error.category == AC4

