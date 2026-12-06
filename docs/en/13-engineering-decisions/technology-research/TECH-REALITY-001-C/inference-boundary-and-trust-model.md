# Inference Boundary and Trust Model / 推理边界与信任模型

## 1. Purpose and status

This document defines the inference integration boundary and the trust distinctions that must remain explicit when model output, Provider evidence, tool observations, and candidate Memory move through the system.

**Status:** C-owned integration semantics proposed; not cross-owner wire-frozen.

This document does not freeze the wire protocol, authorization policy, Claim semantics, canonical Memory lifecycle, or derived-memory implementation owned by other Owners. Where another Owner controls a decision, this document records the dependency and the constraint C must respect.

## 2. Authority and ownership boundaries

### 2.1 C-owned integration boundary

C owns the recording and correlation of inference requests, Provider handoff evidence, received output, parsing/validation evidence available at the integration boundary, and provenance links needed to submit a candidate to Brain.

C does not own the meaning of a domain Claim, the authority to grant permissions, the canonical decision to accept or commit Memory, or the rules that determine whether derived Memory is produced or applied.

### 2.2 Referenced Owner decisions

- **B — epistemic and Claim semantics:** B determines the meaning and interpretation of epistemic status, Claims, conflicts, and domain evidence. This document does not redefine those semantics.
- **D — canonical lifecycle:** D determines canonical Memory acceptance, rejection, commit, and lifecycle transitions. Candidate submission is not a D decision.
- **E — derived-memory production:** E determines derived-memory pipeline behavior and its acceptance rules. C preserves provenance and does not declare derived output canonical.
- **I — authorization and trust authority:** I determines principal/action/resource/scope authorization, issuer/key trust, grants, delegation, and revocation authority. C records the relevant decision evidence and does not grant authority.
- **H — BMCP and Adapter protocol:** H owns BMCP wire and Adapter protocol decisions. The phase constraints below are integration constraints, not a replacement H protocol specification.
- **G — Applied state:** G determines its own application semantics. An inference response or candidate submission does not establish G Applied.
- **Storage — persistence mechanics:** Storage owns its storage implementation and guarantees. This document does not define a new storage contract.

These are references to the controlling Owners. The statements here constrain C's integration behavior only; they do not freeze or supersede another Owner's contract.

## 3. Inference stages are distinct

The following stages are separate observations or decisions:

1. Input captured or received.
2. `InferenceRequest` frozen with immutable identity and request digest.
3. Provider handoff attempted and its outcome recorded.
4. Provider execution start or completion observed, where the Provider interface exposes that evidence.
5. Output received; a stream may be partial.
6. Output parsed against its declared format or schema.
7. Output validated against applicable domain and safety constraints.
8. `ToolCallProposal` emitted by the model, if any.
9. Tool authorization evaluated by I and execution performed under the Tool's execution identity.
10. Tool result observed and its evidence/provenance attached.
11. Candidate Memory submitted to Brain.
12. D accepts, rejects, or commits under the canonical lifecycle; E handles derived assets under E's rules.
13. G Applied evaluated as a separate context-inclusion predicate.

**[TR1C-MUST-01]** C MUST preserve the identity and evidence of each applicable stage rather than collapsing multiple stages into one success state.

**[TR1C-MUST-02]** C MUST preserve the distinctions `HANDOFF_ACCEPTED ≠ Inference Completed ≠ Output Received ≠ Validated ≠ Brain Commit ≠ G Applied`.

**[TR1C-MUSTNOT-01]** C MUST NOT treat Provider handoff acceptance as proof that inference completed, output was received, output was validated, Brain committed a candidate, or G applied the result.

**[TR1C-MUSTNOT-02]** C MUST NOT collapse request acceptance, Provider execution, output receipt, parsing, validation, tool execution, candidate submission, canonical commit, and context application into one interchangeable status.

## 4. Trust dimensions and trust layers

Trust is not a single scalar and is not interchangeable with truth, confidence, epistemic status, evidence strength, or authorization. The integration record distinguishes at least:

- **Origin/authentication:** who or what emitted the data, and how that source was authenticated.
- **Integrity:** whether the relevant bytes or declared semantic projection match the applicable digest or signature.
- **Provenance:** the source and derivation lineage.
- **Validation:** which independent rules or checkers ran, under which version and scope, and with what result.
- **Epistemic status:** B's applicable status, such as Observed, Reported, Inferred, Verified, Disputed, or Retracted.
- **Authorization:** I's decision for an actor, action, resource, scope, and applicable policy state.

The following trust layers are distinct:

1. **Source trust:** whether the asserted emitter or source is authenticated and whether the evidence is intact.
2. **Content trust:** whether the content has passed the applicable validation for its intended use.
3. **Authorization trust:** whether a trusted authority has established that the actor may perform the relevant action on the relevant resource and scope.
4. **Factual trust:** whether the proposition is supported as a fact under B's epistemic and evidence rules.

**[TR1C-MUST-03]** C MUST represent source trust, content trust, authorization trust, and factual trust as distinct dimensions; evidence for one layer MUST NOT be silently promoted into evidence for another layer.

**[TR1C-MUST-04]** Each trust assertion recorded by C MUST identify the layer it supports and the evidence or Owner decision on which it relies.

## 5. Model output and Provider evidence

Model output is candidate data. It may contain assertions, summaries, proposed actions, tool-call proposals, or structured extraction. Its presence in a response does not establish that the content is true, authorized, independently validated, or suitable for canonical Memory.

Provider signatures or attestations can support source trust and integrity only within the applicable registered trust profile. They can establish that a statement or payload originated from a particular Provider boundary and that the covered content has not changed under the relevant verification procedure. They do not establish the real-world truth of the statement.

A Provider's handoff acknowledgement, execution status, or completion indication is evidence about the Provider interaction. Its exact meaning depends on the Provider interface and its registered evidence profile.

**[TR1C-MUST-05]** C MUST treat Model Output as candidate data rather than verified fact and MUST preserve its model/Provider provenance when the applicable retention rules permit.

**[TR1C-MUST-06]** C MUST interpret a Provider signature only as evidence of source and integrity within its registered trust profile, not as evidence that the signed proposition is true in the real world.

**[TR1C-MUSTNOT-03]** C MUST NOT treat a model's self-critique, self-rating, confidence statement, or repetition of its own output as independent validation.

**[TR1C-MUSTNOT-04]** C MUST NOT infer factual truth, authorization, or domain validity solely from Provider identity, Provider acceptance, Provider completion, or a Provider signature.

## 6. Authorization evidence

Authorization is an I-owned decision. C may carry or correlate authorization evidence issued by the controlling authority, but C does not create the authority represented by that evidence.

Authorization evidence must be bound to the applicable actor/principal, action, resource, scope, policy or authorization state, and the operation for which it is presented. The exact evidence format and policy semantics remain controlled by I.

**[TR1C-MUST-07]** C MUST obtain authorization evidence from the trusted authorization boundary or another I-approved source and preserve its provenance and applicable scope.

**[TR1C-MUSTNOT-05]** An Agent, model output, client-supplied field, or untrusted Tool result MUST NOT create, mint, assert, or replace Authorization Evidence.

**[TR1C-MUSTNOT-06]** C MUST NOT interpret a model-proposed action, a Tool capability declaration, or a client-provided identity field as an authorization decision.

## 7. Taint and trust propagation

Taint describes the trust limitations and provenance of data. It is not removed merely because data has been retrieved, transformed, summarized, compressed, projected, or passed through another Agent.

The relevant propagation boundaries include:

- Search results and search-derived snippets.
- Read operations and retrieved source content.
- Compression, summarization, chunking, and context reduction.
- Projection, extraction, normalization, and serialization.
- Agent-to-Agent handoff, delegation, and context inclusion.
- Tool outputs and any candidate derived from those outputs.

**[TR1C-MUST-08]** C MUST preserve applicable taint labels and provenance across Search, Read, Compression, Projection, and Agent boundaries, including transformations that change representation or reduce detail.

**[TR1C-MUST-09]** When a transformation combines data with different trust or taint states, C MUST retain enough lineage to identify the contributing sources and MUST NOT silently assign the combined result a stronger trust state than its supporting evidence.

**[TR1C-MUSTNOT-07]** C MUST NOT clear taint solely because content was successfully retrieved, parsed, compressed, summarized, projected, or forwarded by an Agent.

**[TR1C-MUSTNOT-08]** C MUST NOT treat `Verified Read` as `Content Trusted`; successful retrieval proves neither content truth nor suitability for a new use.

## 8. Validation and trust elevation

Trust elevation is not an automatic monotonic ladder. A validation result is scoped to the method, verifier, source material, time, and intended use that it actually covers.

A verifier may create a new validation event. The event is additive evidence and does not rewrite the original source or erase earlier provenance. Independent corroboration requires independent source lineage; multiple copies or paraphrases of the same model response do not become independent sources.

**[TR1C-MUST-10]** A validation event recorded by C MUST identify, where available, the validation method/version, verifier identity, source references, time, scope, and result.

**[TR1C-MUST-11]** C MUST preserve the original provenance and prior validation history when a new validation event is added.

**[TR1C-MUST-12]** C MUST treat corroboration as independent only when the supporting evidence has independent source lineage under the applicable B evidence rules.

**[TR1C-MUSTNOT-09]** C MUST NOT treat repeated copies, rephrasings, or derivative summaries of one model response as independent corroboration.

## 9. Revocation, correction, and current validity

Revocation, source correction, issuer/key compromise, or withdrawal of trust is a change in the current trust state. It does not erase the historical fact that earlier evidence was received or relied upon.

The authority and policy for revocation are owned by I or the relevant source Owner. C's responsibility is to preserve the event and make the changed state visible to downstream consumers.

**[TR1C-MUST-13]** A revocation, correction, or trust-withdrawal event MUST produce a traceable new status or reconciliation event that identifies the affected evidence and its relationship to the prior state.

**[TR1C-MUST-14]** C MUST expose the current validity state and relevant revocation or reconciliation evidence to downstream consumers that rely on the affected evidence.

**[TR1C-MUSTNOT-10]** C MUST NOT implement revocation by silently deleting or rewriting the historical evidence record.

**[TR1C-MUSTNOT-11]** C MUST NOT continue to present affected evidence as currently valid merely because it was valid or accepted at an earlier time.

## 10. Candidate Memory boundary

Potential candidate inputs may include:

- Explicit user statements with source identity and scope.
- Authenticated external records.
- Observed Tool results with verifiable execution identity.
- Validated structured extraction linked to source evidence.

Candidate submission is a handoff to the Brain-owned lifecycle. It is not a canonical acceptance, commit, or Applied event.

High-impact, disputed, external-world, financial, safety, identity, or destructive-action claims require independent validation under the applicable B/D/E rules. Inferred summaries retain their source lineage and remain Inferred unless a declared verification procedure succeeds.

**[TR1C-MUST-15]** Candidate Memory submitted by C MUST retain the available source references, provenance, execution identity where applicable, validation evidence, and relevant event/recording times.

**[TR1C-MUST-16]** C MUST preserve the Inferred status of inferred summaries unless a declared verification procedure succeeds and the applicable Owner rules permit a status change.

**[TR1C-MUST-17]** C MUST treat Canonical Domain Evidence as established only when accepted under the applicable B/D/E rules.

**[TR1C-MUSTNOT-12]** C MUST NOT declare candidate submission to be Canonical Memory acceptance, Brain Commit, or G Applied.

**[TR1C-MUSTNOT-13]** C MUST NOT promote an unvalidated model assertion or inferred summary to factual status merely by submitting it as a candidate.

## 11. Conflicts and evidence lineage

Conflicting model outputs create competing Claims or Evidence. They do not establish truth through majority vote. The interpretation of the conflict and the meaning of each Claim remain B-owned.

Where retention rules permit, preserve model/Provider/version, prompt or request digest, independent source references, `event_time`, and `recorded_at`. E owns the derived-memory pipeline; D owns canonical lifecycle decisions; C preserves invocation and output provenance.

**[TR1C-MUST-18]** C MUST preserve distinguishable provenance for conflicting outputs and the available model/Provider/version and request identity or digest.

**[TR1C-MUST-19]** C MUST preserve `event_time` and `recorded_at` as distinct temporal attributes when those values are available.

**[TR1C-MUSTNOT-14]** C MUST NOT resolve conflicting model outputs by majority vote or declare a winning Claim on behalf of B.

## 12. Audit and observability boundary

Trace data and ordinary application logs support diagnosis and correlation. Their presence does not by itself make them immutable audit evidence. The authoritative audit and retention guarantees remain with the applicable Owner and Storage contract.

**[TR1C-MUST-20]** C MUST distinguish operational traces/logs from evidence that is explicitly covered by an applicable immutable audit guarantee.

**[TR1C-MUSTNOT-15]** C MUST NOT describe an ordinary trace, application log, or correlation record as immutable audit evidence unless the applicable Owner and Storage guarantees establish that property.

## 13. BMCP phase boundary

The BMCP phase distinction is a constraint on integration behavior and remains subject to H's controlling protocol contract.

**[TR1C-MUST-21]** During Phase 1, BMCP integration MUST remain read-only.

**[TR1C-MUST-22]** Phase 2 write behavior and multi-Agent Principal Registry behavior MUST remain gated to Phase 2 and to the applicable Owner-controlled authorization and protocol decisions.

**[TR1C-MUSTNOT-16]** C MUST NOT infer Phase 2 write permission or multi-Agent Principal Registry availability from Phase 1 read access, Provider capability, or Agent configuration.

## 14. Explicit non-equivalence summary

The following distinctions are normative and must remain visible in implementation evidence and review:

- `HANDOFF_ACCEPTED ≠ Inference Completed ≠ Output Received ≠ Validated ≠ Brain Commit ≠ G Applied`.
- `Verified Read ≠ Content Trusted`.
- Model output is candidate data, not verified fact.
- Provider signature proves only the source/integrity properties covered by its trust profile, not real-world truth.
- Authorization Evidence must originate from a trusted authorization boundary, not from an Agent or client.
- Taint propagates across Search, Read, Compression, Projection, and Agent boundaries.
- Revocation creates a traceable new state or reconciliation event.
- Trace/ordinary logs are not immutable audit evidence by default.
- Phase 1 BMCP is read-only; Phase 2 write and multi-Agent Principal Registry behavior remain phase-gated.
