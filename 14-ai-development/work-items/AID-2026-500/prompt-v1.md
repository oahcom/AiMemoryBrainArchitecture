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

Implement work item AID-2026-500, titled "Turn Merge group payload dependencies into a hard gate and converge the 23-context snapshot", in repository `oahcom/AiMemoryBrainArchitecture`, based on `main` commit `7dd452452b360867f87c2373c2c058f1009c2003`. The sponsor and accountable owner are `USER-PRINCIPAL-DELEGATED`; use the attribution string `user-authorized operator (delegated by account owner)`. The work-item date is 2026-12-01.

The platform requires 23 contexts on `main`, including `Merge group payload dependencies`, with `strict: true`. The repository snapshot still records 22 contexts, and the declaration block contains 23 lines including its documented-only entry. The snapshot, declaration block and recorded fingerprint were converged to 22 through the AID-2026-477 / AID-2026-512 lineage, leaving the newly required context as required-but-debt. The detector itself already reports `PASS 22 context(s)` on `main`; do not mischaracterize the detector's tree as the defect. The specific defect is in `.github/workflows/merge-group-payload-dependencies.yml`: detector exit status 1 is converted to a `::warning::` annotation followed by `exit 0`, preventing the required context from failing on a detected violation.

Deliver the following four implementation behaviours. First, change the workflow so detector exit status 1 emits an error annotation and exits 1. Preserve the existing exit-status-2 `INCOMPLETE` handling and fail-closed behaviour. Second, append `Merge group payload dependencies` to `scripts/ci/config/main-required-contexts.json`, making the snapshot contain 23 contexts, and append it to the `declared-check-contexts` block in `14-ai-development/PR-GOVERNANCE-001.md`, making that block 24 lines including `Protection fingerprint`. Third, regenerate `scripts/ci/baselines/protection-fingerprint.json` so `fingerprint.contexts` records all 23 platform-required contexts. The platform's separate branch-summary view reporting 22 is not a repository-owned value to alter. Fourth, add a static regression test to `scripts/ci/test_check_merge_group_payload_dependencies.py` that verifies the workflow does not downgrade a nonzero detector result to a warning or success. The test must inspect the detector invocation and the exit-status-1 case branch robustly enough to detect a future reintroduction of the downgrade.

Keep the change bounded to the workflow, required-context snapshot, declaration block, fingerprint baseline, regression test, and this work item's records. Explicitly do not write branch protection or rulesets; modify any other workflow or checker; change detector logic; add an allowlist entry or exemption; or edit prose in `PR-GOVERNANCE-001.md` outside the declaration block. Do not alter unrelated snapshot entries, fingerprint fields, test behaviour, or governance language.

Record the task using the supplied work-item conventions. The Issue title must be imperative, omit the work-item ID prefix, and have no trailing period. The Issue body must use the sections `Problem`, `Required behaviour`, `Evidence to be supplied by the executor`, `Scope`, and `Status and authority` in that order. The Issue must distinguish the workflow wiring debt from detector behaviour and must not claim CI success, independent review, or Owner acceptance.

Create `14-ai-development/work-items/AID-2026-500/manifest.yaml` using schema version 2 and the established manifest field order. Preserve the supplied base commit, title, class `GATE/CI/TEST`, risk `R1`, status `IN_PROGRESS`, and ID status `CLAIMED`. Record the four implementation behaviours, all changed paths, local verification commands and their exact observed results, and the distinction between the 23-context fingerprint and the platform's 22-context branch-summary view. Leave every specified `__PLACEHOLDER__` unchanged for mechanical substitution. Record review as pending, reviewer identity as unassigned, and acceptance as unassigned; assert no Owner acceptance.

Create `14-ai-development/work-items/AID-2026-500/session-evidence.md` with the established document metadata and session-evidence structure. Identify the implementation session as `__CONV__`, the work item as `AID-2026-500`, the pull request as `__PR__`, and the base commit as `7dd452452`. Describe the four deliverables and distinguish AI-visible authored output from executor-supplied verification. Do not claim independent review or acceptance.

Add exactly one row to `14-ai-development/work-items/INDEX.md` in the established nine-column order. Use the specified Issue, prompt hash, byte-count and blob-hash placeholders without modifying them. Describe implementation as `IN_PROGRESS`, identify review as `NOT_ASSIGNED`, and acceptance as `PENDING`.

The executor has supplied the following verification facts as authoritative implementation evidence dated 2026-12-01: a fixture workflow containing `PR_BODY: ${{ github.event.pull_request.body }}` makes the detector exit 1; the live repository reports `MERGE GROUP PAYLOAD DEPENDENCIES: PASS 23 context(s)`; the declared-context checker reports `CONTEXT COUNTS: declared=24 required=23 produced=76`, with both mismatch lists empty and `PASS`; the protection-fingerprint checker reports `PROTECTION FINGERPRINT: 0 field(s) changed, 0 loosened, 0 tightened`; the merge-group payload dependency test suite reports 15 tests, `OK`; the new regression test was mutation-tested and fails when the warning/`exit 0` branch is restored; and the regenerated fingerprint's `fingerprint.contexts` has 23 entries. Record these as local/executor-reported results, not as a claim that CI has passed or that the work has received independent review or Owner acceptance.

Keep the records concise, auditable and consistent with the stated scope. Do not invent commit, pull-request, Issue, conversation, prompt hash, byte-count or blob-hash values. Do not expand the task into adjacent governance cleanup. The deliverables are the Issue title and body, archived prompt, complete manifest, session evidence record, and one INDEX row.
