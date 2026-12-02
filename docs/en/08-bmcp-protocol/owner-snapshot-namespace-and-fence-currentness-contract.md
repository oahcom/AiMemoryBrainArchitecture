---
document_metadata:
  authority:
    canonical_conflict_status: "None"
    canonical_status: "Non-Canonical"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md"
  domain: "protocol"
  lifecycle:
    approval:
      approval_applicability: "Applicable-To-Current-Version"
      approval_scope:
        type: "Full-document"
      approved_version:
        scheme: "content-hash"
        value: "cd199f9a99c974b85bca54a73a921c589f1ec03dbcc7412043dd6ced4fb2f79e"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      decision_status: "Approved"
      evidence_reference:
        - "Issue #25 comments 7008208052 (NS-PR-01..05), 7008249894 (FC-01..04), 7009205234 (four decisions)"
        - "Owner Architecture Ruling 2026-12-01 decision 2: Phase 1 DECIDED protocol baseline is BMCP 1.2.17 (#2062, #1999)"
        - "Owner H design-stage approval 2026-12-02 (Phase 1 BMCP 1.2.17 DECIDED; 1.3.0 remains CANDIDATE Phase-2; implementation unverified)"
      revocation: null
    archival:
      archival_reason: null
      archival_reference: null
      archived_date: null
    evidence_verification:
      last_verification_note: "Body bytes below are preserved; only the section 1 version and status lines are updated for the Owner ruling. No implementation, conformance-vector or CI evidence is asserted."
      last_verified_date: null
      verification_status: "Unverified"
    modification_status: "Modified"
    supersession:
      effective_date: null
      supersedes: []
      supersession_reason: null
    usage_status: "Active"
  role: "design-specification"
  steward: "user-authorized operator (delegated by account owner)"
---

## English

**1. Document identity and status**

- Document name: Owner Snapshot Namespace and Fence Currentness Contract
- Version: BMCP 1.2.17 (**DECIDED; sole Phase 1 protocol baseline**, `#2062`, `#1999`). The 1.3.0 revision carried by this document, including the NFKC normalization pipeline, paragraph-level trim ordering, percent-equivalence scope, and rejection of compatibility-derived slashes, is classified as **CANDIDATE (Phase-2)** evolution and MUST NOT block Phase 1 baseline freeze or integration.
- Status: Phase 1 protocol baseline is **DECIDED**. The 1.3.0 enhancements remain **CANDIDATE (Phase-2)**. Implementation and consistency remain **unverified**; **no consistency run has been executed**.
- Revision 1.3.0 incorporates review round 3 findings: normalization moved from NFC to NFKC so that compatibility-equivalent inputs cannot diverge (a fullwidth `Ａ` previously produced a different canonical form than ASCII `A`); per-segment trimming moved to after decoding and normalization so that whitespace arriving through percent-encoding (`%20`) or compatibility decomposition (U+3000) obeys the same rule as literal whitespace, closing a second divergence path; the percent-encoding equivalence promise in step 5 is scoped to segments that pass step 2; and, because NFKC itself maps U+FF0F FULLWIDTH SOLIDUS to ASCII `/`, a segment whose normalized form contains a literal `/` is now an explicit rejection case.
- Revision 1.2.0 incorporates review round 2 findings: the canonicalization pipeline is reordered so that percent-decoding precedes case folding and NFC, eliminating a non-uniqueness defect where an encoded segment (`%41UTH-A`) and its literal equivalent (`AUTH-A`) produced different canonical forms; the parsed segments from step 1 are declared the single authoritative parse; UTF-8 validity of decoded bytes and rule-out of encoded-delimiter injection are made explicit; and the section 5 English list is renumbered so that items run 1-11 without a duplicate.
- Revision 1.2.0 also hardens the same defect class found in round 2: case folding is now specified as the Unicode canonical caseless matching sequence (NFC, then Default Case Folding, then NFC) so that inputs differing only in normalization form cannot diverge, and canonicalization is required to be idempotent with NFC as the sole accepted normal form.
- Revision 1.1.0 incorporates review round 1 findings: ledger lifecycle state classification unified with the section 8 decision table; Authority-level authorization revocation restored; the prohibition on automatic rollback of executed fade/forget restored; percent-encoding character set, high-water leading-zero policy, Fence replacement classification, and state-version concurrency boundary made normative.
- This document records D-side normative decisions and constraints; it does not constitute evidence of completed implementation.
- This document is not a human Owner signature, is not a contract freeze, and must not be used as evidence of production readiness.
- The normative decisions in this document must not be interpreted as evidence that existing schemas, validators, or runtimes already implement the corresponding behavior.

**2. Scope and out-of-scope**

In scope:

1. Identity, binding, canonicalization, and currentness of the ProducerWork Registration Ledger namespace.
2. Composition, validation, dual high-water comparison, version control, and revocation of ForgetFence Currentness Proofs.

Out of scope:

1. Cryptographic signature algorithms and their specific implementations.
2. Key registry schemas, key storage, and key distribution implementations.
3. Storage physical mappings, physical storage layouts, and underlying data migration.
4. H-side and I-side implementation details not defined by this contract.

**3. Namespace definition (NS-PR-01..05)**

**NS-PR-01: Nominal definition**

1. The ProducerWork Registration Ledger Namespace is an independent logical namespace governed by D, identifying the registration domain to which producer work registration records belong.
2. This namespace is independent of ForgetFence high-water marks and generic admission watermarks.
3. This namespace is not an alias, derived value, or replacement for `admission_high_water`.
4. This namespace is not a ForgetFence high-water mark, producer name, or individual work-record ID.
5. Namespace identity MUST NOT be derived from generic watermark fields.

**NS-PR-02: Identifier composition**

The namespace identifier MUST use the following four-segment structure:

`<authority_id>/<producer_class>/<ledger_id>/<contract_version>`

The four segments represent:

- `authority_id`: Canonical Memory Authority identity.
- `producer_class`: Producer classification.
- `ledger_id`: ProducerWork Registration Ledger identity.
- `contract_version`: Contract version.

All four segments are mandatory. Empty segments are prohibited.

**NS-PR-03: Binding relationships**

1. A namespace MUST bind to exactly one Canonical Memory Authority.
2. A namespace MUST include a Producer class identity.
3. A namespace MUST bind to an explicit Ledger identity.
4. Contract version participates in namespace identity; different versions produce different namespace identifiers.
5. When Authority, Producer class, Ledger identity, or contract version changes, the canonical identifier MUST be recalculated.
6. Ledger identity, Authority identity, and Producer class MUST NOT substitute for one another.

**NS-PR-04: Currentness**

A namespace MUST be considered `STALE` under any of the following conditions:

1. Its original Authority binding undergoes an incompatible change.
2. Its Producer class definition undergoes an incompatible change.
3. Its Ledger identity is migrated, replaced, or rebuilt and the continuity of the original identity has been confirmed as no longer current. Where continuity cannot be confirmed, the namespace MUST be classified as `UNKNOWN` rather than `STALE`.
4. Its original contract version is superseded by an incompatible version.
5. Its canonical representation no longer conforms to the current specification.

`STALE` means that an identity may have been historically valid but is no longer current. `INVALID` means that the input itself violates identity or format constraints. These states MUST NOT be automatically converted into one another.

Ledger lifecycle state MUST NOT be mapped to `STALE`. The following mappings are normative and MUST be applied exactly as recorded in section 8:

1. A namespace pointing to a revoked Ledger MUST be classified as `INVALID`.
2. A namespace pointing to a Ledger whose confirmed retirement is established MUST be classified as `INVALID`.
3. A namespace pointing to a Ledger that has been migrated but whose continuity cannot be confirmed MUST be classified as `UNKNOWN`.

Where a Ledger lifecycle condition and a namespace-identity staleness condition both appear to apply, the Ledger lifecycle mapping above takes precedence for determination purposes. A namespace MUST NOT be reported as `STALE` on Ledger lifecycle grounds alone.

**NS-PR-05: Prohibition on interchangeability**

1. The ProducerWork Registration Ledger Namespace MUST NOT substitute for the ForgetFence namespace.
2. The ProducerWork Registration Ledger Namespace MUST NOT substitute for the I-side `inventory_epoch_ref`.
3. The composite-path field `producer_domain_inventory_epoch_ref` MUST NOT be treated as equivalent to `inventory_epoch_ref` without an explicit contractual mapping.
4. The ProducerWork Registration Ledger Namespace MUST NOT substitute for the canonical commit cursor.
5. The ProducerWork Registration Ledger Namespace MUST NOT substitute for generic `admission_high_water`.

**4. Canonicalization algorithm**

All namespace identifiers MUST be canonicalized in the following six steps, in exactly this order. Decoding MUST precede normalization and case folding; applying either to a still-encoded segment is prohibited.

1. **Trim and split (single authoritative parse):** Remove leading and trailing Unicode White_Space from the entire input. Split the result on ASCII `/`, which is the only permitted segment delimiter; exactly four segments are required, and empty segments and repeated delimiters are prohibited. Individual segments are NOT trimmed at this step: per-segment trimming is performed in step 3, after decoding and normalization, so that whitespace arriving via percent-encoding or via compatibility decomposition is subject to exactly the same rule as literal whitespace. The four segments produced here are the single authoritative parse for steps 2 through 6; no later step may re-parse the input.
2. **Decode, exactly once:** Percent-decode each of the four segments one time only. A `%` that does not begin a valid `%HH` triplet MUST be rejected, not passed through. The decoded bytes MUST form valid UTF-8; otherwise the input MUST be rejected. Double decoding is prohibited. Because splitting has already occurred, a segment may decode into a literal `/`: that is encoded-delimiter injection and MUST be rejected rather than accepted as ordinary content.
3. **Normalize, case fold, and trim:** For each of the first three segments, apply NFKC, then Unicode Default Case Folding, then NFKC again, then remove leading and trailing Unicode White_Space. A segment that is empty after this step MUST be rejected. Applying case folding without the preceding normalization is prohibited. NFKC is required rather than NFC so that compatibility-equivalent inputs cannot diverge; the fullwidth `Ａ` and ASCII `A` case below is a required conformance vector. Because NFKC maps compatibility characters onto their ASCII counterparts, a segment MUST be checked again after normalization: a segment whose normalized form contains a literal `/` MUST be rejected, since NFKC maps U+FF0F FULLWIDTH SOLIDUS to ASCII `/` and would otherwise inject a segment boundary that step 2 never saw. The fullwidth-solidus case below is a required rejection vector. The fourth, version segment MUST be trimmed of leading and trailing Unicode White_Space and normalized with NFKC, but MUST NOT undergo case folding.
4. **Idempotence and normal form:** Canonicalization MUST be idempotent — applying it to an already canonical identifier MUST reproduce that identifier byte for byte. NFKC is the only accepted normal form; segments supplied in NFC, NFD, or NFKD form MUST NOT be treated as canonical, and MUST NOT be accepted without passing through step 3.
5. **Re-encode:** Emit each segment as its UTF-8 bytes, with bytes in the RFC 3986 unreserved set (`ALPHA / DIGIT / "-" / "." / "_" / "~"`) written literally and every other byte written as uppercase `%HH`. Lowercase `%hh` in the input MUST be normalized to uppercase. For segments that pass step 2, literal input and percent-encoded input that decode to the same text MUST produce an identical canonical representation; this equivalence MUST NOT be read as permitting an encoded `/`, which step 2 rejects. The `%41UTH-A` / `AUTH-A` and `%20` vectors below are required conformance vectors.
6. **Version segment handling:** The fourth segment MUST conform to `vMAJOR.MINOR.PATCH`. All three components MUST be non-negative decimal integers without leading zeros, except for the value zero itself.

Canonicalization MUST produce a unique and reproducible canonical representation.

Equivalent input examples:

| Input | Canonical |
|---|---|
| `AUTH-A/Class-X/Ledger-1/v1.2.0` | `auth-a/class-x/ledger-1/v1.2.0` |
| ` AUTH-A / CLASS-X / LEDGER-1 / v1.2.0 ` | `auth-a/class-x/ledger-1/v1.2.0` |
| `auth-a/class-x/ledger-1/v1.2.0` | `auth-a/class-x/ledger-1/v1.2.0` |
| `%41UTH-A/Class-X/Ledger-1/v1.2.0` | `auth-a/class-x/ledger-1/v1.2.0` |
| `auth-a/class-x/ledger%2D1/v1.2.0` | `auth-a/class-x/ledger-1/v1.2.0` |
| `auth-a/class-x/ledger%2d1/v1.2.0` | `auth-a/class-x/ledger-1/v1.2.0` |
| `ＡUTH-A/Class-X/Ledger-1/v1.2.0` (U+FF21 FULLWIDTH LATIN CAPITAL LETTER A) | `auth-a/class-x/ledger-1/v1.2.0` |
| `auth-a/class-x/%20ledger-1/v1.2.0` | `auth-a/class-x/ledger-1/v1.2.0` |
| `auth-a/class-x/%E3%80%80ledger-1/v1.2.0` (U+3000 IDEOGRAPHIC SPACE) | `auth-a/class-x/ledger-1/v1.2.0` |

Inputs that MUST be considered non-equivalent:

1. `auth-a/class-x/ledger-1/v1.2.0` and `auth-a/class-x/ledger-1/v1.3.0`: different contract versions.
2. `auth-a/class-x/ledger-1/v1.2.0` and `auth-a/class-x/ledger-2/v1.2.0`: different Ledger identities.

Inputs that MUST be rejected as `INVALID`:

1. Any segment count other than four, empty segments, and repeated delimiters.
2. Any segment that is empty after step 3, including one that becomes empty only after trimming decoded or compatibility-derived whitespace.
3. Any version segment not conforming to `vMAJOR.MINOR.PATCH`.
4. Any `%` not forming a valid `%HH` triplet.
5. Any segment whose decoded bytes are not valid UTF-8.
6. Any segment that decodes to content containing a literal `/` (encoded-delimiter injection), for example `auth-a/class-x/led%2Fa/v1.2.0`.
7. Any segment whose normalized form contains a literal `/` produced by compatibility normalization, for example `auth-a/class-x/led／ger-1/v1.2.0` (U+FF0F FULLWIDTH SOLIDUS).

Rejected inputs MUST NOT be converted into valid identities through permissive parsing.

**5. Dual high-water comparison**

Definitions:

- `captured`: The Producer Registration High Water actually captured by `CaptureProducerRegistrationHighWater`.
- `installed`: The ForgetFence High Water actually installed successfully by `InstallForgetFence`.

Both values MUST be obtained independently and MUST NOT be fabricated or derived from one another.

| Comparison | Determination | Handling |
|---|---|---|
| installed = captured | VALID | Accept |
| installed > captured | VALID | Accept |
| installed < captured | INVALID | Reject |

Additional requirements:

1. Both high-water values MUST use non-negative decimal integer representations.
2. Non-decimal representations, negative numbers, and non-integer representations MUST be classified as `INVALID`.
3. Each value MUST correspond to the actual result of its respective authoritative operation.
4. Deriving `captured` or `installed` from `admission_high_water` is prohibited.
5. Deriving `captured` or `installed` from `owner_high_water` is prohibited.
6. Leading zeros MUST be accepted and MUST NOT change the value. Comparison MUST be performed on the numeric value, never on the string form.
7. A representation consisting solely of zeros MUST be treated as the value zero, and the canonical rendering of zero is `0`.
8. The canonical decimal rendering of a high-water value MUST NOT contain leading zeros. Re-emitting a received value in canonical form MUST preserve its numeric value exactly.
9. A leading `+` or `-` sign, surrounding whitespace, thousands separators, exponent notation, and fractional parts MUST be classified as `INVALID`. They MUST NOT be normalized into a valid value.
10. Implementations MUST support values at least up to 2^63 - 1. A value exceeding the implementation's supported range MUST be classified as `INVALID`; silent truncation, wraparound, and floating-point coercion are prohibited.
11. The existence of a field or the ability to parse a number MUST NOT establish that a Fence was installed or remains current.

**6. Currentness determination**

ForgetFence Currentness Proofs MUST NOT use explicit TTLs and MUST NOT have a time-based validity limit.

Currentness MUST use event-driven invalidation and authoritative state-version comparison.

1. Whenever a ForgetFence state change affects validity, D MUST advance the corresponding monotonically increasing state version.
2. A Currentness Proof MUST carry the Fence state version at issuance.
3. H MUST obtain the current authoritative state version from D.
4. The proof remains valid only when its version matches the current version and the Fence has not been revoked or replaced.
5. A mismatch between the proof version and current version MUST result in `STALE`.
6. An explicitly revoked Fence MUST result in `INVALID`.
7. A Fence that has been replaced by a newer Fence, without an explicit revocation of the superseded Fence, MUST result in `STALE`, not `INVALID`.
8. Inability to obtain the authoritative current state version MUST result in `UNKNOWN`.
9. Local clocks, cache timestamps, and proof-file timestamps MUST NOT substitute for the authoritative state version.
10. **Concurrency boundary.** The revocation/replacement check and the state-version comparison MUST be evaluated against a single authoritative state version read. Splitting them across two reads is prohibited.
11. A proof MUST be re-evaluated against the authoritative state version at every use. Caching a `VALID` determination across distinct operations is prohibited.
12. When the state version advances between proof issuance and verification, the verification result MUST reflect the version actually read. The verifier MUST NOT retry until a matching version is observed in order to obtain `VALID`.

Boundary of the above: items 10-12 are behavioral obligations on the verifier. Storage-layer field names and transaction mechanisms (section 9, item 4) and the retry/cache/recovery protocol for a failed state-version retrieval (section 9, item 8) remain NOT_DECIDED as mechanisms. That an implementation mechanism is undecided MUST NOT be read as permission to violate items 10-12; conformance is judged on the observable property, not on a prescribed mechanism.

State definitions:

- `VALID`: The proof is complete, correctly bound, version-matched, successfully installed, and not revoked.
- `STALE`: The proof may previously have been valid, but its state version or currentness conditions are no longer valid.
- `INVALID`: The proof has an invalid format, missing mandatory fields, an explicit binding conflict, an invalid high-water value, or an explicit revocation.
- `UNKNOWN`: Necessary authoritative state or authorization information cannot be obtained, so validity cannot yet be determined.

Prohibitions:

1. `UNKNOWN` MUST NOT be treated as `VALID`.
2. `STALE` MUST NOT serve as valid authorization for current operations.
3. `INVALID` MUST NOT be converted to `VALID` through permissive parsing or field substitution.
4. The mere existence of a proof file MUST NOT establish currentness.
5. Loss of currentness, proof invalidation, or a downgrade to `STALE`, `INVALID`, or `UNKNOWN` MUST NOT cause any already executed fade or forget operation to be automatically rolled back, reversed, or re-executed. Already executed fade/forget effects persist independently of proof state.
6. Recovery, compensation, and replay for already executed fade/forget operations are not defined by this contract and remain NOT_DECIDED per section 9. Their absence of definition MUST NOT be read as authorizing automatic reversal.

**7. Issuer identity and keys**

Issuer identity MUST separate Authority identity from Key identity:

- `issuer_authority_id`: Mandatory; identifies the D-authorized issuing Authority.
- `issuer_key_id`: Mandatory; identifies the actual signing Key.

Normative requirements:

1. The issuing principal belongs to an Authority.
2. The actual signing key is identified by an independent Key identity.
3. Ledger identity MUST NOT substitute for issuer identity.
4. One Authority MAY manage multiple Keys and MAY rotate keys.
5. Activation of a new Key MUST NOT automatically revoke proofs previously issued by an old Key.
6. Following normal rotation, historical proofs legitimately issued by the old Key remain valid while the Fence state version remains current and the old Key has not been retroactively revoked.
7. Normal retirement of an old Key MUST NOT automatically invalidate historical proofs.
8. If an old Key is revoked due to compromise or authorization violations, proofs within the revocation scope MUST be classified as `INVALID`.
9. If the authorization of the issuing Authority itself is revoked, every proof that depends on that authorization MUST be classified as `INVALID`. This holds independently of the Key's own status: a Key that is itself uncompromised, unexpired, and never individually revoked MUST NOT preserve proof validity once the underlying Authority authorization is revoked.
10. Authority-level revocation MUST NOT be inferred from Key-level revocation, and Key-level revocation MUST NOT be inferred from Authority-level revocation. The two revocation scopes MUST be tracked and evaluated separately.
11. H MUST verify the authorization relationship between the Key and Authority and the Key's validity at issuance.
12. The existence of an `issuer_key_id` alone MUST NOT be sufficient for acceptance.

Specific signature algorithms, key registry schemas, key revocation timestamps, and historical revocation proof formats are not defined by this contract.

**8. Decision table**

| Input state | Determination | Handling |
|---|---|---|
| Namespace identifier missing | INVALID | Reject |
| Namespace identifier is an empty string | INVALID | Reject |
| Different casing but identical after canonicalization | VALID | Compare after canonicalization |
| Contains an invalidly decodable escape | INVALID | Reject |
| Contract version does not match the required version | STALE | Reject as current identity |
| Authority explicitly bound incorrectly | INVALID | Reject |
| Ledger revoked | INVALID | Reject |
| Ledger confirmed retired | INVALID | Reject |
| Ledger migrated but continuity cannot be confirmed | UNKNOWN | Suspend acceptance |
| Fence state version matches current version | VALID | Continue validating other constraints |
| Fence state version differs from current version | STALE | Obtain a new proof |
| Fence explicitly revoked | INVALID | Reject |
| Fence replaced by a newer Fence without explicit revocation | STALE | Obtain a new proof |
| Authoritative state version unavailable | UNKNOWN | MUST NOT pass |
| installed = captured | VALID | Accept |
| installed > captured | VALID | Accept |
| installed < captured | INVALID | Reject |
| High-water value contains non-decimal characters | INVALID | Reject |
| High-water value contains leading zeros | VALID | Compare numerically after canonicalization |
| High-water value exceeds the supported range | INVALID | Reject |
| Mandatory issuer identity field missing | INVALID | Reject |
| Issuer Key authorization cannot be confirmed | UNKNOWN | MUST NOT pass |
| Issuing Authority authorization revoked | INVALID | Reject at scope level |
| Old Key normally retired through rotation and proof remains current | VALID | Continue accepting |
| Old Key explicitly retroactively revoked | INVALID | Reject |

**9. NOT_DECIDED items**

The following matters are not defined by this version:

1. Specific cryptographic signature algorithms, signature envelopes, and verification implementations.
2. Physical and logical schemas of the key registry.
3. Key revocation timestamps, revocation propagation protocols, and the specific representation of historical proof retroactive revocation scopes.
4. Field names, transaction mechanisms, and persistence mechanisms for Fence state versions in the storage layer.
5. The specific serialization schema and field encoding of Currentness Proofs.
6. The Unicode data version used for Unicode normalization and Case Folding.
7. Namespace migration, historical identity inheritance, and cross-version migration protocols.
8. Retry, caching, and recovery protocols when state-version retrieval fails.
9. Audit retention, replay, and compensation mechanisms for already executed fade/forget operations.
10. The authoritative state-query interface and transport protocol between D and H.

The percent-encoding character set (section 4), the high-water leading-zero policy (section 5), the Fence replacement classification boundary (section 6), and the Authority-level revocation scope (section 7) are DECIDED by this version and MUST NOT be listed as undecided or deferred to implementer discretion.

Undecided items MUST NOT be treated by implementers as having already received D contractual authorization.

**10. Conformance status**

| Check | Status |
|---|---|
| IMPLEMENTATION | NOT_IMPLEMENTED |
| CONFORMANCE VECTORS | SPECIFIED_NOT_RUN |
| EXACT-HEAD CI | NOT_RUN |

This version records normative decisions only. It does not demonstrate code implementation, composite-runtime validation, CI verification, or production-environment consistency.

Before claiming conformance to this contract, an implementation party MUST complete the corresponding implementation, exact-version verification, and full execution of conformance vectors, and provide verifiable evidence.

---