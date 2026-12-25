#!/usr/bin/env python3
"""SEC12-06 (Issue #3334) APR-2026 v2 DSSE / Sigstore anti-tamper validator.

Enforces the dual-file approval record contract:
  * `09-security-governance/approval-records/APR-YYYY-NNNN.yaml` (`schema_version: 2`)
  * `09-security-governance/approval-records/APR-YYYY-NNNN.sigstore.json`
    (DSSE PAE over in-toto Statement v1 + Fulcio OIDC certificate chain & Rekor SET,
     or pre-registered hardware KMS public keys in `trusted-roots/approval-signers.json`
     enforcing 2-of-N distinct-role quorum).

Ratchet / grandfathering policy:
  * Existing unsigned historical records `APR-2026-0001`..`APR-2026-0047`
    (`schema_version: 1`) are grandfathered in default `ratchet` mode so CI does
    not break before Owner-executed OIDC signing, while any new record
    (`>= APR-2026-0048`), any `schema_version: 2` record, any orphan sidecar, or
    any in-place historical mutation (with `--base-ref`) fails closed (exit 1).
  * `--strict` / `--mode strict` (alias `--strict-v2`) disables grandfathering and fails closed on
    every unsigned v1 record.
  * Duplicate `INITIAL` records are rejected across the verified v2 set and against any
    legacy v1 `INITIAL` for the same `document_path`; migrating a legacy approval uses
    `AMEND` with `supersedes` instead of a second `INITIAL`.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore[import-untyped]
except Exception:  # pragma: no cover - fallback when PyYAML is absent
    yaml = None  # type: ignore[assignment]

try:
    from scripts.ci.approval_dsse_crypto import (
        ALLOWED_CHANGE_TYPES,
        ALLOWED_DECISIONS,
        ALLOWED_KMS_ALGORITHMS,
        APR_V2_PREDICATE_TYPE,
        DEFAULT_DISTINCT_ROLES_REQUIRED,
        DEFAULT_REQUIRED_V2_SIGNATURES,
        DEFAULT_TRUSTED_ROOTS,
        DSSE_PAYLOAD_TYPE,
        FORBIDDEN_SIGNER_TOKENS,
        FULCIO_ISSUER_OIDS,
        INTOTO_STATEMENT_TYPE,
        LEGACY_V1_MAX_SEQ,
        LEGACY_V1_MAX_YEAR,
        MIN_REQUIRED_V2_SIGNATURES,
        RECORD_ID_RE,
        RECORDS_DIR,
        SHA1_RE,
        SHA256_RE,
        TrustedRootConfig,
        ValidationReport,
        _cert_validity_window,
        _extract_cert_identity,
        _extract_certs_from_material,
        _is_ca_cert,
        _is_forbidden_identity,
        _is_grandfathered_id,
        _load_trusted_root_config,
        _load_trusted_roots,
        _load_x509_cert_bytes,
        _load_yaml_file,
        _strict_b64decode,
        strict_json_loads,
        strict_yaml_load,
        _verify_crypto_sig,
        _verify_fulcio_bundle,
        _verify_kms_bundle,
        _verify_rekor_tlog_entry,
        _verify_x509_chain,
        canonical_body_sha256,
        dsse_pae,
        git_blob_sha1,
        parse_trusted_root_config,
        raw_sha256,
        rekor_log_id_from_public_key,
        rekor_set_canonical_payload,
        resolve_trusted_root_for_repo,
        rfc9162_merkle_root,
    )
    from scripts.ci.approval_dsse_selftest import (
        _build_signed_v2_fixture,
        _sign_pae,
        self_test,
    )
except ImportError:
    from approval_dsse_crypto import (  # type: ignore[no-redef]
        ALLOWED_CHANGE_TYPES,
        ALLOWED_DECISIONS,
        ALLOWED_KMS_ALGORITHMS,
        APR_V2_PREDICATE_TYPE,
        DEFAULT_DISTINCT_ROLES_REQUIRED,
        DEFAULT_REQUIRED_V2_SIGNATURES,
        DEFAULT_TRUSTED_ROOTS,
        DSSE_PAYLOAD_TYPE,
        FORBIDDEN_SIGNER_TOKENS,
        FULCIO_ISSUER_OIDS,
        INTOTO_STATEMENT_TYPE,
        LEGACY_V1_MAX_SEQ,
        LEGACY_V1_MAX_YEAR,
        MIN_REQUIRED_V2_SIGNATURES,
        RECORD_ID_RE,
        RECORDS_DIR,
        SHA1_RE,
        SHA256_RE,
        TrustedRootConfig,
        ValidationReport,
        _cert_validity_window,
        _extract_cert_identity,
        _extract_certs_from_material,
        _is_ca_cert,
        _is_forbidden_identity,
        _is_grandfathered_id,
        _load_trusted_root_config,
        _load_trusted_roots,
        _load_x509_cert_bytes,
        _load_yaml_file,
        _strict_b64decode,
        strict_json_loads,
        strict_yaml_load,
        _verify_crypto_sig,
        _verify_fulcio_bundle,
        _verify_kms_bundle,
        _verify_rekor_tlog_entry,
        _verify_x509_chain,
        canonical_body_sha256,
        dsse_pae,
        git_blob_sha1,
        parse_trusted_root_config,
        raw_sha256,
        rekor_log_id_from_public_key,
        rekor_set_canonical_payload,
        resolve_trusted_root_for_repo,
        rfc9162_merkle_root,
    )
    from approval_dsse_selftest import (  # type: ignore[no-redef]
        _build_signed_v2_fixture,
        _sign_pae,
        self_test,
    )


def _extract_doc_decision_status(doc_text: str) -> str | None:
    """Extract decision_status from Markdown YAML frontmatter if present."""
    normalized = doc_text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    close_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            close_idx = idx
            break
    if close_idx is None:
        raise ValueError("unclosed YAML frontmatter: missing closing '---' delimiter")
    fm_text = "\n".join(lines[1:close_idx])
    parsed: Any = strict_yaml_load(fm_text)
    if not isinstance(parsed, dict):
        raise ValueError("frontmatter YAML root must be a mapping")
    if isinstance(parsed, dict):
        meta = parsed.get("document_metadata")
        if isinstance(meta, dict):
            lifecycle = meta.get("lifecycle")
            if isinstance(lifecycle, dict):
                approval = lifecycle.get("approval")
                if isinstance(approval, dict) and isinstance(approval.get("decision_status"), str):
                    return approval["decision_status"].strip()
            if isinstance(meta.get("decision_status"), str):
                return meta["decision_status"].strip()
        if isinstance(parsed.get("decision_status"), str):
            return parsed["decision_status"].strip()
    return None


def _canonicalize_doc_key(root_resolved: Path, raw_doc_path: str) -> str:
    """Resolve a repo-relative document_path to its canonical POSIX key if within root."""
    doc_rel = raw_doc_path.strip().replace("\\", "/")
    if not doc_rel:
        return ""
    doc_rel_path = Path(doc_rel)
    if doc_rel_path.is_absolute() or doc_rel.startswith("/"):
        return doc_rel
    try:
        target_resolved = (root_resolved / doc_rel_path).resolve()
    except OSError:
        return doc_rel
    if not target_resolved.is_relative_to(root_resolved):
        return doc_rel
    return target_resolved.relative_to(root_resolved).as_posix()


def _validate_v2_record(
    root: Path,
    yaml_path: Path,
    data: dict[str, Any],
    trusted_config: TrustedRootConfig,
) -> tuple[list[str], dict[str, Any] | None]:
    errors: list[str] = []
    rel_yaml = yaml_path.relative_to(root).as_posix()
    record_id = data.get("record_id")
    if not isinstance(record_id, str) or not RECORD_ID_RE.match(record_id):
        return [f"{rel_yaml}: invalid record_id {record_id!r}"], None
    if yaml_path.stem != record_id:
        errors.append(f"{rel_yaml}: record_id {record_id!r} does not match filename stem {yaml_path.stem!r}")

    doc_path_str = data.get("document_path")
    if not isinstance(doc_path_str, str) or not doc_path_str.strip():
        return [f"{rel_yaml}: missing document_path"], None
    doc_rel = doc_path_str.strip().replace("\\", "/")
    doc_rel_path = Path(doc_rel)
    if doc_rel_path.is_absolute() or doc_rel.startswith("/") or ".." in doc_rel_path.parts:
        return [f"{rel_yaml}: invalid document_path (must be repo-relative without traversal): {doc_rel!r}"], None
    root_resolved = root.resolve()
    target_doc = root_resolved / doc_rel_path
    try:
        target_resolved = target_doc.resolve()
    except OSError as exc:
        return [f"{rel_yaml}: invalid document_path {doc_rel!r}: {exc}"], None
    if not target_resolved.is_relative_to(root_resolved):
        return [f"{rel_yaml}: document_path escapes repository root: {doc_rel!r}"], None
    canonical_rel = target_resolved.relative_to(root_resolved).as_posix()
    if canonical_rel in ("", ".") or doc_rel != canonical_rel or "\\" in doc_path_str:
        return [
            f"{rel_yaml}: non-canonical document_path {doc_path_str!r} (expected {canonical_rel!r})"
        ], None
    doc_rel = canonical_rel

    # Validate sidecar exists.
    sidecar_path = yaml_path.with_suffix(".sigstore.json")
    if not sidecar_path.is_file():
        errors.append(f"{rel_yaml}: missing required Sigstore DSSE sidecar {sidecar_path.name}")
        return errors, None

    try:
        bundle = strict_json_loads(sidecar_path.read_text(encoding="utf-8"), context=sidecar_path.name)
    except Exception as exc:
        return [f"{rel_yaml}: invalid JSON in {sidecar_path.name}: {exc}"], None
    if not isinstance(bundle, dict):
        return [f"{rel_yaml}: {sidecar_path.name} root must be a JSON object"], None

    envelope = bundle.get("dsseEnvelope")
    material = bundle.get("verificationMaterial")
    if not isinstance(envelope, dict):
        errors.append(f"{rel_yaml}: {sidecar_path.name} missing dsseEnvelope")
        return errors, None
    if not isinstance(material, dict):
        errors.append(f"{rel_yaml}: {sidecar_path.name} missing verificationMaterial")
        return errors, None

    payload_type = envelope.get("payloadType")
    if payload_type != DSSE_PAYLOAD_TYPE:
        errors.append(f"{rel_yaml}: dsseEnvelope.payloadType must be {DSSE_PAYLOAD_TYPE!r}, got {payload_type!r}")
        return errors, None

    signatures = envelope.get("signatures")
    if not isinstance(signatures, list) or not signatures:
        errors.append(f"{rel_yaml}: dsseEnvelope.signatures must be a non-empty list")
        return errors, None

    try:
        payload_bytes = _strict_b64decode(envelope.get("payload"), "dsseEnvelope.payload")
        statement = strict_json_loads(payload_bytes, context="dsseEnvelope.payload")
    except Exception as exc:
        return [f"{rel_yaml}: invalid DSSE payload: {exc}"], None

    if not isinstance(statement, dict):
        return [f"{rel_yaml}: in-toto statement must be a JSON object"], None
    if statement.get("_type") != INTOTO_STATEMENT_TYPE:
        errors.append(f"{rel_yaml}: statement._type must be {INTOTO_STATEMENT_TYPE!r}")
    if statement.get("predicateType") != APR_V2_PREDICATE_TYPE:
        errors.append(f"{rel_yaml}: statement.predicateType must be {APR_V2_PREDICATE_TYPE!r}")

    predicate = statement.get("predicate")
    if not isinstance(predicate, dict):
        errors.append(f"{rel_yaml}: statement.predicate must be an object")
        return errors, None

    # Validate predicate <-> YAML binding.
    if predicate.get("record_id") != record_id:
        errors.append(f"{rel_yaml}: predicate.record_id mismatch")
    if predicate.get("document_path") != doc_rel:
        errors.append(f"{rel_yaml}: predicate.document_path mismatch")
    decision = data.get("decision")
    if decision not in ALLOWED_DECISIONS or predicate.get("decision") != decision:
        errors.append(f"{rel_yaml}: invalid or mismatched decision {decision!r}")

    change_type = data.get("change_type")
    if change_type not in ALLOWED_CHANGE_TYPES or predicate.get("change_type") != change_type:
        errors.append(f"{rel_yaml}: invalid or mismatched change_type {change_type!r}")

    supersedes = data.get("supersedes")
    if predicate.get("supersedes") != supersedes:
        errors.append(f"{rel_yaml}: predicate.supersedes mismatch with YAML")
    if change_type == "INITIAL" and supersedes:
        errors.append(f"{rel_yaml}: INITIAL record must not carry supersedes")
    if change_type in {"AMEND", "REVOKE"} and (not isinstance(supersedes, str) or not RECORD_ID_RE.match(supersedes)):
        errors.append(f"{rel_yaml}: {change_type} requires valid supersedes APR-YYYY-NNNN")

    # Validate approver_identity (anti-spoofing / anti-CI-signing).
    identity = predicate.get("approver_identity")
    if not isinstance(identity, dict):
        errors.append(f"{rel_yaml}: predicate.approver_identity must be an object")
        return errors, None
    for req_key in ("oidc_issuer", "subject_uri", "github_login"):
        val = identity.get(req_key)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"{rel_yaml}: predicate.approver_identity.{req_key} is missing or empty")
        elif _is_forbidden_identity(val):
            errors.append(f"{rel_yaml}: predicate.approver_identity.{req_key}={val!r} is forbidden")

    yaml_approver = data.get("approver")
    if not isinstance(yaml_approver, str) or yaml_approver.strip() != identity.get("github_login"):
        errors.append(f"{rel_yaml}: YAML approver {yaml_approver!r} must match predicate github_login")
    elif _is_forbidden_identity(yaml_approver):
        errors.append(f"{rel_yaml}: YAML approver {yaml_approver!r} is forbidden")

    # Verify target document exists and matches full-file sha256 + canonical body sha256 + gitBlob.
    # Note: NEVER skip Draft or Under-Review documents; Draft targets MUST fail closed per policy §4.1.1.
    if not target_resolved.is_file():
        errors.append(f"{rel_yaml}: target document does not exist: {doc_rel}")
    else:
        doc_raw = target_resolved.read_bytes()
        try:
            doc_text = doc_raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"{rel_yaml}: target document {doc_rel} is not valid UTF-8: {exc}")
            doc_text = ""
        if doc_text:
            try:
                doc_decision_status = _extract_doc_decision_status(doc_text)
            except Exception as exc:
                errors.append(
                    f"{rel_yaml}: target document {doc_rel} frontmatter YAML is invalid: {exc}"
                )
                doc_decision_status = None
            if doc_decision_status is not None and doc_decision_status.lower() == "draft":
                errors.append(
                    f"{rel_yaml}: target document {doc_rel} has decision_status 'Draft' (fail-closed)"
                )
        expected_raw_sha = raw_sha256(doc_raw)
        expected_body_sha = canonical_body_sha256(doc_text) if doc_text else ""
        expected_git_blob = git_blob_sha1(doc_raw)

        subjects = statement.get("subject")
        if not isinstance(subjects, list) or not subjects:
            errors.append(f"{rel_yaml}: statement.subject must be a non-empty list")
        else:
            doc_subj = next(
                (s for s in subjects if isinstance(s, dict) and s.get("name") == doc_rel),
                None,
            )
            if doc_subj is None:
                errors.append(f"{rel_yaml}: statement.subject missing entry for {doc_rel!r}")
            else:
                digests = doc_subj.get("digest")
                if not isinstance(digests, dict):
                    errors.append(f"{rel_yaml}: subject.digest must be an object")
                else:
                    if digests.get("sha256") != expected_raw_sha:
                        errors.append(
                            f"{rel_yaml}: full-file sha256 mismatch for {doc_rel} "
                            f"(frontmatter or body tampered)"
                        )
                    if digests.get("aimba_canonical_body_sha256") != expected_body_sha:
                        errors.append(f"{rel_yaml}: aimba_canonical_body_sha256 mismatch for {doc_rel}")
                    if digests.get("gitBlob") != expected_git_blob:
                        errors.append(f"{rel_yaml}: gitBlob sha1 mismatch for {doc_rel}")

            # Optional APR YAML raw-bytes subject binding (enforced if present).
            apr_subj = next(
                (s for s in subjects if isinstance(s, dict) and s.get("name") == rel_yaml),
                None,
            )
            if apr_subj is not None:
                apr_digests = apr_subj.get("digest") or {}
                if apr_digests.get("sha256") != raw_sha256(yaml_path.read_bytes()):
                    errors.append(f"{rel_yaml}: APR YAML raw sha256 mismatch")

    # Verify cryptographic signatures over DSSE PAE.
    pae = dsse_pae(payload_type, payload_bytes)
    if any(k in material for k in ("certificate", "x509CertificateChain", "certificatePem", "signers")):
        crypto_errors = _verify_fulcio_bundle(
            material, signatures, payload_bytes, pae, identity, trusted_config
        )
    elif "publicKey" in material:
        crypto_errors = _verify_kms_bundle(material, signatures, pae, trusted_config, identity)
    else:
        crypto_errors = ["verificationMaterial must contain Fulcio certificate or KMS publicKey"]
    errors.extend(f"{rel_yaml}: {err}" for err in crypto_errors)

    meta = {
        "record_id": record_id,
        "document_path": doc_rel,
        "decision": decision,
        "change_type": change_type,
        "supersedes": supersedes,
        "path": rel_yaml,
    }
    return errors, meta


def _check_history_immutability(root: Path, base_ref: str) -> list[str]:
    """Fail closed if any existing APR YAML or sigstore sidecar was modified/deleted."""
    res = subprocess.run(
        ["git", "-C", str(root), "diff", "--name-status", base_ref, "--", RECORDS_DIR],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        return [f"git diff against {base_ref!r} failed: {res.stderr.strip()}"]
    errors: list[str] = []
    for line in res.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        status = parts[0]
        rel = parts[1] if len(parts) > 1 else ""
        if not (rel.endswith(".yaml") or rel.endswith(".sigstore.json")):
            continue
        name = Path(rel).name
        if not name.startswith("APR-"):
            continue
        if not status.startswith("A"):
            errors.append(f"in-place mutation ({status}) of historical approval record {rel} is forbidden")
    return errors


def _list_base_ref_records(root: Path, base_ref: str) -> tuple[set[str] | None, str | None]:
    """Return APR YAML paths already committed at base_ref (fail-closed on git error)."""
    res = subprocess.run(
        ["git", "-C", str(root), "ls-tree", "-r", "--name-only", base_ref, "--", RECORDS_DIR],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        return None, f"git ls-tree against {base_ref!r} failed: {res.stderr.strip()}"
    existing = {
        line.strip()
        for line in res.stdout.splitlines()
        if line.strip().endswith(".yaml") and Path(line.strip()).name.startswith("APR-")
    }
    return existing, None


def validate_repository(
    root: Path,
    mode: str = "ratchet",
    trusted_roots_path: Path | None = None,
    base_ref: str | None = None,
) -> ValidationReport:
    report = ValidationReport(mode=mode)
    records_dir = root / RECORDS_DIR
    if not records_dir.is_dir():
        report.errors.append(
            f"{RECORDS_DIR} directory not found (fail-closed: approval records directory is required)"
        )
        return report

    base_existing_records: set[str] | None = None
    if base_ref:
        report.errors.extend(_check_history_immutability(root, base_ref))
        base_existing_records, ls_err = _list_base_ref_records(root, base_ref)
        if ls_err:
            report.errors.append(ls_err)

    trusted_config, is_bootstrap_trust_root, root_errors = resolve_trusted_root_for_repo(
        root=root,
        trusted_roots_path=trusted_roots_path,
        base_ref=base_ref,
    )
    if root_errors:
        report.errors.extend(root_errors)
    if trusted_config is None:
        return report

    yaml_files = sorted(records_dir.glob("APR-*.yaml"))
    sidecar_files = sorted(records_dir.glob("APR-*.sigstore.json"))
    yaml_stems = {p.stem for p in yaml_files}
    for sidecar in sidecar_files:
        stem = sidecar.name[: -len(".sigstore.json")]
        if stem not in yaml_stems:
            report.errors.append(f"{sidecar.relative_to(root).as_posix()}: orphan sigstore sidecar without YAML")

    v2_records_by_id: dict[str, dict[str, Any]] = {}
    all_records_by_id: dict[str, dict[str, Any]] = {}
    legacy_initials_by_doc: dict[str, list[str]] = {}
    v2_initials_by_doc: dict[str, list[str]] = {}
    seen_record_ids: dict[str, str] = {}
    valid_v2_ids: set[str] = set()
    dag_invalid_ids: set[str] = set()
    root_resolved = root.resolve()

    for yaml_path in yaml_files:
        report.total_records += 1
        rel = yaml_path.relative_to(root).as_posix()
        try:
            data = _load_yaml_file(yaml_path)
        except Exception as exc:
            report.errors.append(f"{rel}: failed to parse YAML: {exc}")
            continue

        raw_record_id = data.get("record_id")
        record_id = raw_record_id.strip() if isinstance(raw_record_id, str) else ""
        schema_version = data.get("schema_version")
        raw_doc_path = data.get("document_path")
        raw_doc_str = raw_doc_path.strip().replace("\\", "/") if isinstance(raw_doc_path, str) else ""
        doc_path = _canonicalize_doc_key(root_resolved, raw_doc_str) if raw_doc_str else ""

        id_error = False
        if raw_record_id is not None and not isinstance(raw_record_id, str):
            report.errors.append(f"{rel}: record_id must be a string, got {type(raw_record_id).__name__}")
            id_error = True
        elif not record_id:
            report.errors.append(f"{rel}: missing or empty record_id")
            id_error = True
        else:
            if yaml_path.stem != record_id:
                report.errors.append(
                    f"{rel}: filename stem {yaml_path.stem!r} does not match record_id {record_id!r}"
                )
                id_error = True
            if record_id in seen_record_ids:
                report.errors.append(
                    f"{rel}: duplicate record_id {record_id!r} (already declared in {seen_record_ids[record_id]})"
                )
                id_error = True
            else:
                seen_record_ids[record_id] = rel

        if id_error:
            continue

        if raw_doc_path is not None and not isinstance(raw_doc_path, str):
            report.errors.append(f"{rel}: document_path must be a string, got {type(raw_doc_path).__name__}")
            continue

        all_records_by_id[record_id] = {
            "document_path": doc_path,
            "schema_version": schema_version,
            "supersedes": data.get("supersedes"),
        }
        if str(schema_version) == "2" and data.get("change_type") == "INITIAL" and doc_path:
            v2_initials_by_doc.setdefault(doc_path, []).append(record_id)

        if str(schema_version) == "1":
            if data.get("change_type") == "INITIAL" and doc_path:
                legacy_initials_by_doc.setdefault(doc_path, []).append(record_id)
            if (
                mode == "ratchet"
                and _is_grandfathered_id(record_id)
                and (base_ref is None or (base_existing_records is not None and rel in base_existing_records))
            ):
                report.grandfathered_v1.append(record_id)
                continue
            if base_ref is not None and mode == "ratchet" and _is_grandfathered_id(record_id):
                report.errors.append(
                    f"{rel}: newly added schema_version 1 record ({record_id}) is forbidden in ratchet mode (must exist at {base_ref})"
                )
                continue
            report.errors.append(
                f"{rel}: schema_version 1 record ({record_id}) is unsigned and not eligible for grandfathering in {mode} mode"
            )
            continue

        if str(schema_version) != "2":
            report.errors.append(f"{rel}: unsupported schema_version {schema_version!r} (expected 2)")
            continue

        if is_bootstrap_trust_root:
            report.errors.append(
                f"{rel}: schema_version 2 record cannot be verified against an un-committed bootstrap "
                f"{DEFAULT_TRUSTED_ROOTS} absent from protected base-ref {base_ref!r}"
            )
            continue

        errs, meta = _validate_v2_record(root, yaml_path, data, trusted_config)
        if errs:
            report.errors.extend(errs)
        if meta:
            v2_records_by_id[meta["record_id"]] = meta
            if not errs:
                valid_v2_ids.add(meta["record_id"])

    # Enforce DAG uniqueness & supersedes integrity across all records.
    for doc_path, raw_ids in v2_initials_by_doc.items():
        ids = sorted(set(raw_ids))
        if len(ids) > 1:
            report.errors.append(
                f"duplicate INITIAL v2 approval records for {doc_path}: {', '.join(ids)}"
            )
            dag_invalid_ids.update(ids)
        legacy_ids = sorted(set(legacy_initials_by_doc.get(doc_path, [])))
        if legacy_ids:
            report.errors.append(
                f"duplicate INITIAL for {doc_path}: schema_version 2 INITIAL record(s) "
                f"{', '.join(ids)} already declared by schema_version 1 record(s) "
                f"{', '.join(legacy_ids)}"
            )
            dag_invalid_ids.update(ids)

    grandfathered_legacy = set(report.grandfathered_v1)

    def _mark_dag_invalid(rec_id: str, message: str) -> bool:
        if rec_id in dag_invalid_ids:
            return False
        dag_invalid_ids.add(rec_id)
        report.errors.append(message)
        return True

    # Fixed-point propagation: a record is invalid when its supersedes parent is
    # missing, DAG-invalid, or failed verification (crypto/sidecar/binding).
    # Legacy v1 parents are accepted only as grandfathered migration anchors.
    changed = True
    while changed:
        changed = False
        for rec_id, meta in v2_records_by_id.items():
            if rec_id in dag_invalid_ids:
                continue
            sup = meta.get("supersedes")
            if not sup:
                continue
            path = meta["path"]
            if not isinstance(sup, str) or not RECORD_ID_RE.match(sup):
                changed = _mark_dag_invalid(
                    rec_id, f"{path}: supersedes target {sup!r} is not a valid record_id"
                ) or changed
                continue
            if sup == rec_id:
                changed = _mark_dag_invalid(
                    rec_id, f"{path}: record cannot supersede itself ({rec_id})"
                ) or changed
                continue
            parent = all_records_by_id.get(sup)
            if parent is None:
                changed = _mark_dag_invalid(
                    rec_id, f"{path}: supersedes target {sup!r} does not exist"
                ) or changed
                continue
            if parent["document_path"] != meta["document_path"]:
                changed = _mark_dag_invalid(
                    rec_id,
                    f"{path}: supersedes target {sup!r} belongs to {parent['document_path']!r}, "
                    f"not {meta['document_path']!r}",
                ) or changed
                continue
            # Cycle check across the supersedes chain (including legacy v1 nodes).
            visited = {rec_id}
            cursor: Any = sup
            cycle_detected = False
            while isinstance(cursor, str) and cursor in all_records_by_id:
                if cursor in visited:
                    report.errors.append(f"{path}: supersedes cycle detected involving {cursor}")
                    dag_invalid_ids.update(visited)
                    changed = True
                    cycle_detected = True
                    break
                visited.add(cursor)
                cursor = all_records_by_id[cursor].get("supersedes")
            if cycle_detected:
                continue
            parent_schema = str(parent.get("schema_version"))
            if parent_schema == "1":
                if sup not in grandfathered_legacy:
                    changed = _mark_dag_invalid(
                        rec_id,
                        f"{path}: supersedes target {sup!r} is a non-grandfathered schema_version 1 record",
                    ) or changed
                continue
            if parent_schema != "2":
                changed = _mark_dag_invalid(
                    rec_id,
                    f"{path}: supersedes target {sup!r} has unsupported schema_version "
                    f"{parent.get('schema_version')!r}",
                ) or changed
                continue
            if sup not in valid_v2_ids:
                changed = _mark_dag_invalid(
                    rec_id,
                    f"{path}: supersedes target {sup!r} failed verification and cannot anchor a v2 record",
                ) or changed
                continue
            if sup in dag_invalid_ids:
                changed = _mark_dag_invalid(
                    rec_id,
                    f"{path}: supersedes target {sup!r} is DAG-invalid and cannot anchor a v2 record",
                ) or changed
                continue

    report.verified_records = [
        meta
        for rec_id, meta in v2_records_by_id.items()
        if rec_id in valid_v2_ids and rec_id not in dag_invalid_ids
    ]
    report.v2_verified = len(report.verified_records)

    return report



def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="APR-2026 v2 DSSE / Sigstore anti-tamper gate (SEC12-06)")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--mode", choices=("ratchet", "strict"), default="ratchet")
    parser.add_argument(
        "--strict",
        "--strict-v2",
        dest="strict",
        action="store_true",
        help="Alias for --mode strict",
    )
    parser.add_argument("--trusted-roots", type=Path, default=None)
    parser.add_argument("--base-ref", type=str, default=None, help="Git ref to enforce zero in-place APR mutation")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()

    mode = "strict" if args.strict else args.mode
    report = validate_repository(
        root=args.root.resolve(),
        mode=mode,
        trusted_roots_path=args.trusted_roots,
        base_ref=args.base_ref,
    )

    if args.json:
        print(
            json.dumps(
                {
                    "ok": report.ok,
                    "mode": report.mode,
                    "total_records": report.total_records,
                    "v2_verified": report.v2_verified,
                    "grandfathered_v1_count": len(report.grandfathered_v1),
                    "grandfathered_v1": report.grandfathered_v1,
                    "errors": report.errors,
                    "warnings": report.warnings,
                },
                indent=2,
            )
        )
    else:
        for warn in report.warnings:
            print(f"WARN\t{warn}")
        for err in report.errors:
            print(f"FAIL\t{err}")
        status = "PASS" if report.ok else "FAIL"
        print(
            f"{status}\tmode={report.mode} total={report.total_records} "
            f"v2_verified={report.v2_verified} grandfathered_v1={len(report.grandfathered_v1)} "
            f"errors={len(report.errors)}"
        )

    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
