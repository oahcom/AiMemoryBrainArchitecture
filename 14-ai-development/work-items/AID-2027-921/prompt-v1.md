Track CN2 Work Item backfill and compliance closure for PR #3852 (Issue #3851, umbrella #1873) on oahcom/AiMemoryBrainArchitecture targeting release/2026-12-11:

1. Preserve all non-overlapping changes across 8 path(s):
   - 08-bmcp-protocol/scripts/check_version_release_policy.py
   - 08-bmcp-protocol/tests/test_version_release_policy.py
   - scripts/check_document_management.py
   - scripts/doc_mgmt_archive.py
   - scripts/test_check_document_management.py
   - scripts/test_check_traceability.py
   - scripts/test_doc_mgmt_archive_dm14.py
   - scripts/traceability_helpers.py
2. Claim independent 1-to-1 Work Item AID-2027-921 via scripts/ci/claim_work_item.py with native v2 PR_BOUND and add its 3-file bundle (manifest.yaml, prompt-v1.md, session-evidence.md) anchored to base_commit_sha 88ec0983d2d39b085fe346dda07566c610d26a84.
3. Strictly preserve 0 changes to crates/** and 14-ai-development/work-items/INDEX.md.
4. Verify all official local CI gates and live Session Evidence (SE_LIVE rc=0), REST PATCH PR #3852 body first, then push via SSH.
