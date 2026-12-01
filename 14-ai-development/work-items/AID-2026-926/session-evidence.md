---
work_item_id: AID-2026-926
title: Historical Red Required Merges Debt Ledger
role: work-record
decision_status: Draft
verification_status: Unverified
canonical_status: Non-Canonical
normative_status: Informative
---

# AID-2026-926 — Historical Red Required Merges Debt Ledger

## 1. Work identification

**AID-2026-926 未认领（UNCLAIMED）。**

本文件依任务书放置于 `14-ai-development/work-items/AID-2026-926/`，仅记录本工作项相关的执行证据与设计约束；目录存在不代表该 AID 已被认领、批准或进入实施状态。

Repository: `oahcom/AiMemoryBrainArchitecture`

## 1a. Work-item identifier change record

本工作项标识经历以下占号尝试与最终改号：

| 序号 | 状态 | 让位原因 | 证据 |
|---|---|---|---|
| AID-2026-905 | 前置轮次占号尝试，已被后续编号替代 | 前置轮次尝试；具体让位原因无本地留存记录 | NOT_RECORDED (superseded before any commit) |
| AID-2026-908 | 前置轮次占号尝试，已被后续编号替代 | 前置轮次尝试；具体让位原因无本地留存记录 | NOT_RECORDED (superseded before any commit) |
| AID-2026-915 | 已让位，不再用于本泳道 | `aid-claims/AID-2026-915` 至 `aid-claims/AID-2026-920` 均已被占用；Lane H 同时已在 `14-ai-development/work-items/AID-2026-915/session-evidence.md` 写入其自有内容（"Optional BMCP tools/list Catalog SHA-256"） | 协调方实测：915–920 claim 分支均已占用，且 Lane H 已在 915 对应路径写入自有内容 |
| AID-2026-926 | 当前采用编号 | 按协调方升级后的编号规则，在 max+5 以上选择最小空号；实测最大 claim 编号为 920，并在落盘前通过 `git ls-remote --heads origin refs/heads/aid-claims/AID-2026-926` 复核无对应 claim 分支 | 协调方实测：最大 claim 为 920；926 无 claim 分支，落盘前远端复核返回空 |

本文件与 `manifest.yaml` 中的 AID 标识均已全量替换为 `AID-2026-926`。`AID-2026-915` 目录与内容属于另一泳道；本泳道不再引用该目录或其内容。

## 2. Objective

为 `RED_REQUIRED_MERGE` 引入独立的、Owner 维护的历史失败事件台账，避免已确认的历史失败事件永久阻断审计，同时不改变既有 shrink-only baseline 或审计窗口。

Debt ledger:

`scripts/ci/baselines/red-required-merges-debt.json`

事件键：

`(merge_sha, check_name, failure_timestamp)`

字段映射：

- `merge_sha` ← 原始观测 `merge_sha`
- `check_name` ← 原始观测 `check_name`
- `failure_timestamp` ← 原始观测 `completed_at`
- `merge_timestamp` ← 原始观测 `merged_at`
- `debt_status` ← `active` 或 `retired`
- `evidence_reference` ← 可追溯的操作审计证据

`conclusion` 不属于事件键。`MISSING` 不是失败事件，不进入债务台账。

## 3. Authoritative observation set

2026-12-02，操作员使用真实 token 执行：

```text
scripts/ci/check_red_required_merges.py
  --repo oahcom/AiMemoryBrainArchitecture
  --since 2026-11-29T10:57:57Z
  --limit 200
  --baseline scripts/ci/baselines/red-required-merges.txt
  --format text
```

从真实 `RED_REQUIRED_MERGE` 行集合中剔除 9 条 `MISSING` 后，得到权威非 `MISSING` 失败事件集合。

操作员已核验：

```text
jsonl lines 62
parsed 62
unique row keys 62
unique before keys 62
equal True
```

因此，历史失败债务规模为 **62 条**，不是早先设计草案中的 8 条。62 条均为 `conclusion=failure`，每条事件均以 `(merge_sha, check_name, completed_at)` 唯一标识，并与本次实跑非 `MISSING` 观测集合完全相等。

62 条债务记录全部以 `debt_status: active` 写入独立台账。`evidence_reference` 使用：

`operator token audit 2026-12-02; scripts/ci/check_red_required_merges.py --since 2026-11-29T10:57:57Z --limit 200`

### 3.1 Ledger provenance

The 62 entries in `scripts/ci/baselines/red-required-merges-debt.json` were
mechanically generated from the 62 non-MISSING observation rows in the
real-token observation set. The field mapping is `completed_at` to
`failure_timestamp` and `merged_at` to `merge_timestamp`; `debt_status` is
fixed to `active` for each generated entry. These entries are observation-
derived records, not manually invented records or model-generated
observations.

The `台账 ≡ 观测集合` test case in
`scripts/ci/test_red_required_merges_debt.py` locks this correspondence by
checking the ledger against the observation set, preventing silent drift
between the recorded debt events and their source observations.

An earlier model-generated ledger version was discarded because it
contained one fabricated entry and omitted six observed entries. That
version was not committed and did not enter the repository. The committed
62-entry ledger is derived from the actual observation rows instead.


## 4. Design constraints

- 使用 `merge_sha`，不使用 `head_sha` 作为债务事件锚点。
- 事件键严格为 `(merge_sha, check_name, failure_timestamp)`。
- `conclusion` 不进入事件键。
- `active` 和 `retired` 均参与精确事件键减法；`retired` 保留为墓碑。
- `MISSING` 不登记为债务，不由债务台账豁免。
- 缺省台账视为空台账。
- 台账存在但 JSON、schema、记录字段或值非法时 fail-closed，退出码为 2。
- CI 只读取台账，不自动登记、追加或改写债务。
- 原有 `red-required-merges.txt` 不得被这 62 条事件改写。
- 原有审计窗口不变。
- summary 字段、字段顺序和退出码契约不变。

## 5. Before implementation — real-token audit

本节区分两类结果字段：

- **不变量**：同一 token、窗口、limit、baseline 和 62 条 active 债务台账下，`total=71`、`red=62`、`missing=9` 保持不变；`baselined/new` 反映债务抵扣结果，before-run 为 `0/62`，after-run 为 `62/0`。
- **随运行时刻漂移的观测值**：`supersessions` 与 `filtered_out_of_window` 受运行时窗口边界影响。`--until` 默认取当前 UTC；两次运行间隔期间，窗口内新合入的 PR 会改变这两项。因此 before-run 的 `35/19` 与 after-run 的 `37/7` 是各自运行时刻的实测值，不应视为固定预期值。

命令：

```text
python -X utf8 scripts/ci/check_red_required_merges.py --repo oahcom/AiMemoryBrainArchitecture --since 2026-11-29T10:57:57Z --limit 200 --baseline scripts/ci/baselines/red-required-merges.txt --format text
```

原始 stdout（改前，基线 commit `ed51226ecb84237e6a2c1100ab1ddd15a9fe4bd0`，`--debt` 取默认路径而当时该文件尚不存在，等价空台账）：

```text
RED_REQUIRED_MERGE a52f851605373de9ea5d594496ae448a12764279 GOV-DOC-002 metadata checks failure 2026-12-01T14:40:43Z 2026-12-01T14:41:13Z
RED_REQUIRED_MERGE a52f851605373de9ea5d594496ae448a12764279 Repository hygiene (hard gate) failure 2026-12-01T14:38:48Z 2026-12-01T14:41:13Z
RED_REQUIRED_MERGE a52f851605373de9ea5d594496ae448a12764279 Rust format (hard gate) MISSING MISSING 2026-12-01T14:41:13Z
RED_REQUIRED_MERGE a52f851605373de9ea5d594496ae448a12764279 Work-item claim uniqueness failure 2026-12-01T14:41:09Z 2026-12-01T14:41:13Z
RED_REQUIRED_MERGE a52f851605373de9ea5d594496ae448a12764279 Required context drift failure 2026-12-01T14:38:13Z 2026-12-01T14:41:13Z
RED_REQUIRED_MERGE a52f851605373de9ea5d594496ae448a12764279 Merge group coverage failure 2026-12-01T14:38:54Z 2026-12-01T14:41:13Z
RED_REQUIRED_MERGE a52f851605373de9ea5d594496ae448a12764279 Claim authority drift failure 2026-12-01T14:37:28Z 2026-12-01T14:41:13Z
RED_REQUIRED_MERGE a52f851605373de9ea5d594496ae448a12764279 Merge group payload dependencies failure 2026-12-01T14:38:37Z 2026-12-01T14:41:13Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 Branch freshness vs base failure 2026-12-01T14:04:22Z 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 GOV-DOC-002 metadata checks failure 2026-12-01T14:03:00Z 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 Schema non-empty audit (hard gate) MISSING MISSING 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 Bilingual docs coverage (ratchet) MISSING MISSING 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 Repository hygiene (hard gate) failure 2026-12-01T14:00:17Z 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 Session Evidence failure 2026-12-01T14:05:17Z 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 Work-item claim uniqueness failure 2026-12-01T14:04:31Z 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 Required context drift failure 2026-12-01T14:04:42Z 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 Claim authority drift failure 2026-12-01T14:02:12Z 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 4a4672ba8a3fed0fe51e8015bc89ce17e2af015b GOV-DOC-002 metadata checks failure 2026-12-01T13:17:32Z 2026-12-01T14:14:28Z
RED_REQUIRED_MERGE 4a4672ba8a3fed0fe51e8015bc89ce17e2af015b Repository hygiene (hard gate) failure 2026-12-01T13:15:17Z 2026-12-01T14:14:28Z
RED_REQUIRED_MERGE 4a4672ba8a3fed0fe51e8015bc89ce17e2af015b Session Evidence failure 2026-12-01T13:14:52Z 2026-12-01T14:14:28Z
RED_REQUIRED_MERGE 4a4672ba8a3fed0fe51e8015bc89ce17e2af015b Work-item claim uniqueness failure 2026-12-01T13:17:18Z 2026-12-01T14:14:28Z
RED_REQUIRED_MERGE 4a4672ba8a3fed0fe51e8015bc89ce17e2af015b Merge group coverage failure 2026-12-01T13:19:16Z 2026-12-01T14:14:28Z
RED_REQUIRED_MERGE 4a4672ba8a3fed0fe51e8015bc89ce17e2af015b Claim authority drift failure 2026-12-01T13:16:16Z 2026-12-01T14:14:28Z
RED_REQUIRED_MERGE 8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac GOV-DOC-002 metadata checks failure 2026-12-01T13:32:01Z 2026-12-01T14:13:04Z
RED_REQUIRED_MERGE 8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac Repository hygiene (hard gate) failure 2026-12-01T13:34:08Z 2026-12-01T14:13:04Z
RED_REQUIRED_MERGE 8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac Session Evidence failure 2026-12-01T13:30:56Z 2026-12-01T14:13:04Z
RED_REQUIRED_MERGE 8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac Work-item claim uniqueness failure 2026-12-01T13:33:35Z 2026-12-01T14:13:04Z
RED_REQUIRED_MERGE 8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac Merge group coverage failure 2026-12-01T13:33:40Z 2026-12-01T14:13:04Z
RED_REQUIRED_MERGE 8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac Claim authority drift failure 2026-12-01T13:32:21Z 2026-12-01T14:13:04Z
RED_REQUIRED_MERGE 8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac Merge group payload dependencies failure 2026-12-01T13:34:55Z 2026-12-01T14:13:04Z
RED_REQUIRED_MERGE 8eb23ac7a9fba3494cc51d096b1336b8391e07a5 GOV-DOC-002 metadata checks failure 2026-12-01T13:58:46Z 2026-12-01T14:14:14Z
RED_REQUIRED_MERGE 8eb23ac7a9fba3494cc51d096b1336b8391e07a5 Repository hygiene (hard gate) failure 2026-12-01T13:57:07Z 2026-12-01T14:14:14Z
RED_REQUIRED_MERGE 8eb23ac7a9fba3494cc51d096b1336b8391e07a5 Work-item claim uniqueness failure 2026-12-01T13:58:33Z 2026-12-01T14:14:14Z
RED_REQUIRED_MERGE 8eb23ac7a9fba3494cc51d096b1336b8391e07a5 Required context drift failure 2026-12-01T13:58:22Z 2026-12-01T14:14:14Z
RED_REQUIRED_MERGE 8eb23ac7a9fba3494cc51d096b1336b8391e07a5 Claim authority drift failure 2026-12-01T14:02:31Z 2026-12-01T14:14:14Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 GOV-DOC-002 metadata checks failure 2026-12-01T14:34:41Z 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 BMCP protocol index (hard gate) MISSING MISSING 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 Schema non-empty audit (hard gate) MISSING MISSING 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 Repository hygiene (hard gate) failure 2026-12-01T14:34:53Z 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 Session Evidence failure 2026-12-01T14:33:54Z 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 Session identity ratchet MISSING MISSING 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 Work-item claim uniqueness failure 2026-12-01T14:34:37Z 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 Session identity preflight MISSING MISSING 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 Required context drift failure 2026-12-01T14:34:21Z 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 Claim authority drift failure 2026-12-01T14:34:16Z 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE e45e6a52b01c2bd0cb311436fcb7278d23e5be5f Repository hygiene (hard gate) failure 2026-12-01T11:53:42Z 2026-12-01T14:14:00Z
RED_REQUIRED_MERGE e45e6a52b01c2bd0cb311436fcb7278d23e5be5f Session Evidence failure 2026-12-01T12:28:51Z 2026-12-01T14:14:00Z
RED_REQUIRED_MERGE e45e6a52b01c2bd0cb311436fcb7278d23e5be5f Required context drift failure 2026-12-01T11:53:33Z 2026-12-01T14:14:00Z
RED_REQUIRED_MERGE e45e6a52b01c2bd0cb311436fcb7278d23e5be5f Claim authority drift failure 2026-12-01T11:52:49Z 2026-12-01T14:14:00Z
RED_REQUIRED_MERGE 8492044f7a861fc67a4173422878a657e7d6adfb GOV-DOC-002 metadata checks failure 2026-12-01T14:09:23Z 2026-12-01T14:15:47Z
RED_REQUIRED_MERGE 8492044f7a861fc67a4173422878a657e7d6adfb Repository hygiene (hard gate) failure 2026-12-01T14:08:44Z 2026-12-01T14:15:47Z
RED_REQUIRED_MERGE 8492044f7a861fc67a4173422878a657e7d6adfb Session Evidence failure 2026-12-01T14:11:23Z 2026-12-01T14:15:47Z
RED_REQUIRED_MERGE 8492044f7a861fc67a4173422878a657e7d6adfb Work-item claim uniqueness failure 2026-12-01T14:08:44Z 2026-12-01T14:15:47Z
RED_REQUIRED_MERGE 8492044f7a861fc67a4173422878a657e7d6adfb Required context drift failure 2026-12-01T14:08:05Z 2026-12-01T14:15:47Z
RED_REQUIRED_MERGE 8492044f7a861fc67a4173422878a657e7d6adfb Claim authority drift failure 2026-12-01T14:07:32Z 2026-12-01T14:15:47Z
RED_REQUIRED_MERGE 14cd18886f7b0d4d3df36ee39763b553ae31f03f GOV-DOC-002 metadata checks failure 2026-12-01T13:31:07Z 2026-12-01T13:37:24Z
RED_REQUIRED_MERGE 14cd18886f7b0d4d3df36ee39763b553ae31f03f Repository hygiene (hard gate) failure 2026-12-01T13:24:35Z 2026-12-01T13:37:24Z
RED_REQUIRED_MERGE 14cd18886f7b0d4d3df36ee39763b553ae31f03f Session Evidence failure 2026-12-01T13:23:50Z 2026-12-01T13:37:24Z
RED_REQUIRED_MERGE 14cd18886f7b0d4d3df36ee39763b553ae31f03f Work-item claim uniqueness failure 2026-12-01T13:30:18Z 2026-12-01T13:37:24Z
RED_REQUIRED_MERGE 14cd18886f7b0d4d3df36ee39763b553ae31f03f Merge group coverage failure 2026-12-01T13:23:52Z 2026-12-01T13:37:24Z
RED_REQUIRED_MERGE 14cd18886f7b0d4d3df36ee39763b553ae31f03f Claim authority drift failure 2026-12-01T13:25:10Z 2026-12-01T13:37:24Z
RED_REQUIRED_MERGE 7724550e81928938b08dd52666d6904b437048be Session Evidence failure 2026-12-01T10:55:57Z 2026-12-01T11:28:49Z
RED_REQUIRED_MERGE 7724550e81928938b08dd52666d6904b437048be Claim authority drift failure 2026-12-01T10:55:38Z 2026-12-01T11:28:49Z
RED_REQUIRED_MERGE b535a0a8d945231ea41ffd5b4d6041f3db92da30 Session Evidence failure 2026-12-01T09:33:03Z 2026-12-01T11:28:12Z
RED_REQUIRED_MERGE f299f8221c7482af39edb6077bd115cbba80603c Claim authority drift failure 2026-12-01T10:54:31Z 2026-12-01T11:13:00Z
RED_REQUIRED_MERGE 3f1da3aa9ea1a2339d9c88ad2fdb64cf7e60d77a Session Evidence self-test (base) MISSING MISSING 2026-12-01T08:54:35Z
RED_REQUIRED_MERGE 0a8d3a597fde21478772107cafc04c729f47b290 Claim authority drift failure 2026-12-01T10:53:11Z 2026-12-01T11:29:49Z
RED_REQUIRED_MERGE 3ca7d935e829a920982c0d8b33996a7ecae4e4fe Schema non-empty audit (hard gate) MISSING MISSING 2026-12-01T02:35:18Z
RED_REQUIRED_MERGE d448fd6f657c70e6748870745848e81989e65983 GOV-DOC-001 structural checks failure 2026-12-01T09:25:55Z 2026-12-01T11:30:33Z
RED_REQUIRED_MERGE d448fd6f657c70e6748870745848e81989e65983 Repository hygiene (hard gate) failure 2026-12-01T09:28:42Z 2026-12-01T11:30:33Z
RED_REQUIRED_MERGE d448fd6f657c70e6748870745848e81989e65983 Session Evidence failure 2026-12-01T09:27:19Z 2026-12-01T11:30:33Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=b3a846613c792360adfba0d1cb15f340609342c3 head_sha=67302aad25863620fd35ba94fbfad232b5138746 context="GOV-DOC-001 structural checks" earlier_run_id=142856905894 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T17:47:53Z later_run_id=142856928522 later_conclusion=success later_completed_at=2026-12-01T17:48:15Z earlier_input_identity=UNAVAILABLE later_input_identity=ab346110819a76d84db3d5aa538b7ec58d214f58a8925df69a6eb3b510d69f1c same_verified_input=false merged_at=2026-12-01T17:56:38Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=9c97bcc4ba424b5b7831c6e8b27b4f5bc671acec head_sha=144a349cf6517217f2eb8978bbd79691fb0abace context="GOV-DOC-001 structural checks" earlier_run_id=142651278037 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T12:54:27Z later_run_id=142655284997 later_conclusion=success later_completed_at=2026-12-01T13:21:23Z earlier_input_identity=UNAVAILABLE later_input_identity=6436c7510e9647b05b40395c4e2086505517f390ed38944963b1b45fa86ff1a6 same_verified_input=false merged_at=2026-12-01T15:27:51Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=9c97bcc4ba424b5b7831c6e8b27b4f5bc671acec head_sha=144a349cf6517217f2eb8978bbd79691fb0abace context="GOV-DOC-001 structural checks" earlier_run_id=142654249022 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T12:56:11Z later_run_id=142655284997 later_conclusion=success later_completed_at=2026-12-01T13:21:23Z earlier_input_identity=UNAVAILABLE later_input_identity=6436c7510e9647b05b40395c4e2086505517f390ed38944963b1b45fa86ff1a6 same_verified_input=false merged_at=2026-12-01T15:27:51Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=9c97bcc4ba424b5b7831c6e8b27b4f5bc671acec head_sha=144a349cf6517217f2eb8978bbd79691fb0abace context="GOV-DOC-001 structural checks" earlier_run_id=142677270343 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T13:36:05Z later_run_id=142679758372 later_conclusion=success later_completed_at=2026-12-01T13:56:37Z earlier_input_identity=UNAVAILABLE later_input_identity=d84bc35444bc6f5e9d240e90e0bcb636e261c6af182acab97c1bb559b931dac9 same_verified_input=false merged_at=2026-12-01T15:27:51Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=8eb23ac7a9fba3494cc51d096b1336b8391e07a5 head_sha=def004e558b76b3b75fd7f8db21238654e74ae41 context="GOV-DOC-001 structural checks" earlier_run_id=142678709955 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T13:37:16Z later_run_id=142680507143 later_conclusion=success later_completed_at=2026-12-01T14:00:54Z earlier_input_identity=UNAVAILABLE later_input_identity=03a5714142de2b6ca9af26e51da65a5b43af3a6fc608c5fe7382cb81019ebdf6 same_verified_input=false merged_at=2026-12-01T14:14:14Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=e45e6a52b01c2bd0cb311436fcb7278d23e5be5f head_sha=577bef8bec48adb3799033a0776541be06ba9519 context="GOV-DOC-001 structural checks" earlier_run_id=142628174695 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T12:10:45Z later_run_id=142628732930 later_conclusion=success later_completed_at=2026-12-01T12:17:03Z earlier_input_identity=UNAVAILABLE later_input_identity=759093f75c215c577695eb577d003b0b330b302c6d7366736d3a9d8334a44aff same_verified_input=false merged_at=2026-12-01T14:14:00Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=14cd18886f7b0d4d3df36ee39763b553ae31f03f head_sha=d804407085c066c44fc38ab3b247ab38bd7fcabc context="GOV-DOC-001 structural checks" earlier_run_id=142655572453 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T12:57:45Z later_run_id=142656229611 later_conclusion=success later_completed_at=2026-12-01T13:25:12Z earlier_input_identity=UNAVAILABLE later_input_identity=a2d8262872741bbb2e23b15cfb29fe98bb2a1b092a6b89878124175afd5e95bf same_verified_input=false merged_at=2026-12-01T13:37:24Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=aaff772c2cbdcf1bcae14b375905168451c8a721 head_sha=2c273182f8fd7df563cabf91aa5d92b3e8d1dd5a context="GOV-DOC-001 structural checks" earlier_run_id=142706682807 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T14:20:08Z later_run_id=142715764122 later_conclusion=success later_completed_at=2026-12-01T14:37:06Z earlier_input_identity=UNAVAILABLE later_input_identity=a5bc0c16959313aa3cde4243ee0a3c19428b57abea976357b31403e85351db08 same_verified_input=false merged_at=2026-12-01T14:43:05Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=aaff772c2cbdcf1bcae14b375905168451c8a721 head_sha=2c273182f8fd7df563cabf91aa5d92b3e8d1dd5a context="GOV-DOC-001 structural checks" earlier_run_id=142708663746 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T14:30:29Z later_run_id=142715764122 later_conclusion=success later_completed_at=2026-12-01T14:37:06Z earlier_input_identity=UNAVAILABLE later_input_identity=a5bc0c16959313aa3cde4243ee0a3c19428b57abea976357b31403e85351db08 same_verified_input=false merged_at=2026-12-01T14:43:05Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=0a8d3a597fde21478772107cafc04c729f47b290 head_sha=1684e3ef76144ebd7d5b627a01f1666bdef71521 context="Session Evidence" earlier_run_id=142585104855 earlier_conclusion=failure earlier_completed_at=2026-12-01T10:53:18Z later_run_id=142594624342 later_conclusion=success later_completed_at=2026-12-01T11:09:55Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-12-01T11:29:49Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=dac5e639dc4927a917e18fd47c87287521d59f6b head_sha=0052ac3e11caf97f7b728bbcbb775b31e88ee42c context="GOV-DOC-001 structural checks" earlier_run_id=142315424235 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T01:12:20Z later_run_id=142315583144 later_conclusion=success later_completed_at=2026-12-01T01:12:46Z earlier_input_identity=UNAVAILABLE later_input_identity=f6d3163f1e845ff740695ada9aced534731c4193ecbee4ad998fefc4590e4d0d same_verified_input=false merged_at=2026-12-01T01:21:28Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=e4f1ce748707a165a93a76fb2b987229061e4cd1 head_sha=e923c357e8bdb92096b651576c268e43d8b5cbff context="GOV-DOC-001 structural checks" earlier_run_id=142297141735 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T00:33:07Z later_run_id=142297205491 later_conclusion=success later_completed_at=2026-12-01T00:33:34Z earlier_input_identity=UNAVAILABLE later_input_identity=a12a299902f100041160a0190d94dfd0ae3a15e90e6c1c6b286e4e11e8644c67 same_verified_input=false merged_at=2026-12-01T00:37:32Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=2b870e0ac6776d976f3dd674940363002ddd8017 head_sha=b3a54ae13764cb5502e1f4326a257f1e2fc7a1b4 context="GOV-DOC-001 structural checks" earlier_run_id=142339008427 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T02:05:23Z later_run_id=142339197982 later_conclusion=success later_completed_at=2026-12-01T02:05:40Z earlier_input_identity=c93e0f3b745f5b4cd8b653a42f53c69cb5898f1640fd3905d6341d30968b57cd later_input_identity=049362fae478a9d79f58806014952fcda73b59e001403fad4a3f3eeec46ba92a same_verified_input=false merged_at=2026-12-01T02:15:55Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=fbf3b5076438861f20771a2022d7e5f226f276b2 head_sha=77fa2e41805eec9c16895a9e3a389f086e68a7ee context="GOV-DOC-001 structural checks" earlier_run_id=142447426188 earlier_conclusion=failure earlier_completed_at=2026-12-01T06:29:12Z later_run_id=142449063859 later_conclusion=success later_completed_at=2026-12-01T06:32:50Z earlier_input_identity=1105b83cce4b8ecadaa7c3e661272efaf7a97d68feed0c79e1d25d6888f9f9bb later_input_identity=1371e8340033f0a01d976c41e7dd68a606bfc232acd55d394f56b7d6b6a69f74 same_verified_input=false merged_at=2026-12-01T06:33:40Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=07b7ddba4c9bf331cba70722936b44e0986060c3 head_sha=21a81bd1b6470949bf4cada7bf4cc0fa48795c5a context="GOV-DOC-001 structural checks" earlier_run_id=142157162211 earlier_conclusion=failure earlier_completed_at=2026-11-30T20:27:29Z later_run_id=142164314336 later_conclusion=success later_completed_at=2026-11-30T20:38:48Z earlier_input_identity=5b1f6a60386acdfb5ed23cc28b002c1bf8c07e562775a980b8fff230662384ac later_input_identity=ed538f30b576df4d67bf7e76be153ea1986e775b1ec9d9425508ac0027cf97fb same_verified_input=false merged_at=2026-11-30T20:52:23Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=74bed70d506b86aad8c32c5c639863f1183865d6 head_sha=31a70a3953db3c42c02e056428279077a01bfd54 context="GOV-DOC-001 structural checks" earlier_run_id=142177915830 earlier_conclusion=cancelled earlier_completed_at=2026-11-30T21:00:46Z later_run_id=142178040496 later_conclusion=success later_completed_at=2026-11-30T21:01:29Z earlier_input_identity=UNAVAILABLE later_input_identity=f2c85acb1ec58f931783449e2ba904f45f2c225cb964b306c4c134b8a21fd3de same_verified_input=false merged_at=2026-11-30T21:10:57Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=15132adb903f9c13bb71a88176eff60684600a4f head_sha=34e9a0a58e008275020af4ab4d93a9531f077220 context="Repository hygiene (hard gate)" earlier_run_id=142078959506 earlier_conclusion=cancelled earlier_completed_at=2026-11-30T18:27:13Z later_run_id=142080133309 later_conclusion=success later_completed_at=2026-11-30T18:32:08Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T18:35:31Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=15132adb903f9c13bb71a88176eff60684600a4f head_sha=34e9a0a58e008275020af4ab4d93a9531f077220 context="Session identity preflight" earlier_run_id=142078961450 earlier_conclusion=cancelled earlier_completed_at=2026-11-30T18:27:13Z later_run_id=142080131991 later_conclusion=success later_completed_at=2026-11-30T18:31:58Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T18:35:31Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=15132adb903f9c13bb71a88176eff60684600a4f head_sha=34e9a0a58e008275020af4ab4d93a9531f077220 context="Session identity ratchet" earlier_run_id=142078960837 earlier_conclusion=cancelled earlier_completed_at=2026-11-30T18:27:13Z later_run_id=142080131560 later_conclusion=success later_completed_at=2026-11-30T18:29:29Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T18:35:31Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=15132adb903f9c13bb71a88176eff60684600a4f head_sha=34e9a0a58e008275020af4ab4d93a9531f077220 context="Branch freshness vs base" earlier_run_id=142078961252 earlier_conclusion=cancelled earlier_completed_at=2026-11-30T18:27:13Z later_run_id=142080127469 later_conclusion=success later_completed_at=2026-11-30T18:29:29Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T18:35:31Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=15132adb903f9c13bb71a88176eff60684600a4f head_sha=34e9a0a58e008275020af4ab4d93a9531f077220 context="GOV-DOC-001 structural checks" earlier_run_id=142078958210 earlier_conclusion=cancelled earlier_completed_at=2026-11-30T18:27:13Z later_run_id=142080127072 later_conclusion=success later_completed_at=2026-11-30T18:29:52Z earlier_input_identity=UNAVAILABLE later_input_identity=54101bf90b00cac1fab7cba641954c458736de134eb1019be31ccf58c486063e same_verified_input=false merged_at=2026-11-30T18:35:31Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=733d7ab72518d62026a7f310b45260f23819a5ad head_sha=ce73eba3737446ee55cff91afd9f2448ef20d9b7 context="Session Evidence" earlier_run_id=141659544566 earlier_conclusion=failure earlier_completed_at=2026-11-30T05:50:26Z later_run_id=141661275241 later_conclusion=success later_completed_at=2026-11-30T05:54:48Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T05:57:36Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=4afbd83409b97a61c124e80ebe13b7591ada1743 head_sha=e44ec3162c39a0b9dcd5bfdd89cf647350bb3d6c context="Session Evidence" earlier_run_id=141658748610 earlier_conclusion=failure earlier_completed_at=2026-11-30T05:48:04Z later_run_id=141660598892 later_conclusion=success later_completed_at=2026-11-30T05:52:50Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T05:53:23Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=4afbd83409b97a61c124e80ebe13b7591ada1743 head_sha=e44ec3162c39a0b9dcd5bfdd89cf647350bb3d6c context="Session Evidence" earlier_run_id=141659363132 earlier_conclusion=failure earlier_completed_at=2026-11-30T05:50:18Z later_run_id=141660598892 later_conclusion=success later_completed_at=2026-11-30T05:52:50Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T05:53:23Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=4afbd83409b97a61c124e80ebe13b7591ada1743 head_sha=e44ec3162c39a0b9dcd5bfdd89cf647350bb3d6c context="Session Evidence" earlier_run_id=141659799494 earlier_conclusion=failure earlier_completed_at=2026-11-30T05:50:56Z later_run_id=141660598892 later_conclusion=success later_completed_at=2026-11-30T05:52:50Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T05:53:23Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=4afbd83409b97a61c124e80ebe13b7591ada1743 head_sha=e44ec3162c39a0b9dcd5bfdd89cf647350bb3d6c context="Session Evidence" earlier_run_id=141660025038 earlier_conclusion=failure earlier_completed_at=2026-11-30T05:52:08Z later_run_id=141660598892 later_conclusion=success later_completed_at=2026-11-30T05:52:50Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T05:53:23Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=4afbd83409b97a61c124e80ebe13b7591ada1743 head_sha=e44ec3162c39a0b9dcd5bfdd89cf647350bb3d6c context="GOV-DOC-001 structural checks" earlier_run_id=141659554230 earlier_conclusion=cancelled earlier_completed_at=2026-11-30T05:50:26Z later_run_id=141659851043 later_conclusion=success later_completed_at=2026-11-30T05:50:53Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T05:53:23Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=e8878cee1eed055aaca591ebd0f31a72ebf2cd1a head_sha=10ac45d8751ac6e5107afbd7557d3e35f6fb0402 context="GOV-DOC-001 structural checks" earlier_run_id=141669727043 earlier_conclusion=failure earlier_completed_at=2026-11-30T06:18:58Z later_run_id=141670018348 later_conclusion=success later_completed_at=2026-11-30T06:19:20Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T06:23:12Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=3c948e2d42fa20f88dff81ec1c8a3206d76259c8 head_sha=0b954d6802b7cc0151bc29791fbd93c8e2c47f09 context="Session Evidence" earlier_run_id=141675268151 earlier_conclusion=failure earlier_completed_at=2026-11-30T06:33:15Z later_run_id=141677914031 later_conclusion=success later_completed_at=2026-11-30T06:40:09Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T06:42:21Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=3c948e2d42fa20f88dff81ec1c8a3206d76259c8 head_sha=0b954d6802b7cc0151bc29791fbd93c8e2c47f09 context="GOV-DOC-001 structural checks" earlier_run_id=141677913570 earlier_conclusion=cancelled earlier_completed_at=2026-11-30T06:40:03Z later_run_id=141677962900 later_conclusion=success later_completed_at=2026-11-30T06:40:18Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T06:42:21Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=f1313bbe6783535518889ee0aa77a9e130a287b1 head_sha=3e55b7c07a15a0cc8f2ecbefb5db4511fab8114a context="Session Evidence" earlier_run_id=141318190578 earlier_conclusion=failure earlier_completed_at=2026-11-29T10:51:57Z later_run_id=141324133702 later_conclusion=success later_completed_at=2026-11-29T11:09:50Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-29T11:10:19Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=33cc43deac16c2ad43f2430144542190159c0f54 head_sha=d99ab3fbfdbdb36d850fc474416e5d65470d30fe context="Session Evidence" earlier_run_id=141317952292 earlier_conclusion=failure earlier_completed_at=2026-11-29T10:51:07Z later_run_id=141624964145 later_conclusion=success later_completed_at=2026-11-30T04:07:37Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T04:09:32Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=020ea27b04ed14c9e619267f01be85a029f852ae head_sha=1175c27c4b6b1b8ec910a719649c4fb664a64421 context="Session Evidence" earlier_run_id=141334628661 earlier_conclusion=failure earlier_completed_at=2026-11-29T11:50:05Z later_run_id=141342298765 later_conclusion=success later_completed_at=2026-11-29T12:18:53Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-29T12:19:17Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=020ea27b04ed14c9e619267f01be85a029f852ae head_sha=1175c27c4b6b1b8ec910a719649c4fb664a64421 context="Session Evidence" earlier_run_id=141334679794 earlier_conclusion=failure earlier_completed_at=2026-11-29T11:50:19Z later_run_id=141342298765 later_conclusion=success later_completed_at=2026-11-29T12:18:53Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-29T12:19:17Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=020ea27b04ed14c9e619267f01be85a029f852ae head_sha=1175c27c4b6b1b8ec910a719649c4fb664a64421 context="GOV-DOC-001 structural checks" earlier_run_id=141334627766 earlier_conclusion=cancelled earlier_completed_at=2026-11-29T11:49:54Z later_run_id=141334635005 later_conclusion=success later_completed_at=2026-11-29T11:50:20Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-29T12:19:17Z
RED_REQUIRED_MERGES_SUMMARY total=71 red=62 missing=9 baselined=0 new=62 supersessions=35 filtered_out_of_window=19 unrecorded_inventories=0
```

执行结果：`exit=1`。


## 6. After implementation — real-token audit

验证结论以不变量及债务抵扣结果为准：before-run 实测 `total=71 red=62 missing=9 baselined=0 new=62`，after-run 实测 `total=71 red=62 missing=9 baselined=62 new=0`。`supersessions` 和 `filtered_out_of_window` 是随运行时刻漂移的观测值：before-run 分别为 `35`、`19`，after-run 分别为 `37`、`7`。这是因为 `--until` 默认取当前 UTC，两次运行之间窗口内新合入的 PR 会改变这两项；它们不属于固定不变量。

命令同上（此时 `--debt` 默认指向已落盘的 `scripts/ci/baselines/red-required-merges-debt.json`，62 条 active 记录）：

```text
RED_REQUIRED_MERGE a52f851605373de9ea5d594496ae448a12764279 GOV-DOC-002 metadata checks failure 2026-12-01T14:40:43Z 2026-12-01T14:41:13Z
RED_REQUIRED_MERGE a52f851605373de9ea5d594496ae448a12764279 Repository hygiene (hard gate) failure 2026-12-01T14:38:48Z 2026-12-01T14:41:13Z
RED_REQUIRED_MERGE a52f851605373de9ea5d594496ae448a12764279 Rust format (hard gate) MISSING MISSING 2026-12-01T14:41:13Z
RED_REQUIRED_MERGE a52f851605373de9ea5d594496ae448a12764279 Work-item claim uniqueness failure 2026-12-01T14:41:09Z 2026-12-01T14:41:13Z
RED_REQUIRED_MERGE a52f851605373de9ea5d594496ae448a12764279 Required context drift failure 2026-12-01T14:38:13Z 2026-12-01T14:41:13Z
RED_REQUIRED_MERGE a52f851605373de9ea5d594496ae448a12764279 Merge group coverage failure 2026-12-01T14:38:54Z 2026-12-01T14:41:13Z
RED_REQUIRED_MERGE a52f851605373de9ea5d594496ae448a12764279 Claim authority drift failure 2026-12-01T14:37:28Z 2026-12-01T14:41:13Z
RED_REQUIRED_MERGE a52f851605373de9ea5d594496ae448a12764279 Merge group payload dependencies failure 2026-12-01T14:38:37Z 2026-12-01T14:41:13Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 Branch freshness vs base failure 2026-12-01T14:04:22Z 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 GOV-DOC-002 metadata checks failure 2026-12-01T14:03:00Z 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 Schema non-empty audit (hard gate) MISSING MISSING 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 Bilingual docs coverage (ratchet) MISSING MISSING 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 Repository hygiene (hard gate) failure 2026-12-01T14:00:17Z 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 Session Evidence failure 2026-12-01T14:05:17Z 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 Work-item claim uniqueness failure 2026-12-01T14:04:31Z 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 Required context drift failure 2026-12-01T14:04:42Z 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 5260bd48515faaa97ecb9e2aa7f43dfb44946398 Claim authority drift failure 2026-12-01T14:02:12Z 2026-12-01T14:12:55Z
RED_REQUIRED_MERGE 4a4672ba8a3fed0fe51e8015bc89ce17e2af015b GOV-DOC-002 metadata checks failure 2026-12-01T13:17:32Z 2026-12-01T14:14:28Z
RED_REQUIRED_MERGE 4a4672ba8a3fed0fe51e8015bc89ce17e2af015b Repository hygiene (hard gate) failure 2026-12-01T13:15:17Z 2026-12-01T14:14:28Z
RED_REQUIRED_MERGE 4a4672ba8a3fed0fe51e8015bc89ce17e2af015b Session Evidence failure 2026-12-01T13:14:52Z 2026-12-01T14:14:28Z
RED_REQUIRED_MERGE 4a4672ba8a3fed0fe51e8015bc89ce17e2af015b Work-item claim uniqueness failure 2026-12-01T13:17:18Z 2026-12-01T14:14:28Z
RED_REQUIRED_MERGE 4a4672ba8a3fed0fe51e8015bc89ce17e2af015b Merge group coverage failure 2026-12-01T13:19:16Z 2026-12-01T14:14:28Z
RED_REQUIRED_MERGE 4a4672ba8a3fed0fe51e8015bc89ce17e2af015b Claim authority drift failure 2026-12-01T13:16:16Z 2026-12-01T14:14:28Z
RED_REQUIRED_MERGE 8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac GOV-DOC-002 metadata checks failure 2026-12-01T13:32:01Z 2026-12-01T14:13:04Z
RED_REQUIRED_MERGE 8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac Repository hygiene (hard gate) failure 2026-12-01T13:34:08Z 2026-12-01T14:13:04Z
RED_REQUIRED_MERGE 8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac Session Evidence failure 2026-12-01T13:30:56Z 2026-12-01T14:13:04Z
RED_REQUIRED_MERGE 8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac Work-item claim uniqueness failure 2026-12-01T13:33:35Z 2026-12-01T14:13:04Z
RED_REQUIRED_MERGE 8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac Merge group coverage failure 2026-12-01T13:33:40Z 2026-12-01T14:13:04Z
RED_REQUIRED_MERGE 8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac Claim authority drift failure 2026-12-01T13:32:21Z 2026-12-01T14:13:04Z
RED_REQUIRED_MERGE 8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac Merge group payload dependencies failure 2026-12-01T13:34:55Z 2026-12-01T14:13:04Z
RED_REQUIRED_MERGE 8eb23ac7a9fba3494cc51d096b1336b8391e07a5 GOV-DOC-002 metadata checks failure 2026-12-01T13:58:46Z 2026-12-01T14:14:14Z
RED_REQUIRED_MERGE 8eb23ac7a9fba3494cc51d096b1336b8391e07a5 Repository hygiene (hard gate) failure 2026-12-01T13:57:07Z 2026-12-01T14:14:14Z
RED_REQUIRED_MERGE 8eb23ac7a9fba3494cc51d096b1336b8391e07a5 Work-item claim uniqueness failure 2026-12-01T13:58:33Z 2026-12-01T14:14:14Z
RED_REQUIRED_MERGE 8eb23ac7a9fba3494cc51d096b1336b8391e07a5 Required context drift failure 2026-12-01T13:58:22Z 2026-12-01T14:14:14Z
RED_REQUIRED_MERGE 8eb23ac7a9fba3494cc51d096b1336b8391e07a5 Claim authority drift failure 2026-12-01T14:02:31Z 2026-12-01T14:14:14Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 GOV-DOC-002 metadata checks failure 2026-12-01T14:34:41Z 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 BMCP protocol index (hard gate) MISSING MISSING 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 Schema non-empty audit (hard gate) MISSING MISSING 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 Repository hygiene (hard gate) failure 2026-12-01T14:34:53Z 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 Session Evidence failure 2026-12-01T14:33:54Z 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 Session identity ratchet MISSING MISSING 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 Work-item claim uniqueness failure 2026-12-01T14:34:37Z 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 Session identity preflight MISSING MISSING 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 Required context drift failure 2026-12-01T14:34:21Z 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE b5c4eb54206801b19471ad0783ea944d99160714 Claim authority drift failure 2026-12-01T14:34:16Z 2026-12-01T14:36:54Z
RED_REQUIRED_MERGE e45e6a52b01c2bd0cb311436fcb7278d23e5be5f Repository hygiene (hard gate) failure 2026-12-01T11:53:42Z 2026-12-01T14:14:00Z
RED_REQUIRED_MERGE e45e6a52b01c2bd0cb311436fcb7278d23e5be5f Session Evidence failure 2026-12-01T12:28:51Z 2026-12-01T14:14:00Z
RED_REQUIRED_MERGE e45e6a52b01c2bd0cb311436fcb7278d23e5be5f Required context drift failure 2026-12-01T11:53:33Z 2026-12-01T14:14:00Z
RED_REQUIRED_MERGE e45e6a52b01c2bd0cb311436fcb7278d23e5be5f Claim authority drift failure 2026-12-01T11:52:49Z 2026-12-01T14:14:00Z
RED_REQUIRED_MERGE 8492044f7a861fc67a4173422878a657e7d6adfb GOV-DOC-002 metadata checks failure 2026-12-01T14:09:23Z 2026-12-01T14:15:47Z
RED_REQUIRED_MERGE 8492044f7a861fc67a4173422878a657e7d6adfb Repository hygiene (hard gate) failure 2026-12-01T14:08:44Z 2026-12-01T14:15:47Z
RED_REQUIRED_MERGE 8492044f7a861fc67a4173422878a657e7d6adfb Session Evidence failure 2026-12-01T14:11:23Z 2026-12-01T14:15:47Z
RED_REQUIRED_MERGE 8492044f7a861fc67a4173422878a657e7d6adfb Work-item claim uniqueness failure 2026-12-01T14:08:44Z 2026-12-01T14:15:47Z
RED_REQUIRED_MERGE 8492044f7a861fc67a4173422878a657e7d6adfb Required context drift failure 2026-12-01T14:08:05Z 2026-12-01T14:15:47Z
RED_REQUIRED_MERGE 8492044f7a861fc67a4173422878a657e7d6adfb Claim authority drift failure 2026-12-01T14:07:32Z 2026-12-01T14:15:47Z
RED_REQUIRED_MERGE 14cd18886f7b0d4d3df36ee39763b553ae31f03f GOV-DOC-002 metadata checks failure 2026-12-01T13:31:07Z 2026-12-01T13:37:24Z
RED_REQUIRED_MERGE 14cd18886f7b0d4d3df36ee39763b553ae31f03f Repository hygiene (hard gate) failure 2026-12-01T13:24:35Z 2026-12-01T13:37:24Z
RED_REQUIRED_MERGE 14cd18886f7b0d4d3df36ee39763b553ae31f03f Session Evidence failure 2026-12-01T13:23:50Z 2026-12-01T13:37:24Z
RED_REQUIRED_MERGE 14cd18886f7b0d4d3df36ee39763b553ae31f03f Work-item claim uniqueness failure 2026-12-01T13:30:18Z 2026-12-01T13:37:24Z
RED_REQUIRED_MERGE 14cd18886f7b0d4d3df36ee39763b553ae31f03f Merge group coverage failure 2026-12-01T13:23:52Z 2026-12-01T13:37:24Z
RED_REQUIRED_MERGE 14cd18886f7b0d4d3df36ee39763b553ae31f03f Claim authority drift failure 2026-12-01T13:25:10Z 2026-12-01T13:37:24Z
RED_REQUIRED_MERGE 7724550e81928938b08dd52666d6904b437048be Session Evidence failure 2026-12-01T10:55:57Z 2026-12-01T11:28:49Z
RED_REQUIRED_MERGE 7724550e81928938b08dd52666d6904b437048be Claim authority drift failure 2026-12-01T10:55:38Z 2026-12-01T11:28:49Z
RED_REQUIRED_MERGE b535a0a8d945231ea41ffd5b4d6041f3db92da30 Session Evidence failure 2026-12-01T09:33:03Z 2026-12-01T11:28:12Z
RED_REQUIRED_MERGE f299f8221c7482af39edb6077bd115cbba80603c Claim authority drift failure 2026-12-01T10:54:31Z 2026-12-01T11:13:00Z
RED_REQUIRED_MERGE 3f1da3aa9ea1a2339d9c88ad2fdb64cf7e60d77a Session Evidence self-test (base) MISSING MISSING 2026-12-01T08:54:35Z
RED_REQUIRED_MERGE 0a8d3a597fde21478772107cafc04c729f47b290 Claim authority drift failure 2026-12-01T10:53:11Z 2026-12-01T11:29:49Z
RED_REQUIRED_MERGE 3ca7d935e829a920982c0d8b33996a7ecae4e4fe Schema non-empty audit (hard gate) MISSING MISSING 2026-12-01T02:35:18Z
RED_REQUIRED_MERGE d448fd6f657c70e6748870745848e81989e65983 GOV-DOC-001 structural checks failure 2026-12-01T09:25:55Z 2026-12-01T11:30:33Z
RED_REQUIRED_MERGE d448fd6f657c70e6748870745848e81989e65983 Repository hygiene (hard gate) failure 2026-12-01T09:28:42Z 2026-12-01T11:30:33Z
RED_REQUIRED_MERGE d448fd6f657c70e6748870745848e81989e65983 Session Evidence failure 2026-12-01T09:27:19Z 2026-12-01T11:30:33Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=b3a846613c792360adfba0d1cb15f340609342c3 head_sha=67302aad25863620fd35ba94fbfad232b5138746 context="GOV-DOC-001 structural checks" earlier_run_id=142856905894 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T17:47:53Z later_run_id=142856928522 later_conclusion=success later_completed_at=2026-12-01T17:48:15Z earlier_input_identity=UNAVAILABLE later_input_identity=ab346110819a76d84db3d5aa538b7ec58d214f58a8925df69a6eb3b510d69f1c same_verified_input=false merged_at=2026-12-01T17:56:38Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=304939d6ad69830193fbc648d53fbad4d374adba head_sha=938150b4605cdf8ce9e4ed4145dd416fd5acf4e8 context="GOV-DOC-001 structural checks" earlier_run_id=142893875309 earlier_conclusion=failure earlier_completed_at=2026-12-01T18:41:25Z later_run_id=142923350098 later_conclusion=success later_completed_at=2026-12-01T19:24:07Z earlier_input_identity=e18d608ebf10c1cdd2e146b66b4926b8a62b0530bfac4d9ee28f7a7be0f891ae later_input_identity=bf56bf804cfaf59619c5cd07176389236b1fcd2ea4bf7425423e1051ea0b0dd3 same_verified_input=false merged_at=2026-12-01T19:25:00Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=304939d6ad69830193fbc648d53fbad4d374adba head_sha=938150b4605cdf8ce9e4ed4145dd416fd5acf4e8 context="GOV-DOC-001 structural checks" earlier_run_id=142923114937 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T19:23:45Z later_run_id=142923350098 later_conclusion=success later_completed_at=2026-12-01T19:24:07Z earlier_input_identity=db9deed75e89adca8f6e0f9cc084386b4b3980c67ffc99219021ca47299a31f9 later_input_identity=bf56bf804cfaf59619c5cd07176389236b1fcd2ea4bf7425423e1051ea0b0dd3 same_verified_input=false merged_at=2026-12-01T19:25:00Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=9c97bcc4ba424b5b7831c6e8b27b4f5bc671acec head_sha=144a349cf6517217f2eb8978bbd79691fb0abace context="GOV-DOC-001 structural checks" earlier_run_id=142651278037 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T12:54:27Z later_run_id=142655284997 later_conclusion=success later_completed_at=2026-12-01T13:21:23Z earlier_input_identity=UNAVAILABLE later_input_identity=6436c7510e9647b05b40395c4e2086505517f390ed38944963b1b45fa86ff1a6 same_verified_input=false merged_at=2026-12-01T15:27:51Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=9c97bcc4ba424b5b7831c6e8b27b4f5bc671acec head_sha=144a349cf6517217f2eb8978bbd79691fb0abace context="GOV-DOC-001 structural checks" earlier_run_id=142654249022 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T12:56:11Z later_run_id=142655284997 later_conclusion=success later_completed_at=2026-12-01T13:21:23Z earlier_input_identity=UNAVAILABLE later_input_identity=6436c7510e9647b05b40395c4e2086505517f390ed38944963b1b45fa86ff1a6 same_verified_input=false merged_at=2026-12-01T15:27:51Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=9c97bcc4ba424b5b7831c6e8b27b4f5bc671acec head_sha=144a349cf6517217f2eb8978bbd79691fb0abace context="GOV-DOC-001 structural checks" earlier_run_id=142677270343 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T13:36:05Z later_run_id=142679758372 later_conclusion=success later_completed_at=2026-12-01T13:56:37Z earlier_input_identity=UNAVAILABLE later_input_identity=d84bc35444bc6f5e9d240e90e0bcb636e261c6af182acab97c1bb559b931dac9 same_verified_input=false merged_at=2026-12-01T15:27:51Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=8eb23ac7a9fba3494cc51d096b1336b8391e07a5 head_sha=def004e558b76b3b75fd7f8db21238654e74ae41 context="GOV-DOC-001 structural checks" earlier_run_id=142678709955 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T13:37:16Z later_run_id=142680507143 later_conclusion=success later_completed_at=2026-12-01T14:00:54Z earlier_input_identity=UNAVAILABLE later_input_identity=03a5714142de2b6ca9af26e51da65a5b43af3a6fc608c5fe7382cb81019ebdf6 same_verified_input=false merged_at=2026-12-01T14:14:14Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=e45e6a52b01c2bd0cb311436fcb7278d23e5be5f head_sha=577bef8bec48adb3799033a0776541be06ba9519 context="GOV-DOC-001 structural checks" earlier_run_id=142628174695 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T12:10:45Z later_run_id=142628732930 later_conclusion=success later_completed_at=2026-12-01T12:17:03Z earlier_input_identity=UNAVAILABLE later_input_identity=759093f75c215c577695eb577d003b0b330b302c6d7366736d3a9d8334a44aff same_verified_input=false merged_at=2026-12-01T14:14:00Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=14cd18886f7b0d4d3df36ee39763b553ae31f03f head_sha=d804407085c066c44fc38ab3b247ab38bd7fcabc context="GOV-DOC-001 structural checks" earlier_run_id=142655572453 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T12:57:45Z later_run_id=142656229611 later_conclusion=success later_completed_at=2026-12-01T13:25:12Z earlier_input_identity=UNAVAILABLE later_input_identity=a2d8262872741bbb2e23b15cfb29fe98bb2a1b092a6b89878124175afd5e95bf same_verified_input=false merged_at=2026-12-01T13:37:24Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=aaff772c2cbdcf1bcae14b375905168451c8a721 head_sha=2c273182f8fd7df563cabf91aa5d92b3e8d1dd5a context="GOV-DOC-001 structural checks" earlier_run_id=142706682807 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T14:20:08Z later_run_id=142715764122 later_conclusion=success later_completed_at=2026-12-01T14:37:06Z earlier_input_identity=UNAVAILABLE later_input_identity=a5bc0c16959313aa3cde4243ee0a3c19428b57abea976357b31403e85351db08 same_verified_input=false merged_at=2026-12-01T14:43:05Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=aaff772c2cbdcf1bcae14b375905168451c8a721 head_sha=2c273182f8fd7df563cabf91aa5d92b3e8d1dd5a context="GOV-DOC-001 structural checks" earlier_run_id=142708663746 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T14:30:29Z later_run_id=142715764122 later_conclusion=success later_completed_at=2026-12-01T14:37:06Z earlier_input_identity=UNAVAILABLE later_input_identity=a5bc0c16959313aa3cde4243ee0a3c19428b57abea976357b31403e85351db08 same_verified_input=false merged_at=2026-12-01T14:43:05Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=0a8d3a597fde21478772107cafc04c729f47b290 head_sha=1684e3ef76144ebd7d5b627a01f1666bdef71521 context="Session Evidence" earlier_run_id=142585104855 earlier_conclusion=failure earlier_completed_at=2026-12-01T10:53:18Z later_run_id=142594624342 later_conclusion=success later_completed_at=2026-12-01T11:09:55Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-12-01T11:29:49Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=dac5e639dc4927a917e18fd47c87287521d59f6b head_sha=0052ac3e11caf97f7b728bbcbb775b31e88ee42c context="GOV-DOC-001 structural checks" earlier_run_id=142315424235 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T01:12:20Z later_run_id=142315583144 later_conclusion=success later_completed_at=2026-12-01T01:12:46Z earlier_input_identity=UNAVAILABLE later_input_identity=f6d3163f1e845ff740695ada9aced534731c4193ecbee4ad998fefc4590e4d0d same_verified_input=false merged_at=2026-12-01T01:21:28Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=e4f1ce748707a165a93a76fb2b987229061e4cd1 head_sha=e923c357e8bdb92096b651576c268e43d8b5cbff context="GOV-DOC-001 structural checks" earlier_run_id=142297141735 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T00:33:07Z later_run_id=142297205491 later_conclusion=success later_completed_at=2026-12-01T00:33:34Z earlier_input_identity=UNAVAILABLE later_input_identity=a12a299902f100041160a0190d94dfd0ae3a15e90e6c1c6b286e4e11e8644c67 same_verified_input=false merged_at=2026-12-01T00:37:32Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=2b870e0ac6776d976f3dd674940363002ddd8017 head_sha=b3a54ae13764cb5502e1f4326a257f1e2fc7a1b4 context="GOV-DOC-001 structural checks" earlier_run_id=142339008427 earlier_conclusion=cancelled earlier_completed_at=2026-12-01T02:05:23Z later_run_id=142339197982 later_conclusion=success later_completed_at=2026-12-01T02:05:40Z earlier_input_identity=c93e0f3b745f5b4cd8b653a42f53c69cb5898f1640fd3905d6341d30968b57cd later_input_identity=049362fae478a9d79f58806014952fcda73b59e001403fad4a3f3eeec46ba92a same_verified_input=false merged_at=2026-12-01T02:15:55Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=fbf3b5076438861f20771a2022d7e5f226f276b2 head_sha=77fa2e41805eec9c16895a9e3a389f086e68a7ee context="GOV-DOC-001 structural checks" earlier_run_id=142447426188 earlier_conclusion=failure earlier_completed_at=2026-12-01T06:29:12Z later_run_id=142449063859 later_conclusion=success later_completed_at=2026-12-01T06:32:50Z earlier_input_identity=1105b83cce4b8ecadaa7c3e661272efaf7a97d68feed0c79e1d25d6888f9f9bb later_input_identity=1371e8340033f0a01d976c41e7dd68a606bfc232acd55d394f56b7d6b6a69f74 same_verified_input=false merged_at=2026-12-01T06:33:40Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=07b7ddba4c9bf331cba70722936b44e0986060c3 head_sha=21a81bd1b6470949bf4cada7bf4cc0fa48795c5a context="GOV-DOC-001 structural checks" earlier_run_id=142157162211 earlier_conclusion=failure earlier_completed_at=2026-11-30T20:27:29Z later_run_id=142164314336 later_conclusion=success later_completed_at=2026-11-30T20:38:48Z earlier_input_identity=5b1f6a60386acdfb5ed23cc28b002c1bf8c07e562775a980b8fff230662384ac later_input_identity=ed538f30b576df4d67bf7e76be153ea1986e775b1ec9d9425508ac0027cf97fb same_verified_input=false merged_at=2026-11-30T20:52:23Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=74bed70d506b86aad8c32c5c639863f1183865d6 head_sha=31a70a3953db3c42c02e056428279077a01bfd54 context="GOV-DOC-001 structural checks" earlier_run_id=142177915830 earlier_conclusion=cancelled earlier_completed_at=2026-11-30T21:00:46Z later_run_id=142178040496 later_conclusion=success later_completed_at=2026-11-30T21:01:29Z earlier_input_identity=UNAVAILABLE later_input_identity=f2c85acb1ec58f931783449e2ba904f45f2c225cb964b306c4c134b8a21fd3de same_verified_input=false merged_at=2026-11-30T21:10:57Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=15132adb903f9c13bb71a88176eff60684600a4f head_sha=34e9a0a58e008275020af4ab4d93a9531f077220 context="Repository hygiene (hard gate)" earlier_run_id=142078959506 earlier_conclusion=cancelled earlier_completed_at=2026-11-30T18:27:13Z later_run_id=142080133309 later_conclusion=success later_completed_at=2026-11-30T18:32:08Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T18:35:31Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=15132adb903f9c13bb71a88176eff60684600a4f head_sha=34e9a0a58e008275020af4ab4d93a9531f077220 context="Session identity preflight" earlier_run_id=142078961450 earlier_conclusion=cancelled earlier_completed_at=2026-11-30T18:27:13Z later_run_id=142080131991 later_conclusion=success later_completed_at=2026-11-30T18:31:58Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T18:35:31Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=15132adb903f9c13bb71a88176eff60684600a4f head_sha=34e9a0a58e008275020af4ab4d93a9531f077220 context="Session identity ratchet" earlier_run_id=142078960837 earlier_conclusion=cancelled earlier_completed_at=2026-11-30T18:27:13Z later_run_id=142080131560 later_conclusion=success later_completed_at=2026-11-30T18:29:29Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T18:35:31Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=15132adb903f9c13bb71a88176eff60684600a4f head_sha=34e9a0a58e008275020af4ab4d93a9531f077220 context="Branch freshness vs base" earlier_run_id=142078961252 earlier_conclusion=cancelled earlier_completed_at=2026-11-30T18:27:13Z later_run_id=142080127469 later_conclusion=success later_completed_at=2026-11-30T18:29:29Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T18:35:31Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=15132adb903f9c13bb71a88176eff60684600a4f head_sha=34e9a0a58e008275020af4ab4d93a9531f077220 context="GOV-DOC-001 structural checks" earlier_run_id=142078958210 earlier_conclusion=cancelled earlier_completed_at=2026-11-30T18:27:13Z later_run_id=142080127072 later_conclusion=success later_completed_at=2026-11-30T18:29:52Z earlier_input_identity=UNAVAILABLE later_input_identity=54101bf90b00cac1fab7cba641954c458736de134eb1019be31ccf58c486063e same_verified_input=false merged_at=2026-11-30T18:35:31Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=733d7ab72518d62026a7f310b45260f23819a5ad head_sha=ce73eba3737446ee55cff91afd9f2448ef20d9b7 context="Session Evidence" earlier_run_id=141659544566 earlier_conclusion=failure earlier_completed_at=2026-11-30T05:50:26Z later_run_id=141661275241 later_conclusion=success later_completed_at=2026-11-30T05:54:48Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T05:57:36Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=4afbd83409b97a61c124e80ebe13b7591ada1743 head_sha=e44ec3162c39a0b9dcd5bfdd89cf647350bb3d6c context="Session Evidence" earlier_run_id=141658748610 earlier_conclusion=failure earlier_completed_at=2026-11-30T05:48:04Z later_run_id=141660598892 later_conclusion=success later_completed_at=2026-11-30T05:52:50Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T05:53:23Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=4afbd83409b97a61c124e80ebe13b7591ada1743 head_sha=e44ec3162c39a0b9dcd5bfdd89cf647350bb3d6c context="Session Evidence" earlier_run_id=141659363132 earlier_conclusion=failure earlier_completed_at=2026-11-30T05:50:18Z later_run_id=141660598892 later_conclusion=success later_completed_at=2026-11-30T05:52:50Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T05:53:23Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=4afbd83409b97a61c124e80ebe13b7591ada1743 head_sha=e44ec3162c39a0b9dcd5bfdd89cf647350bb3d6c context="Session Evidence" earlier_run_id=141659799494 earlier_conclusion=failure earlier_completed_at=2026-11-30T05:50:56Z later_run_id=141660598892 later_conclusion=success later_completed_at=2026-11-30T05:52:50Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T05:53:23Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=4afbd83409b97a61c124e80ebe13b7591ada1743 head_sha=e44ec3162c39a0b9dcd5bfdd89cf647350bb3d6c context="Session Evidence" earlier_run_id=141660025038 earlier_conclusion=failure earlier_completed_at=2026-11-30T05:52:08Z later_run_id=141660598892 later_conclusion=success later_completed_at=2026-11-30T05:52:50Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T05:53:23Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=4afbd83409b97a61c124e80ebe13b7591ada1743 head_sha=e44ec3162c39a0b9dcd5bfdd89cf647350bb3d6c context="GOV-DOC-001 structural checks" earlier_run_id=141659554230 earlier_conclusion=cancelled earlier_completed_at=2026-11-30T05:50:26Z later_run_id=141659851043 later_conclusion=success later_completed_at=2026-11-30T05:50:53Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T05:53:23Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=e8878cee1eed055aaca591ebd0f31a72ebf2cd1a head_sha=10ac45d8751ac6e5107afbd7557d3e35f6fb0402 context="GOV-DOC-001 structural checks" earlier_run_id=141669727043 earlier_conclusion=failure earlier_completed_at=2026-11-30T06:18:58Z later_run_id=141670018348 later_conclusion=success later_completed_at=2026-11-30T06:19:20Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T06:23:12Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=3c948e2d42fa20f88dff81ec1c8a3206d76259c8 head_sha=0b954d6802b7cc0151bc29791fbd93c8e2c47f09 context="Session Evidence" earlier_run_id=141675268151 earlier_conclusion=failure earlier_completed_at=2026-11-30T06:33:15Z later_run_id=141677914031 later_conclusion=success later_completed_at=2026-11-30T06:40:09Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T06:42:21Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=3c948e2d42fa20f88dff81ec1c8a3206d76259c8 head_sha=0b954d6802b7cc0151bc29791fbd93c8e2c47f09 context="GOV-DOC-001 structural checks" earlier_run_id=141677913570 earlier_conclusion=cancelled earlier_completed_at=2026-11-30T06:40:03Z later_run_id=141677962900 later_conclusion=success later_completed_at=2026-11-30T06:40:18Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T06:42:21Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=f1313bbe6783535518889ee0aa77a9e130a287b1 head_sha=3e55b7c07a15a0cc8f2ecbefb5db4511fab8114a context="Session Evidence" earlier_run_id=141318190578 earlier_conclusion=failure earlier_completed_at=2026-11-29T10:51:57Z later_run_id=141324133702 later_conclusion=success later_completed_at=2026-11-29T11:09:50Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-29T11:10:19Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=33cc43deac16c2ad43f2430144542190159c0f54 head_sha=d99ab3fbfdbdb36d850fc474416e5d65470d30fe context="Session Evidence" earlier_run_id=141317952292 earlier_conclusion=failure earlier_completed_at=2026-11-29T10:51:07Z later_run_id=141624964145 later_conclusion=success later_completed_at=2026-11-30T04:07:37Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-30T04:09:32Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=020ea27b04ed14c9e619267f01be85a029f852ae head_sha=1175c27c4b6b1b8ec910a719649c4fb664a64421 context="Session Evidence" earlier_run_id=141334628661 earlier_conclusion=failure earlier_completed_at=2026-11-29T11:50:05Z later_run_id=141342298765 later_conclusion=success later_completed_at=2026-11-29T12:18:53Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-29T12:19:17Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=020ea27b04ed14c9e619267f01be85a029f852ae head_sha=1175c27c4b6b1b8ec910a719649c4fb664a64421 context="Session Evidence" earlier_run_id=141334679794 earlier_conclusion=failure earlier_completed_at=2026-11-29T11:50:19Z later_run_id=141342298765 later_conclusion=success later_completed_at=2026-11-29T12:18:53Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-29T12:19:17Z
REQUIRED_CONTEXT_SUPERSESSION merge_sha=020ea27b04ed14c9e619267f01be85a029f852ae head_sha=1175c27c4b6b1b8ec910a719649c4fb664a64421 context="GOV-DOC-001 structural checks" earlier_run_id=141334627766 earlier_conclusion=cancelled earlier_completed_at=2026-11-29T11:49:54Z later_run_id=141334635005 later_conclusion=success later_completed_at=2026-11-29T11:50:20Z earlier_input_identity=UNAVAILABLE later_input_identity=UNAVAILABLE same_verified_input=false merged_at=2026-11-29T12:19:17Z
RED_REQUIRED_MERGES_SUMMARY total=71 red=62 missing=9 baselined=62 new=0 supersessions=37 filtered_out_of_window=7 unrecorded_inventories=0
```

执行结果：`exit=0`，耗时约 `533s`。


这一差异不影响结论：62 条历史债务被精确抵扣，after-run 的 `new=0`。

## 7. Baseline and window invariants

- `scripts/ci/baselines/red-required-merges.txt` 保持原样，原有两条记录不移动、不删除、不改写。
- 62 条历史失败事件只进入独立文件 `scripts/ci/baselines/red-required-merges-debt.json`。
- 不将 62 条记录追加到原 shrink-only baseline。
- 审计窗口仍为 `2026-11-29T10:57:57Z`。
- 不改变 `--since` 的既有行为或默认值。
- 不改变 `total`、`red`、`missing`、`baselined`、`new`、`supersessions`、`filtered_out_of_window`、`unrecorded_inventories` 的字段名或顺序。

## 8. Required regression checks

执行器必须验证：

1. 实际台账恰有 62 条记录。
2. 台账事件键无重复。
3. 台账事件键集合与 §3 的 62 条内联观测集合完全相等。
4. 62 条记录全部为 `active`。
5. 记录排序符合 `merge_timestamp` 升序，同一 merge 内 `check_name` 升序。
6. 同一 merge SHA、同一 check、不同 failure timestamp 的新事件仍然是 new。
7. 不同 merge SHA 不继承历史债务。
8. 不同 check name 不继承历史债务。
9. `MISSING` 不进入债务键，也不被债务台账豁免。
10. `retired` 仍精确抑制其原事件，不抑制其他时间戳事件。
11. 损坏 JSON、非法 schema、非法字段、非法时间戳、重复事件键均 fail-closed，退出码为 2。
12. 缺省台账按空台账处理。
13. 原 baseline 保持不变。
14. CI 不自动写入或更新债务台账。
15. summary 字段和字段顺序保持不变。

## 9. Local unit-test evidence

Required offline command:

```powershell
Set-Location scripts/ci
python -m unittest -v test_check_red_required_merges.py test_red_required_merges_debt.py test_failure_set_diff.py test_bind_gov_doc_001_input.py
```

Expected:

- Existing tests pass.
- The new debt-ledger tests pass.
- The 62-record ledger/observation equality test passes.
- Invalid debt input produces the expected incomplete/error path.
- No network or GitHub token is required by unit tests.

Actual result:

```text
cd scripts/ci
python -X utf8 -m unittest test_check_red_required_merges.py test_red_required_merges_debt.py test_failure_set_diff.py test_bind_gov_doc_001_input.py
----------------------------------------------------------------------
Ran 146 tests in 0.082s

OK
exit=0
```

```text
python -X utf8 -m unittest -v test_red_required_merges_debt.py
Ran 26 tests in 0.021s

OK
exit=0
```


## 10. Governance

AID-2026-926 remains **UNCLAIMED**.

This work record is non-canonical and informative. It does not claim Owner approval, implementation ownership, or verification completion.

The debt ledger is Owner-maintained governance data:

- Only an authorized Owner or governance maintainer may add or retire entries.
- CI must never automatically register newly observed failures as debt.
- A retirement preserves the exact historical event key as a tombstone.
- Any future debt modification requires explicit governance authorization and evidence.

## 11. Verification status

Current status: `Unverified`

No claim is made here that the modified checker has been compiled, that unit tests have passed, or that the after-implementation real-token audit has been executed.

The work can be marked verified only after:

1. The complete local unit-test command passes.
2. The actual ledger is confirmed to contain exactly the 62 authoritative events.
3. The before-run evidence is preserved.
4. The after-run evidence is captured from an actual execution.
5. The after-run reports `baselined=62` and `new=0`, with exit code 0.
6. A new event with a different timestamp remains a new failure.
7. The original baseline is confirmed unchanged.
8. The observation window and summary contract remain unchanged.
9. The final changed-file set is reviewed against the approved scope.
