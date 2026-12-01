---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Prompt text as transmitted to the implementing ChatGPT session. Bytes and digest are measured from the committed blob; the platform-side transmission record is not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Task: make the review-contract baseline anchor event-independent (merge_base)

You are producing the exact edit blocks for a repository-hygiene gate fix. Repo: `oahcom/AiMemoryBrainArchitecture` (Python 3, stdlib only). Output must be mechanical: verbatim `---OLD---` / `---NEW---` blocks in the format given at the end. Do not paraphrase the code, do not reformat unrelated lines, do not change logic beyond what is specified.

## Established facts (do not re-derive, do not challenge)

`.github/workflows/repository-hygiene.yml` passes:

```yaml
BASE_SHA: ${{ github.event_name == 'merge_group' && github.event.merge_group.base_sha || github.event_name == 'pull_request' && github.event.pull_request.base.sha || github.event.before }}
...
python3 scripts/ci/check_repository_hygiene.py \
  --base "$BASE_SHA" \
  --head "$HEAD_SHA"
```

`pull_request.base.sha` is the base tip **at event time**, not live main, not the merge-base.

`scripts/ci/check_repository_hygiene.py` prints `review_contract_base={base_commit}` from `_review_scan_summary(base_commit, ...)`, and the review-contract baseline is read from the `--base` tree and intersected with base-side findings (`baseline_source=base`, `baseline_policy=base_inventory_intersect_base_findings`).

Controlled experiment, same head `3e51a5704`, same script:

| base passed as `--base` | result |
|---|---|
| the stale base from the event payload | `Repository hygiene (hard gate)` FAILURE |
| current main tip `3d39fdedb` | exit 0: `index membership 266/266`, `new_findings=0`, `violation_count=0`, `admission passed 5 new path(s)` |

Scale: at one point 5 of 6 open PRs had this check red as a required context. `rerun-failed-jobs` replays the same event payload, so the red can never self-heal.

## Semantics that decide the fix

- `merge_base = git merge-base(base, head)` is event-independent and stable: for a fixed head it does not move when the base branch advances, so gate results are deterministic and `rerun` / `update-branch` both converge.
- `--base` is an event snapshot and is inherently not reproducible.
- `check_new_paths()` already uses `merge_base` (`baseline_paths = tree_paths(root, merge_base)`). The defect is that review-contract and new-path admission use different anchors. The fix aligns them: review-contract uses `merge_base` too. This introduces no new concept.

## Required change (scope is strict)

1. In `check_review_contract(root, base_commit, head_commit, head_paths)`, compute the merge-base of `(base_commit, head_commit)` inside the function and use **that** commit's tree as the review-contract baseline source: `base_paths`, `_read_review_baseline(root, <anchor>, base_paths)`, and `_review_findings(root, <anchor>, base_paths)` must all use the merge-base anchor instead of `base_commit`. The merge-base must be validated with the module's existing `FULL_SHA_RE` (same guard style as `check_new_paths`) and must be computed with the existing `run_git` helper. Keep the function signature unchanged — `scripts/ci/tests/test_review_contract_baseline.py` calls it positionally as `(root, base, head, head_paths)`.
2. Keep `--base` for every other purpose: the `base` argument of `check_new_paths`, and the `base=` field in the new-file-admission log line.
3. Print both anchors distinctly, without silently redefining an existing field's meaning beyond this explicit split:
   - `review_contract_base=<merge_base>` (the anchor actually used)
   - `review_contract_event_base=<--base>` (the event-supplied commit, unchanged value)
   These two lines must appear in both the bootstrap branch's summary and the ratchet branch's `_review_scan_summary` output. `_review_scan_summary` may gain a parameter for the event base; call sites must be updated consistently.
4. Do **not** touch the decision logic: `evaluate_review_ratchet`, `new_findings`, `baseline_growth`, `violation_count`, the bootstrap four-condition block, `REVIEW_BASELINE_PATH`, baselines, thresholds. Only the anchor source and the two printed fields change.
5. `scripts/test_check_repository_hygiene.py`: add exactly one new test method inside `class RepositoryHygieneTests`, named
   `test_review_contract_is_stable_across_two_base_commits`
   It must cover the core assertion: the same head with two different `--base` values (one old ancestor, one advanced base tip) yields the **same** review-contract result. Make the fixture discriminating: the advanced base tip must change the review-contract inputs in a way that would have produced a different review-contract outcome under the old anchor (e.g. the advanced base tip repairs a recorded finding and removes its baseline entry, while the head, branched from the old ancestor, still carries that finding and its baseline entry — under the old `--base` anchor that shows up as `review baseline growth` / a new finding; under the merge-base anchor it stays grandfathered). The test must assert on the printed `review_contract_*` lines and on the review-contract portion of the result, and must tolerate the new-path admission difference between the two bases (compare review-contract lines, not whole exit codes, unless your fixture keeps admission identical in both runs). Use the file's existing helpers (`self.seed_base`, `self.commit(...)`, `self.run_checker(base, head)`, `git(...)`); no new imports, no frameworks, no fixtures on disk.

## Existing code you are editing (verbatim, current state)

`scripts/ci/check_repository_hygiene.py`, the merge-base pattern already in use:

```python
def check_new_paths(root, base_sha, head_sha):
    """Check new paths in head tree relative to the merge-base tree."""
    base = resolve_commit(root, base_sha, "base SHA")
    head = resolve_commit(root, head_sha, "head SHA")

    merge_base = run_git([
        "-C",
        root,
        "merge-base",
        base,
        head,
    ]).decode("ascii").strip()

    if not FULL_SHA_RE.fullmatch(merge_base):
        raise RuntimeError("git merge-base returned an invalid commit SHA")

    baseline_paths = tree_paths(root, merge_base)
```

`_review_scan_summary` and `check_review_contract` (ratchet + bootstrap), verbatim:

```python
def _review_scan_summary(
    base_commit,
    head_commit,
    baseline_base,
    findings_base,
    findings_head,
    result,
):
    print(f"review_contract_baseline_version={REVIEW_BASELINE_VERSION}")
    print(f"review_contract_base={base_commit}")
    print(f"review_contract_head={head_commit}")
    print(f"review_contract_baseline_entries={len(baseline_base)}")
    print(f"review_contract_base_findings={len(findings_base)}")
    print(
        "review_contract_effective_baseline_entries="
        f"{len(result['effective_baseline'])}"
    )
    print(
        "review_contract_stale_baseline_entries="
        f"{len(result['stale_baseline'])}"
    )
    print(f"review_contract_head_findings={len(findings_head)}")
    print(f"review_contract_new_findings={len(result['new_findings'])}")
    print(f"review_contract_baseline_growth={len(result['baseline_growth'])}")
    print("review_contract_scan_complete=true")


def check_review_contract(root, base_commit, head_commit, head_paths):
    """Enforce the review contract against its recorded historical debt.

    The base tree's baseline is the only recorded authority; the base tree's
    findings decide which recorded entries still exempt anything; the head
    tree is the candidate. The baseline file may shrink but never grow, and no
    manifest is skipped because it appears in it.
    """
    base_paths = tree_paths(root, base_commit)

    baseline_base = _read_review_baseline(root, base_commit, base_paths)
    baseline_head = _read_review_baseline(root, head_commit, head_paths)

    findings_base = _review_findings(root, base_commit, base_paths)
    findings_head = _review_findings(root, head_commit, head_paths)

    if baseline_base is None and baseline_head is None:
        raise RuntimeError(
            f"'{REVIEW_BASELINE_PATH}' is absent from both the base tree and "
            "the head tree; the review contract has no recorded baseline"
        )

    violations = []

    if baseline_base is None:
        # ... (bootstrap block unchanged; it prints
        #      review_contract_baseline_version / _base / _head / _freeze /
        #      _bootstrap_entries / _freeze_findings / _base_findings /
        #      _head_findings / _scan_complete and returns violations)
```

and the ratchet tail:

```python
    result = evaluate_review_ratchet(
        baseline_base,
        baseline_head,
        findings_base,
        findings_head,
    )
    _review_scan_summary(
        base_commit,
        head_commit,
        baseline_base,
        findings_base,
        findings_head,
        result,
    )
```

and the CLI call site:

```python
        if args.base and args.head:
            base_commit = resolve_commit(root, args.base, "base SHA")
            review_violations = check_review_contract(
                root,
                base_commit,
                head_for_denylist,
                head_paths,
            )
            if review_violations:
                return 1
```

## Output format (strict, machine-applied)

Emit one block per contiguous edit, no prose inside blocks, no markdown fences around the whole answer's blocks. Exact shape:

```
===FILE: scripts/ci/check_repository_hygiene.py|REPLACE===
---OLD---
<exact current lines, including indentation, unique in the file>
---NEW---
<replacement lines>
===END===
```

Rules:
- `---OLD---` text must match the current file byte-for-byte (spaces, blank lines, quotes). Include enough surrounding lines to be unique.
- Several `REPLACE` blocks per file are fine; they must not overlap.
- Do not emit `---ANCHOR---` or `---INSERT---`; use `---OLD---`/`---NEW---` only.
- For the new test method, use a `REPLACE` block anchored on an existing neighbouring method boundary in `scripts/test_check_repository_hygiene.py` so the insertion point is unambiguous.
- Keep line width under 79 columns where the surrounding file already does.
- After the blocks, print a short `## Diff summary` listing which functions changed and why, and the exact new test method name.

Deliver the blocks only; no apologies, no alternatives.
