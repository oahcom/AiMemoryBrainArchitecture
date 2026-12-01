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

Repair the main-branch work-item manifest schema regressions tracked by GitHub issue #1889 in repository `oahcom/AiMemoryBrainArchitecture`.

The clean main branch at base commit `6d2090fbb` reports eight new legacy-ratchet regressions from two already-merged work items:

- `AID-2026-550/manifest.yaml`: missing required top-level sections `scope`, `evidence`, `documentation`, and `implementation`.
- `AID-2026-560/manifest.yaml`: missing required top-level sections `scope`, `evidence`, `documentation`, and `implementation`.

Your task is to ensure that both manifests contain all four required sections and conform to `14-ai-development/work-items/work-item-manifest.schema.yaml` and `scripts/ci/check_work_item_manifest_schema.py`.

Requirements:

1. Add a `scope` mapping to each manifest. Describe only the actual historical work-item scope. Do not invent implementation work or change the original work-item identity.
2. Add an `evidence` section reflecting the existing implementation evidence and clearly distinguishing completed local evidence from pending CI, review, and acceptance.
3. Add a `documentation` sequence. Each item must contain exactly `path` and `relationship`. Use only the relationship values `normative`, `design`, `implementation`, `evidence`, `reference`, `code`, and `schema`. Every path must exist in the Git tree. At least one path in each manifest must point outside `14-ai-development/work-items/`.
4. Add an `implementation` mapping containing `status`, `summary`, `files_changed`, and `tests`. Use `IN_PROGRESS` because CI and independent review have not been completed.
5. Preserve all existing manifest fields and historical claims unless a schema requirement directly requires an addition. Do not claim that previously pending checks passed.
6. Do not modify Rust source, tests, workflows, schema definitions, baseline files, enforcement rules, or unrelated work items.
7. Register AID-2026-570 in `14-ai-development/work-items/INDEX.md`.

The only existing manifests to repair are:

- `14-ai-development/work-items/AID-2026-550/manifest.yaml`
- `14-ai-development/work-items/AID-2026-560/manifest.yaml`

The work-item artifacts to create are:

- `14-ai-development/work-items/AID-2026-570/manifest.yaml`
- `14-ai-development/work-items/AID-2026-570/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-570/session-evidence.md`

The complete intended changed-path set is exactly those five manifest/artifact paths plus `14-ai-development/work-items/INDEX.md`. Do not introduce additional modifications.

Execute the following verification commands:

```bash
python scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline "14-ai-development/reports/work-item-manifest-ac4-baseline.json"

python scripts/ci/check_work_item_documentation_links.py --root . --tree HEAD --baseline origin/main

python scripts/ci/check_line_endings.py

python scripts/ci/check_manifest_parse.py .
```

Expected results for the supplied measured state:

- Manifest schema: `Legacy ratchet new regressions: 0`
- Documentation links: `enforced=2 grandfathered=274 violations=0`
- Line endings: 2679 files inspected, 0 violations
- Manifest parsing: 276 manifests, 276 parsed, 0 failed

Do not interpret these local or supplied measurements as GitHub Actions CI, independent review, or Owner acceptance. Do not alter the baseline or weaken any gate to obtain a passing result.

This is a repair of defects already present on main, not remediation of a regression introduced by another contributor's open pull request. Record the distinction accurately.
