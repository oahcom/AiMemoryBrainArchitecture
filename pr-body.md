## Summary

`Protection fingerprint` was red on `main` with `POLICY_VIOLATION: recorded contexts mismatch; missing=['crate-layering', 'rt-gates'], extra=[]`. Branch protection already requires six contexts; both sections of the recorded baseline still carried four. This PR records the two contexts the platform already requires.

- `scripts/ci/baselines/protection-fingerprint.json`: both `fingerprint.contexts` and `summary_fingerprint.contexts` gain `crate-layering` and `rt-gates` (+4 lines). Written through the checker's own `write_baseline` choke point, which reconciles the contexts against `scripts/ci/config/main-required-contexts.json` and across the two endpoint sections.
- `scripts/ci/test_check_protection_fingerprint.py`: the offline unit test pinned `len(active) == 4` and was independently red on unmodified `main` (`AssertionError: 6 != 4`); the pin becomes `6` with a comment naming the cause (+3 / -1).
- Work item `AID-2026-924` (manifest, verbatim `prompt-v1.md`, session evidence) and its `INDEX.md` row.

No checker logic, threshold, workflow, required-context config or branch-protection setting is touched.

## Reproduction

Same arguments as `.github/workflows/protection-fingerprint.yml`:

```powershell
$env:GITHUB_TOKEN = (Get-Content D:\code\_aimb\.ghtok -Raw).Trim()
python scripts/ci/check_protection_fingerprint.py `
  --repo oahcom/AiMemoryBrainArchitecture --branch main `
  --required-contexts scripts/ci/config/main-required-contexts.json
```

Pre-fix, exit **1**:

```text
FIELD contexts: recorded=["BMCP conformance suite (hard gate)","GOV-DOC-001 structural checks","Test reachability","rust-workspace-test"] live=["BMCP conformance suite (hard gate)","GOV-DOC-001 structural checks","Test reachability","crate-layering","rt-gates","rust-workspace-test"] DIRECTION=TIGHTENED
PROTECTION FINGERPRINT: 2 field(s) changed, 0 loosened, 2 tightened
POLICY_VIOLATION: recorded contexts mismatch; missing=['crate-layering', 'rt-gates'], extra=[]
```

The snapshot it reads is `scripts/ci/baselines/protection-fingerprint.json` (`check_protection_fingerprint.py:21` `DEFAULT_FINGERPRINT`; loaded at `:1039` `load_baseline_document`, compared at `:1056` `compare`, cross-checked against the inventory at `:1057` `check_policy_invariants`).

The workflow's first step was also red on unmodified `main`, before the checker ran:

```text
cd scripts/ci && python -m unittest -v test_check_protection_fingerprint
FAIL: test_current_required_context_inventory_matches_full_baseline
AssertionError: 6 != 4
```

## /protection probe

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` → **HTTP 200**.

| Field | Value |
|---|---|
| `required_status_checks.contexts` | `rust-workspace-test`, `BMCP conformance suite (hard gate)`, `GOV-DOC-001 structural checks`, `Test reachability`, `rt-gates`, `crate-layering` (6) |
| `required_status_checks.checks` | 6 entries, `app_id=15368` |
| `required_status_checks.strict` | `true` |
| `enforce_admins.enabled` | `true` |

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main` summary endpoint: the same six contexts, `enforcement_level=everyone`, `protection.enabled=true`.

## Per-context judgement

| Context | In protection? | In snapshot? | Disposition |
|---|---|---|---|
| `crate-layering` | YES — `required_status_checks.contexts`, also a `checks[]` entry with `app_id=15368` | NO (neither section) | Recorded, because the platform requires it and the snapshot had not caught up |
| `rt-gates` | YES — `required_status_checks.contexts`, also a `checks[]` entry with `app_id=15368` | NO (neither section) | Recorded, same reason |

Both are also present in `scripts/ci/config/main-required-contexts.json` on `main` (added by the #2633 Stage B inventory), which is the file the checker treats as the owning list. Neither is added to any settings by this PR.

## Why this is not fabrication

The snapshot is a mirror, not a wish list. Every value added here was read from the live `GET /branches/main/protection` response in the same session, and the write went through `write_baseline`, which refuses to write unless (a) the contexts equal the active inventory in `scripts/ci/config/main-required-contexts.json` and (b) the two endpoint sections agree. No expected context was removed, no threshold changed, no `continue-on-error`, no suppression: the recorded set grows 4 → 6, so a later removal still classifies as `LOOSENED` and fails.

The one field still differing from live is `strict` (`recorded=false`, `live=true`, `TIGHTENED`). It is left as recorded on purpose: it is direction-safe, it is a separate tightening notice, and folding it in here would mix two decisions.

## Verification

| Command | Result |
|---|---|
| `python scripts/ci/check_protection_fingerprint.py --repo ... --branch main --required-contexts ...` | exit **0** (was 1); `1 field(s) changed, 0 loosened, 1 tightened` (strict only), no `POLICY_VIOLATION` |
| `cd scripts/ci && python -m unittest test_check_protection_fingerprint` | `Ran 95 tests ... OK`, exit **0** (was 1 failure) |
| `python scripts/ci/check_repository_hygiene.py --base 9ff7f2f7... --head 5c1c2dc910bd91599b3f68b71887cdb59fda4414` | exit 0; index membership 414/414; manifest consistency violations 0; new-file admission passed (3 paths) |
| `python scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json` | exit 0, regressions 0 |
| `python scripts/ci/check_work_item_documentation_links.py --root . --tree <head> --baseline <base>` | exit 0, violations 0 |
| `python scripts/ci/check_work_item_placeholders.py --root .` | PASS, 748 files |
| `python scripts/render_work_item_index.py --check` | up to date, 402 directories |

## Not touched

- `scripts/ci/check_protection_fingerprint.py` — no logic, threshold or exit-code change.
- `scripts/ci/config/main-required-contexts.json` — already lists all six contexts on `main`.
- `.github/workflows/protection-fingerprint.yml`.
- Branch protection, rulesets, and the required-context list itself (a repository-settings action, not a file).
- Any other baseline, the `strict` field, or any crate.

## Breaking change

None. A committed JSON snapshot gains two strings it should already have contained; the offline test pin moves to the count the config already carries. No code path, API, or gate semantics change.

## Related issue(s)

#2599

| Issue | Mapping |
|---|---|
|  |  |

- Related issue(s): #2599
- AI-assisted work: YES
- Session evidence reference(s): `14-ai-development/work-items/AID-2026-924/session-evidence.md`
