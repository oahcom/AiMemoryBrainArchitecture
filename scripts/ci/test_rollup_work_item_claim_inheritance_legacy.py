#!/usr/bin/env python3
"""TDD tests for legacy single PR_BOUND and rollup context claim inheritance."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

CI_DIR = Path(__file__).resolve().parent
if str(CI_DIR) not in sys.path:
    sys.path.insert(0, str(CI_DIR))

import check_work_item_claims as claim_checker
import check_work_item_uniqueness as uniq_checker

REPO = "oahcom/AiMemoryBrainArchitecture"


class TestLegacySinglePrBoundSourcePrVerification(unittest.TestCase):
    """P1-1 regression: single PR_BOUND on legacy source_branch claim must verify source PR state."""

    def _legacy_record(self, branch: str = "feat/legacy-owner") -> dict:
        return {
            "work_item_id": "AID-2027-999",
            "status": "CLAIMED",
            "claim": {
                "source_branch": branch,
            },
        }

    def _single_event(self, related_pr: int = 500) -> list[dict]:
        return [
            {
                "event_id": "evt-single-1",
                "event_type": "PR_BOUND",
                "work_item_id": "AID-2027-999",
                "claim_ref_sha": "a" * 40,
                "related_pr": related_pr,
            }
        ]

    def _call_resolve(self, *, pr_state_fn, claim_pr_fn, related_pr: int = 500):
        from work_item_claim_events import resolve_binding

        return resolve_binding(
            self._legacy_record(),
            work_item_id="AID-2027-999",
            claim_ref_sha="a" * 40,
            events=self._single_event(related_pr),
            repository="oahcom/AiMemoryBrainArchitecture",
            pr_state_fn=pr_state_fn,
            claim_pr_fn=claim_pr_fn,
        )

    def test_legacy_single_pr_bound_rejects_open_source_pr(self) -> None:
        effective, problems = self._call_resolve(
            pr_state_fn=lambda pr, _repo: "OPEN" if pr == 400 else "UNKNOWN",
            claim_pr_fn=lambda _claim, _repo: (400, ""),
        )
        self.assertIsNone(effective)
        self.assertTrue(any("not authorised" in p and "OPEN" in p for p in problems), problems)

    def test_legacy_single_pr_bound_rejects_merged_source_pr(self) -> None:
        effective, problems = self._call_resolve(
            pr_state_fn=lambda pr, _repo: "MERGED" if pr == 400 else "UNKNOWN",
            claim_pr_fn=lambda _claim, _repo: (400, ""),
        )
        self.assertIsNone(effective)
        self.assertTrue(any("not authorised" in p and "MERGED" in p for p in problems), problems)

    def test_legacy_single_pr_bound_fails_closed_when_source_branch_unresolvable(self) -> None:
        effective, problems = self._call_resolve(
            pr_state_fn=lambda _pr, _repo: "CLOSED",
            claim_pr_fn=lambda _claim, _repo: (None, "GitHub API unavailable"),
        )
        self.assertIsNone(effective)
        self.assertTrue(any("could not be resolved" in p for p in problems), problems)

    def test_legacy_single_pr_bound_fails_closed_without_claim_pr_fn(self) -> None:
        effective, problems = self._call_resolve(
            pr_state_fn=lambda _pr, _repo: "CLOSED",
            claim_pr_fn=None,
        )
        self.assertIsNone(effective)
        self.assertTrue(any("no claim_pr_fn resolver was supplied" in p for p in problems), problems)

    def test_legacy_single_pr_bound_allows_closed_unmerged_source_pr(self) -> None:
        effective, problems = self._call_resolve(
            pr_state_fn=lambda pr, _repo: "CLOSED" if pr == 400 else "UNKNOWN",
            claim_pr_fn=lambda _claim, _repo: (400, ""),
        )
        self.assertEqual(effective, 500)
        self.assertEqual(problems, [])

    def test_legacy_single_pr_bound_allows_same_pr_initial_binding(self) -> None:
        effective, problems = self._call_resolve(
            pr_state_fn=lambda _pr, _repo: "OPEN",
            claim_pr_fn=lambda _claim, _repo: (500, ""),
        )
        self.assertEqual(effective, 500)
        self.assertEqual(problems, [])

    def test_legacy_single_pr_bound_rejects_unknown_source_pr(self) -> None:
        effective, problems = self._call_resolve(
            pr_state_fn=lambda _pr, _repo: "UNKNOWN",
            claim_pr_fn=lambda _claim, _repo: (400, ""),
        )
        self.assertIsNone(effective)
        self.assertTrue(any("not authorised" in p and "UNKNOWN" in p for p in problems), problems)

    def test_pr_gate_segment8_passes_pr_head_ref_to_check_work_item_claims(self) -> None:
        pr_gate = (Path(__file__).resolve().parents[2] / ".github/workflows/pr-gate.yml").read_text(
            encoding="utf-8"
        )
        seg_start = pr_gate.index("Segment 8 - work-item-id-claim")
        seg_end = pr_gate.index("finish_segment", seg_start)
        seg = pr_gate[seg_start:seg_end]
        self.assertNotRegex(seg, r"(?m)^\s+PR_HEAD_REF:")
        self.assertIn("EVENT_PR_HEAD_REF: ${{ github.event.pull_request.head.ref }}", seg)
        self.assertIn('RESOLVED_PR_HEAD_REF="${PR_HEAD_REF:-${EVENT_PR_HEAD_REF:-}}"', seg)
        self.assertNotIn("github.event.merge_group.head_ref", seg)
        self.assertIn("--pull-request-head-ref", seg)
        self.assertNotIn('${RESOLVED_PR_HEAD_REF:+--pull-request-head-ref', seg)
        self.assertIn('HEAD_REF_ARGS=(--pull-request-head-ref "${RESOLVED_PR_HEAD_REF}")', seg)
        self.assertIn('"${HEAD_REF_ARGS[@]}"', seg)
        self.assertIn("test_rollup_work_item_claim_inheritance.py", seg)
        self.assertIn("test_rollup_fetch_open_pr_work_items.py", seg)
        seg456_start = pr_gate.index("Segments 4, 5, 6")
        seg456_end = pr_gate.index("run: bash scripts/ci/run_pr_gate_segments_456.sh", seg456_start)
        self.assertNotRegex(pr_gate[seg456_start:seg456_end], r"(?m)^\s+PR_HEAD_REF:")
        seg456_sh = (Path(__file__).resolve().parents[2] / "scripts/ci/run_pr_gate_segments_456.sh").read_text(
            encoding="utf-8"
        )
        mg_start = seg456_sh.index('elif [ "$EVENT_NAME" = "merge_group" ]; then')
        mg_end = seg456_sh.index('elif [ "$EVENT_NAME" = "push" ]; then', mg_start)
        mg_block = seg456_sh[mg_start:mg_end]
        self.assertIn('test -n "${PR_HEAD_REF:-}"', mg_block)
        self.assertIn('--pull-request-head-ref "${PR_HEAD_REF}"', mg_block)
        self.assertNotIn('${MG_HEAD_REF#refs/heads/}', mg_block)
        claim_wf = (Path(__file__).resolve().parents[2] / ".github/workflows/work-item-id-claim.yml").read_text(
            encoding="utf-8"
        )
        self.assertNotRegex(claim_wf, r"(?m)^\s+PR_HEAD_REF:")
        self.assertIn(
            "EVENT_PR_HEAD_REF: ${{ github.event.pull_request.head.ref }}", claim_wf
        )
        self.assertIn(
            'RESOLVED_PR_HEAD_REF="${PR_HEAD_REF:-${EVENT_PR_HEAD_REF:-}}"',
            claim_wf,
        )
        self.assertNotIn("github.event.merge_group.head_ref", claim_wf)
        self.assertNotIn('${RESOLVED_PR_HEAD_REF:+--pull-request-head-ref', claim_wf)
        self.assertIn('HEAD_REF_ARGS=(--pull-request-head-ref "${RESOLVED_PR_HEAD_REF}")', claim_wf)
        self.assertIn('"${HEAD_REF_ARGS[@]}"', claim_wf)

        import subprocess
        from work_item_rollup_inheritance import is_rollup_head_ref

        bash_script = (
            'HEAD_REF_ARGS=(); '
            'if [ -n "${RESOLVED_PR_HEAD_REF}" ]; then HEAD_REF_ARGS=(--pull-request-head-ref "${RESOLVED_PR_HEAD_REF}"); fi; '
            'python3 -c "import json,sys; print(json.dumps(sys.argv[1:]))" "${HEAD_REF_ARGS[@]}"'
        )
        for val, expected in [
            ("rollup/real-pr", ["--pull-request-head-ref", "rollup/real-pr"]),
            ("rollup/with space & $special", ["--pull-request-head-ref", "rollup/with space & $special"]),
            ("", []),
        ]:
            proc = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", bash_script],
                env={"PATH": "/usr/bin:/bin", "RESOLVED_PR_HEAD_REF": val},
                check=True, capture_output=True, text=True,
            )
            import json
            argv = json.loads(proc.stdout.strip())
            self.assertEqual(argv, expected)
            if val:
                self.assertTrue(is_rollup_head_ref(argv[1]))


class TestRollupContextLegacySinglePrBoundVerification(unittest.TestCase):
    """P1 regression: RollupInheritanceContext.try_inherit must verify legacy predecessor PR on single PR_BOUND."""

    def _run_try_inherit(
        self,
        *,
        source_pr: int | None,
        source_state: str,
        target_pr: int = 500,
    ) -> tuple[bool, int | None]:
        from work_item_rollup_inheritance import RollupInheritanceContext

        claim_sha = "b" * 40
        record = {
            "work_item_id": "AID-2027-998",
            "status": "CLAIMED",
            "claim": {"source_branch": "feat/legacy-src"},
        }
        events = {
            "AID-2027-998": [
                {
                    "event_id": "evt-ctx-1",
                    "event_type": "PR_BOUND",
                    "work_item_id": "AID-2027-998",
                    "claim_ref_sha": claim_sha,
                    "related_pr": target_pr,
                }
            ]
        }
        pr_states = {target_pr: "CLOSED", 600: "OPEN"}
        if source_pr is not None:
            pr_states[source_pr] = source_state
        branch_prs = {"feat/legacy-src": source_pr}

        ctx = RollupInheritanceContext(
            repository="oahcom/AiMemoryBrainArchitecture",
            pull_request=600,
            pull_request_head_ref="rollup/batch-legacy",
            event_records=events,
            event_matches_identity_fn=lambda _ev, _claim: True,
            incomplete_cls=RuntimeError,
            pr_states=pr_states,
            branch_prs=branch_prs,
            open_pr_work_items={600: {"AID-2027-998"}},
        )
        eff = ctx.effective_pr_from_events("AID-2027-998", record, claim_sha)
        ok, _ = ctx.try_inherit("AID-2027-998", record, claim_sha)
        return ok, eff

    def test_try_inherit_rejects_open_legacy_source_pr(self) -> None:
        ok, eff = self._run_try_inherit(source_pr=400, source_state="OPEN")
        self.assertIsNone(eff)
        self.assertFalse(ok)

    def test_try_inherit_rejects_merged_legacy_source_pr(self) -> None:
        ok, eff = self._run_try_inherit(source_pr=400, source_state="MERGED")
        self.assertIsNone(eff)
        self.assertFalse(ok)

    def test_try_inherit_rejects_unknown_legacy_source_pr(self) -> None:
        ok, eff = self._run_try_inherit(source_pr=400, source_state="UNKNOWN")
        self.assertIsNone(eff)
        self.assertFalse(ok)

    def test_try_inherit_rejects_unresolvable_legacy_source_branch(self) -> None:
        ok, eff = self._run_try_inherit(source_pr=None, source_state="CLOSED")
        self.assertIsNone(eff)
        self.assertFalse(ok)

    def test_try_inherit_allows_closed_legacy_source_pr(self) -> None:
        ok, eff = self._run_try_inherit(source_pr=400, source_state="CLOSED")
        self.assertEqual(eff, 500)
        self.assertTrue(ok)

    def test_merge_group_payload_resolves_rollup_head_ref_for_inheritance(self) -> None:
        import json
        import os
        import tempfile
        from unittest import mock
        import pr_context
        from work_item_rollup_inheritance import RollupInheritanceContext

        base_sha = "1" * 40
        head_sha = "2" * 40
        queue_ref = "refs/heads/gh-readonly-queue/release/2026-12-14/pr-600-abcdef"
        assoc_pr = {
            "number": 600,
            "body": "Rollup PR body",
            "base": {"sha": base_sha},
            "head": {"sha": head_sha, "ref": "rollup/2026-12-14-batch"},
        }
        with tempfile.TemporaryDirectory() as td:
            ev_path = Path(td) / "event.json"
            ev_path.write_text(
                json.dumps(
                    {
                        "merge_group": {
                            "base_sha": base_sha,
                            "head_sha": head_sha,
                            "head_ref": queue_ref,
                        }
                    }
                ),
                encoding="utf-8",
            )
            env_overrides = {
                "GITHUB_EVENT_NAME": "merge_group",
                "GITHUB_EVENT_PATH": str(ev_path),
                "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
                "GITHUB_TOKEN": "test-token",
            }
            with mock.patch.dict(os.environ, env_overrides, clear=True):
                with mock.patch.object(
                    pr_context,
                    "HTTP_FETCHER",
                    lambda *_a, **_kw: (200, json.dumps([assoc_pr]).encode("utf-8")),
                ):
                    resolved = pr_context.resolve_context()

        self.assertEqual(resolved["PR_HEAD_REF"], "rollup/2026-12-14-batch")

        claim_sha = "b" * 40
        record = {
            "work_item_id": "AID-2027-998",
            "status": "CLAIMED",
            "claim": {"source_branch": "feat/legacy-src"},
        }
        events = {
            "AID-2027-998": [
                {
                    "event_id": "evt-mg-1",
                    "event_type": "PR_BOUND",
                    "work_item_id": "AID-2027-998",
                    "claim_ref_sha": claim_sha,
                    "related_pr": 500,
                }
            ]
        }
        # Raw merge_group queue ref must stay fail-closed.
        ctx_queue = RollupInheritanceContext(
            repository="oahcom/AiMemoryBrainArchitecture",
            pull_request=600,
            pull_request_head_ref=queue_ref,
            event_records=events,
            event_matches_identity_fn=lambda _ev, _claim: True,
            incomplete_cls=RuntimeError,
            pr_states={400: "CLOSED", 500: "CLOSED", 600: "OPEN"},
            branch_prs={"feat/legacy-src": 400},
            open_pr_work_items={600: {"AID-2027-998"}},
        )
        ok_queue, _ = ctx_queue.try_inherit("AID-2027-998", record, claim_sha)
        self.assertFalse(ok_queue)

        # Resolved original PR head.ref from pr_context activates valid inheritance.
        ctx_resolved = RollupInheritanceContext(
            repository="oahcom/AiMemoryBrainArchitecture",
            pull_request=600,
            pull_request_head_ref=resolved["PR_HEAD_REF"],
            event_records=events,
            event_matches_identity_fn=lambda _ev, _claim: True,
            incomplete_cls=RuntimeError,
            pr_states={400: "CLOSED", 500: "CLOSED", 600: "OPEN"},
            branch_prs={"feat/legacy-src": 400},
            open_pr_work_items={600: {"AID-2027-998"}},
        )
        ok_resolved, _ = ctx_resolved.try_inherit("AID-2027-998", record, claim_sha)
        self.assertTrue(ok_resolved)


    def test_historical_b_row_owner_and_repository_identity_fail_closed(self) -> None:
        """Historical B row must match A claim owner PR (CLOSED) and repository."""
        from work_item_rollup_inheritance import RollupInheritanceContext
        claim_sha = "c" * 40
        record = {
            "work_item_id": "AID-2027-998",
            "status": "CLAIMED",
            "claim": {"pull_request_number": 300},
        }
        ctx = RollupInheritanceContext(
            repository="oahcom/AiMemoryBrainArchitecture",
            pull_request=500,
            pull_request_head_ref="rollup/2026-12-14-batch",
            event_records={},
            event_matches_identity_fn=lambda _ev, _claim: True,
            incomplete_cls=RuntimeError,
            pr_states={300: "CLOSED", 400: "MERGED", 401: "CLOSED", 500: "OPEN"},
            open_pr_work_items={500: {"AID-2027-998"}},
        )
        # Historical B row owned by another MERGED PR (#400) must fail closed.
        b_merged_other = {
            "work_item_id": "AID-2027-998",
            "status": "CLAIMED",
            "pull_request": 400,
            "repository": "oahcom/AiMemoryBrainArchitecture",
            "reservation": {"ref": "refs/heads/work-item-registry"},
        }
        self.assertFalse(ctx.try_inherit("AID-2027-998", record, claim_sha, b_row=b_merged_other)[0])
        # Historical B row owned by another CLOSED PR (#401) must fail closed.
        b_closed_other = dict(b_merged_other, pull_request=401)
        self.assertFalse(ctx.try_inherit("AID-2027-998", record, claim_sha, b_row=b_closed_other)[0])
        # Cross-repository historical B row must fail closed.
        b_cross_repo = dict(b_merged_other, pull_request=300, repository="other/repo")
        self.assertFalse(ctx.try_inherit("AID-2027-998", record, claim_sha, b_row=b_cross_repo)[0])
        # Non-projection historical B row with null owner must fail closed.
        b_null_owner = dict(b_merged_other, pull_request=None)
        self.assertFalse(ctx.try_inherit("AID-2027-998", record, claim_sha, b_row=b_null_owner)[0])
        # Matching CLOSED owner (#300) in same repo is authorised.
        b_matching = dict(b_merged_other, pull_request=300)
        self.assertTrue(ctx.try_inherit("AID-2027-998", record, claim_sha, b_row=b_matching)[0])

    def test_historical_b_row_duplicate_pr_bound_fails_closed(self) -> None:
        """Historical B row with conflicting duplicate PR_BOUND events must fail closed."""
        from work_item_rollup_inheritance import RollupInheritanceContext
        claim_sha = "d" * 40
        record = {
            "work_item_id": "AID-2027-998",
            "status": "CLAIMED",
            "claim": {"pull_request_number": 300},
        }
        b_matching = {
            "work_item_id": "AID-2027-998",
            "status": "CLAIMED",
            "pull_request": 300,
            "repository": "oahcom/AiMemoryBrainArchitecture",
            "reservation": {"ref": "refs/heads/work-item-registry"},
        }
        events = {
            "AID-2027-998": [
                {
                    "event_id": "evt-1",
                    "event_type": "PR_BOUND",
                    "work_item_id": "AID-2027-998",
                    "claim_ref_sha": claim_sha,
                    "related_pr": 500,
                },
                {
                    "event_id": "evt-2",
                    "event_type": "PR_BOUND",
                    "work_item_id": "AID-2027-998",
                    "claim_ref_sha": claim_sha,
                    "related_pr": 501,
                },
            ]
        }
        ctx = RollupInheritanceContext(
            repository="oahcom/AiMemoryBrainArchitecture",
            pull_request=500,
            pull_request_head_ref="rollup/2026-12-14-batch",
            event_records=events,
            event_matches_identity_fn=lambda _ev, _claim: True,
            incomplete_cls=RuntimeError,
            pr_states={300: "CLOSED", 500: "OPEN", 501: "OPEN"},
            open_pr_work_items={500: {"AID-2027-998"}},
        )
        ok, reason = ctx.try_inherit("AID-2027-998", record, claim_sha, b_row=b_matching)
        self.assertFalse(ok)
        self.assertIsNotNone(reason)

    def test_try_inherit_memoization_cache_hit(self) -> None:
        """Repeated try_inherit calls with the same key hit the instance memoization cache."""
        from work_item_rollup_inheritance import RollupInheritanceContext
        claim_sha = "e" * 40
        record = {
            "work_item_id": "AID-2027-998",
            "status": "CLAIMED",
            "claim": {"pull_request_number": 300},
        }
        ctx = RollupInheritanceContext(
            repository="oahcom/AiMemoryBrainArchitecture",
            pull_request=500,
            pull_request_head_ref="rollup/2026-12-14-batch",
            event_records={},
            event_matches_identity_fn=lambda _ev, _claim: True,
            incomplete_cls=RuntimeError,
            pr_states={300: "CLOSED", 500: "OPEN"},
            open_pr_work_items={500: {"AID-2027-998"}},
        )
        orig_pr_state = ctx.pr_state
        pr_state_calls = 0

        def counting_pr_state(pr: int, repo: str | None) -> str:
            nonlocal pr_state_calls
            pr_state_calls += 1
            return orig_pr_state(pr, repo)

        ctx.pr_state = counting_pr_state  # type: ignore[method-assign]
        ok1, reason1 = ctx.try_inherit("AID-2027-998", record, claim_sha)
        calls_after_first = pr_state_calls
        ok2, reason2 = ctx.try_inherit("AID-2027-998", record, claim_sha)
        self.assertTrue(ok1)
        self.assertTrue(ok2)
        self.assertEqual(reason1, reason2)
        self.assertGreater(calls_after_first, 0)
        self.assertEqual(pr_state_calls, calls_after_first)

    def test_legacy_claim_with_merged_and_later_unmerged_closed_pr_on_same_branch_fails_closed(self) -> None:
        """Legacy claim without pull_request_number fails closed when same branch has earlier MERGED + later CLOSED PR."""
        from work_item_rollup_inheritance import RollupInheritanceContext

        class TestIncomplete(RuntimeError):
            pass

        claim_sha = "f" * 40
        record = {
            "work_item_id": "AID-2027-998",
            "status": "CLAIMED",
            "claim": {"source_branch": "feat/reused-legacy-branch"},
        }
        ctx = RollupInheritanceContext(
            repository="oahcom/AiMemoryBrainArchitecture",
            pull_request=500,
            pull_request_head_ref="rollup/2026-12-15-batch",
            event_records={},
            event_matches_identity_fn=lambda _ev, _claim: True,
            incomplete_cls=TestIncomplete,
            pr_states={300: "MERGED", 400: "CLOSED", 500: "OPEN"},
            branch_prs={
                "feat/reused-legacy-branch": [
                    {"number": 300, "state": "closed", "merged_at": "2026-12-10T00:00:00Z"},
                    {"number": 400, "state": "closed", "merged_at": None},
                ]
            },
            open_pr_work_items={500: {"AID-2027-998"}},
        )
        with self.assertRaises(TestIncomplete) as err:
            ctx.try_inherit("AID-2027-998", record, claim_sha)
        self.assertIn("multiple closed pull requests", str(err.exception))
        self.assertIn("300, 400", str(err.exception))
