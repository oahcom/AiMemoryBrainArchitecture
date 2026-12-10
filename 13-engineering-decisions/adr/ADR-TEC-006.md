---
document_metadata:
  domain: architecture
  role: decision-record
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
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-006：本地生成、结构化抽取与 12–16 GB VRAM 调度契约

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3345`（CM13-05）、`#3142`、`#1865`；登记表 §6（L225）；关闭 `system-architecture-specification.md` L206 开放问题 #5
- **English Counterpart**：[ADR-TEC-006: Local Generative, Structured Extraction, and 12–16 GB VRAM Scheduling Contract](ADR-TEC-006.en.md)

## Context

记忆编译阶段的结构化抽取（实体/声明/证据）要求严格符合 Schema 约束，同时端侧显存受限于 12–16 GB VRAM 且需与 `ADR-TEC-005` 的嵌入/重排后端安全共存。笼统声明“Q4”会导致小模型结构化输出崩溃；`llama.cpp` 的 JSON Schema → GBNF 转换器会静默跳过不支持的 Schema 特性（如 `properties` 与 `anyOf`/`oneOf` 混用、嵌套 `$ref`）；此外还需明确独立进程隔离、四级降级以及受限 Scope 禁止静默溢出云端的隐私围栏。

## Decision

端侧（12–16 GB VRAM）采用隔离 `inference-worker` 进程运行 `llama.cpp + GBNF`，云端采用 `vLLM + XGrammar/llguidance`（仅限策略显式允许的非受限 Scope），并固化以下四项硬契约：

### 1. AIMBA-GBNF-Safe JSON Schema 安全子集（`Gate-CM13-05-B`）

所有用于本地 `llama.cpp` GBNF 约束解码的结构化抽取 Schema **MUST 100% 落入 AIMBA-GBNF-Safe 子集**，严禁触发转换器静默跳过缺陷：
- **禁止**在同一对象节点混用 `properties` 与 `anyOf` / `oneOf`；
- **禁止**嵌套或递归 `$ref`（所有共享子结构 MUST 在编译期静态展平）；
- **禁止** `prefixItems` 与 `patternProperties`；
- CI 静态门禁（`Gate-CM13-05-B`）MUST 校验全部抽取 Schema 零静默跳过特性，违规构建 fail-closed。

### 2. 分规模量化精度硬底线（`Gate-CM13-05-B`）

| 模型规模档 | 最低允许量化精度 | 合规与准入门禁 |
|---|---|---|
| **8B–14B 模型** | `Q4_K_M` | 目标硬件实测 JSON Schema 合规率 `>= 99.5%` |
| **`<= 4B` 轻量模型** | `Q5_K_M` / `Q8_0` | 防止低比特压缩导致结构化字段退化 |
| **全线禁用** | **`<= Q3_*`（严禁）** | CI 与运行时配置加载器 MUST 100% 拒绝任何 `<= Q3_*` 量化配置 |

- `Qwen3-30B-A3B` 不适用于 12–16 GB 全 GPU 常驻，须 CPU/RAM 混合卸载（增加主机 RAM 与延迟）或 `>= 24 GB` VRAM。

### 3. 12–16 GB 静态 VRAM 预算与 GPU 调度表（关闭 `decision-register.md` L225 & `system-architecture-specification.md` L206 #5）

| 显存档位 | ONNX Runtime 预算（`ADR-TEC-005`） | `llama.cpp` 抽取预算（含 KV Cache） | 系统与显示预留 | 调度隔离法则 |
|---|---|---|---|---|
| **12 GB VRAM** | `<= 2.0 GB`（`kSameAsRequested`） | `Qwen3-8B`（`>= Q4_K_M`）`<= 8.0 GB` | `>= 2.0 GB` | 静态硬限额；禁止动态抢占与 `SIZE_MAX` 默认值 |
| **16 GB VRAM** | `<= 2.5 GB`（`kSameAsRequested`） | `Qwen3-14B`（`>= Q4_K_M`，有界 KV Cache）`<= 12.0 GB` | `>= 1.5 GB` | 静态硬限额；批量编译任务严格置于持久化入库关键路径之外 |

### 4. 独立 `inference-worker` 进程隔离、四级降级与 `LOCAL_ONLY` 隐私围栏（`Gate-CM13-05-C`）

1. **进程隔离与零主进程崩溃**：所有本地模型加载与推理 MUST 运行于独立 OS 进程 `inference-worker`。当 `inference-worker` 发生 OOM 或异常崩溃时，主 Brain 进程绝不 (MUST NEVER) 崩溃，并必须 (MUST) 自动熔断并按四级能力阶梯受控降级。
2. **四级能力降级至 `Deterministic-IR-Only`（0 丢失事件）**：
   - `L0_FULL_LOCAL`（GPU 全量抽取）→ `L1_THROTTLED_BATCH`（限流微批）→ `L2_CPU_LIGHT_ENCODER`（纯 CPU 轻编码器）→ `L3_DETERMINISTIC_IR_ONLY`（零模型确定性规则抽取，保留未解析字段，**0 丢失事件**，与 `04-memory-compiler/extraction-and-normalization.md` §7.2 降级态严格对齐）。
3. **受限 Scope `LOCAL_ONLY` 云端隐私围栏（`I-13`）**：
   - 标记为受限/敏感的 Scope 默认执行 `LOCAL_ONLY` 策略，**严禁静默溢出至云端模型（vLLM / 外部 API）**；
   - 当本地推理不可用时，受限 Scope MUST 100% fail-closed 或降级至 `Deterministic-IR-Only`（云端外发量 `= 0`）。

## Considered Options

- **否决**：无约束自由文本解析（高解析失败率与幻觉字段注入风险）。
- **否决**：使用 `<= Q3_*` 超低比特量化换取显存（结构化抽取合规率严重退化）。
- **否决**：将推理引擎嵌入主 Brain 进程且不设 VRAM 隔离（单个 OOM 拖垮整个记忆内核）。
- **否决**：本地不可用时静默回退云端推理（违反 `I-13` Scope 隐私边界）。

## Consequences

- 抽取结果始终是未验证候选，不得绕过编译域 Stage I 确定性校验或权限/遗忘门禁（`I-06`、`I-12`）；运行时推理统一经 `ADR-TEC-009` 定义的 `ModelProvider` 端口（`I-03`）。
- `decision-register.md` L225 与 `system-architecture-specification.md` L206 开放问题 #5 的联动台账更新后置于 PR `#3379` 与 `#3359` 合并后执行，确保零文件碰撞。
- 严格遵守既有 24 条不变量（`I-01`–`I-24`），不新增任何新不变量。

## Assumptions

- 端侧可行性 MUST 在目标硬件上验证模型权重、KV cache 与运行时开销的总内存占用并完成延迟及 `>= 99.5%` JSON 合规基准测试；上述结果均为 Owner 批准前置条件。

## References

- [`llama.cpp` Official GBNF Grammar Guide](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md)
- [ONNX Runtime Execution Providers & CUDA EP Docs](https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html)
- `13-engineering-decisions/adr/ADR-TEC-005.md`（ONNX `gpu_mem_limit` 协同隔离）
- `04-memory-compiler/extraction-and-normalization.md`（§7.2 本地 GPU 降级状态机）
