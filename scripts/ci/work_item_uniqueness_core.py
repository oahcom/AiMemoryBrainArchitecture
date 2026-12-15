"""Core constants, git/YAML primitives, and registry loaders for work-item uniqueness."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

try:
    from scripts.ci.work_item_manifest_ownership import resolve_merge_base
except ImportError:
    _SCRIPT_DIR = str(Path(__file__).resolve().parent)
    if _SCRIPT_DIR not in sys.path:
        sys.path.append(_SCRIPT_DIR)
    from work_item_manifest_ownership import resolve_merge_base  # type: ignore[no-redef]

ROOT = "14-ai-development/work-items"
DEFAULT_REGISTRY = ROOT + "/registry/work-item-claims.yaml"
AID_ID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3,4}\Z")
FIX_ID_RE = re.compile(r"FIX-[0-9]{4}-[A-Z0-9]+(?:-[A-Z0-9]+)*\Z")
RECORD_RE = re.compile(
    rf"^{ROOT}/(?P<dir>AID-[0-9]{{4}}-[0-9]{{3,4}}|FIX-[0-9]{{4}}-[A-Z0-9-]+)/manifest\.ya?ml\Z"
)
# Every status is a permanent reservation. A released or abandoned id is a
# tombstone, not a free number: the lifecycle states never return an id to the
# pool (DUAL-AUTHORITY Q1/Q5). QUARANTINED is permanently reserved but never
# establishes authorization.
QUARANTINED = "QUARANTINED"
KNOWN_STATUSES = frozenset({
    "CLAIMED",
    "MERGED",
    "ABANDONED",
    "EXPIRED",
    QUARANTINED,
})
PERMANENT_STATUSES = KNOWN_STATUSES
BLOCKING_STATUSES = PERMANENT_STATUSES
RELEASED_STATUSES = frozenset()
TIMEOUT = 60
CLAIM_REF_PREFIX = "refs/heads/aid-claims/"
EVENT_REF_PREFIX = "refs/heads/aid-claim-events/"
EVENT_RECORD_TEMPLATE = (
    "scripts/ci/aid-claims/events/{work_item_id}/{event_id}.yaml"
)
EVENT_ID_RE = re.compile(r"[0-9A-Za-z-]+\Z")
CLAIM_RECORD_TEMPLATE = "scripts/ci/aid-claims/records/{work_item_id}.yaml"
ATTESTATION_TEMPLATE = (
    "scripts/ci/aid-claims/attestations/{work_item_id}.yaml"
)
ORPHAN_BASELINE = "scripts/ci/baselines/aid-claim-orphan-refs.txt"
# Exact-SHA baseline exemption for immutable claim refs (ruleset 28372909)
# whose record carries legacy lowercase status: claimed.
LEGACY_LOWERCASE_CLAIMED_BASELINE: dict[str, str] = {
    "AID-2027-201": "bcdc260a9e1281533e4cf3f8ca861bf27d926cb5",
    "AID-2027-902": "f7ba1fe9e0fd1045f45d9ef6a8c825ac0e299bda",
}


def valid_work_item_id(value: object) -> bool:
    return isinstance(value, str) and bool(
        AID_ID_RE.match(value) or FIX_ID_RE.match(value)
    )


class Incomplete(RuntimeError):
    """The gate cannot reach a verdict; never a PASS."""


class SourceUnavailable(Incomplete):
    """An authoritative source could not be enumerated or read at all.

    This is a stronger failure than a malformed document: no verdict is
    possible, and the caller must exit 3 rather than 2 (DUAL-AUTHORITY Q4).
    """


_GIT_CWD: str | None = None


def _effective_git_cwd() -> str | None:
    if _GIT_CWD is not None:
        return _GIT_CWD
    checker = sys.modules.get("check_work_item_uniqueness") or sys.modules.get(
        "scripts.ci.check_work_item_uniqueness"
    )
    if checker is not None:
        return getattr(checker, "_GIT_CWD", None)
    return None


def run_git(
    *args: str, input_bytes: bytes | None = None
) -> subprocess.CompletedProcess[bytes]:
    git_cwd = _effective_git_cwd()
    cmd = ["git", "-C", git_cwd, *args] if git_cwd else ["git", *args]
    try:
        return subprocess.run(
            cmd,
            input=input_bytes,
            capture_output=True,
            timeout=TIMEOUT,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise Incomplete(
            f"git {' '.join(args)}: {type(exc).__name__}: {exc}"
        ) from exc


def _active_run_git():
    for mod_name in ("check_work_item_uniqueness", "scripts.ci.check_work_item_uniqueness"):
        mod = sys.modules.get(mod_name)
        if mod is not None and hasattr(mod, "run_git"):
            return mod.run_git
    return run_git


def git(*args: str, input_bytes: bytes | None = None) -> str:
    result = _active_run_git()(*args, input_bytes=input_bytes)
    if result.returncode:
        raise Incomplete(
            f"git {' '.join(args)} exited {result.returncode}: "
            f"{result.stderr.decode('utf-8', 'replace').strip()}"
        )
    return result.stdout.decode("utf-8", "replace")


def resolve_commit(ref: str, label: str) -> str:
    if not ref:
        raise Incomplete(f"{label} ref is empty")
    return git("rev-parse", "--verify", f"{ref}^{{commit}}").strip()


def registry_paths(tree: str) -> list[str]:
    """Every canonical work-item manifest path under ROOT.

    A record is a manifest at ``ROOT/<AID-or-FIX-id>/manifest.yaml``. The path
    is how records are *found*; the id is how they are *identified*, and that
    is always read from the content (see ``record_id``). Discovering records by
    looking for a ``work_item_id:`` line would silently drop every manifest
    that carries its identity in a supported legacy shape.
    """
    result = run_git(
        "ls-tree", "-r", "-z", "--name-only", "--full-tree", tree, "--", ROOT
    )
    if result.returncode:
        raise Incomplete(
            f"cannot list {ROOT} on {tree}: "
            f"{result.stderr.decode('utf-8', 'replace').strip()}"
        )
    paths = []
    for entry in result.stdout.split(b"\0"):
        if not entry:
            continue
        path = entry.decode("utf-8", "strict")
        if RECORD_RE.match(path):
            paths.append(path)
    return sorted(paths)


def changed_manifest_paths(
    base: str, head: str
) -> list[tuple[str, str | None, str | None]]:
    """Return canonical manifest paths touched by candidate since merge-base.

    Each tuple is (action, old_path, new_path). A and M use one path;
    D has no new path; R and C carry both paths. The raw Git output is
    NUL-delimited so spaces and other pathname characters are preserved.
    Diffing merge-base(base, head)..head avoids false deletion cascades on
    lagging PRs; unresolvable merge-base or malformed diff fails closed.
    """
    merge_base = resolve_merge_base(run_git, Incomplete, base, head)
    result = run_git(
        "diff", "--name-status", "-z", "--find-renames",
        merge_base, head, "--", ROOT,
    )
    if result.returncode:
        raise Incomplete(
            "cannot enumerate changed work-item manifests: "
            f"git diff exited {result.returncode}: "
            f"{result.stderr.decode('utf-8', 'replace').strip()}"
        )

    try:
        fields = result.stdout.split(b"\0")
        if fields and fields[-1] == b"":
            fields.pop()
        changes: list[tuple[str, str | None, str | None]] = []
        index = 0

        while index < len(fields):
            status = fields[index].decode("ascii", "strict")
            index += 1
            if (
                not status
                or status[0] not in "AMDRC"
                or not status[1:].isdigit() and status[1:]
            ):
                raise ValueError(f"invalid Git change status {status!r}")

            action = status[0]
            count = 2 if action in ("R", "C") else 1
            if index + count > len(fields):
                raise ValueError(f"missing pathname for status {status!r}")

            paths = [
                fields[index + offset].decode("utf-8", "strict")
                for offset in range(count)
            ]
            index += count

            if action in ("A", "M", "D"):
                path = paths[0]
                if not RECORD_RE.match(path):
                    continue
                if action == "A":
                    changes.append((action, None, path))
                elif action == "D":
                    changes.append((action, path, None))
                else:
                    changes.append((action, path, path))
            else:
                old_path, new_path = paths
                if (
                    RECORD_RE.match(old_path)
                    or RECORD_RE.match(new_path)
                ):
                    changes.append((action, old_path, new_path))

        return changes
    except (UnicodeError, ValueError, IndexError) as exc:
        raise Incomplete(
            f"malformed Git name-status output for {merge_base}..{head}: {exc}"
        ) from exc


def record_identity(data: dict) -> tuple[str | None, str | None]:
    """Read the declared work-item id from authoritative manifest shapes.

    Supported shapes:
      * top-level ``work_item_id``;
      * top-level ``aid``;
      * nested ``work_item.proposed_id``, but only when identifier_status
        is exactly coordinator_verified_unique_see_identifier_evidence
        and record_type is absent or exactly STAGE_0_WORK_ITEM_REGISTRATION.

    All populated, authorized declarations must be valid and agree.
    An unapproved nested proposed_id is never silently adopted.
    """
    candidates: list[tuple[str, object]] = []

    for field in ("work_item_id", "aid"):
        value = data.get(field)
        if value is not None:
            candidates.append((field, value))

    nested = data.get("work_item")
    if isinstance(nested, dict):
        proposed_id = nested.get("proposed_id")

        if proposed_id is not None:
            expected_status = (
                "coordinator_verified_unique_see_identifier_evidence"
            )
            expected_record_type = "STAGE_0_WORK_ITEM_REGISTRATION"

            record_type_ok = (
                "record_type" not in data
                or data.get("record_type") == expected_record_type
            )
            identifier_status_ok = (
                nested.get("identifier_status") == expected_status
            )

            if record_type_ok and identifier_status_ok:
                candidates.append(("work_item.proposed_id", proposed_id))
            elif not candidates:
                reasons = []

                if not record_type_ok:
                    reasons.append(
                        "record_type must be "
                        f"{expected_record_type!r} when present "
                        f"(got {data.get('record_type')!r})"
                    )

                if "identifier_status" not in nested:
                    reasons.append(
                        "work_item.identifier_status is missing"
                    )
                elif not identifier_status_ok:
                    reasons.append(
                        "work_item.identifier_status must equal "
                        f"{expected_status!r} "
                        f"(got {nested.get('identifier_status')!r})"
                    )

                return None, (
                    "work_item.proposed_id is not an authorized identity: "
                    + "; ".join(reasons)
                )

    if not candidates:
        return None, (
            "no supported work-item identity field "
            "(work_item_id, aid, or work_item.proposed_id)"
        )

    for field, value in candidates:
        if not valid_work_item_id(value):
            return None, (
                f"{field} is not a valid work-item id: {value!r}"
            )

    distinct_ids = {value for _, value in candidates}

    if len(distinct_ids) != 1:
        declarations = ", ".join(
            f"{field}={value!r}" for field, value in candidates
        )
        return None, (
            "conflicting work-item identity declarations: "
            f"{declarations}"
        )

    return next(iter(distinct_ids)), None

_YAML_MODULE = None
_YAML_SAFE_LOADER = None
_MANIFEST_IDENTITY_BY_OID: dict[str, tuple[str | None, str | None]] = {}


def _read_blobs_with_oids(
    tree: str, paths: list[str]
) -> dict[str, tuple[str, bytes]]:
    """Read every blob and its Git OID in one ``git cat-file --batch`` call."""
    if not paths:
        return {}
    payload = "".join(f"{tree}:{path}\n" for path in paths).encode("utf-8")
    result = run_git("cat-file", "--batch", input_bytes=payload)
    if result.returncode:
        raise Incomplete(
            f"git cat-file --batch exited {result.returncode}: "
            f"{result.stderr.decode('utf-8', 'replace').strip()}"
        )
    data = result.stdout
    blobs: dict[str, tuple[str, bytes]] = {}
    position = 0
    for path in paths:
        newline = data.find(b"\n", position)
        if newline < 0:
            raise Incomplete(f"truncated cat-file output for {path}")
        header = data[position:newline].split()
        position = newline + 1
        if len(header) != 3 or header[1] != b"blob":
            raise Incomplete(f"cannot read {path} on {tree}")
        oid = header[0].decode("ascii", "strict")
        size = int(header[2])
        blobs[path] = (oid, data[position:position + size])
        position += size + 1
    return blobs


def read_blobs(tree: str, paths: list[str]) -> dict[str, bytes]:
    """Read every blob in one ``git cat-file --batch`` call."""
    return {
        path: blob
        for path, (_oid, blob) in _read_blobs_with_oids(tree, paths).items()
    }


def build_id_map(
    tree: str,
) -> tuple[dict[str, set[str]], list[tuple[str, str, str]]]:
    """Map each declared work-item id to the manifest paths declaring it.

    The id is read from the manifest content. The directory name is only used
    to check that the record's own location agrees with the id it declares; it
    can neither supply a missing id nor hide a duplicate.

    Returns ``(id_map, problems)`` where each problem is
    ``(path, code, detail)``. Unreadable or unparseable blobs raise
    ``Incomplete``; a record that was read but declares no usable identity, or
    declares one that disagrees with its own directory, is a problem the caller
    reports as a violation.
    """
    paths = registry_paths(tree)
    blobs_with_oids = _read_blobs_with_oids(tree, paths)
    result: dict[str, set[str]] = {}
    problems: list[tuple[str, str, str]] = []
    for path in paths:
        oid, blob = blobs_with_oids[path]
        cached = _MANIFEST_IDENTITY_BY_OID.get(oid)
        if cached is not None:
            work_item_id, reason = cached
        else:
            try:
                data = load_yaml(blob)
            except Exception as exc:  # noqa: BLE001 - any parse failure is INCOMPLETE
                raise Incomplete(
                    f"{path} on {tree} is unreadable: {type(exc).__name__}: {exc}"
                ) from exc
            if not isinstance(data, dict):
                raise Incomplete(f"{path} on {tree} is not a mapping")
            work_item_id, reason = record_identity(data)
            _MANIFEST_IDENTITY_BY_OID[oid] = (work_item_id, reason)
        if work_item_id is None:
            problems.append((path, "WORK_ITEM_ID_MISSING", reason or "unknown"))
            continue
        result.setdefault(work_item_id, set()).add(path)
        match = RECORD_RE.match(path)
        if match is not None and match.group("dir") != work_item_id:
            problems.append(
                (
                    path,
                    "WORK_ITEM_PATH_ID_MISMATCH",
                    f"declares {work_item_id} under directory {match.group('dir')}",
                )
            )
    return result, problems


def load_yaml(blob: bytes) -> object:
    global _YAML_MODULE, _YAML_SAFE_LOADER
    if _YAML_MODULE is None:
        import yaml
        _YAML_MODULE = yaml
        _YAML_SAFE_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    return _YAML_MODULE.load(blob.decode("utf-8"), Loader=_YAML_SAFE_LOADER)


def blob_at(commit: str, path: str) -> str | None:
    result = run_git("cat-file", "-e", f"{commit}:{path}")
    if result.returncode == 0:
        return git("show", f"{commit}:{path}")
    # The commit itself must be readable; a missing path is a normal absence.
    git("cat-file", "-e", f"{commit}^{{commit}}")
    return None


def load_claims(base: str, head: str, registry: str) -> tuple[list[dict], str]:
    """Read the claim ledger from the target tree.

    The target tree is the only authoritative source. A candidate may not
    supply the ledger that decides its own occupancy: if the ledger is absent
    from the target tree and present in the candidate, the gate is INCOMPLETE
    and the ledger must be introduced by an explicitly authorized bootstrap
    before it can block anything. When neither tree has it, the ledger is
    empty. An unreadable or malformed ledger is INCOMPLETE.
    """
    text = blob_at(base, registry)
    source = f"base {base}"
    if text is None:
        if blob_at(head, registry) is not None:
            raise Incomplete(
                f"registry {registry} is absent from the target tree {base} "
                "but present in the candidate; a candidate-supplied ledger is "
                "not authoritative and bootstrap requires explicit authorization"
            )
        return [], "absent (no ledger in either tree)"
    try:
        data = load_yaml(text.encode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - any parse failure is INCOMPLETE
        raise Incomplete(
            f"registry {registry} unreadable: {type(exc).__name__}: {exc}"
        ) from exc
    if not isinstance(data, dict):
        raise Incomplete(f"registry {registry} is not a mapping")
    if type(data.get("schema_version")) is not int or data.get("schema_version") != 1:
        raise Incomplete(f"registry {registry} does not declare schema_version: 1")
    claims = data.get("claims")
    if not isinstance(claims, list):
        raise Incomplete(f"registry {registry} does not declare a claims list")
    parsed: list[dict] = []
    for index, claim in enumerate(claims):
        if not isinstance(claim, dict):
            raise Incomplete(f"registry {registry} claims[{index}] is not a mapping")
        work_item_id = claim.get("work_item_id")
        status = claim.get("status")
        if not valid_work_item_id(work_item_id):
            raise Incomplete(
                f"registry {registry} claims[{index}] has no valid work_item_id"
            )
        if status not in KNOWN_STATUSES:
            raise Incomplete(
                f"registry {registry} claims[{index}] has unknown status {status!r}"
            )
        parsed.append(claim)
    return parsed, source


def load_authoritative_registry(
    ref: str, registry: str
) -> tuple[list[dict], str]:
    """Read the claim ledger from its dedicated ref.

    The ref is the single authoritative source: a candidate pull request cannot
    supply or edit it. A missing or unreadable ref, a missing file, an
    unsupported schema, or a claim that is missing required fields is
    ``Incomplete`` — never a PASS. Two current claims for one id are a data
    corruption the loader reports as a violation, not as a priority contest.
    """
    probe = run_git("rev-parse", "--verify", f"{ref}^{{commit}}")
    if probe.returncode:
        raise Incomplete(
            f"authoritative ledger ref {ref} cannot be resolved: "
            f"{probe.stderr.decode('utf-8', 'replace').strip()}"
        )
    commit = probe.stdout.decode("utf-8", "strict").strip()
    text = blob_at(commit, registry)
    if text is None:
        raise Incomplete(f"registry {registry} is absent from {ref} ({commit})")
    try:
        data = load_yaml(text.encode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - any parse failure is INCOMPLETE
        raise Incomplete(
            f"registry {registry} on {ref} is unreadable: {type(exc).__name__}: {exc}"
        ) from exc
    if not isinstance(data, dict):
        raise Incomplete(f"registry {registry} on {ref} is not a mapping")
    schema_version = data.get("schema_version")
    if type(schema_version) is not int or schema_version not in (1, 2):
        raise Incomplete(
            f"registry {registry} on {ref} declares unsupported "
            f"schema_version {schema_version!r}"
        )
    claims = data.get("claims")
    if not isinstance(claims, list):
        raise Incomplete(f"registry {registry} on {ref} declares no claims list")

    parsed: list[dict] = []
    seen: dict[str, int] = {}
    for index, claim in enumerate(claims):
        if not isinstance(claim, dict):
            raise Incomplete(f"registry claims[{index}] on {ref} is not a mapping")
        work_item_id = claim.get("work_item_id")
        status = claim.get("status")
        if not valid_work_item_id(work_item_id):
            raise Incomplete(
                f"registry claims[{index}] on {ref} has no valid work_item_id"
            )
        if status not in KNOWN_STATUSES:
            raise Incomplete(
                f"registry claims[{index}] on {ref} has unknown status {status!r}"
            )
        if schema_version == 2:
            missing = [
                key
                for key in ("repository", "owner_work_item", "claimed_at", "updated_at")
                if not claim.get(key)
            ]
            if status in BLOCKING_STATUSES and not claim.get("repository"):
                missing.append("repository")
            if missing:
                raise Incomplete(
                    f"registry claim {work_item_id} on {ref} is missing "
                    f"{', '.join(sorted(set(missing)))}"
                )
        seen[work_item_id] = seen.get(work_item_id, 0) + 1
        parsed.append(claim)
    duplicates = sorted(key for key, count in seen.items() if count > 1)
    if duplicates:
        raise DuplicateClaims(
            "registry holds more than one current claim for "
            + ", ".join(duplicates)
        )
    return parsed, f"{ref} ({commit})"


class DuplicateClaims(Incomplete):
    """Two current claims for one id: a violation, not an unreadable input."""


