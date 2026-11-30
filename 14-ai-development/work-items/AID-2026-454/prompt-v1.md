---
document_metadata:
  domain: ai-development
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-454/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "This task input and its supplied workflow and live-protection measurements are operator-supplied; independent reproduction and review are not claimed."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Record-correction task input for AID-2026-454: the protection-drift statement in AID-2026-434."
    canonical_scope_id: "ai-development/aid-2026-454-record-correction-prompt"
    canonical_scope_keywords:
      - "AID-2026-454"
      - "protection fingerprint"
      - "required contexts"
      - "record correction"
      - "issue 1555"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Prompt v1 — AID-2026-454

## Task

Author a documentation-only governance work item correcting an inaccurate protection-drift statement in the merged evidence record AID-2026-434.

The correction must be based on the measured repository and workflow evidence supplied below.

The deliverables are:

1. `evidence.md` body.
2. `prompt-v1.md` body.
3. `session-evidence.md` body.
4. Manifest status fields.
5. An INDEX table row.
6. A pull-request body satisfying the repository PR-body parser.

## Repository and carrier context

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Branch: `gov/aid-2026-454-protection-record-correction`
- Base: `origin/main`
- Base commit: `3f32aafa56763e349276cffdb17897d22971a6cc`
- New work item: `AID-2026-454`
- Related issue: #1555
- Issue title: Fail Closed When Protection Fingerprint Fields Are Unverifiable
- Issue state: closed
- Issue #1555 predates the policy effective date `2026-12-01T00:00:00Z`.
- Required PR mapping classification: `LEGACY_UNDECLARED`
- Required mapping evidence reference: `N/A`

The work item identifier was probed free. The remote claim-branch query returned identifiers AID-2026-400 through AID-2026-450, with AID-2026-454 absent.

## Defect to correct

The merged work item:

`14-ai-development/work-items/AID-2026-434/`

contains three incorrect statements asserting that live `strict=false`:

1. `evidence.md`, section `Scope`: the paragraph stating that live `strict=false` differs from recorded `strict=true` and is `LOOSENED`.
2. `evidence.md`, section `Remaining live protection drift`: the bullet stating `strict=false` while the recorded baseline expects `strict=true`.
3. `manifest.yaml`, key `scope.live_protection_observation`: the sentence stating that live strict is false and classified as `LOOSENED`.

These assertions originated from the degraded summary-endpoint fallback:

`DEGRADED: /protection returned HTTP 403`

That fallback produces 11 `UNVERIFIABLE` lines and a `SUMMARY-ONLY` fingerprint and exits 2. It does not compare `strict`.

The fallback itself is not defective. The defect is using its output to assert a specific `strict` drift that was never measured.

## Authoritative evidence supplied

Workflow: `Protection fingerprint`

Workflow file:

`.github/workflows/protection-fingerprint.yml`

Successful run:

- Run ID: `46377093765`
- Head: `0085ca713abccea73ca4088c1d8193548a9028f9`
- Created: `2026-11-30T07:52:33Z`
- Conclusion: `success`
- Relevant live comparison: Step 5, `Check live protection fingerprint`
- Checker exit status: `0`

This was the first run after PR #1755 replaced `secrets.GITHUB_TOKEN` with `secrets.PROTECTION_FINGERPRINT_TOKEN`, allowing the full `/protection` endpoint to return HTTP 200 with an Administration-scoped credential.

Step 5 measured:

| Field | Recorded | Live | Direction |
|---|---|---|---|
| `strict` | `true` | `true` | `UNCHANGED` |
| `contexts` | 16 | 19 | `TIGHTENED` |
| `required_signatures` | `false` | `false` | `UNCHANGED` |
| `enforce_admins` | `true` | `true` | `UNCHANGED` |
| `required_linear_history` | `false` | `false` | `UNCHANGED` |
| `allow_force_pushes` | `false` | `false` | `UNCHANGED` |
| `allow_deletions` | `false` | `false` | `UNCHANGED` |
| `block_creations` | `false` | `false` | `UNCHANGED` |
| `required_conversation_resolution` | `false` | `false` | `UNCHANGED` |
| `lock_branch` | `false` | `false` | `UNCHANGED` |
| `allow_fork_syncing` | `false` | `false` | `UNCHANGED` |
| `required_pull_request_reviews` | `null` | `null` | `UNCHANGED` |

The recorded contexts are the following 16 entries:

- `BMCP conformance suite (hard gate)`
- `BMCP protocol index (hard gate)`
- `Bilingual docs coverage (ratchet)`
- `Branch freshness vs base`
- `GOV-DOC-001 structural checks`
- `GOV-DOC-002 metadata checks`
- `Repository hygiene (hard gate)`
- `Rust clippy (hard gate)`
- `Rust doctests (hard gate)`
- `Rust format (hard gate)`
- `Schema non-empty audit (hard gate)`
- `Session Evidence`
- `Session Evidence self-test (base)`
- `Session Evidence self-test (head)`
- `audit`
- `rust-workspace-test`

The live set consists of those same 16 plus exactly:

- `Session identity preflight`
- `Session identity ratchet`
- `Work-item claim uniqueness`

Therefore:

- Added contexts: 3
- Removed contexts: 0
- Direction: `TIGHTENED`
- `strict`: unchanged
- `required_pull_request_reviews`: unchanged, `null` to `null`
- Changed fields: 1
- Loosened fields: 0
- Tightened fields: 1

The exact authoritative summary line is:

`PROTECTION FINGERPRINT: 1 field(s) changed, 0 loosened, 1 tightened`

An independent live read on 2026-11-30 of:

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`

returned HTTP 200 and confirmed `strict=true`, the identical 19-context set, and `required_pull_request_reviews=null`.

The baseline file remains unchanged. Its `strict` value is `true` and its contexts contain the 16 recorded entries.

## Fixture exclusion

Step 4 of the workflow contains offline test fixtures that print simulated loosened and degraded output. In particular, fixture output includes an `enabled` loosened field and `SUMMARY-ONLY`/`UNVERIFIABLE` lines.

These are not the live comparison.

Step 5 is the authoritative live comparison. Do not use a full-log grep that conflates Step 4 fixtures with Step 5 results.

## Required correction

The record must state that:

- The three historical `strict=false` assertions are incorrect.
- `strict=true` recorded and `strict=true` live are `UNCHANGED`.
- The only measured drift is `contexts`, `TIGHTENED` by exactly three added contexts.
- The added contexts are named explicitly.
- `required_pull_request_reviews` is `null` in both configurations and `UNCHANGED`.
- The checker reported zero loosened fields and exited 0.
- The successful run, commit head, Step 5, and exact summary line are identified.
- The independent live re-read is identified.
- The fallback itself is not defective.

## Historical record disposition

AID-2026-434's files are left unchanged.

AID-2026-454 is the authoritative correction and restatement. It must explicitly say that the false sentences remain in the historical record and must not be relied upon.

## Authoring and execution boundary

The AI is authorized to author repository governance record text only.

The AI is not authorized to:

- Commit or push changes.
- Open or merge a pull request.
- Execute repository gates.
- Change repository files or settings.
- Modify checker code, baseline JSON, or workflows.
- Change branch protection or required contexts.
- Assert CI success for the new work item.
- Assert merge, independent review, or Owner acceptance.

The operator collects evidence, lands the supplied text byte-for-byte, runs the gates, pushes, and merges.

The question of synchronizing the baseline to the 19-context live configuration is a separate governance decision and is not performed by this work item.

## Honesty requirements

Do not invent identifiers, hashes, timestamps, test results, review results, acceptance results, or execution outcomes.

Use `NOT_RECORDED` for session identity and `NOT_VERIFIED` for provenance.

At authoring time, no new-work-item CI or repository execution has occurred.
