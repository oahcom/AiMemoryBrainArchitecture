---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "This snapshot records the authorized retrospective registration task and its constraints. It is not independently verified as the exact original platform-transmitted prompt. Digest and byte count must be calculated from the persisted snapshot."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-902 — Register ScopeBinding Documentation Work

Repository: `oahcom/AiMemoryBrainArchitecture`

Original pull request: #2011

Original branch: `docs/02-scope-binding-align`

Original base: `main` at `d448fd6f657c70e6748870745848e81989e65983`

Original head: `b06ede9db61206dbd16f1e11563420af6be84843`

Date: 2026-12-01

Assigned Work Item: `AID-2026-902`

## Assignment

Establish retrospective Work Item registration and complete Session Evidence for the AI-assisted documentation work already carried by PR #2011.

The original PR changes four paths:

- `02-domain-model/scope-and-permission-model.md`
- `docs/en/02-domain-model/scope-and-permission-model.md`
- `docs/zh-CN/02-domain-model/scope-and-permission-model.md`
- `14-ai-development/reports/steward-adoption-baseline.json`

The registration work must not modify these four paths or rewrite their technical content.

## Original documentation objective

Align the normative ScopeBinding model and both bilingual mirrors with the five binding semantics of the Principal/Actor/Authorization contract.

The original documentation contribution makes the following matters explicit:

1. The eight-dimension ScopeBinding tuple, its semantics, binding sources, and missing/ambiguous determinations.
2. Required-dimension enforcement and fail-closed authorization behavior.
3. Ownership Scope, Applicability Scope, and explicit Sharing grant separation.
4. Non-transferable authorization decisions bound to the exact action, resource, scope tuple, audience, and epoch.
5. Complete cache-key binding and cache validity.
6. Fail-closed identity, credential, delegation, policy, owner, lifecycle, and epoch handling.
7. Four additional testable acceptance items.

## Registration requirements

1. Use Work Item ID `AID-2026-902`.
2. Create the four Work Item registration deliverables:
   - `manifest.yaml`
   - `session-evidence.md`
   - `prompt-v1.md`
   - INDEX registration row.
3. Record the original PR base and head SHA exactly.
4. Link the Work Item to its tracking Issue.
5. Ensure the Issue body declares AI-assisted work.
6. Ensure the Issue body references the exact Session Evidence path.
7. Ensure the PR body has the required five-line traceability header.
8. Ensure the PR body has a three-column per-Issue mapping table.
9. Record the supplied original AI session identifier and the operator's stated role accurately.
10. Distinguish coordinator-reported verification from independently reproduced verification.

## Prompt provenance requirements

This persisted snapshot is a documentary record of the authorized task and constraints.

It must not be represented as a byte-for-byte authenticated export of the original ChatGPT conversation.

The original PR description supplies the following session identifier:

`6b0eb0f6-fdc4-83ec-a52a-c34dce224068`

The original PR attributes the document text to that session and states that the operator supplied the source material and applied the reply verbatim.

Record the identifier as supplied, without claiming independent authentication.

Calculate the following values from the actual persisted `prompt-v1.md` bytes:

- SHA-256.
- UTF-8 byte count.
- Git blob SHA.

Do not invent or estimate these values.

## Scope

### In scope

- `14-ai-development/work-items/AID-2026-902/manifest.yaml`
- `14-ai-development/work-items/AID-2026-902/session-evidence.md`
- `14-ai-development/work-items/AID-2026-902/prompt-v1.md`
- `14-ai-development/work-items/INDEX.md`
- Tracking Issue body.
- PR #2011 traceability header and mapping table.

### Out of scope

- Changing any of the four paths already carried by PR #2011.
- Changing the normative ScopeBinding documentation.
- Changing either bilingual mirror.
- Changing claim creation, validation, immutability, or ledger semantics.
- Changing GitHub Actions workflows, branch protection, required contexts, or CI configuration.
- Claiming Owner approval, independent review, semantic parity, or final acceptance without separate evidence.

## Acceptance criteria

1. The Work Item ID is consistently `AID-2026-902`.
2. Both Markdown work records contain GOV-DOC-002-compliant `document_metadata`.
3. The manifest identifies PR #2011's exact base and head.
4. The manifest references the tracking Issue and Session Evidence.
5. The Issue contains the exact AI-assisted declaration block.
6. The PR header contains the required five fields.
7. The PR mapping table contains exactly three columns.
8. The INDEX row matches the repository's existing column structure.
9. The prompt snapshot digest, byte count, and blob SHA are calculated from persisted bytes.
10. No original documentation or mirror content is changed by this registration task.
11. Review, acceptance, and merge status are reported only when independently supported by evidence.

## Verification boundary

The original PR reports successful local bilingual validation, incremental GOV-DOC-002 validation, Markdown link integrity, source revision pointer validation, line-ending validation, and repository hygiene validation.

These historical results may be recorded as coordinator-reported results.

They must not be represented as new executions, independent review, merge verification, or Owner acceptance.
