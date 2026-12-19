# Executed Prompt Snapshot — AID-2027-964 (PR #3934)

- Work Item ID: `AID-2027-964`
- Pull Request: `#3934`
- Related Issue(s): #1868 (cross-referenced security issue: #3582)
- Base Branch: `release/2026-12-11` (`3fe59d5f1497615d27bf487f44c187a13d528e49`)

## Objective

Remediate the Owner I REJECT P1 contract contradiction on PR #3885 in `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` and its `docs/en/` and `docs/zh-CN/` mirrors by tightening `TIER_3_OS_KEYCHAIN_ONLY` deterministic offline lease hard ceiling to `= 0 ms` (fail-closed) and restricting positive offline lease validation (`0 < max_offline_witness_sync_lease_ms <= policy_upper_bound_ms(capability_tier)`) to `Tiers 1–2` with strict zero enforcement on `Tiers 3–4`, plus registering `AID-2027-964` work-item provenance and session evidence.

## Scoped Paths

- `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`
- `docs/en/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`
- `docs/zh-CN/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`
- `14-ai-development/work-items/AID-2027-964/manifest.yaml`
- `14-ai-development/work-items/AID-2027-964/prompt-v1.md`
- `14-ai-development/work-items/AID-2027-964/session-evidence.md`
