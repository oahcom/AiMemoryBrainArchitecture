---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: decision-record
  lifecycle:
    approval:
      decision_status: Draft
      evidence_reference:
        - "14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md:39"
        - "14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md:86-90"
        - "14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md:143-156"
        - "08-bmcp-protocol/protocol-index.md:114"
        - "08-bmcp-protocol/protocol-index.md:195-197"
        - "08-bmcp-protocol/protocol-index.md:304-312"
        - "14-ai-development/adr/OWNER-RULING-bmcp-1217-status-2026-12-01.md"
        - "14-ai-development/governance/owner-ruling-consumption-register-2026-12-02.md"
        - "This record is made by USER-PRINCIPAL-DELEGATED (session ses_dc5f9642effefCwV1X2ImVt6bx); it does not constitute an independent review."
        - "The V3 ADR itself is 31680 bytes; SHA-256: 1c4db11ca488afb3b8534325faa757c522f33f6ccd9111239180e17477615395."
        - "The a146a9662337ced64d8ada5e655d40ff73a7dfb7e295a5b27d17bda9020fa444 fingerprint and 23595 bytes refer to the external V3 freeze specification, not the ADR."
        - "Recorded origin/main baseline: e3385b8823401d2054d28229e6ee3ac5ebd32079, fetched at 2026-12-03 12:26:44 +0800."
        - "approval status is Draft because this record only records existing conclusions and does not constitute independent approval or ratification."
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: "This record does not supersede, revoke, amend, or replace any existing decision record."
      effective_date: "2026-12-03"
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: Under-Review
    canonical_scope: "Record the existing BMCP Unified 1.2.17 Phase 1 protocol baseline decision and the outstanding canonical-current authority gap; does not establish a canonical current schema version or publish a release."
    canonical_scope_id: "BMCP-UNIFIED-1.2.17-PHASE-1"
    canonical_scope_keywords:
      - "BMCP Unified 1.2.17"
      - "Phase 1 protocol baseline"
      - "canonical current version"
      - "NOT DECLARED"
      - "validator gap"
      - "version-release/publication rules"
---

# BMCP Unified 1.2.17: Phase 1 Baseline Reaffirmation and Canonical-Current Gap Record

- Document type: Informative decision record
- Record date: 2026-12-03
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Recorded baseline: `origin/main` = `e3385b8823401d2054d28229e6ee3ac5ebd32079`
- Recorded baseline fetch time: `2026-12-03 12:26:44 +0800`
- Status: `RECORDED — NOT A RATIFICATION OF CANONICAL CURRENT`

## 1. Decision-Making Principal and Responsibility Boundary

This document is made by `USER-PRINCIPAL-DELEGATED`, meaning that an orchestration session exercises Owner authority on a delegated basis. The session ID for this record is `ses_dc5f9642effefCwV1X2ImVt6bx`.

This document truthfully records the limited decision-recording work performed by the delegated session. It does not represent the delegated identity as an independent Architecture Owner, the H Owner personally, or an external third party. This document does not constitute an independent review. It does not claim that independent signature, independent approval, or third-party acceptance has occurred.

The repository has registered the governance defect concerning self-issued delegation presented as Owner action: `14-ai-development/governance-register/GOV-NC-2026-11-20-SELF-AUTH-002.md`, titled "Authorization Closure and Acceptance Adjudication Authority Defect Registration", with failure mode `Self-issued delegation presented as Owner act` and status `OPEN` / `NOT_REMEDIATED`.

This document neither closes nor remediates that defect, and does not reinterpret it. This delegated record does not substitute for the outstanding independent authority and accountability closure.

This document records existing conclusions and outstanding gaps only. It creates no new authority and changes no existing governance status.

## 2. Decision Items

### 2.1 canonical current version

`canonical current version` remains `NOT DECLARED`.

This document does not declare any schema version to be canonical current, does not create a new canonical version, and does not equate an observed artifact, filename ordering, or the Phase 1 protocol baseline with a canonical current version.

The existing protocol index states:

`08-bmcp-protocol/protocol-index.md:114`:

`**Latest observed artifact:** `bmcp.coc-jf10-unified-1.2.17.schema.json`; **canonical current version: NOT DECLARED**.`

That status remains unchanged after this record.

### 2.2 Phase 1 protocol baseline

The existing decision that `BMCP Unified 1.2.17` is the `Phase 1 protocol baseline` remains `DECIDED` and is reaffirmed by this document.

This conclusion originates in the existing V3 ADR:

`14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md:86-90`:

`1. **Phase 1 protocol baseline:** BMCP Unified 1.2.17 — **DECIDED**.`

This reaffirmation records the existing decision again. It does not add authority to that decision, alter its original evidence, expand its scope, or imply implementation completeness, validator completeness, or release publication.

### 2.3 Missing independent canonical-current ruling

The fact that an `Architecture Owner` independent canonical-current ruling is missing remains `OPEN`.

The protocol index requires the Architecture Owner to independently ratify a canonical-current declaration and requires relevant approvals to identify the exact reviewed revision and provide auditable evidence: `08-bmcp-protocol/protocol-index.md:123` and `08-bmcp-protocol/protocol-index.md:217`.

The existing historical threshold record explicitly lists this missing input: `08-bmcp-protocol/protocol-index.md:304-309`.

Only two things are completed by this record:

1. Reaffirmation that the existing `Phase 1 protocol baseline` conclusion remains `DECIDED`.
2. Formal recording of the fact that an independent signature is missing, while maintaining its `OPEN` status.

This record does not provide an independent Architecture Owner ruling, substitute for an independent signature, or record any ratification gate as completed.

## 3. Basis

### 3.1 V3 ADR and evidence boundaries

According to `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md:39`, its `authority.canonical_scope` states:

`Owner decision record establishing the Phase 1 BMCP Unified protocol baseline and its ratification evidence; does not establish a canonical current schema version or publish a release.`

The same ADR independently records three statuses at `:86-90`: the Phase 1 protocol baseline is `DECIDED`; `canonical current version` is `NOT DECLARED`; and the `1.2.17 validator gap` and `version-release/publication rules` are `OPEN`. These three states are independent.

The measured fingerprint of the ADR itself on `origin/main` is 31680 bytes, with SHA-256 `1c4db11ca488afb3b8534325faa757c522f33f6ccd9111239180e17477615395`.

A separate distinction is required: `a146a9662337ced64d8ada5e655d40ff73a7dfb7e295a5b27d17bda9020fa444` and `23595 bytes`, recorded inside that ADR, identify the external V3 frozen specification source file `D:\code\opencode-supervisor\research_reports\ARCH_FREEZE_2180_2186_V3.md`. They are not the fingerprint of the ADR itself. These two sets of measurements must not be conflated.

The eight explicit exclusions in the V3 ADR at `:143-156` include not declaring a canonical current version, not closing the validator gap, not defining or closing version-release/publication rules, not publishing a BMCP release, and not using document-only approval to substitute for incomplete implementation-side work.

### 3.2 Existing protocol index status

`08-bmcp-protocol/protocol-index.md:114` retains `canonical current version: NOT DECLARED`.

`:121` prohibits identifying `Current unified schema` as 1.2.17 before an authority decision is recorded.

`:123` distinguishes the BMCP Protocol Owner (Owner H) responsibility for the version-release/supersession rule from the Architecture Owner responsibility for ratifying the canonical-current declaration.

`:195` reconfirms the `DECIDED` Phase 1 baseline while retaining the existing statuses for canonical current, the validator gap, and version-release/publication rules.

`:197` explicitly requires the frontmatter to remain `decision_status: Draft`, `verification_status: Unverified`, and `normative_status: Informative`, and prohibits overriding or upgrading these metadata values through the body text.

`:225` and `:229` retain `NOT DECLARED` and the related `OPEN` statuses. `:306-312` record the missing independent ruling input and the boundary that this record must not substitute for those inputs.

### 3.3 Historical and consumption records

`14-ai-development/adr/OWNER-RULING-bmcp-1217-status-2026-12-01.md` has status `decision_status: Revoked`, with revocation decision ID `GOV-REV-2026-12-02-BMCP-1217-STATUS`. The file is retained as a historical record, and its body has not been deleted or modified. This document cites it only as an append-only historical-retention precedent, not as the current position.

`14-ai-development/governance/owner-ruling-consumption-register-2026-12-02.md` exists and contains five limited consumption records. Its conclusion explicitly states that it does not approve, ratify, or amend any ruling, and does not create Owner approval, independent review, or acceptance evidence where none is recorded. This document is parallel to that register; it is not merged into, does not rewrite, and does not replace it.

## 4. Non-Goals / Explicit Exclusions

This document explicitly does not perform any of the following:

1. It does not declare `canonical current version` or create a new canonical version.
2. It does not modify the `NOT DECLARED` conclusion in `08-bmcp-protocol/protocol-index.md`.
3. It does not upgrade the frontmatter of any existing document to `Verified`, or change its `Draft`, `Unverified`, or `Informative` status.
4. It does not close the `1.2.17 validator gap` or claim validator implementation completeness.
5. It does not define, approve, or close `version-release/publication rules`.
6. It does not publish a BMCP release or claim production conformance or implementation completion.
7. It does not modify the baseline, allowlists, exemptions, gate thresholds, or existing governance registrations.
8. It does not claim that independent review, third-party approval, independent signature, or independent acceptance has occurred.
9. It does not replace responsibilities that remain outstanding for the BMCP Protocol Owner (Owner H) or Architecture Owner.
10. It does not change the content or status of existing ADRs, the protocol index, the consumption register, or revocation records.

## 5. Remaining Open Items

The following items remain `OPEN` after this record:

1. **Version-release/publication rules**: The BMCP Protocol Owner (Owner H) still needs to provide version publication, replacement, and supersession rules and identify the relevant version axes and evidence requirements.
2. **1.2.17 validator gap**: The validator gap remains unresolved. This document makes no finding of implementation or validation completeness.
3. **Independent canonical-current ruling**: The independent Architecture Owner determination of whether to declare a canonical current version, and which version axis that declaration identifies, remains missing.
4. **Independent review and signature**: No independent review, independent signature, or third-party approval is claimed by this document. This document expressly does not constitute an independent review.
5. **Outstanding ratification inputs**: The missing inputs listed at `08-bmcp-protocol/protocol-index.md:308-312` must still be provided by their respective responsible principals. This document records no ratification gate as completed.

None of these items is automatically closed because this document is added, consumed, cited, or merged.

## 6. Metadata Status Explanation

The `decision_status` of this document is `Draft` because it is a limited governance record and does not constitute independent approval or complete ratification.

The `verification_status` is `Unverified` because this record does not independently verify, item by item, the actual bytes, line numbers, and historical statuses of every referenced repository file during this session. The fingerprints, line numbers, and baseline values are recorded as measured facts supplied for this task, not represented as results independently verified by this session.

The `usage_status` is `Active`, meaning that this record is available for reference as an informative record. It does not mean that it has canonical authority.

The `modification_status` is `Unchanged`, meaning that this document does not modify any existing file.

`canonical_status` is `Non-Canonical`, `normative_status` is `Informative`, and `canonical_conflict_status` is `Under-Review`. Together, these values express that this document records governance status but does not constitute a normative canonical-current declaration.

`supersedes: []` means that this document does not supersede any existing file. `effective_date` is only the record date and is not an effective date for a canonical current declaration.

## 7. Append-Only and File Change Boundary

This document follows the append-only principle.

This change adds only the following two files:

- `14-ai-development/adr/OWNER-RULING-bmcp-1217-canonical-current-2026-12-03.md`
- `14-ai-development/adr/OWNER-RULING-bmcp-1217-canonical-current-2026-12-03.en.md`

No existing document content is deleted, modified, or rewritten. References to existing ADRs, the protocol index, governance registers, and the consumption register are solely for identifying existing facts and do not constitute modifications to their content.

This document and its English counterpart have corresponding structures. Both are informative records and create no new canonical authority.

## 8. Recorded Status

RECORDED — NOT A RATIFICATION OF CANONICAL CURRENT

This status means only that the limited record described above is recorded. It does not mean that this document has received independent approval, that a canonical current version has been declared, that any OPEN item has been closed, or that any existing gate or ratification gate has been completed.
