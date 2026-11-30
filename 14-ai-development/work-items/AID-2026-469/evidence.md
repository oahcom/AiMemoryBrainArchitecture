---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-469/manifest.yaml"
        - "#1851"
        - "#1856"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "本文件记录本工作项提供的仓库设计事实、最终实现、六轮投递记录和本地测试结果；尚未完成 GitHub Actions CI、精确 Head 检查、独立评审或 Owner 接受。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "本文件记录 AID-2026-469 merge_group payload dependency 检查的根因、检测规则、回退豁免语义、设计偏差和最终验证证据。"
    canonical_scope_id: "ai-development/aid-2026-469-implementation-verification-evidence"
    canonical_scope_keywords:
      - "AID-2026-469"
      - "merge-group-payload"
      - "dependency"
      - "verification"
      - "allowlist"
      - "merge_group-fallback"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Evidence — AID-2026-469

## 问题与根因

GitHub Actions 的 `merge_group` 事件用于 merge queue 对候选合并结果执行检查。该事件的 payload 不包含 `pull_request` 对象。因而，workflow 即使同时声明普通 PR 事件和 `merge_group`，也不能假设两类事件具有相同的 payload 结构。

若 job 或 step 在 merge-group 执行路径中读取 `github.event.pull_request`，就可能访问不存在的对象；若表达式进一步依赖 PR number、title、body，或将这些字段写入环境变量供后续命令使用，同样会在 merge-group 场景中产生不兼容行为。`github.head_ref`、`github.base_ref` 等 PR 事件上下文也不能被无条件视为 merge-group 可用数据。

根因是仓库缺少一个将平台 required status contexts 与 workflow provider 关联起来、并针对 merge-group 执行路径检测 PR-only payload 依赖的自动化检查。仅检查 workflow 是否声明 `merge_group` 事件是不够的：还必须检查实际 job/step 内容是否读取了该事件不会提供的数据。

## 检测范围与规则

检查器使用平台 branch protection required status contexts 作为需要审计的 context 集合，并扫描配置的 workflow 目录。检测器关注以下依赖类别：

- `github.event.pull_request`：直接依赖 PR 对象。
- `github.event.number`：依赖 PR 事件中的 number 字段。
- `github.head_ref`：依赖 PR head ref 上下文。
- `github.base_ref`：依赖 PR base ref 上下文。
- 直接读取 PR 的命令或路径模式，例如 `gh pr view`、`pulls/<number>` 和 `/pulls`。
- 将相关字段写入环境变量的赋值表达式。

环境变量赋值有明确的优先级规则：当一行匹配已识别的环境变量赋值时，先按环境变量规则分类并返回，不再把同一行中的表达式重复报告为另一种 token。`PR_BODY`、`PR_NUMBER`、`PR_TITLE` 属于始终不安全的环境变量依赖；`HEAD_SHA`、`BASE_SHA` 则在赋值表达式依赖 PR-specific 字段时判为不安全。该规则避免同一赋值行产生重复或语义不一致的诊断。

### 同一表达式的 merge_group 回退规则

最终实现识别两种安全回退形式：

1. `github.event.pull_request.*` 后在同一表达式内通过 `||` 回退到 `github.event.merge_group.*`。
2. 三元表达式 `condition ? github.event.pull_request.* : github.event.merge_group.*`，其中 PR-only 分支由 merge_group 分支保护。

在这两种形式中，受同一表达式回退保护的 PR-only 引用视为 SAFE，不输出 `PAYLOAD_DEPENDENCY`。例如：

```text
github.event.pull_request.head.sha || github.event.merge_group.head_sha
```

以及：

```text
condition ? github.event.pull_request.head.sha : github.event.merge_group.head_sha
```

该豁免是 token 级、表达式级的，不是整行豁免。只有实际被识别的回退保护覆盖的 PR-only token 才豁免。同一行并列出现的另一个无回退保护的 PR-only 引用仍然是 VIOLATION，不能因为该行其他位置存在 `||` 或三元回退而整体忽略。

该规则同样适用于 `HEAD_SHA`、`BASE_SHA` 等识别的环境变量赋值：赋值表达式中的 PR-only token 若受到同一表达式内 `||` 或三元 `merge_group` 回退保护，则该 token 不产生依赖告警。环境变量赋值优先级仍然有效，同一赋值不会再被重复报告为普通表达式 token。`PR_BODY`、`PR_NUMBER`、`PR_TITLE` 的既有 always-unsafe 分类不因无关的同一行表达式而被整体豁免。

该规则来自实际误报陷阱。以下两个 workflow 的表达式在 `merge_group` 下均有安全回退，因此不应产生 finding：

- `required-context-drift.yml`：

  ```text
  group: ... github.event.pull_request.head.sha || github.event.merge_group.head_sha
  ```

- `claim-authority-drift.yml`：

  ```text
  group: claim-authority-drift-${{ github.event.pull_request.head.sha || github.event.merge_group.head_sha || github.sha }}
  ```

对这两个 workflow 的实测扫描均无 finding，证明回退规则生效。对于没有受到回退保护的 PR-only 引用，检查器仍按原规则报告 `PAYLOAD_DEPENDENCY`。

检查器输出包含 required context、workflow 文件和行号的诊断：

`PAYLOAD_DEPENDENCY <context> (<file>:<line>) <token>`

因此维护者可以定位具体 provider、文件位置和依赖类别，而不必只根据 workflow 文件名推测问题。

## 豁免机制

检查器支持两种有边界的豁免：

1. **同一行豁免**：在触发依赖的行附加 `# merge-group: not-supported (<reason>)`，只抑制该行的检测结果。
2. **同一 job 豁免**：在对应 job 的范围内放置相同格式的注释，抑制该 job 范围内符合规则的检测结果。

`<reason>` 必须是非空说明。豁免注释不是通用忽略开关；它必须明确记录 merge-group 不支持的原因，并保持作用范围局部化。不得用无理由注释静默隐藏检测结果。

同一表达式的 `||` 和三元 `merge_group` 回退不是注释豁免，也不依赖 allowlist；它们是检查器识别的安全表达式结构。其豁免范围仅限受到该回退保护的 PR-only token。

## Allowlist 语义

默认 allowlist 路径为：

`scripts/ci/baselines/merge-group-payload-allowlist.txt`

该文件内容使用 YAML 格式。`--allowlist` CLI 参数允许调用者指定其他路径。每个条目必须包含以下五个非空字段：

- `job`
- `token`
- `reason`
- `work_item_id`
- `expires_on`

`expires_on` 是 UTC 日历日期。到期日当天仍然有效；只有当前 UTC 日期晚于 `expires_on` 时，该条目才视为过期。过期条目输出 `ALLOWLIST_EXPIRED ...` 并构成 VIOLATION。

未被当前检测结果命中的、仍未过期的条目属于陈旧条目。陈旧条目输出 `ALLOWLIST_STALE ...` 并构成 VIOLATION。这样可以避免某个依赖已经移除后，历史豁免继续留在配置中，导致 allowlist 无法反映当前实际状态。

本次交付的 allowlist 初始内容为空列表：

```yaml
entries: []
```

没有为任何检测结果预先建立豁免。

## 设计偏差：allowlist 路径调整

最初规格指定的路径为：

`scripts/ci/config/merge-group-payload-allowlist.yaml`

本地运行仓库卫生检查时，该新文件路径被 `check_repository_hygiene.py` 的 new-file admission 规则拒绝，实际错误为：

```text
::error::new-file admission violation: no allowlist rule for ...
```

本工作项明确禁止修改任何已有检查器。为遵守该边界，没有修改 `check_repository_hygiene.py`，而是将默认路径调整为：

`scripts/ci/baselines/merge-group-payload-allowlist.txt`

该路径符合现有 admission 规则允许的 `scripts/ci/baselines/<name>.txt` 新文件形式。文件内容仍然是 YAML，并未改变 allowlist 的数据模型或校验语义。需要使用其他路径时，可通过 `--allowlist` 覆盖默认值。

这是为满足仓库现有文件准入规则而作出的路径设计偏差，不是对 allowlist 格式或检查行为的改变。

## 结果状态与退出码

检查器区分三种结果：

- `PASS`：输入有效，检查完成，未发现未豁免的 payload dependency，也没有过期或陈旧 allowlist 条目；退出码 `0`。
- `VIOLATION`：输入有效，但发现未豁免依赖、过期 allowlist 条目或陈旧 allowlist 条目；退出码 `1`。
- `INCOMPLETE`：无法可靠取得或解析检查所需数据；退出码 `2`。

汇总行格式为：

```text
MERGE GROUP PAYLOAD DEPENDENCIES: PASS <n> context(s)
MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION <n> violation(s) across <m> context(s)
MERGE GROUP PAYLOAD DEPENDENCIES: INCOMPLETE <reason>
```

`INCOMPLETE` 不能被解释为 PASS。live protection 数据获取复用 `check_merge_group_coverage.fetch_with_retry`。HTTP 403 且响应 body 含 `rate limit` 时，按 5 秒、15 秒、45 秒退避重试；耗尽后返回 `INCOMPLETE`、exit 2。HTTP 401 和 HTTP 404 立即返回 `INCOMPLETE`、exit 2。

## 平台 required contexts 与范围边界

平台 branch protection 实测 required status contexts 现为 22 条，在此前实测的 19 条基础上新增 3 条：

1. GOV-DOC-001 structural checks
2. Branch freshness vs base
3. audit
4. GOV-DOC-002 metadata checks
5. BMCP protocol index (hard gate)
6. BMCP conformance suite (hard gate)
7. Schema non-empty audit (hard gate)
8. Bilingual docs coverage (ratchet)
9. Rust clippy (hard gate)
10. Repository hygiene (hard gate)
11. Rust format (hard gate)
12. Rust doctests (hard gate)
13. Session Evidence
14. Session Evidence self-test (base)
15. Session Evidence self-test (head)
16. rust-workspace-test
17. Session identity ratchet
18. Work-item claim uniqueness
19. Session identity preflight
20. Required context drift
21. Merge group coverage
22. Claim authority drift

使用这 22 条名单对仓库真实 workflow 执行离线扫描，得到：

```text
MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 22 violation(s) across 21 context(s)
```

这是检查器按设计产出的真实发现，不是本工作项要修复的缺陷。该结果表示当前 22 条 required contexts 中有 21 个 context 存在总计 22 条未豁免依赖发现。不得将此结果改写为 PASS，也不得将其归因于 `required-context-drift.yml` 或 `claim-authority-drift.yml` 的安全回退表达式。

实测中，`required-context-drift.yml` 与 `claim-authority-drift.yml` 均无 finding，说明上述 `||` 回退规则正确生效。`Merge group payload dependencies` 是新 workflow 的 job 可见名，不是平台 required context。

本工作项不新增 required context，不修改 branch protection，不启用 merge queue，也不修改任何既有 workflow 或既有检查器。`PR-GOVERNANCE-001.md` 的声明块不作为平台 required contexts 的权威数据源。

## 工作项标识与 claim 演变

本工作最初按 `AID-2026-467` 起草，但该 ID 已被其他会话占用，claim 结果为 `REFUSED`。随后顺延至 `AID-2026-468`。AID-2026-468 的 claim 以空 `pull_request` 值创建，无法绑定到实际 PR；该 claim ref 受 create-only 规则保护，不能删除或改写。

因此再次顺延，最终采用 `AID-2026-469`。最终 AID-2026-469 claim 已绑定 PR #1856。工作项索引只保留 AID-2026-469 的最终记录，不保留 AID-2026-467 或 AID-2026-468 的重复行。

## 六轮投递记录

以下为六轮投递回执，逐字记录：

```text
SEND p1.md -> 200 respLen=30067519 in 150s
SEND p2.md -> 200 respLen=33310403 in 128s
SEND p3.md -> 200 respLen=135960280 in 818s
SEND p4.md -> 200 respLen=4302106 in 44s
SEND p5.md -> 200 respLen=91134140 in 139s
SEND p6.md -> 200 respLen=9581273 in 59s
```

各轮内容：

| 轮次 | 投递内容 |
|---|---|
| p1 | 检查器与测试初稿 |
| p2 | 首轮本地测试 3 个用例失败后的修正轮 |
| p3 | workflow、allowlist、工作项记录、Issue、PR 正文 |
| p4 | documentation relationship 枚举修正 |
| p5 | `||` / 三元 merge_group 回退规则及 6 个新用例 |
| p6 | 三元回退用例的非法 YAML fixture 修正 |

p6 修正的是测试 fixture：三元表达式包含 `: `，直接放入 YAML plain scalar 会导致 YAML 解析失败。fixture 改用 YAML block scalar 表达同一条命令和表达式，保持测试意图与断言不变。

## 最终实现与验证记录

最终实现文件：

- `scripts/ci/check_merge_group_payload_dependencies.py` — 934 行。
- `scripts/ci/test_check_merge_group_payload_dependencies.py` — 918 行。

本地验证环境为 Windows、Python 3.12。最终测试命令：

```text
python -m unittest discover -s scripts/ci -p 'test_check_merge_group_payload_dependencies.py' -v
```

最终结果：

```text
Ran 32 tests ... OK
```

| 验证 | 命令/输入 | 结果 |
|---|---|---|
| 单元测试 | `python -m unittest discover -s scripts/ci -p 'test_check_merge_group_payload_dependencies.py' -v` | `Ran 32 tests ... OK`；本地 Windows，Python 3.12 |
| 初稿修正 | p1 初稿与 p2 修正轮 | 初始 3 个失败用例已修正 |
| 回退规则 | p5 新增 `||` / 三元 merge_group 回退规则和 6 个新用例 | 已纳入最终实现 |
| 三元 fixture | p6 YAML block scalar 修正 | fixture YAML 解析问题已修正 |
| 最终测试 | 本地完整测试套件 | 32 个用例全部通过 |
| 平台 required contexts | 当前 platform protection 数据 | 22 条 |
| 离线真实 workflow 扫描 | 22 条 contexts | `VIOLATION 22 violation(s) across 21 context(s)`；两个安全回退 workflow 无 finding |
| 新 workflow | `.github/workflows/merge-group-payload-dependencies.yml` | 已编写；尚未由 GitHub Actions 执行 |
| GitHub Actions CI | 精确 Head 平台运行 | `NOT_RUN` |
| 精确 Head 检查 | PR #1856 的精确 Head | 待验证 |
| 独立评审 | reviewer assignment | `NOT_ASSIGNED` |
| Owner 接受 | acceptance authority | `NOT_ASSIGNED` |

本地测试通过只证明该测试命令在提供的 Windows Python 3.12 环境中通过，不代表 GitHub Actions CI 或精确 Head 的平台 required checks 已通过。离线扫描中的 22 条 violation 是检查器对当前 workflow 事实的检测结果，不是本工作项实现测试失败，也不代表 GitHub Actions CI 已运行。

## 未完成项

- GitHub Actions CI：`NOT_RUN`。
- PR #1856 精确 Head 的平台 required checks：待精确 Head 验证。
- 独立评审：`NOT_ASSIGNED`。
- Owner 接受权限：`NOT_ASSIGNED`。
- 最终 Head SHA、merge SHA 和集成状态：待机械回填与平台验证。
