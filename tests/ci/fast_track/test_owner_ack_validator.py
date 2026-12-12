"""Unit tests for scripts.ci.fast_track.owner_ack_validator (stdlib unittest)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import os
import tempfile
import unittest
import urllib.error
from unittest import mock

from scripts.ci.fast_track.owner_ack_validator import (
    ACK_TTL_HOURS,
    IDEMPOTENT_COMMENT_MARKER,
    STATUS_ELIGIBLE,
    STATUS_FALLBACK,
    GitHubContextError,
    SessionIdentityRatchetContext,
    _load_context_from_github,
    _load_ratchet_context_from_github,
    _parse_session_ratchet_yaml,
    compute_semantic_patch_hash,
    detect_semantic_diff_drift,
    main as cli_main,
    render_status_markdown,
    validate_owner_acks,
)

HEAD_SHA = "a" * 40
ALT_SHA = "b" * 40
REPO = "oahcom/AiMemoryBrainArchitecture"
PR_NUMBER = 3857
HEAD_TS = "2026-12-10T10:00:00Z"
ACK_TS = "2026-12-10T11:00:00Z"
EVAL_NOW = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)

UUID_WORKER = "11111111-1111-4111-8111-111111111111"
UUID_AUTHOR = "22222222-2222-4222-8222-222222222222"
UUID_COMMITTER = "33333333-3333-4333-8333-333333333333"
UUID_OWNER_A = "44444444-4444-4444-8444-444444444444"
UUID_OWNER_D = "55555555-5555-4555-8555-555555555555"
UUID_OWNER_I = "66666666-6666-4666-8666-666666666666"
UUID_RETIRED = "99999999-9999-4999-8999-999999999999"

SAMPLE_DIFF = """diff --git a/A/spec.md b/A/spec.md
index 1111111..2222222 100644
--- a/A/spec.md
+++ b/A/spec.md
@@ -1,3 +1,4 @@
 line 1
+added line
 line 2
"""


def _make_ack_comment_body(
    *,
    owner: str,
    owner_login: str,
    owner_session_id: str,
    owner_role: str = "owner",
    head_sha: str = HEAD_SHA,
    repo: str = REPO,
    pr_number: int = PR_NUMBER,
    ack_timestamp: str = ACK_TS,
    semantic_patch_hash: str | None = None,
) -> str:
    payload: dict[str, object] = {
        "owner": owner,
        "owner_login": owner_login,
        "owner_session_id": owner_session_id,
        "owner_role": owner_role,
        "head_sha": head_sha,
        "repo": repo,
        "pr_number": pr_number,
        "ack_timestamp": ack_timestamp,
    }
    if semantic_patch_hash is not None:
        payload["semantic_patch_hash"] = semantic_patch_hash
    return f"Looks good.\n<!-- AIMBA_OWNER_ACK {json.dumps(payload)} -->"


def _base_ratchet_ctx() -> SessionIdentityRatchetContext:
    return SessionIdentityRatchetContext(
        worker_session_id=UUID_WORKER,
        author_session_id=UUID_AUTHOR,
        committer_session_id=UUID_COMMITTER,
        worker_login="worker-bot",
        retired_session_ids=frozenset({UUID_RETIRED}),
        trusted_logins_by_owner={
            "A": frozenset({"owner-a", "oahcom"}),
            "D": frozenset({"owner-d", "oahcom"}),
            "I": frozenset({"owner-i", "oahcom"}),
        },
        trusted_session_ids_by_owner={
            "A": frozenset({UUID_OWNER_A}),
            "D": frozenset({UUID_OWNER_D}),
            "I": frozenset({UUID_OWNER_I}),
        },
        allowed_roles_by_owner={
            "A": frozenset({"owner", "architect", "owner:a"}),
            "D": frozenset({"owner", "architect", "owner:d"}),
            "I": frozenset({"owner", "architect", "owner:i"}),
        },
    )


class TestOwnerAckValidator(unittest.TestCase):
    def test_single_owner_cross_account_all_green_pass(self) -> None:
        patch_hash = compute_semantic_patch_hash(SAMPLE_DIFF)
        body = _make_ack_comment_body(
            owner="A",
            owner_login="owner-a",
            owner_session_id=UUID_OWNER_A,
            semantic_patch_hash=patch_hash,
        )
        verdict = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="pr-author",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": ACK_TS,
                    "body": body,
                }
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
            diff_text=SAMPLE_DIFF,
        )
        self.assertTrue(verdict["eligible"])
        self.assertTrue(verdict["fast_track_eligible"])
        self.assertEqual(verdict["fast_track_status"], STATUS_ELIGIBLE)
        self.assertEqual(verdict["missing_owners"], [])
        self.assertEqual(verdict["head_sha"], HEAD_SHA)
        self.assertEqual(verdict["bound_head_sha"], HEAD_SHA)
        self.assertEqual(len(verdict["acks"]), 1)
        self.assertTrue(verdict["acks"][0]["approved"])
        self.assertEqual(verdict["acks"][0]["owner"], "A")
        self.assertEqual(verdict["acks"][0]["head_sha"], HEAD_SHA)
        self.assertEqual(
            verdict["approved_records"]["A"]["ack_channel"],
            "cross_account_approved_review",
        )

        md = render_status_markdown(verdict)
        self.assertIn(IDEMPOTENT_COMMENT_MARKER, md)
        self.assertIn("FAST_TRACK_STATUS: ELIGIBLE", md)
        self.assertIn("MISSING_OWNERS: NONE", md)
        self.assertIn(f"BOUND_HEAD_SHA: {HEAD_SHA}", md)

    def test_shared_account_ai_owner_pass_single_and_multi(self) -> None:
        patch_hash = compute_semantic_patch_hash(SAMPLE_DIFF)
        verdict = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["D", "I"],
            reviews=[],
            comments=[
                {
                    "author_login": "oahcom",
                    "created_at": ACK_TS,
                    "is_minimized": False,
                    "body": _make_ack_comment_body(
                        owner="D",
                        owner_login="oahcom",
                        owner_session_id=UUID_OWNER_D,
                        owner_role="owner:D",
                        semantic_patch_hash=patch_hash,
                    ),
                },
                {
                    "author_login": "oahcom",
                    "created_at": ACK_TS,
                    "is_minimized": False,
                    "body": _make_ack_comment_body(
                        owner="I",
                        owner_login="oahcom",
                        owner_session_id=UUID_OWNER_I,
                        owner_role="architect",
                        semantic_patch_hash=patch_hash,
                    ),
                },
            ],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
            diff_text=SAMPLE_DIFF,
        )
        self.assertTrue(verdict["eligible"])
        self.assertEqual(verdict["fast_track_status"], STATUS_ELIGIBLE)
        self.assertEqual(verdict["approved_owners"], ["owner:D", "owner:I"])
        self.assertEqual(verdict["missing_owners"], [])
        self.assertEqual(
            verdict["approved_records"]["D"]["ack_channel"],
            "shared_account_ratchet_comment",
        )

    def test_shared_account_worker_session_impersonation_and_missing_uuid_blocked(self) -> None:
        verdict_worker_impersonation = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["A"],
            reviews=[],
            comments=[
                {
                    "author_login": "oahcom",
                    "created_at": ACK_TS,
                    "is_minimized": False,
                    "body": _make_ack_comment_body(
                        owner="A",
                        owner_login="oahcom",
                        owner_session_id=UUID_WORKER,
                    ),
                }
            ],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict_worker_impersonation["eligible"])
        self.assertIn(
            "owner:A:session_id_collision_or_retired",
            verdict_worker_impersonation["failures"],
        )

        verdict_bad_uuid = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["A"],
            reviews=[],
            comments=[
                {
                    "author_login": "oahcom",
                    "created_at": ACK_TS,
                    "is_minimized": False,
                    "body": _make_ack_comment_body(
                        owner="A",
                        owner_login="oahcom",
                        owner_session_id="not-a-valid-uuid",
                    ),
                }
            ],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict_bad_uuid["eligible"])
        self.assertIn(
            "owner:A:invalid_or_missing_owner_session_uuid",
            verdict_bad_uuid["failures"],
        )

        for bad_role in ("worker", "author", "committer"):
            verdict_bad_role = validate_owner_acks(
                repo=REPO,
                pr_number=PR_NUMBER,
                head_sha=HEAD_SHA,
                head_commit_timestamp=HEAD_TS,
                pr_author="oahcom",
                required_owners=["A"],
                reviews=[],
                comments=[
                    {
                        "author_login": "oahcom",
                        "created_at": ACK_TS,
                        "is_minimized": False,
                        "body": _make_ack_comment_body(
                            owner="A",
                            owner_login="oahcom",
                            owner_session_id=UUID_OWNER_A,
                            owner_role=bad_role,
                        ),
                    }
                ],
                ratchet_context=_base_ratchet_ctx(),
                now=EVAL_NOW,
            )
            self.assertFalse(verdict_bad_role["eligible"])
            self.assertIn(
                f"owner:A:role_mismatch:{bad_role}",
                verdict_bad_role["failures"],
            )

        verdict_no_ctx = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["A"],
            reviews=[],
            comments=[
                {
                    "author_login": "oahcom",
                    "created_at": ACK_TS,
                    "is_minimized": False,
                    "body": _make_ack_comment_body(
                        owner="A",
                        owner_login="oahcom",
                        owner_session_id=UUID_OWNER_A,
                    ),
                }
            ],
            ratchet_context=SessionIdentityRatchetContext(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict_no_ctx["eligible"])
        self.assertIn(
            "owner:A:missing_ratchet_producer_session_ids",
            verdict_no_ctx["failures"],
        )

    def test_multi_owner_cross_account_all_green_pass(self) -> None:
        verdict = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="pr-author",
            required_owners=["D", "I"],
            reviews=[
                {
                    "author_login": "owner-d",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": ACK_TS,
                    "body": "LGTM",
                },
                {
                    "author_login": "owner-i",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": ACK_TS,
                    "body": _make_ack_comment_body(
                        owner="I",
                        owner_login="owner-i",
                        owner_session_id=UUID_OWNER_I,
                    ),
                },
            ],
            comments=[
                {
                    "author_login": "owner-d",
                    "created_at": ACK_TS,
                    "is_minimized": False,
                    "body": _make_ack_comment_body(
                        owner="D",
                        owner_login="owner-d",
                        owner_session_id=UUID_OWNER_D,
                    ),
                }
            ],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertTrue(verdict["eligible"])
        self.assertEqual(verdict["approved_owners"], ["owner:D", "owner:I"])
        self.assertEqual(verdict["missing_owners"], [])

    def test_l02_same_session_impersonation_and_retired_and_duplicate_blocked(self) -> None:
        verdict_worker = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="pr-author",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": ACK_TS,
                    "body": _make_ack_comment_body(
                        owner="A",
                        owner_login="owner-a",
                        owner_session_id=UUID_WORKER,
                    ),
                }
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict_worker["eligible"])

        verdict_retired = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="pr-author",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": ACK_TS,
                    "body": _make_ack_comment_body(
                        owner="A",
                        owner_login="owner-a",
                        owner_session_id=UUID_RETIRED,
                    ),
                }
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict_retired["eligible"])

        shared_uuid = "77777777-7777-4777-8777-777777777777"
        verdict_dup = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="pr-author",
            required_owners=["D", "I"],
            reviews=[
                {
                    "author_login": "owner-d",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": ACK_TS,
                    "body": _make_ack_comment_body(
                        owner="D",
                        owner_login="owner-d",
                        owner_session_id=shared_uuid,
                    ),
                },
                {
                    "author_login": "owner-i",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": ACK_TS,
                    "body": _make_ack_comment_body(
                        owner="I",
                        owner_login="owner-i",
                        owner_session_id=shared_uuid,
                    ),
                },
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict_dup["eligible"])
        self.assertEqual(verdict_dup["missing_owners"], ["owner:I"])

    def test_l02_pr_body_injection_and_minimized_comment_ignored(self) -> None:
        injected_body = _make_ack_comment_body(
            owner="A",
            owner_login="oahcom",
            owner_session_id=UUID_OWNER_A,
        )
        verdict = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["A"],
            reviews=[],
            comments=[
                {
                    "author_login": "oahcom",
                    "created_at": ACK_TS,
                    "is_minimized": True,
                    "body": injected_body,
                }
            ],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
            pr_body=injected_body,
        )
        self.assertFalse(verdict["eligible"])
        self.assertEqual(verdict["missing_owners"], ["owner:A"])

    def test_l03_sha_drift_and_pre_commit_ack_blocked(self) -> None:
        verdict_sha = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="pr-author",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": ACK_TS,
                    "body": _make_ack_comment_body(
                        owner="A",
                        owner_login="owner-a",
                        owner_session_id=UUID_OWNER_A,
                        head_sha=ALT_SHA,
                    ),
                }
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict_sha["eligible"])

        verdict_ts = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="pr-author",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": ACK_TS,
                    "body": _make_ack_comment_body(
                        owner="A",
                        owner_login="owner-a",
                        owner_session_id=UUID_OWNER_A,
                        ack_timestamp="2026-12-10T09:59:59Z",
                    ),
                }
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict_ts["eligible"])

    def test_l05_semantic_diff_drift_detection(self) -> None:
        rebased_diff = SAMPLE_DIFF.replace("@@ -1,3 +1,4 @@", "@@ -50,3 +52,4 @@").replace(
            "1111111..2222222", "3333333..4444444"
        )
        h1 = compute_semantic_patch_hash(SAMPLE_DIFF)
        h2 = compute_semantic_patch_hash(rebased_diff)
        self.assertEqual(h1, h2)

        mutated_diff = SAMPLE_DIFF.replace("+added line", "+mutated line")
        drifted, actual_hash = detect_semantic_diff_drift(h1, mutated_diff)
        self.assertTrue(drifted)
        self.assertNotEqual(actual_hash, h1)

        verdict = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="pr-author",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": ACK_TS,
                    "body": _make_ack_comment_body(
                        owner="A",
                        owner_login="owner-a",
                        owner_session_id=UUID_OWNER_A,
                        semantic_patch_hash=h1,
                    ),
                }
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
            diff_text=mutated_diff,
        )
        self.assertFalse(verdict["eligible"])
        self.assertIn("owner:A:semantic_patch_hash_drift", verdict["failures"])

    def test_l07_ack_ttl_expiration(self) -> None:
        expired_now = datetime(2026, 12, 10, 11, 0, 0, tzinfo=timezone.utc) + timedelta(
            hours=ACK_TTL_HOURS, seconds=1
        )
        verdict = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="pr-author",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": ACK_TS,
                    "body": _make_ack_comment_body(
                        owner="A",
                        owner_login="owner-a",
                        owner_session_id=UUID_OWNER_A,
                    ),
                }
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=expired_now,
        )
        self.assertFalse(verdict["eligible"])
        self.assertIn("owner:A:ack_ttl_expired", verdict["failures"])

    def test_changes_requested_veto_and_resolution(self) -> None:
        ack_body = _make_ack_comment_body(
            owner="A",
            owner_login="owner-a",
            owner_session_id=UUID_OWNER_A,
        )
        verdict_vetoed = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="pr-author",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": ACK_TS,
                    "body": ack_body,
                },
                {
                    "author_login": "security-reviewer",
                    "state": "CHANGES_REQUESTED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:30:00Z",
                    "body": "Hold on",
                },
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict_vetoed["eligible"])
        self.assertEqual(
            verdict_vetoed["vetoed_by_changes_requested"], ["security-reviewer"]
        )

        verdict_resolved = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="pr-author",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": ACK_TS,
                    "body": ack_body,
                },
                {
                    "author_login": "security-reviewer",
                    "state": "CHANGES_REQUESTED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:30:00Z",
                    "body": "Hold on",
                },
                {
                    "author_login": "security-reviewer",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:45:00Z",
                    "body": "Resolved",
                },
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertTrue(verdict_resolved["eligible"])
        self.assertEqual(verdict_resolved["vetoed_by_changes_requested"], [])

    def test_cli_non_blocking_for_regular_pr(self) -> None:
        payload = {
            "repo": REPO,
            "pr_number": PR_NUMBER,
            "head_sha": HEAD_SHA,
            "head_commit_timestamp": HEAD_TS,
            "pr_author": "pr-author",
            "pr_labels": [],
            "changed_files": [{"filename": "A/spec.md"}],
            "reviews": [],
            "comments": [],
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            in_path = os.path.join(tmpdir, "input.json")
            out_json = os.path.join(tmpdir, "verdict.json")
            out_md = os.path.join(tmpdir, "status.md")
            with open(in_path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh)

            exit_code = cli_main(
                [
                    "--input-json",
                    in_path,
                    "--output-json",
                    out_json,
                    "--output-markdown",
                    out_md,
                    "--strict",
                ]
            )
            self.assertEqual(exit_code, 0)
            with open(out_json, "r", encoding="utf-8") as fh:
                verdict = json.load(fh)
            self.assertEqual(verdict["fast_track_status"], STATUS_FALLBACK)
            with open(out_md, "r", encoding="utf-8") as fh:
                md = fh.read()
            self.assertIn("FAST_TRACK_STATUS: FALLBACK_TO_TRAIN_STRICT_REVIEW", md)


