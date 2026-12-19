---
document_metadata:
  domain: ai-development
  role: work-record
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
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-1152/session-evidence-remediation-2026-12-18.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-18"
      last_verification_note: "Forward-fix remediation addendum preserving truthful implementation.status=IMPLEMENTED, pinning prompt_file_commit_sha to 01e628f19e4e50e4b1479f208863b0846a8549f3 (prompt_commit_trace_initial_registration: false), and superseding 5 stale intermediate blob SHAs in DM-14 frozen AID-2027-1152/session-evidence.md; not Owner ratification."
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
    canonical_scope: "Forward-fix governance remediation addendum for AID-2027-1152 (PR #4012)."
    canonical_scope_id: "ai-development/aid-2027-1152-session-evidence-remediation-2026-12-18"
    canonical_scope_keywords:
      - "session-evidence"
      - "remediation"
      - "issue-3201"
      - "aid-2027-1152"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence Remediation Addendum — AID-2027-1152 (PR #4012 / Issue #3201)

## 1. Remediation Purpose

Because `14-ai-development/work-items/AID-2027-1152/session-evidence.md` is content-frozen under `DM-14` (`historical-archive`), this additive remediation record documents two P1 governance/provenance fixes for `AID-2027-1152`:

- **Restored `check_prompt_commit_trace.py` commit traceability without downgrading lifecycle status:** `AID-2027-1152/manifest.yaml` preserves truthful `implementation.status: IMPLEMENTED`, sets `prompt_file_commit_sha: "01e628f19e4e50e4b1479f208863b0846a8549f3"` (the merged PR `#4012` commit that introduced `prompt-v1.md`), and sets `prompt_commit_trace_initial_registration: false`, satisfying commit traceability without invoking the initial-registration bootstrap exception.
- **Superseded stale intermediate blob SHAs (`session-evidence.md` §AI-visible output):**
  - `01-system-architecture/ATTENTION-COST-001.en.md`: supersedes `189e6dd6ee6a9389ad8585d2d5bbfb2137bea189` with merged PR `#4012` `manifest.yaml` pin `d9a85c893f7e1bea306ee48ca7450266e734410f`.
  - `01-system-architecture/ATTENTION-COST-001.zh-CN.md`: supersedes `98cd4796eb2c0cc6a41c8e81e366ebd3c90a5616` with merged PR `#4012` `manifest.yaml` pin `b9b812db3c5963b1df639e506284ede5fb9d654a`.
  - `05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md`: supersedes `0406be05f5ddc0ac7253b2a83fbc790ba3633986` with merged PR `#4012` `manifest.yaml` pin `095d110f2287fc00540a0ce3d3b4baa523732600`.
  - `docs/en/05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md`: supersedes `feb71889d2ffe515c9b7f06b6d4abc04d00c9128` with merged PR `#4012` `manifest.yaml` pin `aa16ac01ed9ffaa389a34f22972949066db36eb7`.
  - `docs/zh-CN/05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md`: supersedes `339993d4a57c2ae67a56b7b8b0947079999dda7f` with merged PR `#4012` `manifest.yaml` pin `5f25f820be749c7109723f35299e89b4d3fc7eff`.

## 2. Session role / use case

Forward-fix docs-only governance remediation on `release/2026-12-18` (`99138d0e676b10895b64a3b7fbf026c62da6fd68`) for merged PR `#4012` (`01e628f19e4e50e4b1479f208863b0846a8549f3`).

## 3. Actual AI input

Operator instruction to verify and forward-fix P1 docs-only defects across historical PRs `#3975`, `#4028`, `#3996`, `#4012`, and `#4092` without modifying `crates/**` or DM-14 frozen historical archive files.

## 4. AI-visible output

Preserved truthful `implementation.status: IMPLEMENTED`, pinned `prompt_file_commit_sha` to `01e628f19e4e50e4b1479f208863b0846a8549f3` (`prompt_commit_trace_initial_registration: false`), added `14-ai-development/work-items/AID-2027-1152/session-evidence-remediation-2026-12-18.md`, and registered its exact Git blob pin in `14-ai-development/work-items/AID-2027-1152/manifest.yaml`.

- `implementation.implementation_commit_sha` is also pinned to `01e628f19e4e50e4b1479f208863b0846a8549f3` (the PR #4012 squash commit that landed all 25 in-scope architecture files and `prompt-v1.md`), closing both prompt and implementation commit-trace provenance dimensions.
