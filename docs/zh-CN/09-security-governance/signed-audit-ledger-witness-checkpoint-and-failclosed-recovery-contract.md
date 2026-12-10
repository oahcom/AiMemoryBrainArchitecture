---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative architecture contract; implementation, crash-injection and production conformance have not been demonstrated."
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
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/signed-audit-ledger-witness-checkpoint-and-failclosed-recovery-contract.md"
---

- Source: [源文档](../../../09-security-governance/signed-audit-ledger-witness-checkpoint-and-failclosed-recovery-contract.md)
- Source revision: 26f850a50e1961fb577000d58979370744bb4729

# 签名只追加审计账本、独立 Witness 检查点与 `AUDIT_UNAVAILABLE` 失败封闭恢复契约（SEC17-02）

## 1. 范围、权威性与零重叠边界
- **收口目标**：Stage 1 零碰撞规范契约，补齐 RFC 9162 Merkle 完整性、C2SP Witness 同步联签、`AUDIT_UNAVAILABLE` 失败封闭恢复及 `I-20` 遗忘义务。
- **责任归属**：**Owner I**（审计策略）、**Owner G**（权威存储/上下文状态与回执）、**Owner D**（Memory Brain）。
- **继承基线**：本契约补充且不得削弱 `09-security-governance/audit-and-exception-governance.md` §1（尤其
  L29、L37–49、L64、L85）。RFC 8785 JCS、可信密钥生命周期、独立 Witness 同步锚定、无未检查点后缀及失败封闭语义均继续强制适用。绑定
  `I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- **零重叠边界**：不重复 `SEC16-06`（#3489）主体导出或 `SEC15-04`（#3449）TEE RATS。本文件仅定义架构契约，不声称已经部署实现。

## 2. 签名条目编码、哈希与签名契约
### 2.1 精确字段分区
每个 `SignedAuditEntryEnvelope` MUST 明确区分以下互不重叠的字段集合：
- **叶子规范载荷（Leaf Canonical Payload）**：完整且不可变的事件载荷，包括 `sequence_number`（从 1
  开始且严格连续）、`event_id`、`recorded_at_utc`、`event_class`、`commit_phase`、`idempotency_key_hash`、`actor_ref_hash`、`scope_ref_hash`、适用时的
  `permission_epoch` / `fence_generation`、`decision_outcome`、`reason_code` 与
  `zero_pii_payload_digest`。类型值及显式 null/缺省规则 MUST 由 schema 定义。严禁包含原始 PII、记忆明文、Prompt、Embedding、凭据或原始邮箱地址。
- **链/树绑定字段**：`prev_entry_digest_sha256` 与 `merkle_root_sha256`。二者均不属于叶子规范载荷，MUST NOT 序列化进 `entry_bytes`。创世
  `prev_entry_digest_sha256` 必须恰为 32 个零字节（`00` 重复 32 次）；之后每项必须等于紧邻前一项的
  `leaf_digest_sha256`。`merkle_root_sha256` 是指定树前缀的 RFC 9162 根，不得进入叶子载荷，也不得用于计算自身叶子。
- **签名字段**：`signer_key_id`、`signer_key_version` 与 `signature`。三者均在 `entry_bytes` 之外；`signature` 也在 Merkle
  叶子与根计算之外。但 key ID 与版本必须由下述签名输入进行密码学绑定。

### 2.2 规范确定性计算顺序
实现 MUST 严格按以下顺序执行，并拒绝任何其他编码：
1. 校验 schema、字段类型、时间戳表示、序列连续性及上述字段分区；仅构造叶子规范载荷。
2. 使用 RFC 8785 JSON Canonicalization Scheme（JCS）序列化载荷，包括其 UTF-16 code-unit 属性排序及 RFC 规定的数字/字符串规则；所得精确字节串即为
   `entry_bytes`。此处明确继承 `audit-and-exception-governance.md` §1 L37–39。普通 JSON 序列化器、Map
   迭代顺序、空白变体或自定义规范化器均不可替代。
3. 计算 `leaf_digest_sha256 = SHA-256(0x00 || entry_bytes)`。RFC 9162 内部节点计算为 `SHA-256(0x01 || left_hash ||
   right_hash)`，并遵循 RFC 9162 树形规则。对声明树前缀的有序叶子摘要计算 `merkle_root_sha256`。不得将根重新输入 `entry_bytes`。
4. 解析一个 `ACTIVE` Phase-1 `TrustedKey` 及其准确的 `signer_key_id`、`signer_key_version`、算法允许列表和吊销状态。签名输入严格为以下对象的
   RFC 8785 JCS：`{leaf_digest_sha256, sequence_number, prev_entry_digest_sha256, signer_key_id,
   signer_key_version}`；对这些字节签名。`signature` 不得进入自身输入、`entry_bytes` 或 `merkle_root_sha256`。
5. 持久化不可变条目、链绑定、签名及覆盖该条目的检查点材料，并同步取得所需独立 Witness 联签。账本与 Witness 检查点未同时持久覆盖该序列前，受保护操作 MUST NOT
   提交状态或返回成功。任何校验、签名、持久化或 Witness 步骤失败均须失败封闭。

条目的 `prev_entry_digest_sha256` 绑定前一叶子摘要；签名元组将前驱与序列绑定到签名者身份/版本；Witness
检查点绑定最终树根。该分离避免循环哈希，同时使载荷、顺序、签名者和外部见证树头均可独立验证。历史验证 MUST 遵循基线中的 `ACTIVE` / 正常 `RETIRED` / `REVOKED`
规则；`REVOKED` 或未知密钥绝不接受。

## 3. 独立 Witness 检查点契约（C2SP Signed Note）
- **信任层级**：Phase 1（`DECIDED`）至少要求一个位于独立主机、KMS/HSM 与存储信任域的同步 Witness。Phase 2（`CANDIDATE`）可增加 M-of-N 仲裁及公开监控，但
  MUST NOT 削弱 Phase-1 保证。
- **精确字段映射与规范线格式**：C2SP Signed Note 第 1 行 `origin` 是配置后不可变的日志来源标识；第 2 行 `tree_size` MUST 等于
  `covered_ledger_sequence`，且 MUST 使用无前导零的规范 ASCII 十进制整数（`0` 或 `[1-9][0-9]*`；前导零、正负号、空白或非 ASCII 数字 MUST 被拒绝）；第 3 行
  `root_hash` 承载 32 字节 RFC 9162 `merkle_root_sha256`（即 `ledger_root_digest`）的规范 RFC 4648 标准 Base64 表示（含标准 `=`
  填充，严格 44 个 ASCII 字符；非规范填充、非零尾比特、URL-safe 变体或空白 MUST 被拒绝）。Note 的 origin、tree size 和 root MUST 与请求的账本前缀精确匹配。
- **算法无关的扩展字段认证、时间戳绑定与签名者身份**：C2SP `cosignature/v1` MUST 对签名头、精确的
  `timestamped_signature.timestamp` 值（Unix 秒整数）及完整 Signed Note 正文进行认证，正文 MUST 包含全部扩展行。验证器 MUST
  将 C2SP 联签时间戳视为权威值。`signed_at_utc` 仅允许精确 RFC 3339 UTC 整秒格式
  `YYYY-MM-DDTHH:MM:SSZ`（禁止小数秒、数字时区偏移或其他等价拼写）；验证器 MUST 将其无舍入地规范转换为整秒 UTC Unix Epoch，并断言与
  `timestamped_signature.timestamp` 严格相等。任何不一致、亚秒值/偏差、解析歧义或非规范时间戳均 MUST 失败封闭拒绝检查点。
  1. **Phase 1（`DECIDED`）** MUST 使用 C2SP `Ed25519` `cosignature/v1`，并验证签名输入在密码学上绑定签名头、
     `timestamped_signature.timestamp` 以及包含全部扩展行的完整 Signed Note 正文。验证器 MUST 通过独立配置的信任锚注册表解析实际成功验证的
     C2SP 联签者身份、密钥 ID 与密钥版本，并断言 `witness_key_id` 精确标识该已验证联签者实际使用的密钥 ID，且 `witness_key_version` 与为该密钥及联签者身份独立认证的注册版本精确一致。
     旧版本注册密钥 MUST NOT 被重新标记为新版本；任何签名者、密钥 ID 或版本不匹配均 MUST 失败封闭拒绝。
  2. **Phase 2（`CANDIDATE`）** 对不签署 C2SP 扩展行的算法（包括仅对 Note 前三行构成的结构化
     `cosigned_message` 签名的 `ML-DSA-44`）MUST NOT 依赖未签名扩展行。其独立 RFC 8785 JCS 规范伴随信封 MUST
     由对该检查点进行联签的同一 Witness 信任锚密钥身份及完全相同的密钥版本签署，并 MUST 包含以下经过认证的检查点元数据字段：
     `{ext_version, origin, tree_size, root_hash, checkpoint_seq, signed_at_utc, witness_key_id,
     witness_key_version}`。验证器 MUST 要求其与 C2SP 检查点元组 `(origin, tree_size, root_hash)`、按上述严格整秒 UTC 规则转换后的权威
     `timestamped_signature.timestamp`，以及独立验证的信任锚签名者身份、密钥 ID 和密钥版本精确相等。任何密钥、密钥版本、检查点元组或时间戳不一致均 MUST 失败封闭拒绝。
  3. 检查点扩展行 MUST 按严格固定顺序、以 LF 分隔、每行一个 `key=value` 且无尾随空白：`ext_version=1`、
     `checkpoint_seq=<[1-9][0-9]*>`、`signed_at_utc=<YYYY-MM-DDTHH:MM:SSZ>`、`witness_key_id=<[A-Za-z0-9._:-]+>` 与
     `witness_key_version=<[1-9][0-9]*>`。未知、重复、缺失、乱序或畸形扩展行 MUST 失败封闭拒绝。
- **信任锚校验**：签名前，Witness MUST 使用独立配置的信任锚认证日志签名者与 Note 签名者；强制执行算法允许列表、精确密钥版本、有效期与吊销状态；校验规范 C2SP Note
  编码、全部条目签名，以及从其上一个可信检查点开始的 RFC 9162 包含/只追加一致性证明；拒绝 origin 替换、size 回退、root 不匹配、序列缺口或分叉。信任锚 MUST NOT
  仅从被见证的主可变账本获取。
- **单调性与持久联签**：Witness MUST 串行化每个 origin 的 `checkpoint_seq`、`tree_size` 与 root 更新。返回任何联签前，MUST 持久写入完整签名 Note
  与防回滚状态，对文件/数据库事务及其父目录执行 `fsync`（或等效持久元数据同步），并验证持久提交。仅在此之后才可返回签名 Note。崩溃或持久性结果不确定时 MUST
  不返回成功/联签，并在重试前从持久状态完成对账。
- **分叉**：任何回退、同 `tree_size` 不同 root、同 `checkpoint_seq` 不同签名内容、一致性证明/签名无效或 origin/密钥替换，均 MUST 触发
  `ERR_AUDIT_EQUIVOCATION_DETECTED`，保留双方签名陈述及证明材料，并进入 `QUARANTINED_EQUIVOCATION`。禁止自动恢复。

## 4. 五态失败封闭与 I-16 孤儿恢复协议
状态机严格限定为 `HEALTHY`、`DEGRADED_PROBING`、`FAIL_CLOSED_AUDIT_UNAVAILABLE`、`RECOVERING_RECONCILE` 与
`QUARANTINED_EQUIVOCATION`。任何状态均不允许异步内存审计缓冲或未锚定的受保护状态提交。

| 状态 | 进入触发 | 允许操作 | 禁止操作 | 退出条件 |
|---|---|---|---|---|
| `HEALTHY` | 启动，或账本与 Witness 均已最新且恢复验证成功 | 正常受保护操作，但必须同步完成账本+Witness 持久化；有界同步微批 | Witness 覆盖持久化前提交/成功返回；异步/尽力而为队列 | 任一账本、KMS、签名者、磁盘或 Witness 不确定 -> `DEGRADED_PROBING` |
| `DEGRADED_PROBING` | 瞬时依赖故障或追加/检查点结果不确定 | 只读诊断；有界探测；对持久追加/检查点结果进行对账 | 受保护状态变更；成功响应；排队或绕过审计 | 依赖已验证健康且无歧义写入 -> `HEALTHY`；持续/不确定故障 -> `FAIL_CLOSED_AUDIT_UNAVAILABLE`；发现孤儿 -> `RECOVERING_RECONCILE`；分叉 -> 隔离 |
| `FAIL_CLOSED_AUDIT_UNAVAILABLE` | 持久性、KMS、签名者、账本或 Witness 不可用/失败 | 保留 DENY；在独立权威中写入紧急 `REVOKED` 墓碑；诊断与有界恢复探测 | 受保护 ALLOW/状态变更；成功完成声明；内存回退；未经见证的正常密钥轮换或 Forget 完成 | 依赖恢复 -> `RECOVERING_RECONCILE`；分叉 -> 隔离 |
| `RECOVERING_RECONCILE` | 重启、提交结果不确定或发现 Witness 已签名的提交前孤儿 | Owner G 线性一致回执/状态查询；隔离旧写者；追加恢复证据；只读探测 | 盲目重放、重复状态变更、猜测结果，或带未解决孤儿返回健康 | 所有孤儿均有权威终态、账本/Witness 最新且恢复检查通过 -> `HEALTHY`；查询不可判定则保持本态；分叉 -> 隔离 |
| `QUARANTINED_EQUIVOCATION` | 回退、分叉、检查点冲突、证明/签名无效或信任锚违规 | 保留不可变证据；告警；授权范围内只读取证导出 | 所有受保护写入、自动恢复、删除或替换冲突证据 | 仅独立授权的事件处置决策及新信任/账本创世验证成功后才可退出；绝不自动退出 |

### 4.1 Owner G 原子提交与幂等范围
- **原子回执**：Owner G MUST
  在一个原子事务/提交边界内提交受保护状态迁移及其持久幂等回执。回执绑定租户/安全范围、操作命名空间与类型、不可变逻辑操作标识、`idempotency_key_hash`、请求载荷摘要、结果及已提交状态版本/序列。不得存在无状态迁移的回执，也不得存在无回执的已提交迁移。
- **键唯一性**：`idempotency_key` 在元组 `(tenant_or_security_scope, operation_namespace, operation_type)`
  范围内，对同一逻辑操作唯一。相同 key 配不同请求载荷摘要属于硬冲突，MUST 失败封闭；相同 key 与摘要的重试返回原记录结果，MUST NOT 重复应用变更。原始 key 不得写入审计账本。
- **保留周期**：回执保留时长及安全过期/复用策略为 `TO_VALIDATE`。在该策略验证并批准前，回执 MUST 至少保留至关联审计证据的整个生命周期，以及任何更长的重放、备份或恢复窗口结束；过期 MUST
  NOT 使延迟重试能够重复状态变更。

### 4.2 线性一致孤儿对账（I-16）
若存在 Witness 已签名的 `PRE_COMMIT_INTENT`，但调用方无法确定 Owner G 是否提交，必须进入 `RECOVERING_RECONCILE`，并按完整幂等范围及请求摘要执行 Owner
G 线性一致/可串行化权威查询：
1. **查到已提交回执**：Owner G 证明匹配的状态+回执原子提交已完成。追加
   `RECOVERY_COMMIT_CONFIRMED`，将恢复记录转为已确认，且执行零次重复状态变更。摘要冲突属于完整性故障并进入隔离。
2. **权威证明未提交**：Owner G 证明不存在匹配提交/回执，且原写者进程/租约已被 fence 或以其他方式隔离，确保其之后不能提交。Owner G 原子记录该幂等范围的 abort/墓碑，追加
   `RECOVERY_COMPENSATED_ABORT`，不执行受保护操作。该步骤阻止延迟孤儿写者在补偿之后提交。
3. **查询不可用或不可判定**：不得根据超时、陈旧副本、缓存未命中或最终一致读推断不存在。保持 `RECOVERING_RECONCILE`，以失败封闭不可用状态拒绝重试，在获得权威结果前不做状态变更。

恢复审计事件只追加；绝不编辑或删除原始 `PRE_COMMIT_INTENT`。仅当所有已知孤儿均有一个权威终态、旧写者已被 fence、每个恢复事件均已持久写入账本并由 Witness
覆盖、最新检查点单调且最新、依赖探测全部通过时，才允许 `RECOVERING_RECONCILE -> HEALTHY`。任何歧义都必须留在恢复态。

### 4.3 失败封闭入口与有界工作
未鉴权拒绝洪泛 MAY 仅在入口边界归并为 `DENY_RATE_LIMIT_AGGREGATE`；该归并 MUST NOT 隐藏已鉴权安全关键决策或改变 DENY。已鉴权关键决策 MUST NOT
丢弃。仅当每个调用方都阻塞至自身序列由 Witness 持久覆盖时，才 MAY 使用有界同步微批。`T_batch_max_ms`、`N_batch_max_entries`、探测预算、重试预算及所有时延/保留
SLO 均依据 `I-22` 保持 `TO_VALIDATE`。磁盘 `ENOSPC`、KMS/签名故障或 Witness 不可用时返回 `AUDIT_UNAVAILABLE`，Owner D/G
受保护状态变更为零；唯一例外是继承基线要求在独立权威中持久化紧急 `REVOKED` 墓碑。

## 5. I-20 主体 Pepper 全副本与次级表示粉碎
- **权威托管**：`subject_audit_pepper_epoch` 密钥材料 MUST 由权威 KMS/HSM 密钥对象生成、版本化和持有，并具有稳定且非秘密的 epoch 标识。原始密钥材料 MUST
  NOT 存入审计条目、应用数据库、源码管理或普通备份。访问遵循最小权限，并按主体与 epoch 隔离且审计。
- **完整副本清单**：治理清单 MUST 按 epoch 枚举主 KMS/HSM 对象、只读/区域副本、进程与服务内存缓存、派生密钥缓存、备份副本、不可变/WORM
  备份封装、灾难恢复快照，以及任何托管/导出/恢复副本。每项均记录负责人、位置/类别、复制谱系、状态及可独立验证的销毁/到期证据。
- **跨 Epoch 枚举与销毁**：Forget 请求 MUST 枚举该主体曾使用的所有 epoch，包括轮换、退役、恢复及复制的 epoch；枚举所有由这些 epoch
  派生或可关联的受治理审计索引、派生记录与次级表示；随后在每个列出的副本上执行协调销毁/吊销与清零协议。范围包括缓存失效和内存清零、只读副本删除、备份/快照到期或通过销毁唯一包装/密钥加密材料实现密码学擦除，并防止恢复操作复活已销毁密钥材料。
- **独立证明与未知状态失败封闭**：每个副本权威 MUST 返回签名销毁/不存在证明，绑定主体范围 epoch 标识、副本身份、清单版本、操作 ID 与完成时间，且不得披露密钥材料或已遗忘 PII。独立验证者
  MUST 将完整清单与全部证明对账。任何缺失、不可达、陈旧或未知副本/副本状态，均使主体操作保持
  `ERASURE_PENDING_VERIFICATION`；只有所有受治理副本均证明已销毁或不可逆密码学擦除后才可声明遗忘完成。任何保留例外均须遵循独立治理的 PolicyException 流程，且 MUST
  NOT 表述为物理擦除。
- **密码学完整性边界**：Pepper 销毁使主体派生 HMAC 引用不可关联；MUST NOT 改写、删除或重新签署历史账本叶子。原始 `entry_bytes`、叶子摘要、Merkle 根、签名和
  Witness Note 均保持逐字节可验证。成功擦除后，任何次级表示均不得保留可逆主体映射。

## 6. 可证伪验证门禁
| 门禁编号 | 可证伪验收条件 |
|---|---|
| `GATE-SEC17-02-01` | RFC 8785 测试向量与对抗序列化器变体仅产生唯一精确的 `entry_bytes`；叶子/内部节点哈希符合 RFC 9162；篡改、重排、删除和截断均被检出。 |
| `GATE-SEC17-02-02` | 验证 C2SP `cosignature/v1` 对签名头、Unix 整秒 `timestamped_signature.timestamp` 与完整 Signed Note 正文的绑定；强制规范整秒 UTC `signed_at_utc` 与权威 C2SP 时间戳精确相等；强制 `witness_key_id`/`witness_key_version` 与实际验证通过的联签者及独立信任锚注册表一致；并强制 Phase-2 JCS 伴随信封由同一密钥身份/版本签署，且与全部必需元数据、C2SP `(origin, tree_size, root_hash)` 和时间戳精确相等。可证伪测试 MUST 证明旧密钥冒充新 `witness_key_version`、任何联签时间戳不一致或亚秒偏差，以及任何 Phase-2 伴随信封签名者身份/版本或根/元组错配均 100% 拒绝；现有规范编码、信任锚、单调性、一致性证明、fsync 前不得响应及回退/分叉隔离测试也 MUST 通过。 |
| `GATE-SEC17-02-03` | 注入 `ENOSPC`、KMS/签名故障或 Witness 黑洞均返回 `AUDIT_UNAVAILABLE`；不得发生 Owner D/G 受保护状态变更或异步内存回退；DENY 与紧急吊销保持基线语义。 |
| `GATE-SEC17-02-04` | Owner G 原子提交前后崩溃、重试、延迟写者、陈旧副本和不可判定查询测试证明线性一致对账；已提交路径零重复变更；未提交路径 fence 写者并记录 abort 墓碑；未知路径保持 `RECOVERING_RECONCILE`；键范围/保留遵循 §4.1。 |
| `GATE-SEC17-02-05` | 清单包含每个主体 epoch 及全部受治理索引、派生记录、缓存、只读副本、备份、WORM 副本与 DR 快照；独立销毁证明覆盖全部副本；未知副本保持 `ERASURE_PENDING_VERIFICATION`；擦除后所有主体映射不可关联，同时每个历史 Merkle 根、签名和 Witness 检查点仍 100% 可验证。 |
| `GATE-SEC17-02-06` | 所有性能、重试、探测、批次和回执保留参数均为 `TO_VALIDATE`；不引入新不变量 ID；EN/zh-CN 语义与稳定标识符对等校验通过 `I-23`/`I-24`；Pure-Arch 边界保持不变。 |

**非声明**：本契约规定架构与验收义务，不声称实现或运行时测试已完成。所有未测量阈值及回执保留时长继续标记为 `TO_VALIDATE`。
