# Executed Prompt Snapshot (AID-2027-144 / Issue #3408)

Deliver a Stage 1 pure-architecture specification PR targeting `release/2026-12-10` for P0 Issue `#3408` (`[Security][SEC14-05]`, Domain `09-security-governance`, umbrella `#1872`) with strictly 6 exclusive new files (`<= +495` net lines):

1. `09-security-governance/security-conformance-evidence-and-accepted-receipt-contract.md` and synchronized `docs/en/` + `docs/zh-CN/` mirrors pinning the exact root blob SHA and 1:1:1 RFC 2119 verbs.
2. Specify `SecurityConformanceEvidenceBundle` & `VersionPinnedOwnerAcceptance` (OSCAL v1.1.2 + in-toto v1 + SLSA VSA, `git_blob_sha` 1-byte drift -> `STALE_INVALIDATED`), 8-field `ProducerEventIdentityBinding` (`C->H->I->E`, `delegation_chain <= 4`, monotonic `taint_labels`, `env_tier` anti-downgrade), `DurableAcceptedReceipt` (`fsync`-before-ACK, zero PII/unsalted hash, HMAC crypto-shredding per `I-20`, `T0/T1/T2` retention, `SEC13-05` Merkle delegation), and `GATE-SEC-EVD-01..06`.
3. Register `AID-2027-144` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`), pass all 12 local validators with `EXIT=0`, backfill `pull_request`, and do not merge or label.
