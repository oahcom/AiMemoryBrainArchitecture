# Prompt v1 — AID-2027-502 (Issue #3857)

Implement the CI Full Owner ACK Validator and Path-to-Owner Resolver for AIMBA Fast-Track (`release/**` target branches, Umbrella `#3855`, Issue `#3857`), adhering strictly to PEP 420 zero-collision namespace packaging (no `__init__.py` files) and zero third-party dependencies (`unittest` stdlib only):

1. `scripts/ci/fast_track/path_owner_resolver.py`:
   - Authoritative `LAYER_TO_OWNER` (`A`–`I`) and real-repository `DIRECTORY_TO_OWNER` mappings (`00-governance`..`14-ai-development`, `ARCHITECTURE_ROADMAP.md`, `.github`, `scripts`, `tests`, `.governance`), plus `docs/{en,zh-CN}/` prefix stripping.
   - Dual-path rename validation (`filename` + `previous_filename`), `HIGH_RISK_OVERLAY_RULES` (`Forget`/`Fence`/`Auth` -> `D+I`; `fast-track`/`ratchet`/`receipt` -> `I`), `crates/` prohibition, `owner:*` label union, and Fail-Closed handling on path traversal, unmapped paths, and empty file sets.
2. `scripts/ci/fast_track/owner_ack_validator.py`:
   - `validate_owner_acks(...)` supporting both cross-account GitHub native `APPROVED` reviews and shared-account AI Owner non-minimized comments with `<!-- AIMBA_OWNER_ACK {...} -->` strictly proven via `SessionIdentityRatchetContext` (canonical UUID `owner_session_id` distinct from `worker/author/committer`, pairwise distinct across owners, non-retired, role-matched with `worker`/`author`/`committer` roles forbidden).
   - Ignore `pr_body` and `is_minimized=true` comments; enforce 40-char `head_sha`, `repo`, `pr_number`, `ack_timestamp >= head_commit_timestamp`, `ACK_TTL_HOURS` (168h), unresolved `CHANGES_REQUESTED` veto, `compute_semantic_patch_hash(diff_text)` (`L-05`), and CLI output (`fast_track_ack_verdict.v1` JSON + `#3858` alignment fields `fast_track_eligible`, `head_sha`, `acks` + idempotent PR status Markdown).
3. `tests/ci/fast_track/test_path_owner_resolver.py` & `tests/ci/fast_track/test_owner_ack_validator.py`:
   - Comprehensive `unittest` coverage for `L-01`, `L-02`, `L-03`, `L-05`, `L-07`, real-repo directory mappings, shared-account AI Owner pass/block cases, and non-blocking regular PR CLI behavior.
4. `.github/workflows/fast-track-owner-ack.yml`:
   - Trigger on `pull_request` (`release/**`), `pull_request_review`, and `issue_comment`; run `unittest` and validator, and post/update idempotent PR status comments while keeping regular PRs non-blocking.
