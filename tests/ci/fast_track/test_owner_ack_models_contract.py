"""Contract and boundary tests for scripts/ci/fast_track/owner_ack_models.py (stdlib-only)."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ci.fast_track import owner_ack_models as oam


class TestSessionIdentityRatchetContext(unittest.TestCase):
    def test_producer_and_forbidden_session_ids(self) -> None:
        empty = oam.SessionIdentityRatchetContext(
            worker_session_id="   ",
            author_session_id=None,
            committer_session_id="",
        )
        self.assertFalse(empty.has_producer_session_ids())
        self.assertEqual(empty.forbidden_session_ids(), set())

        ctx = oam.SessionIdentityRatchetContext(
            worker_session_id=" Sess-W1 ",
            author_session_id="SESS-A1",
            committer_session_id="sess-c1",
            retired_session_ids=frozenset({" SESS-RET ", "", "   "}),
        )
        self.assertTrue(ctx.has_producer_session_ids())
        self.assertEqual(
            ctx.forbidden_session_ids(),
            {"sess-w1", "sess-a1", "sess-c1", "sess-ret"},
        )

    def test_multi_owner_and_shared_or_producer_logins(self) -> None:
        ctx = oam.SessionIdentityRatchetContext(
            worker_login=" WorkerBot ",
            committer_login="CommitBot",
            trusted_logins_by_owner={
                "SEC": frozenset({"shared-user", "sec-only"}),
                "gov": frozenset({"SHARED-USER", "gov-only"}),
                "  ": frozenset({"ignored-user"}),
            },
        )
        self.assertEqual(ctx.multi_owner_trusted_logins(), {"shared-user"})
        self.assertEqual(
            ctx.shared_or_producer_logins("PrAuthor"),
            {"prauthor", "workerbot", "commitbot", "shared-user"},
        )

    def test_is_role_allowed_enforces_forbidden_roles_and_owner_override(self) -> None:
        ctx = oam.SessionIdentityRatchetContext(
            allowed_roles_by_owner={
                "SEC": frozenset({"reviewer", "worker", "author", "committer"}),
            },
            default_allowed_roles=frozenset({"owner", "worker"}),
        )
        # Hard-blocked producer roles must always be denied even if configured.
        for forbidden in ("worker", "WORKER", "author", "committer", ""):
            self.assertFalse(ctx.is_role_allowed("SEC", forbidden))
            self.assertFalse(ctx.is_role_allowed("OTHER", forbidden))

        # Owner-specific entry overrides default_allowed_roles.
        self.assertTrue(ctx.is_role_allowed("SEC", " Reviewer "))
        self.assertFalse(ctx.is_role_allowed("SEC", "owner"))

        # Unlisted owner falls back to default_allowed_roles.
        self.assertTrue(ctx.is_role_allowed("OTHER", "OWNER"))
        self.assertFalse(ctx.is_role_allowed("OTHER", "reviewer"))

    def test_login_trust_and_shared_session_binding(self) -> None:
        ctx = oam.SessionIdentityRatchetContext(
            trusted_logins_by_owner={"ARCH": frozenset({"Alice-GH", "  "})},
            trusted_session_ids_by_owner={"ARCH": frozenset({"SID-999"})},
        )
        self.assertTrue(ctx.is_login_trusted_for_owner("arch", " alice-gh "))
        self.assertFalse(ctx.is_login_trusted_for_owner("arch", "bob"))
        self.assertFalse(ctx.is_login_trusted_for_owner("", "alice-gh"))
        self.assertFalse(ctx.is_login_trusted_for_owner("UNKNOWN", "alice-gh"))

        self.assertTrue(ctx.is_shared_session_bound_to_owner(" arch ", "sid-999"))
        self.assertFalse(ctx.is_shared_session_bound_to_owner("arch", "sid-000"))
        self.assertFalse(ctx.is_shared_session_bound_to_owner("arch", "  "))


class TestRenderStatusMarkdown(unittest.TestCase):
    def test_renders_defaults_and_optional_fields(self) -> None:
        minimal = oam.render_status_markdown({})
        self.assertTrue(minimal.startswith(oam.IDEMPOTENT_COMMENT_MARKER + "\n"))
        self.assertIn(f"- `FAST_TRACK_STATUS: {oam.STATUS_FALLBACK}`", minimal)
        self.assertIn("- `MISSING_OWNERS: NONE`", minimal)
        self.assertIn("- `REQUIRED_OWNERS: NONE`", minimal)
        self.assertIn("- `APPROVED_OWNERS: NONE`", minimal)
        self.assertNotIn("SEMANTIC_PATCH_HASH", minimal)
        self.assertNotIn("DIAGNOSTICS", minimal)

        rich = oam.render_status_markdown(
            {
                "fast_track_status": oam.STATUS_ELIGIBLE,
                "missing_owners": [],
                "bound_head_sha": "a" * 40,
                "required_owners": ["ARCH", "SEC"],
                "approved_owners": ["ARCH", "SEC"],
                "semantic_patch_hash": "b" * 64,
                "failures": ["warn_1", "warn_2"],
            }
        )
        self.assertIn(f"- `FAST_TRACK_STATUS: {oam.STATUS_ELIGIBLE}`", rich)
        self.assertIn(f"- `BOUND_HEAD_SHA: {'a' * 40}`", rich)
        self.assertIn(f"- `SEMANTIC_PATCH_HASH: {'b' * 64}`", rich)
        self.assertIn("- `DIAGNOSTICS: warn_1, warn_2`", rich)


class TestSessionRatchetYamlParser(unittest.TestCase):
    def test_stdlib_fallback_parses_documented_subset(self) -> None:
        sample = (
            "# Header comment\r\n"
            "worker_session_id: \"sess-1\"  # inline comment\r\n"
            "author_session_id: ~\r\n"
            "retired_session_ids: [old-1, 'old-2']\r\n"
            "empty_list: []\r\n"
            "trusted_logins_by_owner:\r\n"
            "  arch: [alice, bob]\r\n"
            "  sec: carol\r\n"
        )
        with mock.patch.object(oam, "_yaml", None):
            parsed = oam._parse_session_ratchet_yaml(sample)
        self.assertEqual(parsed["worker_session_id"], "sess-1")
        self.assertIsNone(parsed["author_session_id"])
        self.assertEqual(parsed["retired_session_ids"], ["old-1", "old-2"])
        self.assertEqual(parsed["empty_list"], [])
        self.assertEqual(
            parsed["trusted_logins_by_owner"],
            {"arch": ["alice", "bob"], "sec": "carol"},
        )

    def test_stdlib_fallback_fails_closed_on_unsupported_syntax(self) -> None:
        with mock.patch.object(oam, "_yaml", None):
            with self.assertRaisesRegex(oam.GitHubContextError, "unsupported_session_ratchet_yaml_line"):
                oam._parse_session_ratchet_yaml("not a key value line\n")
            with self.assertRaisesRegex(oam.GitHubContextError, "unsupported_session_ratchet_yaml_line"):
                oam._parse_session_ratchet_yaml("  orphan_nested: value\n")

    def test_pyyaml_path_fails_closed_on_non_mapping_and_parser_error(self) -> None:
        fake_yaml_list = mock.Mock()
        fake_yaml_list.safe_load.return_value = ["not", "a", "mapping"]
        with mock.patch.object(oam, "_yaml", fake_yaml_list):
            with self.assertRaisesRegex(oam.GitHubContextError, "session_ratchet_yaml_not_a_mapping"):
                oam._parse_session_ratchet_yaml("- a\n")

        fake_yaml_err = mock.Mock()
        fake_yaml_err.safe_load.side_effect = ValueError("bad yaml")
        with mock.patch.object(oam, "_yaml", fake_yaml_err):
            with self.assertRaisesRegex(oam.GitHubContextError, "unparsable_session_ratchet_yaml:ValueError"):
                oam._parse_session_ratchet_yaml(":::")


class TestNormalizationAndEvidencePath(unittest.TestCase):
    def test_ratchet_context_dict_normalizes_and_validates(self) -> None:
        raw = {
            "worker_session_id": " w-1 ",
            "author_session_id": "  ",
            "committer_session_id": 123,
            "worker_login": "bot-w",
            "committer_login": "bot-c",
            "retired_session_ids": "r-1",
            "allowed_roles_by_owner": {"SEC": "reviewer", "ARCH": ["owner"]},
            "trusted_logins_by_owner": {"sec": "Alice", "arch": ["Bob", "  "]},
            "trusted_session_ids_by_owner": None,
        }
        normalized = oam._ratchet_context_dict(raw)
        self.assertEqual(normalized["worker_session_id"], "w-1")
        self.assertIsNone(normalized["author_session_id"])
        self.assertIsNone(normalized["committer_session_id"])
        self.assertEqual(normalized["retired_session_ids"], ["r-1"])
        self.assertEqual(normalized["allowed_roles_by_owner"], {"SEC": ["reviewer"], "ARCH": ["owner"]})
        self.assertEqual(normalized["trusted_logins_by_owner"], {"SEC": ["Alice"], "ARCH": ["Bob"]})
        self.assertEqual(normalized["trusted_session_ids_by_owner"], {})

        with self.assertRaisesRegex(oam.GitHubContextError, "allowed_roles_by_owner_not_a_mapping"):
            oam._ratchet_context_dict({"allowed_roles_by_owner": ["bad"]})
        with self.assertRaisesRegex(oam.GitHubContextError, "allowed_roles_by_owner_entry_not_a_list"):
            oam._ratchet_context_dict({"allowed_roles_by_owner": {"SEC": 42}})
        with self.assertRaisesRegex(oam.GitHubContextError, "retired_session_ids_not_a_list"):
            oam._ratchet_context_dict({"retired_session_ids": 99})
        with self.assertRaisesRegex(oam.GitHubContextError, "trusted_logins_by_owner_not_a_mapping"):
            oam._normalize_owner_str_map(["bad"], "trusted_logins_by_owner")
        with self.assertRaisesRegex(oam.GitHubContextError, "trusted_logins_by_owner_entry_not_a_list"):
            oam._normalize_owner_str_map({"SEC": 123}, "trusted_logins_by_owner")

    def test_is_aid_session_evidence_path_boundaries(self) -> None:
        valid_paths = (
            "14-ai-development/work-items/AID-2028-001/session-evidence.md",
            "AID-2028-001/session-evidence.md",
            "docs/work-items/AID-1/sub/session-evidence.md",
        )
        for path in valid_paths:
            with self.subTest(valid=path):
                self.assertTrue(oam._is_aid_session_evidence_path(path))

        invalid_paths = (
            "session-evidence.md",
            "14-ai-development/work-items/NON-AID/session-evidence.md",
            "14-ai-development/work-items/AID-2028-001/other.md",
            "14-ai-development/../AID-2028-001/session-evidence.md",
            "14-ai-development/./AID-2028-001/session-evidence.md",
            "/AID-2028-001/session-evidence.md",
            "14-ai-development//AID-2028-001/session-evidence.md",
        )
        for path in invalid_paths:
            with self.subTest(invalid=path):
                self.assertFalse(oam._is_aid_session_evidence_path(path))


if __name__ == "__main__":
    unittest.main()
