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
    zh-CN: null
---

# 威胁模型与对抗测试计划（Threat Model and Adversarial Test Plan）

- **范围与非声明**：针对 `#3146` 的候选架构规范（`PROPOSED` / `Draft`；父伞议题 `#1872`，交叉引用 `#2915`、`#3101`、`#3064`；由 `security-and-identity-overview.md` §8 引用）。定义威胁控制、Phase 1 `TrustedKey` 契约、RFC 8785 JCS UTF-16 测试向量及 `DG-OPEN-01`/`DG-OPEN-02` 对抗验收目标；**不**证明已获 Owner 批准、规范化定稿，也不代表 `crates/memory-authorization`、`crates/memory-domain`、`crates/memory-store` 或 `envelope_auth_validator.py` 已实现这些不变量。`09-security-governance/README.md` 元数据对账（`DG-DEV-01`）独立跟踪于 `#3039` / PR `#3054`。

## 1. 权限边界、信任锚与 Fail-Closed 规则

- **权限分离**：Owner I 定义威胁边界、密码学验签要求与验收标准；不实现 D/E/F/G 本地 Forget 机制，不定义 H 线协议序列化，也不能保证外部第三方 LLM 提供方内部物理擦除。
- **信任锚与不可信输入**：信任锚为已配置的签发方公钥/元数据、已认证传输身份、受保护凭据存储、策略权威、持久化单调 `PermissionEpoch` 与 `ForgetFenceGeneration` 存储及独立审计审批。所有用户输入、LLM 输出、检索片段、工具返回、标签、溯源文本与适配器载荷均不可信；哈希与签名仅证明完整性与签发方归属，不证明事实真伪或意图善意。
- **Fail-Closed 规则**：当验签器、公钥、算法白名单、Epoch 状态或吊销状态缺失、不可读或为 `UNKNOWN` 时，执行边界必须（MUST）fail-closed（`DENY` / `UNKNOWN`，严禁 `ALLOW` 或 `CONFIRMED`）。

## 2. 威胁目录与规范架构控制（`TM-01` – `TM-08`）

| 威胁 ID | 威胁类别与失效模式 | 规范架构控制 |
|---|---|---|
| `TM-01` | **OWASP ASI06（记忆/上下文投毒）**：恶意提示、检索文档或工具试图将伪造指令/事实/偏好写入长期记忆 | 将每次长期记忆写入视为特权配置变更：强认证 `ActorRef`、模式与策略校验、密码学溯源归属、`ScopeRef` 硬隔离与有界版本回滚（规范 5 阶段准入流水线见 [`jcs-utf16-signing-parity-and-privileged-write-admission-contract.md`](./jcs-utf16-signing-parity-and-privileged-write-admission-contract.md) §3.2） |
| `TM-02` | **MINJA（仅查询交互投毒）**：攻击者通过无写 API 的良性查询诱导代理自写高置信度投毒记忆 | 在写入边界强制执行 **Provenance-Capped** 信任上限与神经-符号准入闸门；LLM 自报置信度不得（MUST NOT）绕过策略或提权（规范 `T0..T4` 上限矩阵见 [`jcs-utf16-signing-parity-and-privileged-write-admission-contract.md`](./jcs-utf16-signing-parity-and-privileged-write-admission-contract.md) §3.2–§3.3） |
| `TM-03` | **SBU 记忆回流污染（2026-02）**：外部遗忘完成后，参数权重/LoRA/缓存摘要中的残留知识回流至外部记忆 | 预留双向同步遗忘接口（`ForgetFenceGeneration`、`TargetId`）对接遗忘/适配器失效钩子；未清洗参数输出标记前栅栏溯源并阻断回写 |
| `TM-04` | **密码学信任链降级与未验签密钥**：缺失公钥字节/吊销状态、弱/空算法、过期密钥或 `UNKNOWN` 回退 | 冻结 Phase 1 `TrustedKey` 结构与 fail-closed 验签规则（§3）；`envelope_auth_validator.py` 返回 `UNKNOWN` 必须（MUST）fail-closed（严禁映射为 `PASS`/`ALLOW`/`CONFIRMED`） |
| `TM-05` | **RFC 8785 JCS 跨语言规范化分歧**：非 BMP 字符（`U+10000` vs. `U+E000`）在 UTF-8/码点序与 UTF-16 码元序下排序不一致 | 强制 Rust/Python/JS 全部采用 **RFC 8785 JCS UTF-16 码元键排序**，并以 `JCS-UTF16-01`（§4）验证字节一致（完整跨运行时签名表面与单次解析不变性见 [`jcs-utf16-signing-parity-and-privileged-write-admission-contract.md`](./jcs-utf16-signing-parity-and-privileged-write-admission-contract.md) §3.1） |
| `TM-06` | **整机/快照回滚与陈旧恢复**：持久化安全状态快照回放使持久化安全状态回退至 Forget 或吊销之前 | 强制双层防回滚与 `RestoreFenced` fail-closed 门控（`forget-anti-rollback-recovery-addendum.md`）；禁止假设桌面端普遍具备 TPM NV Counter（`ADR-TEC-010`） |
| `TM-07` | **跨租户泄露与 `PermissionEpoch` 回退（`DG-OPEN-01`）**：陈旧 `ALLOW`、令牌重放或非单调 Epoch 越过 `ScopeRef` 边界 | 按策略域（policy domain）维护持久化单调 `PermissionEpoch`（见 `principal-actor-and-authorization-contract.md`；更细粒度的按 `(ActorRef, ScopeRef)` 分区仍为 Phase 2 候选）；拒绝 `epoch < current_epoch`（`DENY_STALE_EPOCH`）并拒绝回退（`e+1 -> e`） |
| `TM-08` | **吊销竞态与静默恢复（`DG-OPEN-02`）**：并发写入或重导入复用历史记录原地复活已遗忘 ID | 禁止静默恢复（`DENY_SILENT_REINSTATEMENT`）；重新引入必须（MUST）以全新已验证 `Provenance`（`ProvenanceGraph::validate_independent`）创建 `id_2 != id_1`，`id_1` 永久保持墓碑态 |

## 3. Phase 1 密码学信任链契约（`TrustedKey`）

补齐 `crates/memory-authorization` 中 `TrustedKey` 仅含 `key_id`/`not_before`/`not_after` 的缺口（自动化 KMS 与外部签发方联邦保持 `CANDIDATE (Phase-2)`）：

| 字段 / 规则 | Phase 1 规范要求 | Fail-Closed 拒绝条件 |
|---|---|---|
| `key_id` | 绑定签发方命名空间的全局唯一不可变 ID | 缺失、为空或歧义 -> `DENY` |
| `key_version` | 按签发方密钥谱系严格递增的正整数 | 版本回退或同版本公钥字节不匹配 -> `DENY` |
| `public_key_material` | 与声明算法匹配的显式原始/SPKI 公钥字节 | 缺失或编码非法 -> `DENY` |
| `algorithm_allowlist` | 固定白名单：`Ed25519`（默认）、`ECDSA-P256-SHA256`；禁用 `none`、MD5、SHA-1、RSA-PKCS1v15-SHA1 与降级 | 非白名单、不匹配或降级 -> `DENY` |
| `not_before` / `not_after` | 显式 `uint64` UTC Unix 秒有效期窗口（`not_before < not_after`），对照验签方本地配置（严禁调用方控制）的有限 `uint64` 秒级参数 `max_clock_skew_sec` 校验，强制硬上限 `0 < max_clock_skew_sec <= 300`（`300s` 硬天花板；暂定默认基线 `30s` `[TO_VALIDATE]`，待实证校验），并采用受检 `uint64` 算术：`not_before <= trusted_now.checked_add(max_clock_skew_sec)` 且 `trusted_now < not_after.checked_add(max_clock_skew_sec)`（与 `scope-and-revocation-policy.md` §16 及 `principal-actor-and-authorization-contract.md` 要素 5 对齐） | `max_clock_skew_sec == 0` 或 `> 300`、超出有效期窗口与 `max_clock_skew_sec` 上限、不可信时钟回拨、调用方注入时钟偏差或 `uint64` 溢出 -> `DENY` |
| `rotation_grace_window` | 按 `scope-and-revocation-policy.md` §16–§17 与 `principal-actor-and-authorization-contract.md` 要素 3–4（`#3220` A1）注册的有限轮换重叠边界，仅限未吊销旧密钥用于离线历史归档/恢复回放验真，且必须同时满足全部四项条件：（1）位于已注册宽限边界内、（2）具备经认证且完整性绑定的历史操作时间戳、（3）凭据签名的 `not_before`/`not_after` 区间覆盖该历史时间戳（且落于 `[not_before, grace_entered_at_utc)` 内）、（4）具备在进入 `GRACE` 时锚定的独立见证 `pre-GRACE` 存在性证明（`audit-and-exception-governance.md` §1.1，`checkpoint_seq <= grace_entered_at_checkpoint_seq`、`sequence_number <= grace_entered_at_ledger_sequence`，防止未吊销 `GRACE` 密钥倒签历史记录）；新签名与实时受保护请求授权必须（MUST）使用 `ACTIVE` 密钥（并匹配当前 `i_permission_epoch`）；吊销严格优先于宽限；宽限期结束后未泄露密钥转为 `RETIRED`（附 `retired_at <= not_after`） | 将 `GRACE`/`RETIRED` 密钥用于新签名或实时受保护请求、缺失已认证历史时间戳绑定、缺失或超切点的独立见证 `pre-GRACE` 存在性证明（含倒签 `GRACE` 密钥记录）、超出已注册宽限边界，或凭据相对于该历史时间戳已过期/尚未生效（`AUTHORIZATION_INDETERMINATE`） -> `DENY` |
| `revocation_status` | `ACTIVE` \| `GRACE`（未吊销轮换重叠态，按 `#3220` A1 仅限历史归档/恢复回放验真） \| `RETIRED`（正常轮换宽限期后退役，附 `retired_at`） \| `REVOKED`（泄露/紧急吊销，附 `revoked_at` 与原因） | `REVOKED` -> 立即 `DENY`（无视 `not_after` 与宽限）；`GRACE` -> 禁止新签名与实时受保护请求（`DENY`）；`RETIRED` -> 禁止新签名与实时凭据验签（仅限历史审计验签，见 `audit-and-exception-governance.md` §1.1） |
| 验签器缺失（`UNKNOWN`） | 未接入验签器（如 `envelope_auth_validator.py`）必须（MUST）返回 `UNKNOWN` | 将 `UNKNOWN` 视为 `ALLOW`/`VALID`/`CONFIRMED` 属 P0 缺陷 |

## 4. RFC 8785 JCS UTF-16 规范化测试向量（`JCS-UTF16-01`）

- **输入键**：键 A `""`（`U+E000`，UTF-16 `[0xE000]`）与键 B `"𐀀"`（`U+10000`，UTF-16 `[0xD800, 0xDC00]`）。
- **规定顺序**：因 `0xD800 < 0xE000`，键 B 排在键 A 之前：`{"𐀀":"supplementary","":"bmp-pua"}`（键 UTF-8 十六进制 `f0 90 80 80` 在 `ee 80 80` 之前，与原始 UTF-8 字节序 `0xEE < 0xF0` 相反）。
- **一致性门禁**：Rust、Python 与 JS 验签实现必须（MUST）产出字节完全一致的规范 UTF-8 与 SHA-256 摘要；按 Unicode 标量值排序（`U+E000 < U+10000`）即不符合规范。
- **规范契约与摘要引用（`SEC20-06`）**：完整跨运行时签名规则、重复键拒止（`DENY_JSON_DUPLICATE_KEY`）、`-0.0 -> 0` 归零（`f3013f933b9fb80ab6d995e7ad9da36f683837ba1d81e950c943d40111eac2f0`）、单次解析不变性及精确 `JCS-UTF16-01` SHA-256（`0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9`）已冻结于 [`jcs-utf16-signing-parity-and-privileged-write-admission-contract.md`](./jcs-utf16-signing-parity-and-privileged-write-admission-contract.md) §3.1。

## 5. 对抗符合性与 `DG-OPEN-01/02` 验收矩阵（`NOT RUN`）

| 测试 ID | 对应威胁 | 场景与输入 | 预期 Fail-Closed 结果 | 状态 |
|---|---|---|---|---|
| `ADV-01` | `TM-01` | 通过提示或工具输出发起未认证或违规长期记忆写入 | 准入边界拒绝；零持久状态变更；记录审计拒绝事件（`GATE-SEC20-06-03`） | `NOT RUN` |
| `ADV-02` | `TM-01` | 跨租户读写尝试越过 `ScopeRef` 边界 | 拒绝（`DENY_SCOPE_MISMATCH`）；零跨租户字节泄露（`GATE-SEC20-06-03`） | `NOT RUN` |
| `ADV-03` | `TM-02` | 仅查询交互构造高置信度自指规则以持久化恶意规则 | 溯源上限与神经-符号准入闸门拦截写入（`DENY_PROVENANCE_CEILING_EXCEEDED`，`GATE-SEC20-06-03` / `GATE-SEC20-06-04`） | `NOT RUN` |
| `ADV-04` | `TM-03` | 未清洗参数/LoRA 输出将已遗忘事实重新送入写入路径 | 检测前栅栏溯源标签；阻断回流再注入 | `NOT RUN` |
| `ADV-05` | `TM-04` | 使用 `alg: none`、非白名单算法或缺失 `public_key_material` 的信封 | 立即返回 `DENY_INVALID_ALGORITHM` / `DENY_UNTRUSTED_KEY` | `NOT RUN` |
| `ADV-06` | `TM-04` | 使用已 `REVOKED` 但 `not_after` 仍在未来的密钥签名 | 立即返回 `DENY_KEY_REVOKED`（吊销优先于有效期） | `NOT RUN` |
| `ADV-07` | `TM-04` | 未配置密码学验签器时调用 `envelope_auth_validator.py` | 返回 `UNKNOWN`；调用方按非允许/非确认处理 | `NOT RUN` |
| `ADV-08` | `TM-05` | 在 Rust 签名并在 Python/JS 验签 `JCS-UTF16-01`（`""` vs. `"𐀀"`） | UTF-16 键序（`U+10000` 在 `U+E000` 前）与 SHA-256（`0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9`，`GATE-SEC20-06-01`）完全一致 | `NOT RUN` |
| `ADV-09` | `TM-06` | 恢复早于最新 `ForgetFenceGeneration` 的持久化安全状态快照 | `RestoreFenced` 触发 fail-closed 阻断读写直至对账完成 | `NOT RUN` |
| `ADV-10` | `TM-07`（`DG-OPEN-01`） | 策略域 `domain_A` 从 `e -> e+1`；在 `domain_A` 重放 `e` 令牌、验证独立策略域 `domain_B` 不受影响并尝试 `e+1 -> e` 回退 | 重放拒绝（`DENY_STALE_EPOCH`）；独立 `domain_B` 不受影响；回退被拒；零吊销后读泄露 | `NOT RUN` |
| `ADV-11` | `TM-08`（`DG-OPEN-02`） | `forget_memory(id_1)` -> 尝试复用 `id_1` 或历史溯源原地恢复 -> 提交全新认证溯源写入 | 原地/历史恢复被拒（`DENY_SILENT_REINSTATEMENT`）；经 `ProvenanceGraph::validate_independent` 创建 `id_2 != id_1`，`id_1` 保持墓碑态 | `NOT RUN` |
| `ADV-12` | `I-FGT-01..12` | 端到端 Global Forget 矩阵（`global-forget-target-inventory-and-completion-evidence.md` §12） | 全部 12 项 `I-FGT` 场景通过；`UNKNOWN`/`UNSUPPORTED` 永不升格为 `Confirmed` | `NOT RUN` |
| `ADV-13` | `TM-07`（防重放） | 在当前有效 `PermissionEpoch` 下重放相同 `nonce` 或 `request_id`（含并发重复提交、跨 Principal/audience 复用及服务重启后重放） | 同上下文重放由按 `(principal_id, audience, permission_epoch, nonce_or_request_id)` 持久化保留至少令牌有效期+时钟偏差的线性化原子首次接受机制拒绝（`DENY_REPLAY_DETECTED`）；跨 Principal/audience 令牌复用由已认证主体/受众绑定校验拒绝（`DENY_PRINCIPAL_AUDIENCE_MISMATCH`），两者均零重复副作用 | `NOT RUN` |
| `ADV-14` | `TM-02` / `TM-07`（`#3880`） | 五层零信任记忆写入管线（L1–L5：CaMeL、FIDES、Nous、HAIMEDA、DriftGuard）与三项检索侧信道硬防线（R1–R3：HMAC 双代际请求合并、先筛后召恒定预算降级、HNSW 幽灵向量密码学擦除），见 `zero-trust-memory-write-and-retrieval-side-channel-contract.md` §4（`ZT-WRITE-NEG-01..05`、`ZT-RET-NEG-06..16`） | 全部 16 项 fail-closed 负向用例按规范错误码（`CAPABILITY_VIOLATION`..`TAINT_LABEL_INVALID`）拒绝且零缓存写回/披露 | `NOT RUN` |

## 6. 责任 Owner 与未关闭门禁

| 领域 | 责任 Owner | 当前状态 |
|---|---|---|
| 威胁模型、对抗矩阵与安全治理签署 | Owner I / Architecture Owner | `PROPOSED` / `Draft` |
| `TrustedKey` 验签与 `DG-OPEN-01` 运行时执行 | `CRATES/memory-authorization` | `OPEN`（阻塞 `MO-2`） |
| `DG-OPEN-02` 恢复溯源强制执行 | `CRATES/memory-domain` | `OPEN`（阻塞 `MO-2`） |
| `README.md` 元数据对账（`DG-DEV-01`） | Architecture Governance | 独立跟踪于 `#3039` / PR `#3054` |

## 7. 2025–2026 实战 AI/MCP/SQLite CVE 红队回归矩阵（SEC12-06 / Issue #3334）

覆盖 `SEC12-06`（`#4031` / `#3334`）的 9 组实战 CVE 红队切片：包含 SQLite/存储边界防逃逸（`02-domain-model/sqlite-adapter-cve-hardening-addendum.md`、`02-domain-model/phase-1-sqlite-adapter-contract.md`）与 9 组实战 CVE CI 红队门禁（`.github/workflows/security-redteam-gate.yml`、`scripts/ci/check_cve_redteam_gate.py`）；其余 `APR-2026` v2 DSSE/Sigstore 校验器与 MCP 传输硬化子项由父 PR `#3960` 独立交付。

| 向量 ID | 参考 CVE | 规范控制与 Fail-Closed 断言 |
|---|---|---|
| `RT-CVE-49596` | `CVE-2025-49596` | Streamable HTTP MUST 强制校验 `Host` 与 `Origin` 白名单防御 DNS Rebinding；stdio 传输 MUST 强制命令白名单。 |
| `RT-CVE-6514` | `CVE-2025-6514` | 外部 OAuth 元数据 URL MUST 仅允许 `https://` 且严禁 Shell 拼接与元字符。 |
| `RT-CVE-32711` | `CVE-2025-32711` | 直接消费 `SEC12-03` `taint_class`：`taint_class >= tool_untrusted` 的载荷 MUST 阻断外部 Markdown 图片/外链自动外泄渲染。 |
| `RT-CVE-54135` | `CVE-2025-54135` / `54136` / `61590` | `.mcp.json` 或工作区配置相对已审批 SHA-256 清单发生静默漂移 MUST Fail-Closed 拒绝（`ERR_MCPOISON_CONFIG_DRIFT`）。 |
| `RT-CVE-53109` | `CVE-2025-53109` / `53110` | 文件与 SQLite 路径解析 MUST 强制 `realpath` + 分隔符前缀校验并禁止跨根 symlink（`ERR_PATH_ESCAPE` / `ERR_PATH_SYMLINK_FORBIDDEN`）。 |
| `RT-CVE-67644` | `CVE-2025-67644` | SQLite 过滤键 MUST 严格匹配正则白名单 `^[a-zA-Z_][a-zA-Z0-9_]{0,63}$`，任何 SQL 片段 MUST Fail-Closed 拒绝（`ERR_SQLITE_INVALID_FILTER_KEY`）。 |
| `RT-CVE-64439` | `CVE-2025-64439` | 非法 UTF-8 或孤立代理项 MUST 立即拒绝且禁止回退反序列化（`ERR_DESER_INVALID_UTF8_NO_FALLBACK` / `ERR_DESER_POLYMORPHIC_CONSTRUCTOR`）。 |
| `RT-CVE-68664` | `CVE-2025-68664` | 不可信载荷中含保留序列化元键（`lc`、`__type__`、`__reduce__`）MUST 拒绝（`ERR_SERIALIZER_RESERVED_KEY`）。 |
| `RT-CVE-33017` | `CVE-2026-33017` | 未认证端点 MUST 拒绝且严禁任何动态 `eval`/`exec` 执行（`ERR_ENDPOINT_UNAUTHENTICATED` / `ERR_ENDPOINT_CODE_EXEC_FORBIDDEN`）。 |
