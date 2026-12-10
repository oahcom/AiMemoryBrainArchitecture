# Prompt v1 — AID-2027-504 (Issue #3859)

Implement per-commit fast-track receipt verification and strict owner review exemption gating for release trains (`main..release/YYYY-MM-DD`) in `oahcom/AiMemoryBrainArchitecture`, strictly adhering to PEP 420 zero-collision namespace packages (no `__init__.py` in `scripts/ci/fast_track/` or `tests/ci/fast_track/`) and Python standard library only (`unittest`, zero third-party dependencies):

1. `scripts/ci/fast_track/train_commit_verifier.py`:
   - Scan all `first-parent` commits `C` in `main..release/YYYY-MM-DD`.
   - Require each commit `C` to map to a unique merged PR (0 or >1 PRs fail-closed with `L04_DIRECT_PUSH_OR_UNBOUND_COMMIT`).
   - Read `refs/fast-track/receipts/<pr>-<head_sha>` aligned with `#3858` frozen schema `schema_version="aimba.fast_track.receipt.v1"` (`repo`, `base_branch`, `pr_number`, `head_sha`, `merge_commit_sha`, `expected_patch_id`, `worker_session_id`, `required_owners`, `acks`, `automerge_actor_id`, `issued_at`, `expires_at`, `payload_sha256`, `hmac_sha256`).
   - Verify `pr.merged_by_id == CONTROLLED_AUTOMERGE_ACTOR_ID` and `receipt.automerge_actor_id == CONTROLLED_AUTOMERGE_ACTOR_ID` (reject manual merges with `L06_MANUAL_MERGE_FORBIDDEN`).
   - Verify `payload_sha256` over canonical JSON (`sort_keys=True, separators=(",", ":"), ensure_ascii=False`) and `hmac_sha256` over `payload_sha256`.
   - Verify `actual_patch_id == receipt.expected_patch_id` (`L04_COMMIT_DIFF_TAMPERED`), `base_branch == target_branch` (`L07_TARGET_BRANCH_MISMATCH`), `repo` (`L07_REPO_MISMATCH`), `now_utc <= expires_at` (`L07_RECEIPT_EXPIRED`), and full `required_owners` coverage in approved `acks` (`L01_REQUIRED_OWNERS_INCOMPLETE`).
2. `scripts/ci/fast_track/train_exempt_gate.py`:
   - Aggregate per-commit results into `ReleaseTrainFastTrackManifest`, classifying each PR as `TRAIN_OWNER_REVIEW_SKIPPED` or `TRAIN_STRICT_OWNER_REVIEW_REQUIRED` (with exact `reason_code`), ensuring 100% smooth fail-closed fallback for historical legacy PRs.
3. `tests/ci/fast_track/test_train_commit_verifier.py` and `tests/ci/fast_track/test_train_exempt_gate.py`:
   - Cover valid controlled automerge, L-04 direct push / multi-PR / diff tampering, L-06 manual merge / HMAC & payload_sha256 forgery / unsupported schema, L-01 incomplete owner acks, L-07 cross-branch / cross-repo replay & expired receipt, mixed trains, and 100% legacy historical trains.
4. `.github/workflows/fast-track-train-verify.yml`:
   - Trigger on `pull_request` targeting `main` with head branch `release/**`, run `unittest`, and emit `fast-track-train-manifest.json`.
