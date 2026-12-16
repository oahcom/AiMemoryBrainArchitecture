#!/usr/bin/env python3
"""Review-contract baseline serialization and debt ratchet checks."""

import hashlib
import re
import subprocess
import sys
from pathlib import Path

_SCRIPTS_DIR = str(Path(__file__).resolve().parents[1])
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)
from ci.hygiene_path_admission import (
    FULL_SHA_RE,
    WORK_ITEM_MANIFEST_RE,
    error,
    resolve_commit,
    run_git,
    tree_paths,
)
from ci.hygiene_review_parser import (
    REVIEW_CONTRACT_ENFORCED_BY,
    REVIEW_EVIDENCE_URL_RE,
    _review_node,
    REVIEW_BASELINE_HEADER,
    REVIEW_BASELINE_PATH,
    REVIEW_BASELINE_VERSION,
    REVIEW_CONTRACT_FREEZE_COMMIT,
    REVIEW_CONTRACT_FROZEN_FINDING_COUNT,
    REVIEW_MISSING_OBJECT,
    REVIEW_SHA_RE,
    REVIEW_VIOLATION_CODES,
    _review_violation_codes,
)


DERUST_CUTOFF_DATE = "2026-12-13"
DERUST_CUTOFF_COMMIT = "858b0ca823d97bb715ff71c214cf31b658b41359"
_ISO_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_MANIFEST_DATE_LINE_RE = re.compile(
    r"^date:\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s#]+))\s*(?:#.*)?$"
)


def _effective_derust_cutoff_commit():
    for mod_name in ("check_repository_hygiene", "ci.check_repository_hygiene"):
        facade = sys.modules.get(mod_name)
        if facade is not None and hasattr(facade, "DERUST_CUTOFF_COMMIT"):
            val = facade.DERUST_CUTOFF_COMMIT
            if val != DERUST_CUTOFF_COMMIT:
                return val
    return DERUST_CUTOFF_COMMIT


def _effective_derust_cutoff_date():
    for mod_name in ("check_repository_hygiene", "ci.check_repository_hygiene"):
        facade = sys.modules.get(mod_name)
        if facade is not None and hasattr(facade, "DERUST_CUTOFF_DATE"):
            val = facade.DERUST_CUTOFF_DATE
            if val != DERUST_CUTOFF_DATE:
                return val
    return DERUST_CUTOFF_DATE


def _extract_manifest_iso_date(text):
    """Return the top-level manifest date only when it is a strict YYYY-MM-DD."""
    for line in text.splitlines():
        match = _MANIFEST_DATE_LINE_RE.fullmatch(line)
        if match:
            raw = next((g for g in match.groups() if g is not None), "")
            return raw if _ISO_DATE_RE.fullmatch(raw) else None
    return None


def _is_git_ancestor(root, ancestor_sha, descendant_sha, cache):
    """True iff ancestor_sha is a Git ancestor of descendant_sha (fail-closed)."""
    key = (ancestor_sha, descendant_sha)
    if key not in cache:
        try:
            res = subprocess.run(
                [
                    "git", "-C", root, "merge-base", "--is-ancestor",
                    ancestor_sha, descendant_sha,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            cache[key] = res.returncode == 0
        except OSError:
            cache[key] = False
    return cache[key]


def _is_pre_derust_review_fallback_allowed(root, reviewed_head, text, ancestor_cache):
    """Allow reviewed_head_sha fallback only for pre-De-Rust historical manifests."""
    if _is_git_ancestor(root, reviewed_head, _effective_derust_cutoff_commit(), ancestor_cache):
        return True
    manifest_date = _extract_manifest_iso_date(text)
    return manifest_date is not None and manifest_date < _effective_derust_cutoff_date()


def _review_findings(root, commit, paths):
    """Return finding identities, not prose, for one committed tree.

    All manifest blobs are read in one cat-file batch. The input is derived
    only from committed tree paths; no working-tree content is consulted.
    """
    pure_arch = (
        "Cargo.toml" not in paths
        and not (Path(root) / "Cargo.toml").exists()
    )
    ancestor_cache = {}
    manifest_paths = sorted(
        path for path in paths
        if WORK_ITEM_MANIFEST_RE.fullmatch(path)
    )
    if not manifest_paths:
        return set()

    request = "".join(
        f"{commit}:{path}\n"
        for path in manifest_paths
    ).encode("utf-8")

    try:
        result = subprocess.run(
            ["git", "-C", root, "cat-file", "--batch"],
            input=request,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except OSError as exc:
        raise RuntimeError(
            f"cannot start git cat-file --batch: {exc}"
        ) from exc

    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(
            "git cat-file --batch failed while reading review manifests"
            + (f": {detail}" if detail else "")
        )

    output = result.stdout
    offset = 0
    findings = set()
    lookups = []
    lookup_meta = []

    for path in manifest_paths:
        header_end = output.find(b"\n", offset)
        if header_end < 0:
            raise RuntimeError(
                f"git cat-file --batch returned a truncated header for '{path}'"
            )

        header = output[offset:header_end].split()
        offset = header_end + 1

        if len(header) != 3 or header[1] != b"blob":
            raise RuntimeError(
                f"git cat-file --batch could not resolve review manifest '{path}'"
            )

        try:
            size = int(header[2])
        except ValueError as exc:
            raise RuntimeError(
                f"git cat-file --batch returned an invalid blob size for '{path}'"
            ) from exc

        if size < 0 or offset + size >= len(output):
            raise RuntimeError(
                f"git cat-file --batch returned a truncated blob for '{path}'"
            )

        raw = output[offset:offset + size]
        offset += size

        if output[offset:offset + 1] != b"\n":
            raise RuntimeError(
                f"git cat-file --batch returned an invalid blob boundary for '{path}'"
            )
        offset += 1

        try:
            text = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise RuntimeError(
                f"'{path}' is not valid UTF-8; review contract cannot be read"
            ) from exc

        codes, values = _review_node(text)
        for code in codes:
            findings.add((path, code))

        # A string is not evidence and a 40-hex string is not a commit. Both
        # are resolved against the same committed tree the codes came from, so
        # "the reference exists" means "the reference exists in what is being
        # reviewed", not "the author's working copy once contained it".
        refs = values.get("evidence_refs")
        if isinstance(refs, list):
            for ref in refs:
                if not isinstance(ref, str) or not ref:
                    continue
                if ref.startswith(("http://", "https://")):
                    if REVIEW_EVIDENCE_URL_RE.fullmatch(ref) is None:
                        findings.add((path, "REVIEW_EVIDENCE_REFS_INVALID"))
                    continue
                if ref.startswith("/") or "\\" in ref or ".." in ref.split("/"):
                    findings.add((path, "REVIEW_EVIDENCE_REFS_INVALID"))
                    continue
                # Repository-relative is the canonical spelling; a manifest may
                # also name evidence beside itself. Both resolve against the
                # reviewed tree, so neither can pass on a working-copy file.
                group = ("evidence", path, len(lookups))
                lookups.append(f"{commit}:{ref}")
                lookup_meta.append((path, "REVIEW_EVIDENCE_REFS_INVALID", group))
                lookups.append(f"{commit}:{path.rsplit('/', 1)[0]}/{ref}")
                lookup_meta.append((path, "REVIEW_EVIDENCE_REFS_INVALID", group))
                reviewed_head = values.get("reviewed_head_sha")
                if (
                    pure_arch
                    and isinstance(reviewed_head, str)
                    and len(reviewed_head) == 40
                    and all(c in "0123456789abcdefABCDEF" for c in reviewed_head)
                    and ref.startswith(("crates/", "benchmarks/"))
                    and _is_pre_derust_review_fallback_allowed(
                        root, reviewed_head, text, ancestor_cache
                    )
                ):
                    lookups.append(f"{reviewed_head}:{ref}")
                    lookup_meta.append((path, "REVIEW_EVIDENCE_REFS_INVALID", group))

        for key in ("reviewed_base_sha", "reviewed_head_sha"):
            value = values.get(key)
            if not isinstance(value, str):
                continue
            group = ("sha", path, len(lookups))
            lookups.append(f"{value}^{{commit}}")
            lookup_meta.append((path, "REVIEW_SHA_INVALID", group))

    if offset != len(output):
        raise RuntimeError(
            "git cat-file --batch returned unexpected trailing output"
        )

    if lookups:
        request = "".join(f"{spec}\n" for spec in lookups).encode("utf-8")
        try:
            checked = subprocess.run(
                ["git", "-C", root, "cat-file", "--batch-check"],
                input=request,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise RuntimeError(
                "cannot start git cat-file --batch-check: "
                f"{exc}"
            ) from exc
        if checked.returncode != 0:
            detail = checked.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(
                "git cat-file --batch-check failed while resolving review "
                "evidence and SHAs"
                + (f": {detail}" if detail else "")
            )
        resolved = checked.stdout.decode("utf-8", errors="replace").splitlines()
        if len(resolved) != len(lookups):
            raise RuntimeError(
                "git cat-file --batch-check returned "
                f"{len(resolved)} lines for {len(lookups)} references"
            )
        missing = []
        present = set()
        for (path, code, group), line in zip(lookup_meta, resolved):
            if line.rstrip().endswith(f" {REVIEW_MISSING_OBJECT}"):
                missing.append((path, code, group))
            else:
                present.add(group)
        for path, code, group in missing:
            if group not in present:
                findings.add((path, code))

    return findings


def _parse_review_baseline(text):
    """Parse the baseline, or raise: an unreadable baseline is never empty."""
    if text.startswith("\ufeff"):
        raise RuntimeError(
            "review contract baseline must not start with a BOM"
        )
    if "\r" in text:
        raise RuntimeError(
            "review contract baseline must use LF line endings"
        )
    if not text.endswith("\n"):
        raise RuntimeError(
            "review contract baseline must end with a newline"
        )

    lines = text.split("\n")[:-1]
    header_length = len(REVIEW_BASELINE_HEADER)
    if len(lines) < header_length:
        raise RuntimeError(
            "review contract baseline is missing its fixed header"
        )
    if tuple(lines[:header_length]) != REVIEW_BASELINE_HEADER:
        raise RuntimeError(
            "review contract baseline header does not match the fixed "
            f"{header_length} lines"
        )

    entries = []
    for number, line in enumerate(lines[header_length:], start=header_length + 1):
        parts = line.split("\t")
        if len(parts) != 2:
            raise RuntimeError(
                f"review contract baseline line {number} must contain exactly "
                "one TAB"
            )
        path, code = parts
        if code != code.rstrip():
            raise RuntimeError(
                f"review contract baseline line {number} has trailing whitespace"
            )
        if not path:
            raise RuntimeError(
                f"review contract baseline line {number} has an empty path"
            )
        if not code:
            raise RuntimeError(
                f"review contract baseline line {number} has an empty code"
            )
        if code not in REVIEW_VIOLATION_CODES:
            raise RuntimeError(
                f"review contract baseline line {number} names an unknown "
                f"violation code '{code}'"
            )
        if WORK_ITEM_MANIFEST_RE.fullmatch(path) is None:
            raise RuntimeError(
                f"review contract baseline line {number} path '{path}' is not "
                "a work-item manifest path"
            )
        entries.append((path, code))

    if entries != sorted(entries):
        raise RuntimeError(
            "review contract baseline entries are not sorted by identity"
        )
    if len(set(entries)) != len(entries):
        raise RuntimeError(
            "review contract baseline contains a duplicate identity"
        )
    return frozenset(entries)


def _serialize_review_baseline(findings):
    lines = list(REVIEW_BASELINE_HEADER)
    lines.extend(f"{path}\t{code}" for path, code in sorted(findings))
    return "\n".join(lines) + "\n"


def evaluate_review_ratchet(
    baseline_base,
    baseline_head,
    findings_base,
    findings_head,
):
    """Return the set relations of the review ratchet; no Git, no I/O."""
    baseline_base = frozenset(baseline_base)
    baseline_head = frozenset(baseline_head)
    findings_base = frozenset(findings_base)
    findings_head = frozenset(findings_head)

    effective_baseline = baseline_base & findings_base
    new_findings = findings_head - effective_baseline
    baseline_growth = baseline_head - baseline_base

    return {
        "effective_baseline": effective_baseline,
        "new_findings": new_findings,
        "baseline_growth": baseline_growth,
        "stale_baseline": baseline_base - findings_base,
        "passed": not new_findings and not baseline_growth,
    }


def _read_review_baseline(root, commit, paths):
    """Read the baseline from one committed tree; None when it is absent."""
    if REVIEW_BASELINE_PATH not in paths:
        return None
    try:
        raw = run_git([
            "-C",
            root,
            "show",
            f"{commit}:{REVIEW_BASELINE_PATH}",
        ])
    except RuntimeError as exc:
        raise RuntimeError(
            f"cannot read '{REVIEW_BASELINE_PATH}': {exc}"
        ) from exc
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise RuntimeError(
            f"'{REVIEW_BASELINE_PATH}' is not valid UTF-8"
        ) from exc
    return _parse_review_baseline(text)


def _review_scan_summary(
    merge_base,
    event_base_commit,
    head_commit,
    baseline_base,
    findings_base,
    findings_head,
    result,
):
    print(f"review_contract_baseline_version={REVIEW_BASELINE_VERSION}")
    print(f"review_contract_base={merge_base}")
    print(f"review_contract_event_base={event_base_commit}")
    print(f"review_contract_head={head_commit}")
    print(f"review_contract_baseline_entries={len(baseline_base)}")
    print(f"review_contract_base_findings={len(findings_base)}")
    print(
        "review_contract_effective_baseline_entries="
        f"{len(result['effective_baseline'])}"
    )
    print(
        "review_contract_stale_baseline_entries="
        f"{len(result['stale_baseline'])}"
    )
    print(f"review_contract_head_findings={len(findings_head)}")
    print(f"review_contract_new_findings={len(result['new_findings'])}")
    print(f"review_contract_baseline_growth={len(result['baseline_growth'])}")
    print("review_contract_scan_complete=true")


def check_review_contract(
    root,
    base_commit,
    head_commit,
    head_paths,
    *,
    freeze_commit=None,
    frozen_finding_count=None,
):
    """Enforce the review contract against its recorded historical debt.

    The base tree's baseline is the only recorded authority; the base tree's
    findings decide which recorded entries still exempt anything; the head
    tree is the candidate. The baseline file may shrink but never grow, and no
    manifest is skipped because it appears in it.
    """
    merge_base = run_git([
        "-C",
        root,
        "merge-base",
        base_commit,
        head_commit,
    ]).decode("ascii").strip()

    if not FULL_SHA_RE.fullmatch(merge_base):
        raise RuntimeError("git merge-base returned an invalid commit SHA")

    base_paths = tree_paths(root, merge_base)

    baseline_base = _read_review_baseline(root, merge_base, base_paths)
    baseline_head = _read_review_baseline(root, head_commit, head_paths)

    findings_base = _review_findings(root, merge_base, base_paths)
    findings_head = _review_findings(root, head_commit, head_paths)

    if baseline_base is None and baseline_head is None:
        raise RuntimeError(
            f"'{REVIEW_BASELINE_PATH}' is absent from both the base tree and "
            "the head tree; the review contract has no recorded baseline"
        )

    violations = []

    if baseline_base is None:
        # One-time bootstrap transition. The debt boundary is the immutable
        # freeze commit, never the moving base branch: deriving history from
        # today's main would silently grandfather every violation that landed
        # after the freeze. A snapshot that cannot be scanned or does not
        # reproduce its recorded size is INCOMPLETE (exit 2) -- there is no
        # fallback to base-tree findings. The AC4 schema grandfather report is
        # an independent gate input and neither helps nor blocks bootstrap.
        #
        # Four conditions, all required:
        #   B_head == F_C            the file is exactly the frozen inventory
        #   F_base subset of F_C     the base tree carries no post-freeze debt
        #   F_head subset of B_head & F_base
        #                            the head neither introduces a violation nor
        #                            resurrects one the base tree repaired
        freeze_commit = resolve_commit(
            root,
            (REVIEW_CONTRACT_FREEZE_COMMIT if freeze_commit is None else freeze_commit),
            "review contract freeze commit",
        )
        freeze_findings = _review_findings(
            root,
            freeze_commit,
            tree_paths(root, freeze_commit),
        )
        if len(freeze_findings) != (REVIEW_CONTRACT_FROZEN_FINDING_COUNT if frozen_finding_count is None else frozen_finding_count):
            raise RuntimeError(
                "review-contract freeze snapshot is incomplete: "
                f"{freeze_commit} yields {len(freeze_findings)} findings, "
                f"expected {(REVIEW_CONTRACT_FROZEN_FINDING_COUNT if frozen_finding_count is None else frozen_finding_count)}"
            )

        for path, code in sorted(freeze_findings - baseline_head):
            violations.append(
                f"review baseline bootstrap: '{path}': {code} was left out "
                "of the baseline"
            )
        for path, code in sorted(baseline_head - freeze_findings):
            violations.append(
                f"review baseline bootstrap: '{path}': {code} is not in the "
                "frozen debt snapshot"
            )
        for path, code in sorted(findings_base - freeze_findings):
            violations.append(
                f"review baseline bootstrap: '{path}': {code} is a "
                "post-freeze violation on the base tree, not historical debt"
            )
        for path, code in sorted(
            findings_head - (baseline_head & findings_base)
        ):
            if (path, code) in baseline_head:
                reason = (
                    "is absent from the base tree; a repaired violation "
                    "cannot reappear"
                )
            else:
                reason = (
                    "appeared after the freeze commit and is not historical "
                    "debt"
                )
            violations.append(
                f"review baseline bootstrap: '{path}': {code} {reason}"
            )

        print(f"review_contract_baseline_version={REVIEW_BASELINE_VERSION}")
        print(f"review_contract_base={merge_base}")
        print(f"review_contract_event_base={base_commit}")
        print(f"review_contract_head={head_commit}")
        print(f"review_contract_freeze={freeze_commit}")
        print(f"review_contract_bootstrap_entries={len(baseline_head)}")
        print(f"review_contract_freeze_findings={len(freeze_findings)}")
        print(f"review_contract_base_findings={len(findings_base)}")
        print(f"review_contract_head_findings={len(findings_head)}")
        print("review_contract_scan_complete=true")

        for message in violations:
            error(message)
        return violations

    if baseline_head is None:
        raise RuntimeError(
            f"'{REVIEW_BASELINE_PATH}' was deleted; a baseline may only "
            "shrink and must never be removed"
        )

    result = evaluate_review_ratchet(
        baseline_base,
        baseline_head,
        findings_base,
        findings_head,
    )
    _review_scan_summary(
        merge_base,
        base_commit,
        head_commit,
        baseline_base,
        findings_base,
        findings_head,
        result,
    )

    for path, code in sorted(result["baseline_growth"]):
        message = f"review baseline growth: '{path}': {code}"
        violations.append(message)
        error(message)

    for path, code in sorted(result["new_findings"]):
        message = f"review contract regression: '{path}': {code}"
        violations.append(message)
        error(message)

    validator_sha256 = compute_review_validator_sha256()

    print(
        "Review contract "
        f"review_contract_enforced_by={REVIEW_CONTRACT_ENFORCED_BY!r} "
        f"review_contract_head_sha={head_commit} "
        f"review_validator_sha256={validator_sha256} "
        f"review_contract_violation_count={len(violations)} "
        "baseline_source=base "
        "baseline_policy=base_inventory_intersect_base_findings"
    )

    return violations


REVIEW_VALIDATOR_MODULE_NAMES = (
    "check_repository_hygiene.py",
    "hygiene_manifest_checks.py",
    "hygiene_path_admission.py",
    "hygiene_review_parser.py",
    "hygiene_review_ratchet.py",
)


def compute_review_validator_sha256(validator_dir=None):
    """Compute a deterministic SHA-256 across all review validator modules."""
    base_dir = (
        Path(validator_dir)
        if validator_dir is not None
        else Path(__file__).resolve().parent
    )
    hasher = hashlib.sha256()
    try:
        for module_name in sorted(REVIEW_VALIDATOR_MODULE_NAMES):
            module_path = base_dir / module_name
            content = module_path.read_bytes()
            hasher.update(module_name.encode("utf-8"))
            hasher.update(b"\0")
            hasher.update(content)
            hasher.update(b"\0")
    except OSError as exc:
        raise RuntimeError(
            f"cannot hash review validator source: {exc}"
        ) from exc
    return hasher.hexdigest()


def write_review_baseline(root, base_ref):
    """Create the review baseline once, from one explicit commit."""
    commit = resolve_commit(root, base_ref, "bootstrap base ref")
    paths = tree_paths(root, commit)

    if REVIEW_BASELINE_PATH in paths:
        raise RuntimeError(
            f"'{REVIEW_BASELINE_PATH}' already exists at {commit}; bootstrap "
            "must not overwrite an existing baseline"
        )
    target = Path(root) / REVIEW_BASELINE_PATH
    if target.exists():
        raise RuntimeError(
            f"'{REVIEW_BASELINE_PATH}' already exists in the working tree; "
            "the baseline is created once"
        )

    findings = _review_findings(root, commit, paths)
    text = _serialize_review_baseline(findings)
    if _parse_review_baseline(text) != frozenset(findings):
        raise RuntimeError(
            "review baseline serialization did not round-trip; refusing to "
            "write it"
        )

    manifest_paths = [
        path for path in paths if WORK_ITEM_MANIFEST_RE.fullmatch(path)
    ]
    indebted = {path for path, _ in findings}

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(text.encode("utf-8"))

    print(f"review_baseline_bootstrap_ref={commit}")
    print(f"review_baseline_manifest_count={len(manifest_paths)}")
    print(
        "review_baseline_compliant_count="
        f"{len(manifest_paths) - len(indebted)}"
    )
    print(f"review_baseline_debt_count={len(findings)}")
    print("review_baseline_serialization_verified=true")
    return 0
