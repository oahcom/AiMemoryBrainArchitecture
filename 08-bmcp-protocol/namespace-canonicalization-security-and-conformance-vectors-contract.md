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
        - "08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Pure-architecture normative contract (PG3-03); runtime conformance not yet executed."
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
    source: null
    en: "docs/en/08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md"
---

# BMCP 1.3.0 Namespace Canonicalization Security Pipeline and Conformance Vectors (`BMCP-NS-CANON-v2`)

> **Status**: `Draft` / `Unverified` (Pure-Architecture Normative Supplement for Issue `#3398` / `PG3-03`)
> **Authority Scope**: Unidirectional security and conformance addendum to `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` (1.3.0 `CANDIDATE` Phase-2). Does not alter Phase 1 (`1.2.17`) frozen semantics, preserves the 24-invariant ceiling (`I-01..I-24`) (notably `I-01`, `I-15`, `I-16`, `I-20`, `I-22`).
> **Ownership**: **Owner H** (canonicalization pipeline, Phase 1/2 capability negotiation, `ns_key` prefix isolation), **Owner I** (UTS #39 `Highly Restrictive`, `skeleton()` collision audit, Bidi/Trojan Source defense), **Owner D** (`owner_snapshot` & monotonic `fence_epoch` binding), **Owner A** (`Unverified -> Verified` promotion governance).

## 1. Normative Standards & Threat Boundaries

`BMCP-NS-CANON-v2` closes the NFKC security gaps left open in Round 3 (`NFC -> NFKC`, post-trim, compatibility `/` rejection) against primary external standards:

- **UAX #15 (Unicode Normalization Forms)**: NFC expansion is bounded at `3x`, whereas NFKC has no `3x` bound (e.g., `U+FDFA` expands from 3 UTF-8 bytes to 33 bytes = `11.0x` and emits 3 spaces); §12.1 NPSS requires rejecting unassigned `Cn` code points; §13 Stream-Safe limits consecutive non-starter combining marks to `<= 30` (tightened below to `<= 4`).
- **UTS #39 (Unicode Security Mechanisms)**: §4 `skeleton(X)` confusable detection, §5.2 `Highly Restrictive` script restriction profile, §5.3 mixed-number detection.
- **RFC 8264 (PRECIS Framework) & RFC 5893 (Bidi Rule)**: §3 separates client Preparation from server Enforcement; §6.3 defines hierarchical segment handling; §7 mandates 6-step ordering with at most 3 rerun iterations to reach idempotence.
- **RFC 3986 & CVE-2021-42574 (Trojan Source, CVSS 8.3 HIGH)**: Forbids percent-decoding after delimiter splitting and requires pre-NFKC rejection of Bidi directional override/isolate controls.

## 2. Five-Stage Fail-Closed Canonicalization Pipeline (`BMCP-NS-CANON-v2`)

Every server-side enforcement entry point MUST execute Stages 0–4 in strict order and fail closed on the first violation:

| Stage | Mandatory Checks & Transformations | Fail-Closed Error Code |
| --- | --- | --- |
| **Stage 0: Raw UTF-8 Pre-Check** | Raw input `<= 256 B`; forbid any `%XX` percent-encoding; BEFORE NFKC reject Bidi controls (`U+202A..202E`, `U+2066..2069`, `U+200E`, `U+200F`, `U+061C`), zero-width/BOM (`U+200B..200D`, `U+FEFF`), General Categories `Cc`/`Co`/`Cs`/`Cn`, and all non-ASCII `Zs` whitespace. | `NS_ERR_PERCENT_ENCODING_FORBIDDEN`, `NS_ERR_FORBIDDEN_CODEPOINT`, `NS_ERR_RAW_LENGTH_EXCEEDED` |
| **Stage 1: Segment Split** | Split strictly on literal `U+002F` (`/`). Reject empty segments (leading/trailing/consecutive `/`) and depth `> 8` segments. | `NS_ERR_INVALID_SEGMENT_STRUCTURE`, `NS_ERR_MAX_DEPTH_EXCEEDED` |
| **Stage 2: Segment PRECIS + Bounds** | Per segment, apply RFC 8264 §7 order: `toLowerCase()` -> NFKC -> RFC 5893 Bidi rule. Reject if post-NFKC output contains `U+002F`, `U+2044`, `U+2215`, `U+29F8`, or any whitespace; enforce segment `<= 64 B`, full path `<= 256 B`, UTF-8 expansion ratio `<= 3.0x`, and consecutive combining marks `<= 4`. | `NS_ERR_COMPAT_DELIMITER_OR_SPACE_INJECTION`, `NS_ERR_EXPANSION_OR_BOUND_EXCEEDED`, `NS_ERR_COMBINING_MARK_STORM` |
| **Stage 3: UTS #39 Defense** | Per segment, enforce UTS #39 §5.2 `Highly Restrictive` script profile and §5.3 single-script decimal digits. On namespace registration or `owner_snapshot` write, compute tenant-scoped `skeleton()` and reject any collision with an existing distinct canonical namespace. | `NS_ERR_MIXED_SCRIPT_OR_DIGITS`, `NS_ERR_CONFUSABLE_SKELETON_COLLISION` |
| **Stage 4: Idempotence & Rejoin** | Re-run Stages 0–3 on rejoined path; require `canon(x) == x` within `<= 3` iterations and `isNFKC(full_ns) == true`. | `NS_ERR_NON_IDEMPOTENT` |

## 3. Phase 1 (`1.2.17`) Zero-Backflow Isolation & Phase 2 (`1.3.0`) Negotiation

- **Dual-Track Storage Key Isolation**: Phase 1 (`1.2.17`) namespaces derive isolated keys via `sha256("v1:" + nfc_ns)`; Phase 2 (`1.3.0`) namespaces derive isolated keys via `sha256("v2:" + canon_v2_ns)`. Cross-track key aliasing is structurally impossible.
- **Explicit Handshake Negotiation**: Sessions MUST negotiate `namespace_canon_profile` (`v1-nfc` or `v2-nfkc-precis`) and an immutable `unicode_version_pin` (e.g., `Unicode-16.0.0`). Unpinned or mismatched profiles fail closed.
- **No Downgrade & Monotonic `fence_epoch`**: Once a tenant/namespace upgrades to `v2`, any subsequent `v1` request targeting that namespace MUST be rejected with `NS_ERR_PROTOCOL_DOWNGRADE_FORBIDDEN`. Every `v1 -> v2` migration MUST commit atomically with a strictly increasing Owner D `fence_epoch` bound to `owner_snapshot`.

## 4. Standardized Conformance Test Vectors (`TV-NS-01..14`)

| Vector ID | Input Class / Pattern | Expected Outcome | Primary Stage / Code |
| --- | --- | --- | --- |
| `TV-NS-01` | Pure ASCII hierarchical (`org/team-1/mem`) | `ACCEPT` | Stages 0–4 |
| `TV-NS-02` | Valid single-script multilingual (CJK/Latin `Highly Restrictive`) | `ACCEPT` | Stage 3 |
| `TV-NS-03` | NFD decomposed + uppercase (`Café/Team` NFD) | `ACCEPT` (normalized lowercase NFKC) | Stage 2 |
| `TV-NS-04` | Half-width Katakana (`ｱｲｳ`) | `ACCEPT` (NFKC full-width, ratio `<= 3.0x`) | Stage 2 |
| `TV-NS-05` | Compatibility-derived `/` (fullwidth `U+FF0F`) | `REJECT` | Stage 2 `NS_ERR_COMPAT_DELIMITER_OR_SPACE_INJECTION` |
| `TV-NS-06` | Fraction / division slash (`U+2044`, `U+2215`, `U+29F8`) | `REJECT` | Stage 2 `NS_ERR_COMPAT_DELIMITER_OR_SPACE_INJECTION` |
| `TV-NS-07` | Trojan Source Bidi override/isolate (`U+202E`, `U+2066`) | `REJECT` | Stage 0 `NS_ERR_FORBIDDEN_CODEPOINT` |
| `TV-NS-08` | Zero-width joiner/non-joiner & BOM (`U+200B..200D`, `U+FEFF`) | `REJECT` | Stage 0 `NS_ERR_FORBIDDEN_CODEPOINT` |
| `TV-NS-09` | NFKC `11.0x` expansion bomb (`U+FDFA`) | `REJECT` | Stage 2 `NS_ERR_EXPANSION_OR_BOUND_EXCEEDED` |
| `TV-NS-10` | Non-ASCII whitespace (`U+00A0`, `U+3000`, `U+2009`) | `REJECT` | Stage 0 `NS_ERR_FORBIDDEN_CODEPOINT` |
| `TV-NS-11` | Cross-script homoglyph (`a` Latin vs `а` Cyrillic `U+0430`) | `REJECT` | Stage 3 `NS_ERR_CONFUSABLE_SKELETON_COLLISION` |
| `TV-NS-12` | Private Use (`Co`) or unassigned (`Cn`) code point | `REJECT` | Stage 0 `NS_ERR_FORBIDDEN_CODEPOINT` |
| `TV-NS-13` | Percent-encoded `%2F` or `> 4` consecutive combining marks | `REJECT` | Stage 0 / Stage 2 |
| `TV-NS-14` | Post-upgrade `v1` downgrade request or non-idempotent input (`> 3` runs) | `REJECT` | §3 `NS_ERR_PROTOCOL_DOWNGRADE_FORBIDDEN` / Stage 4 `NS_ERR_NON_IDEMPOTENT` |

## 5. Falsifiable Acceptance Gates (`GATE-BMCP-NS-01..06`)

- **`GATE-BMCP-NS-01` (Phase 1 Zero-Backflow Isolation)**: Verify `v1:` and `v2:` hashed keyspaces never collide and upgraded `v2` namespaces reject `v1` requests with `NS_ERR_PROTOCOL_DOWNGRADE_FORBIDDEN`.
- **`GATE-BMCP-NS-02` (100% Fail-Closed Dangerous Code Points)**: Verify `TV-NS-05..08`, `TV-NS-10`, `TV-NS-12`, and `%2F` are rejected deterministically before storage or cache lookup.
- **`GATE-BMCP-NS-03` (Expansion & Bound Limits)**: Verify inputs exceeding `3.0x` NFKC expansion (`TV-NS-09`), `64 B` segment, `256 B` total, `8` segments, or `4` consecutive combining marks are rejected.
- **`GATE-BMCP-NS-04` (UTS #39 Script & Skeleton Guard)**: Verify mixed-script/mixed-digit inputs fail `Highly Restrictive` and tenant-scoped `skeleton()` collisions (`TV-NS-11`) block registration and `owner_snapshot` writes.
- **`GATE-BMCP-NS-05` (Idempotence & Unicode Pinning)**: Verify `canon(x) == x` converges in `<= 3` iterations with `isNFKC == true` and explicit `unicode_version_pin` handshake binding.
- **`GATE-BMCP-NS-06` (`Unverified -> Verified` Promotion Gate)**: Promotion to `Verified` requires 14/14 passing conformance vectors (`TV-NS-01..14`), EN/zh-CN mirror parity, 24-invariant ceiling preserved, and independent Owner H/I/D/A sign-off.
