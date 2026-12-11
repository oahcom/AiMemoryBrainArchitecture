---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: architecture
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Candidate
    canonical_scope: "Governance: normative source pinning and scope authority contract"
    canonical_scope_id: "architecture/normative-source-pin-and-scope-authority-contract"
    canonical_scope_keywords:
      - governance
      - scope-authority
      - blob-sha-pinning
      - ssot-arbitration
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/00-governance/normative-source-pin-and-scope-authority-contract.md"
    zh-CN: "docs/zh-CN/00-governance/normative-source-pin-and-scope-authority-contract.md"
---
# Normative Source Pinning, Isolation Schema, and Scope Authority Contract
- Document ID: GOV-REG-SSOT-001
- Status: `DRAFT / CANDIDATE` (Issue `#3397`, Wave `PG3-02`; pending independent Owner review)
- Owner: A — Architecture Authority + `META_GOV`
- English mirror: [docs/en/00-governance/normative-source-pin-and-scope-authority-contract.md](../docs/en/00-governance/normative-source-pin-and-scope-authority-contract.md)
- Chinese mirror: [docs/zh-CN/00-governance/normative-source-pin-and-scope-authority-contract.md](../docs/zh-CN/00-governance/normative-source-pin-and-scope-authority-contract.md)
## 1. Scope, Authoritative Standards, and Upstream Mounting Registry
This normative contract closes `PG3-02` (Issue `#3397`) for open governance decisions `DEC-14`, `DEC-16`, `DEC-17`, and `DEC-18` under Owner A (`Architecture Authority`) and `META_GOV` (`Governance & Registry Compliance`). It aligns with IETF RFC 8126 (BCP 26) / `draft-ietf-ianabis-rfc8126bis`, JSON Schema Draft 2020-12 (Core & Validation), ISO/IEC/IEEE 42010, TOGAF Architecture Governance, CNCF Governance, Git content-addressed objects, and SLSA v1.0 Provenance.
To maintain zero file collision with concurrent open pull requests (including `#3466`/`#3369`, `#3157`, `#3379`, and `#3551`), mechanical mounting into `work-item-registry.schema.json`, `00-governance/document-scope-registry.yaml`, and `00-governance/implementation-evidence/2026-11-26-20-decision-acceptance-register.md` is deferred to minimal post-merge follow-up commits.
## 2. Mechanical Isolation Schema for `SYS-*` vs. `Owner A-I` (`DEC-14`)
Capability namespaces (`SYS-*`) and accountability roles (`Owner A` through `Owner I`, plus `META_GOV`) MUST be mechanically separated using JSON Schema Draft 2020-12 with `unevaluatedProperties: false`:
```yaml
$schema: "https://json-schema.org/draft/2020-12/schema"
type: object
unevaluatedProperties: false
required: [capability_namespace, owner_role, implementation_binding]
properties:
  capability_namespace:
    type: string
    pattern: "^SYS-[A-Z0-9][A-Z0-9_-]{1,31}$"
    not: { pattern: "^(Owner [A-I]|META_GOV)$" }
  owner_role:
    type: string
    enum: ["Owner A", "Owner B", "Owner C", "Owner D", "Owner E", "Owner F", "Owner G", "Owner H", "Owner I", "META_GOV"]
    not: { pattern: "^SYS-" }
  implementation_binding:
    const: "DEFERRED_TO_ENGINEERING_PHASE"
```
Any registry entry mixing `SYS-*` into `owner_role` or an Owner role into `capability_namespace` MUST fail schema validation closed.
## 3. Owner I / Owner H Canonical Root Restoration Matrix and `blob_sha` Contract (`DEC-16`, `DEC-17`)
`DEC-16` and `DEC-17` strictly govern per-file restoration eligibility of canonical root documents under `09-security-governance/` (Owner I) and `08-bmcp-protocol/` (Owner H); they are distinct from the frozen `I-01..I-24` architecture invariant set. Whole-branch `git merge` or `git rebase` backfill is unconditionally forbidden (`whole_branch_merge_prohibited: true`); only audited single-file extraction pinned by 40-character `blob_sha` is permitted.
| Eligibility State | Scope & Required Proof | Admission Rule |
| --- | --- | --- |
| `ELIGIBLE_PINNED` | Audited historical canonical roots under `09-security-governance/` (Owner I) or `08-bmcp-protocol/` (Owner H) | Requires 40-hex `source_commit_sha` + `expected_blob_sha` verified 3-way against `git hash-object` and `git ls-tree`, plus sign-off by `Owner A + Domain Owner (I/H) + META_GOV` |
| `CONDITIONAL_REVIEW` | Cross-scope historical canonical roots spanning multiple domains | Requires all `ELIGIBLE_PINNED` proofs plus an explicit scope-deduplication conflict report |
| `FROZEN_NO_RESTORE` | Deprecated roots superseded by subsequent ADRs | Restoration strictly prohibited |
| `FORBIDDEN_ADDITION` | Frozen canonical invariant set (`I-01..I-24`) and top-level registry IDs | Strictly prohibits adding any 25th invariant or any unregistered top-level ID |
## 4. Pure-Architecture Semantic Freeze Redlines (`DEC-18`)
Every governed contract in this pure-architecture repository MUST carry `IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE` and enforce five non-negotiable redlines:
1. Zero Rust or Python implementation source changes or physical crate path bindings.
2. Zero coupling to specific runtime libraries or vendor SDK internals.
3. Zero reverse dependency on downstream engineering repositories.
4. Frozen top-level invariant and decision-namespace IDs (`I-01..I-24` closed).
5. Explicit deferral of concrete engineering implementation details to downstream engineering phases.
## 5. SSOT Three-Level Total-Order Arbitration and Mirror Pinning
When canonical root files, registry entries, and bilingual mirrors diverge, authority resolves strictly in total order:
1. **Level 1**: Canonical root specification file under its normative directory.
2. **Level 2**: `00-governance/document-scope-registry.yaml` scope and authority declaration.
3. **Level 3**: Derived bilingual mirror views under `docs/en/` and `docs/zh-CN/`.
Every derived mirror MUST declare both `normative_source_path` and a bare 40-hex `normative_source_blob_sha` matching the Level 1 canonical root blob; any mismatch MUST fail closed and classify the mirror as `STALE_DERIVED_VIEW`.
## 6. Falsifiable Verification Gates (`GATE-GOV-REG-01..06`)
- **`GATE-GOV-REG-01`**: Validates `DEC-14` JSON Schema Draft 2020-12 mechanical isolation with zero `SYS-*` / `Owner` role conflation.
- **`GATE-GOV-REG-02`**: Validates `DEC-16/17` per-file eligibility matrix enforcement (zero whole-branch merge backfill, zero `FROZEN_NO_RESTORE` restoration, zero additions beyond `I-01..I-24`).
- **`GATE-GOV-REG-03`**: Verifies 100% three-way parity among `expected_blob_sha`, `git hash-object`, and `git ls-tree`.
- **`GATE-GOV-REG-04`**: Verifies `DEC-18` `IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE` declaration and zero Rust/Python source modifications.
- **`GATE-GOV-REG-05`**: Verifies Level 1–3 SSOT arbitration and `normative_source_blob_sha` parity between canonical roots and mirrors.
- **`GATE-GOV-REG-06`**: Verifies zero duplicate scope keys and zero file-path collisions against concurrent PRs `#3466`/`#3369`, `#3157`, `#3379`, and `#3551`.
