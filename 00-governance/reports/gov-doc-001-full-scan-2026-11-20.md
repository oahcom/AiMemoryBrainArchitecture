---
document_metadata:
  steward: "I — Security & Governance Architect"
  domain: security-governance
  role: review-report
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "No approval record exists in this repository; recorded as NOT_RECORDED rather than inferred."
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
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# GOV-DOC-001 Full Repository Structural Scan / 全仓结构扫描

- Source revision / 扫描源 Commit: `568b847ce39f30071f35355ee0fb6f2300e00708`
- Tracked files / Git 跟踪文件: 787
- In-scope Markdown files / 范围内 Markdown: 389
- Explicit exclusions / 明确排除: 105
- Missing counterpart violations / 缺少双语对应项: 83
- Scan type / 扫描类型: path-existence only; semantic parity and authority are not evaluated.

## Violation inventory / 违规清单

| # | Source path | Missing counterpart |
|---:|---|---|
| 1 | `06-memory-context/README.md` | `docs/en/06-memory-context/README.md AND docs/zh-CN/06-memory-context/README.md` |
| 2 | `06-memory-context/context-architecture.md` | `docs/en/06-memory-context/context-architecture.md AND docs/zh-CN/06-memory-context/context-architecture.md` |
| 3 | `06-memory-context/context-budget-and-sufficiency.md` | `docs/en/06-memory-context/context-budget-and-sufficiency.md AND docs/zh-CN/06-memory-context/context-budget-and-sufficiency.md` |
| 4 | `06-memory-context/context-edit-operations.md` | `docs/en/06-memory-context/context-edit-operations.md AND docs/zh-CN/06-memory-context/context-edit-operations.md` |
| 5 | `06-memory-context/context-manager.md` | `docs/en/06-memory-context/context-manager.md AND docs/zh-CN/06-memory-context/context-manager.md` |
| 6 | `06-memory-context/context-reconciliation.md` | `docs/en/06-memory-context/context-reconciliation.md AND docs/zh-CN/06-memory-context/context-reconciliation.md` |
| 7 | `06-memory-context/context-versioning.md` | `docs/en/06-memory-context/context-versioning.md AND docs/zh-CN/06-memory-context/context-versioning.md` |
| 8 | `06-memory-context/phase-3.6.2-g-jf10-coc-bridge-applied-evidence-acceptance.md` | `docs/en/06-memory-context/phase-3.6.2-g-jf10-coc-bridge-applied-evidence-acceptance.md AND docs/zh-CN/06-memory-context/phase-3.6.2-g-jf10-coc-bridge-applied-evidence-acceptance.md` |
| 9 | `06-memory-context/phase-3.6.3-g-coc-durable-protocol-applied-boundary-acceptance.md` | `docs/en/06-memory-context/phase-3.6.3-g-coc-durable-protocol-applied-boundary-acceptance.md AND docs/zh-CN/06-memory-context/phase-3.6.3-g-coc-durable-protocol-applied-boundary-acceptance.md` |
| 10 | `06-memory-context/phase-3.6.4-g-prepared-participant-gid-applied-acceptance.md` | `docs/en/06-memory-context/phase-3.6.4-g-prepared-participant-gid-applied-acceptance.md AND docs/zh-CN/06-memory-context/phase-3.6.4-g-prepared-participant-gid-applied-acceptance.md` |
| 11 | `06-memory-context/phase-3.6.5-g-restore-reconciliation-consumer-acceptance.md` | `docs/en/06-memory-context/phase-3.6.5-g-restore-reconciliation-consumer-acceptance.md AND docs/zh-CN/06-memory-context/phase-3.6.5-g-restore-reconciliation-consumer-acceptance.md` |
| 12 | `06-memory-context/phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md` | `docs/en/06-memory-context/phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md AND docs/zh-CN/06-memory-context/phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md` |
| 13 | `06-memory-context/phase-3.8.4-g-c-provider-outcome-consumer-review.md` | `docs/en/06-memory-context/phase-3.8.4-g-c-provider-outcome-consumer-review.md AND docs/zh-CN/06-memory-context/phase-3.8.4-g-c-provider-outcome-consumer-review.md` |
| 14 | `06-memory-context/phase-3.8.5-g-storage-logical-serialization-topology-impact-review.md` | `docs/en/06-memory-context/phase-3.8.5-g-storage-logical-serialization-topology-impact-review.md AND docs/zh-CN/06-memory-context/phase-3.8.5-g-storage-logical-serialization-topology-impact-review.md` |
| 15 | `06-memory-context/phase-3.8.6-g-review-storage-serialization-anchor.md` | `docs/en/06-memory-context/phase-3.8.6-g-review-storage-serialization-anchor.md AND docs/zh-CN/06-memory-context/phase-3.8.6-g-review-storage-serialization-anchor.md` |
| 16 | `07-agent-integration/adapter-capability-tiers.md` | `docs/en/07-agent-integration/adapter-capability-tiers.md AND docs/zh-CN/07-agent-integration/adapter-capability-tiers.md` |
| 17 | `07-agent-integration/agent-integration-overview.md` | `docs/en/07-agent-integration/agent-integration-overview.md AND docs/zh-CN/07-agent-integration/agent-integration-overview.md` |
| 18 | `07-agent-integration/inference-boundary-model.md` | `docs/en/07-agent-integration/inference-boundary-model.md AND docs/zh-CN/07-agent-integration/inference-boundary-model.md` |
| 19 | `07-agent-integration/telemetry-model.md` | `docs/en/07-agent-integration/telemetry-model.md AND docs/zh-CN/07-agent-integration/telemetry-model.md` |
| 20 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/README.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/README.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/README.md` |
| 21 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/baseline-currentness-and-owner-source-audit.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/baseline-currentness-and-owner-source-audit.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/baseline-currentness-and-owner-source-audit.md` |
| 22 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/baseline-owner-branch-snapshot-errata.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/baseline-owner-branch-snapshot-errata.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/baseline-owner-branch-snapshot-errata.md` |
| 23 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/bilingual-parity-audit.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/bilingual-parity-audit.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/bilingual-parity-audit.md` |
| 24 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-domain-entity-inventory.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-domain-entity-inventory.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-domain-entity-inventory.md` |
| 25 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-domain-glossary.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-domain-glossary.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-domain-glossary.md` |
| 26 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-domain-invariants.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-domain-invariants.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-domain-invariants.md` |
| 27 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-domain-model.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-domain-model.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-domain-model.md` |
| 28 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-domain-relationships.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-domain-relationships.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-domain-relationships.md` |
| 29 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-identity-semantics.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-identity-semantics.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-identity-semantics.md` |
| 30 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-state-semantics.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-state-semantics.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-state-semantics.md` |
| 31 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-temporal-evidence-semantics.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-temporal-evidence-semantics.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/canonical-temporal-evidence-semantics.md` |
| 32 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/cross-owner-canonical-semantics-matrix.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/cross-owner-canonical-semantics-matrix.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/cross-owner-canonical-semantics-matrix.md` |
| 33 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-model-complexity-assessment.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-model-complexity-assessment.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-model-complexity-assessment.md` |
| 34 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-model-decision-record.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-model-decision-record.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-model-decision-record.md` |
| 35 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register.md` |
| 36 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/evidence/README.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/evidence/README.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/evidence/README.md` |
| 37 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/evidence/official-reference-validation.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/evidence/official-reference-validation.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/evidence/official-reference-validation.md` |
| 38 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/existing-domain-model-baseline.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/existing-domain-model-baseline.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/existing-domain-model-baseline.md` |
| 39 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md` |
| 40 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/latest-cross-owner-source-reconciliation.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/latest-cross-owner-source-reconciliation.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/latest-cross-owner-source-reconciliation.md` |
| 41 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/mature-domain-model-research.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/mature-domain-model-research.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/mature-domain-model-research.md` |
| 42 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/post-merge-currentness-and-governance-reconciliation.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/post-merge-currentness-and-governance-reconciliation.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/post-merge-currentness-and-governance-reconciliation.md` |
| 43 | `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/validation/README.md` | `docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/validation/README.md AND docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/validation/README.md` |
| 44 | `13-engineering-decisions/technology-architecture-blueprint.md` | `docs/en/13-engineering-decisions/technology-architecture-blueprint.md AND docs/zh-CN/13-engineering-decisions/technology-architecture-blueprint.md` |
| 45 | `13-engineering-decisions/technology-research/TECH-REALITY-001-A/README.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-A/README.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-A/README.md` |
| 46 | `13-engineering-decisions/technology-research/TECH-REALITY-001-A/architecture-complexity-audit.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-A/architecture-complexity-audit.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-A/architecture-complexity-audit.md` |
| 47 | `13-engineering-decisions/technology-research/TECH-REALITY-001-A/baseline/architecture-baseline.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-A/baseline/architecture-baseline.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-A/baseline/architecture-baseline.md` |
| 48 | `13-engineering-decisions/technology-research/TECH-REALITY-001-A/deployment-topology-comparison.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-A/deployment-topology-comparison.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-A/deployment-topology-comparison.md` |
| 49 | `13-engineering-decisions/technology-research/TECH-REALITY-001-A/independent-review-handoff.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-A/independent-review-handoff.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-A/independent-review-handoff.md` |
| 50 | `13-engineering-decisions/technology-research/TECH-REALITY-001-A/mature-project-research.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-A/mature-project-research.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-A/mature-project-research.md` |
| 51 | `13-engineering-decisions/technology-research/TECH-REALITY-001-A/open-questions.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-A/open-questions.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-A/open-questions.md` |
| 52 | `13-engineering-decisions/technology-research/TECH-REALITY-001-A/owner-dependency-register.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-A/owner-dependency-register.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-A/owner-dependency-register.md` |
| 53 | `13-engineering-decisions/technology-research/TECH-REALITY-001-A/owner-remediation/CGH-APPLIED-REVIEW-001.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-A/owner-remediation/CGH-APPLIED-REVIEW-001.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-A/owner-remediation/CGH-APPLIED-REVIEW-001.md` |
| 54 | `13-engineering-decisions/technology-research/TECH-REALITY-001-A/owner-remediation/OWNER-REMEDIATION-001.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-A/owner-remediation/OWNER-REMEDIATION-001.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-A/owner-remediation/OWNER-REMEDIATION-001.md` |
| 55 | `13-engineering-decisions/technology-research/TECH-REALITY-001-A/owner-technology-review-synthesis.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-A/owner-technology-review-synthesis.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-A/owner-technology-review-synthesis.md` |
| 56 | `13-engineering-decisions/technology-research/TECH-REALITY-001-A/research-evidence-register.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-A/research-evidence-register.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-A/research-evidence-register.md` |
| 57 | `13-engineering-decisions/technology-research/TECH-REALITY-001-A/rust-ecosystem-assessment.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-A/rust-ecosystem-assessment.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-A/rust-ecosystem-assessment.md` |
| 58 | `13-engineering-decisions/technology-research/TECH-REALITY-001-A/technology-capability-matrix.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-A/technology-capability-matrix.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-A/technology-capability-matrix.md` |
| 59 | `13-engineering-decisions/technology-research/TECH-REALITY-001-A/technology-recommendation.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-A/technology-recommendation.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-A/technology-recommendation.md` |
| 60 | `13-engineering-decisions/technology-research/TECH-REALITY-001-A/workload-model.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-A/workload-model.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-A/workload-model.md` |
| 61 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/README.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/README.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/README.md` |
| 62 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-boundary.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-boundary.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-boundary.md` |
| 63 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-canonical-contract.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-canonical-contract.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-canonical-contract.md` |
| 64 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-conflict-register.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-conflict-register.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-conflict-register.md` |
| 65 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md` |
| 66 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md` |
| 67 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-failure-semantics.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-failure-semantics.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-failure-semantics.md` |
| 68 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-technology-assessment.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-technology-assessment.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-technology-assessment.md` |
| 69 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-telemetry.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-telemetry.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-telemetry.md` |
| 70 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-validation-plan.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-validation-plan.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-validation-plan.md` |
| 71 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/evidence/README.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/evidence/README.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/evidence/README.md` |
| 72 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/existing-integration-baseline.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/existing-integration-baseline.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/existing-integration-baseline.md` |
| 73 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md` |
| 74 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-integration-research.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-integration-research.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-integration-research.md` |
| 75 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md` |
| 76 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/tool-execution-boundary.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/tool-execution-boundary.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/tool-execution-boundary.md` |
| 77 | `13-engineering-decisions/technology-research/TECH-REALITY-001-C/validation/README.md` | `docs/en/13-engineering-decisions/technology-research/TECH-REALITY-001-C/validation/README.md AND docs/zh-CN/13-engineering-decisions/technology-research/TECH-REALITY-001-C/validation/README.md` |
| 78 | `14-ai-development/research/phase-0/SESSION-1-GITHUB-WORKFLOW-REPORT.md` | `side-by-side .en.md/.zh-CN.md or docs/en/14-ai-development mirror` |
| 79 | `14-ai-development/research/phase-0/SESSION-2-PROMPT-RUN-PROVENANCE-REPORT.md` | `side-by-side .en.md/.zh-CN.md or docs/en/14-ai-development mirror` |
| 80 | `14-ai-development/research/phase-0/SESSION-3-QUALITY-REVIEW-DEFECT-REPORT.md` | `side-by-side .en.md/.zh-CN.md or docs/en/14-ai-development mirror` |
| 81 | `14-ai-development/research/phase-0/SESSION-4-ADOPTION-ISOLATION-REPORT.md` | `side-by-side .en.md/.zh-CN.md or docs/en/14-ai-development mirror` |
| 82 | `docs/en/00-governance/aid-2026-014-r3-correction-status.md` | `docs/zh-CN/00-governance/aid-2026-014-r3-correction-status.md` |
| 83 | `docs/zh-CN/14-ai-development/REQ-11-DEV-BASELINE-DISPOSITION.md` | `docs/en/14-ai-development/REQ-11-DEV-BASELINE-DISPOSITION.md` |
