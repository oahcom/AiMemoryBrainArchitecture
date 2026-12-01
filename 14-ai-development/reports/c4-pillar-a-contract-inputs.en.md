---
document_metadata:
  domain: ai-development
  role: review-report
  steward: USER-PRINCIPAL-DELEGATED
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Draft contract inputs addressed to Pillar A. The anchors were read from the candidate PR heads and the implementing branches; ratification, CI and Owner acceptance remain unverified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: c4-pillar-a-contract-inputs
    canonical_scope_keywords:
      - "BMCP 1.2.17"
      - "append-only enforcement layer"
      - "brain-cli exit status"
      - "ProducerRegistrationHighWater"
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Draft Contract Inputs for Four Unresolved BMCP 1.2.17 Items

## Document Positioning

This document is a draft of contract inputs for Pillar A baseline review. It presents proposed normative language or open questions for four unresolved contract items. It is advisory only: it does not establish an effective contract or declare a canonical current version. It does not modify code or constitute approval by the H Owner, Architecture Owner, or D authority. All six candidate PRs remain CANDIDATE: `#2062` adds a Convergence Ledger that explicitly states `canonical current version: NOT DECLARED`; BMCP 1.2.17 remains subject to approval by the H Owner and Architecture Owner.

## C2 — Implementation Layer for Immutability

### Proposed Wording

1. The append-only invariants of MemoryVersion and LifecycleEvent MUST be enforced at the persistence layer. They MUST NOT depend solely on conventions followed by adapters, repository APIs, or callers.
2. For SQLite-based implementations, tables holding canonical events and their associated payloads and outbox records MUST reject UPDATE operations against existing records. The database engine MUST abort any write that violates this requirement.
3. Immutability requirements MUST NOT prevent deletion explicitly authorized by the contract. Applicable forgetting obligations MUST remain executable.
4. Persistence-layer write protection MUST NOT replace read-side integrity verification. Consumers MUST continue to verify retrieved records and their digests to detect historical tampering after the underlying protection mechanism has been bypassed.

### Rationale

The existing contract defines immutability semantically but does not specify the implementation layer at which that invariant must be enforced.

If append-only behavior is enforced only through adapter or repository conventions, direct SQL writes can still modify historical records by bypassing the API. Operational scripts, migrations, compromised processes, and direct sqlite3 connections can all become write paths outside application-level controls.

Moving UPDATE rejection into the SQLite engine makes writes that bypass the API fail with ABORT. This elevates historical immutability from a caller convention to a persistence-layer invariant.

Database triggers cannot, however, prevent a principal with schema-modification privileges from dropping the triggers before tampering with historical data. Database-level write enforcement and read-side digest verification therefore serve different purposes: the former blocks modifications through ordinary database write paths; the latter detects tampering after those protections have been bypassed. They are complementary, not interchangeable.

### Code and Test Anchors

- Existing semantic contract:
  - `docs/architecture-convergence/ARCH-CONVERGENCE-001-CANONICAL-TRANSACTION.md:30` (MemoryVersion "append-only, exact version references")
  - `docs/architecture-convergence/ARCH-CONVERGENCE-001-CANONICAL-TRANSACTION.md:37` (LifecycleEvent "Append-only canonical lifecycle transition record")
- SQLite implementation:
  - `crates/memory-event-store-sqlite/src/lib.rs:160-173`: Each of the three tables, `accepted_events` / `event_payloads` / `compile_outbox`, has a `CREATE TRIGGER IF NOT EXISTS ... BEFORE UPDATE ... SELECT RAISE(ABORT, ...)` trigger.
  - `crates/memory-event-store-sqlite/src/forget_fence.rs:196-198`: Forgetting obligations retain direct `DELETE` operations; the triggers reject UPDATE only.
- Tests:
  - `crates/memory-event-store-sqlite/src/lib.rs`: `accepted_event_and_payload_updates_are_rejected_without_changing_rows`
  - `crates/memory-event-store-sqlite/src/payload.rs`: `rejected_accept_does_not_consume_sequence_and_cursor_is_exclusive`
  - `crates/memory-event-store-sqlite/tests/resilience.rs`: `ordered_read_rejects_payload_and_verified_digest_tampering`. This test first uses `DROP TRIGGER` to simulate a hostile writer, then verifies that read-side digest validation still rejects the tampered data.

### Consequences of Non-Adoption

If the contract retains only a semantic append-only requirement without specifying persistence-layer enforcement, direct SQL writes can still modify accepted events and their payloads. Such modifications can bypass application-level validation and make historical events inconsistent with the data used for subsequent replay.

If the contract requires database triggers but not read-side digest verification, a principal with schema-modification privileges can drop the triggers and then tamper with payloads or associated digest data, leaving the read path without an independent integrity check.

If UPDATE and DELETE are both prohibited, the implementation may directly block forgetting obligations required by the contract, preventing authorized deletion from being performed.

### Required Approval

- H Owner: Approves adding persistence-layer enforcement of append-only invariants to the BMCP 1.2.17 contract boundary.
- Architecture Owner: Approves making SQLite-level UPDATE rejection and read-side integrity verification explicit architectural implementation requirements.

## C8 — brain-cli Exit Codes

### Proposed Wording

Two mutually exclusive options are presented. Pillar A MUST select one; both MUST NOT be adopted together.

**Option A: Include exit codes in the formal contract.**

1. `brain-cli` MUST use exit code `0` for successful execution and exit code `1` for command usage errors or runtime errors.
2. This contract does not distinguish signal-termination semantics and makes no commitment about the specific meaning of exit codes `2` and above.
3. Subcommands MUST follow the success and failure classification above. Runtime failures MUST NOT be reported with a successful exit status.

**Option B: Exclude exit codes from the protocol contract surface.**

1. `brain-cli` process exit codes are CLI implementation details and are not part of the BMCP protocol contract.
2. Each CLI implementation MAY define exit codes according to its command structure, execution environment, and operational requirements.
3. The protocol MUST NOT impose cross-module consistency requirements on CLI exit-code values or classifications.

### Rationale

Whether exit codes belong to the protocol contract determines whether CI, release pipelines, and operational automation can rely on stable process-status conventions across modules.

**Rationale for Option A:**

CI scripts and operational automation commonly use process exit codes as gate conditions. Defining `0` as success and `1` as a usage or runtime error provides callers with a stable minimum classification.

However, combining usage errors and runtime errors under `1` means a release pipeline cannot distinguish incorrect parameters from execution failures using the exit code alone. Callers that need to distinguish these failure classes must rely on stderr content or other structured diagnostics rather than treating separate exit codes as an existing guarantee.

Once exit codes become part of the formal contract, future subcommands, finer-grained error classifications, and adaptations to different execution environments may be constrained by the existing numeric convention. Option A therefore provides cross-module consistency at the cost of some CLI evolution flexibility.

**Rationale for Option B:**

Excluding exit codes from the protocol contract avoids locking specific CLI implementations into a fixed error classification or exit-code space. Subcommands can evolve according to their own operational requirements.

The trade-off is that CI scripts and operational systems cannot treat a consistent cross-module exit-code classification as a protocol guarantee. Release pipelines that need to distinguish parameter errors from runtime errors also cannot assume that different subcommands provide uniform numeric distinctions. They must instead rely on implementation-specific diagnostics or explicit deployment conventions.

### Code and Test Anchors

- Local contract:
  - `crates/brain-cli/README.md:80-87`: `0` denotes the success path; `1` denotes command usage or runtime errors.
- Implementation:
  - `crates/brain-cli/src/main.rs:93-98`: `Err` → `eprintln!` + `exit(1)`.
  - `crates/brain-cli/src/main.rs:437-442`: Unknown verb → `Err(usage())`.
- Tests (on the unmerged branch `fix/c4-agent-delivery-write-then-commit`):
  - `crates/brain-cli/tests/exit_code_contract.rs`: `unknown_verb_exits_one_and_prints_usage`
  - `crates/brain-cli/tests/exit_code_contract.rs`: `delivery_failure_does_not_change_success_exit_code`

### Consequences of Non-Adoption

Without an explicit choice about whether exit codes belong to the contract, CI and operational callers cannot determine whether the current exit-code behavior is a cross-version guarantee or merely an implementation detail.

If Option A is adopted without a clearly bounded scope, future subcommands may be forced to use an exit-code classification that does not fit their execution model. If usage and runtime errors are both fixed at `1`, release pipelines also cannot independently identify these two failure classes through exit codes.

If Option B is adopted while callers continue to assume that all modules follow a uniform `0`/`1` convention, upgrading or replacing a CLI implementation may produce incorrect gate decisions. Failed tasks could be misclassified as successful, or valid nonzero statuses could be incorrectly treated as protocol violations.

### Required Approval

- H Owner: Approves whether CLI process exit codes belong to the formal BMCP 1.2.17 contract scope.
- Architecture Owner: If Option A is selected, approves the convention as a cross-module architectural constraint. If Option B is selected, confirms that exit codes remain implementation details outside protocol consistency requirements.

## C3 — Consumer Cursor vs. ProducerRegistrationHighWater

### Problem Statement

A decision is required on whether the local persistence cursor used by consumers to read events can be defined independently of `ProducerRegistrationHighWater`, or whether it must be derived from or bound to the D-authoritative producer registration high-water mark.

This item does not propose normative adoption language. Until an authoritative decision is made, the two cursor meanings MUST NOT be treated as equivalent, and the current cursor semantics MUST remain unchanged.

### Semantics on Both Sides

**Local consumer storage cursor:**

The current implementation uses SQLite `event_row` as its ordered-read position. This field is an `AUTOINCREMENT` row identifier within a single SQLite database and increases monotonically as that database receives writes.

`event_row > ?1` denotes an exclusive read position: subsequent reads return only records whose row identifiers exceed the supplied cursor. This cursor describes read progress within one database. It does not identify a producer or represent cross-producer registration status.

**ProducerRegistrationHighWater:**

The candidate contract defines `producer_registration_high_water` as the D-authoritative producer registration cutoff. Its purpose is to determine whether a producer's local sequence falls within the registered valid range, not to describe a consumer's read position in a particular SQLite database.

The candidate provisions explicitly establish that:

- `owner_local_sequence <= producer_registration_high_water` is the single authoritative cutoff.
- Consumers MUST use that single cutoff and MUST NOT maintain a second cutoff mechanism.
- Under the R-MC-09 cutoff decision, a value above the high-water mark is `INVALID`, while a missing value is `UNKNOWN`.
- Other authorities MUST NOT mint or locally advance D-owned Receiver, Sequence, RegistryVersion, or HighWater values.

The adjacent ForgetFence currentness provision also states that local numeric comparisons MUST NOT promote a candidate to CURRENT or deliverable.

### Consequences of Mixing the Two

If a local SQLite read position is interpreted as a producer registration high-water mark, incorrect cutoff decisions can arise in multi-producer or multi-database deployments.

For example, treating “the local consumer has read through row N” as “the producer's registration high-water mark is N” incorrectly maps a database-local row position to a producer registration authorization boundary.

This conflation can:

- Incorrectly classify inputs as deliverable even though they have not been registered or have not reached the D-authoritative high-water mark.
- Incorrectly classify already registered inputs within the valid range as `INVALID`.
- Produce inconsistent replay boundaries when multiple producers share a consumer or multiple databases store events independently, because local row numbers and producer sequences do not have equivalent semantics.
- Indirectly derive D-owned registration status from local numeric comparisons, violating the authority boundary.

If the final decision requires storage cursors to be derived from D authority, the current `event_row` must be replaced with a typed criterion bound to `producer_registration_high_water`. This would change not only the cursor type but also the replay boundary and its validity rules.

### Required Decision Authority

- D authority: Decides the authoritative semantics of `ProducerRegistrationHighWater`, the producer registration cutoff, and whether consumer storage cursors must be derived from or bound to it.
- H Owner: Confirms the boundary requirements between consumer read cursors, ForgetFence, and delivery eligibility.
- Architecture Owner: Following the D-authoritative decision, confirms the architectural mapping between local persistence cursors and authoritative registration high-water values.

### Behavior Pending a Decision

The current implementation remains unchanged.

SQLite `event_row` continues to serve as the exclusive ordered-read cursor within a single database. It MUST NOT be interpreted as `ProducerRegistrationHighWater`, used to derive producer registration eligibility, or used to promote candidate status through local numeric comparisons.

Until D authority makes a decision, the cursor type MUST NOT be replaced, replay boundaries MUST NOT be changed, and no second registration high-water cutoff mechanism MUST be introduced.

### Code and Test Anchors

- Local ordered reads:
  - `crates/memory-event-store-sqlite/src/payload.rs:228`: Uses `event_row > ?1` for exclusive cursor reads.
  - `crates/memory-event-store-sqlite/src/lib.rs:139`: Defines `event_row` as `AUTOINCREMENT`.
- Candidate contract:
  - `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:55`: `owner_local_sequence <= producer_registration_high_water` as the single authoritative cutoff.
  - `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:76`: MUST use that single cutoff, MUST NOT maintain a second cutoff.
  - `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:204-214`: R-MC-09 cutoff decision: above high-water is `INVALID`; missing value is `UNKNOWN`.
  - `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:287`: MUST NOT mint or locally advance D-owned Receiver/Sequence/RegistryVersion/HighWater.
- Adjacent contract:
  - `06-memory-context/phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md:329`: Local numeric comparison MUST NOT promote a candidate to CURRENT or deliverable.

## C10 — BMCP 1.2.17 Schema

### Proposed Wording

No normative adoption language is proposed for this item at this stage. It is recorded solely for reassessment after ratification.

### Rationale

The errata and unified schema in `#1999` concern `ownerSnapshot` and inventory epoch aliases. These are protocol wire-format changes.

The four crates covered by the current implementation are:

- `memory-event-store`
- `memory-event-store-sqlite`
- `agent-integration`
- `brain-cli`

None has a corresponding code surface for these schema fields or aliases. Until the relevant schema is ratified, they should not be interpreted as implementation requirements for the current four-crate scope.

This item records only the scope of potential impact and the condition for reassessment. It makes no recommendation on schema design, field semantics, or compatibility policy.

### Code and Test Anchors

- Candidate schema input: The errata and unified schema in `#1999`, covering `ownerSnapshot` / inventory epoch aliases.
- Current code scope:
  - `memory-event-store`
  - `memory-event-store-sqlite`
  - `agent-integration`
  - `brain-cli`
- No corresponding code surface exists in these four crates.

### Consequences of Non-Adoption

If candidate fields or aliases are promoted to current implementation requirements before schema ratification, existing code may become bound prematurely to wire-format semantics that have not yet been approved.

If the schema is not reassessed after ratification, subsequent integration, serialization, and compatibility boundaries may fail to account for the protocol wire-format changes.

### Required Approval

- H Owner: Confirms the prerequisite for bringing the schema change into the BMCP 1.2.17 contract scope.
- Architecture Owner: After schema ratification, determines whether any architectural or implementation boundaries in the four crates require adjustment.

## Unresolved Items Register

| ID | Summary | Decision Authority | What It Blocks |
|---|---|---|---|
| C2 | Whether append-only invariants must be enforced at the persistence-engine level, in addition to read-side integrity verification. | H Owner / Architecture Owner | SQLite persistence immutability requirements and the cross-module implementation baseline. |
| C3 | Whether consumer-local read cursors must be derived from or bound to the D-authoritative ProducerRegistrationHighWater. | D authority (H Owner / Architecture Owner confirm related boundaries) | Replay boundaries and registration eligibility decisions across multiple producers and databases. |
| C8 | Whether brain-cli exit codes are part of the formal protocol contract or remain CLI implementation details. | H Owner / Architecture Owner | Cross-module CLI exit-code consistency and CI/operations caller conventions. |
| C10 | Whether the `ownerSnapshot` / inventory epoch schema changes affect the current four crates after ratification. | H Owner / Architecture Owner | Follow-up implementation-scope assessment for BMCP 1.2.17 wire-format changes. |
