# Agent Integration Technology Assessment

## 1. Purpose, scope, and evidence rules

This document is a C-side technology assessment, not an implementation plan, procurement decision, architecture freeze, or approval of another pillar's technology. It compares integration patterns, Agent runtime/framework options, Provider adapter patterns, and supporting technologies only to the extent that they affect C's responsibilities.

C MUST NOT select or approve a Provider on behalf of H, domain or memory storage on behalf of B/Storage, identity or authorization technology on behalf of I, lifecycle/Forget technology on behalf of D, or Applied technology on behalf of G. The assessment does not establish a canonical Provider, Agent framework, database, protocol, or deployment topology.

Each conclusion uses one of four grades:

- `ADOPT`: evidence is sufficient for C to adopt the bounded integration practice within C's authority. It does not approve another Owner's implementation or contract.
- `TRIAL`: suitable for a bounded, reversible prototype or conformance experiment; not approved for production use.
- `HOLD`: insufficient evidence or unresolved dependency/authority; do not select as a current implementation baseline.
- `REJECT`: unsuitable for the stated C-side role or contradicts an established boundary. Rejection is scoped to the stated use, not a universal claim about the technology.

Every assessment basis MUST carry exactly one evidence status:

- `OFFICIAL_DOC_VERIFIED`: the cited official documentation is identified in the research evidence index as a verified source for the stated, limited capability. It does not prove capabilities beyond the documented scope or current runtime behavior.
- `REPOSITORY_OBSERVED`: the project repository contains the stated contract, candidate, source pin, or research record. It proves repository presence/content only, not production implementation or cross-owner approval.
- `NOT_VERIFIED`: evidence is absent, incomplete, stale, unpinned, or insufficient for the claim.

`NOT_VERIFIED` MUST NOT support an `ADOPT` conclusion. It may support `HOLD`; it may also explain why a technology is limited to a reversible `TRIAL` only when the experiment is explicitly designed to resolve that uncertainty and does not create an authority dependency.

A passing local test, a documentation page, or an existing schema does not by itself prove production readiness, security approval, licensing suitability, performance, or cross-owner acceptance. Items not measured remain `NOT YET MEASURED`.

## 2. Assessment dimensions

Every evaluated option is considered against these dimensions:

1. **Maturity:** project activity, documented lifecycle, support posture, versioning, and suitability for the intended C-side role.
2. **Verifiability:** availability of official documentation, pinned source/version, reproducible tests, observable behavior, and conformance evidence.
3. **Dependency cost:** runtime footprint, operational burden, integration complexity, transitive dependencies, and maintenance ownership.
4. **Lock-in risk:** coupling to a vendor, framework-specific state model, proprietary metadata, migration cost, and ability to preserve native semantics behind an adapter.
5. **V3 contract fit:** preservation of Agent/Model/Provider/Tool/Session/Principal distinctions, Request/Attempt identity, idempotency, stage evidence, authorization handoff, and separation of Provider outcome from Brain Commit and G Applied.

## 3. Assessment register

### TA-01 — Modular C integration layer

- **Record ID:** TR1C-TA-001
- **Object:** A modular logical Integration Layer containing Agent-facing interfaces, Provider adapters, Tool boundary, integration evidence, telemetry, and Brain client responsibilities.
- **Maturity:** A modular boundary is an established software design pattern; this project's exact C implementation remains a proposal.
- **Verifiability:** The repository contains a C boundary proposal and canonical integration requirements.
- **Dependency cost:** Moderate; requires explicit module contracts and adapter conformance, but does not require distributed infrastructure.
- **Lock-in risk:** Low to moderate if Provider-native behavior and framework-specific state remain behind adapters.
- **V3 contract fit:** Good as a logical boundary, provided it does not absorb H/B/I/D/G/Storage authority.
- **Conclusion:** `TRIAL`
- **Basis:** `REPOSITORY_OBSERVED` — C boundary and canonical contract documents describe this modular responsibility split; they are proposals, not implementation evidence.
- **Limitation:** No completed end-to-end C integration benchmark or production deployment evidence is established. Performance and operational overhead are `NOT YET MEASURED`.

### TA-02 — Direct Provider SDK calls from each Agent

- **Record ID:** TR1C-TA-002
- **Object:** Each Agent Runtime calls a Provider-native SDK and Brain integration API directly, without a shared C adapter boundary.
- **Maturity:** Native SDK integration is a common documented integration pattern, but support and behavior vary by Provider and SDK version.
- **Verifiability:** Official Provider API documentation exists for several researched endpoints; complete cross-provider equivalence is not established.
- **Dependency cost:** Low initial setup, with repeated retry, evidence, privacy, and error-mapping logic across Agents.
- **Lock-in risk:** High if application code depends directly on provider-specific request, response, stream, and tool-call shapes.
- **V3 contract fit:** Conditional; each Agent must independently preserve C's required identities, evidence stages, and authority boundaries.
- **Conclusion:** `HOLD`
- **Basis:** `REPOSITORY_OBSERVED` — the C technology assessment records direct Provider integration as suitable only for a tiny single-Agent spike, not as the shared integration baseline.
- **Limitation:** No comparative implementation measurement demonstrates that this option meets the project's cross-Agent consistency and evidence requirements. `NOT YET MEASURED`.

### TA-03 — Central Agent/Provider Gateway

- **Record ID:** TR1C-TA-003
- **Object:** A shared gateway through which all Agent and Provider traffic is routed.
- **Maturity:** Gateway architecture is an established pattern; this project's traffic, availability, tenancy, and ownership requirements are not yet established.
- **Verifiability:** The repository identifies central routing and telemetry benefits as well as availability and duplicate-authority risks.
- **Dependency cost:** High relative to a local modular boundary; introduces a separately operated availability and recovery component.
- **Lock-in risk:** Moderate to high if the gateway owns provider routing state, retries, or policy decisions that should remain with their authoritative Owners.
- **V3 contract fit:** Conditional. A gateway cannot replace I authorization, H protocol authority, or G Applied authority.
- **Conclusion:** `HOLD`
- **Basis:** `REPOSITORY_OBSERVED` — the C technology assessment defers a central gateway until multiple clients demonstrate a need for central routing.
- **Limitation:** No measured client count, throughput, availability requirement, or gateway failure-domain analysis is available. `NOT YET MEASURED`.

### TA-04 — Distributed Agent/Provider/Tool services

- **Record ID:** TR1C-TA-004
- **Object:** Separate deployable services for Agent execution, Provider integration, Tool dispatch, and integration coordination.
- **Maturity:** Distributed services are a mature architectural pattern, but pattern maturity does not establish suitability for this project's current scale.
- **Verifiability:** The repository records the option and its consistency, trace, recovery, and operational costs.
- **Dependency cost:** High; requires distributed tracing, service-to-service trust, recovery, deployment, and consistency operations.
- **Lock-in risk:** Moderate; service boundaries can be changed, but deployed contracts and operational dependencies increase migration cost.
- **V3 contract fit:** Possible only with explicit cross-service identity, idempotency, evidence, and authority contracts.
- **Conclusion:** `HOLD`
- **Basis:** `REPOSITORY_OBSERVED` — the C assessment defers distributed services as an initial topology; A retains system topology authority.
- **Limitation:** No workload or isolation measurement justifies service separation. This is not a rejection of distributed services in all future phases. `NOT YET MEASURED`.

### TA-05 — Provider-specific adapters plus capability registry

- **Record ID:** TR1C-TA-005
- **Object:** Native Provider adapters with an explicit C-side capability registry and controlled common request/Attempt/evidence lifecycle.
- **Maturity:** Adapter and capability-declaration patterns are established; the project's registry schema and conformance rules remain candidates.
- **Verifiability:** The repository records this as a preferred candidate and identifies Provider-native fields that must be preserved.
- **Dependency cost:** Moderate; requires version pins, capability fixtures, and registry maintenance.
- **Lock-in risk:** Lower than a sole normalized interface if native response metadata and unsupported capabilities remain explicit.
- **V3 contract fit:** Good if normalization does not erase Provider-specific execution, cancellation, idempotency, safety, modality, or tool-call semantics.
- **Conclusion:** `TRIAL`
- **Basis:** `REPOSITORY_OBSERVED` — the C technology assessment and canonical contract require explicit capabilities and preservation of native metadata; no completed multi-Provider conformance result is established.
- **Limitation:** Provider-by-Provider behavior, cancellation, retry, idempotency, and failover remain `NOT YET MEASURED` unless independently evidenced for a pinned version.

### TA-06 — One universal normalized Provider interface

- **Record ID:** TR1C-TA-006
- **Object:** A single normalized request/response interface that hides Provider-specific capabilities and semantics.
- **Maturity:** Technically straightforward as an abstraction, but abstraction simplicity does not establish semantic equivalence.
- **Verifiability:** The repository's C assessment identifies capability loss and false parity as risks.
- **Dependency cost:** Low for callers initially; potentially high when native features, errors, and recovery semantics must be reintroduced through exceptions.
- **Lock-in risk:** High at the abstraction layer because callers may become coupled to an incomplete lowest-common-denominator model.
- **V3 contract fit:** Poor if it collapses native metadata, handoff outcomes, stream stages, or Provider-specific idempotency and cancellation semantics.
- **Conclusion:** `REJECT`
- **Basis:** `REPOSITORY_OBSERVED` — the C assessment explicitly rejects a single normalized interface as the sole abstraction because it can conceal capability differences.
- **Limitation:** This rejects a sole abstraction that erases differences; it does not reject common internal types that preserve native fields and explicit unsupported/unknown states.

### TA-07 — Agent framework options: Hermes, LangGraph, PydanticAI, OpenAI Agents SDK, AutoGen

- **Record ID:** TR1C-TA-007
- **Object:** Existing Agent frameworks as optional Agent Runtime implementations or research references, not Brain core.
- **Maturity:** The frameworks have differing release, support, and migration trajectories. Their maturity must be assessed per pinned package and version.
- **Verifiability:** The evidence index identifies official framework documentation and selected source inspections. It does not establish a current package/version/license matrix for all options.
- **Dependency cost:** Varies by language, state model, tool ecosystem, checkpointing, tracing, and runtime dependencies.
- **Lock-in risk:** Moderate to high where application logic relies on framework-specific sessions, checkpoint formats, retry counters, or tool orchestration semantics.
- **V3 contract fit:** Acceptable only if the framework remains an execution client and does not become canonical Memory, authenticated Principal authority, or Brain lifecycle authority.
- **Conclusion:** `HOLD`
- **Basis:** `NOT_VERIFIED` — the available research index records documentation and selected inspections, but exact current package pins, licenses, support posture, and comparative conformance are incomplete.
- **Limitation:** No framework is selected or approved. A bounded prototype may be proposed separately after exact package/version/license review; production selection is not supported by this evidence.

### TA-08 — Rust/Tokio as the C runtime implementation stack

- **Record ID:** TR1C-TA-008
- **Object:** Rust with Tokio for a C integration runtime, as distinct from the project's broader language direction.
- **Maturity:** Rust and Tokio are established technologies; their suitability for the exact C workload is not established by general maturity.
- **Verifiability:** The repository records Rust as an A-side candidate direction and explicitly leaves Tokio selection to an ADR/prototype.
- **Dependency cost:** Requires Rust async expertise, runtime conventions, SDK compatibility review, and build/test maintenance.
- **Lock-in risk:** Moderate; language and async-runtime choices affect SDKs, interfaces, and operational tooling.
- **V3 contract fit:** Neutral at the semantic level; the language does not itself enforce identity, idempotency, evidence, or authority separation.
- **Conclusion:** `HOLD`
- **Basis:** `REPOSITORY_OBSERVED` — the technology-layer assessment records Rust/Tokio as a candidate and states that Tokio requires further ADR/prototype validation.
- **Limitation:** No C-specific prototype, SDK compatibility matrix, or workload benchmark is established. `NOT YET MEASURED`. A's language direction does not constitute C runtime approval.

### TA-09 — Explicit Attempt state machine and provider-specific retry

- **Record ID:** TR1C-TA-009
- **Object:** Explicit Request/Attempt identity, bounded retry policy, idempotency scope, and reconciliation before retrying ambiguous handoffs.
- **Maturity:** The pattern is consistent with the existing C canonical integration requirements and failure semantics.
- **Verifiability:** The repository contains explicit requirements for stable Request/Attempt identity, reconciliation, immutable late/duplicate observations, and no blind retry.
- **Dependency cost:** Moderate; requires durable identifiers, state transitions, reconciliation adapters, and fault-injection fixtures.
- **Lock-in risk:** Low if the state machine is C-owned and Provider-specific behavior remains adapter metadata rather than being falsely standardized.
- **V3 contract fit:** Strong; it preserves stage distinctions and prevents timeout or missing ACK from being treated as proof of non-execution.
- **Conclusion:** `ADOPT`
- **Basis:** `REPOSITORY_OBSERVED` — the C canonical integration contract and failure-semantics source define these bounded requirements. This adopts the C-side integration practice only, not any Provider's idempotency guarantee.
- **Limitation:** Runtime implementation and end-to-end recovery conformance remain `NOT YET MEASURED`. Provider-specific retry safety still requires pinned Provider evidence.

### TA-10 — Streaming, serialization, and telemetry support

- **Record ID:** TR1C-TA-010
- **Object:** Provider-native stream parsing with an internal event envelope; JSON Schema for versioned external envelopes; Serde for Rust mapping; OpenTelemetry and redacted structured logs for correlation.
- **Maturity:** These are established technology families, but exact implementation versions and behavior vary.
- **Verifiability:** The evidence index identifies official streaming, Structured Outputs, OpenTelemetry context propagation, and relevant protocol documentation. The repository also records that SSE/WebSocket guarantees are not interchangeable and I approval is required for privacy/audit.
- **Dependency cost:** Moderate; requires versioned schemas, stream fixtures, redaction rules, trace propagation, and compatibility tests.
- **Lock-in risk:** Moderate if Provider-native stream events are discarded or if telemetry conventions become an implicit business contract.
- **V3 contract fit:** Good only when stream stages and native metadata are preserved, telemetry remains non-authoritative, and privacy controls are approved by I.
- **Conclusion:** `TRIAL`
- **Basis:** `OFFICIAL_DOC_VERIFIED` — the evidence index identifies official OpenAI streaming/Structured Outputs documentation and OpenTelemetry context propagation documentation for the limited capabilities stated. `REPOSITORY_OBSERVED` — C records the need to preserve native stream metadata and keep telemetry separate from audit authority.
- **Limitation:** Exact SDK versions, stream recovery, cancellation, trace redaction, overhead, and production privacy approval are not established. These remain `NOT YET MEASURED` or pending the relevant Owner.

## 4. C-side conclusion summary

| Grade | Count | Scope |
|---|---:|---|
| `ADOPT` | 1 | Explicit Attempt identity, bounded retry, and reconciliation as C-side integration requirements |
| `TRIAL` | 3 | Modular integration layer; Provider-specific adapters with capability registry; streaming/serialization/telemetry support |
| `HOLD` | 5 | Direct Provider calls as shared baseline; central gateway; distributed services; Agent framework selection; Rust/Tokio runtime selection |
| `REJECT` | 1 | A sole universal normalized Provider interface that erases native semantics |

These grades are C-side research dispositions, not cross-owner approvals. In particular:

- `ADOPT` does not adopt a Provider's retry/idempotency behavior, H protocol, I authorization mechanism, D lifecycle mechanism, B/Storage persistence mechanism, or G Applied mechanism.
- `TRIAL` authorizes only a bounded experiment within C's authority; it does not authorize production rollout.
- `HOLD` means the evidence or authority prerequisites are not met.
- `REJECT` is limited to the stated use and does not claim that the underlying technology is universally unsuitable.

## 5. Explicitly out of scope and not selected by C

C does not select or approve:

1. Provider vendors, Provider model families, Provider account plans, or Provider-specific production routing policy — H and the relevant system Owners retain their authority.
2. Domain schemas, canonical Memory representation, claim truth policy, or storage engine — B and Storage retain their respective authority.
3. Authentication, Principal registry, cryptographic key registry, delegation, or authorization engine — I retains authority.
4. Canonical lifecycle, Forget implementation, revocation fences, or physical erasure guarantees — D and the relevant storage authority retain their authority.
5. ContextVersion, Applied predicate, Applied evidence, or delivery authority — G retains authority.
6. System deployment topology and cross-component architecture — A retains authority.

No Provider, framework, database, protocol version, production security profile, or deployment topology is approved by this assessment. No comparative performance benchmark, production failure test, or end-to-end integration result is claimed. Where evidence is absent or not measured, retain `NOT_VERIFIED` or `NOT YET MEASURED` as applicable.
