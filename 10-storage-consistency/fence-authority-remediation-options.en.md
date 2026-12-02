---
document_metadata:
  domain: consistency-recovery
  role: decision-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "Static source scan only, at commit 5a7e9f969e plus the audit branch docs/m20-fence-authority-matrix (b8f23cb939). No runtime provenance, signature, D service or effort-calibration evidence is claimed."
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
    canonical_status: Candidate
    canonical_scope: "Owner-facing option set for remediating the measured conflict between Owner Decision 4 (D is the sole logical Fence/Cursor issuer) and the code"
    canonical_scope_id: "consistency-recovery/fence-authority-remediation-options"
    canonical_scope_keywords:
      - d-sole-issuer
      - fence-authority
      - remediation-options
      - admission-protocol-sequence
      - issuer-verification
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Remediation Options for the Failure of Sole D Fence/Cursor Issuance

- Work Item: M20-FENCE-REMED
- Version: 0.1.0-draft
- Date: 2026-12-02
- Status: **CANDIDATE**
- Attribution: user-authorized operator (delegated by account owner); proxy registration only, not a natural-person Owner signature
- Canonical source: `10-storage-consistency/fence-authority-remediation-options.md`
- Input evidence: audit branch `docs/m20-fence-authority-matrix`, tip `b8f23cb939`; static source scan at `5a7e9f969e`
- Scope of this document: it lays out options for the Owner to choose from. It changes no code, amends no decision text, and authorizes no implementation.

## 1. Review Conclusions and Design Boundaries

### 1.1 Current Architectural Facts

According to the audit baseline and supplementary evidence, the current implementation does not satisfy Owner Decision 4:

> D is the sole issuer and authority for logical Fence/Cursor values.

The problem is not limited to four non-D issuance paths. It also includes a fifth production-path increment of `protocol_sequence`, as well as the lack of unforgeable identity credentials behind the `issuer == "D"` check.

The following three categories of problems must be distinguished:

| Category | Current Problem | Architectural Impact |
|---|---|---|
| Unauthorized issuance of logical Fence values | `forget_memory`, `forget_version`, `record_forget` | Multiple local allocators create independent sequences |
| Unauthorized issuance of Admission protocol sequences | `install_fence`, `final_publication_gate` | Local protocol sequences are mixed with D authority concepts |
| Unverifiable issuer identity | `issuer == "D"` | Callers can forge the D identity |

Although `final_publication_gate` increments only `protocol_sequence` and does not increment `fence_generation`, it is part of the production publication path and persists the incremented value in a receipt. Therefore, it cannot be disregarded merely because `install_fence` has no production call sites.

### 1.2 Review Principles

1. D-issued logical Fence/Cursor values must have a single authoritative source.
2. Storage may persist, validate, and enforce exact D-issued values, but must not independently generate logical values.
3. Local physical bookkeeping sequences and cross-process logical authority values must have distinct data types, field semantics, and APIs.
4. Historical persisted data must not be silently rewritten as D-issued values during architectural remediation.
5. Identity fields, identity declarations, and verifiable issuance credentials must be distinguished.
6. Capabilities that have not yet been implemented, including D authority persistence, cross-service transactions, and production full-path integration, must not be described as completed.

---

## 2. Option A: Tighten the Code and Make D the Sole Logical Issuance Entry Point

### 2.1 Core Design

Retain the original wording of Owner Decision 4 without changing its authority boundaries.

Every production path that can generate a logical Fence/Cursor must first obtain an authoritative value issued by D, after which Storage persists that value.

A unified abstraction is recommended:

```rust
pub trait FenceIssuer {
    fn issue_fence(
        &self,
        request: FenceIssueRequest,
    ) -> Result<AuthoritativeFenceReceipt, FenceIssueError>;
}
```

Where:

- `FenceIssuer`: issuance capability abstraction.
- `FenceIssueRequest`: explicitly identifies the target, namespace, reason digest, and operation idempotency identifier.
- `AuthoritativeFenceReceipt`: carries the D-issued generation, cursor, epoch, and verifiable credentials.
- Storage: accepts only verified issuance results and does not independently allocate logical sequences.

`memory-store` may serve as the orchestration layer, but consolidating the entry point does not make it the authoritative issuer. Actual issuance authority remains with D.

### 2.2 Point-by-Point Remediation of the Four Unauthorized Issuance Points

| Unauthorized Issuance Point | Specific Remediation | Caller-Side Changes | Historical Data Handling |
|---|---|---|---|
| `memory-storage-sqlite::forget_memory` | Remove the logical issuance role of `next_fence_sequence`; obtain a Fence from D first, then persist the exact D-issued value within the SQLite transaction | `MemoryStore::forget_memory`, `brain-cli::run_forget`, and related tests; the exact number of call sites requires a repository-wide recheck | Retain the original `fence_sequence` as a historical local sequence and add a source classification or migration marker |
| `memory-storage-sqlite::forget_version` | Use the same D issuance interface as Memory Forget and ensure that issuance is rejected when the Memory has already been Forgotten | `MemoryStore::forget_version`, related CLI code, and tests | Preserve the original sequence without converting it into a D generation |
| `memory-event-store-sqlite::record_forget` | Change the function to accept D-issued credentials; remove the logical issuance semantics of `fence_meta.next_seq` | Repository-wide test callers and future production integration points | Retain the original `forget_fence.fence_seq` as a historical local sequence; make the recovery gate recognize its historical source |
| `memory-compiler::AdmissionStore::install_fence` | Change the function to accept a D-issued `FenceInstallReceipt`; eliminate local increments of generation and protocol sequence | Admission internal tests and potential future callers | Preserve historical values in `admission_meta` and explicitly identify their legacy local origin |

The number of affected callers and the exact total number of files are `[待实测校准]`.

### 2.3 Additional Mandatory Remediation for `final_publication_gate`

This is a production path that Option A must not overlook.

Current implementation:

```rust
let next_sequence = meta.protocol_sequence + 1;
```

It should be changed as follows:

- Obtain the authoritative protocol value required for the publication from D.
- Verify the issuance credentials and publication context.
- Atomically persist the publication receipt and corresponding D-issued value within the local transaction.
- Do not allow Admission to independently advance the logical `protocol_sequence`.

Special attention is required here: if D issuance and the local SQLite publication write cannot form a distributed atomic transaction, an explicit failure-recovery and idempotency protocol must be defined. Their atomicity must not be assumed.

### 2.4 Migration Strategy

A three-stage migration is recommended.

**Stage A1: Historical Value Identification**

- Preserve existing `canonical_forget_fences.fence_sequence`.
- Preserve `forget_fence.fence_seq`.
- Preserve historical values in `admission_meta`.
- Establish explicit legacy/local source identifiers for historical records.
- Do not fabricate D issuance credentials for historical data.

**Stage A2: Separation of New and Legacy Reads/Writes**

- All new writes must carry D-issued credentials.
- Historical records continue to support necessary existence checks and compatibility reads.
- Historical values must not participate in D authority watermark comparisons.
- Historical records must not be upgraded to authoritative records merely by assigning the string `"D"`.

**Stage A3: Convergence of Legacy APIs**

- Remove local logical Fence allocation entry points.
- Remove the logical authority semantics from legacy sequence return values.
- Retain necessary historical data compatibility reads.
- Complete recovery, replay, and cross-replica consistency tests.

### 2.5 Quantified Pros and Cons

| Quantification Dimension | Assessment |
|---|---|
| Change Scope (Number of Files/Functions) | Estimated 10–18 files and 12–22 functions; `[待实测校准]` |
| Migration Risk | Medium to high. Involves historical sequence identification, cross-service call failures, retries, and publication atomicity |
| Whether append-only Is Broken | No. Compatibility can be maintained by preserving historical values and adding source classifications |
| Impact on Existing Persisted Data | Original values are preserved; source classifications or separate historical identifiers are added; no D credentials are fabricated |
| Verification Methods | Unit tests, SQLite migration tests, concurrent Forget tests, D-unavailable fault injection, duplicate request tests, recovery/replay tests, and cross-replica consistency tests |
| Estimated Effort | 15–25 person-days `[待实测校准]` |

### 2.6 Advantages and Disadvantages

**Advantages**

- Fully consistent with Owner Decision 4.
- Fundamentally eliminates multiple logical issuers.
- Establishes a unified D authority value verification entry point.
- Provides a clear foundation for future cross-process and cross-replica Fence/Cursor consistency.

**Disadvantages**

- Places higher requirements on D availability, interfaces, and idempotency capabilities.
- Introduces failure windows between distributed issuance and local persistence.
- Historical local sequences cannot directly serve as new D authority values.
- Requires compatibility changes to existing CLI, Admission, and Storage APIs.

---

## 3. Option B: Narrowing the Decision by Defining Local Monotonic Sequences as Physical Bookkeeping

### 3.1 Core Design

Redefine the scope of D's sole issuance authority:

> D is the sole issuer of logical Fence/Cursor values visible across processes, replicas, and services. Local components may generate sequences used exclusively for their own physical persistence, transactional ordering, and local bookkeeping. However, these sequences must not be interpreted as D-authoritative values or used as a basis for cross-service consistency.

Under this option, not every local increment must be removed. Instead, the following concepts must be strictly distinguished:

- Logical Fence/Cursor.
- Local Physical Sequence.
- Admission Local Protocol Counter.
- D-issued Authority Watermark.

### 3.2 Proposed Replacement Text for Decision 4

```text
4. Logical Fence/Cursor authority:

   - D is the sole issuer and authority for logical Fence/Cursor
     values visible across processes, replicas or services.

   - Storage projections may persist and enforce exact D-issued
     logical Fence/Cursor values.

   - Local storage components may maintain physical bookkeeping
     sequences for local transactional ordering, uniqueness,
     idempotency or persistence bookkeeping.

   - Local physical sequences must not be exposed, serialized,
     propagated or interpreted as D-issued logical Fence/Cursor
     values.

   - Local physical sequences must not independently advance
     logical generation, commit cursor or cross-service
     authority watermarks.

   - `authoritative_fence` may carry a D-issued authoritative
     value but must not become an independent logical clock,
     second issuer or divergent cross-service authority source.
```

This wording is a proposal. It does not mean that the Owner has approved changes to the decision.

### 3.3 Reclassification of the Four Unauthorized Issuance Points

| Current Implementation | Redefinition Under Option B | Required Safeguards |
|---|---|---|
| `forget_memory` | `fence_sequence` may serve as a local SQLite uniqueness and bookkeeping sequence | Rename or change the return type; it must not be called a D Fence |
| `forget_version` | Use the same local physical bookkeeping semantics as Memory Forget | Must not be compared with D generation |
| `record_forget` | `fence_meta.next_seq` may remain as an event-store-local physical sequence | Must not be used for logical watermark decisions during cross-replica recovery |
| `install_fence` | May serve as a local Admission state progression mechanism | `fence_generation` and `protocol_sequence` must be changed to explicitly local types |
| `final_publication_gate` | May generate a local publication transaction sequence | The sequence in the receipt must not be consumed by other services as D authority |

### 3.4 Safeguards Against Misusing Local Sequences as External Authority

The key to Option B is not merely renaming fields in documentation. It is establishing enforceable isolation mechanisms.

**Safeguard 1: Type Isolation**

Separate types are recommended:

```rust
pub struct DLogicalFenceGeneration(u64);

pub struct DLogicalCommitCursor(u64);

pub struct LocalFenceSequence(u64);

pub struct LocalAdmissionSequence(u64);
```

Implicit conversion between different semantics through raw `i64` or `u64` values must be prohibited.

**Safeguard 2: Serialization Isolation**

- Local types must not implement serialization mappings for external BMCP authority fields.
- Local types must not populate `forget_fence_generation_high_water`.
- Local sequences must not be used to populate D-issued fields.
- Publication receipts must distinguish local sequences from D authority watermarks.

**Safeguard 3: Consumer-Side Verification**

- Cross-service consumers accept only D authority types.
- Storage updates authoritative watermarks only with logical values whose D identities have been verified.
- Restore gates must not use local sequences to determine logical ordering across replicas.
- Local monotonicity must not be equated with cross-replica consistency.

**Safeguard 4: Documentation and CI**

All `10-storage-consistency` documents must explicitly specify:

- The physical purpose of local sequences.
- Why they do not possess D authority.
- The boundaries of fields that must not be propagated.
- Their handling during recovery and replay.

### 3.5 Decisions and Documents That Must Be Modified

| File or Clause | Required Change | Necessity |
|---|---|---|
| `14-ai-development/work-items/AID-2026-707/prompt-v1.md` §4 | Narrow the scope of D's sole issuance authority | Mandatory |
| `10-storage-consistency/fence-cursor-authority-matrix.md` | Reassess the four VIOLATION points as local physical bookkeeping or retain their VIOLATION status | Mandatory |
| `10-storage-consistency/storage-physical-consistency-contract.md` | Clarify the distinction between physical sequences and logical authority values | Mandatory |
| Other documents in `10-storage-consistency` concerning Fence/Cursor | Remove wording that conflates local sequences with D watermarks | Mandatory |
| BMCP-related specifications | Explicitly specify that wire fields may carry only D-issued values | Mandatory |
| Admission publication-related documentation | Clarify the scope of local protocol sequences | Mandatory |

One point must be emphasized: changing the decision does not automatically make all four VIOLATION points compliant.

In particular, `final_publication_gate` has already persisted `protocol_sequence` in its receipt. It must first be demonstrated that no cross-service consumer treats this field as an authoritative value.

### 3.6 Quantified Pros and Cons

| Quantification Dimension | Assessment |
|---|---|
| Change Scope (Number of Files/Functions) | Estimated 8–15 files and 10–18 functions; `[待实测校准]` |
| Migration Risk | Medium. After narrowing the decision, existing implicit cross-service dependencies must be ruled out |
| Whether append-only Is Broken | No changes are required |
| Impact on Existing Persisted Data | Original sequences are retained but must be classified as local/legacy and must not be interpreted as D authority values |
| Verification Methods | Repository-wide field propagation scans, wire serialization tests, cross-replica replay tests, type isolation tests, and recovery gate tests |
| Estimated Effort | 8–14 person-days `[待实测校准]` |

### 3.7 Advantages and Disadvantages

**Advantages**

- Maximizes preservation of existing local persistence mechanisms.
- Avoids immediately turning every local transaction into a remote D call.
- Reduces intrusion into existing SQLite transactions and local APIs.
- Better reflects the fact that some local sequences in actual production call chains are used only for bookkeeping.

**Disadvantages**

- Requires modification of the authority boundary explicitly approved by the Owner.
- Documentation, types, wire protocols, and consumers must converge simultaneously.
- If local sequences are already interpreted as logical authority values by other components, the risk increases significantly.
- Creates a risk of nominally physical sequences becoming actual secondary authoritative clocks.

---

## 4. Option C: Hybrid Governance, Determining Whether to Tighten Each Point Based on Its Actual Consumption Boundary

### 4.1 Core Design

Option C does not simply add together the work required by Options A and B. Instead, it classifies implementation points according to the production call relationships already established through testing.

Core principles:

- For values that have already entered logical authority semantics, cross-service propagation, or production receipts, apply Option A.
- For values proven to serve only local physical bookkeeping, with no authority propagation capability, allow Option B after explicitly narrowing the Owner decision.
- For values whose locality has not been sufficiently demonstrated, temporarily apply the stricter boundary of Option A.

### 4.2 Classification of the Five Increment Points

| Location | Current Facts | Treatment Under Option C | Rationale |
|---|---|---|---|
| `forget_memory` | Locally allocated sequence, returned through CLI stdout, persisted and used for existence checks | A: Remove logical issuance semantics; an independent physical row identifier may be retained | The externally returned value is currently named a fence sequence, creating semantic ambiguity |
| `forget_version` | Same local issuance pattern as Memory Forget | A: Change to a D-issued logical value, or completely convert to a physical bookkeeping type | The authority boundary must remain consistent with Memory Forget |
| `record_forget` | No production call sites; local DB is outside event-store backup/recovery | B: May retain a local physical bookkeeping sequence | There is currently no evidence of production callers or cross-service authority consumption |
| `install_fence` | No production call sites; used only by internal tests | B: May be renamed as local Admission bookkeeping or deprecated | An unintegrated local mechanism must not be described as D-authoritative issuance |
| `final_publication_gate` | Production publication path; increments and persists `protocol_sequence` for every publication | A: Must tighten logical authority semantics | This is the clearest current issue in the production path |

This classification does not mean that the local physical sequences in `forget_memory` and `forget_version` may continue to exist with their original `fence_sequence` semantics.

The recommended decomposition is:

```rust
pub struct LocalFenceRowId(i64);

pub struct DLogicalFenceGeneration(u64);

pub struct DLogicalCommitCursor(u64);
```

The original local sequence may exist only as `LocalFenceRowId` and must not be directly populated into D authority fields.

### 4.3 Phased Implementation of Option C

**Stage C1: First Eliminate Mixed Authority Semantics**

1. `final_publication_gate` must no longer independently generate a `protocol_sequence` that can be interpreted as D authority.
2. Separate the local return values of `forget_memory` and `forget_version` from logical Fence types.
3. Explicitly classify `record_forget` as local-only.
4. Explicitly classify `install_fence` as local-only or deprecated.
5. Establish authority boundaries at the type level.

**Stage C2: Complete D Issuance Integration**

1. Introduce `FenceIssuer`.
2. Establish a unified D issuance credential verification entry point.
3. Integrate production paths that must produce logical Fence values.
4. Unify idempotency request identifiers.
5. Define a recovery protocol for cases where D issuance succeeds but Storage persistence fails.

**Stage C3: Historical Data Compatibility**

1. Preserve original append-only records.
2. Classify historical local values as legacy/local.
3. Prohibit backfilling them as D-issued values.
4. Ensure that historical records continue to support necessary recovery and existence checks.
5. Perform separate recovery verification for new and historical records.

### 4.4 Quantified Pros and Cons

| Quantification Dimension | Assessment |
|---|---|
| Change Scope (Number of Files/Functions) | Estimated 9–16 files and 11–20 functions; `[待实测校准]` |
| Migration Risk | Medium. Correct classification is required, particularly verification of the actual consumers of publication receipts |
| Whether append-only Is Broken | No changes are required |
| Impact on Existing Persisted Data | Historical values are retained and explicitly identified as local/legacy; new authority values must originate from D |
| Verification Methods | D issuance tests from A + type isolation tests from B + historical data migration and recovery tests |
| Estimated Effort | 11–19 person-days `[待实测校准]` |

### 4.5 Advantages and Disadvantages

**Advantages**

- Determines the scope of tightening based on actual production call relationships.
- Does not require immediately converting local mechanisms with zero production call sites into remote issuance services.
- Prioritizes authority value problems that genuinely enter production publication paths.
- Preserves historical append-only data.
- Provides a migration path toward future full implementation of Option A.

**Disadvantages**

- Requires additional classification criteria.
- Requires stricter auditing of local sequence propagation paths.
- Hybrid architecture requires more rigorous type and documentation governance.
- If the Owner does not approve narrowing the definition of local-only physical sequences, the portions of Option C that retain local increments cannot directly be considered compliant.

---

## 5. Cross-Option Comparison

| Comparison Dimension | A: Full Tightening | B: Narrowing the Decision | C: Hybrid Governance |
|---|---|---|---|
| Consistency with Current Owner Decision | Fully consistent | Inconsistent; requires modification | Partially consistent; requires explicit exception boundaries |
| D Sole Logical Issuance Authority | Strictly enforced | Enforced only within cross-service scope | Strictly enforced for logical authority values |
| Local Sequences | Not permitted to serve as logical issuance | Permitted for physical bookkeeping | Classified point by point |
| Historical Data Compatibility | Requires source classification | Primarily requires semantic classification | Combines both approaches |
| Production Path Risk | Requires D integration and failure recovery | Requires proof that no authority propagation occurs | Prioritizes tightening production paths |
| Architectural Complexity | Medium | Medium | Medium to high |
| Estimated Effort | 15–25 person-days | 8–14 person-days | 11–19 person-days |

All effort estimates above are architectural estimates. They have not yet been calibrated against a complete call graph, test coverage, or the current state of D interfaces. All are marked `[待实测校准]`.

---

## 6. Recommended Option and Three Preconditions

### 6.1 Recommendation: Option C as the Preferred Direction for Further Review

Option C is recommended rather than immediately implementing Option A or B.

Reasons:

1. It has already been confirmed that `final_publication_gate` is on the production path and must be prioritized for remediation.
2. Neither `record_forget` nor `install_fence` has production call sites. There is no need to treat them as having the same urgency as production logical issuance paths.
3. The local sequences in `forget_memory` and `forget_version` currently do not enter BMCP wire, idempotency keys, or receipts, but their names and return semantics still create logical authority ambiguity.
4. Type isolation can preserve local physical persistence capabilities while eliminating unauthorized logical authority semantics.
5. Option C balances the current Owner decision, production facts, and historical append-only data compatibility.

**Important boundary: Option C is the recommended direction for review, not an automatic exemption from Owner Decision 4.**

If the Owner does not approve explicitly narrowing the definition of local-only physical sequences, the portions of Option C that retain local increments must revert to Option A.

### 6.2 Three Preconditions

**Precondition 1: The Owner Explicitly Approves the Authority Boundary**

The Owner must confirm in writing:

- D retains sole issuance authority for logical Fence/Cursor values.
- Whether local physical bookkeeping sequences may independently increment.
- Whether `protocol_sequence` in `final_publication_gate` is a D logical authority field.
- Local-only fields must not enter cross-service authority protocols.

Until this decision is completed, Option C must not be declared compliant with the current Decision 4.

**Precondition 2: Complete the Production Field Propagation Audit**

A repository-wide propagation audit must be completed for the following fields:

- `fence_sequence`
- `fence_seq`
- `fence_generation`
- `protocol_sequence`
- `forget_fence_generation_high_water`
- `commit_cursor`
- `authoritative_fence`

At a minimum, the audit must cover:

- Rust types and function parameters.
- SQLite schemas and persistence.
- BMCP wire encoding and decoding.
- Publication receipts.
- Restore gates.
- Cross-process, cross-replica, and recovery/replay paths.

In particular, it must be demonstrated that no hidden consumer of `final_publication_gate` interprets `protocol_sequence` as a D authority value.

**Precondition 3: Complete the Historical Data Compatibility Design**

A verifiable migration plan must be provided:

- Historical local sequences must not masquerade as D-issued values.
- append-only data must not be silently overwritten.
- New and historical data must be distinguishable.
- Recovery flows must recognize legacy/local data.
- Migration failures must be safely recoverable without creating dual authority.

---

## 7. Q1: Should `issuer == "D"` Be Upgraded to an Unforgeable Proof?

### 7.1 Current Problem

Current implementation:

```rust
pub const D_AUTHORITY_ISSUER: &str = "D";
```

Validation:

```rust
if projection.issuer != D_AUTHORITY_ISSUER {
    return Err(AuthoritativeFenceError::NonAuthoritativeIssuer(
        "projection was not issued by D",
    ));
}
```

This proves only that the caller-provided string equals `"D"`.

It does not prove:

- That the projection was actually produced by D.
- That generation and cursor were not modified by the caller.
- That the namespace and target were not replaced.
- That the issuance value is bound to the request context.
- That the same credential has not been reused for another operation.

Therefore, the current `issuer` validation cannot be described as D identity authentication or issuance-source verification.

### 7.2 Recommendation: Upgrade to Verifiable Issuance Credentials

Recommended: asymmetric digital signatures.

A proposed definition:

```rust
pub struct DAuthorityCredential {
    pub issuer_id: String,
    pub key_id: String,
    pub credential_type: CredentialType,
    pub signature: Vec<u8>,
}

pub struct SignedAuthoritativeFence {
    pub projection: AuthoritativeFenceProjection,
    pub credential: DAuthorityCredential,
}
```

The signature must cover the complete, canonically serialized authoritative payload, including at least:

| Signed Field | Purpose |
|---|---|
| `issuer_id` | Identifies D |
| `key_id` | Selects the trusted public key |
| `namespace_key` | Prevents cross-namespace replay |
| `target_kind` | Prevents target type substitution |
| `target_id` | Prevents target substitution |
| `d_fence_generation` | Protects the logical generation |
| `d_commit_cursor` | Protects the logical cursor |
| `i_permission_epoch` | Protects the permission epoch |
| `reason_digest` | Protects the Forget reason digest |
| `operation_id` | Binds the credential to an idempotent operation |
| `issued_at` / `expires_at` | Restricts credential validity; the specific policy remains to be determined `[待实测校准]` |

An asymmetric signing algorithm such as Ed25519 may be selected. The specific algorithm and dependency version require repository compatibility assessment.

### 7.3 Reuse Existing Implementations

It is not recommended to establish a new trusted issuer registry unrelated to the existing Authorization system.

Prioritize evaluating:

- `crates/memory-authorization/src/issuer_trust.rs`
- `TrustedIssuer`
- `CredentialType`
- `TrustedKey`
- `IssuerTrustRegistry::register_issuer`

The recommended verification chain:

```text
D
 |
 | Sign(authoritative payload)
 v
SignedAuthoritativeFence
 |
 v
Storage / Compiler
 |
 | issuer_id + key_id lookup
 v
IssuerTrustRegistry
 |
 | signature verification
 v
Payload binding validation
 |
 v
Persist exact D-issued values
```

The existing comparison between `issuer_id` and claim context in `payload_binding.rs` can serve as a foundation for context binding, but cannot replace cryptographic signatures.

### 7.4 Minimum Viable Implementation

There is no need to introduce a complex certificate chain in the first phase.

Recommended approach:

1. D holds the private key, while Storage and Compiler hold only trusted public keys.
2. Register D's `TrustedIssuer` through `IssuerTrustRegistry`.
3. Each issuance credential carries `issuer_id`, `key_id`, `credential_type`, and a signature.
4. The signature covers the complete canonicalized projection.
5. `apply_projection` and `apply_target_projection` verify the signature before writing.
6. When reading persisted data, verify the credentials again instead of checking only the issuer string in the database.
7. Support public key rotation and verification using historical keys.
8. Historical records without signatures remain classified as legacy/unverified and must not be upgraded automatically.

### 7.5 Comparison of HMAC and Digital Signatures

| Dimension | HMAC | Asymmetric Digital Signature |
|---|---|---|
| Key held by D | Shared secret | Private key |
| Key held by Storage | Shared secret | Public key |
| Can Storage forge a D signature? | Yes, because it holds the shared secret | It cannot directly forge one |
| Cross-service trust boundary | Weaker | Stronger |
| Key management | Requires shared secret distribution | Requires public key registration and rotation |
| Implementation Complexity | Lower | Medium |
| Applicable Scenario | Fully controlled services sharing a secret | Architectures that explicitly separate issuers from verifiers |

**Digital signatures are recommended over HMAC.**

The reason is that Storage must be prevented from becoming an issuer. With HMAC, Storage also holds the secret required to generate valid signatures for verification, weakening the separation of issuance and verification privileges.

### 7.6 Quantified Cost

| Work Item | Estimate |
|---|---:|
| Reuse `IssuerTrustRegistry` | 1–2 person-days `[待实测校准]` |
| Credential Type and Signed Payload Design | 1–2 person-days `[待实测校准]` |
| D Signing and Storage Verification Integration | 2–4 person-days `[待实测校准]` |
| Historical Records Without Credentials | 1–3 person-days `[待实测校准]` |
| Key Rotation and Negative Tests | 1–2 person-days `[待实测校准]` |
| **Total** | **6–13 person-days `[待实测校准]`** |

### 7.7 Q1 Proposed Question and Pending Decision

**Question for the Owner:**

Should `issuer == "D"` be upgraded from a string-based identity declaration to an unforgeable issuance proof based on trusted keys?

Recommended approach:

- Retain `issuer_id` as the identity identifier.
- Use `IssuerTrustRegistry` as the trust-root registration mechanism.
- Use `TrustedKey` for public key verification.
- Use asymmetric digital signatures to protect the complete authoritative payload.
- Keep historical records without signatures classified as legacy/unverified.

This does not require every Storage record to immediately carry new signature fields. It requires every newly generated D-authoritative Fence/Cursor to have a verifiable issuance origin.

---

## 8. Q2: New Mirror Documents Rejected by `check_bilingual_docs.py`

### 8.1 Corrected diagnosis

The earlier proposal to add `docs` to `check_bilingual_docs.py`'s `NORMATIVE_ROOTS` is incorrect.

`check_document_management.py` imports that tuple, appends `docs/en` and `docs/zh-CN`, and uses the result for recursive metadata scanning. DM-14 then removes those two mirror roots before comparing the enforced roots with the registry's `governed:` list.

Consequently, adding `docs` would have three effects:

1. `docs` would enter DM-14's `enforced` set, so `00-governance/document-scope-registry.yaml` would need a matching `governed:` entry for `docs`.
2. The document-management scan would recursively scan the entire `docs/` tree and require metadata, including content currently classified under the `docs` backlog.
3. Because `docs` would be in `check_bilingual_docs.py`'s `NORMATIVE_ROOTS`, changed Markdown files under `docs/` would become `normative_changes`, triggering the PR-body manifest requirement and normative counterpart pairing.

That is not a minimal mirror-registration change. It changes the governance scope of the entire `docs/` tree.

### 8.2 Path A: Register only the two mirror roots

The minimal `NORMATIVE_ROOTS` change is to add exactly these two entries to `scripts/check_bilingual_docs.py`:

```python
"docs/en",
"docs/zh-CN",
```

Do **not** add `docs`.

The corresponding `scripts/check_document_management.py` composition should deduplicate the imported roots and the two runtime mirror roots:

```python
NORMATIVE_ROOTS = tuple(sorted(
    set(_BILINGUAL_ROOTS) | {"docs/en", "docs/zh-CN"}
))
```

This avoids scanning either mirror tree twice after the two roots are added to `_BILINGUAL_ROOTS`.

**Registry change: none.** Keep `00-governance/document-scope-registry.yaml` unchanged: `docs` remains under its existing `backlog` entry, and neither `docs/en` nor `docs/zh-CN` is added to `governed:`.

This is consistent with the existing DM-14 implementation:

```python
enforced = set(NORMATIVE_ROOTS) - {"docs/en", "docs/zh-CN"}
```

After the change, `enforced` still equals the imported bilingual roots with the two mirror roots excluded. Therefore:

| Question | Result |
|---|---|
| Does DM-14 `declared == enforced` remain valid? | Yes, provided the existing `governed:` list is otherwise unchanged |
| Does the whole `docs/` tree enter metadata scanning? | No |
| Are `docs/en` and `docs/zh-CN` recursively metadata-scanned? | Yes; they already enter `check_document_management.py` through its runtime append |
| Do mirror Markdown changes become `normative_changes`? | Yes |
| Does that trigger the PR-body manifest requirement? | Yes, unless the PR supplies `BILINGUAL-MANIFEST: COMPLETE` or an approved exception |
| Does that trigger counterpart pairing? | Yes; `check_normative_pairing(...)` applies to those changed mirror Markdown files |

This route removes the raw checker's `outside NORMATIVE_ROOTS` rejection, but it deliberately makes the mirror roots part of the bilingual normative-change workflow. It does not avoid the manifest or pairing obligations.

### 8.3 Path B: Keep the existing registry and normative scope unchanged

If the intent is only to make the new mirror files visible to a separate mirror-drift check, without declaring them normative sources, do not add either mirror root to `NORMATIVE_ROOTS`.

Instead, introduce a separately named mirror scope in `scripts/check_bilingual_docs.py`, for example:

```python
MIRROR_ROOTS = ("docs/en", "docs/zh-CN")
```

Use `MIRROR_ROOTS` to recognize permitted mirror paths and validate the intended mirror relationship, while keeping the existing `NORMATIVE_ROOTS` classification unchanged.

Under this design:

- `check_document_management.py` continues to append and recursively scan `docs/en` and `docs/zh-CN` for metadata.
- DM-14 continues comparing the existing `governed:` list against the existing normative roots.
- `docs` remains a backlog root; no whole-tree metadata-scope expansion occurs.
- Mirror Markdown files are not automatically added to `normative_changes`, so they do not acquire the normative PR-body manifest requirement merely by being mirror files.
- Any counterpart or parity requirement must be explicitly implemented as a mirror-specific rule, rather than inherited implicitly from `check_normative_pairing(...)`.

This is a separate governance model, not an equivalent way to register the mirrors as normative roots. Its exact parity policy and failure behavior require approval before implementation.

### 8.4 Path C: Separate normative-source governance from mirror synchronization

If the desired policy is to keep mirror files outside normative-source scope while still requiring synchronization, adopt a dedicated mirror synchronization gate.

Required changes:

1. `scripts/check_bilingual_docs.py`
   - Keep `NORMATIVE_ROOTS` unchanged.
   - Recognize `docs/en` and `docs/zh-CN` as a separate mirror scope.
   - Exclude mirror-only changes from `normative_changes`.
   - Add explicit mirror synchronization validation with independently defined rules and diagnostics.
2. `scripts/check_document_management.py`
   - Keep the existing runtime addition of `docs/en` and `docs/zh-CN`.
   - Keep the DM-14 exclusion of those roots.
   - Do not add `docs` to the normative roots or to the registry's `governed:` list.
3. `00-governance/document-scope-registry.yaml`
   - Keep `docs` under its current `backlog` classification.
   - Do not promote `docs` or either mirror directory into `governed:` as part of this change.
   - If the registry needs to describe mirror synchronization as a distinct scope, add a separately defined mirror-scope entry only after the registry schema and DM-14 validation are deliberately extended to support it. `[待实测校准]`
4. `.github/workflows/gates.yml` and the relevant CI gate or ratchet configuration
   - Add or wire the dedicated mirror synchronization check.
   - Establish its baseline and failure semantics independently of the existing bilingual full-scan ratchet. `[待实测校准]`

**Approval required:** the repository's architecture Owner must approve the distinction between normative-source authority and mirror synchronization obligations. The documentation-governance owner must approve the mirror policy and registry representation; the CI/gate owner must approve the workflow and baseline changes. These approvals are required because this route changes governance semantics rather than merely correcting a root-list omission.

### 8.5 Recommendation

Choose based on the intended policy:

- If `docs/en` and `docs/zh-CN` are intended to participate in the existing normative bilingual workflow, use **Path A**: add exactly those two roots to `scripts/check_bilingual_docs.py`, deduplicate the composition in `check_document_management.py`, and leave the registry unchanged. Accept the manifest and counterpart-pairing obligations.
- If mirror synchronization is intended to be governed independently of normative-source changes, choose **Path C**. Do not add `docs`, `docs/en`, or `docs/zh-CN` to `NORMATIVE_ROOTS` merely to suppress the raw checker's current error. Define and approve the separate mirror gate first.

Path A is the smallest code change. Path C is the appropriate governance design if the project explicitly does not want mirror-only changes to trigger normative PR-body declarations and pairing requirements. The choice between these policies requires Owner approval. `[待实测校准]`

### 8.6 Measured evidence

The following results were measured on the local branch `docs/m20-fence-remediation-options`, against `origin/main`:

| Check | Measured result | Implication |
|---|---|---|
| `python scripts/check_bilingual_docs.py` | Exit 1 | Two `::error::` entries report `docs/en/...` and `docs/zh-CN/...` as `new Markdown file is outside NORMATIVE_ROOTS`. |
| Same raw checker | Additional manifest error | `Normative source files changed but PR body lacks 'BILINGUAL-MANIFEST: COMPLETE'`; the root `10-storage-consistency/...` file is already under `NORMATIVE_ROOTS`. |
| `python scripts/ci/gate_ratchet.py --baseline-id bilingual-docs --baseline scripts/ci/baselines/bilingual-docs.txt --baseline-ref origin/main --format paths --command "python scripts/check_bilingual_docs_full.py"` | Exit 0; `base=76 candidate=76 added=0 removed=0 current=76 regressions=0` | The passing ratchet runs `check_bilingual_docs_full.py`, not the raw `check_bilingual_docs.py`. |
| `.github/workflows/gates.yml`, "Ratchet the GOV-DOC-001 full scan" | Uses `check_bilingual_docs_full.py` | The CI ratchet result does not demonstrate that the raw checker passes. |
| Current registry classification | `docs` is `backlog`, with a `documents` count and `kind: not-yet-migrated` rationale | Promoting `docs` to a normative root would change the existing scope classification. |
| Current mirror handling | `docs/en` and `docs/zh-CN` are described as governed mirrors and appended at runtime by `check_document_management.py` | The mirrors are metadata-scanned without being entries in `check_bilingual_docs.py`'s current `NORMATIVE_ROOTS`. |
| `python scripts/check_document_management.py --require-changed <base>` | Fails two pre-existing checks on `origin/main` | Both concern `14-ai-development/work-items/AID-2026-822/prompt-v1.md`: `role: prompt-snapshot` and `approval_scope.type: Not-Applicable` are outside the accepted enumerations. This is unrelated to the mirror-root change. |

Shape-3 note: the rows above were measured while this change still carried `docs/en` and `docs/zh-CN` mirrors. After switching to the Shape-3 side-by-side pair (`fence-authority-remediation-options.md` + `fence-authority-remediation-options.en.md`), the same raw checker exits 0 with `2 changed paths inspected`, because both files sit inside `10-storage-consistency/` and pair through `side_by_side_partner`. The `docs/` mirror layout is therefore not required to land a governed document; the `outside_root_additions` rule and DM-12's `docs/en`-only `en` field are a structural deadlock for any new mirrored document. Neither Path A nor Path C has been executed; only their static code consequences were read.

---

## 9. Summary of Pending Owner Decisions

| ID | Question | Recommended Direction | Status Before Decision |
|---|---|---|---|
| D-AUTH-01 | Should D retain sole logical Fence/Cursor issuance authority? | Retain | Pending confirmation |
| D-AUTH-02 | Should local-only physical bookkeeping sequences be allowed to increment? | Explicit approval is required for Option C | Pending confirmation |
| D-AUTH-03 | Must `final_publication_gate` switch to D-issued protocol values? | Yes, prioritize tightening | Pending confirmation |
| D-AUTH-04 | How should historical local sequences be identified? | Preserve append-only and mark as legacy/local | Pending confirmation |
| D-AUTH-05 | Should `issuer == "D"` be upgraded to an unforgeable proof? | Yes, prioritize asymmetric signatures | Pending confirmation |
| DOC-01 | How should the `docs/en` and `docs/zh-CN` mirrors be governed? | Path A: register only the two mirror roots; Path C if mirror sync must be governed separately | Pending confirmation |

---

## 10. Final Review Opinion

The current code cannot prove that D is the sole issuer of logical Fence/Cursor values.

The problem has expanded from local Storage allocation to the Admission production publication path. Furthermore, the existing `issuer == "D"` check validates only a string and cannot prove issuance identity.

The recommended governance direction is:

1. Use Option C as the preferred review proposal, but do not declare compliance with Decision 4 before Owner approval.
2. Prioritize remediation of `final_publication_gate` and eliminate the semantic conflation between its local `protocol_sequence` and logical authority fields.
3. Separate the historical local sequences in `forget_memory` and `forget_version` from D authority Fence types.
4. Explicitly define `record_forget` and `install_fence`, which have zero production call sites, as local-only or deprecated.
5. Upgrade `issuer == "D"` to cryptographic issuance verification based on `IssuerTrustRegistry`.
6. Preserve historical data's append-only property; do not fabricate D signatures or falsify historical authority origins.
7. For bilingual documentation checks, adopt Q2 Path A (register only `docs/en` and `docs/zh-CN`, never `docs`) or Q2 Path C (a separate mirror gate); the Owner must pick one.

**The conclusions in this review are architectural proposals only. They do not authorize code changes, nor do they modify or waive Owner Decision 4.**

---

## Appendix A. Forensic evidence recorded for this review (measured)

All line numbers below are measured at commit `5a7e9f969e` unless stated otherwise. They differ slightly from the audit matrix, which was taken at `1a271c6e1ba8e23e55c02186e3825ae315fde7aa`.

### A.1 The five issuance sites

| # | Site | Code fact | Production reachability (measured) | Matrix verdict |
|---|---|---|---|---|
| 1 | `memory-storage-sqlite/src/lib.rs:1098` (`forget_memory`) | `Self::next_fence_sequence(&tx)?` then return `Ok(sequence)` at `:1124` | Reachable: `brain-cli run_forget` → `MemoryStore::forget_memory` → `SqliteMemoryStorage::forget_memory` | VIOLATION |
| 2 | `memory-storage-sqlite/src/lib.rs:1194` (`forget_version`) | Same allocator, return after commit | Reachable through `brain-cli run_forget --forget-version` | VIOLATION |
| 3 | `memory-event-store-sqlite/src/forget_fence.rs:125-150` (`record_forget`) | `SELECT next_seq FROM fence_meta` → `UPDATE fence_meta SET next_seq=?1` → `Ok(next)` | **No production caller**: only the crate's own tests and `tests/forget_fence*.rs` reference `record_forget` | VIOLATION |
| 4 | `memory-compiler/src/admission.rs:930-939` (`install_fence`) | `fence_generation + 1`, `protocol_sequence + 1`, persisted and returned | **No production caller**: only `admission.rs` internal tests | VIOLATION |
| 5 | `memory-compiler/src/admission.rs:1018-1040` (`final_publication_gate`) | `let next_sequence = meta.protocol_sequence + 1;` → written into `PublicationReceipt.protocol_sequence` and persisted | **Reachable on the production publication path**: `memory-compiler/src/lib.rs:788-822` calls `observe_fence()` then `final_publication_gate()` on every publication | **Not recorded by the matrix (gap found while preparing this document)** |

`fence_meta` schema: `fence_seq INTEGER NOT NULL UNIQUE CHECK(fence_seq > 0)`, `next_seq INTEGER NOT NULL CHECK(next_seq > 0)`, `INSERT OR IGNORE … VALUES(1,1)`; the fence database is documented at `forget_fence.rs:1-5` as outside event-store backup/recovery.

### A.2 The `issuer` check (string equality only)

| Site | Code | What it proves |
|---|---|---|
| `memory-event-store-sqlite/src/authoritative_fence.rs:58` | `pub const D_AUTHORITY_ISSUER: &str = "D";` | Nothing by itself |
| `:252` (`apply_projection`) | `if projection.issuer != D_AUTHORITY_ISSUER { NonAuthoritativeIssuer }` | Only that the caller-supplied string equals `"D"` |
| `:299` (stored row re-check, namespace) | Same comparison against the stored column | Re-reads the same unauthenticated string |
| `:427` (`apply_target_projection`) | Same comparison | Same |
| `:475` (stored row re-check, target) | Same comparison | Same |
| `memory-storage-sqlite/src/authoritative_fence.rs:20-29,38-58` | `AuthoritativeCanonicalFence` has **no issuer field**; the table has **no issuer column** | The canonical storage path does not even carry an issuer claim; it validates digest, three positive values, target/memory identity and watermark non-regression only |

Both projection structs expose `pub issuer: String`, so any caller can construct a literal with `issuer: "D".to_owned()`.

### A.3 Where the issued values flow

| Value | Production consumer | Enters BMCP wire / idempotency key / receipt? |
|---|---|---|
| `forget_memory` / `forget_version` → `i64` | `MemoryStore::forget_memory`/`forget_version` (`memory-store/src/lib.rs:185-208`, pure delegation) → `brain-cli::run_forget` (`main.rs:984-1008`) which only `println!`s it | **No.** Persisted as the `canonical_forget_fences.fence_sequence` uniqueness/monotonic column; the only other reader is `is_fenced` (`lib.rs:170-185`) which tests existence, not magnitude |
| `record_forget` → `i64` | None in production | No. `load_fences` (`forget_fence.rs:225-258`) only checks `seq < next` and namespace uniqueness; the restore gate compares namespace sets |
| `install_fence` → `FenceInstallReceipt` | None in production | No |
| `final_publication_gate` → `PublicationReceipt` | `memory-compiler/src/lib.rs:819-825` consumes only `receipt.visible`; the full receipt is persisted in `publication_receipts.receipt_json` | `protocol_sequence` exists in `bmcp-protocol` only as a specification field name (`forget_fence_generation_high_water`), with no binding implementation found |
| `apply_authoritative_forget_fence` → `CanonicalAuthorityWatermarks` | `brain-cli run_forget_authoritative` (`main.rs:1102-1117`) prints the watermark | No |
| `AuthoritativeFenceProjection` | `brain-cli run_restore_authoritative` (`main.rs:1167-1199`) builds it from the `D_AUTHORITY_ISSUER` constant plus operator-supplied generation/epoch; `memory-compiler/src/authoritative_fence.rs:80-130` consumes it for scope suppression | Partially: it feeds the restore gate |

Consequence for every option: the external consumption surface of the four issued values is narrow (stdout, one local SQLite column, one in-process boolean), but the persisted columns are append-only monotonic sources, so every option must handle already-written values.

### A.4 Pre-existing trusted-issuer material in the repository

- `crates/memory-authorization/src/issuer_trust.rs`: `TrustedIssuer { issuer_id, credential_type, trusted_keys }`, `IssuerTrustRegistry::register_issuer`, `CredentialType`, `TrustedKey`.
- `crates/memory-domain/src/canonical_commit.rs:15`: `DEV_BASELINE_ISSUER = "d-owner-proxy/dev-baseline-v1"`, validated against an allowlist rather than merely being non-empty.
- `crates/memory-authorization/src/payload_binding.rs:96`: `issuer_id` compared against claim context (still string-level binding, not a signature).

Owner Decision 4 source text: `14-ai-development/work-items/AID-2026-707/prompt-v1.md:84-91`.
