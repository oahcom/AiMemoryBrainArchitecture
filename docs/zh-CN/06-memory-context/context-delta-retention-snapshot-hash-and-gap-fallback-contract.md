---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md"
    en: "docs/en/06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md"
---

# 上下文增量留存、快照哈希与断层回退契约（CM18-05）

- 源规范：[`06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md`](../../../06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md)
- 源版本： ef7dec5444fe742d25e0d62f05f9517a782738e5
## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3660`（`CM18-05`、`DF-03`、`MG-OPEN-04`，Owner G）。
- **Stage 1 范围**：定义上下文增量留存窗口、断层触发全量快照回退、规范快照哈希毕业标准（`aimba-ctx-snap-sha256-jcs-v1`）以及持久化应用审计台账的独立规范契约。
- **显式非重叠边界**：压缩与写者竞争归口 `CM16-04 (#3493)`；离线重连编排归口 `CM17-06 (#3542)`；JCS 规范化与 `PG6-03 (#3630)` 对齐。
- **Stage 2 边界**：重叠工作合入后，仅从 `06-memory-context/context-versioning.md`、`06-memory-context/README.md` 和 `01-system-architecture/data-flows.md` 添加最小反向链接；Stage 1 不修改这些文件。
- **架构红线**：不修改 `crates/**`，严格遵循 `I-01..I-24`。
- **约束不变量**：`I-07`、`I-08`、`I-09`、`I-10`、`I-17`、`I-18`、`I-20`、`I-22`、`I-23`、`I-24`。
- **校准规则**：所有未校准留存计数、时间窗口、比例、预算与黄金向量数量均标注 `[TO_VALIDATE]`。

## 2. ContextDeltaRetentionAndGapFallbackContractV1
1. **留存与追赶边界**：
   - `min_retained_delta_count: 64 [TO_VALIDATE]`、`max_retained_delta_count: 1024 [TO_VALIDATE]`。
   - `min_retention_horizon_seconds: 900 [TO_VALIDATE]`、`max_retention_horizon_seconds: 86400 [TO_VALIDATE]`。
   - `max_delta_chain_len_for_catchup: 128 [TO_VALIDATE]`、`max_cumulative_delta_to_snapshot_bytes_ratio: 0.75 [TO_VALIDATE]`。
   - **Phase 1 规范性生效阈值优先级（`#4109` C-05）**：Phase 1 规范性生效回退谓词、确定性优先级以及三维 Delta 留存窗口（`100 entries`、`24 hours`、`max(4 * full_snapshot_bytes, 16 MiB)`，以最先触发的上限为准；`ForgetFence` 立即截断）均以 `06-memory-context/context-versioning.md` §7（§7.1：`C_fence | C_integrity | C_schema | C_span(>50) | C_bytes(>=0.70) | C_replay(>50ms)`）为准。本契约（及 §8 Schema）中的 `max_retained_delta_count: 1024 [TO_VALIDATE]`、`max_delta_chain_len_for_catchup: 128 [TO_VALIDATE]` 与 `max_cumulative_delta_to_snapshot_bytes_ratio: 0.75 [TO_VALIDATE]` 仅为待校准保守上界，不得放宽主合同 `06-memory-context/context-versioning.md` §7 的任何生效谓词、回退阈值或留存上限（包括 `100` 条上限）。
   - `max_fallback_retry_budget: 3 [TO_VALIDATE]`、`bookmark_emit_interval_seconds: 60 [TO_VALIDATE]`。
2. **严格连续性与 Fail-Closed 断层处理**：
   - `strict_contiguous_version_check: true`；`silent_applied_advance_on_gap: false`（严禁）。
   - 非连续版本必须以 `ERR_CTX_VER_GAP_DETECTED` 失败；已超出留存窗口并被压缩的请求范围必须以 `ERR_CTX_VER_GAP_COMPACTED` 失败。两种情况均不得推进 `Applied`。
   - 当触发主合同 `06-memory-context/context-versioning.md` §7 的任意 Phase 1 生效回退谓词（`C_fence`、`C_integrity`、`C_schema`、`C_span > 50`、`C_bytes >= 0.70` 或 `C_replay > 50ms`），或超过待校准保守上界 `max_delta_chain_len_for_catchup` / `max_cumulative_delta_to_snapshot_bytes_ratio` 时，追赶必须切换为全量快照。重试次数不得超过 `max_fallback_retry_budget`；耗尽时以 `ERR_CTX_VER_FALLBACK_BUDGET_EXHAUSTED` 失败。
   - 回退快照必须依据权威当前 `active_forget_fence_epoch` 重新投影。`forget_fence_epoch` 是具备作用域的类型化游标元组（`fence_scope_key`、`generation`、`target_set_digest`），不是全局计数器。作用域/目标集不匹配，或同一作用域内代数较低，必须以 `ERR_CTX_VER_FENCE_STALE` 拒绝；严禁复用围栏更新前的缓存快照。只有 `fence_scope_key` 与目标集摘要完全相同时才允许比较代数。
   - 只有在所选增量链或回退快照通过哈希/围栏校验，且审计台账记录已持久化 fsync 后，才允许推进 `Applied`。

## 3. ContextSnapshotHashCanonicalizationGraduationV1
1. **规范哈希算法（`aimba-ctx-snap-sha256-jcs-v1`）**：
   - `algorithm_id: "aimba-ctx-snap-sha256-jcs-v1"`；算法标识符属于版本化契约封套，不得依赖隐式实现默认值。
   - **SSOT-2 分层职责分离裁决（`Issue #4243`）**：`aimba-ctx-snap-sha256-jcs-v1` 严格限定为 **跨运行时增量回退与遗忘围栏投影摘要（`CANDIDATE / NON-GRADUATED`，直至 `GRAD-01..05` 全部通过）**，仅用于 CM18-05 增量回退与 `applied_snapshot_hash` 台账围栏绑定。本算法不替代、不取代、亦不作为 Phase 1 冻结的 Local-First MVCC 快照完整性摘要 `ContextSnapshotCanonicalization-V1`（`06-memory-context/context-versioning.md` §14.7.1，31 槽位二进制帧、819 字节测试向量 `2c4c3b70f418555d8a3671d7ce0e065c3fac4e4274f0a8c41770f4eb08a27c7a`，其遗忘围栏由 `ContextReadFence.forget_fence_cursor` 独立承载）的别名。跨 profile 比较或替换必须（MUST）Fail-Closed 拒绝（`ERR_CTX_VER_CANONICAL_INVALID` / `UnknownProfile`），且规范摘要输入严禁隐式 Unicode 规范化（NFC/NFD/NFKC/NFKD）。
   - 哈希输入必须是 RFC 7493 I-JSON 投影经 RFC 8785 JCS 序列化所得的 UTF-8 字节；摘要算法必须为 SHA-256。投影 Schema 嵌入于 §8。
   - 精确包含集合：`schema_version`、`tenant_scope_id`、`context_scope_id`、`context_version`、`forget_fence_epoch`、`compiled_segments`、`active_tombstone_refs`、`policy_binding_digest`。其中 `forget_fence_epoch` 是作用域绑定元组（`fence_scope_key`、`generation`、`target_set_digest`）；只有作用域及目标集摘要完全相同时才可比较其代数。每个包含字段均具有语义意义，且必须影响规范字节。
   - 精确排除集合：`generated_at_utc`、`transport_trace_id`、`request_correlation_id`、`producer_node_id`、`transport_encoding_hint`、`local_cache_ttl_seconds`。排除字段不得影响摘要。
   - 必须拒绝 `NaN`、`Inf`、`-0.0`、孤立 UTF-16 代理项，以及未编码为规范十进制字符串且超出 `±(2^53-1)` 的整数；非法输入以 `ERR_CTX_VER_CANONICAL_INVALID` 失败，不得归一化或强制转换。
2. **毕业准入（`GRAD-01..05`）**：
   - `GRAD-01`：投影 Schema 及包含/排除集合冻结并版本化。
   - `GRAD-02`：记录至少 `24 [TO_VALIDATE]` 组正向与负向黄金向量，并保存规范字节及预期 SHA-256 摘要。
   - `GRAD-03`：至少两种独立运行时实现对每组黄金向量产生逐字节一致的规范输出及相同摘要。
   - `GRAD-04`：在 `fence_scope_key` 与 `target_set_digest` 完全相同的前提下，仅将 `forget_fence_epoch.generation` 加一必须改变摘要；仅修改排除字段不得改变摘要。严禁跨作用域执行代数运算或比较。
   - `GRAD-05`：Owner G 以及 Owner B、D、H、I 的独立会签必须绑定冻结 Schema 与向量集摘要。五项全部通过前，该算法均未毕业，不得宣称具备跨运行时规范符合性。

## 4. DurableAppliedAuditLedgerContractV1
1. **落盘先于确认**：
   - 强制 `FSYNC_BEFORE_APPLIED_ACK`：追加完整台账记录，对记录及所需目录/元数据边界执行 fsync，然后才能推进持久化 Applied 水位或发出 ACK。
   - 追加、fsync、摘要链或恢复校验任一失败，都必须以 `ERR_CTX_VER_LEDGER_PERSIST_FAILED` Fail-Closed；不得 ACK，也不得推进 Applied。
   - `min_audit_retention_days: 30 [TO_VALIDATE]`；记录仅追加，序列号严格递增。
2. **哈希链台账与协议诚实性**：
   - 每条记录必须包含 `ledger_seq`、`record_id`、`tenant_scope_id`、`context_scope_id`、`adapter_instance_id`、`previous_applied_version`、`applied_version`、`apply_mode`（`DELTA_CHAIN | FULL_SNAPSHOT_FALLBACK | BOOKMARK_ADVANCE`）、`applied_snapshot_hash`、同一类型化作用域绑定的 `forget_fence_epoch` 元组、`prev_record_digest` 和 `record_digest`。
   - `record_digest` 必须覆盖包含 `prev_record_digest` 的规范记录体；首条记录使用明确规定的创世前驱摘要。链路断裂、序列号重复或摘要无效时，必须隔离台账并禁止推进水位。
   - 恢复过程仅可在校验所有完整前序记录及其哈希链后截断不完整的末尾追加；不得跳过损坏的完整记录，也不得根据内存状态推断 Applied 水位。
   - 遵循 `I-10` 与 `I-18`：台账仅证明协议层应用状态，不宣称未经验证的下游模型遵从性。

## 5. 规范错误码
- `ERR_CTX_VER_GAP_DETECTED`：增量应用阶段检测到非连续 `context_version`。
- `ERR_CTX_VER_GAP_COMPACTED`：请求增量范围已超出留存窗口并被压缩。
- `ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED`：增量链长度或字节比超出回退阈值。
- `ERR_CTX_VER_HASH_MISMATCH`：重算的 `aimba-ctx-snap-sha256-jcs-v1` 与声明 `snapshot_hash` 不一致。
- `ERR_CTX_VER_CANONICAL_INVALID`：快照违反 RFC 7493 / RFC 8785（`-0.0`/`NaN`/`Inf`/代理项）。
- `ERR_CTX_VER_FENCE_STALE`：快照或增量携带不匹配的围栏作用域/目标集摘要，或在完全相同作用域内低于权威 `active_forget_fence_epoch` 的代数。
- `ERR_CTX_VER_LEDGER_PERSIST_FAILED`：`FSYNC_BEFORE_APPLIED_ACK` 台账持久化失败。
- `ERR_CTX_VER_FALLBACK_BUDGET_EXHAUSTED`：快照回退重试超出 `max_fallback_retry_budget`。

## 6. 验证门禁
- `GATE-CM18-05-01`：版本断号与已压缩历史必须产生 `ERR_CTX_VER_GAP_DETECTED` / `ERR_CTX_VER_GAP_COMPACTED`；`Applied` 不得静默推进（I-09/I-17），并强制留存边界。
- `GATE-CM18-05-02`：围栏作用域/目标集摘要不匹配，或同一作用域内代数较低的缓存快照必须产生 `ERR_CTX_VER_FENCE_STALE`（I-20）；不得跨作用域进行数值比较。
- `GATE-CM18-05-03`：包含/排除字段准确，拒绝包括 `-0.0` 在内的 I-JSON/JCS 非法输入，同一作用域内 `forget_fence_epoch.generation + 1` 必须改变哈希，并满足全部 `GRAD-01..05` 跨运行时黄金向量要求。
- `GATE-CM18-05-04`：持久化 Applied 台账强制 `FSYNC_BEFORE_APPLIED_ACK`、哈希链防篡改及崩溃/尾部恢复；校验失败必须阻止 ACK 与水位推进（I-10/I-18）。
- `GATE-CM18-05-05`：明确与 `CM16-04`/`CM17-06`/`PG6-03` 零重叠，严格遵循 `I-01..I-24`，零 `crates/**` 变更。
- `GATE-CM18-05-06`：EN/ZH 镜像 100% 对齐，并明确 Stage 2 最小反链目标；Stage 2 修改须等待重叠 PR 合入（I-22/I-23/I-24）。

## 7. 结构化 Schema 与符合性测试
- 机器可读字段契约为 §8 中嵌入的版本化 JSON Schema。Schema 校验必须拒绝投影字段缺失/多余、留存边界无效、摘要格式错误、不支持的 `apply_mode` 以及不完整的毕业证据。
- 参考模型测试套件必须覆盖连续/断号版本、历史已压缩、回退阈值与重试耗尽、过期围栏拒绝、哈希包含/排除字段敏感性、全部规范输入拒绝类别、双运行时/24 向量毕业证据结构、fsync 先于 ACK、哈希链损坏和不完整尾部恢复。
- 这些内容是架构契约符合性工件，不代表生产 Adapter 或多个运行时已经通过毕业门禁。

## 8. 机器可读 JSON Schema（Draft 2020-12）

以下 Schema 是契约封套、精确快照投影、留存边界、毕业证据及持久化 Applied 台账记录的规范定义。

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://oahcom.github.io/AiMemoryBrainArchitecture/06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract/schema-v1",
  "title": "Context Delta Retention, Snapshot Hash, and Gap Fallback Contract V1",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "contract_version",
    "algorithm_id",
    "algorithm_status",
    "canonicalization_profile",
    "hash_algorithm",
    "snapshot_included_fields",
    "snapshot_excluded_fields",
    "canonical_rejections",
    "retention_policy",
    "snapshot_projection_schema",
    "graduation_policy",
    "applied_ledger_record_schema"
  ],
  "properties": {
    "contract_version": {
      "const": "1.0.0"
    },
    "algorithm_id": {
      "const": "aimba-ctx-snap-sha256-jcs-v1"
    },
    "algorithm_status": {
      "enum": [
        "CANDIDATE_NON_GRADUATED",
        "GRADUATED_NORMATIVE"
      ]
    },
    "canonicalization_profile": {
      "const": "RFC7493-I-JSON+RFC8785-JCS"
    },
    "hash_algorithm": {
      "const": "SHA-256"
    },
    "snapshot_included_fields": {
      "const": [
        "schema_version",
        "tenant_scope_id",
        "context_scope_id",
        "context_version",
        "forget_fence_epoch",
        "compiled_segments",
        "active_tombstone_refs",
        "policy_binding_digest"
      ]
    },
    "snapshot_excluded_fields": {
      "const": [
        "generated_at_utc",
        "transport_trace_id",
        "request_correlation_id",
        "producer_node_id",
        "transport_encoding_hint",
        "local_cache_ttl_seconds"
      ]
    },
    "canonical_rejections": {
      "const": [
        "NaN",
        "Inf",
        "-0.0",
        "LONE_UTF16_SURROGATE",
        "UNSAFE_INTEGER_AS_NUMBER"
      ]
    },
    "retention_policy": {
      "$ref": "#/$defs/retentionPolicy"
    },
    "snapshot_projection_schema": {
      "$ref": "#/$defs/snapshotProjection"
    },
    "graduation_policy": {
      "$ref": "#/$defs/graduationPolicy"
    },
    "applied_ledger_record_schema": {
      "$ref": "#/$defs/appliedLedgerRecord"
    }
  },
  "allOf": [
    {
      "if": {
        "properties": {
          "algorithm_status": {
            "const": "GRADUATED_NORMATIVE"
          }
        },
        "required": [
          "algorithm_status"
        ]
      },
      "then": {
        "properties": {
          "graduation_policy": {
            "properties": {
              "graduated": {
                "const": true
              }
            },
            "required": [
              "graduated"
            ]
          }
        }
      }
    },
    {
      "if": {
        "properties": {
          "graduation_policy": {
            "properties": {
              "graduated": {
                "const": false
              }
            },
            "required": [
              "graduated"
            ]
          }
        },
        "required": [
          "graduation_policy"
        ]
      },
      "then": {
        "properties": {
          "algorithm_status": {
            "const": "CANDIDATE_NON_GRADUATED"
          }
        }
      }
    }
  ],
  "$defs": {
    "sha256": {
      "type": "string",
      "pattern": "^[a-f0-9]{64}$"
    },
    "compiledSegment": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "segment_id",
        "ordinal"
      ],
      "properties": {
        "segment_id": {
          "type": "string",
          "minLength": 1
        },
        "ordinal": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "content_digest": {
          "$ref": "#/$defs/sha256"
        },
        "payload_bytes": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "source_refs": {
          "type": "array",
          "uniqueItems": true,
          "items": {
            "type": "string",
            "minLength": 1
          }
        }
      }
    },
    "forgetFenceCursor": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "authority_domain",
        "fence_scope_key",
        "generation",
        "target_set_digest"
      ],
      "properties": {
        "authority_domain": {
          "const": "owner_d"
        },
        "fence_scope_key": {
          "type": "string",
          "minLength": 1
        },
        "generation": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "target_set_digest": {
          "$ref": "#/$defs/sha256"
        }
      }
    },
    "permissionCapabilityEpoch": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "authority_domain",
        "policy_domain",
        "epoch"
      ],
      "properties": {
        "authority_domain": {
          "const": "owner_i"
        },
        "policy_domain": {
          "type": "string",
          "minLength": 1
        },
        "epoch": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        }
      }
    },
    "forgetFenceEpoch": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "fence_scope_key",
        "generation",
        "target_set_digest"
      ],
      "properties": {
        "fence_scope_key": {
          "type": "string",
          "minLength": 1
        },
        "generation": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "target_set_digest": {
          "$ref": "#/$defs/sha256"
        }
      }
    },
    "retentionPolicy": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "min_retained_delta_count",
        "max_retained_delta_count",
        "min_retention_horizon_seconds",
        "max_retention_horizon_seconds",
        "max_delta_chain_len_for_catchup",
        "max_cumulative_delta_to_snapshot_bytes_ratio",
        "max_fallback_retry_budget",
        "bookmark_emit_interval_seconds",
        "min_audit_retention_days",
        "strict_contiguous_version_check",
        "silent_applied_advance_on_gap",
        "calibration_status"
      ],
      "properties": {
        "min_retained_delta_count": {
          "const": 64,
          "maximum": 9007199254740991
        },
        "max_retained_delta_count": {
          "type": "integer",
          "minimum": 64,
          "maximum": 1024
        },
        "min_retention_horizon_seconds": {
          "const": 900,
          "maximum": 9007199254740991
        },
        "max_retention_horizon_seconds": {
          "const": 86400,
          "maximum": 9007199254740991
        },
        "max_delta_chain_len_for_catchup": {
          "type": "integer",
          "minimum": 1,
          "maximum": 128
        },
        "max_cumulative_delta_to_snapshot_bytes_ratio": {
          "type": "number",
          "exclusiveMinimum": 0,
          "maximum": 0.75
        },
        "max_fallback_retry_budget": {
          "const": 3,
          "maximum": 9007199254740991
        },
        "bookmark_emit_interval_seconds": {
          "const": 60,
          "maximum": 9007199254740991
        },
        "min_audit_retention_days": {
          "const": 30,
          "maximum": 9007199254740991
        },
        "strict_contiguous_version_check": {
          "const": true
        },
        "silent_applied_advance_on_gap": {
          "const": false
        },
        "calibration_status": {
          "const": "TO_VALIDATE"
        }
      }
    },
    "snapshotProjection": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "schema_version",
        "tenant_scope_id",
        "context_scope_id",
        "context_version",
        "forget_fence_epoch",
        "compiled_segments",
        "active_tombstone_refs",
        "policy_binding_digest"
      ],
      "properties": {
        "schema_version": {
          "type": "integer",
          "minimum": 1,
          "maximum": 9007199254740991
        },
        "tenant_scope_id": {
          "type": "string",
          "minLength": 1
        },
        "context_scope_id": {
          "type": "string",
          "minLength": 1
        },
        "context_version": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "forget_fence_epoch": {
          "$ref": "#/$defs/forgetFenceEpoch"
        },
        "compiled_segments": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/compiledSegment"
          },
          "description": "Every nested JSON value is recursively subject to RFC 7493 I-JSON validation before schema validation or canonicalization; reject unsafe integers, negative zero, non-finite numbers, and lone surrogates at any depth."
        },
        "active_tombstone_refs": {
          "type": "array",
          "uniqueItems": true,
          "items": {
            "type": "string",
            "minLength": 1
          }
        },
        "policy_binding_digest": {
          "$ref": "#/$defs/sha256"
        }
      }
    },
    "graduationPolicy": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "schema_frozen",
        "golden_vector_count",
        "independent_runtime_count",
        "cross_runtime_byte_identical",
        "fence_epoch_increment_changes_hash",
        "excluded_fields_do_not_change_hash",
        "owner_signoffs",
        "schema_digest",
        "vector_set_digest",
        "graduated"
      ],
      "properties": {
        "schema_frozen": {
          "type": "boolean"
        },
        "golden_vector_count": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "independent_runtime_count": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "cross_runtime_byte_identical": {
          "type": "boolean"
        },
        "fence_epoch_increment_changes_hash": {
          "type": "boolean"
        },
        "excluded_fields_do_not_change_hash": {
          "type": "boolean"
        },
        "owner_signoffs": {
          "type": "array",
          "uniqueItems": true,
          "items": {
            "enum": [
              "A",
              "B",
              "C",
              "D",
              "E",
              "F",
              "G",
              "H",
              "I"
            ]
          }
        },
        "schema_digest": {
          "$ref": "#/$defs/sha256"
        },
        "vector_set_digest": {
          "$ref": "#/$defs/sha256"
        },
        "graduated": {
          "type": "boolean"
        }
      },
      "allOf": [
        {
          "if": {
            "properties": {
              "graduated": {
                "const": true
              }
            },
            "required": [
              "graduated"
            ]
          },
          "then": {
            "properties": {
              "schema_frozen": {
                "const": true
              },
              "golden_vector_count": {
                "minimum": 24
              },
              "independent_runtime_count": {
                "minimum": 2
              },
              "cross_runtime_byte_identical": {
                "const": true
              },
              "fence_epoch_increment_changes_hash": {
                "const": true
              },
              "excluded_fields_do_not_change_hash": {
                "const": true
              },
              "owner_signoffs": {
                "allOf": [
                  {
                    "contains": {
                      "const": "G"
                    }
                  },
                  {
                    "contains": {
                      "const": "B"
                    }
                  },
                  {
                    "contains": {
                      "const": "D"
                    }
                  },
                  {
                    "contains": {
                      "const": "H"
                    }
                  },
                  {
                    "contains": {
                      "const": "I"
                    }
                  }
                ]
              }
            }
          }
        }
      ]
    },
    "appliedLedgerRecord": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "ledger_seq",
        "record_id",
        "tenant_scope_id",
        "context_scope_id",
        "adapter_instance_id",
        "previous_applied_version",
        "applied_version",
        "apply_mode",
        "applied_snapshot_hash",
        "forget_fence_epoch",
        "prev_record_digest",
        "record_digest",
        "delivery_id",
        "delivery_attempt_id",
        "agent_context_session_id",
        "inference_request_id",
        "final_request_boundary_id",
        "adapter_ack_id",
        "adapter_ack_digest",
        "apply_coverage",
        "permission_capability_epoch",
        "forget_fence_cursor",
        "protected_zone_integrity_ref"
      ],
      "properties": {
        "ledger_seq": {
          "type": "integer",
          "minimum": 1,
          "maximum": 9007199254740991
        },
        "record_id": {
          "type": "string",
          "minLength": 1
        },
        "tenant_scope_id": {
          "type": "string",
          "minLength": 1
        },
        "context_scope_id": {
          "type": "string",
          "minLength": 1
        },
        "adapter_instance_id": {
          "type": "string",
          "minLength": 1
        },
        "previous_applied_version": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "applied_version": {
          "type": "integer",
          "minimum": 1,
          "maximum": 9007199254740991
        },
        "apply_mode": {
          "enum": [
            "DELTA_CHAIN",
            "FULL_SNAPSHOT_FALLBACK",
            "BOOKMARK_ADVANCE"
          ]
        },
        "applied_snapshot_hash": {
          "$ref": "#/$defs/sha256"
        },
        "forget_fence_epoch": {
          "$ref": "#/$defs/forgetFenceEpoch"
        },
        "prev_record_digest": {
          "oneOf": [
            {
              "$ref": "#/$defs/sha256"
            },
            {
              "type": "null"
            }
          ]
        },
        "record_digest": {
          "$ref": "#/$defs/sha256"
        },
        "delivery_id": {
          "type": "string",
          "minLength": 1
        },
        "delivery_attempt_id": {
          "type": "string",
          "minLength": 1
        },
        "agent_context_session_id": {
          "type": "string",
          "minLength": 1
        },
        "inference_request_id": {
          "type": "string",
          "minLength": 1
        },
        "final_request_boundary_id": {
          "type": "string",
          "minLength": 1
        },
        "adapter_ack_id": {
          "type": "string",
          "minLength": 1
        },
        "protected_zone_integrity_ref": {
          "type": "string",
          "minLength": 1
        },
        "adapter_ack_digest": {
          "$ref": "#/$defs/sha256"
        },
        "apply_coverage": {
          "const": "FULL"
        },
        "permission_capability_epoch": {
          "$ref": "#/$defs/permissionCapabilityEpoch"
        },
        "forget_fence_cursor": {
          "$ref": "#/$defs/forgetFenceCursor"
        }
      }
    }
  }
}
```
