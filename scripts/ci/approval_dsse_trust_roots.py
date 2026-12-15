"""Trust-root loading, hard-floor enforcement, and base-ref binding (SEC12-06).

Split from ``scripts/ci/approval_dsse_crypto.py`` to keep all CI modules strictly
under the 1000-line maintainability threshold while enforcing:
  1. Non-downgradeable quorum floor: ``required_v2_signatures >= 2`` and
     ``distinct_roles_required is True``.
  2. Protected ``--base-ref`` trust-root binding so candidate PRs cannot inject
     rogue signers, downgrade thresholds, or co-mutate ``trusted-roots/`` with
     APR approval records to self-authorize G1.
"""

from __future__ import annotations

import base64
import hashlib
import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

RECORDS_DIR = "09-security-governance/approval-records"
DEFAULT_TRUSTED_ROOTS = "trusted-roots/approval-signers.json"

MIN_REQUIRED_V2_SIGNATURES = 2
DEFAULT_REQUIRED_V2_SIGNATURES = 2
DEFAULT_DISTINCT_ROLES_REQUIRED = True


@dataclass
class TrustedRootConfig:
    signers: dict[str, dict[str, Any]] = field(default_factory=dict)
    required_v2_signatures: int = DEFAULT_REQUIRED_V2_SIGNATURES
    distinct_roles_required: bool = DEFAULT_DISTINCT_ROLES_REQUIRED
    fulcio_root_cas: list[Any] = field(default_factory=list)
    rekor_public_keys: dict[str, Any] = field(default_factory=dict)
    forbidden_approvers: tuple[str, ...] = ()
    forbidden_oidc_issuers: tuple[str, ...] = ()


def rekor_log_id_from_public_key(public_key: Any) -> str:
    """Compute Sigstore Rekor logID (lowercase hex SHA-256 of SPKI DER)."""
    from cryptography.hazmat.primitives import serialization

    der = public_key.public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return hashlib.sha256(der).hexdigest()


def _load_x509_cert_bytes(raw: bytes) -> Any:
    from cryptography import x509

    if b"-----BEGIN CERTIFICATE-----" in raw:
        return x509.load_pem_x509_certificate(raw)
    return x509.load_der_x509_certificate(raw)


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """object_pairs_hook that rejects duplicate keys at every nesting level."""
    obj: dict[str, Any] = {}
    for key, val in pairs:
        if key in obj:
            raise ValueError(f"Duplicate JSON key {key!r} is forbidden")
        obj[key] = val
    return obj


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"Non-standard JSON constant {token!r} is forbidden")


def strict_json_loads(raw: str | bytes, *, context: str = "JSON") -> Any:
    """Parse JSON fail-closed, rejecting duplicate keys recursively and NaN/Infinity."""
    if isinstance(raw, (bytes, bytearray)):
        raw = bytes(raw).decode("utf-8", errors="strict")
    try:
        return json.loads(
            raw,
            object_pairs_hook=_reject_duplicate_json_keys,
            parse_constant=_reject_json_constant,
        )
    except ValueError as exc:
        raise ValueError(f"{context}: {exc}") from exc


def _normalize_string_tuple(raw: Any, field_name: str) -> tuple[str, ...]:
    if raw is None:
        return ()
    if not isinstance(raw, list) or any(not isinstance(item, str) for item in raw):
        raise ValueError(f"trusted-roots {field_name} must be a list of strings")
    return tuple(item.strip().lower() for item in raw if item.strip())


def parse_trusted_root_config(raw: str | bytes, *, context: str) -> TrustedRootConfig:
    """Parse and validate trusted-roots JSON with non-downgradeable policy floors."""
    data = strict_json_loads(raw, context=context)
    if not isinstance(data, dict):
        raise ValueError("trusted-roots file must be a JSON object")
    signers = data.get("signers")
    if not isinstance(signers, list) or not signers:
        raise ValueError("trusted-roots 'signers' must be a non-empty list")

    req_sigs = data.get("required_v2_signatures", DEFAULT_REQUIRED_V2_SIGNATURES)
    if (
        isinstance(req_sigs, bool)
        or not isinstance(req_sigs, int)
        or req_sigs < MIN_REQUIRED_V2_SIGNATURES
    ):
        raise ValueError(
            f"trusted-roots required_v2_signatures must be an integer >= {MIN_REQUIRED_V2_SIGNATURES} "
            f"(non-downgradeable floor), got {req_sigs!r}"
        )

    distinct_roles = data.get("distinct_roles_required", DEFAULT_DISTINCT_ROLES_REQUIRED)
    if distinct_roles is not True:
        raise ValueError(
            f"trusted-roots distinct_roles_required must be True "
            f"(non-downgradeable policy), got {distinct_roles!r}"
        )

    forbidden_approvers = _normalize_string_tuple(data.get("forbidden_approvers"), "forbidden_approvers")
    forbidden_oidc_issuers = _normalize_string_tuple(
        data.get("forbidden_oidc_issuers"), "forbidden_oidc_issuers"
    )

    indexed: dict[str, dict[str, Any]] = {}
    for idx, entry in enumerate(signers):
        if not isinstance(entry, dict):
            raise ValueError(f"trusted-roots signers[{idx}] must be a JSON object")
        raw_key_id = entry.get("key_id")
        if not isinstance(raw_key_id, str) or not raw_key_id.strip():
            raise ValueError(f"trusted-roots signers[{idx}] missing non-empty string 'key_id'")
        key_id = raw_key_id.strip()
        if key_id in indexed:
            raise ValueError(f"trusted-roots contains duplicate key_id {key_id!r}")
        norm = dict(entry)
        norm["key_id"] = key_id
        if not norm.get("public_key_pem") and isinstance(norm.get("public_key_pem_b64"), str):
            norm["public_key_pem"] = base64.b64decode(norm["public_key_pem_b64"]).decode("utf-8")
        indexed[key_id] = norm

    fulcio_cas: list[Any] = []
    raw_cas = data.get("fulcio_root_cas") or []
    if not isinstance(raw_cas, list):
        raise ValueError("trusted-roots fulcio_root_cas must be a list")
    for item in raw_cas:
        if isinstance(item, str) and item.strip():
            fulcio_cas.append(_load_x509_cert_bytes(item.encode("utf-8")))
        elif isinstance(item, dict):
            if item.get("status") is not None and item.get("status") != "ACTIVE":
                continue
            pem = item.get("cert_pem") or item.get("pem")
            if not pem and isinstance(item.get("cert_pem_b64"), str):
                pem = base64.b64decode(item["cert_pem_b64"]).decode("utf-8")
            if isinstance(pem, str) and pem.strip():
                fulcio_cas.append(_load_x509_cert_bytes(pem.encode("utf-8")))

    rekor_keys: dict[str, Any] = {}
    raw_rekor = data.get("rekor_public_keys") or []
    if not isinstance(raw_rekor, list):
        raise ValueError("trusted-roots rekor_public_keys must be a list")
    if raw_rekor:
        from cryptography.hazmat.primitives import serialization

        for item in raw_rekor:
            pem_str: str | None = None
            declared_log_id: str | None = None
            if isinstance(item, str) and item.strip():
                pem_str = item
            elif isinstance(item, dict):
                if item.get("status") is not None and item.get("status") != "ACTIVE":
                    continue
                pem_str = item.get("public_key_pem")
                if not pem_str and isinstance(item.get("public_key_pem_b64"), str):
                    pem_str = base64.b64decode(item["public_key_pem_b64"]).decode("utf-8")
                if isinstance(item.get("log_id"), str) and item["log_id"].strip():
                    declared_log_id = item["log_id"].strip().lower()
            if isinstance(pem_str, str) and pem_str.strip():
                pub = serialization.load_pem_public_key(pem_str.encode("utf-8"))
                derived_id = rekor_log_id_from_public_key(pub)
                if declared_log_id and declared_log_id != derived_id:
                    raise ValueError(
                        f"trusted-roots rekor log_id {declared_log_id!r} does not match derived SPKI sha256 {derived_id!r}"
                    )
                rekor_keys[derived_id] = pub

    return TrustedRootConfig(
        signers=indexed,
        required_v2_signatures=req_sigs,
        distinct_roles_required=distinct_roles,
        fulcio_root_cas=fulcio_cas,
        rekor_public_keys=rekor_keys,
        forbidden_approvers=forbidden_approvers,
        forbidden_oidc_issuers=forbidden_oidc_issuers,
    )


def _load_trusted_root_config(path: Path | None) -> TrustedRootConfig:
    if path is None:
        raise FileNotFoundError(
            f"trusted-roots path is required (expected {DEFAULT_TRUSTED_ROOTS})"
        )
    if not path.is_file():
        raise FileNotFoundError(f"trusted-roots file not found: {path}")
    return parse_trusted_root_config(
        path.read_text(encoding="utf-8"),
        context=f"trusted-roots {path.name}",
    )


def _load_trusted_roots(path: Path | None) -> dict[str, dict[str, Any]]:
    return _load_trusted_root_config(path).signers


def _is_apr_artifact_path(rel: str) -> bool:
    norm = rel.replace("\\", "/").lstrip("./")
    if not norm.startswith(f"{RECORDS_DIR}/"):
        return False
    name = Path(norm).name
    return name.startswith("APR-") and (norm.endswith(".yaml") or norm.endswith(".sigstore.json"))


def _has_candidate_apr_changes(root: Path, base_ref: str) -> tuple[bool, str | None]:
    """Return True if candidate working tree adds/modifies any APR record relative to base_ref."""
    diff_res = subprocess.run(
        ["git", "-C", str(root), "-c", "core.quotePath=false", "diff", "--name-status", "-M", base_ref],
        capture_output=True,
        text=True,
        check=False,
    )
    if diff_res.returncode != 0:
        return False, f"git diff against {base_ref!r} failed while checking APR co-mutation: {diff_res.stderr.strip()}"
    for line in diff_res.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) >= 2 and any(_is_apr_artifact_path(p.strip()) for p in parts[1:] if p.strip()):
            return True, None

    untracked_res = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--others", "--exclude-standard", "--", RECORDS_DIR],
        capture_output=True,
        text=True,
        check=False,
    )
    if untracked_res.returncode != 0:
        return False, f"git ls-files failed while checking untracked APR records: {untracked_res.stderr.strip()}"
    if any(_is_apr_artifact_path(line.strip()) for line in untracked_res.stdout.splitlines() if line.strip()):
        return True, None

    return False, None


def resolve_trusted_root_for_repo(
    root: Path,
    trusted_roots_path: Path | None,
    base_ref: str | None,
) -> tuple[TrustedRootConfig | None, bool, list[str]]:
    """Resolve authoritative trust-root config, binding to protected base_ref when available.

    Returns ``(trusted_config, is_bootstrap, errors)``:
      * When ``trusted_roots_path`` is explicitly supplied, loads it directly with hard floors.
      * When ``base_ref`` is supplied and ``DEFAULT_TRUSTED_ROOTS`` exists at ``base_ref``,
        loads the authoritative config from ``git show <base_ref>:trusted-roots/approval-signers.json``
        (never trusting candidate PR edits to verify APR records) and validates the working-tree
        copy against deletion, threshold downgrade, forbidden-list relaxation, and APR co-mutation.
      * When ``base_ref`` is supplied and ``DEFAULT_TRUSTED_ROOTS`` does not yet exist at
        ``base_ref`` (initial bootstrap PR), loads the working-tree file with hard floors and
        sets ``is_bootstrap=True`` so the caller rejects any v2 APR self-authorization.
    """
    if trusted_roots_path is not None:
        try:
            return _load_trusted_root_config(trusted_roots_path), False, []
        except Exception as exc:
            return None, False, [f"failed to load trusted-roots: {exc}"]

    wt_path = root / DEFAULT_TRUSTED_ROOTS
    if not base_ref:
        try:
            return _load_trusted_root_config(wt_path), False, []
        except Exception as exc:
            return None, False, [f"failed to load trusted-roots: {exc}"]

    verify_ref = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--verify", f"{base_ref}^{{commit}}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if verify_ref.returncode != 0:
        return None, False, [f"failed to resolve base-ref {base_ref!r} for trusted-roots: {verify_ref.stderr.strip()}"]

    spec = f"{base_ref}:{DEFAULT_TRUSTED_ROOTS}"
    exists_res = subprocess.run(
        ["git", "-C", str(root), "cat-file", "-e", spec],
        capture_output=True,
        text=True,
        check=False,
    )
    if exists_res.returncode != 0:
        # Initial bootstrap PR before trusted-roots/approval-signers.json lands on base_ref.
        try:
            wt_cfg = _load_trusted_root_config(wt_path)
        except Exception as exc:
            return None, True, [f"failed to load bootstrap trusted-roots: {exc}"]
        return wt_cfg, True, []

    show_res = subprocess.run(
        ["git", "-C", str(root), "show", spec],
        capture_output=True,
        text=True,
        check=False,
    )
    if show_res.returncode != 0:
        return None, False, [f"git show {spec!r} failed: {show_res.stderr.strip()}"]

    base_raw = show_res.stdout
    try:
        base_cfg = parse_trusted_root_config(base_raw, context=f"base-ref {spec}")
    except Exception as exc:
        return None, False, [f"failed to parse base-ref trusted-roots ({spec}): {exc}"]

    errors: list[str] = []
    if not wt_path.is_file():
        errors.append(
            f"candidate PR deleted or removed {DEFAULT_TRUSTED_ROOTS} relative to protected base {base_ref}"
        )
        return base_cfg, False, errors

    wt_raw = wt_path.read_text(encoding="utf-8")
    try:
        wt_cfg = parse_trusted_root_config(wt_raw, context=f"working-tree {DEFAULT_TRUSTED_ROOTS}")
    except Exception as exc:
        errors.append(f"candidate working-tree {DEFAULT_TRUSTED_ROOTS} failed validation: {exc}")
        return base_cfg, False, errors

    if wt_cfg.required_v2_signatures < base_cfg.required_v2_signatures:
        errors.append(
            f"candidate PR downgraded {DEFAULT_TRUSTED_ROOTS} required_v2_signatures from "
            f"{base_cfg.required_v2_signatures} to {wt_cfg.required_v2_signatures} relative to {base_ref}"
        )

    removed_approvers = sorted(set(base_cfg.forbidden_approvers) - set(wt_cfg.forbidden_approvers))
    if removed_approvers:
        errors.append(
            f"candidate PR removed forbidden_approvers {removed_approvers} from "
            f"{DEFAULT_TRUSTED_ROOTS} relative to {base_ref}"
        )

    removed_issuers = sorted(set(base_cfg.forbidden_oidc_issuers) - set(wt_cfg.forbidden_oidc_issuers))
    if removed_issuers:
        errors.append(
            f"candidate PR removed forbidden_oidc_issuers {removed_issuers} from "
            f"{DEFAULT_TRUSTED_ROOTS} relative to {base_ref}"
        )

    if wt_raw != base_raw:
        has_apr_changes, apr_err = _has_candidate_apr_changes(root, base_ref)
        if apr_err:
            errors.append(apr_err)
        elif has_apr_changes:
            errors.append(
                f"candidate PR mutated {DEFAULT_TRUSTED_ROOTS} in the same change as APR approval records "
                f"(self-authorization vector blocked; trust-root updates must be isolated from APR submissions)"
            )

    return base_cfg, False, errors
