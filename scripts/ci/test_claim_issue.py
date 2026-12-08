#!/usr/bin/env python3
"""Unit tests for scripts/ci/claim_issue.py (#2696)."""

from __future__ import annotations

import os

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import claim_issue  # noqa: E402
import pure_arch_policy as pap  # noqa: E402


class FakeClaimClient:
    def __init__(
        self,
        *,
        state: str = "open",
        comments: list[dict] | None = None,
        inject_race_comment: dict | None = None,
        baseline_text: str | None = "# Baseline Digest\nsha=abc123\n",
        labels: list[dict] | None = None,
    ) -> None:
        self.state = state
        self.labels = list(labels or [])
        self.comments: list[dict] = list(comments or [])
        self.inject_race_comment = inject_race_comment
        self.baseline_text = baseline_text
        self.deleted: list[int] = []
        self.labels_added: list[str] = []
        self.labels_removed: list[str] = []
        self._next_id = 500

    def get_issue(self, repo: str, issue_number: int) -> dict:
        del repo
        return {"number": issue_number, "state": self.state, "labels": list(self.labels)}

    def list_comments(self, repo: str, issue_number: int) -> list[dict]:
        del repo, issue_number
        return [dict(c) for c in self.comments]

    def create_comment(self, repo: str, issue_number: int, body: str) -> int:
        del repo, issue_number
        if self.inject_race_comment is not None:
            self.comments.append(dict(self.inject_race_comment))
            self.inject_race_comment = None
        self._next_id += 1
        cid = self._next_id
        self.comments.append({"id": cid, "body": body})
        return cid

    def delete_comment(self, repo: str, comment_id: int) -> None:
        del repo
        self.deleted.append(comment_id)
        self.comments = [c for c in self.comments if c.get("id") != comment_id]

    def add_labels(self, repo: str, issue_number: int, labels: list[str]) -> None:
        del repo, issue_number
        self.labels_added.extend(labels)

    def remove_label(self, repo: str, issue_number: int, label: str) -> None:
        del repo, issue_number
        self.labels_removed.append(label)

    def fetch_baseline_digest(self, repo: str) -> str:
        del repo
        if self.baseline_text is None:
            raise claim_issue.ClaimError("network offline")
        return self.baseline_text


class ClaimIssueTestCase(unittest.TestCase):
    def test_clean_claim_and_fail_open_baseline_sync(self) -> None:
        client = FakeClaimClient()
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "baseline_digest.md"
            result = claim_issue.claim_issue(
                client,
                "oahcom/AiMemoryBrainArchitecture",
                2696,
                "opencode-sess-1",
                sync_baseline_path=dest,
            )
            self.assertEqual(result.action, "CLAIMED")
            self.assertTrue(result.baseline_synced)
            self.assertIn("sha=abc123", dest.read_text(encoding="utf-8"))
            self.assertIn("in-progress", client.labels_added)

    def test_rust_impl_out_of_scope_issue_cannot_be_claimed_even_with_force(self) -> None:
        for label in (
            *pap.ABSOLUTE_BLOCKING_LABELS,
            *(item.upper() for item in pap.ABSOLUTE_BLOCKING_LABELS),
            "  do-not-merge  ",
            "\trust-impl-out-of-scope\n",
        ):
            with self.subTest(label=label):
                client = FakeClaimClient(labels=[{"name": label}])
                with self.assertRaisesRegex(claim_issue.ClaimError, "blocked by policy label") as ctx:
                    claim_issue.claim_issue(
                        client, "oahcom/AiMemoryBrainArchitecture", 2857,
                        "agent", force=True,
                    )
                self.assertIn(label.strip().casefold(), str(ctx.exception))
                self.assertEqual(client.comments, [])
                self.assertEqual(client.labels_added, [])

    def test_claim_fails_closed_on_missing_or_malformed_issue_labels(self) -> None:
        class MalformedClient(FakeClaimClient):
            def get_issue(self, repo: str, issue_number: int) -> dict:
                return {"number": issue_number, "state": "open"}

        with self.assertRaisesRegex(claim_issue.ClaimError, "missing or malformed labels"):
            claim_issue.claim_issue(
                MalformedClient(), "oahcom/AiMemoryBrainArchitecture", 2857, "agent"
            )

    def test_baseline_sync_failure_is_fail_open(self) -> None:
        client = FakeClaimClient(baseline_text=None)
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "baseline_digest.md"
            result = claim_issue.claim_issue(
                client,
                "oahcom/AiMemoryBrainArchitecture",
                2696,
                "opencode-sess-1",
                sync_baseline_path=dest,
            )
            self.assertEqual(result.action, "CLAIMED")
            self.assertFalse(result.baseline_synced)

    def test_already_claimed_by_other_session_is_rejected(self) -> None:
        client = FakeClaimClient(
            comments=[
                {"id": 100, "body": "<!-- aimba-issue-claim:session=other-agent -->"}
            ]
        )
        with self.assertRaises(claim_issue.ClaimError):
            claim_issue.claim_issue(
                client, "oahcom/AiMemoryBrainArchitecture", 2696, "opencode-sess-2"
            )

    def test_concurrent_race_loser_rolls_back_own_comment(self) -> None:
        # Another agent wins with a lower comment ID (450 < 501) during our write.
        client = FakeClaimClient(
            inject_race_comment={
                "id": 450,
                "body": "<!-- aimba-issue-claim:session=winner-agent -->",
            }
        )
        with self.assertRaises(claim_issue.ClaimError) as ctx:
            claim_issue.claim_issue(
                client, "oahcom/AiMemoryBrainArchitecture", 2696, "loser-agent"
            )
        self.assertIn("winner-agent", str(ctx.exception))
        self.assertEqual(client.deleted, [501])
        self.assertEqual(client.labels_added, [])

    def test_release_allows_next_session_to_claim(self) -> None:
        client = FakeClaimClient(
            comments=[
                {"id": 100, "body": "<!-- aimba-issue-claim:session=sess-a -->"}
            ]
        )
        rel = claim_issue.release_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2696, "sess-a"
        )
        self.assertEqual(rel.action, "RELEASED")
        self.assertIn("in-progress", client.labels_removed)

        next_claim = claim_issue.claim_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2696, "sess-b"
        )
        self.assertEqual(next_claim.action, "CLAIMED")



    def test_claim_surfaces_parsed_baseline_summary(self) -> None:
        digest_json = (
            '{"head_sha":"deadbeef","release_train_rules":{"direct_merge_main_allowed":false},'
            '"architecture_red_lines":{"ghost_modules_owner_crate":"memory-runtime"}}'
        )
        client = FakeClaimClient(baseline_text=digest_json)
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "baseline_digest.md"
            result = claim_issue.claim_issue(
                client,
                "oahcom/AiMemoryBrainArchitecture",
                2696,
                "opencode-sess-summary",
                sync_baseline_path=dest,
            )
            self.assertIsNotNone(result.baseline_summary)
            assert result.baseline_summary is not None
            self.assertEqual(result.baseline_summary["head_sha"], "deadbeef")
            self.assertEqual(
                result.baseline_summary["architecture_red_lines"]["ghost_modules_owner_crate"],
                "memory-runtime",
            )

    def test_resolve_github_token_falls_back_to_gh_cli(self) -> None:
        from unittest import mock

        fake_proc = mock.Mock(returncode=0, stdout="gho_fallback_token\n")
        with mock.patch.dict(os.environ, {}, clear=True):
            with mock.patch("scripts.ci.claim_issue.subprocess.run", return_value=fake_proc):
                self.assertEqual(claim_issue._resolve_github_token(), "gho_fallback_token")

    def test_expired_claim_is_ignored_by_lease_ttl(self) -> None:
        from datetime import datetime, timezone

        comments = [
            {
                "id": 10,
                "body": "<!-- aimba-issue-claim:session=stale-worker -->",
                "created_at": "2026-12-01T00:00:00Z",
            },
            {
                "id": 20,
                "body": "<!-- aimba-issue-claim:session=fresh-worker -->",
                "created_at": "2026-12-04T09:00:00Z",
            },
        ]
        now = datetime(2026, 12, 4, 10, 0, 0, tzinfo=timezone.utc)
        active = claim_issue.active_claims(comments, ttl_hours=24.0, now=now)
        self.assertEqual(active, [(20, "fresh-worker")])

    def test_list_comments_paginates_beyond_100(self) -> None:
        from unittest import mock

        client = claim_issue.GitHubClaimClient(token="tok")
        page1 = [{"id": i, "body": f"c{i}"} for i in range(1, 101)]
        page2 = [{"id": 101, "body": "c101"}]
        with mock.patch.object(client, "_request", side_effect=[page1, page2]) as req:
            out = client.list_comments("oahcom/AiMemoryBrainArchitecture", 42)
        self.assertEqual(len(out), 101)
        self.assertEqual(req.call_count, 2)



class PureArchPolicyTestCase(unittest.TestCase):
    HEAD_SHA = "a" * 40

    def _valid_owner_review(self, head_sha: str | None = None) -> dict:
        sha = head_sha or self.HEAD_SHA
        return {
            "user": {"login": "oahcom"},
            "state": "APPROVED",
            "commit_id": sha,
            "submitted_at": "2026-12-07T12:00:00Z",
            "body": (
                "<!-- PURE_ARCH_EXEMPTION\n"
                f"head_sha: {sha}\n"
                "reason: baseline restoration\n-->"
            ),
        }

    def test_is_forbidden_path_normalization_and_validation(self) -> None:
        self.assertTrue(pap.is_forbidden_path("crates/core/src/lib.rs"))
        self.assertTrue(pap.is_forbidden_path("Crates\\core\\src\\lib.rs"))
        self.assertTrue(pap.is_forbidden_path("benchmarks/bench.rs"))
        self.assertFalse(pap.is_forbidden_path("scripts/ci/claim_issue.py"))
        for bad in ("", "/crates/lib.rs", "C:/crates/lib.rs", "../crates/lib.rs", "crates/../docs/a.md", "crates/a\x00b"):
            with self.subTest(path=bad):
                with self.assertRaises(ValueError):
                    pap.is_forbidden_path(bad)

    def test_verify_owner_exemption_rejects_absolute_blockers(self) -> None:
        reviews = [self._valid_owner_review()]
        self.assertTrue(pap.verify_owner_exemption(["owner-exempt-pure-arch"], reviews, self.HEAD_SHA))
        for blocker_labels in (
            ["owner-exempt-pure-arch", "rust-impl-out-of-scope"],
            ["owner-exempt-pure-arch", "do-not-merge"],
            ["owner-exempt-pure-arch", "RUST-IMPL-OUT-OF-SCOPE", "DO-NOT-MERGE"],
            ["owner-exempt-pure-arch", " do-not-merge "],
            [" owner-exempt-pure-arch ", "\trust-impl-out-of-scope\n"],
        ):
            with self.subTest(labels=blocker_labels):
                self.assertFalse(pap.verify_owner_exemption(blocker_labels, reviews, self.HEAD_SHA))

    def test_verify_owner_exemption_rejects_same_second_review_ties(self) -> None:
        approved = self._valid_owner_review()
        for losing_state in ("CHANGES_REQUESTED", "DISMISSED"):
            tied = dict(approved, state=losing_state)
            with self.subTest(state=losing_state):
                self.assertFalse(
                    pap.verify_owner_exemption(
                        ["owner-exempt-pure-arch"], [approved, tied], self.HEAD_SHA
                    )
                )
                self.assertFalse(
                    pap.verify_owner_exemption(
                        ["owner-exempt-pure-arch"], [tied, approved], self.HEAD_SHA
                    )
                )

    def test_verify_owner_exemption_requires_one_closed_comment_block(self) -> None:
        valid = self._valid_owner_review()
        split_fields = dict(
            valid,
            body=(
                "<!-- PURE_ARCH_EXEMPTION -->\n"
                f"head_sha: {self.HEAD_SHA}\n"
                "reason: baseline restoration\n"
            ),
        )
        split_comments = dict(
            valid,
            body=(
                "<!-- PURE_ARCH_EXEMPTION -->\n"
                f"<!-- head_sha: {self.HEAD_SHA}\nreason: baseline restoration -->"
            ),
        )
        unclosed = dict(
            valid,
            body=(
                "<!-- PURE_ARCH_EXEMPTION\n"
                f"head_sha: {self.HEAD_SHA}\n"
                "reason: baseline restoration\n"
            ),
        )
        for review in (split_fields, split_comments, unclosed):
            with self.subTest(body=review["body"]):
                self.assertFalse(
                    pap.verify_owner_exemption(
                        ["owner-exempt-pure-arch"], [review], self.HEAD_SHA
                    )
                )

    def test_verify_owner_exemption_fail_closed_on_malformed_or_stale(self) -> None:
        reviews = [self._valid_owner_review()]
        self.assertFalse(pap.verify_owner_exemption(None, reviews, self.HEAD_SHA))  # type: ignore[arg-type]
        self.assertFalse(pap.verify_owner_exemption(["owner-exempt-pure-arch", ""], reviews, self.HEAD_SHA))
        self.assertFalse(pap.verify_owner_exemption(["owner-exempt-pure-arch"], reviews, "b" * 40))
        self.assertFalse(pap.verify_owner_exemption(["owner-exempt-pure-arch"], reviews, "not-a-sha"))
        non_owner = dict(self._valid_owner_review(), user={"login": "someone-else"})
        self.assertFalse(pap.verify_owner_exemption(["owner-exempt-pure-arch"], [non_owner], self.HEAD_SHA))
        no_reason = dict(self._valid_owner_review(), body=f"<!-- PURE_ARCH_EXEMPTION -->\nhead_sha: {self.HEAD_SHA}\n")
        self.assertFalse(pap.verify_owner_exemption(["owner-exempt-pure-arch"], [no_reason], self.HEAD_SHA))
        bad_ts = dict(self._valid_owner_review(), submitted_at="2026-12-07 12:00:00")
        self.assertFalse(pap.verify_owner_exemption(["owner-exempt-pure-arch"], [bad_ts], self.HEAD_SHA))
        later_revoke = dict(self._valid_owner_review(), state="CHANGES_REQUESTED", submitted_at="2026-12-07T12:05:00Z")
        self.assertFalse(pap.verify_owner_exemption(["owner-exempt-pure-arch"], [self._valid_owner_review(), later_revoke], self.HEAD_SHA))
        multiline_ok = dict(
            self._valid_owner_review(),
            body=f"<!-- PURE_ARCH_EXEMPTION\nhead_sha: {self.HEAD_SHA}\nreason: baseline restoration\n-->\n",
        )
        self.assertTrue(pap.verify_owner_exemption(["owner-exempt-pure-arch"], [multiline_ok], self.HEAD_SHA))
        for bad_marker in (
            "<!-- PURE_ARCH_EXEMPTION_FORGED -->",
            "<!-- PURE_ARCH_EXEMPTION! -->",
            "> <!-- PURE_ARCH_EXEMPTION -->",
        ):
            with self.subTest(marker=bad_marker):
                forged = dict(
                    self._valid_owner_review(),
                    body=f"{bad_marker}\nhead_sha: {self.HEAD_SHA}\nreason: baseline restoration\n",
                )
                self.assertFalse(pap.verify_owner_exemption(["owner-exempt-pure-arch"], [forged], self.HEAD_SHA))

    def test_exemption_diff_is_baseline_restoration(self) -> None:
        self.assertTrue(
            pap.exemption_diff_is_baseline_restoration(
                [{"status": "D", "paths": ["crates/foo/src/lib.rs"]}],
                {},
                {},
            )
        )
        self.assertTrue(
            pap.exemption_diff_is_baseline_restoration(
                [{"status": "M", "paths": ["crates/foo/src/lib.rs"]}],
                {"crates/foo/src/lib.rs": "blob123"},
                {"crates/foo/src/lib.rs": "blob123"},
            )
        )
        self.assertFalse(
            pap.exemption_diff_is_baseline_restoration(
                [{"status": "M", "paths": ["crates/foo/src/lib.rs"]}],
                {"crates/foo/src/lib.rs": "blob123"},
                {"crates/foo/src/lib.rs": "blob999"},
            )
        )
        self.assertFalse(
            pap.exemption_diff_is_baseline_restoration(
                [{"status": "A", "paths": ["crates/new/src/lib.rs"]}],
                {},
                {"crates/new/src/lib.rs": "blob999"},
            )
        )
        self.assertTrue(
            pap.exemption_diff_is_baseline_restoration(
                [{"status": "R", "paths": ["crates/old/lib.rs", "crates/new/lib.rs"]}],
                {"crates/new/lib.rs": "blob123"},
                {"crates/new/lib.rs": "blob123"},
            )
        )
        self.assertFalse(
            pap.exemption_diff_is_baseline_restoration(
                [{"status": "C", "paths": ["docs/a.md", "crates/copied/lib.rs"]}],
                {},
                {"crates/copied/lib.rs": "blob123"},
            )
        )
        self.assertFalse(
            pap.exemption_diff_is_baseline_restoration(
                [{"status": "X", "paths": ["crates/foo/src/lib.rs"]}],
                {},
                {},
            )
        )
        self.assertFalse(
            pap.exemption_diff_is_baseline_restoration(
                ["not-a-mapping"],  # type: ignore[list-item]
                {},
                {},
            )
        )
        self.assertFalse(
            pap.exemption_diff_is_baseline_restoration(
                [{"status": "T", "paths": ["crates/foo/src/lib.rs"]}],
                {"crates/foo/src/lib.rs": "blob123"},
                {"crates/foo/src/lib.rs": "blob123"},
            )
        )
        for entries, baseline, head in (
            ([], {}, {}),
            (None, {}, {}),
            ("not-a-sequence", {}, {}),
            ([{"status": "D", "paths": ["crates/foo/lib.rs"]}], [], {}),
            ([{"status": "D", "paths": ["crates/foo/lib.rs"]}], {}, []),
        ):
            with self.subTest(entries=entries, baseline=baseline, head=head):
                self.assertFalse(
                    pap.exemption_diff_is_baseline_restoration(entries, baseline, head)
                )

if __name__ == "__main__":
    unittest.main()
