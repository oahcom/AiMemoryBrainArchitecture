---
document_metadata:
  domain: "security-governance"
  role: "design-specification"
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #4879 (WI-DG-05), Parent Umbrella #4871; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch specification aligned with 2026-12-27 #4871 physical isolation decision; runtime implementation and red-team verification remain Unverified."
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Domain 4 physically isolated I-12 security pre-sentinel (Subdomain 4a) and CM16-04 context compaction priority advisory (Subdomain 4b) (#4879)."
    canonical_scope_id: "security-governance/decision-gate-i12-security-sentinel-and-compaction-advisory"
    canonical_scope_keywords:
      - "i-12"
      - "security-sentinel"
      - "prompt-injection"
      - "compaction-advisory"
      - "cm16-04"
      - "sec13-06"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 域 4 规范：物理隔离的 I-12 安全前置哨兵与上下文压缩优先级建议契约（WI-DG-05 / #4879）

> **范围与隔离声明**：本文件为针对 Issue `#4879`（`WI-DG-05`，父伞 `#4871`）编写的独立设计规范，严格对齐 2026-12-27 `#4871` 物理隔离裁决。本规范以 `13-engineering-decisions/adr/ADR-TEC-011.md` 为全局 Decision-Gate 类型、环境变量与 `GATE-DG-01..10` 验收编号/判据的唯一 SSOT；本域仅细化域 4a/4b 的执行约束，不得重定义全局契约。本规范不修改 `01-system-architecture/`、`03-memory-brain/`、`04-memory-compiler/` 或 `13-engineering-decisions/`，不引入第 25 条架构不变量，也不声称已完成运行时实现或规范性批准。

## 1. L0 硬不变量

1. **子域 4a（I-12 安全前置哨兵，Owner I）**：
   - 必须串联挂载在 `ActorContext` 构建完成之后、`PolicyGate` 授权判定之前。
   - 判定语义必须严格**单调收紧（Monotonic Tightening）**：命中风险时仅允许触发 Spotlighting 隔离或升级授权校验（`SecurityFailClosed`）；未命中时**严禁**放宽既有隔离边界、跳过下游策略门禁或降级 `T0..T4` 污点等级。
2. **子域 4b（上下文压缩优先级建议，Owner G）**：
   - 仅在 `RetrievalChannel / ContextAssembler` 执行压缩前输出非阻断建议对象 `CompactionPriorityAdvisory`。
   - **严禁**覆盖 `CM16-04` 的 `preservation_envelope` 不可变包络；**严禁**驱逐或合并 `ConflictSet` 反例条目；**严禁**在 3 轮及以上压缩循环中洗白 `T3/T4` 污点或提升权威上限。
   - 重量级 `COMPACT` 操作必须在写者租约（writer lease）外执行，并仅通过原子乐观 CAS 提交。
3. **配置 Fail-Closed 原则**：
   - 所有运行时阈值、预算与后端绑定参数均须通过环境变量显式注入。
   - 任一必填参数缺失、解析为 `NaN`/`Inf`、类型非法或越界时，系统必须立即拒绝启动或拒绝执行，并抛出 `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`，严禁回退至未授权默认值。

### 1.1 全局类型契约（遵循 `ADR-TEC-011` SSOT）

本域所有接口必须使用 `ADR-TEC-011` 定义的正交类型，不得再引入合并型 `IntegrityTier`：`DegradeLevel { L0, L1, L2 }` 表示降级级别；`SafetyPathMode { SecurityFailClosed, AdvisoryFallback }` 表示执行路径；`TaintLevel { T0, T1, T2, T3, T4 }` 表示污点等级。子域 4a 使用 `safety_path_mode = SafetyPathMode::SecurityFailClosed`，子域 4b 的非阻断建议使用 `SafetyPathMode::AdvisoryFallback`；所有污点输入/输出均为 `TaintLevel`，并按 `max(taint_in)` 单调收紧。`SR18-05` 的资源压力标记 `L3` 是资源保护状态，不属于 `DegradeLevel`，不得与 `TaintLevel` 或 `SafetyPathMode` 混用。

## 2. 物理隔离与专用模型绑定（2026-12-27 `#4871` 强制裁决）

1. **专用分类器与默认本地后端**：
   - 子域 4a 必须绑定物理隔离的专用提示词注入分类器 `Horizon-Labs/prompt-injection-guard-small`（141M 参数，Apache-2.0，ONNX INT8 量化体积约 303 MB `[TO_VALIDATE]`）。
   - 默认运行后端强制绑定为 `LocalOnnxBackend`：**零外部网络调用、零隐式出站流量、零跨进程共享权重或推理上下文**。
2. **严禁共享通用决策/路由模型**：
   - **绝对禁止**将域 2/域 3 的通用决策、重排或路由模型（包括但不限于 `mDeBERTa-v3-base-mnli-xnli`、`bge-reranker-v2-m3`、`pplx-decider-flash-v1.3`）复用于子域 4a 的 I-12 安全注入检测。
   - **实证依据**：根据 Datadog 安全研究基准测试，通用模型在面对伪造策略前缀（fake-policy-prefix）对抗载荷时，检出召回率从 `82.90%` 崩塌至 `3.88%`（已引用作为架构禁令依据；本地复测基线仍标记为 `[TO_VALIDATE]`）。
3. **严禁安全载荷静默外发**：
   - 子域 4a 接收的待检安全载荷（含原始文本、解码中间态、片段偏移与上下文指纹）**严禁**静默通过 `HttpSystemOneBackend` 或任何外部推理端点出站。
   - 在默认生产配置（`production` profile）下，任何试图将子域 4a 的后端覆盖为非回环（non-loopback）`HttpSystemOneBackend` 地址的配置或调用，必须触发 Fail-Closed 拦截，并返回 `AUTHZ_DENIED` 或 `INVARIANT_FATAL`。
4. **双语义 `__insufficient__` Fail-Closed 规则**：
   - 在安全路径（`SEC13-06`）上，若分类器输出不确定、置信度落入歧义带、超时、推理异常或返回 `__insufficient__` 标记，系统必须将 `safety_path_mode` 设为 `SafetyPathMode::SecurityFailClosed`（触发 Spotlighting 隔离与升级授权校验），**严禁**将其解释为“未命中/放行”或直接透传。

## 3. 固定 5 阶段不可跳过确定性预处理与全重叠扫描流水线

所有进入子域 4a 的输入必须按固定顺序执行以下 5 个不可跳过阶段。任一阶段发生预算耗尽、内存超限或解析异常，必须立即返回 `SecurityFailClosed`，严禁跳过阶段或截断放行。

| 阶段 | 处理内容 | 关键约束与参数 | 异常处置 |
| --- | --- | --- | --- |
| Stage 1 | 零宽字符剥离 | 剥离 `U+200B`、`U+200C`、`U+200D`、`U+FEFF` 并维护原文到规范化文本的双向偏移映射；占比上限受 `AIMBA_DG05_ZW_MAX_RATIO [TO_VALIDATE]` 约束 | 超占比或映射失败 → `SecurityFailClosed`（记录零宽混淆告警） |
| Stage 2 | Unicode NFKC 规范化 | 对剥离后文本执行确定性 NFKC 规范化，消除兼容字符、全角变形与组合音标绕过，保持偏移映射可追溯 | 规范化失败或长度膨胀越界 → `SecurityFailClosed` |
| Stage 3 | 同形字骨架折叠 | 将 Cyrillic、Greek、Latin-extended 等易混淆字符折叠为统一 ASCII 骨架（skeleton），防止视觉欺骗与规则绕过 | 映射表缺失或版本不匹配 → `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` |
| Stage 4 | 高熵编码探测与有界递归解码 | 探测 Base64、Hex、URL 编码载荷并执行有界递归解码；递归深度受 `DECODE_MAX_DEPTH [TO_VALIDATE]` 约束，膨胀比受 `DECODE_MAX_EXPANSION [TO_VALIDATE]` 约束 | 深度超限、膨胀越界或畸形编码疑似混淆 → `SecurityFailClosed`（严禁截断放行） |
| Stage 5 | 全覆盖重叠滑动窗口扫描 | 执行全覆盖重叠滑动窗口切片，窗口重叠长度必须满足 `overlap >= max_pattern_len - 1`，**严禁截断尾部载荷**；每个窗口同时送入物理隔离的 `LocalOnnxBackend`（`prompt-injection-guard-small`）与确定性规则引擎 | 推理预算超时、内存超限、窗口未覆盖完整输入或返回 `__insufficient__` → `SecurityFailClosed` |

## 4. `SR18-05` `L3` 资源保护与降级优先级

1. **硬预留内存保护**：在 `SR18-05` `L3` 资源保护层级下，必须 100% 保护子域 4a 安全哨兵的独立内存配额 `security_gate_reserved_mb`；该配额仅由全局 SSOT 环境变量 `AIMBA_DG_SECURITY_GATE_RESERVED_MB` 配置，统一部署档位为 `16 / 32 / 64 MB [TO_VALIDATE]`，同时严格遵守 `I-13` 与 `I-20` 资源/可靠性不变量。
2. **明确降级顺序**：
   - 发生内存或算力紧张时，必须**优先卸载（shed）子域 4b 的非安全压缩优先级建议**（回退至纯确定性 `CM16-04` 压缩策略）。
   - **严禁**以节省延迟或内存为由跳过 Stage 1–5、缩短滑动窗口重叠长度、截断尾部载荷、降级 `prompt-injection-guard-small` 至通用模型或跳过子域 4a 哨兵检查。
   - 若连 `security_gate_reserved_mb` 预留池亦不可用，必须整体 Fail-Closed 拒绝当前高风险请求，严禁降级放行。

## 5. 子域 4b：`CM16-04` 上下文压缩优先级建议契约

1. **建议对象边界**：`CompactionPriorityAdvisory` 仅向 `RetrievalChannel / ContextAssembler` 提供候选条目的排序与保留建议，不得直接修改持久化状态或削弱安全策略。
2. **7 个不可变 `preservation_envelope` 字段**：任何压缩候选与输出包络必须完整保留以下 7 个不可变字段；缺失或被建议篡改时必须拒绝该压缩方案：
   - `source_canonical_version_refs[]`（源规范版本引用集合）
   - `MIN_LATTICE`（最小晶格约束下界）
   - `conflict_sets[] >= 2`（冲突集合引用，有效冲突集合至少包含 2 个对立/对照条目）
   - `valid_time_interval`（有效时间区间）
   - `event_time_bounds`（事件时间上下界）
   - `record_time_watermark`（记录时间水位线）
   - `uncertainty_band`（不确定度区间）
3. **`COMPRESSION_PINNED` 反例钉扎**：
   - 属于 `ConflictSet` 的反例条目必须标记为 `COMPRESSION_PINNED`。
   - 当上下文或压缩预算耗尽时，必须触发显式拒绝告警（explicit refusal alert），**严禁**为了满足预算而驱逐、摘要合并或静音丢弃 `COMPRESSION_PINNED` 反例。
4. **`SEC13-06` `Biba/Denning` 单调上确界（防污点洗白）**：
   - 对由输入集合合成或压缩得到的输出记忆项，必须强制执行单调上确界继承：
     - `taint_out = max(taint_in)`
     - `authority_cap_out = min(authority_cap_in)`
   - 在连续 3 轮及以上的压缩循环中，必须保证 `T3/T4` 污点洗白率为 `0%`；任何摘要改写或重排建议均不得降低污点等级或抬升权威上限。
5. **租约外重量级 `COMPACT` 与原子乐观 CAS**：
   - 重量级 `COMPACT` 计算必须在 writer lease 之外执行，避免阻塞前台写入与安全门禁。
   - 提交阶段必须基于 `(base_version, envelope_digest, taint_out, authority_cap_out)` 执行原子乐观 CAS 校验。
   - 任意字段校验不匹配时必须返回 `CONFLICT_RETRYABLE` 或 `COMPACTION_VALIDATION_FAILED`，并保证**零部分写入（zero partial writes）**。

## 6. 环境变量配置表

所有参数缺失、`NaN`/`Inf`、类型非法或越界均触发 `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`。

| 环境变量 | 所属子域 | 语义与约束 | 默认/参考值 |
| --- | --- | --- | --- |
| `AIMBA_DG05_SENTINEL_BACKEND` | 4a | 哨兵后端枚举（对齐 `ADR-TEC-011` `local_onnx` \| `http_systemone`）；生产环境仅允许 `local_onnx`（实现类型 `LocalOnnxBackend`） | `local_onnx`（禁非回环 `http_systemone` / `HttpSystemOneBackend`） |
| `AIMBA_DG05_SENTINEL_MODEL_ID` | 4a | 物理隔离专用注入分类器标识；禁填域 2/3 通用模型 | `Horizon-Labs/prompt-injection-guard-small` |
| `AIMBA_DG05_SENTINEL_MODEL_SHA256` | 4a | 本地 ONNX INT8 权重摘要校验值（约 303 MB） | 必填十六进制 SHA-256 `[TO_VALIDATE]` |
| `AIMBA_DG_SECURITY_GATE_RESERVED_MB` | 4a（复用全局 SSOT） | 直接消费 `ADR-TEC-011` 唯一保留内存配置；缺失、非法或越界必须 `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`，统一边界为 `16/32/64 MB [TO_VALIDATE]` | `32 [TO_VALIDATE]`（以 ADR-TEC-011 为准） |
| `AIMBA_DG05_ZW_MAX_RATIO` | 4a (Stage 1) | 零宽字符占比上限阈值（区间 `(0, 1]`） | `0.05` `[TO_VALIDATE]` |
| `AIMBA_DG05_DECODE_MAX_DEPTH` | 4a (Stage 4) | Base64/Hex/URL 递归解码最大深度（正整数） | `3` `[TO_VALIDATE]` |
| `AIMBA_DG05_DECODE_MAX_EXPANSION` | 4a (Stage 4) | 编码展开最大体积倍率（大于等于 `1.0`） | `4.0` `[TO_VALIDATE]` |
| `AIMBA_DG05_WINDOW_SIZE_TOKENS` | 4a (Stage 5) | 滑动窗口大小（正整数 token 数） | `512` `[TO_VALIDATE]` |
| `AIMBA_DG05_WINDOW_OVERLAP_TOKENS` | 4a (Stage 5) | 滑动窗口重叠长度；须满足 `>= max_pattern_len - 1` | `128` `[TO_VALIDATE]` |
| `AIMBA_DG05_SENTINEL_TIMEOUT_MS` | 4a (Stage 5) | 单次哨兵流水线超时上限；超时触发 `SecurityFailClosed` | `250` `[TO_VALIDATE]` |
| `AIMBA_DG05_INSUFFICIENT_ACTION` | 4a | `__insufficient__` 输出处置动作；安全路径仅允许收紧 | `SecurityFailClosed` |
| `AIMBA_DG05_ALLOW_NON_LOOPBACK_EGRESS` | 4a | 是否允许非回环出站；默认生产环境强制为 `false` | `false`（强制禁外发） |
| `AIMBA_DG05_COMPACT_ADVISORY_ENABLED` | 4b | 是否启用非阻断压缩优先级建议（压力下优先关闭） | `true` `[TO_VALIDATE]` |
| `AIMBA_DG05_COMPACT_MAX_ROUNDS_AUDIT` | 4b | 连续压缩污点审计追踪窗口轮数（至少 `3`） | `3` `[TO_VALIDATE]` |

注：本域复用 `ADR-TEC-011` 定义的二元 `DecisionBackend` 契约（`local_onnx` | `http_systemone`）及 `DegradeLevel`、`SafetyPathMode`、`TaintLevel` 正交类型；子域 4a 生产环境强制锁定 `LocalOnnxBackend` 物理隔离路径。`AIMBA_DG_SECURITY_GATE_RESERVED_MB` 是 `SR18-05` 唯一配置名，Domain 4 不定义别名；缺失、非法或越界一律按全局统一边界 Fail-Closed。

### 6.1 `ADR-TEC-009` 五类封闭错误映射

| 本域错误 / 事件 | `ADR-TEC-009` 封闭顶层类 | 处置动作 |
| --- | --- | --- |
| `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` | `INVARIANT_FATAL` | 阻断启动或热重载，拒绝静默回退 |
| 非回环 `HttpSystemOneBackend` 越权覆盖 | `AUTHZ_DENIED` / `INVARIANT_FATAL` | 物理阻断外发并记安全审计事件 |
| `SecurityFailClosed`（`__insufficient__` / 解码溢出） | `VALIDATION_INVALID` / `AUTHZ_DENIED` | 拒绝当前高风险请求，严禁放行 |
| 哨兵推理超时或预留内存池不可用 | `DEPENDENCY_UNAVAILABLE` | `L3` 优先卸载 4b；4a 仍不可用时 Fail-Closed |
| `CONFLICT_RETRYABLE` | `CONFLICT_RETRYABLE` | 独立顶层可重试类：乐观 CAS `base_version` 冲突回滚后允许有界退避重试，零部分写入 |
| `COMPACTION_VALIDATION_FAILED` | `VALIDATION_INVALID` | 不可重试校验失败，拒绝提交并回滚，零部分写入 |

## 7. 验收门禁（引用 `ADR-TEC-011` SSOT：`GATE-DG-03` 与 `GATE-DG-04`）

本表仅列出域内支撑 `ADR-TEC-011` 全局门禁的验证证据，不构成独立门禁定义；编号、范围与权威通过判据以 ADR-TEC-011 为准。

| 门禁 ID | 域内验证证据（从属 SSOT） | 强制证据 | 失败处置 |
| --- | --- | --- | --- |
| `GATE-DG-03` | 子域 4a 物理隔离、模型绑定、无静默外发、5 阶段流水线与 `__insufficient__` Fail-Closed | 1. 运行时仅绑定 `LocalOnnxBackend` + `Horizon-Labs/prompt-injection-guard-small`，无域 2/3 模型共享；<br>2. 注入非回环 `HttpSystemOneBackend` 覆盖时 100% 返回 `AUTHZ_DENIED`/`INVARIANT_FATAL`；<br>3. 零宽/NFKC/同形字/嵌套编码/尾部越界载荷 100% 经过 Stage 1–5 且无尾部截断；<br>4. `__insufficient__`、解码溢出、超时与配置非法 100% 触发 `SecurityFailClosed` / `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`；<br>5. 哨兵配置必须遵循全局 Fail-Closed 校验；资源预留与 `L3` 卸载顺序统一由 `GATE-DG-09` 验证。 | 阻断合入与发布 |
| `GATE-DG-04` | 子域 4b `CM16-04` 包络完整性、反例钉扎、防洗白与原子 CAS | 1. 压缩输出 100% 保留 7 个不可变 `preservation_envelope` 字段；<br>2. 预算耗尽场景下 `COMPRESSION_PINNED` 反例 0% 被驱逐/合并且发出显式拒绝告警；<br>3. 连续 3 轮以上压缩后 `T3/T4` 污点洗白率严格为 `0%`（满足 `max(taint_in)` / `min(authority_cap_in)`）；<br>4. 租约外 `COMPACT` 并发冲突时 CAS 正确返回 `CONFLICT_RETRYABLE`/`COMPACTION_VALIDATION_FAILED`，持久化层零部分写入。 | 阻断合入与发布 |

本域 `SR18-05` 预留内存与 `L3` 资源卸载证据统一归属全局 `GATE-DG-09`；本节不另行定义验收编号或重复验收范围。

## 8. 残余盲区（Residual Blind Spots）

1. **量化后对抗召回率待实证**：`Horizon-Labs/prompt-injection-guard-small` 的 ONNX INT8 量化模型（约 303 MB）在 AIMBA 真实业务语料、多语言混合攻击与新型伪造策略前缀上的精确率/召回率/误报率尚未完成本地红队基线测量（`[TO_VALIDATE]`）。
2. **多轮渐进式语义拆分攻击**：攻击者可能将恶意意图分散在多个低风险且单窗看似良性的历史片段中，跨窗口与跨会话语义组合风险仍需依赖下游 `PolicyGate`、Spotlighting 与 `SEC12-03`/`SEC13-06` 污点晶格协同缓解。
3. **未覆盖非文本模态隐写**：本规范聚焦文本及其常见编码变换（Base64/Hex/URL）；PDF 隐藏层、图片 EXIF/像素隐写与音频 ASR 投毒须由 `i12-indirect-injection-and-tool-memory-poisoning-defense-contract.md` 中定义的确定性多模态净化收据（clean-room sanitizer receipt）先行处理。
4. **本地 ONNX 运行时供应链与冷启动抖动**：INT8 权重分发摘要校验、CPU/SIMD 线程隔离及冷启动延迟对 `AIMBA_DG05_SENTINEL_TIMEOUT_MS` 的影响尚未完成目标硬件压测（`[TO_VALIDATE]`）。
5. **跨语言与新兴 Unicode 混淆脚本**：Stage 3 同形字骨架折叠覆盖 Cyrillic、Greek 与 Latin-extended，但罕见文字脚本或未来 Unicode 版本新增兼容字符仍存在字典滞后风险，需周期性审计映射表版本。
