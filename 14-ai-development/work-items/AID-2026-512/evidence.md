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
        - "14-ai-development/work-items/AID-2026-512/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Evidence authoring record. The new PR Head, secret rotation, CI, independent review, merge and Owner acceptance are not yet verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-512"
      - "Protection fingerprint"
      - "Branch protection baseline synchronization"
      - "Authorized full-mode workflow verification"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Evidence — AID-2026-512

## 1. Work item and change identity

- Work item: `AID-2026-512`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `f21a82040d7162fa4acf20d4343ce0565a41c7cd`
- Implementation branch: `fix/2026-11-30-protection-fingerprint-baseline-sync`
- Implementation commit: `dc9e550c4e178b5677b62170e661be91d7c643ce`
- Pull request: [#1795](https://github.com/oahcom/AiMemoryBrainArchitecture/pull/1795)
- PR base: `main`
- PR head: `dc9e550c4e178b5677b62170e661be91d7c643ce`
- Work item status: `IN_PROGRESS`

The implementation synchronizes the protection fingerprint baseline with the measured branch-protection configuration and improves workflow diagnostics when the root endpoint cannot be read. It does not change the fingerprint comparison semantics, the checker exit-code policy, or the existing offline test contract.

## 2. Changed paths

The PR changes exactly these paths:

1. `.github/workflows/protection-fingerprint.yml`
2. `scripts/ci/baselines/protection-fingerprint.json`
3. `14-ai-development/work-items/INDEX.md`
4. `14-ai-development/work-items/AID-2026-512/manifest.yaml`
5. `14-ai-development/work-items/AID-2026-512/evidence.md`
6. `14-ai-development/work-items/AID-2026-512/session-evidence.md`
7. `14-ai-development/work-items/AID-2026-512/prompt-v1.md`

No checker implementation or checker test file was changed.

## 3. Measured protection state

The root endpoint `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` was successfully read using an Administration-authorized credential. The measured response was HTTP 200.

The normalized schema-v4 root protection state at that measurement time contained these 12 fields:

| Field | Measured value |
|---|---|
| `allow_deletions` | `false` |
| `allow_force_pushes` | `false` |
| `allow_fork_syncing` | `false` |
| `block_creations` | `false` |
| `contexts` | 19 required status-check contexts, listed below |
| `enforce_admins` | `true` |
| `lock_branch` | `false` |
| `required_conversation_resolution` | `false` |
| `required_linear_history` | `false` |
| `required_pull_request_reviews` | `null` |
| `required_signatures` | `false` |
| `strict` | `true` |

The measured required status-check contexts, in normalized alphabetical order, are:

1. `BMCP conformance suite (hard gate)`
2. `BMCP protocol index (hard gate)`
3. `Bilingual docs coverage (ratchet)`
4. `Branch freshness vs base`
5. `GOV-DOC-001 structural checks`
6. `GOV-DOC-002 metadata checks`
7. `Repository hygiene (hard gate)`
8. `Rust clippy (hard gate)`
9. `Rust doctests (hard gate)`
10. `Rust format (hard gate)`
11. `Schema non-empty audit (hard gate)`
12. `Session Evidence`
13. `Session Evidence self-test (base)`
14. `Session Evidence self-test (head)`
15. `Session identity preflight`
16. `Session identity ratchet`
17. `Work-item claim uniqueness`
18. `audit`
19. `rust-workspace-test`

The summary endpoint independently reported the same 19 contexts, `enabled: true`, `enforcement_level: everyone`, and `protected: true`.

The following sub-endpoint observations were also recorded:

- `GET /branches/main/protection/required_status_checks`: HTTP 200; `strict: true`; 19 contexts.
- `GET /branches/main/protection/enforce_admins`: HTTP 200; `enabled: true`.
- `GET /branches/main/protection/required_pull_request_reviews`: HTTP 200; `dismiss_stale_reviews: false`, `require_code_owner_reviews: false`, `require_last_push_approval: false`, and `required_approving_review_count: 1`.
- The root `/protection` payload did not contain a `required_pull_request_reviews` key. The checker fingerprints the root payload; consequently the normalized root-field value is `null`. This is a statement about the root response shape, not a claim that the repository has no pull-request review requirement.
- `GET /rules/branches/main` returned `[]`. The measured configuration therefore showed legacy branch protection and no branch ruleset in that endpoint response.

## 4. Baseline synchronization

The protection fingerprint baseline records the measured branch-protection configuration:

- `fingerprint.strict`: `true`.
- `fingerprint.contexts`: all 19 required contexts retained without removal or renaming.
- `fingerprint.enforce_admins`: `true`, unchanged.
- The remaining fingerprint fields are unchanged.
- `summary_fingerprint.contexts`: the same 19 contexts.
- `summary_fingerprint.enabled`: `true`.
- `summary_fingerprint.enforcement_level`: `everyone`.
- `schema_version`: `4`.
- The historical `experiment` block for PR `#1038` remains unchanged.

The baseline serialization must exactly match `stable_baseline_bytes()`:

- `sort_keys=True`
- `indent=2`
- `ensure_ascii=False`
- final newline

The three additional contexts retained in the baseline, compared with the previous baseline containing 16 required contexts, are:

- `Session identity ratchet`
- `Work-item claim uniqueness`
- `Session identity preflight`

The old log reporting `enabled: false` came from an earlier observation. The measured summary endpoint reported `enabled: true`; this value remains unchanged in the baseline.

The baseline is recorded according to the live measured value `strict: true` and 19 contexts. This PR contains no branch-protection write operation.

## 5. Original workflow failure and diagnosis

The original failing workflow execution was:

- Run: `46373306503`
- Job: `141694932597`
- Head: `e7ecf40dc41850ddec3a853d6a32f17e93056e4a`

In that execution, the workflow credential received HTTP 403 from the root `/protection` endpoint. The checker fell back to the branch summary endpoint, marked the result `INCOMPLETE`, and exited with code 2. Eleven root fields were unverifiable in that summary-only execution.

The summary-only path is intentionally not treated as a successful full fingerprint verification. A successful summary response does not establish the full root protection payload. The checker must remain failing when it cannot obtain the root response.

A local full-mode execution using an Administration-authorized credential showed that the then-current baseline differed in required contexts and returned exit code 0. The checker reported tightened fields as notices; tightening alone does not produce exit code 1. Loosening is the condition that produces exit code 1.

## 6. Workflow and credential changes

The workflow was updated to provide explicit error diagnostics when the root endpoint is unavailable and the checker enters summary-only mode. It continues to require a complete root `/protection` response for successful verification.

The repository Actions secret `PROTECTION_FINGERPRINT_TOKEN` was rotated. The secret update request returned HTTP 204.

The replacement credential was independently measured to be able to read:

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`

with HTTP 200.

The live protection baseline is recorded according to the measured value `strict: true` and 19 contexts. This PR contains no branch-protection write operation.
