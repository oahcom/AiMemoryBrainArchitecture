#!/usr/bin/env python3
"""Unit tests for canonical A-I Owner release approval gate (scripts/ci/release_approval.py)."""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release_approval as ra  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
SHA = "a" * 40
WORKER_SID = "99999999-9999-4999-8999-999999999990"



class ReleaseApprovalSchemaContractTests(unittest.TestCase):
    """Bidirectional SSOT contract tests between aimba-release-approval.schema.json and release_approval.py."""

    def test_schema_keys_match_runtime_allowed_keys_exactly(self) -> None:
        schema = ra.load_approval_schema()
        prop_keys = frozenset(schema["properties"].keys())
        req_keys = frozenset(schema["required"])
        self.assertEqual(prop_keys, req_keys)
        self.assertEqual(prop_keys, ra._ALLOWED_APPROVAL_KEYS)
        self.assertEqual(
            prop_keys,
            frozenset({"owner", "release_sha", "session_id", "verdict", "rejected_prs", "summary"}),
        )
        # Verify load_approval_schema() returns a deep copy and does not pollute @lru_cache.
        schema["properties"]["owner"]["enum"].append("Z")
        schema["required"].append("injected_field")
        fresh = ra.load_approval_schema()
        self.assertNotIn("Z", fresh["properties"]["owner"]["enum"])
        self.assertNotIn("injected_field", fresh["required"])

    @classmethod
    def _validate_schema_stdlib(cls, instance: object, schema: dict, path: str = "$") -> None:
        """Pure-stdlib JSON Schema Draft 2020-12 subset validator covering all approval schema rules."""
        import re as _re

        schema_type = schema.get("type")
        if schema_type == "object":
            if not isinstance(instance, dict):
                raise ValueError(f"{path}: expected object, got {type(instance).__name__}")
        elif schema_type == "string":
            if not isinstance(instance, str):
                raise ValueError(f"{path}: expected string, got {type(instance).__name__}")
        elif schema_type == "integer":
            if isinstance(instance, bool) or not isinstance(instance, int):
                raise ValueError(f"{path}: expected integer, got {type(instance).__name__}")
        elif schema_type == "array":
            if not isinstance(instance, list):
                raise ValueError(f"{path}: expected array, got {type(instance).__name__}")

        if "const" in schema and instance != schema["const"]:
            raise ValueError(f"{path}: expected const {schema['const']!r}, got {instance!r}")
        if "enum" in schema and instance not in schema["enum"]:
            raise ValueError(f"{path}: value {instance!r} not in enum {schema['enum']!r}")
        if isinstance(instance, str):
            if "minLength" in schema and len(instance) < int(schema["minLength"]):
                raise ValueError(f"{path}: length {len(instance)} < minLength {schema['minLength']}")
            if "pattern" in schema and _re.search(schema["pattern"], instance) is None:
                raise ValueError(f"{path}: {instance!r} does not match pattern {schema['pattern']!r}")
        if isinstance(instance, int) and not isinstance(instance, bool):
            if "minimum" in schema and instance < int(schema["minimum"]):
                raise ValueError(f"{path}: {instance} < minimum {schema['minimum']}")
        if isinstance(instance, list):
            if "minItems" in schema and len(instance) < int(schema["minItems"]):
                raise ValueError(f"{path}: {len(instance)} items < minItems {schema['minItems']}")
            if "maxItems" in schema and len(instance) > int(schema["maxItems"]):
                raise ValueError(f"{path}: {len(instance)} items > maxItems {schema['maxItems']}")
            if schema.get("uniqueItems") is True and len(set(instance)) != len(instance):
                raise ValueError(f"{path}: duplicate items in array")
            if "items" in schema and isinstance(schema["items"], dict):
                for idx, elem in enumerate(instance):
                    cls._validate_schema_stdlib(elem, schema["items"], f"{path}[{idx}]")
        if isinstance(instance, dict):
            for req in schema.get("required") or ():
                if req not in instance:
                    raise ValueError(f"{path}: missing required key {req!r}")
            props = schema.get("properties") or {}
            if schema.get("additionalProperties") is False or schema.get("unevaluatedProperties") is False:
                extra = set(instance.keys()) - set(props.keys())
                if extra:
                    raise ValueError(f"{path}: unexpected properties {sorted(extra)!r}")
            for key, sub_schema in props.items():
                if key in instance and isinstance(sub_schema, dict):
                    cls._validate_schema_stdlib(instance[key], sub_schema, f"{path}.{key}")
            for sub in schema.get("allOf") or ():
                if not isinstance(sub, dict):
                    continue
                if "if" in sub and "then" in sub:
                    matched = True
                    try:
                        cls._validate_schema_stdlib(instance, sub["if"], path)
                    except ValueError:
                        matched = False
                    if matched:
                        cls._validate_schema_stdlib(instance, sub["then"], path)
                else:
                    cls._validate_schema_stdlib(instance, sub, path)

    @classmethod
    def _validate_approval_payload(cls, payload: dict, schema: dict) -> None:
        cls._validate_schema_stdlib(payload, schema)
        try:
            from jsonschema import Draft202012Validator
        except ModuleNotFoundError:
            return
        Draft202012Validator(schema).validate(payload)

    def test_parsed_approvals_validate_against_json_schema_and_negatives_fail(self) -> None:
        schema = ra.load_approval_schema()
        sid = "55555555-5555-4555-8555-555555555555"

        approve_text = (
            f"AIMBA_RELEASE_APPROVAL:\nowner: D\nrelease_sha: {SHA}\n"
            f"session_id: {sid}\nverdict: APPROVE\nrejected_prs: none\n"
            "summary: Verified storage durability invariants across release candidate.\n"
        )
        approve_obj, reason = ra.parse_owner_approval(
            approve_text,
            expected_owner="D",
            expected_sha=SHA,
            expected_session_id=sid,
            require_expected_session_id=True,
        )
        self.assertIsNotNone(approve_obj, reason)
        assert approve_obj is not None
        self._validate_approval_payload(approve_obj.to_dict(), schema)

        reject_text = (
            f"AIMBA_RELEASE_APPROVAL:\nowner: I\nrelease_sha: {SHA}\n"
            f"session_id: {sid}\nverdict: REJECT\nrejected_prs: #3944, #3945\n"
            "summary: Security gate defect requires remediation before promotion.\n"
        )
        reject_obj, reason = ra.parse_owner_approval(
            reject_text,
            expected_owner="I",
            expected_sha=SHA,
            expected_session_id=sid,
            require_expected_session_id=True,
        )
        self.assertIsNotNone(reject_obj, reason)
        assert reject_obj is not None
        self._validate_approval_payload(reject_obj.to_dict(), schema)

        invalid_payloads = [
            {**approve_obj.to_dict(), "signed_sha": SHA},
            {**approve_obj.to_dict(), "rejected_prs": [3944]},
            {**reject_obj.to_dict(), "rejected_prs": []},
            {**approve_obj.to_dict(), "owner": "Z"},
            {**approve_obj.to_dict(), "release_sha": "not-a-sha"},
            {**approve_obj.to_dict(), "summary": ""},
            {**reject_obj.to_dict(), "rejected_prs": [0]},
            {**reject_obj.to_dict(), "rejected_prs": [3944, 3944]},
            {**approve_obj.to_dict(), "session_id": "forged-non-uuid-session"},
            {**approve_obj.to_dict(), "session_id": ""},
        ]
        for bad in invalid_payloads:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    self._validate_schema_stdlib(bad, schema)
                try:
                    from jsonschema import Draft202012Validator, ValidationError as JsonSchemaValidationError
                except ModuleNotFoundError:
                    continue
                with self.assertRaises(JsonSchemaValidationError):
                    Draft202012Validator(schema).validate(bad)

    def test_uppercase_release_sha_normalized_to_lowercase_and_matches_schema(self) -> None:
        schema = ra.load_approval_schema()
        sid = "66666666-6666-4666-8666-666666666666"
        upper_sha = "A1B2C3D4E5" * 4
        text = (
            f"AIMBA_RELEASE_APPROVAL:\nowner: D\nrelease_sha: {upper_sha}\n"
            f"session_id: {sid}\nverdict: APPROVE\nrejected_prs: none\n"
            "summary: Verified storage durability invariants with uppercase SHA input.\n"
        )
        parsed, reason = ra.parse_owner_approval(
            text,
            expected_owner="D",
            expected_sha=upper_sha.lower(),
            expected_session_id=sid,
            require_expected_session_id=True,
        )
        self.assertIsNotNone(parsed, reason)
        assert parsed is not None
        self.assertEqual(parsed.release_sha, upper_sha.lower())
        self.assertEqual(parsed.to_dict()["release_sha"], upper_sha.lower())
        self._validate_approval_payload(parsed.to_dict(), schema)

    def test_normative_governance_docs_align_with_release_approval_schema_fields(self) -> None:
        schema = ra.load_approval_schema()
        required_fields = tuple(schema["required"])
        rt_docs = (
            REPO_ROOT / "00-governance/pure-arch-release-train-and-review-evidence-contract.md",
            REPO_ROOT / "docs/en/00-governance/pure-arch-release-train-and-review-evidence-contract.md",
            REPO_ROOT / "docs/zh-CN/00-governance/pure-arch-release-train-and-review-evidence-contract.md",
        )
        for doc in rt_docs:
            content = doc.read_text(encoding="utf-8")
            for field_name in required_fields:
                self.assertIn(f"`{field_name}`", content, f"{doc} missing schema field {field_name}")
            for legacy_field in ("signed_sha", "dual_sign_required", "dual_sign_approvals", "actor_handle"):
                self.assertNotIn(legacy_field, content, f"{doc} still references legacy field {legacy_field}")

        ft_docs = (
            REPO_ROOT / "00-governance/release-fast-track-preapproval-contract.md",
            REPO_ROOT / "docs/en/00-governance/release-fast-track-preapproval-contract.md",
            REPO_ROOT / "docs/zh-CN/00-governance/release-fast-track-preapproval-contract.md",
        )
        for doc in ft_docs:
            content = doc.read_text(encoding="utf-8")
            self.assertIn("AIMBA_RELEASE_APPROVAL.release_sha", content, f"{doc} missing AIMBA_RELEASE_APPROVAL.release_sha")
            self.assertNotIn("AIMBA_RELEASE_APPROVAL.signed_sha", content, f"{doc} still references legacy signed_sha")


    def test_owner_f_fence_forget_requires_bilateral_owner_d_and_i_approval(self) -> None:
        changed = [
            "05-memory-runtime/fence_forget_guard.md",
            "05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md",
        ]
        module_owners, chief = ra.resolve_impacted_owners(changed, ra.load_release_owners())
        self.assertEqual(chief, "A")
        self.assertEqual(module_owners, ["D", "F", "I"])

        # F/I/A APPROVE without Owner D must be rejected (fail-closed)
        missing_d_approvals = [
            ra.OwnerApproval("F", SHA, "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1", "APPROVE", (), "Verified runtime fence convergence invariants."),
            ra.OwnerApproval("I", SHA, "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa2", "APPROVE", (), "Verified security forget-fence non-disclosure."),
            ra.OwnerApproval("A", SHA, "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa3", "APPROVE", (), "Verified integration contract alignment."),
        ]
        rejected = ra.verify_all_owner_approvals(
            module_owners, chief, missing_d_approvals, expected_sha=SHA, forbidden_sessions=(WORKER_SID,)
        )
        self.assertFalse(rejected.approved)
        self.assertEqual(rejected.missing_owners, ("D",))

        # Adding Owner D APPROVE satisfies the bilateral gate
        complete_approvals = missing_d_approvals + [
            ra.OwnerApproval("D", SHA, "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa4", "APPROVE", (), "Verified storage forget-fence single-issuer semantics."),
        ]
        accepted = ra.verify_all_owner_approvals(
            module_owners, chief, complete_approvals, expected_sha=SHA, forbidden_sessions=(WORKER_SID,)
        )
        self.assertTrue(accepted.approved)
        self.assertEqual(accepted.missing_owners, ())

    def test_auth_bilateral_keyword_triggers_owner_d_and_i_with_boundary_matching(self) -> None:
        config = ra.load_release_owners()
        auth_changed = [
            "05-memory-runtime/auth_guard.md",
            "05-memory-runtime/auth-policy.md",
        ]
        module_owners, chief = ra.resolve_impacted_owners(auth_changed, config)
        self.assertEqual(chief, "A")
        self.assertEqual(module_owners, ["D", "F", "I"])

        # Auth-only path without Owner D approval must fail closed
        missing_d = [
            ra.OwnerApproval("F", SHA, "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb1", "APPROVE", (), "Verified runtime auth guard enforcement."),
            ra.OwnerApproval("I", SHA, "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb2", "APPROVE", (), "Verified security auth policy boundary."),
            ra.OwnerApproval("A", SHA, "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb3", "APPROVE", (), "Verified integration contract alignment."),
        ]
        rejected = ra.verify_all_owner_approvals(module_owners, chief, missing_d, expected_sha=SHA, forbidden_sessions=(WORKER_SID,))
        self.assertFalse(rejected.approved)
        self.assertEqual(rejected.missing_owners, ("D",))

        accepted = ra.verify_all_owner_approvals(
            module_owners,
            chief,
            missing_d + [
                ra.OwnerApproval("D", SHA, "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb4", "APPROVE", (), "Verified storage auth boundary semantics."),
            ],
            expected_sha=SHA,
            forbidden_sessions=(WORKER_SID,),
        )
        self.assertTrue(accepted.approved)
        self.assertEqual(accepted.missing_owners, ())

        # Substring lookalikes (authentic/author/authority) must NOT trigger bilateral D/I
        non_auth_changed = [
            "05-memory-runtime/authentic_notes.md",
            "05-memory-runtime/author_profile.md",
            "05-memory-runtime/authority_view.md",
        ]
        non_auth_owners, non_auth_chief = ra.resolve_impacted_owners(non_auth_changed, config)
        self.assertEqual(non_auth_chief, "A")
        self.assertEqual(non_auth_owners, ["F"])

    def test_p1_01_fail_closed_session_id_uuid_missing_expected_and_worker_collision(self) -> None:
        valid_sid_a = "cccccccc-cccc-4ccc-8ccc-ccccccccccc1"
        valid_sid_d = "cccccccc-cccc-4ccc-8ccc-ccccccccccc2"
        worker_sid = "dddddddd-dddd-4ddd-8ddd-ddddddddddd9"

        forged_non_uuid_block = (
            "AIMBA_RELEASE_APPROVAL:\n"
            "owner: D\n"
            f"release_sha: {SHA}\n"
            "session_id: forged-session-not-uuid\n"
            "verdict: APPROVE\n"
            "rejected_prs: none\n"
            "summary: Verified storage persistence and forget fence invariants.\n"
        )
        valid_uuid_block = (
            "AIMBA_RELEASE_APPROVAL:\n"
            "owner: D\n"
            f"release_sha: {SHA}\n"
            f"session_id: {valid_sid_d}\n"
            "verdict: APPROVE\n"
            "rejected_prs: none\n"
            "summary: Verified storage persistence and forget fence invariants.\n"
        )

        # 1. Default parse_owner_approval() MUST fail-closed when expected_session_id is omitted/empty
        for missing_sid in (None, "", "   "):
            parsed, reason = ra.parse_owner_approval(
                valid_uuid_block,
                expected_owner="D",
                expected_sha=SHA,
                expected_session_id=missing_sid,
            )
            self.assertIsNone(parsed)
            self.assertIn("missing required dispatcher expected_session_id", reason)

        # 2. Forged non-UUID session_id MUST be rejected both with dispatcher binding and with explicit opt-out
        parsed_bad_expected, reason_bad_expected = ra.parse_owner_approval(
            forged_non_uuid_block,
            expected_owner="D",
            expected_sha=SHA,
            expected_session_id="forged-session-not-uuid",
        )
        self.assertIsNone(parsed_bad_expected)
        self.assertIn("must be UUID", reason_bad_expected)

        parsed_optout, reason_optout = ra.parse_owner_approval(
            forged_non_uuid_block,
            expected_owner="D",
            expected_sha=SHA,
            require_expected_session_id=False,
        )
        self.assertIsNone(parsed_optout)
        self.assertIn("must be UUID", reason_optout)

        # 3. verify_all_owner_approvals() MUST reject non-UUID session_id even if constructed directly
        forged_approvals = [
            ra.OwnerApproval("D", SHA, "forged-session-not-uuid", "APPROVE", (), "Verified storage invariants."),
            ra.OwnerApproval("A", SHA, valid_sid_a, "APPROVE", (), "Verified integration invariants."),
        ]
        res_forged = ra.verify_all_owner_approvals(["D"], "A", forged_approvals, expected_sha=SHA, forbidden_sessions=(WORKER_SID,))
        self.assertFalse(res_forged.approved)
        self.assertIn("not a valid UUID", res_forged.reason)

        # 4. verify_all_owner_approvals() MUST reject PR worker session reuse (including case-insensitive UUID match)
        worker_reuse = [
            ra.OwnerApproval("D", SHA, worker_sid.upper(), "APPROVE", (), "Verified storage invariants."),
            ra.OwnerApproval("A", SHA, valid_sid_a, "APPROVE", (), "Verified integration invariants."),
        ]
        res_worker = ra.verify_all_owner_approvals(
            ["D"], "A", worker_reuse, expected_sha=SHA, forbidden_sessions=[worker_sid]
        )
        self.assertFalse(res_worker.approved)
        self.assertIn("collides with PR worker session", res_worker.reason)
        self.assertEqual(res_worker.rejected_owners, ("D",))

        # 5. verify_all_owner_approvals() MUST reject cross-owner session reuse (including case-insensitive UUID match)
        cross_owner_reuse = [
            ra.OwnerApproval("D", SHA, valid_sid_d, "APPROVE", (), "Verified storage invariants."),
            ra.OwnerApproval("A", SHA, valid_sid_d.upper(), "APPROVE", (), "Verified integration invariants."),
        ]
        res_cross = ra.verify_all_owner_approvals(["D"], "A", cross_owner_reuse, expected_sha=SHA, forbidden_sessions=(WORKER_SID,))
        self.assertFalse(res_cross.approved)
        self.assertIn("reused approval session", res_cross.reason)
        self.assertEqual(res_cross.rejected_owners, ("A",))

    def test_owner_i_covers_release_approval_and_blocks_chief_only_approval(self) -> None:
        module_owners, chief = ra.resolve_impacted_owners(
            ["scripts/ci/release_approval.py"], ra.load_release_owners()
        )
        self.assertEqual(chief, "A")
        self.assertIn("I", module_owners)
        self.assertEqual(module_owners, ["B", "C", "D", "E", "F", "G", "H", "I"])

        all_approvals = [
            ra.OwnerApproval(
                owner,
                SHA,
                f"eeeeeeee-eeee-4eee-8eee-eeeeeeeeee{idx:02d}",
                "APPROVE",
                (),
                f"Verified release approval governance change for Owner {owner}.",
            )
            for idx, owner in enumerate(["A", "B", "C", "D", "E", "F", "G", "H", "I"], start=1)
        ]

        # Chief-only with empty module_owners must fail closed
        chief_only = ra.verify_all_owner_approvals([], "A", [all_approvals[0]], expected_sha=SHA, forbidden_sessions=(WORKER_SID,))
        self.assertFalse(chief_only.approved)

        # Missing Owner I must fail closed
        without_i = [a for a in all_approvals if a.owner != "I"]
        missing_i = ra.verify_all_owner_approvals(module_owners, chief, without_i, expected_sha=SHA, forbidden_sessions=(WORKER_SID,))
        self.assertFalse(missing_i.approved)
        self.assertEqual(missing_i.missing_owners, ("I",))

        # All required owners (A + B..I) pass
        ok = ra.verify_all_owner_approvals(
            module_owners, chief, all_approvals, expected_sha=SHA, forbidden_sessions=(WORKER_SID,)
        )
        self.assertTrue(ok.approved)

    def test_owner_i_covers_github_workflow_pr_issue_lifecycle(self) -> None:
        module_owners, chief = ra.resolve_impacted_owners(
            [".github/workflows/pr-issue-lifecycle.yml"], ra.load_release_owners()
        )
        self.assertEqual(chief, "A")
        self.assertEqual(module_owners, ["I"])

    def test_unmapped_path_fails_closed_in_resolve_impacted_owners(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            ra.resolve_impacted_owners(["README.md"], ra.load_release_owners())
        self.assertIn("Unmapped changed path", str(ctx.exception))


    def test_owner_routing_config_and_schema_changes_require_all_module_owners(self) -> None:
        cfg = ra.load_release_owners()
        expected_all = sorted(k.upper() for k in cfg["owners"] if k.upper() != str(cfg["chief_owner"]).upper())
        for gov_path in (
            "scripts/ci/config/release-owners.json",
            "scripts/ci/release_approval.py",
            "00-governance/schemas/aimba-release-approval.schema.json",
        ):
            with self.subTest(gov_path=gov_path):
                impacted, chief = ra.resolve_impacted_owners([gov_path], cfg)
                self.assertEqual(chief, "A")
                self.assertEqual(impacted, expected_all)


    def test_multi_record_same_owner_cannot_bypass_cross_owner_session_uniqueness(self) -> None:
        shared = "11111111-1111-4111-8111-111111111111"
        d_latest = "22222222-2222-4222-8222-222222222222"
        sha = "a" * 40
        approvals = [
            ra.OwnerApproval("D", sha, shared, "APPROVE", (), "Verified D initial."),
            ra.OwnerApproval("D", sha, d_latest, "APPROVE", (), "Verified D latest."),
            ra.OwnerApproval("A", sha, shared.upper(), "APPROVE", (), "Verified A."),
        ]
        decision = ra.verify_all_owner_approvals(["D"], "A", approvals, expected_sha=sha, forbidden_sessions=(WORKER_SID,))
        self.assertFalse(decision.approved)
        self.assertIn("reused approval session", decision.reason)

    def test_multi_record_owner_d_cannot_share_earlier_session_with_owner_i(self) -> None:
        shared = "33333333-3333-4333-8333-333333333333"
        d_latest = "44444444-4444-4444-8444-444444444444"
        a_sid = "55555555-5555-4555-8555-555555555555"
        sha = "b" * 40
        approvals = [
            ra.OwnerApproval("D", sha, shared, "APPROVE", (), "Verified D initial."),
            ra.OwnerApproval("D", sha, d_latest, "APPROVE", (), "Verified D latest."),
            ra.OwnerApproval("I", sha, shared, "APPROVE", (), "Verified I."),
            ra.OwnerApproval("A", sha, a_sid, "APPROVE", (), "Verified A."),
        ]
        decision = ra.verify_all_owner_approvals(["D", "I"], "A", approvals, expected_sha=sha, forbidden_sessions=(WORKER_SID,))
        self.assertFalse(decision.approved)
        self.assertIn("reused approval session", decision.reason)


    def test_verify_all_owner_approvals_fails_closed_when_forbidden_sessions_omitted_or_empty(self) -> None:
        approvals = [
            ra.OwnerApproval("D", SHA, "66666666-6666-4666-8666-666666666661", "APPROVE", (), "Verified storage invariants."),
            ra.OwnerApproval("A", SHA, "66666666-6666-4666-8666-666666666662", "APPROVE", (), "Verified integration invariants."),
        ]
        # 1. Omitting forbidden_sessions must fail closed
        omitted = ra.verify_all_owner_approvals(["D"], "A", approvals, expected_sha=SHA)
        self.assertFalse(omitted.approved)
        self.assertIn("Missing required forbidden_sessions", omitted.reason)

        # 2. Passing empty or whitespace-only forbidden_sessions without explicit opt-in must fail closed
        empty_res = ra.verify_all_owner_approvals(["D"], "A", approvals, expected_sha=SHA, forbidden_sessions=())
        self.assertFalse(empty_res.approved)
        self.assertIn("Empty forbidden_sessions", empty_res.reason)

        blank_res = ra.verify_all_owner_approvals(["D"], "A", approvals, expected_sha=SHA, forbidden_sessions=("  ", ""))
        self.assertFalse(blank_res.approved)
        self.assertIn("Invalid forbidden_sessions member", blank_res.reason)

        # 3. Explicit opt-in allow_empty_forbidden_sessions=True passes only when all other gates hold
        explicit_empty = ra.verify_all_owner_approvals(
            ["D"],
            "A",
            approvals,
            expected_sha=SHA,
            forbidden_sessions=(),
            allow_empty_forbidden_sessions=True,
        )
        self.assertTrue(explicit_empty.approved)


    def test_verify_all_owner_approvals_rejects_non_uuid_forbidden_sessions(self) -> None:
        approvals = [
            ra.OwnerApproval("A", SHA, "11111111-1111-4111-8111-111111111111", "APPROVE", (), "Verified release invariants."),
            ra.OwnerApproval("D", SHA, "22222222-2222-4222-8222-222222222222", "APPROVE", (), "Verified storage invariants."),
        ]
        for bad_set in (
            ("worker-session-unavailable",),
            (WORKER_SID, "not-a-uuid"),
            (WORKER_SID, ""),
            (WORKER_SID, "   "),
            ("",),
        ):
            res = ra.verify_all_owner_approvals(
                ["D"], "A", approvals, expected_sha=SHA, forbidden_sessions=bad_set
            )
            self.assertFalse(res.approved, f"must reject invalid forbidden_sessions={bad_set!r}")
            self.assertIn("Invalid forbidden_sessions member", res.reason)
            res_opt_in = ra.verify_all_owner_approvals(
                ["D"], "A", approvals, expected_sha=SHA, forbidden_sessions=bad_set, allow_empty_forbidden_sessions=True
            )
            self.assertFalse(res_opt_in.approved, f"must reject invalid forbidden_sessions even with opt-in: {bad_set!r}")
            self.assertIn("Invalid forbidden_sessions member", res_opt_in.reason)

        for non_str_set in (
            (WORKER_SID, None),
            (WORKER_SID, 123),
        ):
            res_ns = ra.verify_all_owner_approvals(
                ["D"], "A", approvals, expected_sha=SHA, forbidden_sessions=non_str_set  # type: ignore[arg-type]
            )
            self.assertFalse(res_ns.approved, f"must reject non-string forbidden_sessions={non_str_set!r}")
            self.assertIn("Invalid non-string forbidden_sessions member", res_ns.reason)

    def test_verify_all_owner_approvals_rejects_mixed_empty_and_non_string_forbidden_sessions(self) -> None:
        approvals = [
            ra.OwnerApproval("A", SHA, "11111111-1111-4111-8111-111111111111", "APPROVE", (), "Verified release invariants."),
            ra.OwnerApproval("D", SHA, "22222222-2222-4222-8222-222222222222", "APPROVE", (), "Verified storage invariants."),
        ]
        for mixed_empty in ((WORKER_SID, ""), (WORKER_SID, "   "), ("",)):
            res = ra.verify_all_owner_approvals(
                ["D"], "A", approvals, expected_sha=SHA, forbidden_sessions=mixed_empty
            )
            self.assertFalse(res.approved)
            self.assertIn("Invalid forbidden_sessions member", res.reason)
            res_opt = ra.verify_all_owner_approvals(
                ["D"], "A", approvals, expected_sha=SHA, forbidden_sessions=mixed_empty, allow_empty_forbidden_sessions=True
            )
            self.assertFalse(res_opt.approved)
            self.assertIn("Invalid forbidden_sessions member", res_opt.reason)

        for mixed_non_str in ((WORKER_SID, None), (WORKER_SID, 42)):
            res = ra.verify_all_owner_approvals(
                ["D"], "A", approvals, expected_sha=SHA, forbidden_sessions=mixed_non_str  # type: ignore[arg-type]
            )
            self.assertFalse(res.approved)
            self.assertIn("Invalid non-string forbidden_sessions member", res.reason)

if __name__ == "__main__":
    unittest.main()
