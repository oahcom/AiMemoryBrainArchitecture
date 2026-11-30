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
        - "14-ai-development/work-items/AID-2026-445/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Prompt authored from the supplied Issue #1214 body and comments; repository application, local validation, CI, independent review, merge, and Owner acceptance are not verified."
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
      - "Brain product runtime status"
      - "external ai-memory-adapter integration consumer pilot"
      - "README entry-point project boundary"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Task: Align README entry points on Brain runtime status and external Adapter boundary (AID-2026-445)

You are the sole content author for this Work Item. The delegated execution operator will apply the complete text you provide, without editorial rewriting, run local checks, commit, open a pull request, wait for required checks, and return the PR link to Issue #1214.

Every deliverable must be complete and directly applicable. Do not use ellipses, omitted sections, or instructions to preserve unspecified content.

## 1. Repository and execution context

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Branch: `feat/2026-11-30-issue-dispatch-pilot`
- Base: `origin/main`
- Base commit: `6016cef8bf7b600b8590457402f1c6a2dd7fb399`
- Related issue: #1214
- Work Item: `AID-2026-445`
- Date: 2026-11-30
- Class: DOC/GOVERNANCE
- Risk: R1

The authoritative task facts are the supplied Issue #1214 body and its comments, especially:

- Owner decision comment `7174536323`.
- Accountability and recording-target comment `7183406000`.

Do not infer an additional Owner decision from the existence of this Work Item.

## 2. Background and established decision

Issue #1214 identifies a contradiction in the project's entry points.

The root README describes the Brain repository as architecture specifications and system-contract design. Its Project Status table states:

`Product-level runtime — Not started`

It also explains that limited reference models, validators, and conformance tests do not constitute an integrated product runtime.

The existing `docs/README.md` says the `ai-memory-adapter` pilot has started MVP development. However, it does not clearly distinguish this external integration/consumer project from Brain's own product runtime.

This ambiguity creates several risks:

1. Readers may interpret the external Adapter pilot as Brain Runtime implementation.
2. External Adapter development may be mistaken for authorization to implement Brain Runtime, storage integration, or deployment.
3. AI-development-governance artifacts may be treated as Brain internal architecture or canonical domain objects.
4. Candidate architecture documents may be interpreted as approved specifications.
5. The project may appear to have begun product runtime implementation when only an external consumer/pilot is under development.

### 2.1 Attributable Owner decision

Issue comment `7174536323` records the Owner decision applying D-12 to the README entry points.

The decision is:

1. `ai-memory-adapter` is an external integration/consumer pilot. It uses or evaluates Brain contracts. It is not a Brain internal module and does not constitute the Brain product runtime.
2. No integrated Brain product runtime is authorized or started. This status changes only through an attributable Owner decision.
3. MVP architecture-convergence and `14-ai-development` artifacts are candidate/review or external development-governance material, not automatically approved Brain architecture specifications.
4. The boundary established by Issue #1098 remains: Session Ops, WorkItem, SessionLink, and the governance Agent Adapter are external.

The Owner explicitly states that this decision does not approve anything else.

### 2.2 Recording accountability

Issue comment `7183406000` identifies the recording target:

- `README.md`
- `docs/README.md`
- Status labels in both entry points.

The comment records recording accountability as `NOT_ASSIGNED` and says the decision is DECIDED in the Issue thread but UNRECORDED in the corpus until the documentation change lands.

This Work Item supplies the missing documentation recording task. Its dispatch does not itself mean the documentation has landed or that the decision is already enforced by a checker.

### 2.3 Related decisions and boundaries

Preserve these existing references without changing them:

- Issue #1098: Session Ops and the AI-development-governance Agent Adapter are external to Brain.
- Issue #1197: the current Brain implementation binding is `DEFERRED_TO_ENGINEERING_PHASE`; historical bounded Phase 1 domain artifacts do not authorize a new production runtime.
- Issue #479: canonical-source versus mirror/orphan-root authority classification is tracked separately.

Issue #479 is deliberately outside this Work Item's decision scope.

Do not reproduce its path inventory, resolve its source hierarchy, or independently decide which documents are canonical or mirrors.

## 3. Objective

Correct the two README entry points so that a reader cannot reasonably mistake the external `ai-memory-adapter` pilot for the Brain product runtime or mistake AI-development-governance activity for Brain implementation authorization.

The root README and `docs/README.md` must communicate the same project status and boundary.

The entry points must distinguish:

- Brain product-runtime status.
- External Adapter pilot activity.
- Brain architecture specifications.
- Candidate/review architecture-convergence proposals.
- External AI-development-governance artifacts.
- The separate source-hierarchy decision tracked by Issue #479.

The documentation must preserve equivalent English and Chinese meaning.

## 4. Exact modification boundary

Only these files may be changed or created:

1. `README.md`
2. `docs/README.md`
3. `14-ai-development/work-items/AID-2026-445/manifest.yaml`
4. `14-ai-development/work-items/AID-2026-445/prompt-v1.md`
5. `14-ai-development/work-items/AID-2026-445/evidence.md`
6. `14-ai-development/work-items/AID-2026-445/session-evidence.md`
7. `14-ai-development/work-items/INDEX.md`

The first two files are the only existing project entry points authorized for modification.

The remaining files are the Work Item records and INDEX registration.

Do not create another README or a new project status document.

Do not change:

- `docs/architecture-convergence/`
- `14-ai-development/adr/`
- Any architecture specification.
- Any domain model.
- Any code, test, workflow, or CI configuration.
- Any Issue body or comment.
- Any existing Work Item manifest.
- Any branch-protection or required-context configuration.

## 5. Required documentation changes

### 5.1 Root README.md

Preserve the existing bilingual structure and architecture-first positioning.

The Project Status section must explicitly state, in English and Chinese:

- Repository purpose: architecture specifications and system-contract design.
- Product-level Brain runtime: not started and not authorized.
- Reference models, validators, and conformance tests do not constitute an integrated product runtime.
- The `ai-memory-adapter` pilot is external to Brain and is an integration/consumer pilot using or evaluating Brain contracts.
- The external pilot is not a Brain internal module and does not constitute Brain Runtime implementation.

Where useful, add a concise external-pilot boundary statement near the Project Status section.

Do not remove the existing architecture-first explanation or replace it with a statement suggesting that the product runtime has started.

Do not state that the pilot's development is suspended or unauthorized. The Owner decision explicitly distinguishes the external pilot from Brain implementation.

### 5.2 docs/README.md

Correct the existing status statements that currently combine architecture design and pilot development without an explicit project boundary.

The entry point must clearly state:

- Brain remains an architecture-specification and system-contract-design project.
- No integrated Brain product runtime is authorized or started.
- `ai-memory-adapter` is an external integration/consumer pilot, not a Brain internal module.
- Pilot activity does not authorize Brain Runtime implementation, storage integration, or deployment.
- The pilot may use or evaluate Brain contracts without becoming part of Brain's canonical module map.

Preserve the existing pilot activity statement as an external project's activity, rather than deleting the fact that the pilot has started MVP development.

### 5.3 Architecture-convergence material

The entry points must distinguish candidate/review materials from approved architecture specifications.

Specifically:

- MVP architecture-convergence artifacts remain candidate/review material unless separately ratified and promoted.
- A reference to an architecture decision document does not itself confer approval.
- The existence of a proposal, ADR, review, or pilot artifact is evidence of work, not evidence of approval.
- `14-ai-development` governance artifacts are external development-governance material and are not automatically Brain architecture specifications.

Do not edit or promote the candidate documents themselves.

Do not change the existing approval state of any architecture artifact.

### 5.4 External module boundary

Preserve the Issue #1098 boundary.

The following remain external to Brain's canonical model and module map:

- Session Ops
- WorkItem
- SessionLink
- AI-development-governance Agent Adapter

Do not list these as Brain internal modules.

Do not rename or reinterpret their existing responsibilities.

### 5.5 Issue #479 reference

Add an explicit link to:

`https://github.com/oahcom/AiMemoryBrainArchitecture/issues/479`

Explain that canonical-source hierarchy, mirror status, and orphan-root classification are handled by that separate issue.

Do not repeat its path inventory.

Do not decide that an English or Chinese document is canonical merely because it appears in an entry point.

Do not change source-of-truth policy.

### 5.6 English/Chinese consistency

The root README already contains English and Chinese content.

Ensure both language sections communicate the same facts.

The `docs/README.md` entry point must also present the same boundary in its English/Chinese status descriptions. If the relevant text is presented in only one language, provide its equivalent in the other language within the existing document structure.

Do not introduce contradictory lifecycle labels or imply different authorization states between languages.

## 6. Mandatory semantic assertions

After the change, a reader must be able to answer all of these questions unambiguously:

1. Has the Brain product runtime started? No.
2. Is an integrated Brain product runtime authorized? No.
3. Has the external `ai-memory-adapter` pilot started MVP development according to the existing entry-point evidence? Yes.
4. Is that pilot a Brain internal module? No.
5. Does the pilot constitute Brain product runtime implementation? No.
6. Does external pilot activity authorize Brain storage integration or production deployment? No.
7. Are architecture-convergence MVP proposals automatically approved specifications? No.
8. Are `14-ai-development` governance artifacts automatically Brain canonical domain objects? No.
9. Are Session Ops, WorkItem, SessionLink, and the governance Agent Adapter Brain internal modules? No.
10. Where is the source-hierarchy and mirror/orphan-root decision tracked? Issue #479.

These assertions must remain equivalent in English and Chinese.

## 7. Acceptance criteria

All of the following must hold:

- [ ] Root README and docs/README describe the same Brain product-runtime status.
- [ ] Both entry points explicitly state that no integrated Brain product runtime is authorized or started.
- [ ] `ai-memory-adapter` is explicitly labeled external to Brain and as an integration/consumer pilot.
- [ ] The existing pilot activity statement is retained as external project activity.
- [ ] The pilot is not represented as Brain Runtime implementation.
- [ ] External AI-development-governance tools and artifacts are not listed as Brain modules or canonical domain objects.
- [ ] MVP architecture-convergence artifacts remain candidate/review unless separately ratified and promoted.
- [ ] The Issue #1098 external boundary is preserved.
- [ ] Issue #1197's deferred implementation binding is not contradicted.
- [ ] Issue #479 is linked for the separate source-hierarchy decision.
- [ ] EN/ZH-CN entry-point statements preserve the same boundary and authorization status.
- [ ] No production implementation or deployment authorization is inferred from the external pilot.
- [ ] No production topology, reliability, or Forget guarantee is represented as completed based on pilot activity.
- [ ] No files outside the declared modification boundary are changed.

## 8. Validation requirements

Run applicable repository checks on the exact proposed head.

At minimum:

```text
git diff --check
python scripts/check_document_management.py --require-changed origin/main
python scripts/ci/check_work_item_manifest_schema.py --tree HEAD
python scripts/ci/check_manifest_blob_pins.py --commit HEAD
python scripts/ci/check_manifest_base_pointers.py --commit HEAD --baseline scripts/ci/baselines/manifest-base-pointers.txt
python scripts/ci/check_repository_hygiene.py --base origin/main --head HEAD
python scripts/ci/check_test_reachability.py
```

Also run the applicable bilingual documentation validation and PR body/session-evidence validation.

Confirm:

- The changed-file set matches the seven-file boundary.
- Both README entry points preserve the required project boundary.
- The manifest references the exact prompt snapshot.
- Prompt SHA-256 and Git blob SHA are computed from the actual committed bytes.
- The prompt commit trace is handled by the repository's existing registration rules.
- No CI result is represented as passing before it is observed on the exact head.

Do not fabricate command output or test results.

## 9. Forbidden changes and claims

This Work Item does not authorize:

- Starting Brain Runtime implementation.
- Implementing Brain storage integration.
- Deploying Brain product services.
- Changing Brain module boundaries.
- Treating the external Adapter pilot as an internal Brain runtime.
- Promoting architecture-convergence proposals.
- Approving ADRs or architecture specifications.
- Changing canonical-source, mirror, or orphan-root classification.
- Changing Issue #1098, #1197, or #479.
- Changing Forget, retention, recovery, reliability, or security guarantees.
- Modifying code, tests, workflows, or branch protection.

Never claim:

- Brain Runtime is implemented.
- Brain Runtime is authorized.
- The external pilot constitutes a Brain production implementation.
- Production deployment is complete.
- Production reliability is established.
- Forget guarantees are completed or validated.
- Architecture-convergence proposals have been approved merely because they are linked.
- Independent review has occurred without an actual recorded review.
- Owner acceptance has occurred without an attributable acceptance record.
- CI passed without exact-head CI evidence.

## 10. Work Item and PR recording

The Work Item must be registered as:

- Work Item ID: `AID-2026-445`
- Related Issue: `#1214`
- Class: `DOC/GOVERNANCE`
- Risk: `R1`
- Status: `DISPATCHED`
- ID status: `PROVISIONAL`
- Acceptance authority: `NOT_ASSIGNED`

The PR must contain:

```text
Related issue(s): #1214

AI-assisted work: YES

Session evidence reference(s): 14-ai-development/work-items/AID-2026-445/session-evidence.md

Work Item ID: AID-2026-445
```

The per-Issue mapping must be:

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1214 | LEGACY_UNDECLARED | N/A |

The PR body must record the supplied base SHA and the actual head SHA when known.

Do not invent a PR number or commit SHA.

The issue callback comment must identify the Work Item and carrier PR once the actual PR number exists. It must explicitly state that Issue #1214 remains open.

## 11. Completion boundary

This prompt defines the intended documentation change, not its completion.

The Work Item remains pending until the delegated operator has:

1. Applied the exact authored text.
2. Calculated prompt and blob hashes mechanically.
3. Run local checks.
4. Committed the changes.
5. Opened the carrier PR.
6. Obtained the required exact-head CI results.
7. Obtained independent review.
8. Recorded any applicable Owner acceptance.
9. Merged only under the repository's applicable governance requirements.
10. Posted the PR link to Issue #1214 without closing it.

No implementation, verification, review, merge, or acceptance result is asserted by this prompt.
