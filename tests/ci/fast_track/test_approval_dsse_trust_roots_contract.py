#!/usr/bin/env python3
"""Stdlib-only contract tests for scripts/ci/approval_dsse_trust_roots.py."""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ci import approval_dsse_trust_roots as tr


def _base_trusted_roots_dict(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "schema_version": 1,
        "required_v2_signatures": 2,
        "distinct_roles_required": True,
        "forbidden_approvers": ["github-actions[bot]", "Coordinator Session"],
        "forbidden_oidc_issuers": ["https://token.actions.githubusercontent.com"],
        "fulcio_root_cas": [],
        "rekor_public_keys": [],
        "signers": [
            {
                "key_id": "owner-i-ed25519-v1",
                "role": "Owner-I",
                "algorithm": "Ed25519",
                "status": "ACTIVE",
                "public_key_pem": "-----BEGIN PUBLIC KEY-----\nAAA=\n-----END PUBLIC KEY-----\n",
            },
            {
                "key_id": "arch-gov-ed25519-v1",
                "role": "Architecture-Governance",
                "algorithm": "Ed25519",
                "status": "ACTIVE",
                "public_key_pem": "-----BEGIN PUBLIC KEY-----\nBBB=\n-----END PUBLIC KEY-----\n",
            },
        ],
    }
    payload.update(overrides)
    return payload


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        [
            "git",
            "-C",
            str(repo),
            "-c",
            "user.name=Test User",
            "-c",
            "user.email=test@example.com",
            "-c",
            "commit.gpgsign=false",
            *args,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(
            f"git {' '.join(args)} failed (rc={proc.returncode}): {proc.stderr.strip()}"
        )
    return proc


def _init_git_repo(repo: Path) -> None:
    _git(repo, "init", "-b", "main")
    (repo / "README.md").write_text("seed\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-m", "initial commit")


def _write_trusted_roots(repo: Path, payload: dict[str, object] | str) -> Path:
    target = repo / tr.DEFAULT_TRUSTED_ROOTS
    target.parent.mkdir(parents=True, exist_ok=True)
    text = payload if isinstance(payload, str) else json.dumps(payload, indent=2) + "\n"
    target.write_text(text, encoding="utf-8")
    return target


def _write_apr_file(repo: Path, filename: str, content: str = "apr: 1\n") -> Path:
    target = repo / tr.RECORDS_DIR / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return target


class TestStrictJsonLoads(unittest.TestCase):
    def test_accepts_str_bytes_and_bytearray(self) -> None:
        raw_str = '{"a": 1, "nested": [{"b": true}, null, "ok"]}'
        expected = {"a": 1, "nested": [{"b": True}, None, "ok"]}
        self.assertEqual(tr.strict_json_loads(raw_str), expected)
        self.assertEqual(tr.strict_json_loads(raw_str.encode("utf-8")), expected)
        self.assertEqual(tr.strict_json_loads(bytearray(raw_str.encode("utf-8"))), expected)

    def test_rejects_invalid_utf8_bytes(self) -> None:
        with self.assertRaises(UnicodeDecodeError):
            tr.strict_json_loads(b"\xff\xfe{}")

    def test_rejects_duplicate_keys_top_level_and_nested(self) -> None:
        with self.assertRaisesRegex(ValueError, r"ctx-top: Duplicate JSON key 'a' is forbidden"):
            tr.strict_json_loads('{"a": 1, "a": 2}', context="ctx-top")

        nested = '{"outer": {"inner": [{"k": 1, "k": 2}]}}'
        with self.assertRaisesRegex(ValueError, r"ctx-nested: Duplicate JSON key 'k' is forbidden"):
            tr.strict_json_loads(nested, context="ctx-nested")

    def test_rejects_non_standard_json_constants(self) -> None:
        for token in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(token=token):
                with self.assertRaisesRegex(
                    ValueError,
                    rf"ctx-const: Non-standard JSON constant '{token}' is forbidden",
                ):
                    tr.strict_json_loads(f'{{"v": {token}}}', context="ctx-const")

    def test_wraps_syntax_error_with_context(self) -> None:
        with self.assertRaisesRegex(ValueError, r"^my-context: "):
            tr.strict_json_loads('{"unclosed": 1', context="my-context")


class TestNormalizeStringTuple(unittest.TestCase):
    def test_normalizes_whitespace_case_and_empty_items(self) -> None:
        self.assertEqual(tr._normalize_string_tuple(None, "field_x"), ())
        self.assertEqual(tr._normalize_string_tuple([], "field_x"), ())
        self.assertEqual(
            tr._normalize_string_tuple(["  Foo ", "", "   ", "BAR\t", "baz"], "field_x"),
            ("foo", "bar", "baz"),
        )

    def test_rejects_non_list_or_non_string_elements(self) -> None:
        for bad in ("not-a-list", {"a": "b"}, 123, True, ["ok", 1], ["ok", None], [False]):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(
                    ValueError,
                    r"trusted-roots forbidden_approvers must be a list of strings",
                ):
                    tr._normalize_string_tuple(bad, "forbidden_approvers")


class TestParseTrustedRootConfig(unittest.TestCase):
    def test_minimal_valid_config_uses_secure_defaults(self) -> None:
        raw = json.dumps({"signers": [{"key_id": "  k-1  "}]})
        cfg = tr.parse_trusted_root_config(raw, context="minimal")
        self.assertEqual(cfg.required_v2_signatures, tr.DEFAULT_REQUIRED_V2_SIGNATURES)
        self.assertTrue(cfg.distinct_roles_required)
        self.assertEqual(cfg.forbidden_approvers, ())
        self.assertEqual(cfg.forbidden_oidc_issuers, ())
        self.assertEqual(cfg.fulcio_root_cas, [])
        self.assertEqual(cfg.rekor_public_keys, {})
        self.assertEqual(list(cfg.signers.keys()), ["k-1"])
        self.assertEqual(cfg.signers["k-1"]["key_id"], "k-1")

    def test_full_valid_config_from_bytes_decodes_b64_and_normalizes_lists(self) -> None:
        pem_text = "-----BEGIN PUBLIC KEY-----\nDECODED\n-----END PUBLIC KEY-----\n"
        pem_b64 = base64.b64encode(pem_text.encode("utf-8")).decode("ascii")
        payload = _base_trusted_roots_dict(
            required_v2_signatures=3,
            forbidden_approvers=["  Bot-User ", "  ", "Admin"],
            forbidden_oidc_issuers=[" HTTPS://ISSUER.EXAMPLE/A "],
            signers=[
                {
                    "key_id": " signer-b64 ",
                    "public_key_pem_b64": pem_b64,
                },
                {
                    "key_id": "signer-both",
                    "public_key_pem": "EXPLICIT_PEM",
                    "public_key_pem_b64": pem_b64,
                },
            ],
        )
        cfg = tr.parse_trusted_root_config(json.dumps(payload).encode("utf-8"), context="full")
        self.assertEqual(cfg.required_v2_signatures, 3)
        self.assertTrue(cfg.distinct_roles_required)
        self.assertEqual(cfg.forbidden_approvers, ("bot-user", "admin"))
        self.assertEqual(cfg.forbidden_oidc_issuers, ("https://issuer.example/a",))
        self.assertEqual(cfg.signers["signer-b64"]["public_key_pem"], pem_text)
        # Existing public_key_pem must not be overwritten by public_key_pem_b64.
        self.assertEqual(cfg.signers["signer-both"]["public_key_pem"], "EXPLICIT_PEM")

    def test_rejects_non_object_root_and_invalid_signers_container(self) -> None:
        for raw in ("[]", '"hello"', "42", "null"):
            with self.subTest(raw=raw):
                with self.assertRaisesRegex(ValueError, r"must be a JSON object"):
                    tr.parse_trusted_root_config(raw, context="root-type")

        for bad_signers in (None, [], {}, "signer"):
            with self.subTest(bad_signers=bad_signers):
                payload = _base_trusted_roots_dict(signers=bad_signers)
                with self.assertRaisesRegex(ValueError, r"'signers' must be a non-empty list"):
                    tr.parse_trusted_root_config(json.dumps(payload), context="signers-type")

    def test_enforces_non_downgradeable_required_v2_signatures_floor(self) -> None:
        for bad_val in (0, 1, -1, True, False, 2.0, "2", None):
            with self.subTest(bad_val=bad_val):
                payload = _base_trusted_roots_dict(required_v2_signatures=bad_val)
                with self.assertRaisesRegex(
                    ValueError,
                    r"required_v2_signatures must be an integer >= 2 \(non-downgradeable floor\)",
                ):
                    tr.parse_trusted_root_config(json.dumps(payload), context="floor-sigs")

    def test_enforces_non_downgradeable_distinct_roles_required(self) -> None:
        for bad_val in (False, 1, 0, "true", None, []):
            with self.subTest(bad_val=bad_val):
                payload = _base_trusted_roots_dict(distinct_roles_required=bad_val)
                with self.assertRaisesRegex(
                    ValueError,
                    r"distinct_roles_required must be True \(non-downgradeable policy\)",
                ):
                    tr.parse_trusted_root_config(json.dumps(payload), context="floor-roles")

    def test_rejects_malformed_or_duplicate_signer_entries(self) -> None:
        with self.assertRaisesRegex(ValueError, r"signers\[0\] must be a JSON object"):
            tr.parse_trusted_root_config(
                json.dumps(_base_trusted_roots_dict(signers=["not-a-dict"])),
                context="signer-not-dict",
            )

        for bad_id in (None, "", "   ", 123, True):
            with self.subTest(bad_id=bad_id):
                with self.assertRaisesRegex(
                    ValueError, r"signers\[0\] missing non-empty string 'key_id'"
                ):
                    tr.parse_trusted_root_config(
                        json.dumps(_base_trusted_roots_dict(signers=[{"key_id": bad_id}])),
                        context="bad-key-id",
                    )

        dup_signers = [{"key_id": "k1"}, {"key_id": "  k1  "}]
        with self.assertRaisesRegex(ValueError, r"duplicate key_id 'k1'"):
            tr.parse_trusted_root_config(
                json.dumps(_base_trusted_roots_dict(signers=dup_signers)),
                context="dup-key-id",
            )

    def test_rejects_invalid_base64_and_non_list_ca_or_rekor_fields(self) -> None:
        bad_b64_payload = _base_trusted_roots_dict(
            signers=[{"key_id": "k1", "public_key_pem_b64": "!!!not-base64!!!"}]
        )
        with self.assertRaises(ValueError):
            tr.parse_trusted_root_config(json.dumps(bad_b64_payload), context="bad-b64")

        with self.assertRaisesRegex(ValueError, r"fulcio_root_cas must be a list"):
            tr.parse_trusted_root_config(
                json.dumps(_base_trusted_roots_dict(fulcio_root_cas={"pem": "x"})),
                context="bad-fulcio",
            )

        with self.assertRaisesRegex(ValueError, r"rekor_public_keys must be a list"):
            tr.parse_trusted_root_config(
                json.dumps(_base_trusted_roots_dict(rekor_public_keys="not-a-list")),
                context="bad-rekor",
            )

    def test_fulcio_root_cas_skips_inactive_and_blank_entries_and_loads_active_variants(self) -> None:
        inactive_payload = _base_trusted_roots_dict(
            fulcio_root_cas=[
                "   ",
                {"status": "REVOKED", "cert_pem": "IGNORED_REVOKED"},
                {"status": "ACTIVE", "cert_pem": "   "},
            ]
        )
        cfg_inactive = tr.parse_trusted_root_config(
            json.dumps(inactive_payload), context="fulcio-inactive"
        )
        self.assertEqual(cfg_inactive.fulcio_root_cas, [])

        b64_pem = base64.b64encode(b"CERT_FROM_B64").decode("ascii")
        active_payload = _base_trusted_roots_dict(
            fulcio_root_cas=[
                "CERT_RAW_STR",
                {"status": "ACTIVE", "cert_pem": "CERT_FROM_CERT_PEM"},
                {"pem": "CERT_FROM_PEM_DEFAULT_STATUS"},
                {"status": "ACTIVE", "cert_pem_b64": b64_pem},
                {"status": "RETIRED", "cert_pem": "MUST_SKIP"},
            ]
        )
        loaded_bytes: list[bytes] = []

        def _capture_cert(raw: bytes) -> str:
            loaded_bytes.append(raw)
            return f"cert:{raw.decode('utf-8')}"

        with mock.patch.object(tr, "_load_x509_cert_bytes", side_effect=_capture_cert):
            cfg_active = tr.parse_trusted_root_config(
                json.dumps(active_payload), context="fulcio-active"
            )

        self.assertEqual(
            loaded_bytes,
            [
                b"CERT_RAW_STR",
                b"CERT_FROM_CERT_PEM",
                b"CERT_FROM_PEM_DEFAULT_STATUS",
                b"CERT_FROM_B64",
            ],
        )
        self.assertEqual(len(cfg_active.fulcio_root_cas), 4)

    def test_rekor_public_keys_derives_log_id_and_rejects_mismatch(self) -> None:
        class _FakeEncoding:
            DER = "DER"

        class _FakePublicFormat:
            SubjectPublicKeyInfo = "SPKI"

        class _FakePubKey:
            def __init__(self, spki_der: bytes) -> None:
                self._der = spki_der

            def public_bytes(self, *, encoding: object, format: object) -> bytes:
                if encoding != _FakeEncoding.DER or format != _FakePublicFormat.SubjectPublicKeyInfo:
                    raise AssertionError("unexpected encoding/format")
                return self._der

        fake_serialization = types.ModuleType("cryptography.hazmat.primitives.serialization")
        fake_serialization.Encoding = _FakeEncoding  # type: ignore[attr-defined]
        fake_serialization.PublicFormat = _FakePublicFormat  # type: ignore[attr-defined]
        fake_serialization.load_pem_public_key = lambda raw: _FakePubKey(raw)  # type: ignore[attr-defined]

        fake_primitives = types.ModuleType("cryptography.hazmat.primitives")
        fake_primitives.serialization = fake_serialization  # type: ignore[attr-defined]
        fake_hazmat = types.ModuleType("cryptography.hazmat")
        fake_hazmat.primitives = fake_primitives  # type: ignore[attr-defined]
        fake_crypto = types.ModuleType("cryptography")
        fake_crypto.hazmat = fake_hazmat  # type: ignore[attr-defined]

        stub_modules = {
            "cryptography": fake_crypto,
            "cryptography.hazmat": fake_hazmat,
            "cryptography.hazmat.primitives": fake_primitives,
            "cryptography.hazmat.primitives.serialization": fake_serialization,
        }

        pem1 = "REKOR_KEY_ONE"
        pem2 = "REKOR_KEY_TWO"
        id1 = hashlib.sha256(pem1.encode("utf-8")).hexdigest()
        id2 = hashlib.sha256(pem2.encode("utf-8")).hexdigest()

        with mock.patch.dict(sys.modules, stub_modules):
            self.assertEqual(tr.rekor_log_id_from_public_key(_FakePubKey(b"abc")), hashlib.sha256(b"abc").hexdigest())

            valid_payload = _base_trusted_roots_dict(
                rekor_public_keys=[
                    pem1,
                    {
                        "status": "ACTIVE",
                        "public_key_pem_b64": base64.b64encode(pem2.encode("utf-8")).decode("ascii"),
                        "log_id": f"  {id2.upper()}  ",
                    },
                    {
                        "status": "REVOKED",
                        "public_key_pem": "SHOULD_BE_SKIPPED",
                        "log_id": "0" * 64,
                    },
                ]
            )
            cfg = tr.parse_trusted_root_config(json.dumps(valid_payload), context="rekor-ok")
            self.assertEqual(set(cfg.rekor_public_keys.keys()), {id1, id2})

            mismatch_payload = _base_trusted_roots_dict(
                rekor_public_keys=[
                    {
                        "status": "ACTIVE",
                        "public_key_pem": pem1,
                        "log_id": "f" * 64,
                    }
                ]
            )
            with self.assertRaisesRegex(
                ValueError,
                r"rekor log_id 'f+' does not match derived SPKI sha256",
            ):
                tr.parse_trusted_root_config(json.dumps(mismatch_payload), context="rekor-bad")


class TestLoadTrustedRootConfigAndSigners(unittest.TestCase):
    def test_missing_or_none_path_raises_file_not_found(self) -> None:
        with self.assertRaisesRegex(FileNotFoundError, r"trusted-roots/approval-signers\.json"):
            tr._load_trusted_root_config(None)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with self.assertRaises(FileNotFoundError):
                tr._load_trusted_root_config(tmp_path / "does-not-exist.json")
            with self.assertRaises(FileNotFoundError):
                tr._load_trusted_root_config(tmp_path)

    def test_loads_valid_file_and_exposes_signers_map(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "approval-signers.json"
            cfg_path.write_text(json.dumps(_base_trusted_roots_dict()), encoding="utf-8")
            cfg = tr._load_trusted_root_config(cfg_path)
            signers = tr._load_trusted_roots(cfg_path)
            self.assertEqual(cfg.signers, signers)
            self.assertIn("owner-i-ed25519-v1", signers)
            self.assertIn("arch-gov-ed25519-v1", signers)

    def test_real_repo_trusted_roots_file_satisfies_policy_floors(self) -> None:
        repo_roots = REPO_ROOT / tr.DEFAULT_TRUSTED_ROOTS
        cfg = tr._load_trusted_root_config(repo_roots)
        self.assertGreaterEqual(cfg.required_v2_signatures, tr.MIN_REQUIRED_V2_SIGNATURES)
        self.assertTrue(cfg.distinct_roles_required)
        self.assertGreater(len(cfg.signers), 0)


class TestAprArtifactPathAndCandidateChanges(unittest.TestCase):
    def test_is_apr_artifact_path_boundaries(self) -> None:
        self.assertTrue(tr._is_apr_artifact_path("09-security-governance/approval-records/APR-001.yaml"))
        self.assertTrue(
            tr._is_apr_artifact_path("./09-security-governance/approval-records/APR-001.sigstore.json")
        )
        self.assertTrue(
            tr._is_apr_artifact_path("09-security-governance/approval-records/2026/APR-009.yaml")
        )
        self.assertTrue(
            tr._is_apr_artifact_path(r"09-security-governance\approval-records\APR-002.sigstore.json")
        )

        for non_apr in (
            "09-security-governance/approval-records/README.md",
            "09-security-governance/approval-records/apr-001.yaml",
            "09-security-governance/approval-records/APR-001.yml",
            "09-security-governance/approval-records/APR-001.json",
            "09-security-governance/approval-records/APR-001.yaml.bak",
            "09-security-governance/approval-records-old/APR-001.yaml",
            "other-dir/APR-001.yaml",
        ):
            with self.subTest(path=non_apr):
                self.assertFalse(tr._is_apr_artifact_path(non_apr))

    def test_has_candidate_apr_changes_detects_tracked_untracked_and_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_git_repo(repo)
            base_sha = _git(repo, "rev-parse", "HEAD").stdout.strip()

            # Clean tree -> False
            self.assertEqual(tr._has_candidate_apr_changes(repo, base_sha), (False, None))

            # Non-APR untracked and modified files -> False
            (repo / "README.md").write_text("changed\n", encoding="utf-8")
            _write_apr_file(repo, "README.md", "notes\n")
            self.assertEqual(tr._has_candidate_apr_changes(repo, base_sha), (False, None))

            # Untracked APR .yaml -> True
            apr_yaml = _write_apr_file(repo, "APR-100.yaml")
            self.assertEqual(tr._has_candidate_apr_changes(repo, base_sha), (True, None))
            apr_yaml.unlink()

            # Untracked APR .sigstore.json -> True
            apr_sig = _write_apr_file(repo, "APR-101.sigstore.json", "{}\n")
            self.assertEqual(tr._has_candidate_apr_changes(repo, base_sha), (True, None))

            # Committed APR .sigstore.json relative to base_sha -> True
            _git(repo, "add", str(apr_sig.relative_to(repo)))
            _git(repo, "commit", "-m", "add apr bundle")
            self.assertEqual(tr._has_candidate_apr_changes(repo, base_sha), (True, None))

            # Invalid base_ref -> fail-closed error string
            has_changes, err = tr._has_candidate_apr_changes(repo, "nonexistent-ref-xyz")
            self.assertFalse(has_changes)
            self.assertIsNotNone(err)
            assert err is not None
            self.assertIn("git diff against 'nonexistent-ref-xyz' failed", err)


class TestResolveTrustedRootForRepo(unittest.TestCase):
    def test_explicit_trusted_roots_path_bypasses_base_ref_and_handles_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            explicit = root / "custom-roots.json"
            explicit.write_text(json.dumps(_base_trusted_roots_dict()), encoding="utf-8")

            cfg, is_bootstrap, errors = tr.resolve_trusted_root_for_repo(
                root, explicit, base_ref="nonexistent-ref"
            )
            self.assertIsNotNone(cfg)
            self.assertFalse(is_bootstrap)
            self.assertEqual(errors, [])

            cfg_bad, is_boot_bad, errs_bad = tr.resolve_trusted_root_for_repo(
                root, root / "missing.json", base_ref=None
            )
            self.assertIsNone(cfg_bad)
            self.assertFalse(is_boot_bad)
            self.assertEqual(len(errs_bad), 1)
            self.assertIn("failed to load trusted-roots", errs_bad[0])

    def test_without_base_ref_loads_working_tree_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg_missing, is_boot_missing, errs_missing = tr.resolve_trusted_root_for_repo(
                root, None, base_ref=None
            )
            self.assertIsNone(cfg_missing)
            self.assertFalse(is_boot_missing)
            self.assertEqual(len(errs_missing), 1)

            _write_trusted_roots(root, _base_trusted_roots_dict())
            cfg, is_bootstrap, errors = tr.resolve_trusted_root_for_repo(root, None, base_ref="")
            self.assertIsNotNone(cfg)
            self.assertFalse(is_bootstrap)
            self.assertEqual(errors, [])

    def test_unresolvable_base_ref_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_git_repo(repo)
            cfg, is_bootstrap, errors = tr.resolve_trusted_root_for_repo(
                repo, None, base_ref="refs/heads/does-not-exist"
            )
            self.assertIsNone(cfg)
            self.assertFalse(is_bootstrap)
            self.assertEqual(len(errors), 1)
            self.assertIn("failed to resolve base-ref", errors[0])

    def test_bootstrap_mode_when_base_ref_lacks_trusted_roots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_git_repo(repo)
            base_sha = _git(repo, "rev-parse", "HEAD").stdout.strip()

            # Missing working-tree file during bootstrap -> fail-closed with is_bootstrap=True
            cfg_miss, boot_miss, errs_miss = tr.resolve_trusted_root_for_repo(repo, None, base_sha)
            self.assertIsNone(cfg_miss)
            self.assertTrue(boot_miss)
            self.assertEqual(len(errs_miss), 1)
            self.assertIn("failed to load bootstrap trusted-roots", errs_miss[0])

            # Valid working-tree file during bootstrap -> returns wt_cfg and is_bootstrap=True
            _write_trusted_roots(repo, _base_trusted_roots_dict())
            cfg_ok, boot_ok, errs_ok = tr.resolve_trusted_root_for_repo(repo, None, base_sha)
            self.assertIsNotNone(cfg_ok)
            self.assertTrue(boot_ok)
            self.assertEqual(errs_ok, [])

    def test_corrupted_base_ref_trusted_roots_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_git_repo(repo)
            _write_trusted_roots(repo, '{"signers": [], "required_v2_signatures": 1}\n')
            _git(repo, "add", tr.DEFAULT_TRUSTED_ROOTS)
            _git(repo, "commit", "-m", "commit invalid base roots")
            base_sha = _git(repo, "rev-parse", "HEAD").stdout.strip()

            cfg, is_bootstrap, errors = tr.resolve_trusted_root_for_repo(repo, None, base_sha)
            self.assertIsNone(cfg)
            self.assertFalse(is_bootstrap)
            self.assertEqual(len(errors), 1)
            self.assertIn("failed to parse base-ref trusted-roots", errors[0])

    def test_protected_base_ref_returns_base_config_and_ignores_candidate_rogue_signer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_git_repo(repo)
            base_data = _base_trusted_roots_dict(required_v2_signatures=2)
            _write_trusted_roots(repo, base_data)
            _git(repo, "add", tr.DEFAULT_TRUSTED_ROOTS)
            _git(repo, "commit", "-m", "commit protected trusted roots")
            base_sha = _git(repo, "rev-parse", "HEAD").stdout.strip()

            # Unchanged working tree + new APR record is allowed
            apr_file = _write_apr_file(repo, "APR-200.yaml")
            cfg_same, boot_same, errs_same = tr.resolve_trusted_root_for_repo(repo, None, base_sha)
            self.assertIsNotNone(cfg_same)
            self.assertFalse(boot_same)
            self.assertEqual(errs_same, [])
            apr_file.unlink()

            # Candidate PR adds a rogue signer without APR changes:
            # isolated trust-root edit produces no error, but returned config MUST remain base_cfg!
            mutated = _base_trusted_roots_dict(required_v2_signatures=3)
            mutated["signers"] = list(mutated["signers"]) + [{"key_id": "rogue-attacker-key"}]  # type: ignore[arg-type]
            _write_trusted_roots(repo, mutated)

            cfg_mut, boot_mut, errs_mut = tr.resolve_trusted_root_for_repo(repo, None, base_sha)
            self.assertIsNotNone(cfg_mut)
            assert cfg_mut is not None
            self.assertFalse(boot_mut)
            self.assertEqual(errs_mut, [])
            self.assertNotIn("rogue-attacker-key", cfg_mut.signers)
            self.assertEqual(cfg_mut.required_v2_signatures, 2)

    def test_protected_base_ref_blocks_deletion_and_invalid_working_tree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_git_repo(repo)
            wt_file = _write_trusted_roots(repo, _base_trusted_roots_dict())
            _git(repo, "add", tr.DEFAULT_TRUSTED_ROOTS)
            _git(repo, "commit", "-m", "commit protected roots")
            base_sha = _git(repo, "rev-parse", "HEAD").stdout.strip()

            # Candidate deletes trusted-roots file
            wt_file.unlink()
            cfg_del, boot_del, errs_del = tr.resolve_trusted_root_for_repo(repo, None, base_sha)
            self.assertIsNotNone(cfg_del)
            self.assertFalse(boot_del)
            self.assertEqual(len(errs_del), 1)
            self.assertIn("deleted or removed", errs_del[0])

            # Candidate writes invalid policy (distinct_roles_required: false)
            _write_trusted_roots(repo, _base_trusted_roots_dict(distinct_roles_required=False))
            cfg_inv, boot_inv, errs_inv = tr.resolve_trusted_root_for_repo(repo, None, base_sha)
            self.assertIsNotNone(cfg_inv)
            self.assertFalse(boot_inv)
            self.assertEqual(len(errs_inv), 1)
            self.assertIn("failed validation", errs_inv[0])

    def test_protected_base_ref_blocks_downgrade_relaxation_and_apr_comutation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_git_repo(repo)
            base_data = _base_trusted_roots_dict(
                required_v2_signatures=3,
                forbidden_approvers=["github-actions[bot]", "Coordinator Session"],
                forbidden_oidc_issuers=[
                    "https://token.actions.githubusercontent.com",
                    "https://issuer.blocked.example",
                ],
            )
            _write_trusted_roots(repo, base_data)
            _git(repo, "add", tr.DEFAULT_TRUSTED_ROOTS)
            _git(repo, "commit", "-m", "commit strict base roots")
            base_sha = _git(repo, "rev-parse", "HEAD").stdout.strip()

            # Case/whitespace-only normalization change on forbidden lists is NOT a removal.
            same_meaning = _base_trusted_roots_dict(
                required_v2_signatures=3,
                forbidden_approvers=["  GITHUB-ACTIONS[BOT] ", "coordinator session"],
                forbidden_oidc_issuers=[
                    "HTTPS://TOKEN.ACTIONS.GITHUBUSERCONTENT.COM",
                    " https://issuer.blocked.example ",
                ],
            )
            _write_trusted_roots(repo, same_meaning)
            cfg_norm, _, errs_norm = tr.resolve_trusted_root_for_repo(repo, None, base_sha)
            self.assertIsNotNone(cfg_norm)
            self.assertEqual(errs_norm, [])

            # Simultaneous violations:
            # 1) downgrade required_v2_signatures from 3 -> 2
            # 2) remove forbidden_approvers entry
            # 3) remove forbidden_oidc_issuers entry
            # 4) co-mutate with an untracked APR .sigstore.json
            weakened = _base_trusted_roots_dict(
                required_v2_signatures=2,
                forbidden_approvers=["github-actions[bot]"],
                forbidden_oidc_issuers=["https://token.actions.githubusercontent.com"],
            )
            _write_trusted_roots(repo, weakened)
            _write_apr_file(repo, "APR-999.sigstore.json", "{}\n")

            cfg_bad, boot_bad, errs_bad = tr.resolve_trusted_root_for_repo(repo, None, base_sha)
            self.assertIsNotNone(cfg_bad)
            assert cfg_bad is not None
            self.assertFalse(boot_bad)
            self.assertEqual(cfg_bad.required_v2_signatures, 3)
            self.assertEqual(len(errs_bad), 4)
            joined = "\n".join(errs_bad)
            self.assertIn("downgraded", joined)
            self.assertIn("from 3 to 2", joined)
            self.assertIn("removed forbidden_approvers ['coordinator session']", joined)
            self.assertIn("removed forbidden_oidc_issuers ['https://issuer.blocked.example']", joined)
            self.assertIn("self-authorization vector blocked", joined)


if __name__ == "__main__":
    unittest.main()
