#!/usr/bin/env python3
"""Self-check for scripts/ci/check_branch_freshness.py (#719).

Builds real repositories. A mock of the commit graph would prove the mock, and
the whole point of this gate is that the graph is the only thing that knows the
branch is stale.

    python3 scripts/ci/test_check_branch_freshness.py
"""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE = HERE / "check_branch_freshness.py"
REPO = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import check_branch_freshness as gate  # noqa: E402
# Real paths in this pure-architecture tree. `scripts/ci` and `docs/en` are
# real guarded classes; never fabricate deleted `crates/` directories.
SCRIPT_FILE = "scripts/ci/check_test_reachability.py"
NEW_HIDDEN_FILE = "docs/en/00-governance/branch_freshness_probe.md"
DOC_FILE = "docs/en/00-governance/architecture-invariants.md"
# A second governed doc the "main advances" commit does not touch, so a merge of
# that commit into a branch editing this one is conflict-free.
DOC_FILE2 = "docs/en/00-governance/terminology.md"
PLAIN_FILE = "ARCHITECTURE_ROADMAP.md"

RESULTS: list[tuple[str, bool, str]] = []


def git(repo: Path, *args: str) -> str:
    out = subprocess.run(
        ["git", *args],
        cwd=repo,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=True,
    )
    return out.stdout.strip()


def make_repo(tmp: Path) -> Path:
    """A copy of this repository, re-initialised as its own git history.

    The gate imports NORMATIVE_ROOTS from check_bilingual_docs.py, which is
    fail-closed at import time against files on disk. A hand-built fixture
    therefore cannot exercise the gate at all: it exits 2 before main() runs.
    Copying the real tree is both simpler and more honest -- the gate is tested
    against the layout it will actually see.
    """
    repo = tmp / "repo"
    shutil.copytree(
        REPO,
        repo,
        ignore=shutil.ignore_patterns(".git", "target", "__pycache__"),
        symlinks=True,
    )
    assert (repo / SCRIPT_FILE).is_file(), f"missing real guarded script: {SCRIPT_FILE}"
    assert (repo / DOC_FILE).is_file(), f"missing real guarded doc: {DOC_FILE}"
    git(repo, "init", "-q", ".")
    git(repo, "config", "user.email", "self-check@example.invalid")
    git(repo, "config", "user.name", "self-check")
    git(repo, "config", "commit.gpgsign", "false")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "base")
    return repo


def run_gate(repo: Path, base: str, head: str) -> tuple[int, str]:
    env = dict(os.environ, BASE_SHA=base, HEAD_SHA=head)
    out = subprocess.run(
        [sys.executable, str(repo / "scripts" / "ci" / GATE.name)],
        cwd=repo,
        env=env,
        text=True,
        capture_output=True,
    )
    return out.returncode, out.stdout + out.stderr


def case(name: str, expect_code: int, expect_in: str, base: str, head: str, repo: Path) -> None:
    code, text = run_gate(repo, base, head)
    ok = code == expect_code and expect_in in text
    RESULTS.append((name, ok, f"exit={code} want={expect_code} looking for {expect_in!r}\n{text}"))


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="freshness-"))
    try:
        repo = make_repo(tmp)
        base = git(repo, "rev-parse", "HEAD")

        # main advances on three paths, one per shape the gate must tell apart:
        #   SCRIPT_FILE     changed here and on the branch   -> ambiguous (ci gate)
        #   NEW_HIDDEN_FILE added here, absent on the branch -> hidden
        #   DOC_FILE        changed here and on the branch   -> ambiguous (governed)
        (repo / SCRIPT_FILE).write_text("# v2\n", encoding="utf-8")
        (repo / NEW_HIDDEN_FILE).write_text("# probe\n", encoding="utf-8")
        (repo / DOC_FILE).write_text("doc2\n", encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "main advances")
        advanced = git(repo, "rev-parse", "HEAD")

        # main moves once more, on an unguarded path this time, so "merge the
        # latest base" and "merge a base that is already stale" are two
        # different states to test below.
        (repo / PLAIN_FILE).write_text("moved on\n", encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "main moves again")
        further = git(repo, "rev-parse", "HEAD")

        # Case 1: branch at base, touches a governed doc only.
        git(repo, "checkout", "-q", "-b", "doc-only", base)
        (repo / DOC_FILE).write_text("doc3\n", encoding="utf-8")
        git(repo, "commit", "-qam", "doc only")
        doc_head = git(repo, "rev-parse", "HEAD")
        case(
            "stale on a governed path fails",
            1,
            "guarded: " + DOC_FILE,
            advanced,
            doc_head,
            repo,
        )
        case(
            "the path whose diff lies is named, not just counted",
            1,
            "both-sides: " + DOC_FILE,
            advanced,
            doc_head,
            repo,
        )

        # Case 2: same base, touches a non-governed path only.
        git(repo, "checkout", "-q", "-b", "unguarded", base)
        (repo / PLAIN_FILE).write_text("x\n", encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "readme")
        readme_head = git(repo, "rev-parse", "HEAD")
        case(
            "stale but tolerable warns and passes",
            0,
            "merge the latest base branch into this branch to synchronize it",
            advanced,
            readme_head,
            repo,
        )

        # Case 2b: main ADDED a file the branch does not have. #719 Case A: it is
        # absent from the diff entirely, so a PR re-implementing it looks like a
        # first addition. Reported even though it cannot be "guarded" -- an
        # absent path is not a changed path.
        case(
            "a file added on base is reported as hidden",
            0,
            "hidden: " + NEW_HIDDEN_FILE,
            advanced,
            readme_head,
            repo,
        )
        case(
            "the hidden path is reported on a governed-only branch too",
            1,
            "hidden: " + NEW_HIDDEN_FILE,
            advanced,
            doc_head,
            repo,
        )

        # Case 3: linear history with main as an ancestor -- a fresh state
        # accepted by the gate.
        git(repo, "checkout", "-q", "-b", "rebased", advanced)
        (repo / DOC_FILE).write_text("doc3\n", encoding="utf-8")
        git(repo, "commit", "-qam", "doc only, rebased")
        rebased_head = git(repo, "rev-parse", "HEAD")
        case("fresh passes", 0, "fresh:", advanced, rebased_head, repo)

        # Case 4: `scripts/ci` is guarded even though it is not a normative
        # doc root, because CI gate scripts govern the pure-architecture repo.
        git(repo, "checkout", "-q", "-b", "ci-script", base)
        (repo / SCRIPT_FILE).write_text("# v3\n", encoding="utf-8")
        git(repo, "commit", "-qam", "ci script")
        script_head = git(repo, "rev-parse", "HEAD")
        case(
            "stale on scripts/ci fails",
            1,
            "guarded: " + SCRIPT_FILE,
            advanced,
            script_head,
            repo,
        )

        # Case 5: cannot decide. An unknown sha must not read as "fresh".
        case("unknown base is undecidable, not fresh", 2, "cannot be determined", "0" * 40, script_head, repo)
        case("missing shas are undecidable", 2, "both required", "", "", repo)

        # Case 9: merge --no-ff of the latest base. A merge commit is a valid
        # fresh state when the base tip is an ancestor of HEAD, even though the
        # history is no longer linear. The gate's only "fresh:" path is
        # `merge-base --is-ancestor BASE HEAD` returning 0, so that string is
        # proof the merge is accepted for the reason we claim.
        git(repo, "checkout", "-q", "-b", "merged", base)
        (repo / DOC_FILE2).write_text("term2\n", encoding="utf-8")
        git(repo, "commit", "-qam", "doc2 only")
        git(repo, "merge", "-q", "--no-ff", "-m", "merge main", further)
        merged_head = git(repo, "rev-parse", "HEAD")
        case("merge of the latest base is fresh", 0, "fresh:", further, merged_head, repo)

        # Case 10: the same merge, of a base that had already moved on when the
        # merge happened. The merge is real and clean and the branch is still
        # stale: freshness is about where the base tip is, not about which Git
        # verb produced the history.
        git(repo, "checkout", "-q", "-b", "merged-stale", base)
        (repo / DOC_FILE2).write_text("term3\n", encoding="utf-8")
        git(repo, "commit", "-qam", "doc2 only, again")
        git(repo, "merge", "-q", "--no-ff", "-m", "merge a stale main", advanced)
        stale_merged_head = git(repo, "rev-parse", "HEAD")
        case(
            "merging a stale base without overlapping guarded paths passes",
            0,
            "no overlapping guarded paths were found",
            further,
            stale_merged_head,
            repo,
        )

        # Case 11: main deletes a guarded file while the stale PR modifies it.
        # A deletion must count as a base-side change, even though the original
        # AMR `moved` diagnostic deliberately excludes deletions.
        git(repo, "checkout", "-q", "-b", "main-deletes-guarded", advanced)
        git(repo, "rm", "-q", DOC_FILE)
        git(repo, "commit", "-qm", "main deletes guarded document")
        deleted_base = git(repo, "rev-parse", "HEAD")

        git(repo, "checkout", "-q", "-b", "pr-modifies-deleted-guarded", base)
        (repo / DOC_FILE).write_text("stale PR modification\n", encoding="utf-8")
        git(repo, "commit", "-qam", "PR modifies guarded document")
        delete_conflict_head = git(repo, "rev-parse", "HEAD")

        case(
            "main deletion overlaps stale guarded PR modification",
            1,
            "guarded: " + DOC_FILE,
            deleted_base,
            delete_conflict_head,
            repo,
        )

        # Helper boundary checks (pure unit assertions, no extra repo copy).
        RESULTS.append((
            "GUARDED_ROOTS includes normative, bilingual, and scripts/ci",
            all(r in gate.GUARDED_ROOTS for r in ("00-governance", "14-ai-development", "docs/en", "docs/zh-CN", "scripts/ci")),
            f"GUARDED_ROOTS={sorted(gate.GUARDED_ROOTS)}",
        ))
        RESULTS.append((
            "names() parses NUL-separated paths preserving spaces",
            gate.names("\0docs/en/file with spaces.md\0\0scripts/ci/check.py\0README.md\0")
            == {"docs/en/file with spaces.md", "scripts/ci/check.py", "README.md"}
            and gate.names("") == set()
            and gate.names("\0\0") == set(),
            "names() mismatch",
        ))
        guarded_ok = all(
            gate.is_guarded(p)
            for p in ("00-governance", "00-governance/policy.md", "docs/en", "docs/zh-CN", "scripts/ci", "scripts/ci/check_branch_freshness.py")
        ) and all(
            not gate.is_guarded(p)
            for p in ("", "README.md", "00-governance-extra/file.md", "docs/english/spec.md", "docs/zh-CN-alt/spec.md", "scripts/ci-extra/tool.py")
        )
        RESULTS.append(("is_guarded() enforces exact and prefix boundaries", guarded_ok, "is_guarded() boundary mismatch"))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            undec_code = gate.undecidable("test reason")
        RESULTS.append((
            "undecidable() emits ::error:: and returns exit 2",
            undec_code == 2 and "::error::branch freshness cannot be determined: test reason" in buf.getvalue(),
            f"code={undec_code} out={buf.getvalue()!r}",
        ))

        # Case 12: whitespace-padded identical BASE/HEAD is fresh.
        case("whitespace-padded identical BASE/HEAD is fresh", 0, f"fresh: {base[:9]}", f"  {base} ", f"\t{base}\n", repo)

        # Case 13: unrelated orphan history fails closed (exit 2).
        git(repo, "checkout", "--orphan", "unrelated-orphan")
        git(repo, "rm", "-rfq", ".")
        (repo / "orphan.txt").write_text("orphan\n", encoding="utf-8")
        git(repo, "add", "orphan.txt")
        git(repo, "commit", "-qm", "orphan root")
        orphan_sha = git(repo, "rev-parse", "HEAD")
        git(repo, "checkout", "-q", advanced)
        case("unrelated orphan history fails closed", 2, "no merge base for", base, orphan_sha, repo)

        # Case 14: PR deletes a guarded file while base modifies it.
        git(repo, "checkout", "-q", "-b", "pr-deletes-doc", base)
        git(repo, "rm", "-q", DOC_FILE)
        git(repo, "commit", "-qm", "PR deletes guarded doc")
        pr_del_head = git(repo, "rev-parse", "HEAD")
        case("PR deletion overlaps base modification on guarded file", 1, "both-sides: " + DOC_FILE, advanced, pr_del_head, repo)

        # Case 15: base renames a guarded file -> blocks overlap on both old and new paths.
        git(repo, "checkout", "-q", "-b", "base-renames-doc", base)
        renamed_doc = "docs/en/00-governance/architecture-invariants-renamed.md"
        git(repo, "mv", DOC_FILE, renamed_doc)
        git(repo, "commit", "-qm", "base renames guarded doc")
        renamed_base = git(repo, "rev-parse", "HEAD")
        case("base rename blocks stale PR editing old guarded path", 1, "guarded: " + DOC_FILE, renamed_base, doc_head, repo)
        git(repo, "checkout", "-q", "-b", "pr-creates-renamed", base)
        (repo / renamed_doc).write_text("new file at renamed path\n", encoding="utf-8")
        git(repo, "add", renamed_doc)
        git(repo, "commit", "-qm", "PR adds renamed path")
        pr_new_renamed = git(repo, "rev-parse", "HEAD")
        case("base rename blocks stale PR adding new guarded path", 1, "guarded: " + renamed_doc, renamed_base, pr_new_renamed, repo)

        # Case 16: guarded path containing spaces is detected via NUL-delimited diff.
        spaced_doc = "docs/en/00-governance/spec with spaces.md"
        git(repo, "checkout", "-q", "-b", "base-spaced", base)
        (repo / spaced_doc).write_text("v1\n", encoding="utf-8")
        git(repo, "add", spaced_doc)
        git(repo, "commit", "-qm", "add spaced doc")
        base_spaced = git(repo, "rev-parse", "HEAD")
        (repo / spaced_doc).write_text("v2 on base\n", encoding="utf-8")
        git(repo, "commit", "-qam", "base updates spaced doc")
        base_spaced_next = git(repo, "rev-parse", "HEAD")
        git(repo, "checkout", "-q", "-b", "pr-spaced", base_spaced)
        (repo / spaced_doc).write_text("v2 on pr\n", encoding="utf-8")
        git(repo, "commit", "-qam", "PR updates spaced doc")
        pr_spaced = git(repo, "rev-parse", "HEAD")
        case("guarded path with spaces detected via NUL diff", 1, "guarded: " + spaced_doc, base_spaced_next, pr_spaced, repo)

        # Case 17: >20 conflicting guarded paths truncates output with '... and 2 more'.
        bulk_paths = [f"docs/en/00-governance/bulk_{i:02d}.md" for i in range(22)]
        git(repo, "checkout", "-q", "-b", "base-bulk", base)
        for p in bulk_paths:
            (repo / p).write_text("base bulk\n", encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "base adds 22 guarded docs")
        base_bulk = git(repo, "rev-parse", "HEAD")
        git(repo, "checkout", "-q", "-b", "pr-bulk", base)
        for p in bulk_paths:
            (repo / p).write_text("pr bulk\n", encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "PR adds 22 guarded docs")
        pr_bulk = git(repo, "rev-parse", "HEAD")
        bulk_code, bulk_out = run_gate(repo, base_bulk, pr_bulk)
        guarded_lines = [ln for ln in bulk_out.splitlines() if ln.startswith("  guarded: ")]
        RESULTS.append((
            "more than 20 conflicting guarded paths truncates output",
            bulk_code == 1 and len(guarded_lines) == 20 and "  ... and 2 more" in bulk_out,
            f"exit={bulk_code} guarded_lines={len(guarded_lines)}\n{bulk_out}",
        ))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    failed = [r for r in RESULTS if not r[1]]
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            print("  " + detail.replace("\n", "\n  "))
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
