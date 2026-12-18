# AID-2027-082 Execution Prompt Snapshot — PR #3172

User-authorized Stage 1 maintenance for `oahcom/AiMemoryBrainArchitecture`, branch `docs/issue-3111-layer-11-observability-slo-migration`, targeting `release/2026-12-09`.

## Scope and invariants

- Modify only the five files listed in `manifest.yaml`; no `crates/**`, governance tooling, workflow, or unrelated PR files.
- Keep the PR open and unmerged. Work only in `/var/tmp/amba-pr3172`; preserve the directory after completion.
- Make the English Layer-11 contract the sole content authority and keep its Chinese translation structurally and semantically equivalent. Work Item records link to the contract rather than restating it.
- Reduce duplicated state/branch descriptions; define explicit fail-closed outcomes and one authoritative migration path. Do not claim approval, review, runtime implementation, or unavailable session identity.
- Rebase onto the latest `origin/release/2026-12-09`, verify the exact five-path diff and per-file line limit, run local document and registry checks, then push with `GH_TOKEN="$(gh auth token --user oahcom)"` and `--force-with-lease`.
- Confirm the six branch-protection checks from app `15368` on the resulting 40-character HEAD. Keep the PR unmerged; do not publish `AIMBA_REVIEW_EVIDENCE` or delete the work directory before R1/R2 review.

## Authority and evidence

The normative content is maintained only in `13-engineering-decisions/layer-11-observability-slo-and-migration-contract.en.md`; the paired `.md` file is its translation. `manifest.yaml` is the Work Item metadata authority, this file is only an execution-scope snapshot, and `session-evidence.md` is the factual execution record. See those files for their own scoped facts; do not duplicate their content here.
