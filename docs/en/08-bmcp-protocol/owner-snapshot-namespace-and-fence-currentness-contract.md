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
      approval_applicability: "Not-Applicable-To-Current-Version"
      approval_scope:
        type: "Full-document"
      approved_version: null
      approver: null
      decision_date: null
      decision_status: "Draft"
      evidence_reference: []
      revocation: null
    archival:
      archival_reason: null
      archival_reference: null
      archived_date: null
    evidence_verification:
      last_verification_note: "Body bytes below are preserved; only the section 1 version and status lines are updated for the Owner ruling. No implementation, conformance-vector or CI evidence is asserted."
      last_verified_date: null
      verification_status: "Unverified"
    modification_status: "Pending-Reapproval"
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
- The additional requirements explicitly marked **NEW DESIGN PROPOSAL — NOT A BMCP 1.2.17 APPROVED FACT** are newly proposed normative design constraints for the scope stated in those clauses. They do not amend the historical approval record, do not establish that BMCP 1.2.17 already contains these requirements, and do not establish implementation or deployment.

**2. Scope and out-of-scope**

In scope:

1. Identity, binding, canonicalization, and currentness of the ProducerWork Registration Ledger namespace.
2. Composition, validation, dual high-water comparison, version control, and revocation of ForgetFence Currentness Proofs.
3. The additional Owner Snapshot capture and namespace-separation constraints explicitly identified as new design proposals in sections 2.1, 3.1, and 6.1.

Out of scope:

1. Cryptographic signature algorithms and their specific implementations.
2. Key registry schemas, key storage, and key distribution implementations.
3. Storage physical mappings, physical storage layouts, and underlying data migration.
4. H-side and I-side implementation details not defined by this contract.
5. A claim that the new Owner Snapshot capture proposal is already implemented, tested, or part of the BMCP 1.2.17 approved baseline.

**2.1. Owner Snapshot capture boundary — NEW DESIGN PROPOSAL, NOT A BMCP 1.2.17 APPROVED FACT**

This subsection is a new proposed normative constraint. It defines the required observable atomicity of an Owner Snapshot capture and publication. It does not assert that the existing BMCP 1.2.17 baseline already specifies or implements this capture protocol.

For one Owner Snapshot generation, the following operations MUST belong to one logical atomic capture-and-publication window:

1. **Participant enumeration:** obtain the complete participant set from one authoritative source revision or one equivalent consistent read boundary.
2. **Manifest assembly:** assemble the complete manifest exclusively from the participant set and authoritative values observed within that same capture boundary.
3. **Digest calculation:** calculate the digest over the exact assembled manifest bytes or the contractually defined canonical manifest representation. The digest MUST NOT describe a different participant set or a different manifest revision.
4. **Signature generation and binding:** generate or validate the signature over the exact digest and snapshot identity that will be published. The signature MUST NOT be detached from, or rebound to, a subsequently changed manifest.
5. **Installed high-water advancement:** perform the required conditional advancement of the installed Owner Snapshot high-water and persist the immutable snapshot publication record as part of the same atomic commit.

The five operations above are one logical atomic window. No intermediate participant set, manifest, digest, signature, or high-water value may be exposed as an installed, usable Owner Snapshot.

**Linearization point:** the linearization point is the successful durable atomic commit that publishes the complete immutable snapshot record and its associated installed high-water advancement together. The successful commit, not the beginning of enumeration, completion of hashing, signature generation, or an in-memory assignment, is the instant at which that Owner Snapshot generation becomes current and usable.

The implementation MUST provide an atomicity mechanism with the following observable properties:

- The participant enumeration is tied to an authoritative source revision, read timestamp, transaction snapshot, or equivalent consistent capture token.
- Manifest assembly and digest calculation use only the values belonging to that capture boundary.
- The signature is bound to the exact manifest digest and snapshot identity that the commit will publish.
- The installed high-water advancement is conditional on the captured source revision and expected prior installed high-water still being current at commit.
- The immutable manifest, digest, signature, capture identity, and resulting installed high-water become visible together at the linearization point.
- A reader MUST NOT observe or accept a partially committed combination of these fields.

A cryptographic operation MAY be computed optimistically before the physical commit only if it remains inside the same logical capture window: the implementation MUST retain the original capture boundary, MUST verify that the source revision and expected installed high-water are still unchanged at commit, and MUST discard the candidate signature and restart the complete capture if that verification fails. Such optimistic computation does not move the linearization point and MUST NOT make the candidate snapshot externally usable before commit.

**Changes during and outside the window:**

1. If a participant is added, removed, replaced, or otherwise changes in a way that affects the captured manifest before the linearization point, the capture MUST fail its source-revision validation or equivalent concurrency check. The implementation MUST abort and retry the entire capture; it MUST NOT patch only one stage of the candidate snapshot.
2. If any authoritative manifest input changes between enumeration and commit, the candidate MUST NOT be published. Reusing the old participant list with new manifest values, or a new participant list with old manifest values, is prohibited.
3. If the installed high-water changes concurrently, the conditional advancement MUST fail. The implementation MUST NOT overwrite the newer value or publish a snapshot based on a stale expected value.
4. A change committed after the linearization point belongs to a subsequent capture generation. It MUST NOT mutate the already published immutable snapshot. The current snapshot remains the exact committed generation until a subsequent complete capture is successfully published.
5. If the implementation cannot establish whether a change occurred before or after the linearization point, it MUST reject the candidate as non-current and MUST NOT expose it as usable.

A "half-new, half-old" snapshot is never a valid intermediate or fallback state. No consumer may accept a snapshot unless the complete manifest, digest, signature, capture boundary, and installed high-water are mutually consistent and were published by the same successful atomic commit.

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

**3.1. Three independent namespaces and their decision points — NEW DESIGN PROPOSAL, NOT A BMCP 1.2.17 APPROVED FACT**

This subsection is a new proposed normative constraint. It does not redefine the existing NS-PR-01..05 ProducerWork Registration Ledger Namespace and does not claim that BMCP 1.2.17 previously approved the additional Owner Snapshot or H namespace bindings.

The following are three distinct logical namespaces. They MUST remain separate in identity construction, authoritative lookup, lifecycle, and authorization decisions:

1. **Owner Snapshot Namespace:** identifies the Owner Snapshot domain and the exact authority-owned snapshot identity to which a manifest, digest, signature, capture boundary, and installed snapshot generation belong.
2. **H Idempotency Namespace:** identifies the H request-deduplication identity used to reserve and resolve an idempotent protocol operation. It is evaluated by H at the authoritative idempotency reservation/lookup boundary.
3. **D ProducerWork Registration Ledger Namespace:** identifies the D-governed registration domain for ProducerWork registration records. It is evaluated by D when selecting and validating the authoritative ProducerWork Registration Ledger.

The Owner Snapshot Namespace MUST be resolved and validated at the Owner Snapshot capture/publication boundary and again when a consumer resolves the snapshot it intends to use. It MUST bind the snapshot to its authoritative Owner/Authority scope and snapshot domain. A snapshot MUST NOT be selected merely because an H idempotency key or a D ledger identifier happens to match.

The H Idempotency Namespace MUST be resolved by H using the H idempotency contract's complete identity tuple and H's authoritative reservation/lookup boundary. An Owner Snapshot identifier, snapshot digest, snapshot generation, or D ProducerWork Registration Ledger Namespace MUST NOT be substituted for any H idempotency identity component.

The D ProducerWork Registration Ledger Namespace MUST continue to be determined under NS-PR-01..05 and the canonicalization rules in section 4. An H idempotency key, H request identity, Owner Snapshot identifier, snapshot digest, or snapshot generation MUST NOT be used to construct or select the D ProducerWork Registration Ledger Namespace.

Hard prohibitions:

- The three namespaces MUST NOT share one identifier field merely because their values are represented as strings.
- No namespace may be inferred from another namespace's identifier, digest, key, generation, high-water value, or lookup result.
- Equality of values across namespaces MUST NOT establish identity, equivalence, authorization, or currentness.
- A successful lookup or validation in one namespace MUST NOT satisfy the lookup or validation obligation of another.
- A namespace mismatch MUST be handled in the owning namespace's decision boundary. It MUST NOT be repaired by silently substituting a value from another namespace.
- If the owning namespace cannot be established authoritatively, the operation MUST fail closed under section 6 and the new proposal in section 6.1.

These namespace-separation requirements are additive design proposals. They do not change the existing four-segment D namespace structure or claim that the H idempotency namespace is part of this D-owned contract.

**4. Canonicalization algorithm**

The six-step canonicalization algorithm in this section applies **only** to the D ProducerWork Registration Ledger Namespace defined by NS-PR-01..05 (the D namespace identified in item 3 of section 3.1). It MUST NOT be applied to the Owner Snapshot Namespace or the H Idempotency Namespace.

The Owner Snapshot Namespace is resolved and validated by its owning Owner/Authority at the Owner Snapshot capture/publication boundary under section 3.1. The H Idempotency Namespace, including its complete eight-dimensional identity tuple, is defined and constrained by the H idempotency contract (`docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`). This section does not define, canonicalize, or alter either of those identifiers. Any namespace identifier other than the D ProducerWork Registration Ledger Namespace MUST use the identifier rules of its own governing contract.

For the D ProducerWork Registration Ledger Namespace only, identifiers MUST be canonicalized in the following six steps, in exactly this order. Decoding MUST precede normalization and case folding; applying either to a still-encoded segment is prohibited.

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

- `captured`: The Producer Registration High Water actually captured by `CaptureProducerRegistrationHighWater` in the D ProducerWork Registration Ledger Namespace.
- `installed`: The ForgetFence High Water actually installed successfully by `InstallForgetFence` in the ForgetFence namespace.

Both values MUST be obtained independently and MUST NOT be fabricated or derived from one another.

The two values originate from different authoritative operations and different logical namespaces. This contract does not define a common authoritative sequence domain, an ordering relation between those domains, or a conversion or mapping between their values. Numeric comparison between `captured` and `installed` is therefore prohibited. A value MUST NOT be treated as greater than, equal to, or less than the other merely because its decimal representation has a particular numeric magnitude.

Each value MUST be validated only against the authoritative result and namespace binding of its own operation. A successful source-local validation establishes the validity of that individual value only; it does not establish a relationship between the two values or make the combined dual-high-water condition `VALID`.

| Condition | Determination | Handling |
|---|---|---|
| Either value has a malformed, negative, non-integer, or out-of-range decimal representation | INVALID | Reject the proof |
| `captured` exactly matches the authoritative result of `CaptureProducerRegistrationHighWater`, and its D namespace/source binding is verified | VALID for `captured` only | Accept this value as source-local evidence only |
| `installed` exactly matches the authoritative result of `InstallForgetFence`, and its ForgetFence namespace/source binding is verified | VALID for `installed` only | Accept this value as source-local evidence only |
| The authoritative result or namespace/source binding for either value cannot be obtained or verified | UNKNOWN | Reject; do not infer validity |
| A cross-source numeric comparison or ordering claim between `captured` and `installed` is required or attempted | UNKNOWN | Reject; no cross-source comparison is defined |
| The proof's acceptance depends on a relationship between `captured` and `installed` | UNKNOWN | Fail closed; do not accept the proof |

Additional requirements:

1. Both high-water values MUST use non-negative decimal integer representations.
2. Non-decimal representations, negative numbers, and non-integer representations MUST be classified as `INVALID`.
3. Each value MUST correspond exactly to the actual result of its respective authoritative operation. A caller-supplied value or a value reconstructed from another field MUST NOT substitute for that result.
4. Deriving `captured` or `installed` from `admission_high_water` is prohibited.
5. Deriving `captured` or `installed` from `owner_high_water` is prohibited.
6. Wire high-water strings MUST match `^(0|[1-9][0-9]*)---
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
      approval_applicability: "Not-Applicable-To-Current-Version"
      approval_scope:
        type: "Full-document"
      approved_version: null
      approver: null
      decision_date: null
      decision_status: "Draft"
      evidence_reference: []
      revocation: null
    archival:
      archival_reason: null
      archival_reference: null
      archived_date: null
    evidence_verification:
      last_verification_note: "Body bytes below are preserved; only the section 1 version and status lines are updated for the Owner ruling. No implementation, conformance-vector or CI evidence is asserted."
      last_verified_date: null
      verification_status: "Unverified"
    modification_status: "Pending-Reapproval"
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
- The additional requirements explicitly marked **NEW DESIGN PROPOSAL — NOT A BMCP 1.2.17 APPROVED FACT** are newly proposed normative design constraints for the scope stated in those clauses. They do not amend the historical approval record, do not establish that BMCP 1.2.17 already contains these requirements, and do not establish implementation or deployment.

**2. Scope and out-of-scope**

In scope:

1. Identity, binding, canonicalization, and currentness of the ProducerWork Registration Ledger namespace.
2. Composition, validation, dual high-water comparison, version control, and revocation of ForgetFence Currentness Proofs.
3. The additional Owner Snapshot capture and namespace-separation constraints explicitly identified as new design proposals in sections 2.1, 3.1, and 6.1.

Out of scope:

1. Cryptographic signature algorithms and their specific implementations.
2. Key registry schemas, key storage, and key distribution implementations.
3. Storage physical mappings, physical storage layouts, and underlying data migration.
4. H-side and I-side implementation details not defined by this contract.
5. A claim that the new Owner Snapshot capture proposal is already implemented, tested, or part of the BMCP 1.2.17 approved baseline.

**2.1. Owner Snapshot capture boundary — NEW DESIGN PROPOSAL, NOT A BMCP 1.2.17 APPROVED FACT**

This subsection is a new proposed normative constraint. It defines the required observable atomicity of an Owner Snapshot capture and publication. It does not assert that the existing BMCP 1.2.17 baseline already specifies or implements this capture protocol.

For one Owner Snapshot generation, the following operations MUST belong to one logical atomic capture-and-publication window:

1. **Participant enumeration:** obtain the complete participant set from one authoritative source revision or one equivalent consistent read boundary.
2. **Manifest assembly:** assemble the complete manifest exclusively from the participant set and authoritative values observed within that same capture boundary.
3. **Digest calculation:** calculate the digest over the exact assembled manifest bytes or the contractually defined canonical manifest representation. The digest MUST NOT describe a different participant set or a different manifest revision.
4. **Signature generation and binding:** generate or validate the signature over the exact digest and snapshot identity that will be published. The signature MUST NOT be detached from, or rebound to, a subsequently changed manifest.
5. **Installed high-water advancement:** perform the required conditional advancement of the installed Owner Snapshot high-water and persist the immutable snapshot publication record as part of the same atomic commit.

The five operations above are one logical atomic window. No intermediate participant set, manifest, digest, signature, or high-water value may be exposed as an installed, usable Owner Snapshot.

**Linearization point:** the linearization point is the successful durable atomic commit that publishes the complete immutable snapshot record and its associated installed high-water advancement together. The successful commit, not the beginning of enumeration, completion of hashing, signature generation, or an in-memory assignment, is the instant at which that Owner Snapshot generation becomes current and usable.

The implementation MUST provide an atomicity mechanism with the following observable properties:

- The participant enumeration is tied to an authoritative source revision, read timestamp, transaction snapshot, or equivalent consistent capture token.
- Manifest assembly and digest calculation use only the values belonging to that capture boundary.
- The signature is bound to the exact manifest digest and snapshot identity that the commit will publish.
- The installed high-water advancement is conditional on the captured source revision and expected prior installed high-water still being current at commit.
- The immutable manifest, digest, signature, capture identity, and resulting installed high-water become visible together at the linearization point.
- A reader MUST NOT observe or accept a partially committed combination of these fields.

A cryptographic operation MAY be computed optimistically before the physical commit only if it remains inside the same logical capture window: the implementation MUST retain the original capture boundary, MUST verify that the source revision and expected installed high-water are still unchanged at commit, and MUST discard the candidate signature and restart the complete capture if that verification fails. Such optimistic computation does not move the linearization point and MUST NOT make the candidate snapshot externally usable before commit.

**Changes during and outside the window:**

1. If a participant is added, removed, replaced, or otherwise changes in a way that affects the captured manifest before the linearization point, the capture MUST fail its source-revision validation or equivalent concurrency check. The implementation MUST abort and retry the entire capture; it MUST NOT patch only one stage of the candidate snapshot.
2. If any authoritative manifest input changes between enumeration and commit, the candidate MUST NOT be published. Reusing the old participant list with new manifest values, or a new participant list with old manifest values, is prohibited.
3. If the installed high-water changes concurrently, the conditional advancement MUST fail. The implementation MUST NOT overwrite the newer value or publish a snapshot based on a stale expected value.
4. A change committed after the linearization point belongs to a subsequent capture generation. It MUST NOT mutate the already published immutable snapshot. The current snapshot remains the exact committed generation until a subsequent complete capture is successfully published.
5. If the implementation cannot establish whether a change occurred before or after the linearization point, it MUST reject the candidate as non-current and MUST NOT expose it as usable.

A "half-new, half-old" snapshot is never a valid intermediate or fallback state. No consumer may accept a snapshot unless the complete manifest, digest, signature, capture boundary, and installed high-water are mutually consistent and were published by the same successful atomic commit.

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

**3.1. Three independent namespaces and their decision points — NEW DESIGN PROPOSAL, NOT A BMCP 1.2.17 APPROVED FACT**

This subsection is a new proposed normative constraint. It does not redefine the existing NS-PR-01..05 ProducerWork Registration Ledger Namespace and does not claim that BMCP 1.2.17 previously approved the additional Owner Snapshot or H namespace bindings.

The following are three distinct logical namespaces. They MUST remain separate in identity construction, authoritative lookup, lifecycle, and authorization decisions:

1. **Owner Snapshot Namespace:** identifies the Owner Snapshot domain and the exact authority-owned snapshot identity to which a manifest, digest, signature, capture boundary, and installed snapshot generation belong.
2. **H Idempotency Namespace:** identifies the H request-deduplication identity used to reserve and resolve an idempotent protocol operation. It is evaluated by H at the authoritative idempotency reservation/lookup boundary.
3. **D ProducerWork Registration Ledger Namespace:** identifies the D-governed registration domain for ProducerWork registration records. It is evaluated by D when selecting and validating the authoritative ProducerWork Registration Ledger.

The Owner Snapshot Namespace MUST be resolved and validated at the Owner Snapshot capture/publication boundary and again when a consumer resolves the snapshot it intends to use. It MUST bind the snapshot to its authoritative Owner/Authority scope and snapshot domain. A snapshot MUST NOT be selected merely because an H idempotency key or a D ledger identifier happens to match.

The H Idempotency Namespace MUST be resolved by H using the H idempotency contract's complete identity tuple and H's authoritative reservation/lookup boundary. An Owner Snapshot identifier, snapshot digest, snapshot generation, or D ProducerWork Registration Ledger Namespace MUST NOT be substituted for any H idempotency identity component.

The D ProducerWork Registration Ledger Namespace MUST continue to be determined under NS-PR-01..05 and the canonicalization rules in section 4. An H idempotency key, H request identity, Owner Snapshot identifier, snapshot digest, or snapshot generation MUST NOT be used to construct or select the D ProducerWork Registration Ledger Namespace.

Hard prohibitions:

- The three namespaces MUST NOT share one identifier field merely because their values are represented as strings.
- No namespace may be inferred from another namespace's identifier, digest, key, generation, high-water value, or lookup result.
- Equality of values across namespaces MUST NOT establish identity, equivalence, authorization, or currentness.
- A successful lookup or validation in one namespace MUST NOT satisfy the lookup or validation obligation of another.
- A namespace mismatch MUST be handled in the owning namespace's decision boundary. It MUST NOT be repaired by silently substituting a value from another namespace.
- If the owning namespace cannot be established authoritatively, the operation MUST fail closed under section 6 and the new proposal in section 6.1.

These namespace-separation requirements are additive design proposals. They do not change the existing four-segment D namespace structure or claim that the H idempotency namespace is part of this D-owned contract.

**4. Canonicalization algorithm**

The six-step canonicalization algorithm in this section applies **only** to the D ProducerWork Registration Ledger Namespace defined by NS-PR-01..05 (the D namespace identified in item 3 of section 3.1). It MUST NOT be applied to the Owner Snapshot Namespace or the H Idempotency Namespace.

The Owner Snapshot Namespace is resolved and validated by its owning Owner/Authority at the Owner Snapshot capture/publication boundary under section 3.1. The H Idempotency Namespace, including its complete eight-dimensional identity tuple, is defined and constrained by the H idempotency contract (`docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`). This section does not define, canonicalize, or alter either of those identifiers. Any namespace identifier other than the D ProducerWork Registration Ledger Namespace MUST use the identifier rules of its own governing contract.

For the D ProducerWork Registration Ledger Namespace only, identifiers MUST be canonicalized in the following six steps, in exactly this order. Decoding MUST precede normalization and case folding; applying either to a still-encoded segment is prohibited.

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

- `captured`: The Producer Registration High Water actually captured by `CaptureProducerRegistrationHighWater` in the D ProducerWork Registration Ledger Namespace.
- `installed`: The ForgetFence High Water actually installed successfully by `InstallForgetFence` in the ForgetFence namespace.

Both values MUST be obtained independently and MUST NOT be fabricated or derived from one another.

The two values originate from different authoritative operations and different logical namespaces. This contract does not define a common authoritative sequence domain, an ordering relation between those domains, or a conversion or mapping between their values. Numeric comparison between `captured` and `installed` is therefore prohibited. A value MUST NOT be treated as greater than, equal to, or less than the other merely because its decimal representation has a particular numeric magnitude.

Each value MUST be validated only against the authoritative result and namespace binding of its own operation. A successful source-local validation establishes the validity of that individual value only; it does not establish a relationship between the two values or make the combined dual-high-water condition `VALID`.

| Condition | Determination | Handling |
|---|---|---|
| Either value has a malformed, negative, non-integer, or out-of-range decimal representation | INVALID | Reject the proof |
| `captured` exactly matches the authoritative result of `CaptureProducerRegistrationHighWater`, and its D namespace/source binding is verified | VALID for `captured` only | Accept this value as source-local evidence only |
| `installed` exactly matches the authoritative result of `InstallForgetFence`, and its ForgetFence namespace/source binding is verified | VALID for `installed` only | Accept this value as source-local evidence only |
| The authoritative result or namespace/source binding for either value cannot be obtained or verified | UNKNOWN | Reject; do not infer validity |
| A cross-source numeric comparison or ordering claim between `captured` and `installed` is required or attempted | UNKNOWN | Reject; no cross-source comparison is defined |
| The proof's acceptance depends on a relationship between `captured` and `installed` | UNKNOWN | Fail closed; do not accept the proof |

Additional requirements:

1. Both high-water values MUST use non-negative decimal integer representations.
2. Non-decimal representations, negative numbers, and non-integer representations MUST be classified as `INVALID`.
3. Each value MUST correspond exactly to the actual result of its respective authoritative operation. A caller-supplied value or a value reconstructed from another field MUST NOT substitute for that result.
4. Deriving `captured` or `installed` from `admission_high_water` is prohibited.
5. Deriving `captured` or `installed` from `owner_high_water` is prohibited.
6. ; leading zeros are forbidden and MUST be rejected as `INVALID` with `INVALID_HIGH_WATER_FORMAT`. Where a comparison within one source domain is permitted, it MUST be performed on the numeric value, never on the string form.
7. A representation consisting solely of zeros MUST be treated as the value zero, and the canonical rendering of zero is `0`.
8. The canonical decimal rendering of a high-water value MUST NOT contain leading zeros. Re-emitting a received value in canonical form MUST preserve its numeric value exactly.
9. A leading `+` or `-` sign, surrounding whitespace, thousands separators, exponent notation, and fractional parts MUST be classified as `INVALID`. They MUST NOT be normalized into a valid value.
10. Implementations MUST support values at least up to 2^63 - 1. A value exceeding the implementation's supported range MUST be classified as `INVALID`; silent truncation, wraparound, and floating-point coercion are prohibited.
11. The existence of a field or the ability to parse a number MUST NOT establish that a Fence was installed or remains current.
12. A numeric comparison is permitted only between values belonging to the same authoritative namespace and the same source sequence. The implementation MUST establish that common source namespace and sequence from authoritative evidence before comparing values.
13. `captured` and `installed` are not values in the same established source sequence under this contract. The cross-source relationship between them remains NOT_DECIDED. Until a separate contract defines an authoritative common sequence domain and its binding evidence, any decision requiring that relationship MUST remain `UNKNOWN` and MUST fail closed.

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

**6.1. Mandatory authoritative-state availability and rejection — NEW DESIGN PROPOSAL, NOT A BMCP 1.2.17 APPROVED FACT**

This subsection adds explicit fail-closed rejection conditions. It does not relax, replace, or reinterpret any existing `STALE`, `INVALID`, or `UNKNOWN` determination in section 6 or the decision table in section 8.

A consumer MUST reject the operation that depends on the Owner Snapshot or ForgetFence proof whenever the authoritative state required to establish identity, installation, currentness, or authorization is absent, unavailable, incomplete, contradictory, or cannot be verified.

The following conditions MUST cause rejection:

1. The authoritative Owner/Authority identity or Owner Snapshot Namespace cannot be resolved unambiguously.
2. The authoritative participant set or its capture revision cannot be obtained.
3. The complete manifest, digest, signature, capture boundary, and installed high-water cannot be proven to belong to one successful atomic publication.
4. The authoritative installed Owner Snapshot high-water cannot be read, or the read cannot be tied to the snapshot being evaluated.
5. D's authoritative ForgetFence state version, revocation/replacement state, or required issuer authorization state cannot be obtained.
6. The D ProducerWork Registration Ledger identity or lifecycle state required by the operation cannot be determined authoritatively.
7. The state read is incomplete, internally contradictory, stale relative to the required decision boundary, or lacks evidence of the required authoritative origin.
8. The verifier cannot determine whether a required state transition occurred before or after the relevant linearization point.

Rejection semantics MUST preserve the existing three-state classification:

- `INVALID`: use when authoritative evidence positively establishes malformed identity, an explicit binding conflict, an invalid high-water value, explicit revocation, or another already-defined invalid condition.
- `STALE`: use when authoritative evidence establishes that a formerly valid identity, proof, or generation is no longer current under the existing rules.
- `UNKNOWN`: use when required authoritative state or evidence is unavailable, incomplete, contradictory, or insufficient to determine validity.

`UNKNOWN` is a rejection outcome, not a permission to continue. An implementation MAY expose a more specific diagnostic error code, but it MUST preserve the underlying `UNKNOWN` determination and MUST NOT map it to `VALID`, `STALE`, or `INVALID` merely to permit processing.

No timeout, local cache, last-known-good value, process memory, replica guess, caller assertion, or fallback watermark may be used to turn an unavailable authoritative state into an acceptance decision. A retry MAY be attempted, but the operation remains rejected until a fresh authoritative evaluation establishes the required state. A retry MUST NOT reuse a cached `VALID` verdict from a prior operation.

There is no degraded-acceptance mode under this proposal. When authoritative state cannot be established, the dependent operation MUST NOT proceed, MUST NOT publish a new usable snapshot, MUST NOT accept a Fence proof as current, and MUST NOT perform a side effect that relies on the missing determination.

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
| `captured` exactly matches its authoritative D Producer Registration High Water result and its source binding is verified | VALID for `captured` only | Accept this value as source-local evidence only |
| `installed` exactly matches its authoritative ForgetFence High Water result and its source binding is verified | VALID for `installed` only | Accept this value as source-local evidence only |
| Either high-water value has a malformed, negative, non-integer, or out-of-range representation | INVALID | Reject the proof |
| The authoritative result or source binding for either high-water value cannot be verified | UNKNOWN | Reject; do not infer validity |
| A cross-source numeric comparison or ordering claim between `captured` and `installed` is required or attempted | UNKNOWN | Reject; no cross-source comparison is defined |
| Proof acceptance depends on a relationship between `captured` and `installed` | UNKNOWN | Fail closed; do not accept the proof |
| High-water value contains leading zeros | INVALID | Reject with `INVALID_HIGH_WATER_FORMAT`; do not canonicalize malformed input |
| Mandatory issuer identity field missing | INVALID | Reject |
| Issuer Key authorization cannot be confirmed | UNKNOWN | MUST NOT pass |
| Issuing Authority authorization revoked | INVALID | Reject at scope level |
| Old Key normally retired through rotation and proof remains current | VALID | Continue accepting |
| Old Key explicitly retroactively revoked | INVALID | Reject |
| Owner Snapshot participant set changes before atomic publication | STALE or UNKNOWN, according to authoritative evidence | Abort the entire capture; do not publish |
| Owner Snapshot manifest, digest, signature, or installed high-water do not belong to one atomic publication | INVALID | Reject the candidate snapshot |
| Owner Snapshot atomic commit outcome cannot be established | UNKNOWN | Reject; do not expose the candidate |
| Owner Snapshot Namespace cannot be resolved authoritatively | UNKNOWN | Reject; no degraded acceptance |
| H Idempotency Namespace supplied in place of Owner Snapshot Namespace | INVALID | Reject namespace substitution |
| D ProducerWork Registration Ledger Namespace supplied in place of Owner Snapshot Namespace | INVALID | Reject namespace substitution |
| Owner Snapshot Namespace supplied in place of H Idempotency Namespace | INVALID | Reject namespace substitution |
| Owner Snapshot Namespace supplied in place of D ProducerWork Registration Ledger Namespace | INVALID | Reject namespace substitution |
| Required authoritative state is unavailable or incomplete | UNKNOWN | Reject; no degraded acceptance |


STALE / INVALID boundary (Owner ruling #3324): A proof with a lower generation than the authoritative current Fence generation, or a proof superseded by a newer Fence without explicit revocation, MUST be STALE, never collapsed into INVALID. Only malformed/missing fields, explicit binding conflict, explicit revocation, or revoked issuer authorization is INVALID; unavailable authoritative state remains UNKNOWN.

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
11. The concrete storage transaction technology, lock strategy, or equivalent mechanism used to implement the proposed Owner Snapshot atomic capture window.
12. The concrete Owner Snapshot Namespace serialization and field encoding, provided that the distinct-namespace and authoritative-binding requirements in section 3.1 are preserved.
13. The authoritative relationship, if any, between the D Producer Registration High Water captured by `CaptureProducerRegistrationHighWater` and the ForgetFence High Water installed by `InstallForgetFence`, including any common sequence domain, mapping, or proof of comparability. Until this relationship is defined by an applicable contract and supported by authoritative binding evidence, cross-source comparison remains NOT_DECIDED and any decision that depends on it MUST remain `UNKNOWN` and fail closed.

The percent-encoding character set (section 4), the high-water leading-zero policy (section 5), the Fence replacement classification boundary (section 6), and the Authority-level revocation scope (section 7) are DECIDED by this version and MUST NOT be listed as undecided or deferred to implementer discretion.

The new design proposals in sections 2.1, 3.1, and 6.1 are normative only within their expressly stated proposal scope. Their implementation mechanisms remain open as stated above; that mechanism-level openness MUST NOT be interpreted as permission to weaken their observable atomicity, namespace separation, or fail-closed requirements.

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
