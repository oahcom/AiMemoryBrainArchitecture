"""Contract and boundary unit tests for scripts/ci/aimba_fingerprint_v1.py (stdlib-only)."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest
from collections.abc import Mapping
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ci import aimba_fingerprint_v1 as fpv1


class _ReadOnlyMapping(Mapping[str, Any]):
    """Minimal Mapping wrapper to verify Mapping (not only dict) support."""

    def __init__(self, data: dict[str, Any]) -> None:
        self._data = data

    def __getitem__(self, key: str) -> Any:
        return self._data[key]

    def __iter__(self):
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)


def _sample_snapshot() -> dict[str, Any]:
    return {
        "checks": [
            {"context": "ci/lint", "app_id": 20},
            {"context": "ci/build", "app_id": None},
            {"context": "ci/build", "app_id": 10},
        ],
        "contexts": ["ci/lint", "ci/build", "ci/lint"],
        "users": [{"id": "bob", "slug": "bob-slug"}, {"id": 5}, 1],
        "teams": [{"id": 200, "slug": "core"}, "ops"],
        "apps": [{"id": 42, "slug": "release-bot"}, 7],
        "bypass_actors": [
            {"actor_type": "User", "actor_id": "alice", "bypass_mode": "pull_request"},
            {"actor_type": "DeployKey", "actor_id": 77, "bypass_mode": "exempt"},
            {"actor_type": "OrganizationAdmin", "actor_id": 1, "bypass_mode": "always"},
        ],
        "rulesets": [
            {
                "ruleset_id": "rs-alpha",
                "name": "Alpha Ruleset",
                "enforcement": "active",
                "rules": [
                    {"type": "required_signatures"},
                    {
                        "type": "pull_request",
                        "parameters": {"dismiss_stale_reviews_on_push": True, "required_approving_review_count": 2},
                    },
                ],
                "bypass_actors": [
                    {"actor_type": "Team", "actor_id": 9, "bypass_mode": "always"},
                ],
            },
            {
                "ruleset_id": 10,
                "rules": [
                    {"type": "non_fast_forward", "parameters": {}},
                ],
            },
        ],
    }


def _make_local_evidence(**overrides: Any) -> dict[str, Any]:
    ev: dict[str, Any] = {
        "schema_version": fpv1.SCHEMA_VERSION_V1,
        "target_commit_sha": "0123456789abcdef" * 2 + "01234567",
        "verification_id": "V-LOCAL-001",
        "verification_layer": "LOCAL-FAST",
        "result": "LOCAL_PASS",
        "observed_at": "2026-12-24T10:00:00Z",
    }
    ev.update(overrides)
    ev["evidence_digest"] = fpv1.compute_evidence_digest(ev)
    return ev


def _make_live_evidence(**overrides: Any) -> dict[str, Any]:
    handle = fpv1.AuthHandle("raw-secret-token-xyz", "release-bot", 9001, "github_app_installation")
    fingerprint = fpv1.compute_protection_fingerprint(_sample_snapshot())
    ev: dict[str, Any] = {
        "schema_version": fpv1.SCHEMA_VERSION_V1,
        "target_commit_sha": "abcdef0123456789" * 2 + "abcdef01",
        "verification_id": "V-LIVE-001",
        "verification_layer": "LIVE-VERIFY",
        "result": "LIVE_PASS",
        "observed_at": "2026-12-24T10:00:00.123456Z",
        "protection_fingerprint": fingerprint,
        "protection_observed_at": "2026-12-24T09:59:59Z",
        "observed_protection_scope": {
            "classic_protection_url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/branches/release/2026-12-24/protection",
            "ruleset_ids": [10, 20],
            "target_ref": "refs/heads/release/2026-12-24",
        },
        "observed_executor_identity": handle.to_executor_identity(),
    }
    ev.update(overrides)
    ev["evidence_digest"] = fpv1.compute_evidence_digest(ev)
    return ev


class TestStrictJsonLoading(unittest.TestCase):
    def test_loads_valid_str_and_bytes_with_boundary_integers(self) -> None:
        raw = json.dumps(
            {
                "max": fpv1.MAX_SAFE_INTEGER,
                "min": fpv1.MIN_SAFE_INTEGER,
                "zero": 0,
                "flags": [True, False, None],
                "unicode": "日本語🚀",
            },
            ensure_ascii=False,
        )
        parsed_str = fpv1.loads_strict_json(raw)
        parsed_bytes = fpv1.loads_strict_json(raw.encode("utf-8"))
        self.assertEqual(parsed_str, parsed_bytes)
        self.assertEqual(parsed_str["max"], (2**53) - 1)
        self.assertEqual(parsed_str["min"], -((2**53) - 1))
        self.assertEqual(parsed_str["unicode"], "日本語🚀")

    def test_rejects_bom_invalid_utf8_and_non_str_bytes(self) -> None:
        with self.assertRaisesRegex(fpv1.IncompleteError, "BOM"):
            fpv1.loads_strict_json(b"\xef\xbb\xbf{}")
        with self.assertRaisesRegex(fpv1.IncompleteError, "BOM"):
            fpv1.loads_strict_json("\ufeff{}")
        with self.assertRaisesRegex(fpv1.IncompleteError, "Invalid UTF-8"):
            fpv1.loads_strict_json(b"\xff\xfe\xfd")
        for bad_type in (None, 42, {}, []):
            with self.assertRaisesRegex(fpv1.IncompleteError, "Expected str or bytes"):
                fpv1.loads_strict_json(bad_type)  # type: ignore[arg-type]

    def test_rejects_malformed_json_duplicate_keys_and_lone_surrogates(self) -> None:
        for bad_json in ("", "{", '{"a": 1,}', "undefined"):
            with self.assertRaisesRegex(fpv1.IncompleteError, "Invalid JSON"):
                fpv1.loads_strict_json(bad_json)
        with self.assertRaisesRegex(fpv1.IncompleteError, "Duplicate JSON key"):
            fpv1.loads_strict_json('{"k": 1, "k": 2}')
        with self.assertRaisesRegex(fpv1.IncompleteError, "Duplicate JSON key"):
            fpv1.loads_strict_json('{"nested": [{"x": true, "x": false}]}')
        with self.assertRaisesRegex(fpv1.IncompleteError, "Lone surrogate"):
            fpv1.loads_strict_json(r'{"\ud800": 1}')

    def test_rejects_negative_zero_floats_constants_and_unsafe_integers(self) -> None:
        for raw, pattern in (
            ('{"n": -0}', "Negative zero"),
            ('{"n": 0.0}', "Floating-point"),
            ('{"n": 1.25}', "Floating-point"),
            ('{"n": 1e3}', "Floating-point"),
            ('{"n": NaN}', "Non-finite"),
            ('{"n": Infinity}', "Non-finite"),
            ('{"n": -Infinity}', "Non-finite"),
            (f'{{"n": {fpv1.MAX_SAFE_INTEGER + 1}}}', "outside safe JCS range"),
            (f'{{"n": {fpv1.MIN_SAFE_INTEGER - 1}}}', "outside safe JCS range"),
        ):
            with self.subTest(raw=raw):
                with self.assertRaisesRegex(fpv1.IncompleteError, pattern):
                    fpv1.loads_strict_json(raw)


class TestJcsCanonicalizationAndHashing(unittest.TestCase):
    def test_utf16_be_key_sorting_and_compact_serialization(self) -> None:
        # U+10000 encodes to UTF-16BE surrogate pair D800 DC00, which sorts before E000 and FFFF.
        payload = {
            "\uffff": [1, True, False, None],
            "\ue000": (2, "ok"),
            "\U00010000": {"z": 1, "a": 2},
            "a": "中文",
        }
        canonical = fpv1.canonicalize_jcs(payload)
        expected = (
            '{"a":"中文","\U00010000":{"a":2,"z":1},"\ue000":[2,"ok"],"\uffff":[1,true,false,null]}'
        ).encode("utf-8")
        self.assertEqual(canonical, expected)
        self.assertEqual(
            fpv1.canonical_sha256_hex(payload),
            hashlib.sha256(expected).hexdigest(),
        )

    def test_canonical_sha256_hex_is_insertion_order_invariant_and_accepts_mapping(self) -> None:
        obj_a = {"b": {"y": 1, "x": 2}, "a": [1, 2, 3]}
        obj_b = _ReadOnlyMapping({"a": (1, 2, 3), "b": _ReadOnlyMapping({"x": 2, "y": 1})})
        self.assertEqual(fpv1.canonicalize_jcs(obj_a), fpv1.canonicalize_jcs(obj_b))
        self.assertEqual(fpv1.canonical_sha256_hex(obj_a), fpv1.canonical_sha256_hex(obj_b))

    def test_rejects_floats_unsafe_ints_lone_surrogates_non_str_keys_and_unsupported_types(self) -> None:
        for bad in (
            0.0,
            -0.0,
            3.14,
            float("nan"),
            float("inf"),
            fpv1.MAX_SAFE_INTEGER + 1,
            fpv1.MIN_SAFE_INTEGER - 1,
            {"\ud800": 1},
            {"ok": "\udfff"},
            {1: "non-string-key"},
            {1, 2},
            b"raw-bytes",
            object(),
        ):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(fpv1.IncompleteError):
                    fpv1.canonicalize_jcs(bad)


class TestResolveBypassActor(unittest.TestCase):
    def test_accepts_all_valid_actor_types_modes_and_id_types(self) -> None:
        cases = [
            {"actor_type": "Integration", "actor_id": 1, "bypass_mode": "always"},
            {"actor_type": "OrganizationAdmin", "actor_id": 2, "bypass_mode": "pull_request"},
            {"actor_type": "RepositoryRole", "actor_id": 5, "bypass_mode": "exempt"},
            {"actor_type": "Team", "actor_id": "team-core", "bypass_mode": "always"},
            {"actor_type": "DeployKey", "actor_id": 77, "bypass_mode": "always"},
            {"actor_type": "DeployKey", "actor_id": "key-77", "bypass_mode": "exempt"},
            {"actor_type": "User", "actor_id": "octocat", "bypass_mode": "pull_request"},
        ]
        for actor in cases:
            with self.subTest(actor=actor):
                resolved = fpv1.resolve_bypass_actor(actor)
                self.assertEqual(resolved, actor)

    def test_rejects_deploy_key_pull_request_and_invalid_fields(self) -> None:
        with self.assertRaisesRegex(fpv1.IncompleteError, "DeployKey"):
            fpv1.resolve_bypass_actor(
                {"actor_type": "DeployKey", "actor_id": 10, "bypass_mode": "pull_request"}
            )
        invalid_actors: list[Any] = [
            "not-a-mapping",
            {"actor_type": "User", "actor_id": 1},
            {"actor_type": "User", "actor_id": 1, "bypass_mode": "always", "extra": 1},
            {"actor_type": "UnknownType", "actor_id": 1, "bypass_mode": "always"},
            {"actor_type": 123, "actor_id": 1, "bypass_mode": "always"},
            {"actor_type": "User", "actor_id": 1, "bypass_mode": "never"},
            {"actor_type": "User", "actor_id": None, "bypass_mode": "always"},
            {"actor_type": "User", "actor_id": True, "bypass_mode": "always"},
            {"actor_type": "User", "actor_id": "", "bypass_mode": "always"},
            {"actor_type": "User", "actor_id": "bad\ud800", "bypass_mode": "always"},
            {"actor_type": "User", "actor_id": fpv1.MAX_SAFE_INTEGER + 1, "bypass_mode": "always"},
            {"actor_type": "User", "actor_id": [1], "bypass_mode": "always"},
        ]
        for actor in invalid_actors:
            with self.subTest(actor=actor):
                with self.assertRaises(fpv1.IncompleteError):
                    fpv1.resolve_bypass_actor(actor)


class TestProtectionSnapshotNormalizationAndFingerprint(unittest.TestCase):
    def test_empty_snapshot_and_deterministic_normalization(self) -> None:
        self.assertEqual(fpv1.normalize_protection_snapshot({}), {})
        self.assertEqual(
            fpv1.compute_protection_fingerprint({}),
            hashlib.sha256(b"{}").hexdigest(),
        )

        normalized = fpv1.normalize_protection_snapshot(_sample_snapshot())
        self.assertEqual(
            normalized["checks"],
            [
                {"context": "ci/build", "app_id": None},
                {"context": "ci/build", "app_id": 10},
                {"context": "ci/lint", "app_id": 20},
            ],
        )
        self.assertEqual(normalized["contexts"], ["ci/build", "ci/lint"])
        self.assertEqual(normalized["users"], [1, {"id": 5}, {"id": "bob", "slug": "bob-slug"}])
        self.assertEqual(normalized["teams"], [{"id": 200, "slug": "core"}, "ops"])
        self.assertEqual(normalized["apps"], [7, {"id": 42, "slug": "release-bot"}])
        self.assertEqual(
            [a["actor_type"] for a in normalized["bypass_actors"]],
            ["DeployKey", "OrganizationAdmin", "User"],
        )
        self.assertEqual([r["ruleset_id"] for r in normalized["rulesets"]], [10, "rs-alpha"])
        # Optional fields stay omitted when absent on ruleset / rule.
        self.assertNotIn("name", normalized["rulesets"][0])
        self.assertNotIn("enforcement", normalized["rulesets"][0])
        self.assertNotIn("bypass_actors", normalized["rulesets"][0])
        self.assertEqual(
            [rule["type"] for rule in normalized["rulesets"][1]["rules"]],
            ["pull_request", "required_signatures"],
        )
        self.assertNotIn("parameters", normalized["rulesets"][1]["rules"][1])

    def test_fingerprint_is_permutation_invariant_and_mutation_sensitive(self) -> None:
        snap_a = _sample_snapshot()
        snap_b = {
            "rulesets": list(reversed(copy.deepcopy(snap_a["rulesets"]))),
            "bypass_actors": list(reversed(copy.deepcopy(snap_a["bypass_actors"]))),
            "apps": list(reversed(copy.deepcopy(snap_a["apps"]))),
            "teams": list(reversed(copy.deepcopy(snap_a["teams"]))),
            "users": list(reversed(copy.deepcopy(snap_a["users"]))),
            "contexts": ["ci/build", "ci/lint"],
            "checks": [
                {"context": "ci/build", "app_id": 10},
                {"context": "ci/lint", "app_id": 20},
                {"context": "ci/build"},  # omitted app_id normalizes to None
            ],
        }
        snap_b["rulesets"][1]["rules"] = list(reversed(snap_b["rulesets"][1]["rules"]))
        snap_b["rulesets"][1]["rules"][0]["parameters"] = {
            "required_approving_review_count": 2,
            "dismiss_stale_reviews_on_push": True,
        }

        fp_a = fpv1.compute_protection_fingerprint(snap_a)
        fp_b = fpv1.compute_protection_fingerprint(snap_b)
        self.assertRegex(fp_a, fpv1.SHA256_HEX_RE)
        self.assertEqual(fp_a, fp_b)

        snap_mutated = copy.deepcopy(snap_a)
        snap_mutated["checks"][0]["app_id"] = 21
        self.assertNotEqual(fp_a, fpv1.compute_protection_fingerprint(snap_mutated))

    def test_rejects_snapshot_schema_and_array_type_violations(self) -> None:
        with self.assertRaises(fpv1.IncompleteError):
            fpv1.normalize_protection_snapshot("not-an-object")  # type: ignore[arg-type]
        with self.assertRaisesRegex(fpv1.IncompleteError, "Unexpected fields"):
            fpv1.normalize_protection_snapshot({"unknown_field": []})

        for key in ("checks", "contexts", "users", "teams", "apps", "bypass_actors", "rulesets"):
            with self.subTest(key=key):
                with self.assertRaisesRegex(fpv1.IncompleteError, "must be an array"):
                    fpv1.normalize_protection_snapshot({key: {}})

    def test_rejects_invalid_checks_and_contexts(self) -> None:
        invalid_checks = [
            [{"context": "ci/build", "app_id": 1}, {"context": "ci/build", "app_id": 1}],
            [{"context": "ci/build"}, {"context": "ci/build", "app_id": None}],
            [{"context": ""}],
            [{"app_id": 1}],
            [{"context": "ci/build", "extra": True}],
            [{"context": "ci/build", "app_id": True}],
            [{"context": "ci/build", "app_id": "1"}],
            [{"context": "ci/build", "app_id": fpv1.MAX_SAFE_INTEGER + 1}],
        ]
        for checks in invalid_checks:
            with self.subTest(checks=checks):
                with self.assertRaises(fpv1.IncompleteError):
                    fpv1.normalize_protection_snapshot({"checks": checks})

        for bad_contexts in ([""], [123], ["ok", "bad\ud800"]):
            with self.subTest(contexts=bad_contexts):
                with self.assertRaises(fpv1.IncompleteError):
                    fpv1.normalize_protection_snapshot({"contexts": bad_contexts})

    def test_rejects_invalid_or_duplicate_id_entities(self) -> None:
        invalid_entries: list[Any] = [
            [{"id": 10}, 10],
            ["dup", {"id": "dup"}],
            [{"id": True}],
            [False],
            [{"id": ""}],
            [""],
            [{"id": fpv1.MAX_SAFE_INTEGER + 1}],
            [fpv1.MIN_SAFE_INTEGER - 1],
            [{"id": 1, "slug": ""}],
            [{"id": 1, "slug": 123}],
            [{"id": 1, "extra": "x"}],
            [{"slug": "missing-id"}],
            [None],
            [1.5],
        ]
        for field in ("users", "teams", "apps"):
            for items in invalid_entries:
                with self.subTest(field=field, items=items):
                    with self.assertRaises(fpv1.IncompleteError):
                        fpv1.normalize_protection_snapshot({field: items})

    def test_rejects_duplicate_and_conflicting_bypass_actors(self) -> None:
        with self.assertRaisesRegex(fpv1.IncompleteError, "Conflicting bypass_mode"):
            fpv1.normalize_protection_snapshot(
                {
                    "bypass_actors": [
                        {"actor_type": "Team", "actor_id": 1, "bypass_mode": "always"},
                        {"actor_type": "Team", "actor_id": 1, "bypass_mode": "exempt"},
                    ]
                }
            )
        with self.assertRaisesRegex(fpv1.IncompleteError, "Duplicate bypass_actor"):
            fpv1.normalize_protection_snapshot(
                {
                    "bypass_actors": [
                        {"actor_type": "User", "actor_id": "u1", "bypass_mode": "always"},
                        {"actor_type": "User", "actor_id": "u1", "bypass_mode": "always"},
                    ]
                }
            )

    def test_rejects_invalid_rulesets_and_duplicate_rules(self) -> None:
        invalid_rulesets: list[Any] = [
            [{"ruleset_id": 1, "rules": []}, {"ruleset_id": 1, "rules": []}],
            [{"ruleset_id": True, "rules": []}],
            [{"ruleset_id": "", "rules": []}],
            [{"ruleset_id": fpv1.MAX_SAFE_INTEGER + 1, "rules": []}],
            [{"ruleset_id": 1}],
            [{"ruleset_id": 1, "rules": [], "extra": 1}],
            [{"ruleset_id": 1, "rules": {}}],
            [{"ruleset_id": 1, "name": "", "rules": []}],
            [{"ruleset_id": 1, "enforcement": "", "rules": []}],
            [{"ruleset_id": 1, "rules": [{"type": "pull_request", "parameters": []}]}],
            [{"ruleset_id": 1, "rules": [{"type": "", "parameters": {}}]}],
            [{"ruleset_id": 1, "rules": [{"type": "pull_request", "extra": 1}]}],
            # Duplicate rule detected across reordered parameters and omitted-vs-empty parameters.
            [
                {
                    "ruleset_id": 1,
                    "rules": [
                        {"type": "pull_request", "parameters": {"a": 1, "b": 2}},
                        {"type": "pull_request", "parameters": {"b": 2, "a": 1}},
                    ],
                }
            ],
            [
                {
                    "ruleset_id": 1,
                    "rules": [
                        {"type": "required_signatures"},
                        {"type": "required_signatures", "parameters": {}},
                    ],
                }
            ],
        ]
        for rulesets in invalid_rulesets:
            with self.subTest(rulesets=rulesets):
                with self.assertRaises(fpv1.IncompleteError):
                    fpv1.normalize_protection_snapshot({"rulesets": rulesets})


class TestEvidenceDigestAndValidation(unittest.TestCase):
    def test_compute_evidence_digest_ignores_existing_digest_and_rejects_non_mapping(self) -> None:
        ev = _make_local_evidence()
        digest_with = fpv1.compute_evidence_digest(ev)
        ev_without = {k: v for k, v in ev.items() if k != "evidence_digest"}
        digest_without = fpv1.compute_evidence_digest(ev_without)
        self.assertEqual(digest_with, digest_without)
        self.assertEqual(digest_with, ev["evidence_digest"])
        with self.assertRaisesRegex(fpv1.IncompleteError, "JSON object"):
            fpv1.compute_evidence_digest(["not", "a", "mapping"])  # type: ignore[arg-type]

    def test_validates_local_and_live_evidence_across_dict_str_bytes_and_enums(self) -> None:
        for result in sorted(fpv1.VALID_RESULTS):
            local_ev = _make_local_evidence(result=result)
            self.assertEqual(fpv1.validate_evidence_v1(local_ev), local_ev)
            self.assertEqual(fpv1.validate_evidence_v1(json.dumps(local_ev)), local_ev)
            self.assertEqual(
                fpv1.validate_evidence_v1(json.dumps(local_ev).encode("utf-8")),
                local_ev,
            )

        for cred_source in sorted(fpv1.VALID_CREDENTIAL_SOURCES):
            handle = fpv1.AuthHandle("tok", "actor", 42, cred_source)
            live_ev = _make_live_evidence(
                observed_executor_identity=handle.to_executor_identity(),
                observed_protection_scope={
                    "classic_protection_url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection",
                    "ruleset_ids": [],
                    "target_ref": "refs/heads/main",
                },
            )
            validated = fpv1.validate_evidence_v1(json.dumps(live_ev).encode("utf-8"))
            self.assertEqual(validated, live_ev)
            # Returns a copy rather than mutating caller input.
            self.assertIsNot(fpv1.validate_evidence_v1(live_ev), live_ev)

    def test_rejects_top_level_type_and_layer_violations(self) -> None:
        for bad_input in (123, None, [], "[]", '"scalar"'):
            with self.subTest(bad_input=bad_input):
                with self.assertRaises(fpv1.IncompleteError):
                    fpv1.validate_evidence_v1(bad_input)  # type: ignore[arg-type]

        ev_no_layer = _make_local_evidence()
        del ev_no_layer["verification_layer"]
        with self.assertRaisesRegex(fpv1.IncompleteError, "verification_layer"):
            fpv1.validate_evidence_v1(ev_no_layer)

        ev_bad_layer = _make_local_evidence(verification_layer="UNKNOWN-LAYER")
        with self.assertRaisesRegex(fpv1.IncompleteError, "Unknown verification_layer"):
            fpv1.validate_evidence_v1(ev_bad_layer)

        # Non-LIVE layer must not carry any LIVE extra field.
        live_template = _make_live_evidence()
        for live_field in sorted(fpv1.LIVE_EXTRA_FIELDS):
            with self.subTest(live_field=live_field):
                ev = _make_local_evidence(**{live_field: live_template[live_field]})
                with self.assertRaisesRegex(fpv1.IncompleteError, "must not contain LIVE fields"):
                    fpv1.validate_evidence_v1(ev)

        # LIVE layer must include every required LIVE field.
        for live_field in sorted(fpv1.LIVE_EXTRA_FIELDS):
            with self.subTest(missing_live_field=live_field):
                ev = _make_live_evidence()
                del ev[live_field]
                ev["evidence_digest"] = fpv1.compute_evidence_digest(ev)
                with self.assertRaisesRegex(fpv1.IncompleteError, "Missing required fields"):
                    fpv1.validate_evidence_v1(ev)

        ev_extra = _make_local_evidence(unexpected="nope")
        with self.assertRaisesRegex(fpv1.IncompleteError, "Unexpected fields"):
            fpv1.validate_evidence_v1(ev_extra)

    def test_rejects_invalid_base_field_formats_and_digest_mismatch(self) -> None:
        bad_cases = [
            {"schema_version": "AIMBA-EV-V2"},
            {"target_commit_sha": "A" * 40},
            {"target_commit_sha": "a" * 39},
            {"target_commit_sha": "g" * 40},
            {"verification_id": ""},
            {"result": "UNKNOWN_PASS"},
            {"observed_at": "2026-12-24T10:00:00+00:00"},
            {"observed_at": "2026-12-24 10:00:00Z"},
            {"observed_at": "not-a-timestamp"},
        ]
        for override in bad_cases:
            with self.subTest(override=override):
                ev = _make_local_evidence(**override)
                with self.assertRaises(fpv1.IncompleteError):
                    fpv1.validate_evidence_v1(ev)

        ev_bad_digest_fmt = _make_local_evidence()
        ev_bad_digest_fmt["evidence_digest"] = "Z" * 64
        with self.assertRaisesRegex(fpv1.IncompleteError, "evidence_digest format"):
            fpv1.validate_evidence_v1(ev_bad_digest_fmt)

        ev_tampered = _make_local_evidence()
        ev_tampered["verification_id"] = "V-TAMPERED"
        with self.assertRaisesRegex(fpv1.IncompleteError, "evidence_digest mismatch"):
            fpv1.validate_evidence_v1(ev_tampered)

    def test_rejects_invalid_live_scope_and_executor_identity(self) -> None:
        bad_live_mutations = [
            lambda e: e.__setitem__("protection_fingerprint", "A" * 64),
            lambda e: e.__setitem__("protection_observed_at", "2026-12-24T10:00:00+09:00"),
            lambda e: e["observed_protection_scope"].__setitem__("extra", "x"),
            lambda e: e["observed_protection_scope"].pop("target_ref"),
            lambda e: e["observed_protection_scope"].__setitem__("classic_protection_url", ""),
            lambda e: e["observed_protection_scope"].__setitem__("target_ref", ""),
            lambda e: e["observed_protection_scope"].__setitem__("ruleset_ids", "not-a-list"),
            lambda e: e["observed_protection_scope"].__setitem__("ruleset_ids", [10, 10]),
            lambda e: e["observed_protection_scope"].__setitem__("ruleset_ids", [True]),
            lambda e: e["observed_protection_scope"].__setitem__("ruleset_ids", ["10"]),
            lambda e: e["observed_protection_scope"].__setitem__("ruleset_ids", [fpv1.MAX_SAFE_INTEGER + 1]),
            lambda e: e["observed_executor_identity"].__setitem__("extra", "x"),
            lambda e: e["observed_executor_identity"].pop("actor_login"),
            lambda e: e["observed_executor_identity"].__setitem__("actor_login", ""),
            lambda e: e["observed_executor_identity"].__setitem__("actor_id", True),
            lambda e: e["observed_executor_identity"].__setitem__("actor_id", "9001"),
            lambda e: e["observed_executor_identity"].__setitem__("actor_id", fpv1.MAX_SAFE_INTEGER + 1),
            lambda e: e["observed_executor_identity"].__setitem__("credential_source", "ssh_key"),
            lambda e: e["observed_executor_identity"].__setitem__("credential_instance_id", ""),
        ]
        for idx, mutate in enumerate(bad_live_mutations):
            with self.subTest(case=idx):
                ev = _make_live_evidence()
                mutate(ev)
                try:
                    ev["evidence_digest"] = fpv1.compute_evidence_digest(ev)
                except fpv1.IncompleteError:
                    pass
                with self.assertRaises(fpv1.IncompleteError):
                    fpv1.validate_evidence_v1(ev)

    def test_raw_json_duplicate_key_and_bom_rejected_during_validation(self) -> None:
        ev = _make_local_evidence()
        raw = json.dumps(ev)
        with self.assertRaisesRegex(fpv1.IncompleteError, "BOM"):
            fpv1.validate_evidence_v1("\ufeff" + raw)
        dup_raw = raw.replace('"result": "LOCAL_PASS"', '"result": "LOCAL_PASS", "result": "INCOMPLETE"')
        with self.assertRaisesRegex(fpv1.IncompleteError, "Duplicate JSON key"):
            fpv1.validate_evidence_v1(dup_raw)


class TestAuthHandleAndIdentityBinding(unittest.TestCase):
    def test_auth_handle_properties_redaction_and_same_instance_verification(self) -> None:
        secret = "ghp_super_secret_do_not_leak_123456"
        h1 = fpv1.AuthHandle(secret, "oah-bot", 12345)
        h2 = fpv1.AuthHandle(secret, "oah-bot", 12345)

        self.assertEqual(h1.credential_source, "pat")
        self.assertTrue(h1.credential_instance_id.startswith("cred-"))
        self.assertEqual(len(h1.credential_instance_id), len("cred-") + 32)
        self.assertNotEqual(h1.credential_instance_id, h2.credential_instance_id)

        identity = h1.to_executor_identity()
        self.assertEqual(set(identity.keys()), fpv1.OBSERVED_EXECUTOR_IDENTITY_FIELDS)
        self.assertEqual(identity["actor_login"], "oah-bot")
        self.assertEqual(identity["actor_id"], 12345)
        self.assertEqual(identity["credential_source"], "pat")
        self.assertEqual(identity["credential_instance_id"], h1.credential_instance_id)

        self.assertNotIn(secret, repr(h1))
        self.assertNotIn(secret, json.dumps(identity))
        self.assertNotIn(hashlib.sha256(secret.encode("utf-8")).hexdigest(), json.dumps(identity))

        with self.assertRaises(AttributeError):
            h1.arbitrary_attr = "disallowed"  # type: ignore[attr-defined]

        self.assertEqual(fpv1.verify_same_auth_handle(h1, h1), h1.credential_instance_id)
        with self.assertRaisesRegex(fpv1.IncompleteError, "same AuthHandle instance"):
            fpv1.verify_same_auth_handle(h1, h2)

    def test_auth_handle_and_verify_reject_invalid_inputs(self) -> None:
        invalid_args = [
            ("", "bot", 1, "pat"),
            (None, "bot", 1, "pat"),
            ("tok", "", 1, "pat"),
            ("tok", "bad\ud800", 1, "pat"),
            ("tok", "bot", True, "pat"),
            ("tok", "bot", "1", "pat"),
            ("tok", "bot", fpv1.MAX_SAFE_INTEGER + 1, "pat"),
            ("tok", "bot", 1, "unknown_source"),
        ]
        for args in invalid_args:
            with self.subTest(args=args):
                with self.assertRaises(fpv1.IncompleteError):
                    fpv1.AuthHandle(*args)  # type: ignore[arg-type]

        handle = fpv1.AuthHandle("tok", "bot", 1, "oauth_token")
        for pair in ((handle, None), (None, handle), ("not-handle", handle)):
            with self.subTest(pair=pair):
                with self.assertRaisesRegex(fpv1.IncompleteError, "AuthHandle instances"):
                    fpv1.verify_same_auth_handle(*pair)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
