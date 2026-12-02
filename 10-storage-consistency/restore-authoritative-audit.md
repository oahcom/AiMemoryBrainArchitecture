---
document_metadata:
  domain: consistency-recovery
  role: review-report
  steward: "user-authorized operator (delegated by account owner)"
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
        - "docs/zh-CN/10-storage-consistency/storage-physical-consistency-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "只读源码取证（origin/main 61782b0155）。未运行 brain-cli，未构造 Fence 库，未做恢复演练；结论限于给定提交的静态结构与调用者审计。"
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Candidate
    canonical_scope: "restore-authoritative 的 D issuer 信任边界审计"
    canonical_scope_id: "consistency-recovery/restore-authoritative-audit"
    canonical_scope_keywords:
      - authoritative-fence
      - restore-gate
      - issuer-trust-boundary
      - forget-erasure
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---
# restore-authoritative 的 D issuer 信任边界审计

- 版本：0.1.0-draft
- 日期：2026-12-02
- 基线：`oahcom/AiMemoryBrainArchitecture`，`origin/main = 61782b0155`
- 状态：CANDIDATE（候选 / 参考性）
- 归属：user-authorized operator (delegated by account owner)；代理登记，非自然人 Owner 签署
- 方法：只读源码取证 + 全仓库调用者检索；未修改 `crates/`，未运行 `brain-cli`

**摘要（一句话）：** `restore-authoritative` 允许 operator 自行声明 D generation 与 I permission epoch，并由 CLI 把它包装成内存中 `issuer="D"` 的 requirement，而入口没有任何外部权威证明；但现有证据不支持「该入口把任意持久化 projection 盖章为 D」，也不支持「可据此伪造 cursor、绕过实际 forget 擦除或跳过 permission_epoch 门禁」。因此它是一条恢复授权自证缺口，而不是已证实的任意 D 签发漏洞。

**对触发表述的更正：** 「`main.rs:1306` 把本地行重盖章成 `issuer="D"`」不准确。第 1306 行改写的是**内存里 requirement 结构体**的 `issuer` 字段；同一函数不调用 `apply_projection` / `apply_target_projection`，且 `restore_backup_with_gate` 结束时对 Fence 库事务执行 `rollback()`。持久化行的 `issuer` 在本次恢复中不发生变化。

## 1. 范围与证据基线

本文只审计一个对象：`brain restore-authoritative` 这条动词在 D issuer 上的信任边界。不审计 Fence 子系统的整体设计，不审计 `authoritative_canonical_fences` 的另一条写入路径，也不主张任何运行时行为——全部结论来自静态源码。

证据分层：

- **事实**：给定提交中的代码结构、常量、调用者检索结果、`git log` 输出。
- **推论**：由上述结构推出的可达效果（例如「gate 的擦除范围由调用方声明决定」）。
- **未验证**：部署环境的文件权限、是否存在本文范围外的 D 身份体系、历史 projection 的实际分布。第 8 节单列。

`D_AUTHORITY_ISSUER` 定义在 `crates/memory-event-store-sqlite/src/authoritative_fence.rs:58`，值为 `"D"`。本审计的核心问题因此可以收窄成一句：**这个字符串由谁写入、由谁校验、校验能否被本机操作者自行满足。**

## 2. 触发面

CLI 注册在 `crates/brain-cli/src/main.rs:518-523`（第 522 行 `("restore-authoritative", run_restore_authoritative)`），处理函数为 `main.rs:1251-1330`。

五个参数全部必填，缺一即 `usage()` 报错（`main.rs:1257-1292`）：

| 参数 | 作用 | 来源 |
|---|---|---|
| `--fence` | Fence 库路径（含 projection 行） | 调用方 |
| `--backup` | 待恢复的备份文件 | 调用方 |
| `--live` | 被替换的 live 数据库 | 调用方 |
| `--required-d-generation` | 声明式 D generation | 调用方 |
| `--required-i-epoch` | 声明式 I permission epoch | 调用方 |

入口没有执行任何下列校验：外部身份认证、D 侧凭据、签名验证、操作者权限、外部权威恢复证明。`main.rs:1297-1299` 的注释自己写明了设计意图——D generation 与 I epoch 由 operator 声明，Storage 只提供它已经持有的 cursor 与 digest，「never invents them」。

需要与「能跑命令」区分开的两项前置条件：`--fence` 指向的库必须能被打开并读出 projection 行；`--backup` / `--live` 必须可读写（`restore_backup_with_gate` 会在 live 同目录建 stage 文件并 `rename` 覆盖）。参数可控不等于文件可写。

## 3. 写入面

必须把三个对象分开，否则会把「内存标注」误读成「存储盖章」：

| 对象 | CLI 是否写入 | `issuer` 是否由 CLI 写成 `"D"` |
|---|---|---|
| `authoritative_forget_projections` | 否 | 否 |
| `authoritative_target_fences` | 否 | 否 |
| 内存中的 `required_projections` | 是（构造） | 是 |
| 恢复后的 live 数据库 | 是（整文件替换） | 不适用 |

事实依据：

- `main.rs:1300-1312`：`fence.projections()` 读回已存行；namespace 来自存储，`issuer` 被赋成 `D_AUTHORITY_ISSUER.to_owned()`，generation / epoch 用 operator 输入，cursor / digest 用存储值。
- `main.rs:1314-1323`：调用 `restore_backup_with_gate`，不是 `apply_projection` / `apply_target_projection`。
- `authoritative_fence.rs:914`：`tx.rollback()`——恢复流程对 Fence 库本身零提交。
- `authoritative_fence.rs:242-256`、`411-427`：写入 API 的 D 校验只是字符串相等；`298-303` 拒绝覆盖已有非 D 行；`305-380` 与 `411-554` 做单调性校验后 UPDATE / INSERT。

关于 WHERE：

- `projections()`（`authoritative_fence.rs:204-225`）无 `issuer` 过滤，读到什么就是什么。
- 恢复时读 projection（`587-633`）按 `namespace_key=?1` 取单行并校验 issuer。
- 读 target fences（`710-722`）是**全表无 WHERE** 读取。
- 擦除（`751-880`）对 stage 库三张表执行 `DELETE ... WHERE event_row=?1`，命中行由 Rust 侧按 `scope_json.namespace_key` 或 `envelope.source_id` / `payload_ref` 计算，SQL 层没有 issuer 条件。

因此「能否对任意行盖章」的答案是：**CLI 不能**。全仓库检索确认，`apply_projection` 与 `apply_target_projection` 的调用者只有 `#[cfg(test)]` 模块与 `tests/` 集成测试，没有任何生产 CLI 动词写这两张表。真正能把 `"D"` 写进行里的，是库 API 的调用方（或直接改 SQLite 文件的人）——那是文件写权限问题，不是本动词引入的能力。

## 4. 消费链

### 4.1 恢复 gate 的判定顺序

`restore_backup_with_gate`（`authoritative_fence.rs:556-916`）依次执行：gate 非空检查（`565-569`）→ required 形状与 `issuer=="D"` 校验（`571-585`）→ 读实际 projection 并校验 issuer（`587-616`）→ 实际值 ≥ required、同 generation 时 cursor/digest 必须一致（`618-633`）→ target fences 同构校验（`636-700`）→ 以 gate 的 namespace 集合加全部 target fences 计算擦除范围（`702-708`、`710-722`）→ stage 库擦除（`751-880`）→ `integrity_check`（`882-887`）→ 删 live 的 `-wal`/`-shm` 并 `rename`（`900-913`）。

关键性质：gate 的「权威性」只由**同一个 Fence 库里的 `issuer` 字符串**背书。校验点与证明源是同一份本地数据，没有第二方签名或外部凭据参与。

### 4.2 谁消费这些行

| 消费点 | 位置 | 作用 |
|---|---|---|
| CLI authority snapshot | `main.rs:1544-1686` | 读 namespace fence 与 projection；`1589` 拒绝非 D issuer |
| cursor / epoch 汇总 | `main.rs:1596-1600` | 三项取 max，成为 `active_forget_fence_cursor`、`required_commit_cursor`、`required_permission_epoch` |
| Memory 隔离 | `main.rs:1608-1618`、`1646-1676` | 被 fence 的 memory_id 收入 `fenced_memory_ids` |
| 激活门 | `main.rs:1724-1734` | 上述值注入 `ActivationGateContext`，并置 `authority_verified: true` |
| Compiler fence gate | `memory-compiler/src/authoritative_fence.rs:80-140` | observed D/I 低于 projection 时 `Suppressed` |
| 另一条 canonical fence | `memory-storage-sqlite/src/authoritative_fence.rs:126-240` | 写 `authoritative_canonical_fences`；该表**无 issuer 列**，D 身份隐式 |

### 4.3 三个「最坏能达成」逐项裁决

**绕过 forget 擦除？** 现有证据不支持。恢复确实执行擦除，擦除范围来自 gate 的 namespace 集合与全表 target fences。可以指出的是**范围由调用方声明**：若调用方提供的 Fence 库只登记了部分 namespace，未登记的 namespace 不会被清。这属于「gate 输入不完整」，不等于「擦除被绕过」，也不构成对已擦除数据的恢复——但它说明擦除完整性依赖 Fence 库内容本身可信。完整匹配语义（`scope_json` / `source_id` / `payload_ref` 的全部关联形态）未在本文验证。

**伪造 Cursor 单调性？** 不支持。operator 输入的只有 generation 与 epoch，且只进内存；cursor 与 digest 必须来自存储行；Fence 库事务 rollback；实际行还必须满足「不低于 required」且同 generation 时 cursor/digest 一致。可达到的效果是**选择较低门槛让既有 projection 通过**——这与伪造持久化 cursor 是两件事。

**跳过 D 的 permission_epoch 检查？** 不支持。requirement 的 epoch 必须 > 0，实际行 epoch 必须 ≥ requirement，CLI snapshot 与激活门都消费该值，Compiler gate 在 observed epoch 不足时抑制。这里的问题不是「能跳过」，而是「D 这个身份本身来自字符串」。

## 5. 威胁等级判定

先列前置能力，再看每条是否被现有事实证明：

| 前置能力 | 是否成立 |
|---|---|
| 能调用 `restore-authoritative` 并控制五个参数 | 成立（无入口校验） |
| 能读 Fence 库并让目标 namespace 存在 projection 行 | 成立（只需文件读权限） |
| 能读 `--backup`、写 `--live` 同目录 | 成立（恢复本身要求） |
| 能把 `issuer="D"` 持久化写进 projection 表 | **未证明**；生产调用者为空，需库 API 或直接改库 |
| 能让存储层接受非 D issuer | 不成立（`298-303`、`612`、`678` 明确拒绝） |
| 能伪造 D 侧签名 | 无签名机制，问题不适用 |
| 能绕过外部 D 身份校验 | 入口无此校验，但也没有证据表明存在该体系 |

结论：**这不是一条越权漏洞，而是一条恢复授权自证缺口。** 触发它需要「本机可执行 CLI + 对这三个 SQLite 文件的读写权限」；具备这些前提的操作者本来就能直接改库或换文件，因此该路径没有跨越任何权限边界。它的真实价值在审计面：让「D 授权」在恢复链上退化成操作者自述，且日志里看不出差别。

**威胁等级：中（恢复授权风险），不是高危。** 一句话：需要本机任意命令执行与数据库文件读写才有意义，属运维工具的自证缺口，不属可远程利用的漏洞。

## 6. 护栏候选与代价

| 维度 | ① 入口要求外部凭据 | ② 恢复行写 `issuer="restored-local"` | ③ 校验点要求签名 |
|---|---|---|---|
| 目标 | 约束「谁能声明恢复门槛」 | 区分本地声明与 D 权威身份 | 让 `"D"` 不再是可自证的字符串 |
| 改造位置 | `main.rs:1251-1330` | 恢复 gate + 全部 projection 消费点 | 写入点、gate、CLI snapshot、Compiler gate |
| 实施代价 | 中 | 中至高 | 高 |
| 运维代价 | 凭据签发/保管/轮换/撤销 | 两套身份语义与恢复模式 | 密钥体系、签发、验签、轮换 |
| 对现有数据 | 表结构不变，无需迁移；历史备份可能缺凭据而无法恢复 | D 行可保留，但不能自动等同 `restored-local`；消费点必须显式分支 | 表无签名字段，需新增证明存储；历史行无法自动通过验签 |
| 主要失效模式 | 凭据泄露、绑定不足、离线恢复不可用 | 某个消费点把 `restored-local` 当 D，或 gate 因 D-only 校验直接拒绝 | 密钥泄露、签名字段覆盖不足、漏验一个消费点 |

落地约束（必须写清，否则护栏是假的）：

- ② 不能只改 `main.rs:1306` 一个字符串。`apply_projection`（`252`）、`restore_backup_with_gate`（`574`、`612`、`640`、`678`）、CLI snapshot（`1589`）都是裸相等比较；单改一处会让恢复路径直接失败关闭，需同步定义第二类身份的 gate 语义。
- ③ 覆盖范围至少包括 `apply_projection`、`apply_target_projection`、`restore_backup_with_gate`、`read_cli_authority_snapshot`、`AuthoritativeCompilerFenceGate::evaluate_scopes`，签名需绑定 namespace/target、issuer、generation、cursor、epoch、reason_digest。
- 优先级：① 先做（代价最低、直接封住可证实的缺口）；② 作为身份语义治理；③ 作为长期方案。

## 7. 与 #2129 的关系

`#2129` = `9e9aa5312f`，标题 `fix(event-store): close legacy local Fence issuance entry (AID-2026-912)`。改动文件只有：AID-2026-912 三件套、`crates/memory-event-store-sqlite/src/forget_fence.rs`、以及 `forget_fence.rs` / `forget_fence_real_schema.rs` / `legacy_fence_fail_closed.rs` 三个测试。

它**没有**触碰 `authoritative_fence.rs`，也**没有**触碰 `brain-cli/src/main.rs`。`git log -1` 三个文件的结果分别是：`forget_fence.rs` = `9e9aa5312f`；`authoritative_fence.rs` = `1dce654c49`（`fix(storage): make D the sole issuer of authoritative Fence sequences`，正是引入 `D_AUTHORITY_ISSUER` 与 `main.rs:1306` 的提交）；`main.rs` = `7ecd1d5955`。

所以 `#2129` 关闭的是旧 `forget_fence` / `fence_meta` 的本地签发入口，与本条恢复路径是两套表、两套代码。**结论：不被覆盖。** 不能因为旧入口已关闭，就推断 authoritative 恢复路径已有 D 身份验证。

## 8. 未验证项

- 部署环境的文件系统权限：谁能执行 `brain`、谁能写 `--fence` / `--live` 所在目录。
- 是否存在本文范围外的 D 身份体系或运维授权层（若有，① 的代价会显著下降）。
- 历史 projection 行的实际分布与 issuer 取值。
- `scope_json` 与 `envelope` 匹配规则对擦除完整性的覆盖程度。
- `require_candidate_fence_proof` 的真实校验机制及其与恢复路径的关系。
- 本文未运行任何恢复演练；「擦除执行」是静态阅读结论，不是运行观测。

以上均标记 `NOT_VERIFIED`，不得推断为「不存在」或「已经成立」。
