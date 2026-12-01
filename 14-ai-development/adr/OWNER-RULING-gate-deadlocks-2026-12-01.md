---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: decision-record
  lifecycle:
    approval:
      decision_status: Approved
      approver: Project Owner
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: 8b42320fd141d044310dd43cb8dd462edbd53ade29af1a334cef2648d0a3a3c0
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - ".github/workflows/red-required-merges.yml:45-55"
        - "scripts/ci/baselines/red-required-merges.txt:6"
        - "scripts/ci/check_red_required_merges.py:1297-1318"
        - "scripts/ci/check_red_required_merges.py:1367"
        - "scripts/ci/check_required_context_drift.py:68,175-223,810-815"
        - "scripts/ci/check_protection_fingerprint.py:49,134-155,614-650,858-862"
        - "scripts/ci/baselines/protection-fingerprint.json"
        - "scripts/ci/check_base_branch_health.py:251-296"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-01"
      last_verification_note: "裁定依据为 Owner 提供的 origin/main 代码位置、实际 API 探测结果及原始审计记录；未将推测值作为证据。"
    usage_status: Active
    modification_status: Pending-Reapproval
    supersession:
      supersedes: []
      supersession_reason: "本文件首次裁定三个结构性门禁死锁的处理口径。"
      effective_date: "2026-12-01"
  authority:
    canonical_status: Canonical
    canonical_scope: "AiMemoryBrainArchitecture 仓库 A、B、C 三类 required check 的治理裁定。"
    canonical_scope_id: "ai-development/owner-ruling-gate-deadlocks-2026-12-01"
    canonical_scope_keywords:
      - red-required-merges
      - required-context-drift
      - protection-fingerprint
      - base-branch-health
      - historical-failure-debt
    canonical_conflict_status: None
    normative_status: Normative
---

# OWNER RULING — Required Gate Structural Deadlocks
本裁定一次性确定 A、B、C 三类结构性门禁问题的规范处理口径。
A 采用历史失败债务台账；B 禁止回退观察源产生 PASS；C 确认排除自身及未完成运行属于缺陷修复。
本裁定自 2026-12-01 起适用，未经 Project Owner 正式裁定不得改变其规范含义。

## 0. 文档属性与裁定效力

本文件放置于 `14-ai-development/adr/` 目录，`role` 取文档管理闭集值 `decision-record`，而非目录名称对应的非闭集角色值 `adr`。

本文件是 Owner 授权的规范性门禁裁定。执行代理负责依据本文件实施对应修改和验证，不得自行扩大豁免范围、改变 required check 语义或将观察能力不足解释为合规。

文中 MUST、MUST NOT 分别表示强制要求与绝对禁止。

## 1. A：Audit red required merges 历史失败与 shrink-only ratchet 死锁

### 1.1 裁定结论

**MUST 采用独立历史失败债务台账登记窗口激活前已经存在的失败事件；历史债务不计入新增失败，但同一 SHA、同一检查出现新的失败事件 MUST 重新计入 ratchet。**

不调整门禁激活边界，不将既有失败记录伪装成新的 baseline 内容。

### 1.2 生效边界

本裁定适用于：

- `.github/workflows/red-required-merges.yml`；
- `scripts/ci/check_red_required_merges.py`；
- `scripts/ci/baselines/red-required-merges.txt`；
- 新增的 `scripts/ci/baselines/red-required-merges-debt.json`。

审计窗口仍以现有门禁激活边界为准：

`--since "2026-11-29T10:57:57Z"`

该时间对应 PR #1666、commit `675708b13` 的 authored 时间，也是该门禁自身的激活边界。

历史债务登记仅覆盖本裁定确认的窗口内既存失败事件，不构成未来失败的通用豁免。

### 1.3 债务台账及判定规则

独立债务台账必须采用可机器读取、可逐项复核的记录结构。

每条记录至少包含：

1. `head_sha`：发生失败的合并提交 SHA。
2. `check_name`：失败的 required check 名称。
3. `failure_timestamp`：原始失败事件时间。
4. `merge_timestamp`：对应合并时间。
5. `debt_status`：`active` 或 `retired`。
6. `evidence_reference`：原始审计证据定位。

**债务事件的唯一识别键为 `(head_sha, check_name, failure_timestamp)`。**

执行规则：

- `active` 债务仅覆盖完全匹配的历史失败事件。
- 同 SHA、同检查，但出现不同 `failure_timestamp` 的失败，属于新的失败事件，MUST 计入 `new_failures`。
- 不同 SHA 或不同检查的失败，不得继承既有债务豁免。
- MISSING 继续遵循原有规则：保持可观测，但不进入失败 ratchet。
- 未登记的非 MISSING 失败 MUST 产生失败结果。

判定式规范为：

`new_failures = observed_non_missing_failures - baseline_findings - active_historical_debt_events`

其中，`baseline_findings` 继续遵守 shrink-only；`active_historical_debt_events` 是独立债务集合，不得写入原 baseline 冒充既有 finding。

原有 `new_failures` 非空即失败的出口语义保持不变。

台账维护责任归 Project Owner 指定的治理维护者。每次审计发现新历史债务候选时，必须先核验原始 SHA、检查名称和失败时间，再由 Owner 授权登记。台账不得由 CI 在发现红色结果时自动扩充。

债务项仅在原失败事件已不再出现在审计观察结果、且同 SHA 同检查已有可核验的成功完成证据后，方可申请退役；退役须经 Owner 确认并保留原始记录及退役证据。退役不得使仍然可观察的原失败事件重新成为新增失败，也不得屏蔽新的失败事件。

### 1.4 为什么不选择另外两个方向

**不选择 (i)：前移窗口起点。**

门禁窗口起点是该门禁自身激活边界。将起点前移以寻找一个无红合并时点，会把门禁激活前的历史记录混入新门禁的审计范围，改变原定审计对象。该做法不是债务治理，而是通过扩大观察范围制造新的失败集合，不能解决 shrink-only 与历史状态之间的结构矛盾。

**不选择 (iii)：历史窗口冻结。**

冻结整个历史窗口会把窗口内历史失败和后续发生的同 SHA、同检查新失败混为不可变历史。其结果可能使重复失败长期失去检测能力，削弱 ratchet 对真实回归的约束。独立债务事件台账能够精确区分原始失败与后续失败，因而具有更明确的审计边界。

### 1.5 禁令

- 不得前移或后移现有门禁激活边界以消除红色结果。
- 不得将已知八条失败直接写入 shrink-only baseline。
- 不得把未来失败自动登记为历史债务。
- 不得使用 SHA 单独作为豁免键。
- 不得将同 SHA、同检查的新失败视为原历史事件。
- 不得将 MISSING 转换成已解决的历史失败。
- 不得因 ratchet 当前存在历史债务而降低新失败检测标准。

### 1.6 证据引用

代码及配置证据：

- `.github/workflows/red-required-merges.yml:45-55`
- `scripts/ci/baselines/red-required-merges.txt:6`
- `scripts/ci/check_red_required_merges.py:1297-1318`
- `scripts/ci/check_red_required_merges.py:1367`

原始 baseline 声明：

`# Baseline is shrink-only: existing findings may be retired, but new findings may not be added.`

原始观察记录：

```text
7724550e8 Session Evidence failure 2026-12-01T10:55:57Z/11:28:49Z
7724550e8 Claim authority drift failure 2026-12-01T10:55:38Z/11:28:49Z
b535a0a8d Session Evidence failure 2026-12-01T09:33:03Z/11:28:12Z
f299f8221 Claim authority drift failure 2026-12-01T10:54:31Z/11:13:00Z
0a8d3a597 Claim authority drift failure 2026-12-01T10:53:11Z/11:29:49Z
d448fd6f6 GOV-DOC-001 structural checks failure 2026-12-01T09:25:55Z/11:30:33Z
d448fd6f6 Repository hygiene (hard gate) failure 2026-12-01T09:28:42Z/11:30:33Z
d448fd6f6 Session Evidence failure 2026-12-01T09:27:19Z/11:30:33Z
（另有 3f1da3aa9 / 3ca7d935e 两条 MISSING，已在 ratchet 外，仅观测）
```

上述八条为历史失败债务登记范围；两条 MISSING 继续维持原有观察但不计入 ratchet 的处理口径。

## 2. B：Required context drift 与 Protection fingerprint 观察源失真

### 2.1 裁定结论

**MUST 将具有完整权限的 `/branches/main/protection` 响应作为 required contexts 和 protection fingerprint 的权威观察源；回退源不得产生 PASS，只能产生有明确证据支持的 VIOLATION，或因证据不足产生 INCOMPLETE。**

回退源不具有与权威源相同的证明能力，不得与权威源等权参与合规判定。

### 2.2 生效边界

本裁定适用于：

- `scripts/ci/check_required_context_drift.py`；
- `scripts/ci/check_protection_fingerprint.py`；
- `scripts/ci/config/main-required-contexts.json`；
- `scripts/ci/baselines/protection-fingerprint.json`。

权威观察对象为 GitHub `main` 分支保护配置及其 required status checks。

管理员 PAT 实测的权威状态为：

- `/branches/main/protection`：HTTP 200；
- `required_status_checks.contexts`：23 条；
- `strict=true`；
- `enforce_admins=true`；
- 与 `main-required-contexts.json` 的 23 条逐条一致。

普通 Actions `GITHUB_TOKEN` 的 403 不能被解释为保护规则不存在或已经放宽。

### 2.3 观察源优先级与真值表

观察源按以下优先级处理：

1. 权威 `/branches/main/protection` 响应；
2. 回退 `/branches/main` 响应，仅用于辅助观察；
3. 无法取得足够证据时，输出 INCOMPLETE。

判定真值表：

| 观察情况 | 允许输出 | 裁定依据 |
|---|---|---|
| 权威源成功读取，23 条 contexts 与权威配置一致，其他受检保护字段一致 | PASS | 有完整权威证据 |
| 权威源成功读取，存在额外 required context | VIOLATION | 权威观察确认实际偏离 |
| 权威源成功读取，缺少 required context 或保护条件被放宽 | VIOLATION | 权威观察确认实际违规 |
| 仅回退源返回 8 条 contexts | INCOMPLETE | 8 条不是完整权威集合 |
| 回退源发现明确的额外 context | VIOLATION | 额外项本身是可观察的异常事实，但不得据此推断完整配置 |
| 回退源未发现差异 | INCOMPLETE | 未发现差异不等于证明配置完整 |
| `/branches/main` 返回 `protection: null`，且 `/protection` 不可读 | INCOMPLETE | null 不是权威的关闭保护证明 |
| `/rulesets` 不可读，相关保护字段缺少权威证据 | INCOMPLETE | 不得将不可观察解释为不存在 |

**回退源不得产生 PASS。**

回退源产生的 VIOLATION 合法，但仅限于它实际观察到的、能够独立成立的违规事实。它不得把局部观察推演为完整配置结论，也不得仅因缺少字段或权限不足而认定保护规则已关闭。

### 2.4 `/protection` 不可读时的降级动作

当 Actions 身份因 401、403、404 或其他授权问题不能读取权威保护配置时：

1. CI 检查器必须记录权威源读取失败及实际 HTTP 状态。
2. 可以继续读取 `/branches/main`，但必须明确标记 `branch-summary-fallback`，不得将其结果升级为权威证据。
3. 检查结果必须为 INCOMPLETE，除非回退源观察到独立成立的明确违规，此时允许输出 VIOLATION。
4. 仓库治理维护者必须使用具有读取分支保护配置权限的管理员身份执行独立核验。
5. 核验必须覆盖 required contexts 完整集合、`strict`、`enforce_admins` 及 protection fingerprint 所要求的其他字段，并与权威配置逐项比较。
6. 核验结果必须保留实际 API 响应状态、字段值和差异证据。权限恢复并完成权威读取后，方可恢复正常 PASS 判定。

不得要求普通 GITHUB_TOKEN 通过反复重试来代替管理员权限核验，也不得把人工确认记录伪装成 CI 已完成的实时权威读取。

### 2.5 Protection fingerprint 特别裁定

`summary_fingerprint.enabled: true` 是既有基线记录，必须保持其原有规范含义。

`/branches/main` 返回 `protection: null`，不构成 `enabled=false` 的证据。`/rulesets` 返回 403，也不构成规则集不存在的证据。

因此：

- 不得将 `enabled: true` 改为 `false` 消除 `LOOSENED`。
- 不得将不可验证字段填入猜测值。
- 不得将 INCOMPLETE 转换为 PASS。
- 不得通过降低 fingerprint 字段覆盖率掩盖权限缺口。

### 2.6 禁令

- 不得将 branch-summary-fallback 与 protection 权威源等权。
- 不得以回退源的局部 contexts 集合替代 23 条权威集合。
- 不得将 `protection: null` 解释为 `enabled=false`。
- 不得因 403、404 或字段缺失自动认定保护已经关闭。
- 不得删除无法验证的 fingerprint 字段以消除 INCOMPLETE。
- 不得通过修改权威 contexts 配置来迎合不完整观察结果。

### 2.7 证据引用

代码位置：

- `scripts/ci/check_required_context_drift.py:68,175-223,810-815,888-889`
- `scripts/ci/check_required_context_drift.py:465,704`
- `scripts/ci/check_protection_fingerprint.py:49,134-155,614-650,858-862`
- `scripts/ci/config/main-required-contexts.json`
- `scripts/ci/baselines/protection-fingerprint.json`

原始代码注释：

`# MISSING remains observable but is deliberately outside the ratchet.`

原始观察事实：

`FALLBACK_HTTP_STATUSES = {401, 403, 404}`

`FALLBACK_HTTP_STATUSES = {401, 403, 404, 429}`

`summary_fingerprint.enabled: true`

`fingerprint.contexts` 长度 23、`summary_fingerprint.contexts` 长度 22、`schema_version: 4`。

原始 API 实测：

```text
/branches/main/protection = 200
required_status_checks.contexts = 23
strict=true
enforce_admins=true
与 scripts/ci/config/main-required-contexts.json 的 23 条逐条一致。

GET /branches/main 返回 protection: null（两次独立探测一致）。
/rulesets 读取 403 未取到。
```

以上证据共同确定：当前问题是观察权限与观察源权威性失真，不是已证实的保护规则放宽。

## 3. C：Base branch health 自引用与未完成运行判定

### 3.1 裁定结论

**MUST 从 base branch health 的判定集合中排除当前检查自身的 run，并且 MUST NOT 将尚未 completed 的 check run 直接判定为 required 违规。**

非 completed 运行应进入轮询等待；在规定等待期限内仍无最终结论时，输出 INCOMPLETE，不得输出基于未完成状态的 exit 1。

### 3.2 生效边界

本裁定适用于：

- `scripts/ci/check_base_branch_health.py`；
- `scripts/ci/config/base-health-allowlist.yaml`；
- 依赖该检查结果的 PR required check 判定。

既有 allowlist 内容及其有效期保持不变：

`Work Item manifest schema (read-only baseline)`

`expires_on: 2026-12-08`

已就绪修复所采用的 allowlist 与 `origin/main` 逐字相同，0 行差异。

### 3.3 缺陷修复而非策略变更的依据

Required 语义的判定对象，是 base SHA 上**已完成的 check run 的最终结论**。

自身 run 与未完成 run 从来不属于该 required 语义的判定域：

1. 当前检查自身仍处于 `in_progress` 时，它尚无最终结论，不能作为 base branch 已不健康的证据。
2. 未完成的其他 check run 同样没有最终 conclusion，不能提前推断其最终结果为失败。
3. 已完成的 check run 才能依据其最终 conclusion 与既有 `HEALTHY_CONCLUSIONS` 规则判断健康度。

因此，排除自身 run 和忽略未完成状态的直接违规判定，只是恢复既有语义的正确执行范围，不是减少 required checks，不是放宽健康结论集合，也不是新增失败豁免。

修复必须保持对所有已完成且结论不健康的非自身 run 的检查能力。等待超时只能输出 INCOMPLETE，不能伪装成健康，也不能伪装成已完成的违规结论。

### 3.4 禁令

- 不得将当前 workflow 的 `in_progress` run 判为 base 不健康。
- 不得把其他未完成 run 的状态直接转换成违规标签。
- 不得忽略已完成的失败结论。
- 不得扩大 allowlist。
- 不得删除或延长现有 allowlist 项的有效期以消除真实失败。
- 不得改变 `HEALTHY_CONCLUSIONS` 的既有策略含义。
- 不得将等待超时解释为 PASS。

### 3.5 证据引用

代码位置：

- `scripts/ci/check_base_branch_health.py:251-255`
- `scripts/ci/check_base_branch_health.py:258-264`
- `scripts/ci/check_base_branch_health.py:267-296`
- `scripts/ci/config/base-health-allowlist.yaml`

原始判定逻辑：

`_run_is_healthy()` 要求 `status == "completed"` 且 `conclusion in HEALTHY_CONCLUSIONS`。

`_run_unhealthy_label()` 在 `status != "completed"` 时直接把 status 当违规标签。

`_evaluate()` 先执行：

`unhealthy_runs = [run for run in check_runs if not _run_is_healthy(run)]`

随后打印 `UNHEALTHY_BASE`，没有任何 run-id 自身排除。

修复验收依据：

- 按 run id 排除自身。
- 非 completed 不产生 exit 1。
- 轮询到结论。
- 超时输出 INCOMPLETE。
- allowlist 与 `origin/main` 逐字相同，0 行差异。

## 4. 本次裁定解锁的检查

下表确定本裁定覆盖的 required check 及其解锁条件。解锁是指消除由本裁定所确认的结构性死锁，不代表允许真实失败通过。

| 裁定 | Required check 名称 | 解锁条件 |
|---|---|---|
| A | Audit red required merges | 独立债务台账准确登记八条既存失败；新失败仍严格进入 ratchet |
| B | Required context drift | 回退源不再产生 PASS；权限不足按 INCOMPLETE 处理，权威核验后恢复正常判定 |
| B | Protection fingerprint | 保留 `enabled: true` 的权威基线语义；不可观察字段按 INCOMPLETE 处理 |
| C | Base branch health | 排除自身 run；仅对已完成的非自身 run 最终结论判定健康度 |
| A（间接） | Session Evidence / Claim authority drift / GOV-DOC-001 structural checks / Repository hygiene (hard gate) | 不由本裁定直接解锁；仅在 A 的历史债务台账落地后停止作为永久新增失败被反复计入，各检查自身的真实失败仍 MUST 继续红 |

本裁定**不**声称这四项残余检查已经变绿；它们各自是否红，取决于其自身在 base SHA 上的实测结论。


## 5. 最终裁定效力

A、B、C 三项分别处理历史失败债务、权威观察源和 required 语义判定域，彼此独立，不得相互替代。

本裁定不批准任何真实失败豁免，不批准降低 required check 强度，不批准通过修改 baseline 掩盖现有违规。

任何后续实现必须同时满足：

1. 历史债务具有独立记录和精确事件边界。
2. 权威观察失败不被转换为合规证明。
3. 所有已完成的真实失败仍然能够触发违规结果。
4. 未完成状态不冒充最终结论。
5. 每项状态变化均保留可复算、可追溯的证据。

本裁定自 2026-12-01 生效。后续与本文件冲突的实现说明、检查器文案或局部配置，不得自行覆盖本裁定；规范变更必须由 Project Owner 另行正式批准。
