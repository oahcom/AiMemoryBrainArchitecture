---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Documentation Task: Agent Integration Pillar A Alignment

Work item: AID-2026-946
Repository: oahcom/AiMemoryBrainArchitecture
Branch: docs/agent-integration-pillar-a-alignment

## Objective

Align Agent Integration Pillar A documentation with the
owner's staged context degradation, capability projection,
cache policy, delivery replay, and currentness directions.

Document candidate architecture and operational boundaries
without silently upgrading candidate material into approved
normative contracts.

## Owner's staged degradation direction

Document the staged degradation model and its operational
consequences, including:
- Stage 0 through Stage 3.
- Explicit separation of capability tiers, context tiers,
  and operational stages.
- Context projection changes requiring context_version
  advancement.
- Cache policy as a performance decision, not a capability
  authorization decision.
- High-Cache restrictions on prefix-position degradation.
- Explicit retirement and recall behavior.

## Two hard prerequisites

1. Stage 0..3 must not be represented as either CapabilityTier
   or ContextTier. Keep the three classification systems
   explicitly distinct.

2. Changes to context projection must increment context_version.
   Cache tiers must not change capability authorization.
   High-Cache must prohibit prefix-internal position degradation.

## Required documentation changes

Update or add exactly these seven documentation items:

1. adapter-capability-tiers.md
2. adapter-capability-tiers.zh-CN.md
3. context-staging-and-cache-policy.md
4. context-staging-and-cache-policy.zh-CN.md
5. delivery-replay-and-currentness.md
6. delivery-replay-and-currentness.zh-CN.md
7. steward-adoption-baseline.json

The two capability-tier documents must clarify the distinction
between Stage 0..3, CapabilityTier, and ContextTier, the
context_version rule, cache authorization boundaries, and
the High-Cache restriction.

The context-staging documents must cover:
- Stage ladder and state machine.
- Three separate classification ladders.
- Cache tier and operation boundary matrix.
- C/B = H·r + (1-H)·w.
- Retirement and recall behavior.

The delivery-replay documents must cover:
- Replay disposition table.
- Four currentness references.
- Stage migration evidence.
- Relationship with the existing approved contract.

Refresh steward-adoption-baseline.json using:
python scripts/check_document_management.py --list-missing --json

## Bilingual and governance constraints

1. Keep English and Chinese documents side by side under
   07-agent-integration/.
2. Do not create new docs/en or docs/zh-CN Markdown files.
3. Do not add bilingual_counterpart blocks to the two new
   documents; follow the existing adapter-capability-tiers
   convention.
4. Use only these status terms in candidate materials:
   CANDIDATE
   TO_VALIDATE
   OPEN
5. Do not represent candidate content as approved or normative.
6. Do not modify the body of the already-approved
   applied-evidence-contract.md in the repository root,
   docs/en, or docs/zh-CN.
7. Keep all new candidate material external to those
   approved contract documents.
8. Preserve existing governance and bilingual-document
   constraints.

## Validation expectations

Run:
python scripts/check_document_management.py --require-changed origin/main

Run:
python scripts/check_bilingual_docs.py

Record actual results without claiming that unrelated
pre-existing errors are attributable to this work item.

## Non-goals

Do not revise approved contract content.
Do not introduce new governance schemas.
Do not create duplicate bilingual directory structures.
Do not claim independent approval, review, or acceptance.

Deliver the seven specified documentation changes and
record their validation evidence separately from code work.
