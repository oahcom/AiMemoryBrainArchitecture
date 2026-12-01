---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Execution prompt

Implement work item AID-2026-524, titled "Correct historical inventory selection in the red required-merges audit", in repository `oahcom/AiMemoryBrainArchitecture`, based on `main` commit `ff14b1b39a7d55715ac5cf2070d9ca7728dc2c76`. The work-item date is 2026-12-01.

The defect is in the historical inventory selection performed by `scripts/ci/check_red_required_merges.py`. The required-context inventory in `scripts/ci/config/main-required-contexts.json` was updated in commit `2b870e0ac6`, merged at `2026-12-01T02:15:54Z`, to include `Merge group coverage`, `Claim authority drift`, and `Required context drift`, while retaining `effective_from=2026-11-30T00:00:00Z`. The detector consequently applied contexts from a later inventory to three earlier 2026-11-30 merges: PR #1802, PR #1824, and PR #1827.

Treat this as a detector defect in historical inventory applicability. Do not describe the correction as a merge bypass, required-check exemption, or weakening of platform enforcement. The detector must read the inventory from each merge commit's own repository tree and select the unique interval that contains that merge's `merged_at` timestamp. Preserve each interval's original bounds and contexts; do not merge, union, deduplicate across intervals, or rewrite the interval history. Do not use the current working-tree inventory to decide which contexts applied to an earlier merge.

Implement the following behaviours:

1. For each merge SHA, retrieve the configured inventory file from that commit's tree. Cache the result by merge SHA so repeated use of the same merge commit does not cause repeated contents API requests.
2. Parse and preserve the complete inventory interval sequence. For a merge timestamp, require exactly one matching interval. A zero-match or multiple-match result is `INCOMPLETE`; do not fall back to a union, a nearest interval, or an all-time interpretation.
3. Treat a missing inventory file (HTTP 404) as unrecorded evidence. Record it separately; do not turn it into PASS, a red finding, or a ratchet violation, and do not let it prevent other pull requests from being evaluated.
4. Retain fail-closed handling for other API failures and malformed content, including rate limits, server errors, invalid base64, invalid UTF-8, invalid JSON, and a contents response whose type is not `file`. A custom `--required-contexts` repository path must be passed through the contents API path encoding correctly.
5. Preserve existing ratchet semantics: `MISSING` is an observation and does not increment the red/new-failure count. Actual red findings continue to be processed by the existing baseline and ratchet logic.
6. Add offline, injected-API regression coverage for the historical 19-context and 22-context intervals, unique/zero/multiple interval matching, one-fetch-per-merge-SHA caching, 404 isolation, API and decoding failures, and custom inventory-path handling. The tests must establish that each merge is evaluated against the inventory from its own merge commit.

Do not modify `scripts/ci/config/main-required-contexts.json`, `scripts/ci/baselines/red-required-merges.txt`, `.github/workflows/red-required-merges.yml`, `.github/workflows/gates.yml`, or `14-ai-development/PR-GOVERNANCE-001.md`. Do not write branch protection or rulesets. Do not add a required context, allowlist entry, or exemption. Do not expand the work into adjacent governance cleanup.

The exact changed-path boundary is:
- `scripts/ci/check_red_required_merges.py`
- `scripts/ci/test_check_red_required_merges.py`
- `14-ai-development/work-items/AID-2026-524/manifest.yaml`
- `14-ai-development/work-items/AID-2026-524/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-524/session-evidence.md`
- `14-ai-development/work-items/INDEX.md`

Record the task using the repository's established work-item conventions. Use work item ID `AID-2026-524`, class `GATE/CI/TEST`, risk `R1`, status `IN_PROGRESS`, and ID status `CLAIMED`. Sponsor, accountable owner, and Integration-Acceptance are `USER-PRINCIPAL-DELEGATED`. Use attribution `user-authorized operator (delegated by account owner)`. The base branch is `main`, the exact base commit is `ff14b1b39a7d55715ac5cf2070d9ca7728dc2c76`, and the date is `2026-12-01`. The implementing AI session is `6b0e6bc2-2380-83ec-92ef-1ddbdaf0a21f`.

Use these exact placeholders for executor-supplied identifiers and prompt provenance; do not invent replacement values:
- `__ISSUE__`
- `__PR__`
- `__HEAD_SHA__`
- `__PROMPT_SHA256__`
- `__PROMPT_BYTES__`
- `__PROMPT_BLOB__`

Create the Issue title and body, this archived prompt, a complete schema-version-2 manifest, a session-evidence record, and exactly one nine-column INDEX row. The Issue must distinguish the historical inventory-selection defect from any attempt to bypass merge enforcement. The PR record must distinguish local verification from exact-Head CI evidence. The manifest must record the supplied local test results and smoke-test summary verbatim, while leaving review pending and acceptance unassigned.

Executor-supplied verification facts dated 2026-12-01:

- `python -m unittest test_check_red_required_merges` reported `Ran 90 tests in 0.039s` and `OK`.
- `python -m unittest test_failure_set_diff` reported `Ran 10 tests in 0.001s` and `OK`.
- The real-API smoke test used:
  `--repo oahcom/AiMemoryBrainArchitecture --since 2026-11-29T10:57:57Z --limit 200 --baseline scripts/ci/baselines/red-required-merges.txt --format text`
- The resulting summary line was:
  `RED_REQUIRED_MERGES_SUMMARY total=1 red=0 missing=1 baselined=0 new=0 supersessions=25 filtered_out_of_window=81 unrecorded_inventories=0`
  and the command exited 0.
- Before the fix, the same scope reported:
  `RED_REQUIRED_MERGES_SUMMARY total=344 red=3 missing=341 baselined=0 new=3 supersessions=24 filtered_out_of_window=87`
  and exited 1.
- The executor attributes the three removed historical findings to later inventory contexts being applied outside their effective interval. The relevant historical PRs are #1802, #1824, and #1827.
- The executor reports that the fix did not modify the required-context snapshot, red-required-merges baseline, the two named workflows, governance policy, or platform branch protection.

Record these as executor-supplied local results. Do not claim a new exact-Head GitHub Actions run passed, do not claim independent review, and do not claim Owner acceptance.
