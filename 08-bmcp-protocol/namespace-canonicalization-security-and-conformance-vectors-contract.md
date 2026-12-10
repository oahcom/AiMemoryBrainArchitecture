---
document_metadata:
  domain: "protocol"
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
    canonical_scope: "BMCP 1.3.0 namespace canonicalization security pipeline and conformance vectors"
    canonical_scope_id: "protocol/bmcp-namespace-canonicalization-security"
    canonical_scope_keywords:
      - bmcp
      - namespace-canonicalization
      - precis
      - uts-39
      - conformance-vectors
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md"
---
# BMCP 1.3.0 Namespace Canonicalization Security and Conformance Vectors Contract (`PG3-03` / `BMCP-NS-CANON-v2`)

- **Document ID**: `PG3-03` (`BMCP-NS-CANON-v2`)
- **Status**: `CANDIDATE (Phase-2) / IMPLEMENTATION NOT VERIFIED / CONFORMANCE NOT RUN` (`IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE`)
- **Owners**: `Owner H` (BMCP Protocol), `Owner I` (Security Governance), `Owner D` (Canonical Memory / Forget Fence), `Owner A` (System Architecture)
- **Companion Baseline**: Unidirectional security and conformance supplement to `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` (1.3.0 CANDIDATE Phase-2; Phase 1 DECIDED baseline = BMCP 1.2.17).
- **Invariant Freeze**: `I-01..I-24` frozen; adding `I-25` is **MUST NOT** / strictly prohibited.

## 1. Scope, Audit Gaps, and Authoritative Standards

`08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` (1.3.0 CANDIDATE Phase-2) currently carries `verification_status: Unverified` and only specifies `NFC -> NFKC`, post-normalization trim, and compatibility-derived `/` rejection. It lacks Fail-Closed boundaries for Unicode confusables (UTS #39), bidirectional controls (Bidi / Trojan Source), zero-width characters / BOM, NFKC byte expansion (e.g., `U+FDFA` expands 3 B to 33 B, **11.0x** UTF-8 expansion), non-ASCII whitespace, `%2F` percent-encoding, Phase 1 (`1.2.17`) zero-backflow isolation, and conformance test vectors.

Authoritative external standards:
- **UAX #15** (Unicode Normalization Forms): NFC max expansion 3x; NFKC has no 3x bound (`U+FDFA` 3 B -> 33 B = 11.0x with 3 spaces); §12.1 NPSS rejects `Cn`; §13 Stream-Safe caps consecutive non-starter combining marks <= 30.
- **UTS #39** (Unicode Security Mechanisms): §4 `skeleton(X)` confusable detection, §5.2 `Highly Restrictive` script restriction, §5.3 mixed-number detection.
- **RFC 8264 & RFC 5893**: PRECIS Framework (§3 client Preparation vs server Enforcement, §6.3 layered segment model, §7 mandatory 6-step ordering with max 3 re-runs) and Bidi Rule.
- **RFC 3986 & CVE-2021-42574**: Forbid percent-decoding after delimiter splitting; Trojan Source CVSS 8.3 HIGH mitigation.

## 2. Five-Stage Fail-Closed Canonicalization Pipeline (`BMCP-NS-CANON-v2`)

Every `v2` namespace input **MUST** pass all five Fail-Closed stages in strict order:

1. **Stage 0 (Raw UTF-8 Pre-Check)**:
   - Raw UTF-8 input **MUST** be `<= 256` bytes.
   - Any `%` percent-encoding **MUST** be rejected (`NS_ERR_PERCENT_ENCODING_FORBIDDEN`).
   - Pre-NFKC rejection **MUST** block Bidi controls (`U+202A..202E`, `U+2066..2069`, `U+200E`, `U+200F`, `U+061C`), zero-width / BOM (`U+200B..200D`, `U+FEFF`), `Cc` / `Co` / `Cs` / `Cn`, and non-ASCII `Zs` whitespace.
2. **Stage 1 (Logical Segment Split)**:
   - Input **MUST** be split strictly on literal `U+002F` (`/`) with maximum depth `8` segments.
3. **Stage 2 (Segment-Level RFC 8264 §7 Ordering & Expansion Rate-Limiting)**:
   - Each segment **MUST** execute `toLowerCase()` -> `NFKC` -> RFC 5893 Bidi validation.
   - If post-NFKC output contains `U+002F`, `U+2044`, `U+2215`, `U+29F8`, or any whitespace, the pipeline **MUST** reject (`NS_ERR_COMPAT_DELIMITER_OR_SPACE_INJECTION`).
   - Single segment **MUST** be `<= 64` bytes, full path `<= 256` bytes, NFKC byte expansion ratio `<= 3.0x`, and consecutive combining marks `<= 4` (stricter than UAX #15 `<= 30`).
4. **Stage 3 (UTS #39 Confusable & Script Defenses)**:
   - Each segment **MUST** satisfy UTS #39 `Highly Restrictive` and **MUST NOT** mix decimal digit scripts.
   - Registration and `owner_snapshot` writes **MUST** check intra-tenant `skeleton()` collisions (`NS_ERR_CONFUSABLE_SKELETON_COLLISION`).
5. **Stage 4 (Idempotent Convergence & Reassembly)**:
   - The pipeline **MUST** verify `canon(x) == x` within at most 3 re-runs (otherwise reject with `NS_ERR_NON_IDEMPOTENT`) and **MUST** verify `isNFKC(full_ns) == true`.

## 3. Phase 1 (`1.2.17`) Zero-Backflow Isolation and Phase 2 (`1.3.0`) Negotiation

- Dual-track storage key isolation: `v1` (BMCP 1.2.17) **MUST** key with `sha256("v1:" + nfc_ns)` and `v2` (BMCP 1.3.0) **MUST** key with `sha256("v2:" + canon_v2_ns)`, guaranteeing zero backflow into Phase 1.
- Capability handshake **MUST** explicitly negotiate `namespace_canon_profile` and `unicode_version_pin`.
- Once a namespace is upgraded to `v2`, any `v1` downgrade request **MUST** be rejected (`NS_ERR_PROTOCOL_DOWNGRADE_FORBIDDEN`).
- Any `v1 -> v2` migration **MUST** pair with a strictly monotonic `fence_epoch` increment governed by Owner D.

## 4. Fourteen Standardized Conformance Test Vectors (`TV-NS-01..14`)

| Vector ID | Input Class / Sample | Expected Outcome | Normative Error / Property |
| --- | --- | --- | --- |
| `TV-NS-01` | Pure ASCII (`"org/team-a/mem1"`) | `ACCEPT` | `org/team-a/mem1` |
| `TV-NS-02` | Valid multilingual (`"org/日本語/ns1"`) | `ACCEPT` | Single-script `Highly Restrictive` pass |
| `TV-NS-03` | NFD + uppercase (`"Org/Cafe\u0301"`) | `ACCEPT` | Normalized to `"org/café"` |
| `TV-NS-04` | Halfwidth Katakana (`"org/ｶﾀｶﾅ"`) | `ACCEPT` | NFKC to `"org/カタカナ"` |
| `TV-NS-05` | Compat-derived `/` (`"org/a\uFF0Fb"`) | `REJECT` | `NS_ERR_COMPAT_DELIMITER_OR_SPACE_INJECTION` |
| `TV-NS-06` | Fraction slash (`"org/a\u2044b"`) | `REJECT` | `NS_ERR_COMPAT_DELIMITER_OR_SPACE_INJECTION` |
| `TV-NS-07` | Trojan Source Bidi (`"org/a\u202Eb"`) | `REJECT` | Stage 0 Bidi control rejection |
| `TV-NS-08` | ZWJ / ZWNJ / BOM (`"org/a\u200Db"`, `"\uFEFF"`) | `REJECT` | Stage 0 zero-width / BOM rejection |
| `TV-NS-09` | 11.0x `U+FDFA` expansion (`"org/\uFDFA"`) | `REJECT` | Expansion `> 3.0x` + compat space rejection |
| `TV-NS-10` | Non-ASCII whitespace (`"org/a\u3000b"`) | `REJECT` | Stage 0 non-ASCII `Zs` rejection |
| `TV-NS-11` | Cross-script confusable (Cyrillic `а` vs Latin `a`) | `REJECT` | `NS_ERR_CONFUSABLE_SKELETON_COLLISION` |
| `TV-NS-12` | PUA / `Cn` unassigned (`"org/\uE000"`) | `REJECT` | Stage 0 `Co` / `Cn` rejection |
| `TV-NS-13` | Percent-encoding + combining storm (`"%2F"`, 5 marks) | `REJECT` | `NS_ERR_PERCENT_ENCODING_FORBIDDEN` / combining `> 4` |
| `TV-NS-14` | Cross-track `v2 -> v1` downgrade / non-idempotent | `REJECT` | `NS_ERR_PROTOCOL_DOWNGRADE_FORBIDDEN` / `NS_ERR_NON_IDEMPOTENT` |

## 5. Falsifiable Acceptance Gates (`GATE-BMCP-NS-01..06`)

- `GATE-BMCP-NS-01`: Phase 1 (`1.2.17`) zero-backflow dual-track isolation (`v1:` vs `v2:` prefix) verified.
- `GATE-BMCP-NS-02`: 100% Fail-Closed rejection of Bidi, zero-width/BOM, percent-encoding, and compat-derived `/`.
- `GATE-BMCP-NS-03`: Rejection of expansion `> 3.0x`, segment `> 64` B, full path `> 256` B, and combining mark storms (`> 4`).
- `GATE-BMCP-NS-04`: UTS #39 `Highly Restrictive` enforcement and intra-tenant `skeleton()` collision blocking.
- `GATE-BMCP-NS-05`: Idempotent convergence (`<= 3` re-runs) and pinned `unicode_version_pin` verification.
- `GATE-BMCP-NS-06`: `Unverified -> Verified` promotion evidence gate (all 14 vectors green + bilingual mirrors synced, zero `crates/**`, zero `I-25`).
