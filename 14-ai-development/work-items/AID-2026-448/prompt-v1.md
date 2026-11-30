---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-448/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authored task snapshot; original platform prompt transmission and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-448"
      - "Protection fingerprint"
      - "Branch protection baseline synchronization"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-448 — Protection fingerprint baseline synchronization

## Task

Restore complete, authorized Protection fingerprint verification on
the `main` branch of:

`oahcom/AiMemoryBrainArchitecture`

Base branch:

`main`

Exact base commit:

`f21a82040d7162fa4acf20d4343ce0565a41c7cd`

Work branch:

`fix/2026-11-30-protection-fingerprint-baseline-sync`

Work Item:

`AID-2026-448`

Date:

`2026-11-30`

Tracking Issue:

`NOT_ASSIGNED`

## Objective

Correct the Protection fingerprint workflow failure using the measured
branch protection configuration and an authorized root endpoint read.

There are two required corrections:

1. Ensure the workflow's dedicated credential can read
   `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`.
2. Synchronize `scripts/ci/baselines/protection-fingerprint.json`
   with the actual schema-v4 fingerprint measured from that endpoint.

The workflow must not silently accept summary-only verification as
complete compliance.

## Authoritative measurements

The Administration-authorized root endpoint returned HTTP 200 at:

`2026-11-30T08:37Z`

Its normalized fingerprint is:

```json
{
  "allow_deletions": false,
  "allow_force_pushes": false,
  "allow_fork_syncing": false,
  "block_creations": false,
  "contexts": [
    "BMCP conformance suite (hard gate)",
    "BMCP protocol index (hard gate)",
    "Bilingual docs coverage (ratchet)",
    "Branch freshness vs base",
    "GOV-DOC-001 structural checks",
    "GOV-DOC-002 metadata checks",
    "Repository hygiene (hard gate)",
    "Rust clippy (hard gate)",
    "Rust doctests (hard gate)",
    "Rust format (hard gate)",
    "Schema non-empty audit (hard gate)",
    "Session Evidence",
    "Session Evidence self-test (base)",
    "Session Evidence self-test (head)",
    "Session identity preflight",
    "Session identity ratchet",
    "Work-item claim uniqueness",
    "audit",
    "rust-workspace-test"
  ],
  "enforce_admins": true,
  "lock_branch": false,
  "required_conversation_resolution": false,
  "required_linear_history": false,
  "required_pull_request_reviews": null,
  "required_signatures": false,
  "strict": true
}
```

The summary endpoint reports:

- enabled: true
- enforcement_level: everyone
- the same nineteen contexts

The root payload does not contain the
`required_pull_request_reviews` key.

The reviews sub-endpoint separately returns HTTP 200 with:

- dismiss_stale_reviews: false
- require_code_owner_reviews: false
- require_last_push_approval: false
- required_approving_review_count: 1

Do not replace the root-derived fingerprint value of null with
the sub-endpoint object. Record the discrepancy explicitly.

The empty rules endpoint response means there is no branch ruleset
in the supplied measurement. Legacy branch protection is in use.

## Failure diagnosis

Workflow run:

`46373306503`

Job:

`141694932597`

Failed run Head:

`e7ecf40dc41850ddec3a853d6a32f17e93056e4a`

The workflow credential received HTTP 403 from `/protection`.

The checker entered summary-only mode.

Summary-only mode compares three fields and marks eleven full
fingerprint fields UNVERIFIABLE.

The checker unconditionally returns exit code 2 in this mode.

This is the actual failure mechanism.

The `contexts` TIGHTENED notice is not the failure cause.
Full-mode comparison of the old sixteen-context baseline against
the measured nineteen-context live configuration returned rc=0
with one tightened field and zero loosened fields.

## Credential decision

Keep the dedicated secret name:

`PROTECTION_FINGERPRINT_TOKEN`

Rotate its value to a credential that has been verified to receive
HTTP 200 from the root `/protection` endpoint.

Do not switch to `REPO_ADMIN_TOKEN` merely because that secret exists.

The dedicated secret keeps the credential purpose narrow and avoids
unnecessary coupling to a broadly named administrative token.

The secret rotation is an external repository configuration
operation. The repository workflow change must not claim that the
rotation has occurred.

Add explicit workflow diagnostics for degraded HTTP 401, 403 or 404
responses while preserving the checker exit status.

## Baseline requirements

The new baseline must:

- retain schema version 4;
- include all twelve fingerprint fields;
- include exactly the measured nineteen contexts;
- use strict=true;
- use enforce_admins=true;
- use required_pull_request_reviews=null;
- preserve all measured boolean values;
- use summary enabled=true;
- use summary enforcement_level=everyone;
- include exactly the measured nineteen summary contexts.

Serialization must match the checker's stable baseline contract:

`json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"`

Use UTF-8.

Preserve the existing historical experiment metadata for PR #1038.
Do not invent the new PR number or dispatch run ID.

Document the new 2026-11-30 measurement in evidence.md.

## Required scope

Create:

- `14-ai-development/work-items/AID-2026-448/manifest.yaml`
- `14-ai-development/work-items/AID-2026-448/evidence.md`
- `14-ai-development/work-items/AID-2026-448/session-evidence.md`
- `14-ai-development/work-items/AID-2026-448/prompt-v1.md`

Append one registration row to:

`14-ai-development/work-items/INDEX.md`

Replace the complete contents of:

`scripts/ci/baselines/protection-fingerprint.json`

Replace the complete contents of:

`.github/workflows/protection-fingerprint.yml`

The work-item records must describe the supplied measurements faithfully.

## Required non-goals

Do not:

- modify `scripts/ci/check_protection_fingerprint.py`;
- modify existing assertions in
  `scripts/ci/test_check_protection_fingerprint.py`;
- remove any fingerprint field;
- weaken the comparison direction;
- treat tightened fields as loosened fields;
- change summary-only exit code 2;
- allow summary-only baseline writes;
- change the nineteen required contexts;
- change branch protection settings;
- change rulesets;
- modify the declared required-context list;
- claim that the root reviews field is populated;
- replace the root reviews null with a sub-endpoint value;
- claim that the old `enabled=false` observation is current;
- claim CI success before it occurs;
- claim review approval, merge or Owner acceptance before it occurs.

The declared-context check already reports twenty declared,
nineteen required, and no missing or unproduced contexts.
No declaration-block change is required.

The existing English governance-document statements
`17 platform-required contexts` and `strict: false` are known
stale statements. Leave them out of this PR. Record the discrepancy
in evidence.md and reserve bilingual correction for a separate
work item.

## Verification requirements

After authoring and mechanical prompt pinning, run:

```powershell
python scripts/ci/test_check_protection_fingerprint.py

python scripts/check_document_management.py --require-changed origin/main

python scripts/ci/check_manifest_blob_pins.py --commit HEAD

python scripts/check_traceability.py --index-only

python scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline "14-ai-development/reports/work-item-manifest-ac4-baseline.json"
```

Record exact command outputs and actual exit codes.

Do not describe results from origin/main as results on the new PR Head.

The historical failed run is not a successful verification.

The local full-mode rc=0 measurement is not a new-Head verification.

The pull request must remain HOLD until the exact Head is verified,
the credential is confirmed, and the required independent review
and acceptance conditions are satisfied.

## Attribution

The exact original platform session identifier is NOT_RECORDED.

Prompt transmission provenance is NOT_VERIFIED.

The prompt snapshot is a repository evidence artifact, not an
authenticated platform transcript.
