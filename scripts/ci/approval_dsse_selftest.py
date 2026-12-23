"""Built-in G1 self-test fixtures and suite for APR-2026 v2 DSSE gate (SEC12-06).

Split from ``scripts/ci/check_approval_dsse.py`` to keep all CI modules under
the 1000-line maintainability threshold while preserving full compatibility.
"""

from __future__ import annotations

import base64
import json
import tempfile
from pathlib import Path
from typing import Any

try:
    from scripts.ci.approval_dsse_crypto import (
        APR_V2_PREDICATE_TYPE,
        DEFAULT_TRUSTED_ROOTS,
        DSSE_PAYLOAD_TYPE,
        INTOTO_STATEMENT_TYPE,
        RECORDS_DIR,
        canonical_body_sha256,
        dsse_pae,
        git_blob_sha1,
        raw_sha256,
    )
except ImportError:
    from approval_dsse_crypto import (  # type: ignore[no-redef]
        APR_V2_PREDICATE_TYPE,
        DEFAULT_TRUSTED_ROOTS,
        DSSE_PAYLOAD_TYPE,
        INTOTO_STATEMENT_TYPE,
        RECORDS_DIR,
        canonical_body_sha256,
        dsse_pae,
        git_blob_sha1,
        raw_sha256,
    )

# ---------------------------------------------------------------------------
# Built-in G1 self-test suite (--self-test)
# ---------------------------------------------------------------------------

def _sign_pae(private_key: Any, pae: bytes) -> bytes:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec, ed25519

    if isinstance(private_key, ed25519.Ed25519PrivateKey):
        return private_key.sign(pae)
    if isinstance(private_key, ec.EllipticCurvePrivateKey):
        if isinstance(private_key.curve, ec.SECP256R1):
            return private_key.sign(pae, ec.ECDSA(hashes.SHA256()))
        if isinstance(private_key.curve, ec.SECP384R1):
            return private_key.sign(pae, ec.ECDSA(hashes.SHA384()))
    raise ValueError(f"unsupported private key type: {type(private_key).__name__}")


def _build_signed_v2_fixture(
    root: Path,
    private_key: Any,
    key_id: str,
    record_id: str,
    doc_rel: str,
    doc_content: str,
    approver_login: str = "oahcom",
    change_type: str = "INITIAL",
    supersedes: str | None = None,
    write_sidecar: bool = True,
    extra_signers: list[tuple[Any, str]] | None = None,
    decision: str = "APPROVED",
) -> tuple[Path, Path]:
    doc_path = root / doc_rel
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(doc_content, encoding="utf-8", newline="\n")
    doc_bytes = doc_path.read_bytes()

    records_dir = root / RECORDS_DIR
    records_dir.mkdir(parents=True, exist_ok=True)
    yaml_path = records_dir / f"{record_id}.yaml"
    lines = [
        "schema_version: 2",
        f'record_id: "{record_id}"',
        f'document_path: "{doc_rel}"',
        f'decision: "{decision}"',
        f'approver: "{approver_login}"',
        f'change_type: "{change_type}"',
    ]
    if supersedes:
        lines.append(f'supersedes: "{supersedes}"')
    yaml_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    statement = {
        "_type": INTOTO_STATEMENT_TYPE,
        "subject": [
            {
                "name": doc_rel,
                "digest": {
                    "sha256": raw_sha256(doc_bytes),
                    "aimba_canonical_body_sha256": canonical_body_sha256(doc_content),
                    "gitBlob": git_blob_sha1(doc_bytes),
                },
            },
            {
                "name": yaml_path.relative_to(root).as_posix(),
                "digest": {"sha256": raw_sha256(yaml_path.read_bytes())},
            },
        ],
        "predicateType": APR_V2_PREDICATE_TYPE,
        "predicate": {
            "record_id": record_id,
            "document_path": doc_rel,
            "decision": decision,
            "change_type": change_type,
            "supersedes": supersedes,
            "approver_identity": {
                "oidc_issuer": "https://github.com/login/oauth",
                "subject_uri": f"https://github.com/{approver_login}",
                "github_login": approver_login,
            },
        },
    }
    payload_bytes = json.dumps(statement, sort_keys=True, separators=(",", ":")).encode("utf-8")
    pae = dsse_pae(DSSE_PAYLOAD_TYPE, payload_bytes)
    all_signers: list[tuple[Any, str]] = [(private_key, key_id)]
    if extra_signers:
        all_signers.extend(extra_signers)
    sig_entries = [
        {"keyid": kid, "sig": base64.b64encode(_sign_pae(pk, pae)).decode("ascii")}
        for pk, kid in all_signers
    ]
    bundle = {
        "mediaType": "application/vnd.dev.sigstore.bundle+json;version=0.3",
        "verificationMaterial": {"publicKey": {"hint": key_id}},
        "dsseEnvelope": {
            "payloadType": DSSE_PAYLOAD_TYPE,
            "payload": base64.b64encode(payload_bytes).decode("ascii"),
            "signatures": sig_entries,
        },
    }
    sidecar_path = yaml_path.with_suffix(".sigstore.json")
    if write_sidecar:
        sidecar_path.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    return yaml_path, sidecar_path


def self_test() -> int:
    try:
        from scripts.ci.check_approval_dsse import validate_repository
    except ImportError:
        from check_approval_dsse import validate_repository  # type: ignore[no-redef]
    """Run G1 self-test vectors covering all Issue #3334 §7.1 assertions (2-of-N distinct roles)."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519

    priv_owner = ed25519.Ed25519PrivateKey.generate()
    pub_owner_pem = priv_owner.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    priv_gov = ed25519.Ed25519PrivateKey.generate()
    pub_gov_pem = priv_gov.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    priv_owner_dup = ed25519.Ed25519PrivateKey.generate()
    pub_owner_dup_pem = priv_owner_dup.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    roots_payload = {
        "required_v2_signatures": 2,
        "distinct_roles_required": True,
        "signers": [
            {
                "key_id": "kms-owner-1",
                "role": "Owner-I",
                "github_login": "oahcom",
                "oidc_issuer": "https://github.com/login/oauth",
                "subject_uri": "https://github.com/oahcom",
                "algorithm": "Ed25519",
                "status": "ACTIVE",
                "public_key_pem": pub_owner_pem,
            },
            {
                "key_id": "kms-arch-gov-1",
                "role": "Architecture-Governance",
                "github_login": "arch-reviewer",
                "oidc_issuer": "https://github.com/login/oauth",
                "subject_uri": "https://github.com/arch-reviewer",
                "algorithm": "Ed25519",
                "status": "ACTIVE",
                "public_key_pem": pub_gov_pem,
            },
            {
                "key_id": "kms-owner-2",
                "role": "Owner-I",
                "github_login": "oahcom-backup",
                "oidc_issuer": "https://github.com/login/oauth",
                "subject_uri": "https://github.com/oahcom-backup",
                "algorithm": "Ed25519",
                "status": "ACTIVE",
                "public_key_pem": pub_owner_dup_pem,
            },
        ],
    }
    doc_v1 = "---\ndocument_metadata:\n  decision_status: Approved\n---\n\nCanonical body.\n"
    draft_doc = "---\ndocument_metadata:\n  decision_status: Draft\n---\n\nDraft body.\n"

    def _run_case(name: str, expect_ok: bool, setup_fn: Any) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots_path = root / DEFAULT_TRUSTED_ROOTS
            roots_path.parent.mkdir(parents=True, exist_ok=True)
            roots_path.write_text(json.dumps(roots_payload), encoding="utf-8")
            setup_fn(root)
            rep = validate_repository(root, mode="strict", trusted_roots_path=roots_path)
            if rep.ok != expect_ok:
                raise SystemExit(
                    f"SELF-TEST FAILED [{name}]: expected ok={expect_ok}, got ok={rep.ok}, errors={rep.errors}"
                )
            print(f"G1 self-test PASS: {name} -> {'ACCEPT' if rep.ok else 'REJECT'}")

    _run_case(
        "valid v2 2-of-N distinct-role signed record",
        True,
        lambda r: _build_signed_v2_fixture(
            r,
            priv_owner,
            "kms-owner-1",
            "APR-2026-0048",
            "09-security-governance/demo.md",
            doc_v1,
            extra_signers=[(priv_gov, "kms-arch-gov-1")],
        ),
    )

    _run_case(
        "single signature rejected under 2-of-N quorum",
        False,
        lambda r: _build_signed_v2_fixture(
            r, priv_owner, "kms-owner-1", "APR-2026-0048", "09-security-governance/demo.md", doc_v1
        ),
    )

    _run_case(
        "two same-role signatures rejected under distinct_roles_required",
        False,
        lambda r: _build_signed_v2_fixture(
            r,
            priv_owner,
            "kms-owner-1",
            "APR-2026-0048",
            "09-security-governance/demo.md",
            doc_v1,
            extra_signers=[(priv_owner_dup, "kms-owner-2")],
        ),
    )

    def _tamper_frontmatter(r: Path) -> None:
        _build_signed_v2_fixture(
            r,
            priv_owner,
            "kms-owner-1",
            "APR-2026-0048",
            "09-security-governance/demo.md",
            doc_v1,
            extra_signers=[(priv_gov, "kms-arch-gov-1")],
        )
        p = r / "09-security-governance/demo.md"
        p.write_text(doc_v1.replace("Approved", "ApproveX"), encoding="utf-8")

    _run_case("frontmatter 1-char tamper rejected", False, _tamper_frontmatter)

    _run_case(
        "missing sigstore sidecar rejected",
        False,
        lambda r: _build_signed_v2_fixture(
            r,
            priv_owner,
            "kms-owner-1",
            "APR-2026-0048",
            "09-security-governance/demo.md",
            doc_v1,
            write_sidecar=False,
        ),
    )

    _run_case(
        "forged approver with untrusted key rejected",
        False,
        lambda r: _build_signed_v2_fixture(
            r,
            ed25519.Ed25519PrivateKey.generate(),
            "kms-forged",
            "APR-2026-0048",
            "09-security-governance/demo.md",
            doc_v1,
            extra_signers=[(priv_gov, "kms-arch-gov-1")],
        ),
    )

    def _dup_initial(r: Path) -> None:
        _build_signed_v2_fixture(
            r,
            priv_owner,
            "kms-owner-1",
            "APR-2026-0048",
            "09-security-governance/demo.md",
            doc_v1,
            extra_signers=[(priv_gov, "kms-arch-gov-1")],
        )
        _build_signed_v2_fixture(
            r,
            priv_owner,
            "kms-owner-1",
            "APR-2026-0049",
            "09-security-governance/demo.md",
            doc_v1,
            extra_signers=[(priv_gov, "kms-arch-gov-1")],
        )

    _run_case("duplicate INITIAL rejected", False, _dup_initial)

    def _tampered_draft(r: Path) -> None:
        _build_signed_v2_fixture(
            r,
            priv_owner,
            "kms-owner-1",
            "APR-2026-0048",
            "09-security-governance/draft.md",
            draft_doc,
            extra_signers=[(priv_gov, "kms-arch-gov-1")],
        )
        (r / "09-security-governance/draft.md").write_text(draft_doc + "tampered\n", encoding="utf-8")

    _run_case("corrupted Draft document APR not skipped", False, _tampered_draft)

    print("ALL G1 SELF-TESTS PASSED (8/8)")
    return 0
