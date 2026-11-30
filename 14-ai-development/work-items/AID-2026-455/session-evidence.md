# Session Evidence — AID-2026-455

## Work item

- Work Item ID: `AID-2026-455`
- Related issue: [#1741](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1741)
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Session UUID: `NOT_AVAILABLE`
- Session reference: `NOT_RECORDED`
- Evidence status: `AUTHORING_SESSION_RECORD`
- CI status: `NOT_RUN`
- Independent review: `NOT_RECORDED`
- Owner acceptance: `NOT_RECORDED`

## Scope

Implement and test dual-authority work-item claim binding:

1. `refs/heads/aid-claims/<AID>` is the create-only allocation authority.
2. `refs/heads/work-item-claims` is the append-only/read-only projection and status-history ledger.
3. Both authorities must bind the same Work Item ID and the same pull-request number.
4. Registration must bind the pull-request number in the A record before creating the B projection.
5. A partial registration must remain reserved and be repaired without reallocating the ID.
6. Historical reservations remain permanent; no workflow may release or reissue an allocated ID.

## Session actions

- Reviewed the supplied `claim_authority.py` implementation and the dual-authority contract.
- Identified that `register` passed `--pull-request` to the B ledger writer but omitted it from the A allocation primitive.
- Identified that the prior implementation allowed an A record with no pull-request binding to agree with a B record that did have one.
- Prepared the correction so registration binds the PR in A and verification rejects missing or mismatched A/B PR bindings.
- Prepared tests for A/B PR binding and registration argument forwarding.

## Evidence references

| Evidence | Path | Digest / result |
|---|---|---|
| Work-item manifest | `14-ai-development/work-items/AID-2026-455/manifest.yaml` | `NOT_VERIFIED` |
| Prompt snapshot | `14-ai-development/work-items/AID-2026-455/prompt-v1.md` | `NOT_VERIFIED` |
| Session evidence | `14-ai-development/work-items/AID-2026-455/session-evidence.md` | Current file |

## Verification

The following commands are intended to be run from the repository root after the files are applied:

```bash
python3 scripts/ci/test_claim_authority.py
python3 scripts/ci/test_work_item_claims.py
python3 scripts/ci/test_precheck_pr_body.py
python3 scripts/ci/check_work_item_uniqueness.py --help
python3 scripts/ci/claim_authority.py verify \
  --work-item-id AID-2026-455 \
  --repository oahcom/AiMemoryBrainArchitecture \
  --pull-request <PR_NUMBER> \
  --json
```

Actual command output: `NOT_RUN`.

## Limitations

This record does not claim that files were written to a working tree, tests were executed, a branch was pushed, a pull request was opened, or CI passed. Replace `NOT_RECORDED`, `NOT_VERIFIED`, and `<PR_NUMBER>` only with directly observed evidence. Do not infer session identity, prompt provenance, review, or acceptance.
