---
document_metadata:
  domain: "architecture"
  role: "design-specification"
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-architecture normative contract draft; implementation and conformance runs deferred to engineering phase."
    usage_status: "Active"
    modification_status: "Unchanged"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Normative source pin, SYS-Owner isolation schema, and I/H root recovery matrix"
    canonical_scope_id: "governance/normative-source-pin-and-scope-authority"
    canonical_scope_keywords:
      - normative-source-pin
      - dec-14
      - dec-16
      - dec-17
      - dec-18
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/00-governance/normative-source-pin-and-scope-authority-contract.md"
    zh-CN: "docs/zh-CN/00-governance/normative-source-pin-and-scope-authority-contract.md"
---
# Normative Source Pin and Scope Authority Contract (`PG3-02`)

- **Document ID**: `PG3-02` (Closes `DEC-14`, `DEC-16`, `DEC-17`, `DEC-18`)
- **Status**: `Draft / CANDIDATE` (`IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE`)
- **Owners**: `Owner A` (Architecture Authority) + `META_GOV` (Governance & Registry Compliance)
- **Invariant Freeze**: `I-01..I-24` strictly frozen; adding `I-25` or unregistered top-level invariant IDs is **MUST NOT** / prohibited.
- **Zero-Collision Integration Note**: Standalone normative contract; mounting into `00-governance/document-scope-registry.yaml` and `00-governance/implementation-evidence/2026-11-26-20-decision-acceptance-register.md` is deferred to a minimal follow-up PR after merge.

## 1. Scope, Audit Gaps, and Authoritative Standards

This contract closes four open governance gaps in `00-governance/implementation-evidence/2026-11-26-20-decision-acceptance-register.md` and `00-governance/document-scope-registry.yaml`:

1. `DEC-14` (`OPEN`): `SYS-*` subsystem capability namespaces and `Owner A..I` accountability roles lack a mechanically enforced isolation schema.
2. `DEC-16` / `DEC-17` (`OPEN`): Restoring historical normative root files under `09-security-governance/` (Owner I) and `08-bmcp-protocol/` (Owner H) lacks a file-by-file eligibility matrix and strict `blob_sha` verification, creating whole-branch merge contamination risk.
3. `DEC-18` (`OPEN`): The pure-architecture semantic freeze boundary (`IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE`) is not yet field-enforced.
4. `SSOT Drift`: Root normative files, `document-scope-registry.yaml`, and `docs/{en,zh-CN}/` mirror views lack a total-order arbitration rule and `normative_source_blob_sha` pin.

Authoritative external references:
- Registry & namespace isolation: IETF RFC 8126 (BCP 26), `draft-ietf-ianabis-rfc8126bis`.
- Machine-verifiable contracts: JSON Schema Draft 2020-12 (Core & Validation).
- Architecture description boundaries: ISO/IEC/IEEE 42010, TOGAF Architecture Governance, CNCF Governance.
- Content-addressed provenance: Git Objects (`git hash-object` / `git ls-tree`), SLSA v1.0 Provenance.

## 2. `SYS-*` and `Owner A–I` Mechanical Isolation Schema (`DEC-14`)

All governance registry entries **MUST** validate against a JSON Schema Draft 2020-12 contract with `unevaluatedProperties: false`:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "unevaluatedProperties": false,
  "required": ["capability_namespace", "owner_role", "implementation_binding"],
  "properties": {
    "capability_namespace": {
      "type": "string",
      "pattern": "^SYS-[A-Z0-9][A-Z0-9_-]{1,31}$",
      "not": { "pattern": "^(Owner [A-I]|META_GOV)$" }
    },
    "owner_role": {
      "type": "string",
      "enum": [
        "Owner A", "Owner B", "Owner C", "Owner D", "Owner E",
        "Owner F", "Owner G", "Owner H", "Owner I", "META_GOV"
      ],
      "not": { "pattern": "^SYS-" }
    },
    "implementation_binding": {
      "type": "string",
      "const": "DEFERRED_TO_ENGINEERING_PHASE"
    }
  }
}
```

- `capability_namespace` **MUST** match `^SYS-[A-Z0-9][A-Z0-9_-]{1,31}$` and **MUST NOT** overload any `Owner A..I` or `META_GOV` identifier.
- `owner_role` **MUST** belong to the closed enumeration `{Owner A..Owner I, META_GOV}` and **MUST NOT** carry a `SYS-` prefix.
- `implementation_binding` **MUST** equal `DEFERRED_TO_ENGINEERING_PHASE` in all pure-architecture documents.

## 3. Owner I / Owner H File-by-File Recovery Eligibility Matrix and `blob_sha` Contract (`DEC-16`, `DEC-17`)

Whole-branch `git merge` or `git rebase` backfill of historical branches is **MUST NOT** / strictly prohibited (`whole_branch_merge_prohibited: true`). Recovery **MUST** operate strictly via single-file content-addressed `blob_sha` extraction.

Note that `DEC-16` and `DEC-17` govern normative root files under `09-security-governance/` (Owner I) and `08-bmcp-protocol/` (Owner H), NOT invariant identifiers `I-01..I-24`.

| Eligibility State | Scope & Condition | Mandatory Verification & Approval |
| --- | --- | --- |
| `ELIGIBLE_PINNED` | Audited historical normative root files in `09-security-governance/` (Owner I) and `08-bmcp-protocol/` (Owner H) | 40-hex `source_commit_sha` + `expected_blob_sha` tripartite match (`git hash-object` == `git ls-tree` == pin) + `Owner A` + domain Owner (`I` or `H`) + `META_GOV` |
| `CONDITIONAL_REVIEW` | Cross-scope historical normative root files | Requires scope-deduplication conflict report before pin |
| `FROZEN_NO_RESTORE` | Deprecated root files superseded by later ADRs | Restoration **MUST NOT** occur |
| `FORBIDDEN_ADDITION` | Invariant set `I-01..I-24` and unregistered top-level IDs | Adding `I-25` or unregistered top-level IDs is **MUST NOT** / strictly forbidden |

## 4. Pure-Architecture Semantic Freeze Redlines (`DEC-18`)

Every pure-architecture contract in this repository **MUST** declare `IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE` and **MUST** obey five hard redlines:

1. Zero modifications to `crates/**`, `*.rs`, or CI `*.py` execution code.
2. Zero runtime library or binary crate coupling.
3. Zero reverse dependency on downstream engineering repositories.
4. Strict freeze of invariant IDs `I-01..I-24` (zero `I-25` additions).
5. Explicit deferral of concrete runtime algorithms, storage engines, and deployment bindings to the engineering phase.

## 5. SSOT Three-Tier Total-Order Arbitration and Mirror Anchors

Normative authority follows a strict three-tier total order:

1. **Level 1**: Root-directory normative files (`00-governance/`, `08-bmcp-protocol/`, `09-security-governance/`, etc.).
2. **Level 2**: `00-governance/document-scope-registry.yaml` (scope classification and governed-root authority).
3. **Level 3**: `docs/en/` and `docs/zh-CN/` derived bilingual mirror views.

Every Level 3 derived mirror **SHOULD** carry `normative_source_path` and a 40-hex `normative_source_blob_sha` (or `bilingual_counterpart.source` pin). Whenever a mirror drifts from its Level 1 source blob, gates **MUST** fail-closed and classify the mirror as `STALE_DERIVED_VIEW`.

## 6. Falsifiable Acceptance Gates (`GATE-GOV-REG-01..06`)

- `GATE-GOV-REG-01`: `DEC-14` JSON Schema Draft 2020-12 mechanical isolation passes with zero `SYS-*` / `Owner` conflation.
- `GATE-GOV-REG-02`: `DEC-16/17` file-by-file eligibility matrix passes with zero whole-branch merge, zero `FROZEN_NO_RESTORE`, and zero `I-25`.
- `GATE-GOV-REG-03`: `expected_blob_sha` achieves 100% tripartite consistency with `git hash-object` and `git ls-tree`.
- `GATE-GOV-REG-04`: `DEC-18` `IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE` declaration present with zero Rust/Python changes.
- `GATE-GOV-REG-05`: Level 1 / Level 3 SSOT `normative_source_blob_sha` anchor consistency passes (no `STALE_DERIVED_VIEW`).
- `GATE-GOV-REG-06`: Zero duplicate scope keys and zero path collisions with `#3369`, `#3157`, or `#3379`.
