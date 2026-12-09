Role: Implementation and governance evidence registration for oahcom/AiMemoryBrainArchitecture (target base: release/2026-12-09).

Task (Issue #2025 / PR #3212 / Work Item AID-2027-083):
Implement Owner ruling Option B for Issue #2025 with minimal invasion:
1. Formally solidify `origin/work-item-claims` (`--registry-ref`) as the sole long-term out-of-tree authoritative claim ledger in `scripts/ci/check_work_item_uniqueness.py` docstrings, CLI help, and failure diagnostics.
2. Formally retire the unused one-time in-tree ledger bootstrap path so both authoritative (`--registry-ref`) and offline base-tree modes fail closed (`INCOMPLETE`, exit 2) if a candidate attempts to introduce an in-tree `work-item-claims.yaml` ledger.
3. Update and add unit tests in `scripts/ci/test_work_item_uniqueness.py` and `scripts/ci/test_work_item_claims.py`.
4. Register authoritative Work Item `AID-2027-083` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) and synchronize `14-ai-development/work-items/INDEX.md` with zero changes to `crates/**`.
