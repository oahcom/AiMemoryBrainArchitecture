---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Language mirror updated under Issue #477 (PR #3972): removed stale §9 hardcoded test-count and empty-dependency claims (pure-architecture repository holds no crates/** tree; build/test/dependency facts belong to external implementation repositories) and added GOV-DOC-002 frontmatter. No separate root file exists under 04-memory-compiler/ at this PR base; independent semantic review and CI remain pending."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "Memory Compiler Stage Contract (bilingual mirror)"
    canonical_scope_id: "memory-compiler/compiler-stage-contract"
    canonical_scope_keywords:
      - memory-compiler
      - compiler-stage
      - contract
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: NO_AUTHORITATIVE_SOURCE
    source_absence_reason: "No separate root file exists at 04-memory-compiler/compiler-stage-contract.md on this PR base; per DM-12 this bilingual mirror pair is recorded as a closed source-less group linked to its language counterpart."
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/compiler-stage-contract.md"
---

<!-- Target: docs/en/04-memory-compiler/compiler-stage-contract.md | Insert: new standalone compiler-stage contract; no modification to existing contracts. -->

# Memory Compiler Stage Contract

**Work Item:** GAP-01-COMPILER-CORE-001  
**Owner:** E — Memory Compiler Architect  
**Baseline:** `360d88c99a47018ce78b870379be3ee43841a837`  
**Status:** CANDIDATE implementation contract; implementation conformance required.

## 1. Authority and boundaries

The Memory Compiler MUST transform durably accepted Events into staged derivatives with explicit provenance.

The Compiler MUST NOT declare Canonical Truth, authorize Forget, approve schemas, approve public APIs, or independently advance Storage visibility.

The following distinctions are mandatory:

- Accepted MUST NOT imply Compiled.
- Compiled MUST NOT imply Canonical.
- Staged MUST NOT imply Published.
- PublicationParticipant Admission MUST NOT imply successful Producer Admission.
- Producer Admission MUST NOT substitute for PublicationParticipant Admission.
- `DECIDED FOR CONVERGENCE` MUST NOT be interpreted as `ACCEPTED`.

The existing Event Store Contract remains authoritative for Accepted Receipt, idempotency identity and compile-intent persistence.

The existing Extraction and Normalization contract §19.1 and §19.2 remains authoritative for publication ordering.

## 2. Stage inventory

| Order | Stage | Input | Output |
|---|---|---|---|
| 1 | Ingestion | Accepted Event, Receipt, durable intent | Ingested Event |
| 2 | Extraction | Ingested Event, immutable payload | Extraction IR |
| 3 | Normalization | Extraction IR | Normalized IR |
| 4 | Staging | Normalized IR, lineage, dependency registration | `STAGED_PRIVATE` derivative plus its `PREPARED_HIDDEN` publication tuple (equivalent to `PREPARE_HIDDEN`) |
| 5 | Publication Gate | Staged derivative, authoritative admission evidence | Publication disposition |

Every stage MUST have:

1. An immutable logical identity.
2. Explicit typed input and output.
3. A deterministic parameter digest.
4. Structured provenance.
5. An explicit failure classification.
6. An idempotent retry identity.
7. A recoverable execution state.

## 3. Shared provenance contract

Every stage output MUST carry:

| Field | Requirement |
|---|---|
| `source_event_id` | Exact immutable source Event identity |
| `source_payload_digest` | Exact accepted source digest |
| `stage_output_id` | Immutable stage output identity |
| `upstream_outputs` | Exact upstream output identities |
| `compiler_version` | Pinned compiler implementation version |
| `parameter_digest` | Digest of the exact stage parameters |
| `stage_name` | Exact producing stage |
| `attempt_generation` | Worker attempt generation |

Provenance MUST be structured data.

A stage MUST NOT replace an upstream identity with a display string, inferred identity, or mutable reference.

Changing source digest, compiler version, or effective stage parameters MUST create a distinct logical output identity.

Retrying identical inputs with identical parameters MUST preserve the logical stage identity.

## 4. Stage contracts

### 4.1 Ingestion

**Input**

- Durable Accepted Event.
- Original Accepted Receipt.
- Exact source payload reference and digest.
- Durable compile-intent record.

**Output**

- Immutable `IngestedEvent`.
- Source lineage.
- Original receipt identity.

**Preconditions**

- Event acceptance MUST be durable.
- Compile intent MUST be durably recorded.
- Scope authorization MUST precede receipt replay.
- Source authorization MUST be checked before payload dereference.

**Failure semantics**

- Missing receipt: `REJECTED`.
- Missing compile intent: `BLOCKED`.
- Payload digest mismatch: `FAILED`.
- Unknown authorization: fail closed.
- Duplicate accepted Event: return the existing logical ingestion result.

**Idempotency**

The ingestion identity MUST derive from the accepted Event identity and source digest.

**Reentrancy**

Ingestion MAY be re-entered after crash recovery. Re-entry MUST NOT create a second Accepted Receipt or compile intent.

### 4.2 Extraction

**Input**

- `IngestedEvent`.
- Immutable payload.
- Extraction parameter set.
- Current authorization evidence.

**Output**

- `ExtractionIR`.
- Source spans and source locators.
- Extraction method receipt.
- Provenance.

**Preconditions**

- Ingestion MUST be complete.
- Payload integrity MUST be verified against the accepted digest.
- Source authorization MUST be current.
- Scope MUST be preserved.
- Current Forget Fence MUST be evaluated.

**Failure semantics**

- Invalid source span: `FAILED`.
- Unsupported modality: `REJECTED`.
- Ambiguous content: preserve ambiguity in the IR.
- Model unavailable: `RETRYABLE`.
- Unknown policy or Fence state: fail closed.

**Idempotency**

Extraction identity MUST derive from Event identity, source version, digest, Scope, parser version, model version and policy version.

**Reentrancy**

The same extraction identity MUST return the same durable result or resume the same incomplete attempt.

Partial parser failure MUST NOT silently promote incomplete content to complete extraction.

### 4.3 Normalization

**Input**

- `ExtractionIR`.
- Explicit normalization parameters.
- Upstream provenance.

**Output**

- `NormalizedIR`.
- Normalized temporal and textual representations.
- Unresolved ambiguity records.
- Provenance.

**Preconditions**

- Extraction MUST be complete.
- Every normalized element MUST retain its source lineage.
- Scope and epistemic distinctions MUST be preserved.
- Normalization MUST NOT invent canonical identity.

**Failure semantics**

- Invalid transformation: `FAILED`.
- Unresolvable temporal value: preserve `UNKNOWN`.
- Ambiguous entity: preserve ambiguity.
- Unsupported semantic conversion: `REJECTED`.

**Idempotency**

The same IR and parameter digest MUST produce the same logical normalized output.

**Reentrancy**

Normalization MUST be restartable without changing upstream Extraction IR.

### 4.4 Staging

**Input**

- `NormalizedIR`.
- Complete direct and transitive dependency set.
- Provenance.
- Successful Producer Admission evidence.
- Authoritative canonical commit references when available.

**Output**

- Immutable staged derivative.
- Complete lineage registration.
- Dependency registration identity.
- Publication tuple identity.
- Derivative state `STAGED_PRIVATE`; the publication tuple is `PREPARED_HIDDEN` (equivalent to `PREPARE_HIDDEN`) and is confirmed at the Publication Gate.

**Preconditions**

- Producer Admission MUST have succeeded.
- The exact Producer participant MUST be durably recorded.
- `DependencyClosurePersisted(P)` MUST equal TRUE.
- The exact dependency closure MUST NOT be narrowed.
- D canonical commits MUST satisfy §19.1 ordering.
- Storage MUST durably persist the exact publication tuple as `PREPARED_HIDDEN`.

**Failure semantics**

- Incomplete dependency closure: `BLOCKED`.
- Missing Producer Admission: `REJECTED`.
- Missing canonical commit: `BLOCKED`.
- Storage preparation failure: `FAILED`.
- Unknown dependency persistence: fail closed.

**Idempotency**

Staging MUST use the exact operation identity and immutable upstream lineage.

A retry MUST NOT create an alternative publication identity for an already terminally rejected operation.

**Reentrancy**

Staging MUST resume the original staged identity after crash recovery.

**Visibility**

A staged derivative MUST remain invisible until:

1. Complete lineage is durably registered.
2. Complete dependency closure is durably registered.
3. Required canonical commits are confirmed.
4. Exact Storage tuple is durably `PREPARED_HIDDEN`.
5. PublicationParticipant Admission succeeds.
6. Protected visibility processing authorizes advancement.

`PREPARED_HIDDEN` MUST use the existing §19.2 meaning. No independent staged visibility state is introduced.

### 4.5 Publication Gate

**Input**

- Exact staged derivative.
- Exact publication tuple.
- PublicationParticipant identity.
- Current Forget Fence evidence.
- Authoritative Storage preparation evidence.
- Canonical commit evidence.

**Output**

One of:

- `PUBLISHED`
- `SUPPRESSED`
- `BLOCKED`
- `FAILED`

**Preconditions**

- The exact staged identity MUST be verified.
- Successful Producer Admission MUST be independently verified.
- Successful PublicationParticipant Admission MUST be independently verified.
- Storage MUST confirm the exact `PREPARED_HIDDEN` tuple.
- Dependency closure MUST remain complete.
- Current protected visibility authorization MUST be established.

**Failure semantics**

- Second-stage Admission rejected: `SUPPRESSED`.
- Missing evidence: `BLOCKED`.
- Conflicting evidence: fail closed.
- Unknown Fence: `BLOCKED`.
- Stale worker generation: `SUPPRESSED`.
- Storage visibility advancement failure: preserve hidden state or recover the authoritative terminal disposition.

**Idempotency**

Publication MUST be idempotent for the exact publication identity.

A retry MUST NOT turn a rejected PublicationParticipant Admission into successful Admission.

**Reentrancy**

Publication recovery MUST consult authoritative terminal evidence. It MUST NOT reconstruct authorization from worker-local state.

## 5. Publication ordering

The following order is mandatory:

1. Resolve I authorization and Scope.
2. D Forget Fence evaluation and Producer Admission.
3. Durable complete dependency registration.
4. Private immutable E staging.
5. D ClaimRevision/FactRevision canonical commit.
6. Recoverable association of canonical revisions, dependency registration and Publication Intent.
7. E publication preparation.
8. Storage protected visibility advancement after required records are confirmed.
9. G ContextVersion commit using exact immutable canonical revision references.
10. Logical completion.

The additional PublicationParticipant Admission order in §19.2 MUST be preserved:

1. Producer Admission and durable participant recording.
2. Dependency closure registration.
3. D canonical commit.
4. Storage durable `PREPARED_HIDDEN` tuple.
5. PublicationParticipant Admission.
6. Protected visibility processing.

The two admission operations MUST remain distinct.

The ForgetFence/Admission ordering anchor and per-BrainAuthorityRef serialization anchor MUST refer to the same authoritative ordering anchor.

## 6. Execution and recovery state mapping

This section adds no transition. The single normative state machine is `compiler-state-and-producer-admission.md` §2; the labels below are this document's local execution vocabulary mapped onto it.

| Local label | Canonical state (§2) | Rule |
|---|---|---|
| `PENDING` | `QUEUED` | Registered intent awaiting dispatch; a retry re-enters `RETRY_QUEUED`, which is not a new state |
| `LEASED` | `LEASED` | Attempt/lease identity must correlate to the registered work |
| `RUNNING` | `RUNNING` | Stage execution; progress is telemetry, not barrier completion |
| `STAGED` | `STAGED_PRIVATE` | Immutable staged bytes; private and non-queryable |
| `PREPARED_HIDDEN` | `PREPARE_HIDDEN` | The same state under the Storage-side label: `PREPARED_HIDDEN` is equivalent to `PREPARE_HIDDEN` and is not an independent visibility state |
| `PUBLICATION_ADMISSION` | `DECISION_PENDING` → `COMMIT_DECIDED` → `OWNER_COMMIT_PENDING` | Covers coordinator decision, owner commit and receipt readback |
| `PUBLISHED` | `PUBLISHED` | Requires participant commits plus matching durable PublicationReceipt readback |
| `SUPPRESSED` | `SUPPRESSED_QUARANTINED` | Nonterminal until durable no-future-publication proof and D acceptance |
| `REJECTED` | `REJECTED` | Pre-acceptance admission denial only; no Accepted receipt. A permanent rejection after acceptance maps to `SUPPRESSED_QUARANTINED` and is terminal only after durable no-future-publication proof and D acceptance |
| `BLOCKED` (dependency or canonical-commit evidence missing) | `DEPENDENCY_REGISTRATION_PENDING` / `DEPENDENCIES_COMPLETE` | Still private; complete or reconcile registration before the gate |
| `BLOCKED` (commit outcome unknown) | `UNKNOWN_RECONCILIATION` | Recoverable; MUST NOT be treated as terminal success |
| `FAILED` | `RETRY_QUEUED` / `DLQ_PARKED` | Nonterminal while replay or publication remains possible |

Only `TERMINAL` in §2 is terminal. `PUBLISHED`, `SUPPRESSED` and `FAILED` are local dispositions here; they acquire terminality only through the §2 evidence predicate and D acceptance.

### 6.1 Retry

- Retryable failure MUST return to `RETRY_QUEUED` (local label `PENDING`).
- Retry MUST preserve the logical stage identity.
- Retry MUST increment attempt generation.
- A terminally suppressed publication MUST NOT be retried into publication success under the same identity.
- An independently authorized operation MUST receive a new operation identity.

### 6.2 Lease

- A worker MUST hold a valid lease before stage execution.
- Lease ownership MUST identify worker, operation and generation.
- Lease expiration MUST make the previous generation ineligible for publication.
- Lease renewal MUST NOT change logical output identity.
- Concurrent lease acquisition MUST be serialized by the authoritative lease provider.

### 6.3 Crash recovery

- A completed stage MUST have a durable result and recoverable next-stage intent.
- Recovery MUST identify the last durable stage result.
- Recovery MUST resume from that result rather than repeating an externally visible effect.
- Unknown commit outcome MUST remain unresolved.
- Recovery MUST use the original operation identity.
- Recovery MUST re-check authorization and Forget Fence before sensitive processing.

### 6.4 Late-worker suppression

A worker whose lease generation is stale MUST NOT publish.

A late worker MUST NOT:

- Overwrite a newer stage result.
- Replace a terminal disposition.
- Restore a suppressed derivative.
- Advance a Storage tuple.
- Convert `PREPARED_HIDDEN` into visible state.
- Reuse a rejected PublicationParticipant identity.

The authoritative publication boundary MUST reject stale generations.

A terminal publication disposition MUST be immutable for its exact publication identity.

## 7. Evidence and provenance

Every output MUST preserve:

- Exact source Event identity.
- Source digest.
- Exact upstream output identities.
- Compiler version.
- Parameter digest.
- Stage identity.
- Attempt generation.
- Durable dependency registration identity.
- Publication identity where applicable.

Evidence MUST distinguish direct source evidence from derived interpretation.

Extraction MUST NOT fabricate source spans.

Normalization MUST NOT erase unresolved ambiguity.

Staging MUST NOT declare CandidateProposition canonical.

The Compiler MUST preserve D's existing Claim identity decision without extending it into unapproved Fact-specific modeling.

## 8. Cross-owner authority boundaries

| Operation | Required authority | E authority |
|---|---|---|
| Accepted Receipt | Event Store | Consume only |
| Producer Admission | D authoritative Fence/Admission | Invoke and preserve exact evidence |
| Dependency closure | Authoritative dependency registrar | Supply exact dependency set |
| ClaimRevision commit | D | Submit candidate material |
| FactRevision commit | D | Record unresolved dependency |
| `PREPARED_HIDDEN` persistence | Storage | Submit exact publication tuple |
| PublicationParticipant Admission | D authoritative Fence/Admission | Invoke and preserve exact evidence |
| Protected visibility advancement | Storage and applicable D/I authorization | No independent authority |
| ContextVersion commit | G | Supply exact immutable references |
| Forget authorization | I/D authoritative policy boundary | Re-check and obey |

E MUST NOT implement substitute authorization decisions.

E MUST NOT introduce a second Forget Fence, independent ordering anchor, or independent publication transaction domain.

## 9. Implementation conformance

The reference crate MUST implement deterministic in-process stage execution and type-safe stage boundaries.

The reference crate MUST NOT claim production durability, distributed atomicity, canonical commit authority or production publication authorization.

Every unimplemented authority integration MUST be explicitly identified as `NOT IMPLEMENTED` with a named dependency.

Schema, DDL, Public API, H Wire Format, production keys, Trust Root, Crypto Profile and Storage L4 approval remain `NOT APPROVED`.

---

## 9. Verification performed

| Check | Verification Authority | Result |
|---|---|---|
| Build | External implementation repository (`cargo build --offline -p memory-compiler`) | Architecture-only repository contains no `crates/**` tree; verify build status in the target implementation repository |
| Tests | External implementation repository (`cargo test --offline -p memory-compiler`) | Do not pin a static test count in specification prose; verify live test counts in the target implementation repository |
| Dependencies | Target implementation crate `Cargo.toml` `[dependencies]` | Authoritative dependency declarations live in the implementation repository's `Cargo.toml`, not in this pure-architecture specification |

Historical note (Issue #477): an earlier snapshot of this section hardcoded `11 passed`, claimed
`[dependencies]` was empty, and cited a local `gcc`/`cc1` `libsqlite3-sys` build defect from a
pre-split snapshot (and a later draft referenced an unverified in-tree crate manifest). Because
this repository is now pure-architecture with no `crates/**` directory, dependency manifests and
live test-count facts are governed solely by the corresponding external implementation repository
and its live build/test output rather than static prose claims here.

What the stage-pipeline unit tests prove: the stage pipeline enforces the two admissions
independently, refuses staged visibility before all six conditions hold, suppresses a late worker
generation, and requires a complete dependency closure. What they do not prove: any property of a
real Event Store, Storage adapter, Fence, or authorization service — none of those are implemented
here.

