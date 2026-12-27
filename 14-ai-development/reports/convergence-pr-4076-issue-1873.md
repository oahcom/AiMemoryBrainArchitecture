---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-pr-4076-issue-1873.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-pr-4076-issue-1873.md"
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
        - "14-ai-development/reports/convergence-pr-4076-issue-1873.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-27"
      last_verification_note: "Non-retroactive Schema V2 combine convergence verification for PR #4076 (2bba3b192b18b99d3620fb552a4d401d19dc3c20): 4 conflict paths have exact main/release mode+blob parity; the other 5 paths are already present on release; release-side merge-tree result equals the release tree."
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
    canonical_scope: "Combine replay convergence verification record for PR #4076 onto release/2026-12-27."
    canonical_scope_id: "ai-development/convergence-pr-4076-issue-1873"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-4076"
      - "issue-1873"
      - "release-2026-12-27"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# Combine Replay Convergence Verification — PR #4076 (Issue #1873)

- **Tracking Issue**: #1873 (`OPEN`; retained as `Refs #1873`, not closed by this record)
- **Combined Commit**: PR #4076 (`2bba3b192b18b99d3620fb552a4d401d19dc3c20`)
- **Commit Parent**: `80de0d3468c9c8c862da560b0fb3bf64e9c46640`
- **Target Main Baseline**: `origin/main` (`579d047f57f3f370af9b919e02e9bc47eaed16f3`)
- **Target Release Branch**: `origin/release/2026-12-27` (`7b5019500d199aa75ae0d2ff17e4b06e56fbfd8b`)
- **Target Release Tree**: `001e89f15f420ffaaf9a71f74f7ea417d3a18216`

## Verification Summary

- The explicit three-way merge-tree check found **4 conflict paths**. Each conflict path has exact `(mode, blob_oid)` parity between `origin/main` and `origin/release/2026-12-27`; the common current blob is retained rather than replaying the older source blob.

| Conflict path | Mode | Main blob = release blob |
|---|---|---|
| `08-bmcp-protocol/protocol-index.md` | `100644` | `3c2b2c600c57cc23c3c25e253093a7582f29faff` |
| `08-bmcp-protocol/protocol-index.zh-CN.md` | `100644` | `d350cfc181cbb6a3b90779a605269f7d741bca59` |
| `docs/en/08-bmcp-protocol/protocol-index.md` | `100644` | `22836eafd775cca585aae3cf6f24829d599751e9` |
| `docs/zh-CN/08-bmcp-protocol/protocol-index.md` | `100644` | `558617b001972da2e28f98fb439a33bd3c370ebb` |

- The remaining **5 non-conflict paths** are already represented on the target release: both Umbrella #1873 ledger files have identical main/release/source blobs (`b0b671bceb21d2ee8f81d6850ac6add6ddff25b3` and `f2a32def4360e9ad5ae0844106a7ef04d9f5e82d`); the three `AID-2027-1243` work-item files are absent from current `origin/main` but match the release blobs exactly (`d609642a350b919fc0b272f8fad77d8387aecdcf`, `25b6e52124f5d1a2c14acf31350f82a2c6b24020`, `1bab973f249480052511986900a4f31427f96b9a`). Those release-only records are explicitly preserved.
- Re-running the merge-tree with release-side conflict resolution (`-X ours`) returned exit `0` and result tree `001e89f15f420ffaaf9a71f74f7ea417d3a18216`, exactly equal to the target release tree. This verifies zero net tree drift (`+0/-0`) without changing business files.
- This verification PR adds only three mirrored work-record files; it does not edit business/source files or `crates/**`.
