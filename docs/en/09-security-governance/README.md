---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: index
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "29bc6f3e97475059a35ba5e766333775a5e0c4d266714c84135948d0305d3e6b"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "AID-2026-109 bounded I source-root recovery"
        - "Source branch session-i-security-governance-2026-11-16 @ 8abddf814467b271344a9814613a6b7ca6a446c6"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "Navigation index only; each of the five linked contracts declares canonical_status: Canonical in its own frontmatter; normative_status remains Informative."
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_scope: "Bounded I security-governance source-root navigation"
    canonical_scope_id: "security-governance/root-index"
    canonical_scope_keywords:
      - security-governance
      - source-root
      - navigation
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/README.md"
---

# Security, Identity & Governance

This is the bounded canonical entry point for the restored I-domain source set.

## Scope of this recovery

AID-2026-109 restores only five policy/contract documents selected against the I-root blockers in F4, F6 and F7 of the 2026-11-26 A–I + Storage composition review. It does **not** import the historical `session-i-security-governance-2026-11-16` tree wholesale. That branch contains 91 files under this domain; the other files are not restored by this work item.

Each of the five documents declares `canonical_status: Canonical` in its own frontmatter. That field is authoritative; this README is a guide, not a normative source. Their `normative_status: Informative` and `decision_status: Draft` remain as recorded. Their presence does not ratify Phase 3.x decisions, approve a production policy, or establish implementation/conformance evidence.

## Canonical I documents

- [Global Forget Target Inventory and Completion Evidence Contract](global-forget-target-inventory-and-completion-evidence.md)
- [Forget, Retention, Backup and Physical Erasure Policy](forget-retention-backup-and-erasure-policy.md)
- [Principal, ActorRef and Authorization Contract](principal-actor-and-authorization-contract.md)
- [Scope and Revocation Policy](scope-and-revocation-policy.md)
- [Security, Identity & Governance Overview](security-and-identity-overview.md)
- [Phase 1 Stateless Authorization Ruling and ADR](phase1-stateless-authorization-ruling-and-adr.md)

## Authority boundaries that remain controlling

- **D is the sole logical authority** for ForgetOperation identity and ForgetFence generation/cursor. I owns authorization, retention, global inventory/completion policy and physical-erasure requirements; it does not issue or advance D's Fence. See AID-2026-089.
- **H replay disclosure independently rechecks current I authorization and current D Fence/lineage**, fail-closed. A historical receipt/signature is not current authorization. See AID-2026-099 HIR-18.
- Storage-local Fence data, if present, is a D-derived rebuildable projection, not a second authority.
- All five restored documents are `normative_status: Informative`, `decision_status: Draft`, and have no `approved_version`. Exact Owner acceptance and implementation evidence remain outstanding.

## Evidence

Original source branch: `session-i-security-governance-2026-11-16` @ `8abddf814467b271344a9814613a6b7ca6a446c6`.

Restoration and source/new blob comparisons are recorded in [AID-2026-109](../14-ai-development/work-items/AID-2026-109/i-security-governance-root-restoration.md).

## Status of the Chinese side

Although the following five documents carry the metadata `canonical_status: Canonical`, their current zh-CN mirrors do not constitute Chinese normative texts. Their bodies remain predominantly in English, with only limited Chinese headings or notes. They are not complete Chinese translations and must not be treated as Chinese normative documentation.

Affected documents:

- `forget-retention-backup-and-erasure-policy.md`
- `global-forget-target-inventory-and-completion-evidence.md`
- `principal-actor-and-authorization-contract.md`
- `scope-and-revocation-policy.md`
- `security-and-identity-overview.md`

Readers should consult the corresponding Canonical source documents when interpreting or citing normative requirements. This notice does not change Canonical status, document authority, or existing mirror relationships.

## Implementation Mapping

Measured against `origin/main` at `b423e39850ffe3de326fb54a6ab427b8406d7f13`. Rows record where a contract is written down and where an entry point exists in the tree; presence is not conformance, ratification or runtime evidence.

| I responsibility | Written down at | Entry point present at | Status |
|---|---|---|---|
| Global Forget target inventory and completion evidence | `09-security-governance/global-forget-target-inventory-and-completion-evidence.md:58` | policy only | DOCUMENTED |
| Forget, retention, backup and physical erasure | `09-security-governance/forget-retention-backup-and-erasure-policy.md:58` | `crates/memory-authorization/src/forget_fence.rs:423` | PRESENT (source only) |
| Principal, ActorRef and authorization decisions | `09-security-governance/principal-actor-and-authorization-contract.md:61` | `crates/memory-authorization/src/lib.rs:351`, `:423`; `src/evidence.rs:197` | PRESENT (source only) |
| Scope binding | `09-security-governance/scope-and-revocation-policy.md` | `crates/memory-authorization/src/scope_binding.rs:154` | PRESENT (source only) |
| Revocation | `09-security-governance/scope-and-revocation-policy.md` | `crates/memory-authorization/src/revocation.rs:136` | PRESENT (source only) |
| Delegation depth and validity | `09-security-governance/principal-actor-and-authorization-contract.md:146` | `crates/memory-authorization/src/delegation.rs:169`; `src/delegation_validity.rs:109` | PRESENT (source only) |
| Break-glass obligations and authorization audit records | `09-security-governance/security-and-identity-overview.md:193` | `crates/memory-authorization/src/break_glass.rs:70`; `src/audit.rs:111` | PRESENT (source only) |
| ActorRef / ScopeRef decision inputs | `09-security-governance/security-and-identity-overview.md:193` | `crates/memory-domain/src/lib.rs:103`, `:225` | PRESENT (source only) |

The measured roll-up for this domain already lives at `09-security-governance/security-and-identity-overview.md:193`, `:205`, `:216` and `:226`, with mirrors at `docs/en/09-security-governance/security-and-identity-overview.md:191`, `:203`, `:214`, `:224` and `docs/zh-CN/09-security-governance/security-and-identity-overview.md:205`, `:217`, `:228`, `:238`. This index points at those tables and reproduces none of them.

## Deviation Register

| ID | Deviation | Status | Basis |
|---|---|---|---|
| DG-DEV-01 | This index states the five restored documents carry `normative_status: Informative`, `decision_status: Draft` and no `approved_version`; the five files measure `decision_status: Approved` (`:8`), `approved_version` present (`:11`) and `normative_status: Normative` (`:46`/`:47`) | DIVERGENT (index prose against file frontmatter) | `09-security-governance/README.md:59`, `:74` |
| DG-DEV-02 | Monotonic Epoch must govern authorization jointly with ActorRef / ScopeRef | PARTIAL | `09-security-governance/security-and-identity-overview.md:205` |
| DG-DEV-03 | Every reinstatement must append new provenance and must not reuse a historical record | PARTIAL | `09-security-governance/security-and-identity-overview.md:205` |

DG-DEV-01 is registered here, not edited in place: this slice appends sections and leaves the existing statements of the index unchanged. The row records a measured contradiction so that no reader upgrades either side silently.

## Unimplemented Items

| ID | Item | Status | Basis |
|---|---|---|---|
| DG-OPEN-01 | Joint monotonic-Epoch enforcement during authorization | NOT IMPLEMENTED | `09-security-governance/security-and-identity-overview.md:216` |
| DG-OPEN-02 | New-provenance enforcement on every reinstatement | NOT IMPLEMENTED | `09-security-governance/security-and-identity-overview.md:216` |
| DG-OPEN-03 | External federation and key rotation (CANDIDATE, Phase-2) | NOT A CURRENT COMMITMENT | `09-security-governance/security-and-identity-overview.md:216` |
| DG-OPEN-04 | Implementation and conformance evidence for the five restored contracts | NOT ESTABLISHED | `09-security-governance/README.md:74` |
| DG-OPEN-05 | Exact Owner acceptance naming the artifact version it covers | NOT RECORDED | `09-security-governance/README.md:74` |

## Responsibility and Ownership

Reproduced from `09-security-governance/security-and-identity-overview.md:226` (Owner Ruling 2026-12-01); crate ownership does not imply completed conformance.

| Area | Responsible Owner | Basis |
|---|---|---|
| Security and identity policy; DECIDED invariants | Architecture Owner | Owner Ruling 2026-12-01 |
| Authorization, ActorRef / ScopeRef and Epoch enforcement | CRATES/memory-authorization | `crates/memory-authorization/` |
| Provenance, claim identity and reinstatement invariants | CRATES/memory-domain | `crates/memory-domain/` |
| Forget and lifecycle enforcement | CRATES/memory-store | `crates/memory-store/` |
| External federation and key rotation Phase-2 decisions | Architecture Owner | Owner Ruling 2026-12-01 |

This index records presence, deviation and ownership only. It claims no conformance, no Owner acceptance and no runtime test.
## Threat Model, APR-v2 Supply-Chain Integrity & CVE Red-Team Gate (`#3334`)

- **Threat Model & CVE Vectors**: [`threat-model-and-adversarial-test-plan.md`](./threat-model-and-adversarial-test-plan.md) §7 registers all 9 red-team regression vectors: `RT-CVE-49596`, `RT-CVE-6514`, `RT-CVE-32711`, `RT-CVE-54135`, `RT-CVE-53109`, `RT-CVE-67644`, `RT-CVE-64439`, `RT-CVE-68664`, `RT-CVE-33017`.
- **SQLite Adapter CVE Hardening**: [`02-domain-model/sqlite-adapter-cve-hardening-addendum.md`](../02-domain-model/sqlite-adapter-cve-hardening-addendum.md) specifies the filter-key regex allowlist, `realpath` + separator prefix, and anti-polymorphic deserialization rules.
- **CVE Red-Team CI Gate**: `scripts/ci/check_cve_redteam_gate.py`, `.github/workflows/security-redteam-gate.yml`, and [`02-domain-model/sqlite-adapter-cve-hardening-addendum.md`](../02-domain-model/sqlite-adapter-cve-hardening-addendum.md) (APR-v2 DSSE/Sigstore sidecar and validator are delivered separately in parent PR `#3960`).

## Additional Pure-Architecture Security Contracts (Post-Recovery)

The following pure-architecture design specification sits alongside the five AID-2026-109 recovered documents without altering their recovery scope or `DG-DEV-01` record:

- [Zero-Trust Memory Write Pipeline & Retrieval Side-Channel Defense Contract](zero-trust-memory-write-and-retrieval-side-channel-contract.md) (`Draft`, `Unverified`, `Non-Canonical`, `Informative`; Issue `#3880` replacing `#3149`, wired into [Threat Model & Adversarial Test Plan](threat-model-and-adversarial-test-plan.md) `ADV-14`).
