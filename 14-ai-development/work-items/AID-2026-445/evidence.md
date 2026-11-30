---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-445/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Evidence transcribed from the supplied Issue #1214 body and comments. Repository application, local validation, CI, independent review, merge, and Owner acceptance remain unverified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-445"
      - "Issue #1214"
      - "Brain runtime status"
      - "external Adapter pilot"
      - "README entry-point decision recording"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Evidence record: Issue #1214 README project-boundary recording

## 1. Evidence source and scope

The source material for this evidence record is the supplied Issue #1214 body and its complete supplied comment history.

The two attributable comments central to this Work Item are:

- Comment ID `7174536323`, dated `2026-11-25T21:02:49Z`, by `@oahcom`.
- Comment ID `7183406000`, dated `2026-11-26T05:20:58Z`, by `@oahcom`.

This record distinguishes:

- Existing entry-point statements reported by the Issue.
- The Owner's decision recorded in the Issue comments.
- The outstanding documentation-recording gap.
- Facts that have not been independently verified by this authoring session.

The Issue is the decision and evidence carrier. This Work Item does not supersede it.

## 2. Existing root README measurement

Issue #1214 reports the following root README facts:

- The Project Status table describes the repository as architecture specifications and system-contract design.
- The Project Status table states: `Product-level runtime — Not started`.
- The root README explains that the repository contains limited reference models, validators, and conformance tests, but no integrated product runtime.

The measured ambiguity is not that the root README claims an integrated runtime exists. It is that the external pilot's activity is not clearly distinguished from Brain's product-runtime status in the other entry point.

## 3. Existing docs/README measurement

Issue #1214 reports that `docs/README.md`:

- States that the `ai-memory-adapter` pilot has started MVP development.
- References MVP Architecture Decisions dated `2026-11-20`.
- Links to `docs/architecture-convergence` and `14-ai-development` ADR material.
- Does not explicitly identify the pilot as an external integration/consumer project.
- Does not clearly state that the pilot is not Brain's own product runtime.
- Does not clearly distinguish candidate/review or external governance material from approved Brain architecture specifications.

The Issue does not provide a numerical count of affected lines or occurrences. No such count is asserted here.

## 4. Related boundary evidence

### 4.1 Issue #1098

Issue #1214 states that the project boundary established by #1098 places Session Ops and the AI-development-governance Agent Adapter outside Brain.

The required boundary explicitly includes:

- Session Ops
- WorkItem
- SessionLink
- AI-development-governance Agent Adapter

These must remain outside Brain's canonical model and module map.

### 4.2 Issue #1197

Issue #1214 states that #1197 records the current Brain implementation binding as:

`DEFERRED_TO_ENGINEERING_PHASE`

It also states that historical bounded Phase 1 domain artifacts do not authorize a new production runtime.

No new interpretation of #1197 is introduced by this Work Item.

### 4.3 Issue #479

Issue #1214 explicitly assigns canonical-source versus mirror/orphan-root classification to #479.

The present Work Item must link to #479 and must not duplicate or reopen its decision or path inventory.

## 5. Attributable Owner decision

### 5.1 Comment 7174536323

The Owner comment applies D-12 to the README entry points.

The recorded decision establishes:

1. `ai-memory-adapter` is an external integration/consumer pilot.
2. The pilot uses or evaluates Brain contracts.
3. The pilot is not a Brain internal module.
4. The pilot does not constitute the Brain product runtime.
5. No integrated Brain product runtime is authorized or started.
6. A change to that product-runtime status requires an attributable Owner decision.
7. MVP architecture-convergence and `14-ai-development` artifacts are candidate/review or external development-governance material, not approved Brain architecture specifications.
8. Session Ops, WorkItem, SessionLink, and the governance Agent Adapter remain external.

The comment explicitly records:

`Disposition: DECIDED (Owner, this comment).`

It also says that the recording change is a work item and that until it lands the documents remain CANDIDATE and nothing enforces the decision.

This is an Owner decision, not an independent measurement or implementation result.

### 5.2 Comment 7183406000

The subsequent comment identifies the recording target:

`README.md + docs/README (status labels)`

It records:

`Accountable for recording: NOT_ASSIGNED.`

It further states that the decision is DECIDED in the Issue thread and UNRECORDED in the corpus until the recording change lands.

This Work Item is the proposed carrier for that recording change.

The comment does not establish that the documentation has already been changed.

## 6. Required acceptance measurements

Issue #1214 specifies the following acceptance conditions:

| Acceptance item | Required state |
|---|---|
| Root README and docs/README Brain product-runtime status | Consistent |
| ai-memory-adapter | Explicitly external |
| Adapter role | Integration/consumer pilot |
| External governance tools | Not Brain modules or canonical domain objects |
| MVP architecture-convergence artifacts | Candidate/review unless separately ratified and promoted |
| Production implementation authorization | Not inferred from pilot |
| EN/ZH-CN entry points | Same boundary |

The Issue also requires that the external pilot cannot be cited as evidence that any of the following have been completed:

- Brain production implementation.
- Deployment topology.
- Production reliability.
- Forget guarantees.

No acceptance result is claimed in this evidence record.

## 7. Repository observations and verification limits

The supplied base SHA is:

`6016cef8bf7b600b8590457402f1c6a2dd7fb399`

The repository's root README and docs/README were read at the supplied base.

The observed root README Project Status includes the statement `Product-level runtime — Not started`.

The observed docs/README includes the statement that the `ai-memory-adapter` pilot has started MVP development.

The observed entry-point content therefore supports the ambiguity described by Issue #1214.

The repository tree also contains the referenced architecture-convergence material and 14-ai-development ADR material.

The following remain unverified:

- No documentation change has been applied by this authoring session.
- No local diff has been inspected after application.
- No local validation command has been executed.
- No CI result has been observed.
- No independent review has been performed.
- No Owner acceptance of the proposed implementation has been recorded.
- No merge has occurred as a result of this Work Item.

## 8. Identifier allocation evidence

The main-tree directory inventory returned 217 directories matching the `AID-2026-NNN` form.

The highest numbered directory returned was:

`AID-2026-437`

The next sequential candidate was:

`AID-2026-445`

The open pull-request listing returned 12 open PRs:

`#1751, #1749, #1748, #1743, #1742, #1733, #1723, #1710, #1706, #1704, #1699, #1685`

Every returned open PR body was checked for the literal candidate `AID-2026-445`.

No occurrence was found.

This records the observed allocation check at authoring time. It does not provide an atomic reservation or guarantee against concurrent allocation.

## 9. Evidence interpretation

The distinction between decision and implementation is mandatory.

The Owner's decision is attributable and recorded in Issue #1214.

The repository entry-point recording remains the outstanding task identified by the Owner.

The fact that an external Adapter pilot is active does not change Brain product-runtime authorization.

The fact that an architecture-convergence document exists does not establish its approval.

The fact that a governance artifact exists does not make it a Brain canonical domain object.

The existence of the Issue decision does not mean the repository's README entry points already enforce it.

## 10. Non-claims

This evidence record does not claim:

- That Brain Runtime has been implemented.
- That Brain Runtime implementation is authorized.
- That the external Adapter pilot is a Brain internal module.
- That the pilot establishes production deployment or reliability.
- That Forget guarantees are completed.
- That architecture-convergence proposals have been approved.
- That the source-hierarchy decision in #479 has been resolved.
- That the README recording change has landed.
- That CI has passed.
- That an independent review has occurred.
- That Owner acceptance has been obtained.
- That the Work Item has been merged.

The Work Item is a documentation-recording task with implementation and acceptance still pending.
