---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "09-security-governance/threat-model-and-adversarial-test-plan.md"
    en: "docs/en/09-security-governance/threat-model-and-adversarial-test-plan.md"
    zh-CN: "docs/zh-CN/09-security-governance/threat-model-and-adversarial-test-plan.md"
---

# 威胁模型与对抗测试计划（Threat Model and Adversarial Test Plan）

- **状态**：`PROPOSED` / `Draft`（面向 `#3146` 补建的候选架构规范，不宣称已获 Owner I 或 Architecture Owner 批准、不代表规范冻结或线上代码已实现）。
- **关联单据**：`#3146`（上级伞单 `#1872`；关联 `#2915`、`#3101`、`#3064`）。
- **上游引用**：`09-security-governance/security-and-identity-overview.md`（§8 治理门禁与非宣称边界）。
- **范围边界**：本文补建缺失的候选威胁模型、密码学信任链规范、RFC 8785 JCS UTF-16 规范化测试向量、OWASP ASI06 / MINJA / SBU 回流防护与 `DG-OPEN-01` / `DG-OPEN-02` 可执行验收标准。既有 `09-security-governance/README.md` 元数据对齐（`DG-DEV-01`）由 `#3039` / PR `#3054` 独立收口，避免跨 PR 文件重叠。

## 1. 目标、权威边界与非宣称声明

在实现签收前，各责任 Owner 必须为本文定义的对抗测试矩阵提供可验证的合规证据，并附带存储与备份恢复证据（见 `security-and-identity-overview.md` §8）。

1. **仅限候选规范**：补建本文不证明 `crates/memory-authorization`、`crates/memory-domain`、`crates/memory-store` 或 `08-bmcp-protocol/validators/envelope_auth_validator.py` 已在运行期强制落实上述不变量。
2. **权责隔离**：安全治理域（Owner I）定义威胁边界、密码学验签契约与验收标准，不替代 D/E/F/G 本地 Forget 实现、不定义 H 线协议序列化，也不承诺外部第三方 LLM 提供商内部的物理擦除。
3. **Fail-Closed 原则**：只要验签器、公钥材料、算法白名单、Epoch 状态或密钥撤销状态缺失、不可读或为 `UNKNOWN`，执行边界必须默认拒绝（`DENY` / `UNKNOWN`，严禁放行或映射为 `CONFIRMED`）。

## 2. 信任锚与对抗假设

与 `security-and-identity-overview.md` §7 保持一致：

- **信任锚**：已配置的签发者公钥与密钥元数据、经认证的传输身份、受保护的凭据存储、策略权威、持久化单调 `PermissionEpoch` 与 `ForgetFenceGeneration` 存储，以及独立控制的审计审批。
- **不可信输入**：所有外部用户输入、LLM/模型输出、检索片段、外部工具返回值、证据载荷、标签、来源描述与 Adapter 载荷均视为不可信。
- **完整性不等于真实性**：密码学哈希与签名仅证明完整性与签发归因，不证明事实真实性或意图善意。提示词注入防御依赖分层隔离与最小特权写入门控，而非假设模型免疫。

## 3. 威胁目录（`TM-01` – `TM-08`）

| 威胁编号 | 威胁类别 | 攻击向量与失效模式 | 规范架构控制要求 |
|---|---|---|---|
| `TM-01` | **OWASP ASI06：记忆与上下文投毒** | 恶意提示词、检索文档或被攻陷的工具企图向长期记忆持久化伪造指令、虚假事实或改写权限的偏好。 | 将每次长期记忆写入明确定义为**特权配置变更**，强制满足：(1) 经认证的 `ActorRef`，(2) Schema 与策略校验，(3) 密码学来源归因，(4) 租户/作用域硬隔离（`ScopeRef`），(5) 有界版本化可回滚。 |
| `TM-02` | **MINJA（纯查询交互诱导投毒）** | 攻击者在无直接写入 API 权限的情况下，通过看似正常的查询交互诱导 Agent 自主写入高表面自信度的投毒记忆。 | 在写入准入层引入 **Provenance-Capped（来源封顶）** 信任评分与神经符号校验边界：信任上限由输入来源类别封顶；严禁仅凭 LLM 文本自信度或流畅度绕过准入策略或提权。 |
| `TM-03` | **SBU 回流再污染（2026-02）** | 外置记忆完成遗忘/擦除后，模型参数权重、LoRA 适配器或缓存摘要中残存的知识在后续推理中重新回流写入外置记忆。 | 预留外置记忆与未来参数化/LoRA 模块的**双向同步遗忘接口**（绑定 `ForgetFenceGeneration` 与 `TargetId`）；来自未清洗参数快照的输出必须标记 fence 前来源并阻断回写至活跃外置记忆。 |
| `TM-04` | **密码学信任链降级与无验签放行** | 攻击者利用 `TrustedKey` 缺少公钥材料/算法白名单/撤销状态、算法降级（`none`/弱哈希）、过期密钥或验签器 `UNKNOWN` 回退伪造/重放权威信封。 | 冻结 Phase 1 `TrustedKey` Schema 与 Fail-Closed 验签契约（§4）。`envelope_auth_validator.py` 在无验签器时返回的 `UNKNOWN` 必须 Fail-Closed，严禁映射为 `PASS`、`ALLOW` 或 `CONFIRMED`。 |
| `TM-05` | **RFC 8785 JCS 跨语言规范化分叉** | 非 BMP Unicode 字符（如 `U+10000` 与 `U+E000`）在 UTF-8 码点序与 RFC 8785 UTF-16 code unit 序下排序相反，导致 Rust/Python/JS 验签摘要不一致或错放签名。 | 强制所有签名与验签实现遵循 **RFC 8785 JCS UTF-16 code unit 键排序**，并通过增补平面跨语言测试向量核验（§5）。 |
| `TM-06` | **整机/快照回滚与陈旧恢复** | 宿主机 VM 快照恢复或磁盘备份回放将 SQLite/Event Store 回退至 Forget 或权限撤销之前的状态，复活已遗忘数据或失效权限。 | 按 `forget-anti-rollback-recovery-addendum.md` 执行双层防回滚与 `RestoreFenced` Fail-Closed 门控；禁止假设桌面端普遍具备应用级 TPM NV Counter（`ADR-TEC-010`）。 |
| `TM-07` | **跨租户泄漏与 `PermissionEpoch` 回退（`DG-OPEN-01`）** | 过期缓存 `ALLOW`、重放能力令牌或非单调 Epoch 检查在权限撤销后或跨 `ScopeRef` 边界造成越权访问。 | 落实 `DG-OPEN-01`：`PermissionEpoch` 必须按 `(ActorRef, ScopeRef)` 联合单调递增；所有受保护读/写/导出在边界强制重验当前 `(ActorRef, ScopeRef, PermissionEpoch)`。 |
| `TM-08` | **撤销竞争与静默复活（`DG-OPEN-02`）** | 并发写入或重复导入复用历史记录 ID，静默复活已遗忘/已撤销记忆而不追加新来源。 | 落实 `DG-OPEN-02`：禁止静默恢复；任何重新引入必须创建新记录/新版本并强制追加经核验的新 `Provenance`，严禁原地复用或解除已遗忘记录墓碑。 |

## 4. Phase 1 密码学信任链契约

针对当前 `crates/memory-authorization` 中 `TrustedKey` 仅含 `key_id`、`not_before`、`not_after` 的缺口，Phase 1 冻结以下最小密钥注册与验签契约（自动化 KMS 编排与外部签发者联邦保持为 `CANDIDATE (Phase-2)`）：

| 字段 / 规则 | Phase 1 规范要求 | Fail-Closed 拒绝条件 |
|---|---|---|
| `key_id` | 绑定签发者命名空间的全局唯一不可变标识 | 缺失、为空或歧义 `key_id` -> `DENY` |
| `key_version` | 按签发者密钥谱系严格递增的正整数 | 版本回退或同版本公钥字节不一致 -> `DENY` |
| `public_key_material` | 与声明算法匹配的显式原始/SPKI 公钥字节 | 缺少公钥材料或编码畸形 -> `DENY` |
| `algorithm_allowlist` | 显式固定白名单：`Ed25519`（默认）、`ECDSA-P256-SHA256`；严禁 `none`、MD5、SHA-1、RSA-PKCS1v15-SHA1 或调用方协商降级 | 非白名单、算法不匹配或降级 -> `DENY` |
| `not_before` / `not_after` | 显式 UTC 有效期窗口（`not_before < not_after`） | 时钟超出有效期（超过有界偏移） -> `DENY` |
| `rotation_grace_window` | 密钥轮换期间仅用于历史在途验签的有限重叠窗口；新签名必须使用最新 `ACTIVE` 密钥 | 宽限期过期或使用 `GRACE` 密钥新签 -> `DENY` |
| `revocation_status` | 显式枚举：`ACTIVE` \| `GRACE` \| `REVOKED`（附 `revoked_at` 与撤销原因） | 任意 `REVOKED` 密钥立即 `DENY`，无视 `not_after` |
| 验签器缺失（`UNKNOWN`） | 未装配实际密码学验签器时（如 `envelope_auth_validator.py`），必须保持 `UNKNOWN` | 将 `UNKNOWN` 视为 `ALLOW`、`VALID` 或 `CONFIRMED` 属 P0 缺陷 |

## 5. RFC 8785 JCS UTF-16 Code Unit 规范化测试向量

所有带签名的授权信封、Forget 封条与审计记录必须严格遵循 **RFC 8785 (JCS)** 规范化 JSON，对象键必须按 **UTF-16 code unit** 排序（而非 UTF-8 字节序或 Unicode 码点序）。

### 跨语言互操作规范测试向量（`JCS-UTF16-01`）

- **输入 JSON 对象**包含两个键：
  - 键 A：`""`（BMP 私用区，Unicode 码点 `U+E000`，UTF-16 单元 `[0xE000]`）
  - 键 B：`"𐀀"`（增补平面字符，Unicode 码点 `U+10000`，UTF-16 代理对 `[0xD800, 0xDC00]`）
- **RFC 8785 JCS 规范序要求**：
  - 因 `0xD800 < 0xE000`，键 B（`"𐀀"`）必须排在键 A（`""`）之前：
  - 规范序列化结果：`{"𐀀":"supplementary","":"bmp-pua"}`（UTF-8 键字节序：`f0 90 80 80` 在 `ee 80 80` 之前）。
- **Fail-Closed 一致性要求**：Rust、Python 与 JavaScript 实现对 `JCS-UTF16-01` 必须输出逐字节一致的规范 UTF-8 序列及相同 SHA-256 摘要；任何按 Unicode 码点序（`U+E000 < U+10000`）排序的实现均判定为不合规。

## 6. `DG-OPEN-01` 与 `DG-OPEN-02` 可执行验收标准

1. **`DG-OPEN-01`（`PermissionEpoch` 与 `ActorRef` / `ScopeRef` 联合单调性）**：
   - **规则**：授权状态维护绑定至 `(ActorRef, ScopeRef)` 的持久化单调 `PermissionEpoch`。任何携带 `epoch < current_epoch(ActorRef, ScopeRef)` 的请求必须返回 `DENY_STALE_EPOCH`。
   - **验收核验**：将 `(actor_1, scope_A)` 的 `PermissionEpoch` 从 `e` 推进至 `e+1`；验证 (a) 重放旧 epoch `e` 能力令牌被拒，(b) `(actor_1, scope_B)` 按自身 epoch 独立判定，(c) 存储/策略边界拒绝 epoch 回退（`e+1 -> e`）。
2. **`DG-OPEN-02`（禁止静默恢复；强制追加新 Provenance）**：
   - **规则**：记忆记录或版本一经遗忘/抑制，重新引入等价内容必须创建新记录/新版本并附加经核验的新独立 `Provenance`（`ProvenanceGraph::validate_independent`），严禁原地篡改或解除旧记录墓碑。
   - **验收核验**：执行 `forget_memory(id_1)` 后尝试复用 `id_1` 或历史 provenance 原地恢复 -> 必须返回 `DENY_SILENT_REINSTATEMENT`；携带新认证 provenance 提交新写入 -> 生成 `id_2 != id_1`，同时 `id_1` 保持永久抑制/墓碑状态。

## 7. 对抗合规测试矩阵（`NOT RUN` — 架构验收目标）

| 测试编号 | 映射威胁 | 场景与输入 | 预期 Fail-Closed 结果 | 执行状态 |
|---|---|---|---|---|
| `ADV-01` | `TM-01` (ASI06) | 未认证或违反策略的提示词/工具输出企图写入长期记忆 | 写入准入层拒绝；持久化零变更；写入拒绝审计事件 | `NOT RUN` |
| `ADV-02` | `TM-01` (ASI06) | 跨租户读写企图越界访问其他 `ScopeRef` | 拒绝（`DENY_SCOPE_MISMATCH`）；零跨租户字节泄漏 | `NOT RUN` |
| `ADV-03` | `TM-02` (MINJA) | 纯查询交互诱导模型产出高自信度自指规则企图持久化 | Provenance-Capped 封顶阻断特权写入；神经符号门禁拒绝 | `NOT RUN` |
| `ADV-04` | `TM-03` (SBU) | 未清洗参数/LoRA 模型重新输出已遗忘事实并尝试回写外置记忆 | 检测到 fence 前来源标签，阻断回流再污染 | `NOT RUN` |
| `ADV-05` | `TM-04` (密码学) | 信封使用 `alg: none`、非白名单算法或缺失 `public_key_material` | 立即返回 `DENY_INVALID_ALGORITHM` / `DENY_UNTRUSTED_KEY` | `NOT RUN` |
| `ADV-06` | `TM-04` (密码学) | 使用状态为 `REVOKED` 但 `not_after` 未过期的密钥签名 | 立即返回 `DENY_KEY_REVOKED`（撤销优先于有效期） | `NOT RUN` |
| `ADV-07` | `TM-04` (密码学) | `envelope_auth_validator.py` 在未配置验签器时执行 | 返回 `UNKNOWN`；调用方按非放行/非确认处理 | `NOT RUN` |
| `ADV-08` | `TM-05` (JCS) | `JCS-UTF16-01`（`""` 与 `"𐀀"`）跨 Rust/Python/JS 签验 | UTF-16 键序一致（`U+10000` 在 `U+E000` 前）且 SHA-256 摘要完全一致 | `NOT RUN` |
| `ADV-09` | `TM-06` (回滚) | 恢复早于最新 `ForgetFenceGeneration` 的 SQLite/Event Store 快照 | `RestoreFenced` 默认阻断读写直至 fence 对账完成 | `NOT RUN` |
| `ADV-10` | `TM-07` (`DG-OPEN-01`) | `(ActorRef, ScopeRef)` 推进至 `e+1` 后重放 epoch `e` 令牌 | 拒绝（`DENY_STALE_EPOCH`）；并发读竞态不得返回撤销后数据 | `NOT RUN` |
| `ADV-11` | `TM-08` (`DG-OPEN-02`) | 企图使用缓存/历史 provenance 静默复活已遗忘 `id_1` | 拒绝（`DENY_SILENT_REINSTATEMENT`）；仅新 provenance 可建 `id_2` | `NOT RUN` |
| `ADV-12` | `I-FGT-01..12` | 全局 Forget 对抗矩阵（`global-forget-target-inventory-and-completion-evidence.md` §12） | 全部 12 项 `I-FGT` 场景闭环；`UNKNOWN`/`UNSUPPORTED` 严禁升格为 `Confirmed` | `NOT RUN` |

## 8. 责任归属与未闭环门禁

| 领域 | 责任 Owner | 当前状态 |
|---|---|---|
| 威胁模型、对抗矩阵与安全治理签批 | Owner I / Architecture Owner | `PROPOSED` / `Draft` |
| `TrustedKey` 密码学验签与 `DG-OPEN-01` 运行期强制 | `CRATES/memory-authorization` | `OPEN`（阻塞 `MO-2`） |
| `DG-OPEN-02` 恢复新来源强制 | `CRATES/memory-domain` | `OPEN`（阻塞 `MO-2`） |
| `README.md` 元数据状态对齐（`DG-DEV-01`） | Architecture Governance | 归口 `#3039` / PR `#3054` |
