# Prompt v1 — AID-2027-503 (Issue #3858)

## Objective

Deliver the implementation for `oahcom/AiMemoryBrainArchitecture` Issue #3858, targeting `origin/release/2026-12-10` at baseline commit `88ec0983d2d39b085fe346dda07566c610d26a84`: a fail-closed `release/*` serial automerge engine, signed receipt persistence, unit tests, and a GitHub Actions workflow.

## Scope and invariants

- Preserve PEP 420 namespace packages. Do not create any `__init__.py`.
- Use only the Python standard library in the fast-track implementation and tests.
- Verify the exact PR head SHA before any merge operation; use compare-and-swap semantics and fail closed on mismatch.
- Require all allow-listed CI checks to be completed successfully; reject missing, skipped, neutral, or failed required checks.
- Require a non-draft, mergeable PR and reject blocking labels.
- Serialize automerge by target `release/*` branch; never target `main` or bypass branch protection.
- Sign canonical receipt payloads with HMAC-SHA256, enforce owner coverage and receipt expiry, and persist the receipt through the transport abstraction.
- Keep implementation and test files below the repository's 1,000-line production-file ceiling.

## Expected implementation files

- `scripts/ci/fast_track/receipt_signer.py`
- `scripts/ci/fast_track/serial_automerge_engine.py`
- `tests/ci/fast_track/test_receipt_signer.py`
- `tests/ci/fast_track/test_serial_automerge_engine.py`
- `.github/workflows/fast-track-automerge.yml`

## Work Item and verification requirements

Create the complete `AID-2027-503` Work Item bundle with `manifest.yaml`, `prompt-v1.md`, and `session-evidence.md`. Record Issue #1873 as `LEGACY_UNDECLARED / N/A` and Issue #3858 as `PR_BOUND`. Record the exact base SHA above and distinguish verified command output from unverified session identity or review claims.

Run the requested unittest discovery and the repository's Work Item manifest, documentation-link, and document-management gates. Clean generated Python cache files. Commit exactly the five implementation/test/workflow files and three Work Item files, push `feat/fast-track-3858`, and open a PR against `release/2026-12-10` with `Refs #3855` and `Closes #3858`.

## Evidence boundary

This prompt snapshot is a concise archival rendering of the execution request, not a byte-for-byte export of the original chat message. The canonical implementing-session UUID is unavailable in this execution context and must not be fabricated.
