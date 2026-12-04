#!/usr/bin/env python3
"""Unit tests for scripts/ci/release_train.py (#2691, #2697, #2698)."""
from __future__ import annotations

import json
import unittest
from datetime import datetime, timezone

from scripts.ci.release_train import (
    CandidatePR,
    READY_LABEL,
    REQUIRED_CHECKS,
    bisect_batch,
    daily_release_branches,
    daily_release_tag,
    evaluate_checks,
    format_release_notes,
    select_eligible_prs,
    verify_review_evidence,
    wait_for_required_checks,
)


def _ev_comment(sha: str, w: str = "s-worker", r1: str = "s-rev1", r2: str = "s-rev2", v: str = "APPROVE_2X") -> str:
    payload = json.dumps({"head_sha": sha, "worker_session": w, "reviewer_1": r1, "reviewer_2": r2, "verdict": v})
    return f"Review complete\n<!-- AIMBA_REVIEW_EVIDENCE: {payload} -->"


class ReleaseTrainTests(unittest.TestCase):
    def test_daily_release_branches_and_tag_cst_year_rollover(self) -> None:
        dt = datetime(2026, 12, 31, 14, 0, 0, tzinfo=timezone.utc)
        today, nxt = daily_release_branches(dt)
        self.assertEqual(today, "release/2026-12-31")
        self.assertEqual(nxt, "release/2027-01-01")
        self.assertEqual(daily_release_tag(dt), "v2026.12.31")

    def test_verify_review_evidence_accepts_distinct_3_sessions_and_rejects_self_review_or_stale_sha(self) -> None:
        ok, _ = verify_review_evidence([_ev_comment("abcdef123456")], "abcdef1234567890")
        self.assertTrue(ok)

        # Self-review (worker == reviewer_1) must fail
        ok_self, reason_self = verify_review_evidence([_ev_comment("abcdef123456", w="s1", r1="s1", r2="s2")], "abcdef123456")
        self.assertFalse(ok_self)
        self.assertIn("distinct", reason_self)

        # Stale SHA must fail
        ok_stale, _ = verify_review_evidence([_ev_comment("0000000000001111")], "0000000000002222")
        self.assertFalse(ok_stale)

    def test_select_eligible_prs_enforces_review_evidence_and_sorts_oldest_first(self) -> None:
        all_green = {n: "success" for n in REQUIRED_CHECKS}
        prs = [
            CandidatePR(102, "newer ok", "2222222222222222", "2026-12-04T02:00:00Z", False, [READY_LABEL], all_green, [_ev_comment("2222222222222222")]),
            CandidatePR(101, "older ok", "1111111111111111", "2026-12-04T01:00:00Z", False, [READY_LABEL], all_green, [_ev_comment("1111111111111111")]),
            CandidatePR(103, "no evidence", "3333333333333333", "2026-12-04T00:30:00Z", False, [READY_LABEL], all_green, []),
        ]
        eligible, skipped = select_eligible_prs(prs, require_review_evidence=True)
        self.assertEqual([p.number for p in eligible], [101, 102])
        self.assertEqual([n for n, _ in skipped], [103])

    def test_bisect_batch_fast_path_and_single_bad_pr_isolation(self) -> None:
        # Fast path: all 4 healthy -> 1 test call total
        calls = {"n": 0}

        def all_ok(subset):
            calls["n"] += 1
            return True, []

        ok_items, bad_items = bisect_batch([1, 2, 3, 4], all_ok)
        self.assertEqual(ok_items, [1, 2, 3, 4])
        self.assertEqual(bad_items, [])
        self.assertEqual(calls["n"], 1)

        # Single bad PR (#3) inside batch [1, 2, 3, 4] -> isolates #3 and keeps [1, 2, 4]
        def pr3_fails(subset):
            if 3 in subset:
                return False, ["rt-gates:failure"]
            return True, []

        ok2, bad2 = bisect_batch([1, 2, 3, 4], pr3_fails)
        self.assertEqual(ok2, [1, 2, 4])
        self.assertEqual([b for b, _ in bad2], [3])

    def test_format_release_notes_includes_accepted_ejected_and_branches(self) -> None:
        notes = format_release_notes(
            tag="v2026.12.04",
            today_branch="release/2026-12-04",
            next_branch="release/2026-12-05",
            main_before="aaaaaaaaaaaa1111",
            main_after="bbbbbbbbbbbb2222",
            accepted=[2680, 2684],
            ejected=[{"number": 2685, "reason": "rt-gates:failure"}],
            skipped=[(2686, "missing valid AIMBA_REVIEW_EVIDENCE")],
        )
        self.assertIn("v2026.12.04", notes)
        self.assertIn("#2680", notes)
        self.assertIn("#2685", notes)
        self.assertIn("release/2026-12-05", notes)

    def test_evaluate_checks_and_polling_timeout(self) -> None:
        runs = [{"name": n, "status": "completed", "conclusion": "success", "app": {"id": 15368}} for n in REQUIRED_CHECKS]
        self.assertEqual(evaluate_checks(runs), ("SUCCESS", []))
        now = {"t": 0.0}
        ok, details = wait_for_required_checks(
            lambda _s: [],
            "abc",
            timeout_seconds=15,
            poll_interval_seconds=10,
            sleep_fn=lambda s: now.__setitem__("t", now["t"] + s),
            clock_fn=lambda: now["t"],
        )
        self.assertFalse(ok)
        self.assertTrue(any("timeout" in d for d in details))

    def test_ejected_label_is_blocked_and_required_checks_match_config(self) -> None:
        from pathlib import Path
        from scripts.ci.release_train import BLOCKING_LABELS, EJECTED_LABEL, load_required_checks

        self.assertIn(EJECTED_LABEL, BLOCKING_LABELS)
        checks = load_required_checks(Path(__file__).resolve().parents[2])
        self.assertEqual(len(checks), 6)
        self.assertIn("Test reachability", checks)
        pr_ejected = CandidatePR(
            number=999,
            title="ejected pr",
            head_sha="a" * 40,
            created_at="2026-12-04T00:00:00Z",
            is_draft=False,
            labels=[EJECTED_LABEL],
            checks={c: "success" for c in checks},
            comments=[],
        )
        eligible, skipped = select_eligible_prs([pr_ejected], required=checks)
        self.assertEqual(eligible, [])
        self.assertEqual(skipped[0][0], 999)
        self.assertIn(EJECTED_LABEL, skipped[0][1])

    def test_wait_for_required_checks_accepts_custom_required_and_git_remote_uses_env(self) -> None:
        from unittest import mock
        from scripts.ci.release_train import GitHubCLI, wait_for_required_checks

        runs = [{"name": "custom-gate", "status": "completed", "conclusion": "success", "app": {"id": 15368}}]
        ok, failed = wait_for_required_checks(
            lambda _sha: runs,
            "a" * 40,
            required=("custom-gate",),
            timeout_seconds=10,
            sleep_fn=lambda _: None,
        )
        self.assertTrue(ok)
        self.assertEqual(failed, [])

        gh = GitHubCLI("oahcom/AiMemoryBrainArchitecture")
        captured: dict = {}

        def fake_run(cmd, **kwargs):
            captured["cmd"] = cmd
            captured["env"] = kwargs.get("env") or {}
            return mock.Mock(returncode=0, stdout="", stderr="")

        with mock.patch.dict("os.environ", {"GH_TOKEN": "secret-token-xyz"}, clear=False):
            with mock.patch("scripts.ci.release_train.subprocess.run", side_effect=fake_run):
                gh._git_remote(["fetch", "origin", "main"])
        # Token must NEVER appear in argv (/proc/<pid>/cmdline)
        self.assertFalse(any("secret-token-xyz" in str(a) or "AUTHORIZATION:" in str(a) for a in captured["cmd"]))
        self.assertEqual(captured["env"].get("GIT_CONFIG_COUNT"), "2")
        self.assertIn("AUTHORIZATION: basic ", captured["env"].get("GIT_CONFIG_VALUE_1", ""))

    def test_evaluate_checks_ignores_spoofed_app_id_and_checkpoint_roundtrip(self) -> None:
        import tempfile
        from pathlib import Path
        from scripts.ci.release_train import (
            _clear_tx_checkpoint,
            _load_tx_checkpoint,
            _write_tx_checkpoint,
            evaluate_checks,
        )

        spoofed = [{"name": "rust-workspace-test", "status": "completed", "conclusion": "success", "app": {"id": 99999}}]
        state, missing = evaluate_checks(spoofed, required=("rust-workspace-test",))
        self.assertEqual(state, "PENDING")
        self.assertEqual(missing, ["rust-workspace-test:missing"])

        real = [{"name": "rust-workspace-test", "status": "completed", "conclusion": "success", "app": {"id": 15368}}]
        state2, missing2 = evaluate_checks(real, required=("rust-workspace-test",))
        self.assertEqual(state2, "SUCCESS")
        self.assertEqual(missing2, [])

        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "train.lock"
            _write_tx_checkpoint(lp, {"target_sha": "abc123", "main_before": "def456"})
            loaded = _load_tx_checkpoint(lp)
            self.assertEqual(loaded["target_sha"], "abc123")
            _clear_tx_checkpoint(lp)
            self.assertIsNone(_load_tx_checkpoint(lp))


    def test_evaluate_checks_rejects_missing_app_id(self) -> None:
        missing_app = [{"name": "rust-workspace-test", "status": "completed", "conclusion": "success"}]
        state, missing = evaluate_checks(missing_app, required=("rust-workspace-test",))
        self.assertEqual(state, "PENDING")
        self.assertEqual(missing, ["rust-workspace-test:missing"])

    def test_select_eligible_prs_enforces_review_evidence_by_default(self) -> None:
        all_green = {n: "success" for n in REQUIRED_CHECKS}
        pr_no_ev = CandidatePR(201, "no ev", "a" * 40, "2026-12-04T00:00:00Z", False, [], all_green, [])
        eligible, skipped = select_eligible_prs([pr_no_ev])
        self.assertEqual(eligible, [])
        self.assertEqual(skipped[0][0], 201)

    def test_create_github_release_is_idempotent_on_same_target_sha(self) -> None:
        from unittest import mock
        from scripts.ci.release_train import GitHubCLI

        gh = GitHubCLI("oahcom/AiMemoryBrainArchitecture")
        target = "a" * 40

        def fake_subproc(cmd, **kwargs):
            if cmd[:2] == ["gh", "api"] and "git/ref/tags/v2026.12.04" in cmd[2]:
                return mock.Mock(returncode=0, stdout=json.dumps({"object": {"type": "commit", "sha": target}}), stderr="")
            if cmd[:3] == ["gh", "release", "view"]:
                return mock.Mock(returncode=0, stdout="{}", stderr="")
            raise AssertionError(f"Unexpected subprocess call: {cmd}")

        with mock.patch("scripts.ci.release_train.subprocess.run", side_effect=fake_subproc):
            tag = gh.create_github_release("v2026.12.04", target, "notes")
        self.assertEqual(tag, "v2026.12.04")

    def test_lock_age_preserved_across_o_rdwr_contention(self) -> None:
        import os, tempfile, time
        from pathlib import Path
        from scripts.ci.release_train import _open_lock_file, _read_lock_hold_age, _write_lock_metadata

        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "train.lock"
            fd1 = _open_lock_file(lp)
            old_ts = time.time() - 6000
            _write_lock_metadata(fd1, acquired_at=old_ts)
            # Second opener (watchdog) must NOT truncate or reset acquired_at
            fd2 = _open_lock_file(lp)
            age = _read_lock_hold_age(lp)
            os.close(fd2)
            os.close(fd1)
            self.assertGreater(age, 5400)

    def test_r7_01_end_to_end_review_evidence_provenance_all_7_negative_cases(self) -> None:
        import hashlib, sqlite3, tempfile
        from pathlib import Path
        from scripts.ci.release_train import make_sqlite_session_verifier

        w_id = "11111111-1111-4111-8111-111111111111"
        r1_id = "22222222-2222-4222-8222-222222222222"
        r2_id = "33333333-3333-4333-8333-333333333333"
        fake_w = "99999999-9999-4999-8999-999999999999"
        head = "abcdef1234567890abcdef1234567890abcdef12"

        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            db = tdir / "work-items.sqlite3"
            r1_file = tdir / "r1.md"
            r2_file = tdir / "r2.md"
            rej_file = tdir / "rej.md"
            r1_file.write_text("Review 1 complete.\nVerdict: APPROVE", encoding="utf-8")
            r2_file.write_text("Review 2 independent pass.\nVerdict: APPROVE", encoding="utf-8")
            rej_file.write_text("Found blocker.\nVerdict: REJECT", encoding="utf-8")
            h1 = hashlib.sha256(r1_file.read_bytes()).hexdigest()
            h2 = hashlib.sha256(r2_file.read_bytes()).hexdigest()
            h_rej = hashlib.sha256(rej_file.read_bytes()).hexdigest()

            def init_db():
                if db.exists():
                    db.unlink()
                con = sqlite3.connect(db)
                con.execute(
                    "CREATE TABLE chatgpt_jobs (conversation_id TEXT, operation TEXT, status TEXT, arguments_json TEXT, result_json TEXT)"
                )
                return con

            # Positive baseline: all 3 real sessions, cold-start session.create, distinct captured APPROVE replies bound to head
            con = init_db()
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', '{}', '{}')", (w_id,))
            for sid, ap, h in ((r1_id, str(r1_file), h1), (r2_id, str(r2_file), h2)):
                con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}')", (sid,))
                con.execute(
                    "INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)",
                    (sid, json.dumps({"prompt": f"Audit head {head[:12]}"}), json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h, "archive_path": ap})),
                )
            con.commit()
            con.close()
            verifier = make_sqlite_session_verifier(db)

            ok, reason = verify_review_evidence([_ev_comment(head, w=w_id, r1=r1_id, r2=r2_id)], head, session_verifier=verifier)
            self.assertTrue(ok, reason)

            # Negative 1: fabricated worker UUID
            ok1, _ = verify_review_evidence([_ev_comment(head, w=fake_w, r1=r1_id, r2=r2_id)], head, session_verifier=verifier)
            self.assertFalse(ok1)

            # Negative 7: malicious short SHA prefix (< 12 hex chars)
            ok7, _ = verify_review_evidence([_ev_comment("a", w=w_id, r1=r1_id, r2=r2_id)], head, session_verifier=verifier)
            self.assertFalse(ok7)

            # Negative 2: reviewer has input but no captured durable reply
            con = init_db()
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', '{}', '{}')", (w_id,))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}')", (r1_id,))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)", (r1_id, json.dumps({"prompt": head[:12]}), json.dumps({"reply_state": "empty", "receipt_durable": False})))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}')", (r2_id,))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)", (r2_id, json.dumps({"prompt": head[:12]}), json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h2, "archive_path": str(r2_file)})))
            con.commit(); con.close()
            ok2, _ = verify_review_evidence([_ev_comment(head, w=w_id, r1=r1_id, r2=r2_id)], head, session_verifier=verifier)
            self.assertFalse(ok2)

            # Negative 3: duplicated single review output (identical reply_sha256)
            con = init_db()
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', '{}', '{}')", (w_id,))
            for sid in (r1_id, r2_id):
                con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}')", (sid,))
                con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)", (sid, json.dumps({"prompt": head[:12]}), json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h1, "archive_path": str(r1_file)})))
            con.commit(); con.close()
            ok3, _ = verify_review_evidence([_ev_comment(head, w=w_id, r1=r1_id, r2=r2_id)], head, session_verifier=verifier)
            self.assertFalse(ok3)

            # Negative 4: different SHA mixed in reviewer prompt (or cross-row splicing)
            con = init_db()
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', '{}', '{}')", (w_id,))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', ?, '{}')", (r1_id, json.dumps({"prompt": head})))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)", (r1_id, json.dumps({"prompt": "other sha 000000000000"}), json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h1, "archive_path": str(r1_file)})))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}')", (r2_id,))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)", (r2_id, json.dumps({"prompt": head[:12]}), json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h2, "archive_path": str(r2_file)})))
            con.commit(); con.close()
            ok4, _ = verify_review_evidence([_ev_comment(head, w=w_id, r1=r1_id, r2=r2_id)], head, session_verifier=verifier)
            self.assertFalse(ok4)

            # Negative 5: missing cold-start session.create for reviewer_2
            con = init_db()
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', '{}', '{}')", (w_id,))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}')", (r1_id,))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)", (r1_id, json.dumps({"prompt": head[:12]}), json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h1, "archive_path": str(r1_file)})))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)", (r2_id, json.dumps({"prompt": head[:12]}), json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h2, "archive_path": str(r2_file)})))
            con.commit(); con.close()
            ok5, _ = verify_review_evidence([_ev_comment(head, w=w_id, r1=r1_id, r2=r2_id)], head, session_verifier=verifier)
            self.assertFalse(ok5)

            # Negative 6: APPROVE_2X in PR comment when archived reviewer reply actually says REJECT
            con = init_db()
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', '{}', '{}')", (w_id,))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}')", (r1_id,))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)", (r1_id, json.dumps({"prompt": head[:12]}), json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h1, "archive_path": str(r1_file)})))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}')", (r2_id,))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)", (r2_id, json.dumps({"prompt": head[:12]}), json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h_rej, "archive_path": str(rej_file)})))
            con.commit(); con.close()
            ok6, _ = verify_review_evidence([_ev_comment(head, w=w_id, r1=r1_id, r2=r2_id)], head, session_verifier=verifier)
            self.assertFalse(ok6)

    def test_write_tx_checkpoint_enforces_file_fsync_replace_dir_fsync_order(self) -> None:
        import os, tempfile
        from pathlib import Path
        from unittest import mock
        from scripts.ci.release_train import _write_tx_checkpoint

        events: list[str] = []
        real_fsync = os.fsync
        real_replace = os.replace

        def track_fsync(fd):
            events.append("fsync")
            return real_fsync(fd)

        def track_replace(src, dst):
            events.append("replace")
            return real_replace(src, dst)

        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "train.lock"
            with mock.patch("scripts.ci.release_train.os.fsync", side_effect=track_fsync),                  mock.patch("scripts.ci.release_train.os.replace", side_effect=track_replace):
                _write_tx_checkpoint(lp, {"target_sha": "abc1234", "main_before": "def5678"})
        self.assertEqual(events, ["fsync", "replace", "fsync"])

    def test_evaluate_checks_picks_newest_run_in_descending_api_order(self) -> None:
        # GitHub Check Runs API returns newest first; older SUCCESS must NEVER overwrite newer FAILURE or IN_PROGRESS
        newer_fail_older_ok = [
            {"id": 200, "name": "rust-workspace-test", "status": "completed", "conclusion": "failure", "created_at": "2026-12-04T12:00:00Z", "app": {"id": 15368}},
            {"id": 100, "name": "rust-workspace-test", "status": "completed", "conclusion": "success", "created_at": "2026-12-04T11:00:00Z", "app": {"id": 15368}},
        ]
        state1, _ = evaluate_checks(newer_fail_older_ok, required=("rust-workspace-test",))
        self.assertEqual(state1, "FAILURE")

        newer_pending_older_ok = [
            {"id": 201, "name": "rust-workspace-test", "status": "in_progress", "conclusion": None, "created_at": "2026-12-04T12:05:00Z", "app": {"id": 15368}},
            {"id": 100, "name": "rust-workspace-test", "status": "completed", "conclusion": "success", "created_at": "2026-12-04T11:00:00Z", "app": {"id": 15368}},
        ]
        state2, _ = evaluate_checks(newer_pending_older_ok, required=("rust-workspace-test",))
        self.assertEqual(state2, "PENDING")

        newer_ok_older_fail = [
            {"id": 202, "name": "rust-workspace-test", "status": "completed", "conclusion": "success", "created_at": "2026-12-04T12:10:00Z", "app": {"id": 15368}},
            {"id": 100, "name": "rust-workspace-test", "status": "completed", "conclusion": "failure", "created_at": "2026-12-04T11:00:00Z", "app": {"id": 15368}},
        ]
        state3, _ = evaluate_checks(newer_ok_older_fail, required=("rust-workspace-test",))
        self.assertEqual(state3, "SUCCESS")


    def test_r8_strict_verdict_parser_rejects_negation_ambiguity_and_conflicts(self) -> None:
        from scripts.ci.release_train import parse_strict_final_verdict

        for good in (
            "All 6 dimensions pass.\n\n### 最终裁决\n**APPROVE**\n",
            "Summary ok.\nVerdict: APPROVE",
            "Summary ok.\n最终裁决：APPROVE",
            '{"verdict": "APPROVE"}',
        ):
            ok, reason = parse_strict_final_verdict(good)
            self.assertTrue(ok, f"Expected PASS for {good!r}, got {reason}")

        for bad in (
            "I cannot APPROVE this PR due to missing tests.",
            "Do not APPROVE yet.",
            "Verdict: cannot APPROVE",
            "最终裁决：不予 APPROVE",
            "Verdict: APPROVE with minor changes",
            "Verdict: APPROVE / ACCEPT_WITH_CHANGES / REJECT",
            "Verdict: ACCEPT_WITH_CHANGES",
            "Verdict: REJECT\nVerdict: APPROVE",
            "Looks good to me, no issues found.",
            "",
        ):
            ok, reason = parse_strict_final_verdict(bad)
            self.assertFalse(ok, f"Expected FAIL for {bad!r}, got PASS")

    def test_r8_missing_raw_reply_fails_closed_and_verified_sources_pass(self) -> None:
        import hashlib, json, sqlite3, tempfile
        from pathlib import Path
        from scripts.ci.release_train import make_sqlite_session_verifier

        head = "abcdef1234567890abcdef1234567890abcdef12"
        w_id = "11111111-1111-4111-8111-111111111111"
        r1_id = "22222222-2222-4222-8222-222222222222"
        r2_id = "33333333-3333-4333-8333-333333333333"
        r1_text = "Reviewer 1 independent audit.\n最终裁决：APPROVE\n"
        r2_text = "Reviewer 2 independent audit.\nVerdict: APPROVE\n"
        neg_text = "I cannot APPROVE this PR until fixed.\n"
        h1 = hashlib.sha256(r1_text.encode("utf-8")).hexdigest()
        h2 = hashlib.sha256(r2_text.encode("utf-8")).hexdigest()
        h_neg = hashlib.sha256(neg_text.encode("utf-8")).hexdigest()

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            db = root / "work-items.sqlite3"
            con = sqlite3.connect(str(db))
            con.execute(
                "CREATE TABLE chatgpt_jobs (conversation_id TEXT, operation TEXT, status TEXT, arguments_json TEXT, result_json TEXT)"
            )
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', '{}', '{}')", (w_id,))
            for sid, h in ((r1_id, h1), (r2_id, h2)):
                con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}')", (sid,))
                con.execute(
                    "INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)",
                    (sid, json.dumps({"prompt": f"Audit {head[:12]}"}), json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h})),
                )
            con.commit()
            con.close()
            verifier = make_sqlite_session_verifier(db)

            ok_missing, reason_missing = verify_review_evidence([_ev_comment(head, w=w_id, r1=r1_id, r2=r2_id)], head, session_verifier=verifier)
            self.assertFalse(ok_missing)
            self.assertIn("missing verifiable raw reply", reason_missing)

            tampered_ev = "<!-- AIMBA_REVIEW_EVIDENCE: " + json.dumps({
                "head_sha": head, "worker_session": w_id, "reviewer_1": r1_id, "reviewer_2": r2_id,
                "verdict": "APPROVE_2X", "reviewer_1_reply": "Verdict: APPROVE", "reviewer_2_reply": r2_text,
            }) + " -->"
            ok_tampered, _ = verify_review_evidence([tampered_ev], head, session_verifier=verifier)
            self.assertFalse(ok_tampered)

            valid_inline_ev = "<!-- AIMBA_REVIEW_EVIDENCE: " + json.dumps({
                "head_sha": head, "worker_session": w_id, "reviewer_1": r1_id, "reviewer_2": r2_id,
                "verdict": "APPROVE_2X", "reviewer_1_reply": r1_text, "reviewer_2_reply": r2_text,
            }) + " -->"
            ok_inline, reason_inline = verify_review_evidence([valid_inline_ev], head, session_verifier=verifier)
            self.assertTrue(ok_inline, reason_inline)

            conv_dir = root / "chatgpt-session-ops" / "logs" / "conversations"
            conv_dir.mkdir(parents=True, exist_ok=True)
            (conv_dir / f"{r1_id}.jsonl").write_text(json.dumps({"reply": r1_text, "reply_sha256": h1}) + "\n", encoding="utf-8")
            (conv_dir / f"{r2_id}.jsonl").write_text(json.dumps({"reply": r2_text, "reply_sha256": h2}) + "\n", encoding="utf-8")
            ok_jsonl, reason_jsonl = verify_review_evidence([_ev_comment(head, w=w_id, r1=r1_id, r2=r2_id)], head, session_verifier=verifier)
            self.assertTrue(ok_jsonl, reason_jsonl)

            con = sqlite3.connect(str(db))
            con.execute("UPDATE chatgpt_jobs SET result_json = ? WHERE conversation_id = ? AND operation = 'session.send'",
                        (json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h_neg}), r2_id))
            con.commit()
            con.close()
            (conv_dir / f"{r2_id}.jsonl").write_text(json.dumps({"reply": neg_text, "reply_sha256": h_neg}) + "\n", encoding="utf-8")
            ok_neg, _ = verify_review_evidence([_ev_comment(head, w=w_id, r1=r1_id, r2=r2_id)], head, session_verifier=verifier)
            self.assertFalse(ok_neg)

    def test_r9_global_conflict_code_fence_and_latest_turn_and_mandatory_session_db(self) -> None:
        import hashlib, json, os, sqlite3, tempfile
        from pathlib import Path
        from unittest import mock
        from scripts.ci.release_train import (
            make_sqlite_session_verifier,
            parse_strict_final_verdict,
            run_release_train,
        )

        # P1-01: global conflict phrases & code-fenced fake APPROVE must all FAIL
        for bad in (
            "I cannot APPROVE this PR.\nVerdict: APPROVE",
            "Note: ACCEPT_WITH_CHANGES required.\nVerdict: APPROVE",
            "```text\nVerdict: APPROVE\n```\n",
            "结论：REJECT\n最终裁决：APPROVE",
            "审查发现硬伤，不予批准。\nAPPROVE",
        ):
            ok, _ = parse_strict_final_verdict(bad)
            self.assertFalse(ok, f"Expected FAIL for {bad!r}")

        # Code-quoted discussion of REJECT alongside clean final APPROVE must still PASS
        ok_quoted, reason_quoted = parse_strict_final_verdict(
            "Verified parser blocks `REJECT` and `ACCEPT_WITH_CHANGES`.\n\n最终裁决：APPROVE\n"
        )
        self.assertTrue(ok_quoted, reason_quoted)

        # P1-02: strict release mode with missing or nonexistent session_db MUST fail closed
        with tempfile.TemporaryDirectory() as td:
            lp = str(Path(td) / "train.lock")
            with mock.patch("scripts.ci.release_train.GitHubCLI") as mock_gh:
                mock_gh.return_value.list_ready_prs.return_value = []
                with self.assertRaises(RuntimeError):
                    run_release_train("oahcom/AiMemoryBrainArchitecture", dry_run=True, lock_file=lp, require_review_evidence=True, session_db=None)
                with self.assertRaises(RuntimeError):
                    run_release_train("oahcom/AiMemoryBrainArchitecture", dry_run=True, lock_file=lp, require_review_evidence=True, session_db=str(Path(td) / "missing.sqlite3"))

        # P2-01 & P2-02: historical APPROVE must NOT override newer REJECT; unreadable archive fails closed cleanly
        head = "abcdef1234567890abcdef1234567890abcdef12"
        w_id = "11111111-1111-4111-8111-111111111111"
        r1_id = "22222222-2222-4222-8222-222222222222"
        r2_id = "33333333-3333-4333-8333-333333333333"
        r1_ok = "Reviewer 1 pass.\nVerdict: APPROVE\n"
        r2_old_ok = "Reviewer 2 initial pass.\nVerdict: APPROVE\n"
        r2_new_rej = "Reviewer 2 follow-up blocker.\nVerdict: REJECT\n"
        h1 = hashlib.sha256(r1_ok.encode("utf-8")).hexdigest()
        h2_old = hashlib.sha256(r2_old_ok.encode("utf-8")).hexdigest()
        h2_new = hashlib.sha256(r2_new_rej.encode("utf-8")).hexdigest()

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            db = root / "work-items.sqlite3"
            f1 = root / "r1.md"; f1.write_text(r1_ok, encoding="utf-8")
            f2_old = root / "r2_old.md"; f2_old.write_text(r2_old_ok, encoding="utf-8")
            f2_new = root / "r2_new.md"; f2_new.write_text(r2_new_rej, encoding="utf-8")

            con = sqlite3.connect(str(db))
            con.execute("CREATE TABLE chatgpt_jobs (conversation_id TEXT, operation TEXT, status TEXT, arguments_json TEXT, result_json TEXT)")
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', '{}', '{}')", (w_id,))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}')", (r1_id,))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)",
                        (r1_id, json.dumps({"prompt": f"Audit {head[:12]}"}), json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h1, "archive_path": str(f1)})))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}')", (r2_id,))
            # Older turn = APPROVE, newer turn = REJECT
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)",
                        (r2_id, json.dumps({"prompt": f"Audit {head[:12]}"}), json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h2_old, "archive_path": str(f2_old)})))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)",
                        (r2_id, json.dumps({"prompt": f"Audit {head[:12]}"}), json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h2_new, "archive_path": str(f2_new)})))
            con.commit()
            con.close()

            verifier = make_sqlite_session_verifier(db)
            ok_hist, reason_hist = verify_review_evidence([_ev_comment(head, w=w_id, r1=r1_id, r2=r2_id)], head, session_verifier=verifier)
            self.assertFalse(ok_hist, f"Older APPROVE must not override newer REJECT, got: {reason_hist}")

            # P2-02: archive read OSError returns clean Fail-Closed False
            with mock.patch.object(Path, "read_bytes", side_effect=OSError("permission denied")):
                ok_io, reason_io = verify_review_evidence([_ev_comment(head, w=w_id, r1=r1_id, r2=r2_id)], head, session_verifier=verifier)
                self.assertFalse(ok_io)
                self.assertIn("archive read error", reason_io)

    def test_r10_commonmark_tilde_and_unclosed_code_fences_cannot_spoof_approve(self) -> None:
        from scripts.ci.release_train import parse_strict_final_verdict

        # 1. Tilde fence APPROVE -> MUST FAIL
        self.assertFalse(parse_strict_final_verdict("~~~\nVerdict: APPROVE\n~~~\n")[0])
        self.assertFalse(parse_strict_final_verdict("~~~~markdown\n最终裁决：APPROVE\n~~~~\n")[0])
        # 2. Backtick fence APPROVE -> MUST FAIL
        self.assertFalse(parse_strict_final_verdict("```\nVerdict: APPROVE\n```\n")[0])
        # 3. Unclosed backtick or tilde fence APPROVE -> MUST FAIL
        self.assertFalse(parse_strict_final_verdict("```text\nVerdict: APPROVE\n")[0])
        self.assertFalse(parse_strict_final_verdict("~~~\n最终裁决：APPROVE\n")[0])
        # 4. REJECT inside tilde/backtick code block + formal APPROVE outside -> MUST PASS
        ok_code_rej, reason_code_rej = parse_strict_final_verdict(
            "Verified parser blocks:\n~~~\nVerdict: REJECT\nVerdict: ACCEPT_WITH_CHANGES\n~~~\n最终裁决：APPROVE\n"
        )
        self.assertTrue(ok_code_rej, reason_code_rej)
        # 5. Formal APPROVE outside with no conflict -> MUST PASS
        self.assertTrue(parse_strict_final_verdict("All checks passed.\nVerdict: APPROVE\n")[0])
        # 6. Chinese/English negative & conditional verdicts -> MUST FAIL
        for bad in (
            "最终裁决：有条件通过 APPROVE",
            "Verdict: APPROVE with follow-ups",
            "不能批准，建议修改后重审。\nVerdict: APPROVE",
        ):
            self.assertFalse(parse_strict_final_verdict(bad)[0], f"Expected FAIL for {bad!r}")

    def test_r11_p1_01_blockquotes_html_pre_code_and_multiline_inline_code_cannot_spoof_approve(self) -> None:
        from scripts.ci.release_train import parse_strict_final_verdict

        for spoof in (
            "> ```\n> Verdict: APPROVE\n> ```\n",
            "> ~~~\n> 最终裁决：APPROVE\n> ~~~\n",
            "> > Verdict: APPROVE\n",
            "<pre>Verdict: APPROVE</pre>",
            "<code>最终裁决：APPROVE</code>",
            "<pre>\nVerdict: APPROVE\n",
            "`prefix\nVerdict: APPROVE\nsuffix`",
            "``\n最终裁决：APPROVE\n``",
            "`unclosed\nVerdict: APPROVE\n",
        ):
            ok, _ = parse_strict_final_verdict(spoof)
            self.assertFalse(ok, f"Expected FAIL for spoofed input {spoof!r}")

        # REJECT inside HTML pre/code or blockquote + formal APPROVE outside -> PASS
        ok_quoted_rej, reason = parse_strict_final_verdict(
            "Quoted old review:\n> Verdict: REJECT\n<pre>ACCEPT_WITH_CHANGES</pre>\n最终裁决：APPROVE\n"
        )
        self.assertTrue(ok_quoted_rej, reason)

    def test_r13_p1_01_backup_approval_issue_full_provenance_and_conflict_fail_closed(self) -> None:
        import hashlib, json, sqlite3, tempfile
        from pathlib import Path
        from scripts.ci import release_approval as ra
        from scripts.ci.release_train import verify_owner_session_in_sqlite

        sha = "f0f182247e510f80538b2cc9f688e589950d3166"
        sid_b = "11111111-1111-4111-8111-111111111111"
        sid_b2 = "22222222-2222-4222-8222-222222222222"
        sid_c = "33333333-3333-4333-8333-333333333333"
        sid_rej = "44444444-4444-4444-8444-444444444444"

        reply_ok = (
            f"Owner B review passed.\nAIMBA_RELEASE_APPROVAL:\nowner: B\nrelease_sha: {sha}\n"
            f"session_id: {sid_b}\nverdict: APPROVE\nrejected_prs: none\nsummary: ok\n"
        )
        reply_rej = (
            f"Owner B blocker found.\nAIMBA_RELEASE_APPROVAL:\nowner: B\nrelease_sha: {sha}\n"
            f"session_id: {sid_rej}\nverdict: REJECT\nrejected_prs: #10\nsummary: bad\n"
        )
        reply_spoof_issue_approve_over_rej_session = (
            f"AIMBA_RELEASE_APPROVAL:\nowner: B\nrelease_sha: {sha}\n"
            f"session_id: {sid_rej}\nverdict: APPROVE\nrejected_prs: none\nsummary: spoof\n"
        )
        h_ok = hashlib.sha256(reply_ok.encode("utf-8")).hexdigest()
        h_rej = hashlib.sha256(reply_rej.encode("utf-8")).hexdigest()

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            db = root / "work-items.sqlite3"
            f_ok = root / "b_ok.md"; f_ok.write_text(reply_ok, encoding="utf-8")
            f_rej = root / "b_rej.md"; f_rej.write_text(reply_rej, encoding="utf-8")

            con = sqlite3.connect(str(db))
            con.execute("CREATE TABLE chatgpt_jobs (conversation_id TEXT, operation TEXT, status TEXT, arguments_json TEXT, result_json TEXT)")
            # Valid Owner B session
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}')", (sid_b,))
            con.execute(
                "INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)",
                (sid_b, json.dumps({"prompt": f"Role: Owner B review for {sha}"}), json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h_ok, "archive_path": str(f_ok)})),
            )
            # Owner C prompt misused for Owner B
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}')", (sid_c,))
            con.execute(
                "INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)",
                (sid_c, json.dumps({"prompt": f"Role: Owner C review for {sha}"}), json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h_ok, "archive_path": str(f_ok)})),
            )
            # Session whose real reply is REJECT
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}')", (sid_rej,))
            con.execute(
                "INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?)",
                (sid_rej, json.dumps({"prompt": f"Role: Owner B review for {sha}"}), json.dumps({"reply_state": "captured", "receipt_durable": True, "reply_sha256": h_rej, "archive_path": str(f_rej)})),
            )
            con.commit(); con.close()

            parsed_ok, _ = ra.parse_owner_approval(reply_ok, expected_owner="B", expected_sha=sha)
            assert parsed_ok is not None
            # 1. Valid Owner B session + matching SHA256 + matching prompt + matching verdict -> PASS
            self.assertTrue(verify_owner_session_in_sqlite(db, sid_b, sha, expected_owner="B", expected_approval=parsed_ok)[0])
            # 2. Wrong Owner prompt (Owner C session claimed as Owner B) -> FAIL
            parsed_c = ra.OwnerApproval(owner="B", release_sha=sha, session_id=sid_c, verdict="APPROVE")
            self.assertFalse(verify_owner_session_in_sqlite(db, sid_c, sha, expected_owner="B", expected_approval=parsed_c)[0])
            # 3. Issue comment claims APPROVE using a session whose actual archived reply is REJECT -> FAIL
            parsed_spoof, _ = ra.parse_owner_approval(reply_spoof_issue_approve_over_rej_session, expected_owner="B", expected_sha=sha)
            assert parsed_spoof is not None
            self.assertFalse(verify_owner_session_in_sqlite(db, sid_rej, sha, expected_owner="B", expected_approval=parsed_spoof)[0])
            # 4. Cross-comment/cross-session conflicting approvals (REJECT + APPROVE for Owner B) -> Fail-Closed
            dec = ra.verify_all_owner_approvals(
                ["B"],
                "A",
                [
                    ra.OwnerApproval(owner="B", release_sha=sha, session_id=sid_rej, verdict="REJECT", rejected_prs=(10,)),
                    ra.OwnerApproval(owner="B", release_sha=sha, session_id=sid_b, verdict="APPROVE"),
                    ra.OwnerApproval(owner="A", release_sha=sha, session_id=sid_b2, verdict="APPROVE"),
                ],
                expected_sha=sha,
            )
            self.assertFalse(dec.approved)
            self.assertIn("Conflicting approvals", dec.reason)

if __name__ == "__main__":
    unittest.main()
