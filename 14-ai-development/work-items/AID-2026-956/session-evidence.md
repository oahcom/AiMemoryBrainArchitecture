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

# Session role / use case

Authoring session for AID-2026-956. A coordinator session dispatched a single-lane subagent with the
two audited defects, the pre-fix evidence already collected, and the hard constraints (no baseline,
allowlist, workflow or foreign-manifest edits; no push, no PR, no merge). The lane reproduced both
defects, delivered the design question to a ChatGPT session through `chatgpt-session-ops`, applied
the mechanical edits, and ran the gate and the test suite locally.

implementing_ai_session: subagent manifest-gate-correctness lane (owner: coordinator session)

## Actual AI input

`prompt-v1.md` in this directory. The design decision (structured finding category, tree-mode
sourcing, explicit workspace mode) was requested from ChatGPT conversation
`6b0ff9d4-7ddc-83ec-9b16-71ce081e5c34` (account acct3) under the repository's ChatGPT-first rule; the
reply was applied as returned, with the lane's own test-fixture shape replacing its mocked sketch.

## AI-visible output

- `scripts/ci/check_work_item_manifest_schema.py`: `Finding(message, category)` with
  `validate_text_findings()`; `validate_text()` kept as the plain-text wrapper; `is_ac4()` reads
  `Finding.category`; `run_legacy()` enumerates `discover_manifest_paths(git_tree_paths(args.tree))`,
  reads every selected blob through one `git cat-file --batch`, and keeps the previous working-tree
  scan behind the new `--workspace` flag.
- `scripts/test_check_work_item_manifest_schema.py`: `GateCorrectnessTests` with two reproductions.

## Verification performed

- Pre-fix: `GateCorrectnessTests` failed — `AssertionError: True is not false` for the AC4 case, and
  `'Manifest schema v2: total=1 compliant=1' not found in "Manifest schema v2: total=2 compliant=1..."`
  for the tree case. With the structured API absent, the same module fails to import
  (`ImportError: cannot import name 'validate_text_findings'`).
- Post-fix: `Ran 42 tests ... OK` (62s); gate `--tree HEAD --baseline ...` prints
  `total=349 compliant=228`, `AC4 violations: 2 manifest(s)`, `Other schema violations: 121 manifest(s)`,
  `new_manifest_noncompliance: 8 across 2 manifests`, `regressions: 0` — identical to the pre-fix run,
  with exit code 1 unchanged.
- `--batch-report`: 21/21/21/20 cohorts, `after_AC4_violations=0`, `resolved=21/21/21/20`, unchanged.

## Known limits

The schema-driven `--all-manifests` path still classifies `documentation.path.exists_in_git_tree` as
AC4; that path is outside this work item and was left untouched. `--workspace` is accepted only by the
legacy gate. Nothing here asserts CI, review or Owner acceptance.
