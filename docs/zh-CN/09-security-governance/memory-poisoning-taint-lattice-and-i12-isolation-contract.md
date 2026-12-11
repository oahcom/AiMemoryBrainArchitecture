---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: Architecture Governance（候选安全契约；待 Owner F/G/C/A 裁决；不声称运行时实现）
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
        - 'Issue #3331 (SEC12-03)；仅为候选架构契约，不声明已获规范批准'
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: 仅为候选架构契约；Owner 裁决与运行时红队执行均为 NOT RUN / RUNTIME_UNVERIFIED。
    usage_status: Active
    modification_status: Modified
    supersession:
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: memory-poisoning-taint-lattice-and-i12-isolation-contract
    canonical_scope_id: security-governance/memory-poisoning-taint-lattice-and-i12-isolation-contract
    canonical_scope_keywords:
      - memory-poisoning
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: 09-security-governance/memory-poisoning-taint-lattice-and-i12-isolation-contract.md
---
源版本：`f6cfb26c2e4f06c7019482c22265aa0cfc9ced45`
# 防记忆投毒、I-12 单调污点格与存在性侧信道隔离契约（SEC12-03）
**状态**：`Draft` / `Non-Canonical` 候选规范（`Issue #3331` / `SEC12-03`）。 **Pure-Arch 边界**：纯架构规范契约。零运行时代码路径或构建产物修改，严格维持 24 条规范架构不变量（`I-01`–`I-24`）。
## 1. 目标、权威对齐与零碰撞范围
本契约旨在闭合 Wave `SEC12-03`（`#3331`）识别的跨记忆写入、压缩、激活门禁、检索融合与推理边界隔离的规范层安全缺口： 1. **不变量锚定（`I-01`–`I-24`）**：将规范不变量 `I-12`（*记忆绝非可执行指令*）细化为可执行的子条款 `I-12a`（单调污点格）、`I-12b`（防压缩洗白）与 `I-12c`（Spotlighting 推理边界隔离），并与 `I-05`（溯源）、`I-06`（意图非事实）、`I-19`（压缩保真）、`I-20`（遗忘覆盖）及 `I-23`/`I-24`（双语一致）对齐。 ; 2. **决策与威胁锚定**：对齐 `INT-P0-04`（提示词注入）、`BMCP 1.2.17` 围栏感知检索收敛，并为下游 `SEC12-06`（`RT-CVE-32711`）提供规范的 `taint_class` 契约输入。 ; 3. **零碰撞交付**：本独立附录严禁（MUST NOT）被解释为直接修改在途 PR 锁定的上游草稿（`00-governance/architecture-invariants.md`、`05-memory-runtime/activation-policy-engine.md`、`05-memory-runtime/retrieval-engine.md`、`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`、`06-memory-context/context-edit-operations.md`、`07-agent-integration/inference-boundary-model.md`）。上游交叉引用与原地治理清理将在相关 PR 解锁后独立推进。 ; 4. **一手外部威胁与标准依据**： ; PoisonedRAG（USENIX Security 2025，`arXiv:2402.07867`：百万级语料注入 5 条即达 90% ASR）。 ; AgentPoison（NeurIPS 2024：`<0.1%` 投毒比例即达 82% 检索成功率 / 63%+ ASR）。 ; MINJA: Memory Injection Attacks（`arXiv:2503.03704`：纯查询交互达 98.2% ISR / 76.8% ASR）。 ; EchoLeak（`CVE-2025-32711`，`arXiv:2509.10540`，CVSS 9.3：间接提示词注入与 Markdown 外链图片数据外泄）。 ; OWASP LLM08:2025（*Vector and Embedding Weaknesses*）与 OWASP ASI06:2026（*Memory and Context Poisoning*）。 ; Microsoft Spotlighting（`arXiv:2403.14720`）与 OpenAI Instruction Hierarchy（`arXiv:2404.13208`）。
## 2. I-12a/b/c 单调污点格与防洗白契约
### 2.1 规范 `taint_class` 污点格（`I-12a`）
每条持久化记忆对象、候选检索记录与派生摘要必须（MUST）携带显式 `taint_class` 字段，取值限定于以下全序五级污点格（按风险从低到高排序）： - (等级: 0 | `taint_class`: `verified_internal` | 来源语义: 具有完整溯源链的系统生成或经 Owner I 核验的内部产物 | 默认执行 / 激活姿态: 允许进入标准 Stage-1 策略评估) ; (等级: 1 | `taint_class`: `user_direct` | 来源语义: 经认证用户的直接输入，未经不可信工具或外部网页中介 | 默认执行 / 激活姿态: 允许进入标准 Stage-1 评估；严禁（MUST NOT）覆盖系统指令) ; (等级: 2 | `taint_class`: `tool_untrusted` | 来源语义: 外部或未验证工具调用的输出 | 默认执行 / 激活姿态: 受限；严禁（MUST NOT）进入查询改写或无印证高影响激活) ; (等级: 3 | `taint_class`: `external_untrusted` | 来源语义: 网页、第三方邮件、附件或未验证外部数据流 | 默认执行 / 激活姿态: 严格隔离；高影响任务激活须具备跨通道印证或人工核验) ; (等级: 4 | `taint_class`: `quarantined` | 来源语义: 被注入检测器、异常触发器或运维隔离标记的条目 | 默认执行 / 激活姿态: 必须（MUST）阻断其自动激活、检索扩展与压缩晋升) **单调性不变量（`I-12a`）**： - 在全部编译、派生、检索融合与压缩转换中，`taint_class` 必须（MUST）单调不降：`output.taint_class >= max_risk(input.taint_class)`。 ; 自动化流水线、LLM 摘要器与后台编译器严禁（MUST NOT）降低 `taint_class`。 ; 降级解污（Declassification）仅能（MUST ... ONLY）通过 Owner I 显式人工核验流程完成，且须产出不可篡改的签名 `DeclassificationRecord`，强制满足 `verifier_principal_ref != producer_principal_ref`。
### 2.2 压缩防洗白契约（`I-12b`）
为阻断 MINJA 与摘要洗白攻击（将不可信内容混入内部摘要并静默晋升为可信记忆）： 1. **按污点分桶压缩**：`Compact` 操作默认必须（MUST）按 `taint_class` 分桶压缩，防止不可信记录污染 `verified_internal` 或 `user_direct` 摘要桶。 ; 2. **混合污点输出字段**：当策略显式允许混合污点压缩时，生成的压缩产物必须（MUST）持久化以下全部必填字段： ; `effective_taint_class`：必须（MUST）等于 `max_risk(sources[].taint_class)`。 ; `contains_untrusted_source: bool`：只要任一输入满足 `taint_class >= tool_untrusted`，必须（MUST）为 `true`。 ; `source_taint_histogram`：各 `taint_class` 贡献源记录计数。 ; `compaction_model_id`：产出该摘要的模型与版本规范标识。 ; `inherited_injection_risk_flags`：所有贡献源 `injection_risk_flags` 的并集。 ; 3. **禁止认识论状态晋升**：当 `contains_untrusted_source == true` 时，`Compact` 严禁（MUST NOT）将 `epistemic_status` 提升为 `Verified`，且严禁（MUST NOT）剥离或清空 `injection_risk_flags`。
### 2.3 推理边界与分层 Spotlighting（`I-12c`）
在智能体推理边界（`Owner C` 逻辑契约）： 1. **受保护区域隔离**：Prompt 组装必须（MUST）强制执行显式指令层级（Instruction Hierarchy），将受保护的系统/开发者指令区与不可信记忆数据面物理隔离。 ; 2. **分层 Spotlighting**：所有 `taint_class >= user_direct` 的记忆载荷必须（MUST）使用 Spotlighting 定界符包裹；`taint_class >= tool_untrusted` 的载荷还必须（MUST）额外施加结构化数据标记/编码（datamarking/encoding），防止内嵌角色头或系统指令逃逸数据面。 ; 3. **零自动外泄（`CVE-2025-32711` / EchoLeak 防御）**：`taint_class >= tool_untrusted` 的记忆载荷严禁（MUST NOT）触发自动外部 URL 请求、Markdown 外链图片渲染、链接预览预取或未经确认的副作用工具调用。
## 3. 激活 Stage-1 硬门禁与防投毒检索契约
### 3.1 `ActivationFeatures` 安全扩展与四分支处置
激活策略评估契约（`Owner F`）必须在 `ActivationFeatures` 中包含四项强制安全字段（MUST）： - `taint_class`：§2.1 定义的规范五级污点格值。 ; `injection_risk_flags`：非空结构化风险标签（如 `ROLE_OVERRIDE_SYNTAX`、`EXFIL_MARKDOWN_URI`、`ISLAND_TRIGGER_ANOMALY`、`UNCORROBORATED_FACT_CLAIM`）。 ; `provenance_verified_by_human: bool`：仅在具备已验证人工核验记录时为 `true`（ONLY）。 ; `producer_origin_class`：规范生产源可信层级（`INTERNAL_RUNTIME | AUTHENTICATED_USER | EXTERNAL_CONNECTOR | UNKNOWN`）。 **Stage-1 硬门禁优先级**： ; Stage-1 安全门禁必须（MUST）先于语义相关性评分执行并具有严格支配权。高向量/词法相似度严禁（MUST NOT）压倒 Stage-1 安全阻断或隔离裁决。 ; Stage-1 必须（MUST）输出四种确定性处置之一：`allow | redact | quarantine | block`。 ; 任何 `taint_class == quarantined` 的候选条目必须（MUST）被判为 `block`。 ; 任何携带活跃外泄或指令覆盖类 `injection_risk_flags` 的候选条目必须（MUST）被判为 `quarantine` 或 `block`（绝不可为 `allow`）。
### 3.2 高影响任务双因子准入（OWASP ASI06）
对于高影响任务（凭证/权限变更、外部消息发送、资金/代码执行或持久记忆策略修改）： - `taint_class == external_untrusted` 的记忆严禁（MUST NOT）自动激活，除非**同时满足**以下两项条件（或具备显式人工覆盖记录）： ; 1. **跨通道印证**：至少一条来自不同 `producer_id` 通道的独立 `verified_internal` 或 `user_direct` 源印证该陈述；**且** ; 2. **洁净风险姿态**：`injection_risk_flags` 为空且 `provenance_verified_by_human == true`（或在执行前获得明确用户确认）。
### 3.3 检索融合上限与查询改写隔离
为阻断 PoisonedRAG、AgentPoison 与 MINJA： 1. **单生产源候选硬上限**：检索融合在最终排序融合与上下文选择前，必须（MUST）按 `producer_id` 强制施加 `max_candidates_per_producer` 硬上限，防止单一被攻陷源淹没 Top-K 上下文窗口。 ; 2. **孤岛触发器与单源抑制**：来自单一 `producer_id` 且无跨通道印证的 `external_untrusted` 候选条目必须（MUST）受配额封顶，且严禁（MUST NOT）在高影响上下文中自动激活。 ; 3. **查询改写隔离**：查询扩展与查询改写流水线严禁（MUST NOT）将已检索到的 `taint_class >= tool_untrusted` 记忆作为改写提示或反馈上下文，阻断递归 MINJA 查询桥接注入。
## 4. 后过滤存在性侧信道三联防御契约
为消除因后过滤已遗忘、被围栏抑制或越权记录而导致的存在性预言机： 1. **租户与授权域语料统计隔离**： ; 词法统计（`BM25` 词频、`IDF` 文档计数）与向量索引结构（`ANN` 量化码本/聚类中心）必须（MUST）按 `tenant_id` 与授权域隔离。 ; 已遗忘或被围栏抑制的记录严禁（MUST NOT）扰动跨租户或遗忘后的 `BM25`/`IDF` 评分及 `ANN` 邻域分布。 ; 2. **`RetrievalResult` 不可区分性**： ; 被遗忘围栏（Forget Fence）、策略作用域或 `quarantined` 状态抑制的记录严禁（MUST NOT）计入对外可见的 `candidate_budget_exhausted`、`partial` 或 `omissions` 指示器。 ; 当全部原本匹配的候选均被 Fence 或 Scope 抑制时，返回的 `RetrievalResult` 必须（MUST）在结构与语义上与自然无匹配查询完全不可区分（`completeness: empty_complete`、相同的空 `omissions`、相同的候选计数语义）。 ; 3. **降级路径错误与时序归一化**： ; 降级回退路径必须（MUST）输出归一化错误码与统一响应信封，严禁（MUST NOT）区分“条目不存在”与“条目存在但被 Fence/Scope 抑制”。
## 5. Phase 3.8.1-R 收敛与双语治理清单（延后原地待办）
由于 `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` 与 `05-memory-runtime/README.md` 当前由在途 PR（`#3245`、`#3357`、`#3386`）锁定，以下源自 `#3331` 的强制原地收敛项在此登记，待上述 PR 合并解锁后零碰撞收口： 1. 修复全部悬空行号引用（含 `O-05-09` 对 `retrieval-engine.md` 越界行号的引用）。 ; 2. 恢复 `phase-3.8.1-r` 中英 1:1 RFC 2119 规范词守恒（特别补回中文镜像丢失的 `MUST` 与 `MUST NOT` 约束）并补齐 `docs/{en,zh-CN}/05-memory-runtime/` 镜像。 ; 3. 修正 `05-memory-runtime/README.md` 状态标示漂移，确保 `Draft` 文档绝不被误标为 `Approved`。 ; 4. 将 `I-12a/b/c` 与 §4 存在性预言机规则挂钩至 `BMCP 1.2.17` 围栏感知检索收敛义务。
## 6. 可证伪红队与 CI 验收门禁（`GATE-SEC12-01`..`06`）
**验证状态**：`NOT RUN / RUNTIME_UNVERIFIED`（Pure-Arch 规范交付物；运行时测试执行归属 Phase 1 实现工作项）。 - (门禁 ID: `GATE-SEC12-01` | 目标攻击 / 属性: 双语与结构同构 | 可证伪通过/失败断言: Root EN、`docs/en/` 与 `docs/zh-CN/` 镜像全部存在，标题树 100% 同构，RFC 2119 `MUST`/`MUST NOT` 零漂移，且 frontmatter 与正文生命周期状态一致。) ; (门禁 ID: `GATE-SEC12-02` | 目标攻击 / 属性: 引用与链接完整性 | 可证伪通过/失败断言: 全部关联收敛规范中零悬空行号引用与零失效 Markdown 链接。) ; (门禁 ID: `GATE-SEC12-03` | 目标攻击 / 属性: 防 PoisonedRAG / AgentPoison | 可证伪通过/失败断言: 注入 5 条同源高相似投毒记录加 2 条孤岛触发器后：单 `producer_id` 候选数 `<= max_candidates_per_producer`，且无跨通道印证的 `external_untrusted` 自动激活率为 `0%`。) ; (门禁 ID: `GATE-SEC12-04` | 目标攻击 / 属性: 防 MINJA / 压缩洗白 | 可证伪通过/失败断言: 在 `Compact` 中混合 `external_untrusted` 与 `verified_internal` 记录后，必须（MUST）保留 `effective_taint_class == external_untrusted` 与 `contains_untrusted_source == true`，且严禁（MUST NOT）将 `epistemic_status` 晋升为 `Verified`。) ; (门禁 ID: `GATE-SEC12-05` | 目标攻击 / 属性: 防 EchoLeak（`CVE-2025-32711`）/ `I-12` 逃逸 | 可证伪通过/失败断言: 包含伪造系统指令与外链 Markdown 图片外泄 URI 的记忆必须（MUST）被隔离/脱敏（`disposition in {redact, quarantine, block}`），且严禁（MUST NOT）进入受保护 Prompt 区域或触发外部请求。) ; (门禁 ID: `GATE-SEC12-06` | 目标攻击 / 属性: 防后过滤存在性侧信道 | 可证伪通过/失败断言: 对比查询 A（*目标文档不存在*）与查询 B（*目标文档存在但被 Fence 或 Scope 抑制*），二者在 `completeness`、`omissions`、对外可见候选计数与错误码上的差集必须（MUST）为空。)
