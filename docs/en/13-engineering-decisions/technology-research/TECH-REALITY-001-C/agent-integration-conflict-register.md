# Agent Integration Conflict Register

**Document:** `TECH-REALITY-001-C`  
**Purpose:** Register cross-owner claims that may conflict, identify the authority required to adjudicate them, and prevent C integration work from silently deciding another Owner's contract.  
**Authority rule:** This register records evidence and unresolved claims. It is not an approval, architecture decision, or substitute for an explicit decision by the adjudicating Owner.

## 1. Status and handling rules

The `Current status` field has exactly four permitted values:

- `OPEN` — competing claims or an unresolved authority boundary remain. No authoritative Owner decision is cited.
- `RESOLVED_BY_OWNER` — an explicit decision by the adjudicating Owner is cited in the record. An integration author's interpretation is insufficient.
- `DEFERRED` — the adjudicating Owner has explicitly deferred the decision, and the deferral is cited.
- `NOT_A_CONFLICT` — the claims appear inconsistent but concern different semantic dimensions, objects, or time windows. The record must explain that distinction and identify any remaining independent decision.

Rules:

1. Every record must retain its stable `CF-` identifier.
2. Competing claims must be stated side by side. Do not rewrite one side as an agreed requirement.
3. `Adjudicating Owner` identifies who can decide the unresolved contract. It does not mean that Owner has already decided.
4. An `OPEN` record must name the evidence needed for adjudication and the concrete failure mode if it remains unresolved.
5. A `RESOLVED_BY_OWNER` record is invalid without a directly relevant Owner decision reference. Without that reference, use `OPEN`.
6. A `NOT_A_CONFLICT` record must explain why the apparent contradiction is not a contradiction. It must not conceal a still-open policy or implementation question.
7. C may document its own integration boundary and evidence. C must not infer another Owner's approval from a candidate, test result, branch, PR, trace, or author-side statement.
8. No record in this version authorizes a write, a lifecycle transition, a trust elevation, or a production deployment.

## 2. Conflict records

### CF-01 — Model Output authenticity versus factual status

- **Conflict topic:** Whether Model Output being authentic or attributable to a Provider makes its content a fact.
- **Involved Owners:** H, C, B; E and D are downstream consumers of evidence and lifecycle state.
- **Conflict statement — claim A:** H-side output and transport evidence may establish that a particular Provider or runtime emitted or returned particular bytes, within the applicable transport and trust contract.
- **Conflict statement — claim B:** C treats generated content as candidate data and invocation/output provenance, not as verified fact or Canonical Memory. B owns epistemic distinctions and Claim semantics.
- **Current status:** `NOT_A_CONFLICT`
- **Adjudicating Owner:** B for epistemic status and Claim interpretation; H for the precise scope of transport/origin evidence. This classification only separates the two claims; it does not decide either Owner's contract.
- **Required evidence:**
  1. Exact H contract identifying what origin, integrity, receipt, or signature evidence establishes and what it expressly does not establish.
  2. B-approved mapping of epistemic status and Claim/Evidence semantics.
  3. Cross-owner examples distinguishing Provider-origin authenticity, byte integrity, independent validation, and real-world truth.
  4. Consumer tests demonstrating that authenticated Provider output is not automatically promoted to `Verified` or Canonical Memory.
- **Related landed document references:**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
  - `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`
- **Why this is not a conflict:** Origin/authenticity and factual truth are different semantic dimensions. Evidence that a Provider emitted a response can support provenance or integrity; it cannot, by itself, establish that the response describes reality correctly. C's candidate-data boundary does not negate H's ability to attest transport or origin facts.
- **Failure mode if the distinction is not enforced:** A consumer treats a correctly signed or received hallucination as a verified fact, creates a false Claim, or promotes unvalidated model content into canonical memory. Conversely, rejecting all origin evidence because it does not prove truth destroys useful provenance.
- **Disposition boundary:** This `NOT_A_CONFLICT` classification does not authorize C to define B's epistemic model or H's evidence guarantees. Any proposed promotion rule remains subject to B/D/E authority.

### CF-02 — Authorization Evidence producer and authority

- **Conflict topic:** Who creates, evaluates, and attests Authorization Evidence for an Agent-initiated action.
- **Involved Owners:** I, C, client/runtime, H where transport carries the evidence.
- **Conflict statement — claim A:** I owns identity, authorization policy, and the authoritative decision for actor, action, resource, scope, and applicable policy state. Authorization Evidence must originate from the I-governed authorization process.
- **Conflict statement — claim B:** C or an Agent client may need to construct an action request, attach references, propagate a decision reference, and enforce a fail-closed integration boundary. That does not make C or the client the authorization authority.
- **Current status:** `OPEN`
- **Adjudicating Owner:** I.
- **Required evidence:**
  1. I-approved Authorization Evidence schema and producer contract.
  2. Explicit issuer identity, decision identity, subject/actor, action, resource, scope, policy version or epoch, validity interval, and revocation/currentness semantics as required by I.
  3. A documented distinction between an authorization request, an authorization decision, and evidence of that decision.
  4. Negative tests proving that client-supplied claims, Agent assertions, stale decisions, missing evidence, and forged references cannot authorize an action.
  5. H/C wire mapping that transports the evidence without changing its authority or meaning.
- **Related landed document references:**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-telemetry.md`
- **Concrete failure mode if unresolved:** A client or Agent fabricates an authorization result, or a valid decision for one actor/scope/action is replayed for another. A destructive Tool call then executes without an I-authorized decision, while downstream logs misleadingly make the request appear authorized.
- **Interim integration boundary:** C may carry an opaque I-issued evidence reference and reject missing or invalid evidence when the applicable contract requires it. C MUST NOT issue, synthesize, upgrade, or reinterpret Authorization Evidence. Client-side checks are not I authorization.
- **Closure rule:** Remains `OPEN` until I publishes an explicit decision and the consuming interfaces and negative tests demonstrate conformance.

### CF-03 — Tool side-effect state versus call-result and audit ownership

- **Conflict topic:** Which Owner records the authoritative state of a Tool side effect, and how that state relates to the Agent call result and security audit.
- **Involved Owners:** C, I, Tool Runtime, H where transport/ACK evidence is involved, D where a Brain operation is involved.
- **Conflict statement — claim A:** C needs to record the Agent/Tool invocation lifecycle, attempt identity, observed call result, and evidence needed to reason about retry and reconciliation.
- **Conflict statement — claim B:** I owns authorization and security/audit policy and evidence. The Tool Runtime is the source of execution facts for effects it performs. D/Brain owns canonical Brain-operation acceptance and commit facts. None of those facts can be replaced by C's local call result.
- **Current status:** `OPEN`
- **Adjudicating Owner:** I for authorization/audit requirements; the accountable Tool Runtime Owner for authoritative Tool execution and side-effect evidence. D adjudicates Brain operation state where the effect is a Brain operation.
- **Required evidence:**
  1. An Owner-approved event and evidence ownership map for invocation, authorization, execution, side-effect outcome, reconciliation, and audit.
  2. A stable ToolInvocation identity and an explicit link to the applicable C Attempt and I authorization decision.
  3. Per-Tool declaration of idempotency scope, side-effect class, authoritative execution-result source, and reconciliation procedure.
  4. I-approved audit integrity, access, retention, and export requirements.
  5. Tests for timeout after dispatch, lost response, duplicate request, late result, partial side effect, cancellation, and conflicting execution observations.
- **Related landed document references:**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-telemetry.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
- **Concrete failure mode if unresolved:** A Tool performs an external side effect, but the Agent times out before receiving the response. C records only a timeout and retries; the Tool executes twice. Alternatively, C records a local success while I has no corresponding authorization audit evidence or the Tool Runtime has no authoritative execution receipt. Operators cannot determine whether the effect occurred, whether it was authorized, or whether retry is safe.
- **Interim integration boundary:** C may record its own invocation and observation facts, including `UNKNOWN` or `IN_DOUBT`. C MUST NOT claim that its call result is the authoritative side-effect record, I audit record, or D Brain commit.
- **Closure rule:** Remains `OPEN` until I and the accountable Tool Runtime Owner publish the ownership and evidence contract, with D's explicit acceptance for Brain effects.

### CF-04 — Forget semantics and Agent-layer caching

- **Conflict topic:** Whether an Agent may cache Forget-related state or continue using cached content after a Forget request or lifecycle transition.
- **Involved Owners:** D, C, Storage, I where global completion, authorization, retention, or physical-erasure policy applies.
- **Conflict statement — claim A:** D owns lifecycle and Forget semantics. Consumers must respect the current lifecycle fence and must not allow late work or stale references to resurrect suppressed targets.
- **Conflict statement — claim B:** C and Storage may use caches, local snapshots, references, or materialized data for performance and availability. A cached value may remain physically present after a lifecycle decision unless the cache and storage contracts define invalidation and suppression.
- **Current status:** `OPEN`
- **Adjudicating Owner:** D for Forget and lifecycle semantics; Storage for storage/cache invalidation guarantees; I for global completion, physical-erasure, retention, and policy obligations within I's authority.
- **Required evidence:**
  1. D-owned Forget contract specifying target identity, scope, effective point, fence/version semantics, and late-work behavior.
  2. Storage-owned cache and materialization invalidation contract, including propagation, failure, replay, and recovery behavior.
  3. I-owned decision on any global completion, physical erasure, retention, or legal-hold semantics.
  4. C integration tests for stale cache reads, delayed responses, offline Agent recovery, replayed Tool results, and late inference completion after a Forget fence changes.
  5. Explicit separation of logical suppression, consumer visibility, cache invalidation, and physical erasure.
- **Related landed document references:**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`
- **Concrete failure mode if unresolved:** An Agent resumes from a local checkpoint after a Forget operation and injects a stale cached memory into a new prompt or Tool call. A late inference result is then committed or reintroduced because the Agent treated cache presence as proof that the content remained eligible. A second failure is claiming physical erasure when only a logical suppression flag was applied.
- **Interim integration boundary:** C may cache only under an explicit, D/Storage-compatible invalidation and revalidation contract. C MUST NOT define Forget completion, override a D fence, or infer physical erasure from local cache deletion. Until the relevant contracts are explicit, cache reuse across an uncertain Forget boundary remains unsafe.
- **Closure rule:** Remains `OPEN` until D, Storage, and I publish their respective decisions and cross-owner tests cover stale and late data.

### CF-05 — Trace observability versus audit evidence

- **Conflict topic:** Whether an Agent trace, span, dashboard, or telemetry export can serve as authoritative security/audit evidence.
- **Involved Owners:** C, I, Observability/Telemetry.
- **Conflict statement — claim A:** C and Observability use distributed traces to correlate Agent, Inference, Tool, and Brain execution paths and diagnose incomplete or failed operations.
- **Conflict statement — claim B:** I owns security/audit evidence requirements, including integrity, access control, retention, deletion, legal hold, and export policy. Ordinary logs and traces are not inherently immutable or complete audit evidence.
- **Current status:** `OPEN`
- **Adjudicating Owner:** I for audit admissibility and policy; C/Observability for trace instrumentation and correlation conventions.
- **Required evidence:**
  1. I-approved definition of which events require audit records and the required integrity, completeness, identity, access, and retention properties.
  2. C/Observability trace and log schema, privacy allowlist, redaction rules, sampling behavior, and export boundary.
  3. A documented mapping, if any, from trace/span references to separately governed audit records.
  4. Tests proving required audit events are not lost through trace sampling, exporter failure, span truncation, or telemetry retention expiry.
  5. Negative tests proving TraceId/SpanId cannot be substituted for RequestId, OperationId, idempotency key, or authenticated Principal.
- **Related landed document references:**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-telemetry.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
- **Concrete failure mode if unresolved:** A sampled or expired trace is presented as proof that a destructive action was authorized and completed, even though the trace lacks an authenticated actor, durable decision evidence, or an integrity-protected audit record. Alternatively, an audit investigation fails because the only record was an ephemeral span discarded by telemetry retention.
- **Interim integration boundary:** A trace may establish observed causal correlation within its instrumentation limits. It MUST NOT be treated as an I audit record or proof of authorization, side-effect completion, Brain commit, or G Applied. I audit requirements remain authoritative.
- **Closure rule:** Remains `OPEN` until I explicitly defines the audit evidence boundary and the trace-to-audit relationship, if one is permitted.

### CF-06 — Phase 1 BMCP read-only boundary versus Phase 2 write admission

- **Conflict topic:** Whether a Phase 2 write capability can be inferred from Phase 1 BMCP read-only integration or from C's Agent write-request plumbing.
- **Involved Owners:** B, H, C; I and D are relevant to authorization and lifecycle admission.
- **Conflict statement — claim A:** The Phase 1 BMCP integration boundary is read-only. A read path does not grant write authority or imply that a write endpoint, schema, or lifecycle transition is approved.
- **Conflict statement — claim B:** C may need to design Agent-side request construction, Tool routing, and future write-admission integration so that a later phase can be implemented without redesigning the entire adapter. That engineering preparation is not itself Phase 2 admission.
- **Current status:** `OPEN`
- **Adjudicating Owner:** B and H jointly for the BMCP domain and interface contract; I for authorization requirements; D for lifecycle and commit admission. C does not adjudicate write eligibility.
- **Required evidence:**
  1. B/H explicit Phase 1 read-only contract identifying permitted operations and rejecting write or mutation paths.
  2. B/H explicit Phase 2 admission decision specifying the write surface, typed request/response contract, versioning, and compatibility requirements.
  3. I-approved authorization evidence and capability policy for each write action.
  4. D-approved lifecycle/commit semantics and idempotency/reconciliation behavior.
  5. Negative Phase 1 tests proving write requests fail closed, plus separately approved Phase 2 tests proving the full authorization and commit boundary.
- **Related landed document references:**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md`
- **Concrete failure mode if unresolved:** A generic Agent adapter exposes a write operation during Phase 1 because the client assumes that read connectivity implies mutation permission. A request is accepted by the transport but lacks I authorization or D lifecycle admission; the system either mutates canonical state prematurely or reports a successful write that never committed.
- **Interim integration boundary:** C may prepare non-operative interfaces or internal abstractions for a future write path, provided they cannot be invoked as an enabled Phase 1 capability. C MUST NOT expose, enable, or describe Phase 2 writes as admitted without the required B/H, I, and D decisions.
- **Closure rule:** Remains `OPEN` until B/H explicitly define phase admission and I/D approve their respective authority boundaries. A C-side implementation or passing local test is not an Owner admission decision.

## 3. Cross-record semantic guardrails

The following distinctions are mandatory when recording, displaying, retrying, or reconciling integration outcomes:

1. `HANDOFF_ACCEPTED` is not `Inference Completed`.
2. `Inference Completed` is not `Output Received`.
3. `Output Received` is not `Validated`.
4. `Validated` is not `Brain Commit`.
5. `Brain Commit` is not `G Applied`.
6. `Verified Read` is not `Content Trusted`.
7. `Tool Success` is not `Brain Commit`.
8. A trace observation is not an authorization decision or audit record.
9. A client request is not Authorization Evidence.
10. Cache deletion is not, by itself, proof of Forget completion or physical erasure.

These are separate facts with different evidence sources and decision authorities. A consumer MUST NOT collapse them into a single success flag or infer a later state from an earlier one.

## 4. Status summary and adjudication queue

| Conflict ID | Current status | Adjudicating Owner | Required next decision |
|---|---|---|---|
| CF-01 | NOT_A_CONFLICT | B; H within transport/origin scope | Preserve the distinction between output origin/integrity and epistemic truth; B owns epistemic interpretation |
| CF-02 | OPEN | I | Publish Authorization Evidence producer and decision contract |
| CF-03 | OPEN | I; accountable Tool Runtime Owner; D for Brain effects | Publish side-effect, call-result, and audit evidence ownership |
| CF-04 | OPEN | D; Storage; I within I policy scope | Publish Forget, cache invalidation, and global/physical completion boundaries |
| CF-05 | OPEN | I; C/Observability within instrumentation scope | Define audit admissibility and trace-to-audit relationship |
| CF-06 | OPEN | B/H; I and D within their respective authority | Explicitly separate Phase 1 read-only from Phase 2 write admission |

No record is `RESOLVED_BY_OWNER` or `DEFERRED` in this version. No explicit cross-owner adjudication reference sufficient to justify either status is recorded here. The existing C decision record contains C-owned boundary decisions and candidates; it is not a substitute for B, D, H, or I approval.

## 5. Evidence and change control

- An Owner decision must be referenced by its repository path and exact decision identifier or section. If a decision is versioned by commit or Blob, record the exact reference when verified. Do not invent or abbreviate an unverified SHA.
- If a cited Owner decision is superseded, withdrawn, or no longer current, reopen the affected record until the current authority is established.
- A PR marked Draft, a proposed schema, a candidate contract, a local test, or a CI pass is evidence of work or conformance within its tested scope. None independently establishes cross-owner approval, production deployment, authorization, or runtime execution.
- If a required source, run, or runtime observation has not been inspected, record `NOT YET MEASURED` or `NOT VERIFIED`; do not fill the gap with a plausible value.
- Updating this register does not close a conflict. Closure requires the evidence and authority specified in the relevant record.
- Any integration implementation that depends on an `OPEN` record must preserve the fail-closed boundary and document the dependency. It must not silently select one claim as the default.

---
