#!/usr/bin/env python3
"""Tests for AMBA incremental Owner approval cache."""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from scripts.ci.approval_cache import (
        ApprovalCache,
        CacheKeyInputs,
        compute_cache_key,
        compute_owner_tree_fingerprint,
        compute_owner_tree_fingerprint_from_git,
        compute_shared_governance_fingerprint,
        compute_shared_governance_fingerprint_from_git,
        filter_owner_paths,
        is_owner_cacheable,
    )
    from scripts.ci.release_approval import (
        OwnerApproval,
        evaluate_owner_with_cache,
        verify_all_owner_approvals,
    )
except ImportError:
    from approval_cache import (  # type: ignore[no-redef]
        ApprovalCache,
        CacheKeyInputs,
        compute_cache_key,
        compute_owner_tree_fingerprint,
        compute_owner_tree_fingerprint_from_git,
        compute_shared_governance_fingerprint,
        compute_shared_governance_fingerprint_from_git,
        filter_owner_paths,
        is_owner_cacheable,
    )
    from release_approval import (  # type: ignore[no-redef]
        OwnerApproval,
        evaluate_owner_with_cache,
        verify_all_owner_approvals,
    )


def make_config():
    return {
        "chief_owner": "A",
        "owners": {
            "A": {
                "role": "Chief Release Owner",
                "is_chief_owner": True,
                "path_prefixes": ["scripts/"],
                "prompt_path": "prompts/a.md",
            },
            "B": {
                "role": "Domain Model Architect",
                "is_chief_owner": False,
                "path_prefixes": ["crates/b/"],
                "prompt_path": "prompts/b.md",
            },
            "C": {
                "role": "Agent Integration Architect",
                "is_chief_owner": False,
                "path_prefixes": ["crates/c/"],
                "prompt_path": "prompts/c.md",
            },
            "I": {
                "role": "Security Architect",
                "is_chief_owner": False,
                "path_prefixes": ["security/"],
                "bilateral_path_keywords": ["forget", "fence"],
                "prompt_path": "prompts/i.md",
            },
            "BRAKE_GATE": {
                "role": "BRAKE_GATE",
                "path_prefixes": [],
                "prompt_path": "prompts/brake.md",
            },
        },
    }


def make_inputs(
    owner="B",
    candidate="release/2026-12-06",
    tree="tree-b-001",
    governance="governance-001",
    policy="policy-v1",
):
    return CacheKeyInputs(
        owner_id=owner,
        release_candidate=candidate,
        base_sha_or_tree_fingerprint="base-001",
        owner_touched_files_tree_sha=tree,
        shared_governance_fingerprint=governance,
        prompt_policy_version=policy,
    )


def make_approval(
    owner="B",
    sha="a" * 40,
    session=None,
    verdict="APPROVE",
    rejected=(),
):
    return OwnerApproval(
        owner=owner,
        release_sha=sha,
        session_id=session or f"session-{owner}",
        verdict=verdict,
        rejected_prs=tuple(rejected),
        summary="Domain invariants and rollback boundaries independently verified.",
    )


def git(repo, *args):
    return subprocess.run(
        ["git", *args],
        cwd=str(repo),
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    ).stdout.strip()


class ApprovalCacheTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.config = make_config()
        self.cache_dir = self.root / "cache"
        self.cache = ApprovalCache(self.cache_dir)
        self.inputs = make_inputs()
        self.approval = make_approval()

    def tearDown(self):
        self.temp.cleanup()

    def test_01_deterministic_key_and_all_dimensions(self):
        key = compute_cache_key(self.inputs)
        self.assertEqual(key, compute_cache_key(self.inputs))
        self.assertEqual(len(key), 64)

        variants = [
            make_inputs(owner="C"),
            make_inputs(candidate="release/other"),
            make_inputs(tree="tree-b-002"),
            make_inputs(governance="governance-002"),
            make_inputs(policy="policy-v2"),
        ]
        for variant in variants:
            self.assertNotEqual(key, compute_cache_key(variant))

        with self.assertRaises(ValueError):
            compute_cache_key(make_inputs(tree="  "))

    def test_02_hit_preserves_audit_and_passes_final_gate(self):
        self.assertTrue(
            self.cache.store(self.inputs, self.approval, self.config, now=1000)
        )

        result = self.cache.lookup(
            self.inputs,
            self.config,
            "b" * 40,
            now=1001,
        )

        self.assertEqual(result.status, "HIT")
        self.assertEqual(result.original_release_sha, "a" * 40)
        self.assertEqual(result.current_release_sha, "b" * 40)
        self.assertEqual(result.approval.session_id, self.approval.session_id)
        self.assertEqual(result.approval.release_sha, "b" * 40)
        self.assertEqual(result.approval.verdict, "APPROVE")
        self.assertEqual(result.approval.rejected_prs, ())
        self.assertIn("cached_from_sha=aaaaaaaaaaaa", result.approval.summary)
        self.assertIn("cache_key=", result.approval.summary)

        decision = verify_all_owner_approvals(
            ["B", "C"],
            "A",
            [
                result.approval,
                make_approval("C", "b" * 40, "session-C"),
                make_approval("A", "b" * 40, "session-A"),
            ],
            expected_sha="b" * 40,
        )
        self.assertTrue(decision.approved, decision.reason)

    def test_03_owner_tree_modification_add_delete_rename(self):
        original = {"crates/b/model.rs": "1111"}
        modified = {"crates/b/model.rs": "2222"}
        added = {
            "crates/b/model.rs": "1111",
            "crates/b/new.rs": "3333",
        }
        deleted = {"crates/b/model.rs": None}
        renamed = {"crates/b/renamed.rs": "1111"}

        fingerprints = {
            compute_owner_tree_fingerprint(item)
            for item in (original, modified, added, deleted, renamed)
        }
        self.assertEqual(len(fingerprints), 5)

    def test_04_owner_i_bilateral_keyword_matching(self):
        paths = [
            "crates/other/forget_policy.rs",
            "crates/other/FENCE_guard.rs",
            "crates/b/model.rs",
            "security/policy.md",
        ]
        matched = filter_owner_paths(paths, "I", self.config)

        self.assertEqual(
            matched,
            (
                "crates/other/FENCE_guard.rs",
                "crates/other/forget_policy.rs",
                "security/policy.md",
            ),
        )

        original = compute_owner_tree_fingerprint({
            "crates/other/forget_policy.rs": "1111",
        })
        changed = compute_owner_tree_fingerprint({
            "crates/other/forget_policy.rs": "2222",
        })
        self.assertNotEqual(original, changed)

    def test_05_shared_governance_changes_invalidate(self):
        original = {
            "scripts/ci/config/release-owners.json": "1111",
            "prompts/b.md": "2222",
            ".ai/BASELINE_PROMPT.md": "3333",
        }
        changed_config = dict(original)
        changed_config["scripts/ci/config/release-owners.json"] = "4444"

        changed_prompt = dict(original)
        changed_prompt["prompts/b.md"] = "5555"

        changed_policy = dict(original)
        changed_policy[".ai/BASELINE_PROMPT.md"] = "6666"

        baseline = compute_shared_governance_fingerprint(original)
        self.assertNotEqual(
            baseline, compute_shared_governance_fingerprint(changed_config)
        )
        self.assertNotEqual(
            baseline, compute_shared_governance_fingerprint(changed_prompt)
        )
        self.assertNotEqual(
            baseline, compute_shared_governance_fingerprint(changed_policy)
        )

    def test_06_policy_version_change_misses(self):
        self.cache.store(self.inputs, self.approval, self.config, now=1000)
        changed = make_inputs(policy="policy-v2")
        result = self.cache.lookup(
            changed, self.config, "a" * 40, now=1001
        )
        self.assertEqual(result.status, "MISS")

    def test_07_corrupt_json_fails_closed(self):
        self.cache.store(self.inputs, self.approval, self.config, now=1000)
        path = self.cache_dir / f"{compute_cache_key(self.inputs)}.json"
        path.write_text("{invalid-json", encoding="utf-8")

        result = self.cache.lookup(
            self.inputs, self.config, "b" * 40, now=1001
        )
        self.assertEqual(result.status, "INVALID")
        self.assertIsNone(result.approval)

    def test_08_field_tampering_and_digest_mismatch(self):
        self.cache.store(self.inputs, self.approval, self.config, now=1000)
        path = self.cache_dir / f"{compute_cache_key(self.inputs)}.json"

        record = json.loads(path.read_text(encoding="utf-8"))
        record["original_release_sha"] = "f" * 40
        path.write_text(json.dumps(record), encoding="utf-8")

        result = self.cache.lookup(
            self.inputs, self.config, "b" * 40, now=1001
        )
        self.assertEqual(result.status, "INVALID")

    def test_09_hmac_mismatch_fails_closed(self):
        secure = ApprovalCache(self.cache_dir, hmac_key=b"secret-one")
        self.assertTrue(
            secure.store(self.inputs, self.approval, self.config, now=1000)
        )

        wrong_key = ApprovalCache(self.cache_dir, hmac_key=b"secret-two")
        result = wrong_key.lookup(
            self.inputs, self.config, "b" * 40, now=1001
        )
        self.assertEqual(result.status, "INVALID")

    def test_10_ttl_expiration_and_clock_rollback(self):
        self.cache.store(self.inputs, self.approval, self.config, now=1000)

        expired = self.cache.lookup(
            self.inputs, self.config, "b" * 40, now=1000 + 21601
        )
        rollback = self.cache.lookup(
            self.inputs, self.config, "b" * 40, now=999
        )

        self.assertEqual(expired.status, "EXPIRED")
        self.assertEqual(rollback.status, "EXPIRED")

    def test_11_reject_and_rejected_prs_are_never_cached(self):
        rejected = make_approval(verdict="REJECT", rejected=(101,))
        contradictory = make_approval(rejected=(101,))

        self.assertFalse(
            self.cache.store(self.inputs, rejected, self.config, now=1000)
        )
        self.assertFalse(
            self.cache.store(self.inputs, contradictory, self.config, now=1000)
        )

        self.assertEqual(
            self.cache.lookup(
                self.inputs, self.config, "b" * 40, now=1001
            ).status,
            "MISS",
        )

    def test_12_chief_and_brake_gate_are_never_cacheable(self):
        for owner in ("A", "BRAKE_GATE", "UNKNOWN"):
            allowed, _ = is_owner_cacheable(owner, self.config)
            self.assertFalse(allowed)

        for owner in ("A", "BRAKE_GATE"):
            inputs = make_inputs(owner=owner)
            approval = make_approval(owner=owner)
            self.assertFalse(
                self.cache.store(inputs, approval, self.config, now=1000)
            )
            result = self.cache.lookup(
                inputs, self.config, "b" * 40, now=1001
            )
            self.assertEqual(result.status, "BYPASSED")

    def test_13_release_candidate_isolation(self):
        self.cache.store(self.inputs, self.approval, self.config, now=1000)

        other = make_inputs(candidate="release/2027-01-01")
        result = self.cache.lookup(
            other, self.config, "b" * 40, now=1001
        )
        self.assertEqual(result.status, "MISS")

    def test_14_path_traversal_rejected(self):
        with self.assertRaises(ValueError):
            compute_owner_tree_fingerprint({
                "../outside/secret": "1111"
            })

        with self.assertRaises(ValueError):
            compute_owner_tree_fingerprint({
                "crates\\b\\model.rs": "1111"
            })

    def test_15_cache_symlink_escape_rejected(self):
        outside = self.root / "outside"
        outside.mkdir()
        self.cache_dir.mkdir()

        path = self.cache_dir / f"{compute_cache_key(self.inputs)}.json"
        try:
            path.symlink_to(outside / "evil.json")
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are unavailable on this platform")

        result = self.cache.lookup(
            self.inputs, self.config, "b" * 40, now=1000
        )
        self.assertEqual(result.status, "INVALID")

    def test_16_evaluator_runs_only_on_cache_miss(self):
        calls = []

        def evaluator():
            calls.append(1)
            return self.approval

        first = evaluate_owner_with_cache(
            "B", self.config, self.cache, self.inputs,
            "a" * 40, evaluator,
        )
        second = evaluate_owner_with_cache(
            "B", self.config, self.cache, self.inputs,
            "b" * 40, evaluator,
        )

        self.assertEqual(len(calls), 1)
        self.assertEqual(first.status, "MISS")
        self.assertEqual(second.status, "HIT")

    def test_17_real_git_fingerprint_and_two_round_integration(self):
        repo = self.root / "repo"
        repo.mkdir()

        git(repo, "init", "-b", "main")
        git(repo, "config", "user.name", "AMBA Test")
        git(repo, "config", "user.email", "amba-test@example.invalid")

        files = {
            "crates/b/model.rs": "B baseline",
            "crates/c/agent.rs": "C baseline",
            "prompts/a.md": "A prompt",
            "prompts/b.md": "B prompt",
            "prompts/c.md": "C prompt",
            "prompts/i.md": "I prompt",
            "prompts/brake.md": "Brake prompt",
            "scripts/ci/config/release-owners.json": json.dumps(
                self.config, sort_keys=True
            ),
        }

        for name, content in files.items():
            path = repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

        git(repo, "add", ".")
        git(repo, "commit", "-m", "baseline")
        base = git(repo, "rev-parse", "HEAD")

        def commit_c_change(content, message):
            path = repo / "crates/c/agent.rs"
            path.write_text(content, encoding="utf-8")
            git(repo, "add", ".")
            git(repo, "commit", "-m", message)
            return git(repo, "rev-parse", "HEAD")

        target1 = commit_c_change("C release one", "release one")

        b_tree_1 = compute_owner_tree_fingerprint_from_git(
            repo, base, target1, "B", self.config
        )
        c_tree_1 = compute_owner_tree_fingerprint_from_git(
            repo, base, target1, "C", self.config
        )
        b_tree_2 = compute_owner_tree_fingerprint_from_git(
            repo, base, target1, "B", self.config
        )

        self.assertEqual(b_tree_1, b_tree_2)
        self.assertNotEqual(b_tree_1, c_tree_1)

        governance_1 = compute_shared_governance_fingerprint_from_git(
            repo, target1, "B", self.config,
            extra_paths=(".ai/BASELINE_PROMPT.md",),
        )
        governance_2 = compute_shared_governance_fingerprint_from_git(
            repo, target1, "C", self.config,
            extra_paths=(".ai/BASELINE_PROMPT.md",),
        )

        self.assertNotEqual(governance_1, "")
        self.assertNotEqual(governance_2, "")

        cache = ApprovalCache(self.root / "integration-cache")
        calls = {"A": 0, "B": 0, "C": 0}

        def run_round(target, round_number):
            approvals = []
            for owner in ("B", "C", "A"):
                tree = compute_owner_tree_fingerprint_from_git(
                    repo, base, target, owner, self.config
                )
                governance = compute_shared_governance_fingerprint_from_git(
                    repo, target, owner, self.config
                )
                inputs = CacheKeyInputs(
                    owner_id=owner,
                    release_candidate="release/integration",
                    base_sha_or_tree_fingerprint=base,
                    owner_touched_files_tree_sha=tree,
                    shared_governance_fingerprint=governance,
                    prompt_policy_version="policy-v1",
                )

                def evaluator(owner=owner):
                    calls[owner] += 1
                    return make_approval(
                        owner,
                        target,
                        f"session-{owner}-{round_number}",
                    )

                result = evaluate_owner_with_cache(
                    owner,
                    self.config,
                    cache,
                    inputs,
                    target,
                    evaluator,
                )
                self.assertIsNotNone(result.approval)
                approvals.append(result.approval)

            return approvals

        _approvals1 = run_round(target1, 1)
        target2 = commit_c_change("C release two", "release two")
        approvals2 = run_round(target2, 2)

        self.assertEqual(calls["B"], 1)
        self.assertEqual(calls["C"], 2)
        self.assertEqual(calls["A"], 2)

        self.assertEqual(approvals2[0].release_sha, target2)
        self.assertIn("cached_from_sha=", approvals2[0].summary)

        decision = verify_all_owner_approvals(
            ["B", "C"],
            "A",
            approvals2,
            expected_sha=target2,
        )
        self.assertTrue(decision.approved, decision.reason)

    def test_18_shared_governance_git_change_invalidates(self):
        repo = self.root / "governance-repo"
        repo.mkdir()
        git(repo, "init", "-b", "main")
        git(repo, "config", "user.name", "AMBA Test")
        git(repo, "config", "user.email", "amba-test@example.invalid")

        for name, content in (
            ("scripts/ci/config/release-owners.json", "{}"),
            ("prompts/b.md", "prompt one"),
        ):
            path = repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

        git(repo, "add", ".")
        git(repo, "commit", "-m", "initial")
        first = git(repo, "rev-parse", "HEAD")

        path = repo / "prompts/b.md"
        path.write_text("prompt two", encoding="utf-8")
        git(repo, "add", ".")
        git(repo, "commit", "-m", "change prompt")
        second = git(repo, "rev-parse", "HEAD")

        before = compute_shared_governance_fingerprint_from_git(
            repo, first, "B", self.config
        )
        after = compute_shared_governance_fingerprint_from_git(
            repo, second, "B", self.config
        )
        self.assertNotEqual(before, after)

    def test_19_d1_nonfinite_json_timestamps_and_clock_rollback(self):
        self.assertFalse(
            self.cache.store(self.inputs, self.approval, self.config, now=math.nan)
        )
        self.assertFalse(
            self.cache.store(self.inputs, self.approval, self.config, now=math.inf)
        )
        self.assertFalse(
            self.cache.store(self.inputs, self.approval, self.config, now=-math.inf)
        )
        self.assertFalse(
            self.cache.store(self.inputs, self.approval, self.config, now=-1)
        )
        self.assertTrue(
            self.cache.store(self.inputs, self.approval, self.config, now=1000)
        )

        path = self.cache._path(compute_cache_key(self.inputs))
        original = json.loads(path.read_text(encoding="utf-8"))

        for constant in ("NaN", "Infinity", "-Infinity"):
            text = json.dumps(original).replace(
                '"created_at_epoch": 1000',
                f'"created_at_epoch": {constant}',
            )
            path.write_text(text, encoding="utf-8")
            result = self.cache.lookup(
                self.inputs, self.config, "b" * 40, now=1001
            )
            self.assertEqual(result.status, "INVALID", constant)

        path.write_text(json.dumps(original), encoding="utf-8")
        for timestamp in (math.nan, math.inf, -math.inf):
            result = self.cache.lookup(
                self.inputs, self.config, "b" * 40, now=timestamp
            )
            self.assertEqual(result.status, "INVALID")

        result = self.cache.lookup(
            self.inputs, self.config, "b" * 40, now=999
        )
        self.assertEqual(result.status, "EXPIRED")

        for timestamp in (math.nan, math.inf, -math.inf):
            with self.assertRaises(ValueError):
                self.cache._seal({
                    "created_at_epoch": timestamp,
                })

        payload = {
            key: value for key, value in original.items()
            if key not in {"integrity_sha256", "integrity_hmac"}
        }
        payload["created_at_epoch"] = -1
        record = self.cache._seal(payload)
        path.write_text(
            json.dumps(record, allow_nan=False),
            encoding="utf-8",
        )
        result = self.cache.lookup(
            self.inputs, self.config, "b" * 40, now=1001
        )
        self.assertEqual(result.status, "INVALID")

    def test_20_d2_git_mode_symlink_and_submodule_fingerprints(self):
        repo = self.root / "mode-repo"
        repo.mkdir()
        git(repo, "init", "-b", "main")
        git(repo, "config", "user.name", "AMBA Test")
        git(repo, "config", "user.email", "amba-test@example.invalid")

        file_path = repo / "crates/b/model.rs"
        file_path.parent.mkdir(parents=True)
        file_path.write_text("model", encoding="utf-8")
        git(repo, "add", ".")
        git(repo, "commit", "-m", "mode baseline")
        first = git(repo, "rev-parse", "HEAD")

        git(repo, "update-index", "--chmod=+x", "crates/b/model.rs")
        git(repo, "commit", "-m", "executable mode")
        second = git(repo, "rev-parse", "HEAD")

        from approval_cache import _git_blob_entries

        first_entries = _git_blob_entries(
            repo, first, ("crates/b/model.rs",)
        )
        second_entries = _git_blob_entries(
            repo, second, ("crates/b/model.rs",)
        )
        self.assertNotEqual(
            compute_owner_tree_fingerprint(first_entries),
            compute_owner_tree_fingerprint(second_entries),
        )

        link = repo / "crates/b/link"
        link.symlink_to("model.rs")
        git(repo, "add", ".")
        git(repo, "commit", "-m", "add symlink")
        third = git(repo, "rev-parse", "HEAD")
        link_entries = _git_blob_entries(
            repo, third, ("crates/b/link",)
        )
        self.assertTrue(
            link_entries["crates/b/link"].startswith("120000:blob:")
        )

        subrepo = self.root / "subrepo"
        subrepo.mkdir()
        git(subrepo, "init", "-b", "main")
        git(subrepo, "config", "user.name", "AMBA Test")
        git(subrepo, "config", "user.email", "amba-test@example.invalid")
        (subrepo / "module.txt").write_text("one", encoding="utf-8")
        git(subrepo, "add", ".")
        git(subrepo, "commit", "-m", "submodule one")

        git(
            repo,
            "-c", "protocol.file.allow=always",
            "submodule", "add", str(subrepo), "crates/b/submodule",
        )
        git(repo, "commit", "-m", "add submodule")
        fourth = git(repo, "rev-parse", "HEAD")

        (subrepo / "module.txt").write_text("two", encoding="utf-8")
        git(subrepo, "add", ".")
        git(subrepo, "commit", "-m", "submodule two")
        git(repo / "crates/b/submodule", "fetch", "origin")
        git(repo / "crates/b/submodule", "checkout", "origin/main")
        git(repo, "add", ".")
        git(repo, "commit", "-m", "upgrade submodule")
        fifth = git(repo, "rev-parse", "HEAD")

        sub_before = _git_blob_entries(
            repo, fourth, ("crates/b/submodule",)
        )
        sub_after = _git_blob_entries(
            repo, fifth, ("crates/b/submodule",)
        )
        self.assertTrue(
            sub_before["crates/b/submodule"].startswith("160000:commit:")
        )
        self.assertNotEqual(
            compute_owner_tree_fingerprint(sub_before),
            compute_owner_tree_fingerprint(sub_after),
        )

        legacy = compute_owner_tree_fingerprint({
            "crates/b/model.rs": "a" * 40,
        })
        explicit = compute_owner_tree_fingerprint({
            "crates/b/model.rs": "100644:blob:" + "a" * 40,
        })
        self.assertNotEqual(legacy, explicit)

    def test_21_d3_source_baseline_is_part_of_governance_fingerprint(self):
        repo = self.root / "baseline-repo"
        repo.mkdir()
        git(repo, "init", "-b", "main")
        git(repo, "config", "user.name", "AMBA Test")
        git(repo, "config", "user.email", "amba-test@example.invalid")

        paths = (
            "scripts/ci/config/release-owners.json",
            "prompts/b.md",
            "14-ai-development/prompts/owners/README.md",
        )
        for name in paths:
            path = repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("baseline one", encoding="utf-8")
        git(repo, "add", ".")
        git(repo, "commit", "-m", "baseline")
        first = git(repo, "rev-parse", "HEAD")

        config = dict(self.config)
        config["source_baseline"] = [
            "14-ai-development/prompts/owners/README.md"
        ]
        before = compute_shared_governance_fingerprint_from_git(
            repo, first, "B", config
        )

        target = repo / config["source_baseline"][0]
        target.write_text("baseline two", encoding="utf-8")
        git(repo, "add", ".")
        git(repo, "commit", "-m", "change source baseline")
        second = git(repo, "rev-parse", "HEAD")
        after = compute_shared_governance_fingerprint_from_git(
            repo, second, "B", config
        )
        self.assertNotEqual(before, after)

        config["source_baseline"] = "invalid"
        with self.assertRaises(ValueError):
            compute_shared_governance_fingerprint_from_git(
                repo, second, "B", config
            )

    def test_22_d4_both_import_paths_are_accepted(self):
        import importlib

        package_module = importlib.import_module("scripts.ci.release_approval")
        top_module = importlib.import_module("release_approval")

        package_approval = package_module.OwnerApproval(
            owner="B",
            release_sha="a" * 40,
            session_id="package-session",
            verdict="APPROVE",
            rejected_prs=(),
            summary="package import approval",
        )
        top_approval = top_module.OwnerApproval(
            owner="B",
            release_sha="a" * 40,
            session_id="top-session",
            verdict="APPROVE",
            rejected_prs=(),
            summary="top-level import approval",
        )
        self.assertTrue(
            self.cache.store(
                self.inputs, package_approval, self.config, now=1000
            )
        )
        self.assertTrue(
            self.cache.store(
                self.inputs, top_approval, self.config, now=1001
            )
        )

    def test_23_d5_evaluator_error_owner_mismatch_and_write_guards(self):
        def broken():
            raise RuntimeError("evaluator failed")

        failed = evaluate_owner_with_cache(
            "B", self.config, self.cache, self.inputs, "b" * 40, broken
        )
        self.assertEqual(failed.status, "ERROR")
        self.assertIsNone(failed.approval)
        self.assertEqual(failed.current_release_sha, "b" * 40)

        mismatch = evaluate_owner_with_cache(
            " C ",
            self.config,
            self.cache,
            self.inputs,
            " " + "b" * 40 + " ",
            lambda: self.approval,
        )
        self.assertEqual(mismatch.status, "INVALID")
        self.assertIsNotNone(mismatch.approval)
        self.assertEqual(mismatch.current_release_sha, "b" * 40)
        self.assertEqual(
            self.cache.lookup(
                self.inputs, self.config, "b" * 40, now=1001
            ).status,
            "MISS",
        )

        wrong_sha = make_approval(sha="c" * 40)
        result = evaluate_owner_with_cache(
            "B",
            self.config,
            self.cache,
            self.inputs,
            "b" * 40,
            lambda: wrong_sha,
        )
        self.assertEqual(result.status, "MISS")
        self.assertEqual(
            self.cache.lookup(
                self.inputs, self.config, "b" * 40, now=1001
            ).status,
            "MISS",
        )

        forbidden = make_approval(session="blocked-session")
        result = evaluate_owner_with_cache(
            "B",
            self.config,
            self.cache,
            self.inputs,
            "a" * 40,
            lambda: forbidden,
            forbidden_sessions=(" blocked-session ",),
        )
        self.assertIsNotNone(result.approval)
        self.assertEqual(
            self.cache.lookup(
                self.inputs, self.config, "b" * 40, now=1001
            ).status,
            "MISS",
        )
        self.assertFalse(
            self.cache.store(
                self.inputs,
                forbidden,
                self.config,
                now=1000,
                forbidden_sessions=(" blocked-session ",),
            )
        )

    def test_24_d6_whitespace_normalization_is_consistent(self):
        padded = CacheKeyInputs(
            owner_id=" B ",
            release_candidate=" release/2026-12-06 ",
            base_sha_or_tree_fingerprint=" base-001 ",
            owner_touched_files_tree_sha=" tree-b-001 ",
            shared_governance_fingerprint=" governance-001 ",
            prompt_policy_version=" policy-v1 ",
        )
        self.assertEqual(
            compute_cache_key(padded),
            compute_cache_key(self.inputs),
        )

        approval = make_approval(
            owner=" B ",
            session=" session-B ",
            sha=" " + "a" * 40 + " ",
        )
        self.assertTrue(
            self.cache.store(padded, approval, self.config, now=1000)
        )

        padded_result = self.cache.lookup(
            padded,
            self.config,
            " " + "b" * 40 + " ",
            now=1001,
            forbidden_sessions=(" other ", " session-C "),
        )
        self.assertEqual(padded_result.status, "HIT")
        self.assertEqual(padded_result.approval.owner, "B")

        result = self.cache.lookup(
            self.inputs,
            self.config,
            " " + "b" * 40 + " ",
            now=1001,
            forbidden_sessions=(" other ", " session-C "),
        )
        self.assertEqual(result.status, "HIT")
        self.assertEqual(result.approval.session_id, "session-B")
        self.assertEqual(result.approval.owner, "B")

        blocked = self.cache.lookup(
            self.inputs,
            self.config,
            "b" * 40,
            now=1001,
            forbidden_sessions=(" session-B ",),
        )
        self.assertEqual(blocked.status, "INVALID")


if __name__ == "__main__":
    unittest.main()
