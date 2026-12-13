# Work Item Prompt Snapshot — AID-2027-1211

## Provenance Notice
NOT_RECORDED: The original verbatim prompt issued to session `6b1cda9f-4490-83ee-82c5-0d103456a4f4` when authoring commits `e1df5c7d6` / `91048d9129242f96001a81984c69545e0ed1194a` on PR #4046 was not recorded in the PR body or repository at PR creation time.

## Recorded Remediation & Governance Scope
- Reconcile `08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md` (§§4.2–4.3) and `08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md` (§5.1) across canonical root and `docs/en/` + `docs/zh-CN/` mirrors.
- Add hardened machine-verifiable conformance test `08-bmcp-protocol/tests/conformance/test_bmcp_read_path_error_crosswalk.py`.
- Register Work Item `AID-2027-1211` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`), merge latest `origin/release/2026-12-12`, fix PR #4046 description fields and `no-issue-required` label, and verify all targeted CI gates pass with zero violations.
