# Session Evidence — AID-2027-1202 (#1737)

## Session role / use case

- Role: IMPLEMENTER (minimal documentation/evidence remediation for Issue `#1737` targeting `release/2026-12-12`, current PR base `ecd1f4dfc662e389ddfdcc63393f2d8153d3b1ea`).
- Use case: Record the authoritative Issue `#1737` post-merge addendum in `14-ai-development/work-items/AID-2027-1202/manifest.yaml` and `14-ai-development/work-items/AID-2027-1202/session-evidence.md` (preserving immutable historical `14-ai-development/work-items/AID-2026-426/manifest.yaml` unchanged under `WORK_ITEM_MANIFEST_NOT_OWNED` and frozen `14-ai-development/work-items/AID-2026-426/session-evidence.md` unchanged under `DM-14` historical-archive freeze) to separately record configured `merge_group` workflow triggers, two point-in-time GitHub Actions API snapshots (`2026-12-12T00:18:23Z` and `2026-12-12T10:11:37.509Z`) and `NOT_APPLICABLE_ENVIRONMENT` as an execution/environment limitation rather than absence of workflow wiring; older or expired runs and merge-queue/candidate availability are `NOT_INDEPENDENTLY_VERIFIABLE`.
- Related Issues: `#1737`.

## Actual AI input

- Reconstructed prompt snapshot archived verbatim at `14-ai-development/work-items/AID-2027-1202/prompt-v1.md` (SHA-256 `cf7326877a57b18241375c4023823b0fef9902cc3185a14f6454b2aed80358bf`, 1184 bytes).
- Scope constraints: evidence-only documentation remediation for Issue `#1737`; zero edits to `crates/**`, workflow YAML triggers, or runtime scripts.

## AI-visible output

- Registered `14-ai-development/work-items/AID-2027-1202/manifest.yaml`, `14-ai-development/work-items/AID-2027-1202/prompt-v1.md`, and `14-ai-development/work-items/AID-2027-1202/session-evidence.md` (preserving immutable historical `14-ai-development/work-items/AID-2026-426/manifest.yaml` under `WORK_ITEM_MANIFEST_NOT_OWNED` and frozen `14-ai-development/work-items/AID-2026-426/session-evidence.md` under `DM-14`) so the addendum records agree 1-to-1 on:
  - Configured `merge_group` workflow triggers: 10 repo-wide workflows at post-merge audit target `786e2af1d1c6e55f0250ccbf835e429aa578243f` (`session-evidence.yml`, `bilingual-docs.yml`, `branch-freshness.yml`, `document-management.yml`, `gates.yml`, `markdown-link-integrity.yml`, `repository-hygiene.yml`, `runner-admission-policy.yml`, `rust-phase1.yml`, `session-identity-ratchet.yml`, of which 4 were `#1341`-scoped: `session-evidence.yml`, `bilingual-docs.yml`, `branch-freshness.yml`, `document-management.yml`); 14 workflows in the historical `release/2026-12-12` workflow-inventory snapshot at `5dc2358506d339af4348ec078835591c019f7818` (historical inventory only; not the current PR base `ecd1f4dfc662e389ddfdcc63393f2d8153d3b1ea`) (`arch-gates.yml`, `bilingual-docs.yml`, `bmcp-conformance.yml`, `branch-freshness.yml`, `document-management.yml`, `gates.yml`, `protection-change-records.yml`, `repository-hygiene.yml`, `required-context-drift.yml`, `rust-phase1.yml`, `session-evidence.yml`, `session-identity-ratchet.yml`, `test-reachability.yml`, `work-item-id-claim.yml`).
  - Observed executions — point-in-time snapshots, not an unbounded historical observation:
    - `2026-12-12T00:18:23Z`: `GET /repos/oahcom/AiMemoryBrainArchitecture/actions/runs?event=merge_group&per_page=1` -> `total_count: 0`, `workflow_runs: []` (earlier recorded snapshot).
    - `2026-12-12T10:11:37.509Z` (UTC; latest re-query): `GET /repos/oahcom/AiMemoryBrainArchitecture/actions/runs?event=merge_group&per_page=100` -> `total_count: 0`, `workflow_runs: []`.
    - Reproduction: `gh api "repos/oahcom/AiMemoryBrainArchitecture/actions/runs?event=merge_group&per_page=100" --jq '{total_count: .total_count, workflow_runs: [.workflow_runs[].id]}'`.
    - Both results are point-in-time snapshots limited to GitHub Actions records currently retained and exposed by the API. The API response does not establish an unbounded historical interval or the repository's full retention configuration. Executions outside the current retention/API visibility window, including expired or otherwise unrecoverable history, are `NOT_INDEPENDENTLY_VERIFIABLE`.
  - `NOT_APPLICABLE_ENVIRONMENT` is scoped only as an execution/environment limitation, not proof that `merge_group` workflow wiring is absent. Merge queue / real merge-group candidate availability: `NOT_INDEPENDENTLY_VERIFIABLE`. The repository rulesets collection and active release/Owner branch-creation ruleset are readable, but neither exposes merge-queue configuration; `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/release/2026-12-12/protection` returned HTTP 403 (`Resource not accessible by integration`). This integration/API scope does not independently establish whether a merge queue is enabled or a real candidate is available.
- Previously recorded targeted local verification (pre-remediation) passed: `scripts/ci/check_manifest_parse.py`, `scripts/ci/check_repository_hygiene.py`, `scripts/ci/check_work_item_manifest_schema.py`, `scripts/ci/check_work_item_documentation_links.py`, and `scripts/governance/session_evidence/validate.py` evidence document validation.

## Post-Merge Immutability Note (`WORK_ITEM_MANIFEST_NOT_OWNED` & `DM-14`)
- Historical `14-ai-development/work-items/AID-2026-426/manifest.yaml` is immutable to non-Owner PRs under `scripts/ci/check_work_item_uniqueness.py` (`WORK_ITEM_MANIFEST_NOT_OWNED`).
- Historical `14-ai-development/work-items/AID-2026-426/session-evidence.md` is frozen under `scripts/check_document_management.py` (`DM-14 historical-archive content is frozen`).
- Therefore, PR #4035 preserves both historical `AID-2026-426` files unchanged and carries the authoritative Issue `#1737` factual addendum in `AID-2027-1202/manifest.yaml` and `AID-2027-1202/session-evidence.md`.
