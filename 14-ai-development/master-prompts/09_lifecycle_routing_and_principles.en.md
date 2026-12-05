---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---

# 9. Recommended Lifecycle and Template Routing

> **中文对应文档 / Chinese counterpart:** [09_lifecycle_routing_and_principles.zh-CN.md](09_lifecycle_routing_and_principles.zh-CN.md)

The templates represent distinct responsibilities and can be reused independently.

| Situation | Template | Expected outcome |
|---|---|---|
| Historical sessions and asset sprawl | T1 | Frozen fleet and safe ownership map |
| Suspected architecture defect | T2 | EvidenceDossier and premise verdict |
| Suspicious green CI or RT gate | T3 | Authenticity verdict and mutation matrix |
| Governance or PR queue conflict | T4 | Ownership and convergence plan |
| Authorized implementation | T5 | Exact patch, tests, mutation proofs |
| Independent verification | T6 | SHA-bound L3 verdict |
| Failing or outdated PR | T7 | Minimal recovery plan |
| Final release authorization | T8 | Merge readiness verdict |

## 9.1 Standard Production Flow

`T1 → T2 → T5 → T3 → T6 → T8`

T4 runs whenever governance, AID, manifest, Owner, or PR ownership is involved.

T7 runs whenever a PR becomes blocked, fails, or requires minimal rebase convergence.

T3 may run before T5 when the suspected defect is primarily test or CI authenticity.

## 9.2 Mandatory State Transitions

| Current state | Required next action |
|---|---|
| `PREMISE_FALSE` | Stop the affected work |
| `ALREADY_FIXED` | Verify equivalence and stop implementation |
| `UNVERIFIED` | Gather missing evidence |
| `S1_NOT_READY` | Continue research |
| `S1_READY` | Obtain explicit Owner authorization |
| `PATCH_READY_FOR_MECHANICAL_APPLICATION` | Apply exact patch |
| `VERIFICATION_FAILED` | Return to implementation or research |
| `REQUEST_CHANGES` | Correct findings and rerun affected evidence |
| `BLOCKED` | Resolve the blocker; do not infer approval |
| `APPROVE` | Permit release-readiness evaluation |
| `MERGE_READY` | Owner may separately authorize merge |

## 9.3 Three Non-Negotiable Engineering Principles

**1. Research before implementation.**

A plausible defect is not a proven defect. A small patch is not automatically a safe patch.

**2. Prove the negative case.**

The system must demonstrate not only that the correct implementation passes, but that a deliberately broken implementation is rejected by the intended test or gate.

**3. Separate implementation, review, and release authority.**

The patch author cannot replace the independent reviewer. The reviewer cannot replace the release authority. CI cannot replace any of them.

---
