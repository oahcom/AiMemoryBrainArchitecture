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
        - "14-ai-development/work-items/AID-2027-1244/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-13"
      last_verification_note: "Records Issue #4086 / PR #4082 02-domain-model scope-and-permission-model ratification and AID-2027-1244 registration; not Owner ratification."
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
    canonical_scope: "Informative worker-session provenance for Issue #4086 and AID-2027-1244."
    canonical_scope_id: "ai-development/aid-2027-1244-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "issue-4086"
      - "pr-4082"
      - "aid-2027-1244"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence — AID-2027-1244 (Issue #4086 / PR #4082)

## Work item

- **Work Item ID:** `AID-2027-1244`
- **Issue:** `#4086`
- **Pull Request:** `#4082`
- **Base Branch / SHA:** `release/2026-12-14` (`df3c79e317923c0870084dc8c824b2e7fabfb4f9`)
- **base_commit_sha:** `df3c79e317923c0870084dc8c824b2e7fabfb4f9`
- **Source Branch:** `feat/issue-3117-scope-dag-authority`
- **Claim Ref:** `refs/heads/aid-claims/AID-2027-1244` (`07a4d664c2f936033aa425a17889f4ff93646995`)
- **Date:** `2026-12-13`

## Session role / use case

AI-assisted normative documentation ratification, bilingual `Source revision` calibration, and Work Item provenance registration for Issue `#4086` / PR `#4082` (`AID-2027-1244`) targeting `release/2026-12-14`.

## Session identity

- `implementing_ai_session`: `NOT_EXPOSED_BY_PLATFORM` (platform session ID not exposed to the worker execution environment; see `manifest.yaml` `session_reference_status: NOT_RECORDED`).

## Actual AI input

Captured verbatim in `14-ai-development/work-items/AID-2027-1244/prompt-v1.md` (SHA-256 `f08eddf7b9e969e3a83ba74b57ac32e890b7d42990241044e465002b3125b6b6`, 2626 bytes, Git blob `47c0edc9b96e38ab164503fbb097c5422c93e072`).

## AI-visible output

1. Ratified §17.3 Structural Compatibility Truth Table (`SP-STR-01`..`SP-STR-05`), `SP-NEG-02`, and `DM-SP-NEG-04` (`SCOPE_INVALID`) across root and bilingual mirrors with calibrated `Source revision` pointers:
   - `02-domain-model/scope-and-permission-model.md` (blob `fa054dbbe7b980fd5efc6d0749db8a9fd3d0aafa`)
   - `docs/en/02-domain-model/scope-and-permission-model.md` (blob `667232a3aaa547659a33183577e886640cab69c0`, `Source revision` calibrated to `fa054dbbe7b980fd5efc6d0749db8a9fd3d0aafa`)
   - `docs/zh-CN/02-domain-model/scope-and-permission-model.md` (blob `d7d825a1a7cb70904ed5382979c88b82c6d6d9a9`, `源版本` calibrated to `fa054dbbe7b980fd5efc6d0749db8a9fd3d0aafa`)
2. Registered Work Item bundle `14-ai-development/work-items/AID-2027-1244/manifest.yaml`, `14-ai-development/work-items/AID-2027-1244/prompt-v1.md`, and `14-ai-development/work-items/AID-2027-1244/session-evidence.md`, bound to PR `#4082` via `refs/heads/aid-claims/AID-2027-1244` (`07a4d664c2f936033aa425a17889f4ff93646995`) and tracking Issue `#4086`.

### P1 governance remediation provenance (PR #4082)

- **First remediation pass base revision (historical):** `origin/release/2026-12-14` = `c9ce6aaeb41ee9a93a9633eb6adcda410af5e061`.
- **Pre-remediation PR head:** `7b30697028f4550639e9b071ee7ca892f731e864`.
- **Merge commit before the remediation commit:** `d9e9bb4becde205f61deca320efcfcd9c7aa6ecc`; first parent `7b30697028f4550639e9b071ee7ca892f731e864`, second parent `c9ce6aaeb41ee9a93a9633eb6adcda410af5e061`.
- **Remediation commit parent:** `d9e9bb4becde205f61deca320efcfcd9c7aa6ecc` (the exact `HEAD` immediately before the remediation commit).
- **Changed tracked-file inventory:** 5 files: `02-domain-model/scope-and-permission-model.md`, `docs/en/02-domain-model/scope-and-permission-model.md`, `docs/zh-CN/02-domain-model/scope-and-permission-model.md`, `14-ai-development/work-items/AID-2027-1244/manifest.yaml`, and `14-ai-development/work-items/AID-2027-1244/session-evidence.md`.
- **Immutable prompt snapshot:** `14-ai-development/work-items/AID-2027-1244/prompt-v1.md` was not modified.
- **Semantic correction:** `scope_refs` are domain-object context bindings whose IDs must resolve to valid Scope entities; structural DAG edges and all hierarchy traversal/cycle checks use only `Scope.parent_scope_ids`. Dangling or invalid references fail closed.

### Follow-up remediation pass #2 provenance (PR #4082)

- **Base revision at initial pass-2 fetch (historical; release advanced during this task):** `origin/release/2026-12-14` = `99fd1a8f0a3f958602f4ce6db786dae54dd998b3`.
- **PR head before this merge:** `1c883b6b0a5909ab3ba119b9ea4dcb056b1996d9`.
- **Merge commit before this remediation commit:** `5122cb71ba11f82f5b037ea27872b636d200acbc`; first parent `1c883b6b0a5909ab3ba119b9ea4dcb056b1996d9`, second parent `99fd1a8f0a3f958602f4ce6db786dae54dd998b3`.
- **Direct parent of this remediation commit:** `5122cb71ba11f82f5b037ea27872b636d200acbc`.
- **This pass corrects:** the three domain-document Git blob IDs above, the Work Item base pointer, and the manifest pins for the updated evidence record. The immutable `prompt-v1.md` snapshot remains unchanged.

### Latest release-base synchronization for remediation pass #2

- **Base revision before final fetch:** `origin/release/2026-12-14` = `457d9d2e0b8218f6eb2399a06ec7405c837bf42b`.
- **Merge commit immediately before this final evidence-pin remediation commit:** `3387ac860e3267aadfa26108e832fc248c274b4f`; first parent `989c264c0022b32161d6a6ab16c7e05082758b0c`, second parent `457d9d2e0b8218f6eb2399a06ec7405c837bf42b`.
- **Direct parent of this final remediation commit:** `3387ac860e3267aadfa26108e832fc248c274b4f`.
- **Reason for refresh:** `origin/release/2026-12-14` advanced after the initial fetch during this remediation window; the final Work Item base pointer and evidence record are synchronized to the newer fetched head.

### Final frozen release-base synchronization for remediation pass #2

- **Historical base revision:** `origin/release/2026-12-14` = `22e11391babb38a50cf3436aac09c18f7441ca9f`.
- **Merge commit immediately before this final evidence-pin remediation commit:** `92a9ba931016010174799b039998ca95da8b5665`.
- **Direct parent of this final remediation commit:** `92a9ba931016010174799b039998ca95da8b5665`.
- **Merge parents:** first parent `95bcb27359998270abae948ae15a1ba5c274f348`; second parent `22e11391babb38a50cf3436aac09c18f7441ca9f`.

### Remediation pass #3 — cross-owner vector identifier disambiguation (PR #4082)

- **Historical base revision:** `origin/release/2026-12-14` = `b15fd313623fd2b1bb3249116f8e5e3a01cfe5cf`.
- **Change:** Renamed Owner B negative test vector `SP-NEG-04` to `DM-SP-NEG-04` across `02-domain-model/scope-and-permission-model.md`, `docs/en/02-domain-model/scope-and-permission-model.md`, and `docs/zh-CN/02-domain-model/scope-and-permission-model.md` to eliminate identifier collision with Owner I `09-security-governance/scope-and-revocation-policy.md:213` (`SP-NEG-04`, untouched).
- **Immutable prompt snapshot:** `14-ai-development/work-items/AID-2027-1244/prompt-v1.md` remains unchanged (`47c0edc9b96e38ab164503fbb097c5422c93e072`).

### Remediation pass #4 — manifest & session-evidence blob pin synchronization (PR #4082)

- **Current merge-base revision:** `release/2026-12-14` = `c83befdf97b87925ce7e80c9f5e2c0d7d8994e90`.
- **Parent PR commit:** `8ab3cd65aac28230b5cba13167b098ae27c40f49`.
- **Change:** Synchronized all stale blob SHA pins in `manifest.yaml` and `session-evidence.md` to exact current `git hash-object` blobs (`02-domain-model/scope-and-permission-model.md`: `fa054dbbe7b980fd5efc6d0749db8a9fd3d0aafa`; `docs/en/02-domain-model/scope-and-permission-model.md`: `667232a3aaa547659a33183577e886640cab69c0`; `docs/zh-CN/02-domain-model/scope-and-permission-model.md`: `d7d825a1a7cb70904ed5382979c88b82c6d6d9a9`; `prompt-v1.md` immutable: `47c0edc9b96e38ab164503fbb097c5422c93e072`).
### Release-base synchronization pass #5 (PR #4082)

- **Current merge-base revision:** `release/2026-12-14` = `df3c79e317923c0870084dc8c824b2e7fabfb4f9`.
- **Merge commit before this provenance sync commit:** `a403332ecb649fdf7da425c98350df8471ede4df` (first parent `a032db056ca1892191e567bc95354f8d0567cc7b`, second parent `df3c79e317923c0870084dc8c824b2e7fabfb4f9`).
- **Change:** Synchronized `AID-2027-1244/manifest.yaml` (`base_commit_sha` and `session-evidence.md` `blob_sha`) and `AID-2027-1244/session-evidence.md` to align with `origin/release/2026-12-14` (`df3c79e317923c0870084dc8c824b2e7fabfb4f9`). All tracked domain-model blobs (`02-domain-model/scope-and-permission-model.md`: `fa054dbbe7b980fd5efc6d0749db8a9fd3d0aafa`; `docs/en/02-domain-model/scope-and-permission-model.md`: `667232a3aaa547659a33183577e886640cab69c0`; `docs/zh-CN/02-domain-model/scope-and-permission-model.md`: `d7d825a1a7cb70904ed5382979c88b82c6d6d9a9`) and immutable `prompt-v1.md` (`47c0edc9b96e38ab164503fbb097c5422c93e072`) remain unchanged.
