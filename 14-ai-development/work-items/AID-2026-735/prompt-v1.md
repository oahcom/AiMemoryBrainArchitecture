# AID-2026-735 Prompt

Repair the fifteen work-item manifests that put 170 legacy-ratchet regressions on
`--tree HEAD`, without touching the schema, the baseline, or any exemption:

1. `AID-2026-565/manifest.yaml`: drop the three ghost `scripts/ci/scope_claim_authority_drift.py`
   references (scope, documentation, implementation).
2. `AID-2026-711/manifest.yaml`: turn the thirteen `relationship: test` entries into `evidence`;
   do not extend `relationship_enum`.
3. `AID-2026-710 / 801 / 802 / 811 / 812`: add `scope:`, `evidence:`, `documentation:`,
   `implementation:` before `review:`, with documentation paths that exist in the HEAD tree.
4. `AID-2026-813 / 814 / 815 / 816 / 817 / 818 / 819 / 821`: rewrite the skeleton manifests on the
   AID-2026-710 header shape, filling every required key and pinning `base_commit_sha` to each
   manifest's own add-commit parent, not to current main.

Acceptance: `check_work_item_manifest_schema.py --tree HEAD` exits 0 with `new regressions: 0`, the
`--batch-report` run exits 0, `scripts/test_check_work_item_manifest_schema.py` exits 0, and the
compliant count rises above 182/316 with the schema and the baseline unchanged.
