# Session Evidence — AID-2028-019 (Contract Unit Tests for scripts/ci/rt_gates_provenance.py)

## 1. Work-Item & Provenance Metadata
- **Work Item ID**: `AID-2028-019` (atomically claimed via `refs/heads/aid-claims/AID-2028-019`, claim commit `d70966cacbf595fb2767c0d66d2b0d9745f3979d`, principal `oahcom0831-design`).
- **Related Issue**: `#4808` (`test(ci): add contract unit tests for scripts/ci/rt_gates_provenance.py`).
- **Target Base Branch**: `release/2026-12-24` (`origin/release/2026-12-24` at `e01f8076a5813f1a733ce01fdc20a60c035d3184`).
- **Source Branch**: `test/ci-rt-gates-provenance-20261224`.
- **Subject Under Test**: `scripts/ci/rt_gates_provenance.py` (unchanged).

## 2. Scope & Deliverables
- Added `tests/ci/fast_track/test_rt_gates_provenance_contract.py` (100% Python 3.11 `-S` stdlib-only unittest suite, 14 tests covering `UNKNOWN_COMMIT_SHA`, `COMMIT_SHA_RE`, `CommitShaResolutionError`, `validate_commit_sha`, and `resolve_commit_sha_strict`).
- Added work-item evidence files under `14-ai-development/work-items/AID-2028-019/`.
- Zero modifications to existing production source files, normative specifications, `crates/**`, or `.github/**`.

## 3. Contract Coverage Summary
- Constants & exception hierarchy: `UNKNOWN_COMMIT_SHA`, `COMMIT_SHA_RE` boundaries, and `CommitShaResolutionError(RuntimeError)`.
- `validate_commit_sha`: valid 40-char lowercase hex SHAs (including zero-adjacent boundaries and outer whitespace stripping), non-string type rejection with concrete type names, empty/whitespace and case-insensitive `UNKNOWN` sentinel rejection, malformed length/uppercase/non-hex/internal-whitespace/non-ASCII rejection, and all-zero SHA rejection.
- `resolve_commit_sha_strict` (real temporary Git repositories): HEAD resolution across commits, subdirectory invocation, detached HEAD, fail-closed rejection on non-git directories, unborn HEAD (`rc=128`), missing directory (`OSError` cause preserved), regular file path (`OSError` cause preserved), and live repository checkout verification.
- `resolve_commit_sha_strict` (subprocess contracts): exact `git rev-parse HEAD` invocation and `timeout=60` default / custom timeout forwarding, `TimeoutExpired` and `FileNotFoundError` wrapping with preserved `__cause__`, non-zero exit stderr/stdout detail extraction, and fail-closed rejection when `git` exits 0 with invalid stdout (`UNKNOWN`, empty, all-zero, uppercase, short SHA).
