---
document_metadata:
  domain: ai-development
  role: review-report
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-02"
      last_verification_note: "All three checker results were reproduced locally on origin/main 44b05c15dc; the CI conclusions were read from the GitHub check-runs API for the head SHAs of #2240, #2212 and #2238."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# M20-RATCHET-DRIFT: Attribution and Minimum Remediation for Three Persistent CI Failures

## 1. Executive conclusion

All three checks have identifiable paths back to green without changing workflows. However, they represent three different failure classes:

- **Session identity ratchet:** Two new violations originate in existing work-item manifests. These are data-compliance defects; baseline expansion is explicitly prohibited.
- **Work Item manifest schema:** Two new work items are outside the frozen baseline. They must satisfy the current schema; this is not a baseline-generator omission.
- **Session Evidence:** PR descriptions incorrectly use AID work-item identifiers as GitHub Issue identifiers. This is a PR-body formatting error, not a validator regression.

## 2. Session identity ratchet: the two new violations

The checker, `scripts/ci/check_session_identity.py`, scans the entire work-item tree. The observed result is 91 violations, 89 baselined, 2 new, and 0 stale.

The two new violations are:

| File | Violation | Minimum remediation owner |
|---|---|---|
| `14-ai-development/work-items/AID-2026-830/manifest.yaml#1` | `SESSION_FIELD_MISSING`: missing `session_reference_status` | Original AID-2026-830 contributor or successor lane |
| `14-ai-development/work-items/AID-2026-930/manifest.yaml#1` | `SESSION_RECORDED_SENTINEL`: `RECORDED` contradicts `NOT_RECORDED` | Original AID-2026-930 contributor or successor lane |

For 830, add `session_reference_status` consistently with the actual evidence. For 930, reconcile `implementing_ai_session` and `session_reference_status` according to the actual evidence. Do not fabricate a RECORDED status merely to satisfy the checker.

The baseline is `scripts/ci/baselines/session-identity.txt`, containing 89 entries. Its header explicitly states that the ratchet may only shrink and entries must never be added.

`--write-baseline` refuses expansion when new violations exist. `--bootstrap-baseline` cannot bypass the restriction when a baseline already exists.

**Decision: fix the manifests, not the baseline.** Neither file belongs to the pending PRs' change surfaces. Remediation belongs to the respective work-item contributors or successor lanes. This is existing data-governance work and must not be transferred to ordinary PR authors.

## 3. Work Item manifest schema: why AID-823 is absent from the baseline

The baseline file is:

`14-ai-development/reports/work-item-manifest-ac4-baseline.json`

It contains only two fields, `baseline_tree` and `cohort_tree`; it is not a per-violation allowlist.

- `baseline_tree`: `5be0d93f305ca0c1790abe41b4eb23cd7c71a6a0`, containing 130 manifests.
- `cohort_tree`: `e47dd6f0`, containing 83 manifests.

Membership is determined by whether a manifest path exists in the baseline tree, not by matching error text.

The current new noncompliance is:

- `AID-2026-823`: missing `scope`, `evidence`, `documentation`, and `implementation`.
- `AID-2026-946`: missing the same four top-level fields.

823 was introduced by `7d06637fcf` (#2217), and 946 by `6665159451` (#2218). Both were created after the November 27, 2026 baseline and therefore are absent from its 130 manifest paths.

The observed `regressions: 0` confirms that no existing manifest has regressed.

**Decision: fix the manifests, not the baseline.** The owners are the respective AID-2026-823 and AID-2026-946 agent-integration lanes. This is not a generator omission or a legacy compatibility issue. Although 823 does not violate the Session identity check, its real UUID and other session-evidence fields do not substitute for the four required top-level fields in this schema check.

## 4. Session Evidence: PR-body parsing rules and minimum remediation

Source: `scripts/governance/session_evidence/validate.py`.

The original regex used by `parse_related_issues()` is:

```python
r"https://github\.com/[^/\s]+/[^/\s]+/issues/\d+/?|(?<![\\#\w])#\d+"
```

`_normalise_issue_reference()` validates issue numbers and URLs using:

```python
re.fullmatch(r"#\d+", value)
```

```python
re.fullmatch(
    r"https://github\.com/([^/]+)/([^/]+)/issues/(\d+)/?",
    value,
)
```

Consequently, `Related issue(s)` accepts only `#NNN` or a GitHub Issue URL.

**AID-2026-xxx has never been supported by this field.**

`git log -S 'no parseable Related Issues' -- scripts/` identifies only `ebadbe843e` (#965). The original regex introduced in that commit also accepted only `#NNN` and GitHub Issue URLs. It never included an AID identifier branch.

AID identifiers belong to a different field, `Work Item ID`, whose recognition rules were introduced by `29eea143a3` (#1077). Thus, `Work Item ID: AID-2026-833` is valid, but putting `AID-2026-833` in `Related issue(s)` is not.

Reproduction against live PR descriptions:

- #2240: `AID-2026-833` in both Related Issues and the mapping-table cell causes both parsers to fail.
- #2212: multiple AID identifiers in Related Issues cause parsing failure.
- #2238: missing Related issue(s) causes parsing failure.
- Replacing both #2240 occurrences with `#2212` makes both parsing operations succeed.

The `.github/PULL_REQUEST_TEMPLATE.md` does not provide a value-format example for Related issue(s). Section 3.2 of `prompt-and-evidence-template.md` specifies the format for manifest `issue_refs`, but does not define the PR field in reverse. `PR-GOVERNANCE-001.md` contains no Related issue guidance, and the validator's `PR_FIELD_GUIDANCE` lists field names without value formats.

**Decision: the constraint is reasonable, but the documentation is incomplete.**

The minimum fix is to correct the PR body: use actual GitHub Issue numbers in `#NNN` or canonical URL form, and reserve AID identifiers for `Work Item ID`. The per-Issue mapping table must also use GitHub Issue numbers.

Broadening the regex is not an equivalent low-cost fix. Downstream `check_03_issue_policy_declarations` and `_load_issue_temporal_metadata` use parsed numbers to request GitHub Issue objects, read their declarations and `userContentEdits`, and enforce one mapping-table row per Related Issue. AID work items have no corresponding GitHub Issue object. Supporting AID identifiers would therefore require redesigning downstream issue mapping, declaration retrieval, and per-Issue table constraints. That requires a separate work item and has substantially higher cost than correcting PR descriptions.

## 5. Priority: which check is most likely to block all PRs if required contexts tighten

**First priority: Session Evidence.**

The determining criterion is evidence of required-context status, not whether a check currently appears in PR check-runs:

1. `protection-fingerprint.json` and `main-required-contexts.json` currently each record three required contexts. None of these three checks is included.
2. Section 7 of `PR-GOVERNANCE-001.md` records 16 historical required contexts, including `Session Evidence` and the two self-test contexts, but excluding the other two checks.
3. The November 29, 2026 live record of 19 required contexts also excludes `Work Item manifest schema`.
4. Comments in `session-evidence.yml` explicitly identify all three jobs as required contexts. The identity-ratchet workflow has no push job.

Therefore, if required-context configuration tightens again, Session Evidence has the strongest documented historical authorization and required-context evidence among these three checks. A failing PR body can directly block every PR that does not follow the required description format.

Although `Session identity ratchet` scans the entire tree and its two main-branch violations cause the corresponding context to fail on every PR, the available evidence does not establish that it is currently a required context.

`Work Item manifest schema` also continues to fail, but neither the 16-context nor the 19-context record includes it. Its current failure therefore does not establish that it will block all PRs.

## 6. Final ruling

All three checks have identifiable remediation paths, but ownership differs:

- **830/930:** Fix the existing manifests. The original contributors or successor lanes are responsible. Baseline expansion is prohibited.
- **823/946:** Add the four missing top-level manifest fields. The agent-integration lanes are responsible. Do not add baseline entries.
- **Session Evidence:** Correct Related issue(s) and mapping-table values in PR descriptions. The respective PR authors are responsible. Do not broaden the regex.

Session Evidence is the most likely global PR blocker if required contexts tighten. Restoring all three checks is not one unified CI-code change; it requires three independent data-governance actions, with the first two owned by their original work-item lanes.

## Appendix: reproduction commands and raw numbers

Measurement base: `origin/main` @ `44b05c15dca41cdf985c938521ece85a2c69ae5b`, isolated worktree, read-only.

```
python scripts/ci/check_session_identity.py --baseline scripts/ci/baselines/session-identity.txt
→ SESSION IDENTITY: 91 violations, 89 baselined, 2 new
→ SESSION IDENTITY INVENTORY: no_evidence_section=32

python scripts/ci/check_work_item_manifest_schema.py --tree HEAD \
    --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json
→ Manifest schema v2: total=348 compliant=227
→ new_manifest_noncompliance: 8 across 2 manifests (2 not present in baseline tree)
→ regressions: 0

git ls-tree -r --name-only 5be0d93f305ca0c1790abe41b4eb23cd7c71a6a0 -- 14-ai-development/work-items
→ 130 manifest paths; neither AID-2026-823 nor AID-2026-946 is among them
```

CI side (GitHub check-runs API, read by head SHA):

| PR | head | Session Evidence | Work Item manifest schema | Session identity ratchet |
|---|---|---|---|---|
| #2240 | `46e1c51a24b8` | failure | failure | failure |
| #2212 | `878cec347152` | failure | failure | failure |
| #2238 | `0602f5111fd5` | failure | failure | failure |

`#2240` merged at 2026-12-02T09:59:02Z (merge commit `f2d9d998ed350bd375daca9b8a68762b9e2adccb`); the three failures did not block that merge.
