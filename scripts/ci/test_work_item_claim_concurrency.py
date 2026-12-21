"""Real-Git regression tests for work-item claim concurrency boundaries."""
from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

import pytest

CI = Path(__file__).resolve().parent
import sys
sys.path.insert(0, str(CI))
import claim_work_item as claim
import check_work_item_claims as checker
import audit_stale_work_item_claims as auditor
from test_claim_work_item_id import GitFixture, manifest, record_for
import reconcile_work_item_claims as reconcile
import repair_pending_work_item_claims as repair


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(repo), *args], text=True,
                            capture_output=True, check=True)
    return result.stdout.strip()


def repo_pair(root: Path) -> tuple[Path, Path, Path]:
    bare = root / "remote.git"
    work = root / "work"
    other = root / "other"
    subprocess.run(["git", "init", "--bare", str(bare)], check=True, capture_output=True)
    subprocess.run(["git", "init", "-b", "main", str(work)], check=True, capture_output=True)
    git(work, "config", "user.name", "Test")
    git(work, "config", "user.email", "test@example.com")
    (work / claim.REGISTRY).parent.mkdir(parents=True, exist_ok=True)
    (work / claim.REGISTRY).write_text("schema_version: 2\nclaims: []\n", encoding="utf-8")
    git(work, "add", "-A")
    git(work, "commit", "-m", "initial")
    git(work, "remote", "add", "origin", str(bare))
    git(work, "push", "origin", "main")
    git(bare, "symbolic-ref", "HEAD", "refs/heads/main")
    subprocess.run(["git", "clone", str(bare), str(other)], check=True, capture_output=True)
    for repo in (work, other):
        git(repo, "config", "user.name", "Test")
        git(repo, "config", "user.email", "test@example.com")
    return bare, work, other


def make_a_claim(other: Path, aid: str) -> str:
    record = other / f"scripts/ci/aid-claims/records/{aid}.yaml"
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(
        f"schema_version: 1\nwork_item_id: {aid}\nstatus: CLAIMED\nclaim:\n  pull_request_number: 123\n  issue_number: 4408\n",
        encoding="utf-8",
    )
    git(other, "add", "-A")
    git(other, "commit", "-m", f"A claim {aid}")
    sha = git(other, "rev-parse", "HEAD")
    git(other, "push", "origin", f"HEAD:refs/heads/aid-claims/{aid}")
    return sha


def test_project_a_claim_retries_real_cas_race_and_converges(tmp_path: Path, monkeypatch) -> None:
    bare, work, other = repo_pair(tmp_path)
    aid = "AID-2026-4408"
    claim_commit = make_a_claim(other, aid)
    git(other, "checkout", "-B", "concurrent", "origin/main")
    (other / "concurrent.txt").write_text("winner\n", encoding="utf-8")
    git(other, "add", "-A")
    git(other, "commit", "-m", "concurrent B writer")
    winner = git(other, "rev-parse", "HEAD")

    real_git = claim.git
    concurrent_push_done = False
    production_pushes = 0

    def race_on_first_push(*args, **kwargs):
        nonlocal concurrent_push_done, production_pushes
        if args and args[0] == "push":
            production_pushes += 1
            if not concurrent_push_done:
                git(other, "push", "origin", f"{winner}:{claim.REF}")
                concurrent_push_done = True
        return real_git(*args, **kwargs)

    monkeypatch.setattr(claim, "git", race_on_first_push)
    monkeypatch.setenv("AIMBA_PROJECTION_BACKOFF_MS", "0")
    args = type("Args", (), {
        "id": aid, "ref": claim.REF, "registry": claim.REGISTRY,
        "pull_request": 123, "repository": "owner/repo",
    })()
    old_cwd = Path.cwd()
    try:
        os.chdir(work)
        claim.project_a_claim(args, {"claim_commit": claim_commit})
    finally:
        os.chdir(old_cwd)

    assert concurrent_push_done
    assert production_pushes == 2
    assert git(bare, "rev-parse", claim.REF) != winner
    ledger = git(bare, "show", f"{claim.REF}:{claim.REGISTRY}")
    assert aid in ledger
    assert git(bare, "show", f"{claim.REF}:concurrent.txt") == "winner"


def test_project_a_claim_retries_existing_ref_cas_race_without_ls_remote(
    tmp_path: Path, monkeypatch
) -> None:
    bare, work, other = repo_pair(tmp_path)
    aid = "AID-2026-4408"
    claim_commit = make_a_claim(other, aid)
    base = git(bare, "rev-parse", "refs/heads/main")
    git(other, "push", "origin", f"{base}:{claim.REF}")
    git(other, "checkout", "-B", "concurrent", "origin/main")
    (other / "concurrent.txt").write_text("winner\n", encoding="utf-8")
    git(other, "add", "-A")
    git(other, "commit", "-m", "advance existing B between fetch and CAS push")
    winner = git(other, "rev-parse", "HEAD")

    real_git = claim.git
    raced = False
    ls_remote_calls = 0
    fetch_calls = 0
    production_pushes = 0

    def race_before_cas_push(*args, **kwargs):
        nonlocal raced, ls_remote_calls, fetch_calls, production_pushes
        if args and args[0] == "ls-remote":
            ls_remote_calls += 1
        elif args and args[0] == "fetch":
            fetch_calls += 1
        elif args and args[0] == "push":
            production_pushes += 1
            if not raced:
                git(other, "push", "origin", f"{winner}:{claim.REF}")
                raced = True
        return real_git(*args, **kwargs)

    monkeypatch.setattr(claim, "git", race_before_cas_push)
    monkeypatch.setenv("AIMBA_PROJECTION_RETRIES", "2")
    monkeypatch.setenv("AIMBA_PROJECTION_BACKOFF_MS", "0")
    args = type("Args", (), {
        "id": aid, "ref": claim.REF, "registry": claim.REGISTRY,
        "pull_request": 123, "repository": "owner/repo",
    })()
    monkeypatch.chdir(work)
    claim.project_a_claim(args, {"claim_commit": claim_commit})

    assert raced
    assert ls_remote_calls == 0
    assert fetch_calls == 2
    assert production_pushes == 2
    assert git(bare, "rev-parse", f"{claim.REF}^") == winner
    assert aid in git(bare, "show", f"{claim.REF}:{claim.REGISTRY}")
    assert git(bare, "show", f"{claim.REF}:concurrent.txt") == "winner"


def test_project_a_claim_fails_closed_on_non_missing_fetch_error(
    tmp_path: Path, monkeypatch
) -> None:
    _, work, other = repo_pair(tmp_path)
    aid = "AID-2026-4408"
    claim_commit = make_a_claim(other, aid)
    git(work, "remote", "set-url", "origin", str(tmp_path / "missing-remote.git"))
    monkeypatch.setenv("AIMBA_PROJECTION_BACKOFF_MS", "0")
    monkeypatch.chdir(work)
    args = type("Args", (), {
        "id": aid, "ref": claim.REF, "registry": claim.REGISTRY,
        "pull_request": 123, "repository": "owner/repo",
    })()
    with pytest.raises(claim.Incomplete, match="cannot fetch"):
        claim.project_a_claim(args, {"claim_commit": claim_commit})


def test_project_a_claim_fails_fast_on_non_cas_push_error(tmp_path: Path, monkeypatch) -> None:
    _, work, other = repo_pair(tmp_path)
    aid = "AID-2026-4408"
    claim_commit = make_a_claim(other, aid)
    real_git = claim.git
    push_calls = 0

    def reject_with_hook_error(*args, **kwargs):
        nonlocal push_calls
        if args and args[0] == "push":
            push_calls += 1
            return subprocess.CompletedProcess(
                ["git", *args], 1, b"", b"remote: hook declined\nfatal: failed to push some refs\n"
            )
        return real_git(*args, **kwargs)

    monkeypatch.setattr(claim, "git", reject_with_hook_error)
    monkeypatch.setenv("AIMBA_PROJECTION_BACKOFF_MS", "0")
    args = type("Args", (), {
        "id": aid, "ref": claim.REF, "registry": claim.REGISTRY,
        "pull_request": 123, "repository": "owner/repo",
    })()
    old_cwd = Path.cwd()
    try:
        os.chdir(work)
        with pytest.raises(claim.Incomplete, match="without a compare-and-swap rejection"):
            claim.project_a_claim(args, {"claim_commit": claim_commit})
    finally:
        os.chdir(old_cwd)
    assert push_calls == 1


def test_git_timeout_setting_is_bounded_and_shared_with_reconciler(monkeypatch, tmp_path: Path) -> None:
    _, work, _ = repo_pair(tmp_path)
    real_run = subprocess.run
    calls = []

    def record_run(command, **kwargs):
        calls.append(kwargs)
        return real_run(command, **kwargs)

    monkeypatch.setattr(claim.subprocess, "run", record_run)
    monkeypatch.setattr(reconcile.subprocess, "run", record_run)
    monkeypatch.setenv("AIMBA_GIT_TIMEOUT_SECONDS", "17")
    monkeypatch.chdir(work)
    claim.git("status")
    reconcile._git(work, "status")
    assert [call["timeout"] for call in calls] == [17, 17]

    monkeypatch.setenv("AIMBA_GIT_TIMEOUT_SECONDS", "121")
    with pytest.raises(claim.Configuration, match="AIMBA_GIT_TIMEOUT_SECONDS"):
        claim.git("status")
    with pytest.raises(reconcile.AuthorityIncompleteError, match="AIMBA_GIT_TIMEOUT_SECONDS"):
        reconcile._git(work, "status")


def test_claim_checker_uses_post_fetch_local_ref_snapshot(tmp_path: Path, monkeypatch) -> None:
    bare, work, other = repo_pair(tmp_path)
    aid = "AID-2026-4408"
    first_sha = make_a_claim(other, aid)
    monkeypatch.setattr(checker, "_GIT_CWD", str(work))
    checker.fetch_claim_refs(str(bare))
    # Remote changes after fetch; enumeration must still report fetched SHA.
    record = other / f"scripts/ci/aid-claims/records/{aid}.yaml"
    record.write_text(record.read_text() + "# advanced\n", encoding="utf-8")
    git(other, "add", "-A")
    git(other, "commit", "-m", "advance A")
    second_sha = git(other, "rev-parse", "HEAD")
    git(other, "push", "origin", f"{second_sha}:refs/heads/aid-claims/{aid}")
    snapshot = checker.list_claim_refs(str(bare))
    assert snapshot[aid] == first_sha
    assert snapshot[aid] != second_sha


def test_repair_pending_projects_real_a_ref_and_isolates_temp_index(tmp_path: Path, monkeypatch) -> None:
    bare, work, other = repo_pair(tmp_path)
    aid = "AID-2026-4408"
    make_a_claim(other, aid)
    scratch = tmp_path / "private-temp"
    scratch.mkdir(mode=0o700)
    monkeypatch.setenv("TMPDIR", str(scratch))
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    monkeypatch.chdir(work)
    result = claim.main(["--id", aid, "--repair-pending", "--repository", "owner/repo"])
    assert result == 0
    projected = git(bare, "rev-parse", claim.REF)
    assert claim.main(["--id", aid, "--repair-pending", "--repository", "owner/repo"]) == 0
    assert result == 0
    assert git(bare, "show-ref", "--verify", claim.REF)
    ledger = git(bare, "show", f"{claim.REF}:{claim.REGISTRY}")
    assert aid in ledger
    assert list(scratch.iterdir()) == []
    assert git(bare, "rev-parse", claim.REF) == projected


def test_repair_pending_rejects_conflicting_existing_b_row(tmp_path: Path, monkeypatch) -> None:
    bare, work, other = repo_pair(tmp_path)
    aid = "AID-2026-4408"
    make_a_claim(other, aid)
    git(other, "checkout", "-B", "conflicting-b", "origin/main")
    ledger_path = other / claim.REGISTRY
    ledger_path.write_text(
        "schema_version: 2\nclaims:\n"
        f"  - work_item_id: {aid}\n"
        "    status: CLAIMED\n"
        "    repository: owner/repo\n"
        "    pull_request: 123\n"
        f"    owner_work_item: {aid}\n"
        "    reservation:\n"
        f"      ref: refs/heads/aid-claims/{aid}\n"
        "      ref_commit_sha: conflicting-sha\n",
        encoding="utf-8",
    )
    git(other, "add", claim.REGISTRY)
    git(other, "commit", "-m", "conflicting B row")
    git(other, "push", "origin", f"HEAD:{claim.REF}")
    old_cwd = Path.cwd()
    try:
        os.chdir(work)
        result = claim.main(["--id", aid, "--repair-pending", "--repository", "owner/repo"])
    finally:
        os.chdir(old_cwd)
    assert result == 3
    assert "conflicting-sha" in git(bare, "show", f"{claim.REF}:{claim.REGISTRY}")


def test_reconciliation_detects_real_ref_mutation_during_three_way_read(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-b", "main", str(repo)], check=True, capture_output=True)
    git(repo, "config", "user.name", "Test")
    git(repo, "config", "user.email", "test@example.com")
    baseline = repo / reconcile.DEFAULT_ORPHAN_BASELINE
    baseline.parent.mkdir(parents=True, exist_ok=True)
    baseline.write_text("# empty\n", encoding="utf-8")
    bpath = repo / reconcile.DEFAULT_B_PATH
    bpath.parent.mkdir(parents=True, exist_ok=True)
    bpath.write_text("schema_version: 2\nclaims: []\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "base")
    first = git(repo, "rev-parse", "HEAD")
    git(repo, "update-ref", reconcile.DEFAULT_B_REF, first)
    tree = git(repo, "rev-parse", "HEAD^{tree}")
    second = subprocess.run(["git", "-C", str(repo), "commit-tree", tree, "-p", first, "-m", "concurrent"],
                            text=True, capture_output=True, check=True).stdout.strip()
    original = reconcile.read_authority_b
    changed = False
    def mutate_after_b_read(*args, **kwargs):
        nonlocal changed
        result = original(*args, **kwargs)
        if not changed:
            git(repo, "update-ref", reconcile.DEFAULT_B_REF, second)
            changed = True
        return result
    monkeypatch.setattr(reconcile, "read_authority_b", mutate_after_b_read)
    monkeypatch.setenv("AIMBA_RECONCILE_RETRIES", "2")
    policy = repo / "policy.yaml"
    policy.write_text("schema_version: 1\npolicy_id: TEST\ncardinality:\n  default_max_aids_per_pr: 1\napproved_batch_prs: {}\nowner_adjudication_queue: []\n", encoding="utf-8")
    assert reconcile.main(["--repo-root", str(repo), "--policy", str(policy)]) == 0


def test_audit_fetches_claim_refs_before_listing_local_snapshot(tmp_path: Path) -> None:
    fixture = GitFixture()
    original_state = (checker._GIT_CWD, checker._PR_STATES, checker._BRANCH_PRS)
    try:
        fixture.write("README.md", "base\n")
        fixture.commit("initial base")
        aid = "AID-2026-4408"
        fixture.write(f"14-ai-development/work-items/{aid}/manifest.yaml", manifest(aid))
        fixture.write("14-ai-development/work-items/INDEX.md", f"| [{aid}]({aid}/manifest.yaml) | registered |\n")
        base = fixture.commit(f"register {aid} on base")
        claim_sha = fixture.claim(
            aid,
            record_for(aid, claim={"pull_request_number": 1689, "source_branch": "feat/4408"}),
        )
        report = auditor.audit_claims(
            base_ref=base,
            remote=fixture.path,
            repository="oahcom/AiMemoryBrainArchitecture",
            repo=fixture.path,
            pr_states={1689: "MERGED"},
        )
        assert report["stale_count"] == 0
        assert report["counts"].get(auditor.RETIRED_HISTORICAL) == 1
        assert report["records"][0]["work_item_id"] == aid
        assert checker.list_claim_refs(fixture.path)[aid] == claim_sha
    finally:
        checker._GIT_CWD, checker._PR_STATES, checker._BRANCH_PRS = original_state
        fixture.close()


def test_claim_main_timeout_returns_incomplete_exit_code(tmp_path: Path, monkeypatch, capsys) -> None:
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], kwargs.get("timeout", 1))

    monkeypatch.setattr(claim.subprocess, "run", timeout)
    monkeypatch.chdir(tmp_path)
    result = claim.main(["--id", "AID-2026-4408", "--issue", "4408", "--repository", "owner/repo"])
    assert result == 2
    assert "OUTCOME: PENDING" in capsys.readouterr().out


def test_repair_projection_subprocess_timeout_returns_b_pending(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    bare, work, other = repo_pair(tmp_path)
    aid = "AID-2026-4408"
    make_a_claim(other, aid)
    real_run = claim.subprocess.run

    def timeout_on_projection_index(command, **kwargs):
        if len(command) > 1 and command[1] == "read-tree":
            raise subprocess.TimeoutExpired(command, kwargs.get("timeout", 1))
        return real_run(command, **kwargs)

    monkeypatch.setattr(claim.subprocess, "run", timeout_on_projection_index)
    monkeypatch.chdir(work)
    result = claim.main(
        ["--id", aid, "--repair-pending", "--repository", "owner/repo"]
    )
    output = capsys.readouterr().out
    assert result == 2
    assert "B_PROJECTION_PENDING" in output
    assert "OUTCOME: PENDING" in output
    absent = real_run(
        ["git", "-C", str(bare), "show-ref", "--verify", claim.REF],
        capture_output=True,
        text=True,
    )
    assert absent.returncode != 0


def test_reconcile_git_timeout_returns_incomplete_exit_code(tmp_path: Path, monkeypatch, capsys) -> None:
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], kwargs.get("timeout", 1))

    monkeypatch.setattr(reconcile.subprocess, "run", timeout)
    result = reconcile.main(["--repo-root", str(tmp_path)])
    assert result == 2
    assert "INCOMPLETE:" in capsys.readouterr().err


def test_reconcile_retry_exhaustion_returns_incomplete_exit_code(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setenv("AIMBA_RECONCILE_RETRIES", "2")
    monkeypatch.setenv("AIMBA_RECONCILE_BACKOFF_MS", "0")
    digests = iter(("before-1", "after-1", "before-2", "after-2"))
    monkeypatch.setattr(reconcile, "snapshot_digest", lambda *args, **kwargs: next(digests))
    monkeypatch.setattr(reconcile, "load_policy", lambda path: {})
    monkeypatch.setattr(reconcile, "read_authority_a", lambda *args, **kwargs: ({}, "a"))
    monkeypatch.setattr(reconcile, "read_authority_b", lambda *args, **kwargs: ([], "b", "bd"))
    monkeypatch.setattr(reconcile, "read_tree_work_items", lambda *args, **kwargs: (set(), "tree"))
    result = reconcile.main(["--repo-root", str(tmp_path)])
    assert result == 2
    assert "retries=2" in capsys.readouterr().err


def test_automated_pending_projection_repair_preserves_a_and_is_idempotent(
    tmp_path: Path, monkeypatch
) -> None:
    bare, work, other = repo_pair(tmp_path)
    aid = "AID-2026-4408"
    # Supply the reconciliation baseline, then establish an empty B projection.
    baseline = work / reconcile.DEFAULT_ORPHAN_BASELINE
    baseline.parent.mkdir(parents=True, exist_ok=True)
    baseline.write_text("# empty\n", encoding="utf-8")
    git(work, "add", "-A")
    git(work, "commit", "-m", "add reconciliation baseline")
    git(work, "push", "origin", "main")
    git(bare, "update-ref", claim.REF, git(bare, "rev-parse", "refs/heads/main"))
    # Authority B exists but lacks the row: this is the interrupted A_ref_only state.
    a_sha = make_a_claim(other, aid)
    monkeypatch.setenv("GITHUB_REPOSITORY", "owner/repo")
    assert git(bare, "rev-parse", f"refs/heads/aid-claims/{aid}") == a_sha

    # Exercise the actual entry point with no system/global/repository Git
    # identity, matching a fresh Actions runner after checkout.
    git(work, "config", "--local", "--unset", "user.name")
    git(work, "config", "--local", "--unset", "user.email")
    empty_home = tmp_path / "empty-home"
    empty_home.mkdir()
    empty_xdg = tmp_path / "empty-xdg"
    empty_xdg.mkdir()
    env = dict(os.environ)
    env.update({
        "HOME": str(empty_home),
        "XDG_CONFIG_HOME": str(empty_xdg),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GITHUB_REPOSITORY": "owner/repo",
    })
    for key in list(env):
        if key == "GIT_CONFIG_COUNT" or key.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")):
            env.pop(key)
    for key in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL"):
        env.pop(key, None)

    command = [sys.executable, str(CI / "repair_pending_work_item_claims.py"),
               "--repo-root", str(work)]
    result = subprocess.run(command, cwd=work, env=env, text=True, capture_output=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert git(bare, "rev-parse", f"refs/heads/aid-claims/{aid}") == a_sha
    ledger = git(bare, "show", f"{claim.REF}:{claim.REGISTRY}")
    import yaml
    rows = yaml.safe_load(ledger)["claims"]
    projected = [row for row in rows if row["work_item_id"] == aid]
    assert len(projected) == 1
    assert projected[0]["reservation"]["ref"] == f"refs/heads/aid-claims/{aid}"
    assert projected[0]["reservation"]["ref_commit_sha"] == a_sha

    result = subprocess.run(command, cwd=work, env=env, text=True, capture_output=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert git(bare, "rev-parse", f"refs/heads/aid-claims/{aid}") == a_sha
    assert len(yaml.safe_load(git(bare, "show", f"{claim.REF}:{claim.REGISTRY}"))["claims"]) == 1


def test_automated_pending_repair_continues_after_one_item_fails(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    bare, work, other = repo_pair(tmp_path)
    baseline = work / reconcile.DEFAULT_ORPHAN_BASELINE
    baseline.parent.mkdir(parents=True, exist_ok=True)
    baseline.write_text("# empty\n", encoding="utf-8")
    git(work, "add", "-A")
    git(work, "commit", "-m", "add reconciliation baseline")
    git(work, "push", "origin", "main")
    git(bare, "update-ref", claim.REF, git(bare, "rev-parse", "refs/heads/main"))
    failed_aid = "AID-2026-4408"
    succeeding_aid = "AID-2026-4409"
    make_a_claim(other, failed_aid)
    make_a_claim(other, succeeding_aid)
    monkeypatch.setenv("GITHUB_REPOSITORY", "owner/repo")

    real_run = subprocess.run
    attempted = []

    def fail_first_claim(command, **kwargs):
        if len(command) > 1 and command[1] == str(repair.CLAIM_TOOL):
            attempted.append(command[3])
            if command[3] == failed_aid:
                return subprocess.CompletedProcess(command, 1, "", "injected failure")
        return real_run(command, **kwargs)

    monkeypatch.setattr(repair.subprocess, "run", fail_first_claim)
    assert repair.main(["--repo-root", str(work)]) == 2
    assert attempted == [failed_aid, succeeding_aid]
    assert "repair AID-2026-4408 failed with exit 1" in capsys.readouterr().err
    ledger = git(bare, "show", f"{claim.REF}:{claim.REGISTRY}")
    assert succeeding_aid in ledger
    assert failed_aid not in ledger


@pytest.mark.parametrize("value", ["0", "51", "not-an-integer"])
def test_automated_pending_repair_limit_fails_closed(
    tmp_path: Path, monkeypatch, value: str
) -> None:
    _, work, _ = repo_pair(tmp_path)
    monkeypatch.setenv("AIMBA_REPAIR_MAX_ITEMS", value)
    assert repair.main(["--repo-root", str(work), "--dry-run"]) == 2
