---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: security-governance
  role: normative-standard
  bilingual_counterpart:
    source: "00-governance/registry-adjudication-verification-lifecycle-and-calibration-gate-contract.md"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Initial normative contract authored for release/2026-12-10; awaiting owner ratification."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Governance: registry conflict adjudication FSM, orthogonal evidence verification lifecycle, and calibration promotion gate"
    canonical_scope_id: "security-governance/registry-adjudication-calibration-gate"
    canonical_scope_keywords:
      - registry-adjudication
      - verification-lifecycle
      - calibration-promotion
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
---
# Registry Adjudication, Verification Lifecycle, and Calibration Gate Contract
<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [00-governance/registry-adjudication-verification-lifecycle-and-calibration-gate-contract.md](../../../00-governance/registry-adjudication-verification-lifecycle-and-calibration-gate-contract.md)
- Source revision: f1d6e29c3e2d9a261b892260098b41729e55bf54
- Contract ID: GOV-PG5-06 (tracks Issue `#3480` / `PG5-06`)
- Status: **NORMATIVE — ZERO-COLLISION STAGE-1 CONTRACT**
- Owner: A — Principal Integration / Architecture Governance
- Upstream Folding (Stage 2 Deferred): `00-governance/schemas/work-item-registry.source-rules.md`, `00-governance/architecture-document-management-policy.md` (§4.2), `13-engineering-decisions/architecture-freeze-v3-contract.md` (§1.4, §2.1)
## 1. `RegistryConflictAdjudicationRecord` 4-State FSM
When canonical registry sources disagree on a work-item or governance record, resolution MUST follow the deterministic four-state finite state machine:
`CONFLICT_DETECTED -> UNCONFIRMED_LOCKED -> OWNER_ADJUDICATED -> RESOLVED_KNOWN`
- **Lock & Escalation**: Upon entering `UNCONFIRMED_LOCKED`, downstream projections MUST freeze the conflicting key. If adjudication remains open beyond `72` hours, the system MUST auto-escalate to `Owner A`.
- **Signed Adjudication & Fail-Closed Retention**: Advancing `UNCONFIRMED_LOCKED -> OWNER_ADJUDICATED` MUST require a cryptographically verifiable signed adjudication record from the authoritative Owner containing `adjudicator_id`, `decision_rationale`, `evidence_refs`, and `adjudication_signed_at`. Any missing, unsigned, malformed, or unauthorized adjudication artifact MUST fail closed and retain the record in `UNCONFIRMED_LOCKED`; it MUST NOT advance to `OWNER_ADJUDICATED` or `RESOLVED_KNOWN`.
- **Heuristic Ban**: Automatic conflict resolution by latest timestamp, majority vote, or PR merge order is strictly FORBIDDEN.
- **Projection Write Guard**: Derived projection files are strictly read-only; any direct write to a projection surface MUST fail with `ERR_PROJECTION_WRITE_FORBIDDEN`.
## 2. Orthogonal `EvidenceVerificationState` Lifecycle
Evidence validity and network/storage reachability MUST be tracked as two orthogonal dimensions aligned with `00-governance/architecture-document-management-policy.md` (§4.2):
- **`verification_status`**: `{UNVERIFIED, VERIFIED, INVALIDATED}`
- **`reachability_state`**: `{REACHABLE, TRANSIENT_UNREACHABLE, PERMANENTLY_GONE}`
Transition rules:
1. A temporary outage sets `reachability_state = TRANSIENT_UNREACHABLE` with a `72`-hour grace window and MUST NOT mutate `verification_status`.
2. Exceeding `72` hours or confirming permanent deletion transitions `reachability_state = PERMANENTLY_GONE` and MUST record the condition in `last_verification_note`. When no pinned archive exists, `verification_status` MUST downgrade to `UNVERIFIED` and MUST NOT be conflated with `INVALIDATED` (which is reserved for evidence proven false or superseded by commit drift).
3. Any `GIT_COMMIT_DRIFT` against the pinned subject commit MUST immediately decay `verification_status` to `INVALIDATED`.
4. Direct `INVALIDATED -> VERIFIED` transitions are FORBIDDEN; re-verification MUST pass through `UNVERIFIED` with fresh evidence.
5. **CI Ownership Boundary**: Automated CI verification pipelines maintain `evidence_verification` metadata only and MUST NOT mutate `approval.decision_status`.
## 3. `CalibrationPromotionEnvelope` (`OD-02.*` vs `OD-03.*`)
Provisional parameters MUST advance strictly through `TO_VALIDATE -> CALIBRATED_CANDIDATE -> DECIDED` via a `CalibrationPromotionEnvelope`:
- **`OD-02.*` Scope**: T1/T2 latency SLAs and L3/L4 forget/backup cleanup intervals.
- **`OD-03.*` Scope (`13-engineering-decisions/architecture-freeze-v3-contract.md` §2.1 1:1 Mapping)**: `CachePolicy::Balanced` default & `Ephemeral vs K-turn` decision plus the five `[TO_VALIDATE]` cache/concurrency parameter groups:
| `OD-03.*` Sub-ID | Upstream §2.1 Parameter Group | Status |
| --- | --- | --- |
| `OD-03.1` | `ThinkingWindow.k` | `TO_VALIDATE` |
| `OD-03.2` | `ProjectionThresholds` | `TO_VALIDATE` |
| `OD-03.3` | `ModelProfile` / Provider cache thresholds | `TO_VALIDATE` |
| `OD-03.4` | Statistical significance bounds (`brain-bench` / `#2184`) | `TO_VALIDATE` |
| `OD-03.5` | Concurrency / P95 caps | `TO_VALIDATE` |
Every promotion envelope MUST carry mandatory `I-22` provenance fields: `hardware_profile`, `dataset_ref`, `workload_profile`, `confidence_interval`, `pinned_git_commit`, `acm_badging_level: "RESULTS_REPRODUCED_V1_1"`, and the three anti-backdating timestamps `artifact_generated_at`, `reproduction_completed_at`, and `ratification_signed_at`. Every envelope MUST satisfy `ratification_signed_at >= max(artifact_generated_at, reproduction_completed_at)`; any missing field or timestamp violation MUST fail closed with `ERR_RETROACTIVE_RATIFICATION_FORGERY`. All three timestamps (`artifact_generated_at`, `reproduction_completed_at`, and `ratification_signed_at`) MUST be anchored to an independent trusted timestamping authority or verifiable append-only / commit-anchored non-backdatable event proof (rejecting post-hoc self-signed historical timestamps) and MUST be cryptographically authenticated and bound to the artifact content digest, immutable reproduction evidence reference, and authorized ratifier's cryptographic signature; any missing timestamp, binding mismatch, or verification failure MUST fail closed and retain the parameter in `TO_VALIDATE` (it MUST NEVER be promoted to `DECIDED`).
## 4. Machine-Verifiable Acceptance Gates (`GATE-PG5-06-01..06`)
| Gate ID | Verification Rule | Failure Disposition |
| --- | --- | --- |
| `GATE-PG5-06-01` | Zero-heuristic conflict resolution & projection write guard: enforces 4-state `RegistryConflictAdjudicationRecord` FSM, signed `OWNER_ADJUDICATED` / fail-closed `UNCONFIRMED_LOCKED` retention, 72h `Owner A` auto-escalation, heuristic ban, and `ERR_PROJECTION_WRITE_FORBIDDEN`. | Hard fail |
| `GATE-PG5-06-02` | Orthogonal verification & reachability assertion: enforces zero `verification_status` mutation during 72h `TRANSIENT_UNREACHABLE` grace, `PERMANENTLY_GONE` logging in `last_verification_note` (downgrade to `UNVERIFIED` without pinned archive; never conflated with `INVALIDATED`), and CI non-mutation of `approval.decision_status`. | Hard fail |
| `GATE-PG5-06-03` | `GIT_COMMIT_DRIFT` decay & no-direct-jump assertion: enforces immediate `GIT_COMMIT_DRIFT -> INVALIDATED` decay and forbids direct `INVALIDATED -> VERIFIED` without fresh `UNVERIFIED` re-verification. | Hard fail |
| `GATE-PG5-06-04` | `OD-02.*` / `OD-03.*` ownership alignment: enforces `OD-02.*` (SLA & forget/backup cleanup) vs `OD-03.*` (context/cache/concurrency 5 parameters) strict `TO_VALIDATE -> CALIBRATED_CANDIDATE -> DECIDED` promotion. | Hard fail |
| `GATE-PG5-06-05` | `I-22` reproduction envelope & anti-backdating forgery assertion: rejects missing `hardware_profile`/`dataset_ref`/`workload_profile`/`confidence_interval`/`pinned_git_commit`/`RESULTS_REPRODUCED_V1_1`, missing/untrusted three timestamps (`artifact_generated_at`, `reproduction_completed_at`, `ratification_signed_at`), missing independent non-backdatable timestamp proof, failed cryptographic authentication or digest/immutable-evidence/ratifier-signature binding, or `ratification_signed_at < max(artifact_generated_at, reproduction_completed_at)` with `ERR_RETROACTIVE_RATIFICATION_FORGERY`, and asserts failed items remain strictly in `TO_VALIDATE` (never `DECIDED`). | Hard fail |
| `GATE-PG5-06-06` | Pure-architecture redline & `I-23`/`I-24` bilingual parity: enforces zero `crates/**`/code changes, frozen `I-01..I-24` ceiling (strictly within `I-01`–`I-24`), and complete `docs/en/` + `docs/zh-CN/` mirror parity. | Hard fail |
Invariant boundary: top-level architectural invariants remain strictly frozen at `I-01..I-24`, prohibiting any unregistered 25th invariant ID.
