---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "Owner H (BMCP Protocol) / Owner I (Security Governance) / Owner D (Canonical Memory) / Owner A (Architecture Governance)"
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
        - "Issue #3398 (PG3-03): BMCP 1.3.0 NFKC namespace canonicalization security pipeline, Phase 1 isolation, and 14 conformance vectors"
        - "08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror of pure-architecture normative contract (PG3-03); runtime conformance not yet executed."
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md"
---

- Source: [Normative source specification](../../../08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md)
- Source revision: e3cfb3470ab524486169be43606fd70b1e4355b3

# BMCP 1.3.0 Namespace Canonicalization Security Pipeline and Conformance Vectors (`BMCP-NS-CANON-v2`)


## 1. Normative Scope & External Standards

This contract is a unidirectional security and conformance supplement to `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` (1.3.0 `CANDIDATE` Phase-2). It preserves Phase 1 (`1.2.17`) frozen semantics, preserves the 24-invariant ceiling (`I-01..I-24`). Ownership spans **Owner H** (pipeline, negotiation, `ns_key` isolation), **Owner I** (UTS #39 & Bidi security), **Owner D** (`owner_snapshot` & monotonic `fence_epoch`), and **Owner A** (`Unverified -> Verified` promotion).

Grounded in **UAX #15** (NFKC `U+FDFA` `11.0x` expansion + 3 spaces, §12.1 NPSS `Cn`, §13 Stream-Safe `<= 30` tightened to `<= 4`), **UTS #39** (§4 `skeleton(X)`, §5.2 `Highly Restrictive`, §5.3 mixed-number), **RFC 8264** (§3 Prep vs Enforce, §6.3 hierarchical segments, §7 6-step order & `<= 3` reruns), **RFC 5893** (Bidi), **RFC 3986** (no post-split percent-decoding), and **CVE-2021-42574** (Trojan Source, CVSS 8.3 HIGH).

## 2. Five-Stage Fail-Closed Pipeline (`BMCP-NS-CANON-v2`)

| Stage | Normative Rule | Error Code |
| --- | --- | --- |
| **Stage 0: Raw UTF-8 Pre-Check** | Raw `<= 256 B`; forbid `%XX` percent-encoding; pre-NFKC reject Bidi (`U+202A..202E`, `U+2066..2069`, `U+200E`, `U+200F`, `U+061C`), zero-width/BOM (`U+200B..200D`, `U+FEFF`), `Cc`/`Co`/`Cs`/`Cn`, and non-ASCII `Zs`. | `NS_ERR_PERCENT_ENCODING_FORBIDDEN`, `NS_ERR_FORBIDDEN_CODEPOINT`, `NS_ERR_RAW_LENGTH_EXCEEDED` |
| **Stage 1: Segment Split** | Split strictly on literal `U+002F`; reject empty segments and depth `> 8`. | `NS_ERR_INVALID_SEGMENT_STRUCTURE`, `NS_ERR_MAX_DEPTH_EXCEEDED` |
| **Stage 2: PRECIS + Bounds** | Apply RFC 8264 §7 (`toLowerCase()` -> NFKC -> RFC 5893 Bidi); reject post-NFKC `U+002F`/`U+2044`/`U+2215`/`U+29F8` or whitespace; enforce segment `<= 64 B`, total `<= 256 B`, expansion `<= 3.0x`, consecutive combining marks `<= 4`. | `NS_ERR_COMPAT_DELIMITER_OR_SPACE_INJECTION`, `NS_ERR_EXPANSION_OR_BOUND_EXCEEDED`, `NS_ERR_COMBINING_MARK_STORM` |
| **Stage 3: UTS #39 Guard** | Enforce `Highly Restrictive` script profile and single-script digits; reject tenant-scoped `skeleton()` collisions on registration or `owner_snapshot` write. | `NS_ERR_MIXED_SCRIPT_OR_DIGITS`, `NS_ERR_CONFUSABLE_SKELETON_COLLISION` |
| **Stage 4: Idempotence** | Require `canon(x) == x` in `<= 3` runs and `isNFKC(full_ns) == true`. | `NS_ERR_NON_IDEMPOTENT` |

## 3. Phase 1 (`1.2.17`) Zero-Backflow Isolation & Phase 2 (`1.3.0`) Negotiation

- `v1` keys use `sha256("v1:" + nfc_ns)`; `v2` keys use `sha256("v2:" + canon_v2_ns)`.
- Handshake negotiates `namespace_canon_profile` and immutable `unicode_version_pin`.
- Upgraded `v2` namespaces reject `v1` downgrade (`NS_ERR_PROTOCOL_DOWNGRADE_FORBIDDEN`) and require strictly increasing Owner D `fence_epoch` on migration.

## 4. Conformance Vectors (`TV-NS-01..14`) & Acceptance Gates (`GATE-BMCP-NS-01..06`)

| Vector | Case | Expected | Vector | Case | Expected |
| --- | --- | --- | --- | --- | --- |
| `TV-NS-01` | Pure ASCII path | `ACCEPT` | `TV-NS-08` | ZWJ/ZWNJ/BOM (`U+200B..200D`, `U+FEFF`) | `REJECT` |
| `TV-NS-02` | Valid multilingual (`Highly Restrictive`) | `ACCEPT` | `TV-NS-09` | `U+FDFA` `11.0x` expansion bomb | `REJECT` |
| `TV-NS-03` | NFD + uppercase | `ACCEPT` | `TV-NS-10` | Non-ASCII whitespace (`Zs`) | `REJECT` |
| `TV-NS-04` | Half-width Katakana | `ACCEPT` | `TV-NS-11` | Cross-script homoglyph (`skeleton()`) | `REJECT` |
| `TV-NS-05` | Compatibility `/` (`U+FF0F`) | `REJECT` | `TV-NS-12` | `Co` (PUA) / `Cn` (unassigned) | `REJECT` |
| `TV-NS-06` | `U+2044`/`U+2215`/`U+29F8` | `REJECT` | `TV-NS-13` | `%2F` or `> 4` combining marks | `REJECT` |
| `TV-NS-07` | Trojan Source Bidi controls | `REJECT` | `TV-NS-14` | `v1` downgrade or non-idempotent | `REJECT` |

- `GATE-BMCP-NS-01`: Phase 1 (`1.2.17`) zero-backflow dual-track key isolation & downgrade denial.
- `GATE-BMCP-NS-02`: 100% Fail-Closed rejection of Bidi, zero-width/BOM, compatibility `/`, `Cc/Co/Cs/Cn`, non-ASCII `Zs`, and `%2F`.
- `GATE-BMCP-NS-03`: Bounds enforcement (`<= 3.0x` expansion, `<= 64 B` segment, `<= 256 B` total, `<= 8` segments, `<= 4` combining marks).
- `GATE-BMCP-NS-04`: UTS #39 `Highly Restrictive` + tenant `skeleton()` collision blocking.
- `GATE-BMCP-NS-05`: Idempotent convergence (`<= 3` runs) & pinned `unicode_version_pin`.
- `GATE-BMCP-NS-06`: `Unverified -> Verified` promotion requires 14/14 green vectors, EN/zh-CN parity, 24-invariant ceiling preserved, and Owner H/I/D/A sign-off.
