---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "memory-runtime normative contract: embedding-and-reranker-inference-backend-contract"
    canonical_scope_id: "memory-runtime/embedding-and-reranker-inference-backend-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "embedding-and-reranker-inference-backend-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/embedding-and-reranker-inference-backend-contract.md"
---
# Embedding 与 Reranker 推理后端契约（ONNX Runtime 执行提供者分层、数值漂移容差与确定性 RRF 回退）
- <!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/embedding-and-reranker-inference-backend-contract.md](../../../05-memory-runtime/embedding-and-reranker-inference-backend-contract.md)
- Source revision: 7e27138b27cc6622c9a3c128557e5c70c8834df9
## 1. 范围、权威与零重叠边界
- 本规范契约在 `Owner F`（Memory Runtime）主责下闭环 `Wave SR23-03`（`#3602`），由 `Owner A`（System Architecture / Release Governance）、`Owner E`（Memory Compiler）、`Owner G`（Storage / Context）、`Owner H`（BMCP Protocol）与 `Owner I`（Security / Auth / Isolation）联合会签。契约严格绑定不变量 `I-22`（所有未实测数值阈值显式标注 `[TO_VALIDATE]`）、`I-23` 与 `I-24`（1:1 双语对等）。
### 1.1 规范锚点与 Stage-2 回链计划
- **ADR 与运行时锚点**：；`13-engineering-decisions/decision-register.md`（L224，`ADR-TEC-005`：`CANDIDATE` Embedding/Reranker 推理后端，Reranker 此前尚无独立规范）以及 `13-engineering-decisions/adr/ADR-TEC-005.md`（与 `ADR-TEC-009` 对齐的 `ModelProvider` 端口边界）。；`05-memory-runtime/retrieval-engine.md`（L141：`GPU optional for embedding/reranking and never required for default Recall`；§15 可观测性非泄露约束；§17 检索抑制检查点）。；**两阶段零冲突演进**：；**Stage 1（本契约）**：独立新增规范源文档及其 1:1 `docs/en/` 与 `docs/zh-CN/` 双语镜像，零 `crates/**` 与零 CI 脚本改动。；**Stage 2（待重叠在途 PR 合入后的最小回链）**：在 `13-engineering-decisions/decision-register.md`（`ADR-TEC-005`）与 `05-memory-runtime/retrieval-engine.md`（L141）补齐最小反链指针。
### 1.2 显式零重叠委托边界
- **端侧生成式 GPU 准入（`SR22-04`，`#3527`）**：12–16 GB VRAM 生成式模型 GPU 准入、抢占与设备级 VRAM 预算预留完全归属 `SR22-04 (#3527)`。本契约仅消费已授予的可选加速能力，MUST NOT 绕过 `SR22-04` VRAM 准入。；**推理子进程 OS/Seccomp 隔离（`SEC19-05`，`#3585`）**：推理工作子进程的操作系统级沙箱、seccomp 过滤与权限边界完全归属 `SEC19-05 (#3585)`。本契约专攻会话内 ONNX Runtime 执行提供者（EP）分层降级、内存池硬上限、跨硬件数值漂移容差、模型/Tokenizer 摘要锁定以及 Reranker 有界延迟与确定性 RRF 回退。
## 2. `InferenceExecutionProviderHierarchyContractV1`
### 2.1 字段级契约模式
- `contract_version` | 类型=`string` | 规范要求=MUST 等于 `"InferenceExecutionProviderHierarchyContractV1"`。；`ordered_ep_chain` | 类型=`list<EpProfile>` | 规范要求=有序偏好链（如 `CUDA_FP16 -> DirectML_FP16 -> CoreML_FP16 -> CPU_FP32`）。MUST 以 `CPU_*` 配置（`CPU_FP32` 或已校验的 `CPU_QINT8`）兜底。；`allow_cpu_fp16_or_bf16` | 类型=`bool` | 规范要求=MUST 为 `false`。严禁在 CPU 执行路径上运行 `FP16` 或 `BF16` 算子。；`directml_max_concurrent_runs_per_session` | 类型=`u32` | 规范要求=MUST 等于 `1`。DirectML 会话 MUST 通过单会话门控串行化 `Run()` 调用；并发进入 MUST 在进入 ORT 前 fail-closed 返回 `ERR_INF_BE_DML_CONCURRENCY_VIOLATION`。；`cpu_arena_extend_strategy` | 类型=`enum` | 规范要求=MUST 等于 `kSameAsRequested`。明令禁止默认 `SIZE_MAX` 与 `kNextPowerOfTwo` 内存池扩展策略。；`enable_arena_shrinkage_after_run` | 类型=`bool` | 规范要求=共享 CPU 分配器 MUST 为 `true`，以在每次推理后回收突发微批内存。；`cpu_arena_max_bytes` | 类型=`u64` | 规范要求=共享 CPU 内存池硬上限：`512 MiB [TO_VALIDATE]`。超限 MUST 中止当次调用并返回 `ERR_INF_BE_ARENA_CAP_EXCEEDED`。；`ep_circuit_breaker.failure_threshold` | 类型=`u32` | 规范要求=触发 EP 熔断器打开的连续初始化或运行失败次数（`3 [TO_VALIDATE]`）。；`ep_circuit_breaker.cooldown_ms` | 类型=`u64` | 规范要求=熔断打开后进入半开探测前的冷却时长：`60000 ms [TO_VALIDATE]`。；`graph_optimization_level` | 类型=`enum` | 规范要求=按 EP 配置锁定的确定性 ONNX Runtime 图优化级别（MUST NOT 破坏数值漂移合规性）。
### 2.2 分层降级链与熔断语义
- **零 GPU Recall 保障**：默认 Recall MUST NOT 强依赖 GPU。无可用加速器、加速 EP 初始化失败（`ERR_INF_BE_EP_INIT_FAILED`）、启动数值漂移校验失败（`ERR_INF_BE_NUMERIC_DRIFT_VIOLATION`）或熔断器打开时，后端 MUST 确定性顺序降级至 `ordered_ep_chain` 下一项，直至末端 `CPU_*` 提供者。；**熔断状态机**：每个非 CPU EP 维护独立三态熔断器（`CLOSED -> OPEN -> HALF_OPEN -> CLOSED`）：；`CLOSED -> OPEN`：连续初始化或执行失败达到 `failure_threshold` 时触发。；`OPEN`：在 `cooldown_ms`（`60000 ms [TO_VALIDATE]`）结束前零阻塞跳过该 EP，直接路由至 `ordered_ep_chain` 下一项。；`OPEN -> HALF_OPEN`：冷却结束后执行单次有界探测；成功则复位为 `CLOSED`，失败则重新进入 `OPEN` 一个冷却周期。；**全链耗尽**：仅当 `ordered_ep_chain` 全部项（含末端 `CPU_*`）均不可用时，后端才返回 `ERR_INF_BE_EP_ALL_UNAVAILABLE`。
## 3. `EmbeddingNumericDriftAndArtifactPinContractV1`
### 3.1 字段级契约模式
- `contract_version` | 类型=`string` | 规范要求=MUST 等于 `"EmbeddingNumericDriftAndArtifactPinContractV1"`。；`embedding_space_id` | 类型=`string` | 规范要求=权威向量空间标识，格式为 `<family>:<dim>:<norm>:<sha256_prefix16>`（规范产物清单 SHA-256 的 16 位小写十六进制前缀）。；`artifact_manifest` | 类型=`list<ArtifactDigest>` | 规范要求=完整 SHA-256 摘要集合，联合锁定：(1) ONNX 模型图（`.onnx`）、(2) 外部权重分片（`.onnx.data`，若存在）、(3) `tokenizer.json`、(4) `tokenizer_config.json` 与 (5) pooling 及 prompt/指令模板配置。；`golden_baseline_ep` | 类型=`enum` | 规范要求=MUST 等于 `CPU_FP32`（确定性黄金参考基线）。；`fp16_drift_bounds` | 类型=`DriftBounds` | 规范要求=`max_cosine_delta_p99 <= 1e-3 [TO_VALIDATE]`、`min_top10_jaccard >= 0.95 [TO_VALIDATE]`、`nan_or_inf_tolerance: 0`。；`qint8_drift_bounds` | 类型=`DriftBounds` | 规范要求=`max_cosine_delta_p99 <= 1.5e-2 [TO_VALIDATE]`、`min_top10_jaccard >= 0.90 [TO_VALIDATE]`、`nan_or_inf_tolerance: 0`。；`startup_hash_verification` | 类型=`enum` | 规范要求=MUST 等于 `FAIL_CLOSED_ON_MISMATCH`。；`query_space_guard` | 类型=`enum` | 规范要求=MUST 等于 `EXACT_SPACE_ID_MATCH`。
### 3.2 产物摘要锁定与空间标识隔离
- **规范清单哈希校验**：模型加载时，后端 MUST 按规范字典序路径计算 `artifact_manifest` 全部文件（模型图、外部权重、`tokenizer.json`、`tokenizer_config.json` 与 pooling/prompt 模板定义）的 SHA-256 摘要及复合 `sha256_prefix16` 并与锁定清单比对。任一文件缺失或单字节篡改 MUST 在启动即 fail-closed 返回 `ERR_INF_BE_ARTIFACT_HASH_MISMATCH`。；**向量空间边界**：每个稠密向量索引分区 MUST 持久化其 `embedding_space_id`。执行 ANN 检索或写入派生向量前，运行时 MUST 校验 `query.embedding_space_id == partition.embedding_space_id`。不匹配时 MUST fail-closed 返回 `ERR_INF_BE_SPACE_ID_MISMATCH`，MUST NOT 跨空间混算相似度；模型或 Tokenizer 升级须依据 `ADR-TEC-005` 触发受控索引重建。；**跨硬件数值漂移校验（`I-22`）**：以确定性 `CPU_FP32` 在固定多语言黄金语料上的输出为基线，任何候选加速或量化 EP（`FP16`、`QINT8`）MUST 满足对应的 `max_cosine_delta_p99`、`min_top10_jaccard` 与 `nan_or_inf_tolerance: 0` 断言。任一越界 MUST 拒绝该 EP 并返回 `ERR_INF_BE_NUMERIC_DRIFT_VIOLATION`，回落至下一合规 EP（`CPU_FP32`）。
## 4. `RerankerBoundedLatencyAndFallbackContractV1`
### 4.1 字段级契约模式
- `contract_version` | 类型=`string` | 规范要求=MUST 等于 `"RerankerBoundedLatencyAndFallbackContractV1"`。；`max_candidates_cpu` | 类型=`u32` | 规范要求=CPU 路径 Cross-Encoder 候选硬上限：`20 [TO_VALIDATE]`。；`max_candidates_gpu` | 类型=`u32` | 规范要求=GPU 路径 Cross-Encoder 候选硬上限：`50 [TO_VALIDATE]`。；`max_pair_tokens` | 类型=`u32` | 规范要求=单组 `(query, candidate)` 对 Token 硬上限：`512 [TO_VALIDATE]`。严禁静态填充至 `8192`；MUST 仅对当前微批做 `<= max_pair_tokens` 的动态填充。；`deadline_ms_gpu` | 类型=`u64` | 规范要求=GPU 路径端到端重排墙钟预算：`120 ms [TO_VALIDATE]`。；`deadline_ms_cpu` | 类型=`u64` | 规范要求=CPU 路径端到端重排墙钟预算：`250 ms [TO_VALIDATE]`。；`timeout_oom_policy` | 类型=`enum` | 规范要求=MUST 等于 `DISCARD_PARTIAL_AND_USE_FULL_RRF`。；`rrf_k` | 类型=`u32` | 规范要求=确定性倒数排名融合（RRF）常数：`60`。；`tie_break_order` | 类型=`list<string>` | 规范要求=确定性全序平局打破规则：`["rrf_score DESC", "lexical_rank ASC", "dense_rank ASC", "memory_id ASC", "memory_version ASC"]`。；`rerank_disposition` | 类型=`enum` | 规范要求=必须向调用方透出的状态枚举：`APPLIED_FULL`、`FALLBACK_RRF_TIMEOUT`、`FALLBACK_RRF_OOM_OR_ARENA_CAP` 或 `SKIPPED_BY_POLICY`。
### 4.2 有界延迟、确定性 RRF 回退与安全检查点
- **禁止局部重排混排**：当 Cross-Encoder 超出 `deadline_ms`（`ERR_INF_BE_RERANK_TIMEOUT`）或触发 OOM / `cpu_arena_max_bytes`（`ERR_INF_BE_ARENA_CAP_EXCEEDED`）时，运行时 MUST 执行 `DISCARD_PARTIAL_AND_USE_FULL_RRF`：丢弃全部局部 Cross-Encoder 打分、零阻塞取消在途推理，并返回完整候选集的确定性 RRF 排序：；$$\text{RRF}(d) = \sum_{c \in C} \frac{1}{k + \text{rank}_c(d)}, \quad k = 60$$；平局严格按 `tie_break_order` 打破。；**显式处置状态透出**：每次涉及重排阶段的 Recall 响应 MUST 透出 `rerank_disposition`，确保上游调用方（`Owner G` / `Owner H`）与可观测链路能够清晰区分完整重排（`APPLIED_FULL`）、超时回退（`FALLBACK_RRF_TIMEOUT`）、内存/池上限回退（`FALLBACK_RRF_OOM_OR_ARENA_CAP`）或策略跳过（`SKIPPED_BY_POLICY`）。；**抑制与权威检查点（`retrieval-engine.md` §17）**：Reranker MUST 仅接收经预鉴权且规范有效的候选集。若重排期间 `Owner I` `PermissionEpoch` 或 `Owner D` `ForgetFenceGeneration` / `ForgetFenceCursor` 推进，MUST 丢弃在途打分并在交接前重新校验候选权限与围栏。
## 5. 显式错误码分类
- `ERR_INF_BE_EP_INIT_FAILED` | 触发条件=ONNX Runtime 执行提供者会话创建或注册失败。 | 强制处置=计入 EP 熔断器；确定性降级至 `ordered_ep_chain` 下一项（末端为 `CPU_*`）。；`ERR_INF_BE_EP_ALL_UNAVAILABLE` | 触发条件=`ordered_ep_chain` 全部项（含末端 `CPU_*`）初始化或执行均失败。 | 强制处置=稠密检索/重排路径 fail-closed；返回强类型错误且不致使宿主进程崩溃。；`ERR_INF_BE_ARENA_CAP_EXCEEDED` | 触发条件=共享 CPU 分配器或推理缓冲超出 `cpu_arena_max_bytes`（`512 MiB [TO_VALIDATE]`）。 | 强制处置=中止运行并收缩内存池；Reranker 场景执行 `DISCARD_PARTIAL_AND_USE_FULL_RRF` 并标记 `FALLBACK_RRF_OOM_OR_ARENA_CAP`。；`ERR_INF_BE_NUMERIC_DRIFT_VIOLATION` | 触发条件=候选 EP 超出 `max_cosine_delta_p99`、`min_top10_jaccard` 或产出任何 NaN/Inf（`nan_or_inf_tolerance: 0`）。 | 强制处置=从活动链剔除该 EP；回落至下一合规 EP（`CPU_FP32`）。；`ERR_INF_BE_ARTIFACT_HASH_MISMATCH` | 触发条件=模型、外部权重、Tokenizer 或 pooling/prompt 模板清单存在 SHA-256 不匹配或文件缺失。 | 强制处置=启动即 fail-closed；拒绝加载模型或对外服务。；`ERR_INF_BE_SPACE_ID_MISMATCH` | 触发条件=查询 `embedding_space_id` 与目标向量分区 `embedding_space_id` 不一致。 | 强制处置=fail-closed；严禁跨空间检索并标记分区等待受控重建。；`ERR_INF_BE_RERANK_TIMEOUT` | 触发条件=Cross-Encoder 墙钟耗时超出 `deadline_ms_gpu` 或 `deadline_ms_cpu`。 | 强制处置=取消并丢弃局部打分；返回完整确定性 RRF（`k = 60`）并标记 `FALLBACK_RRF_TIMEOUT`。；`ERR_INF_BE_DML_CONCURRENCY_VIOLATION` | 触发条件=对同一 DirectML 会话发起并发 `Run()`（违反 `max_concurrent_runs_per_session: 1`）。 | 强制处置=在进入 ORT 前于会话并发门控 fail-closed；串行化或触发 DirectML 熔断。
## 6. 可观测性与非泄露约束
- 推理后端 MUST 输出结构化遥测，涵盖：活动 EP 名称、EP 降级切换与熔断器状态、CPU 内存池峰值字节与运行后收缩事件、`embedding_space_id`、`rerank_disposition` 计数以及阶段延迟直方图。依据 `05-memory-runtime/retrieval-engine.md` §15，常规日志与指标 MUST NOT 记录原始查询文本、原始文档载荷或未授权候选计数。
## 7. 可证伪一致性验证门禁（`GATE-SR23-03-01..06`）
- `GATE-SR23-03-01` | 故障注入 / 测试场景=在无 GPU 环境及向 CUDA/DirectML/CoreML 注入 EP 初始化失败场景运行 Recall。 | 可证伪通过准则=后端确定性回落至 `CPU_*`；Recall 功能零中断；记录 `ERR_INF_BE_EP_INIT_FAILED` 并更新熔断器状态。 | 绑定不变量 / 错误码=`ERR_INF_BE_EP_INIT_FAILED`、`retrieval-engine.md` L141；`GATE-SR23-03-02` | 故障注入 / 测试场景=篡改任一锁定文件（`.onnx`、外部权重、`tokenizer.json`、`tokenizer_config.json` 或 pooling/prompt 模板）的任意 1 字节。 | 可证伪通过准则=启动校验立即 fail-closed 返回 `ERR_INF_BE_ARTIFACT_HASH_MISMATCH`；跨空间查询返回 `ERR_INF_BE_SPACE_ID_MISMATCH`。 | 绑定不变量 / 错误码=`ERR_INF_BE_ARTIFACT_HASH_MISMATCH`、`ERR_INF_BE_SPACE_ID_MISMATCH`；`GATE-SR23-03-03` | 故障注入 / 测试场景=在固定黄金语料上将候选 `FP16`/`QINT8` EP 与确定性 `CPU_FP32` 基线对拍，并注入人工漂移与 NaN/Inf。 | 可证伪通过准则=合规 EP 满足 `max_cosine_delta_p99`、`min_top10_jaccard` 与 `nan_or_inf_tolerance == 0`；注入越界时触发 `ERR_INF_BE_NUMERIC_DRIFT_VIOLATION` 并降级。 | 绑定不变量 / 错误码=`I-22`、`ERR_INF_BE_NUMERIC_DRIFT_VIOLATION`；`GATE-SR23-03-04` | 故障注入 / 测试场景=对共享 CPU 分配器执行突发大批量压测，并对 DirectML 会话并发注入 `Run()`。 | 可证伪通过准则=`kSameAsRequested` + `enable_arena_shrinkage_after_run: true` 将峰值内存控制在 `<= cpu_arena_max_bytes`（超限返回 `ERR_INF_BE_ARENA_CAP_EXCEEDED`）；DirectML 并发调用返回 `ERR_INF_BE_DML_CONCURRENCY_VIOLATION`。 | 绑定不变量 / 错误码=`I-22`、`ERR_INF_BE_ARENA_CAP_EXCEEDED`、`ERR_INF_BE_DML_CONCURRENCY_VIOLATION`；`GATE-SR23-03-05` | 故障注入 / 测试场景=注入超过 `deadline_ms` 的 Reranker 延迟及批内模拟 OOM / 内存池超限。 | 可证伪通过准则=局部 Cross-Encoder 打分被丢弃；Recall 零阻塞回退完整确定性 RRF（`k = 60` + `tie_break_order`）并准确返回 `rerank_disposition`（`FALLBACK_RRF_TIMEOUT` / `FALLBACK_RRF_OOM_OR_ARENA_CAP`）。 | 绑定不变量 / 错误码=`ERR_INF_BE_RERANK_TIMEOUT`、`ERR_INF_BE_ARENA_CAP_EXCEEDED`；`GATE-SR23-03-06` | 故障注入 / 测试场景=对规范源文档、`docs/en/` 与 `docs/zh-CN/` 运行双语对等与源修订指针校验。 | 可证伪通过准则=`check_bilingual_docs.py` 与 `check_source_revision_pointers.py` 100% 通过且 blob SHA 完全对齐。 | 绑定不变量 / 错误码=`I-23`、`I-24`
## 8. 一手外部参考
- ONNX Runtime Execution Providers：[总览](https://onnxruntime.ai/docs/execution-providers/)、[CUDA EP](https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html)、[DirectML EP](https://onnxruntime.ai/docs/execution-providers/DirectML-ExecutionProvider.html)、[CoreML EP](https://onnxruntime.ai/docs/execution-providers/CoreML-ExecutionProvider.html)；ONNX Runtime 图优化与内存池 API：[Graph Optimizations](https://onnxruntime.ai/docs/performance/model-optimizations/graph-optimizations.html)、[Python/C++ API Summary](https://onnxruntime.ai/docs/api/python/api_summary.html)；Sentence-Transformers Cross-Encoder 效率：[Cross-Encoder Usage & Efficiency](https://sbert.net/docs/cross_encoder/usage/efficiency.html)；Hugging Face 嵌入量化：[Binary & Scalar Embedding Quantization](https://huggingface.co/blog/embedding-quantization)；Listwise 重排参考：[jina-reranker-v3: Last but Not Late Interaction for Listwise Document Reranking (arXiv:2509.25085)](https://arxiv.org/abs/2509.25085)
