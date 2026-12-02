---
document_metadata:
  domain: consistency-recovery
  role: design-specification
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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "Static source scan of origin/main 818b700c93204d2b46ff1e95c2aea1269d21cfef only; no runtime, migration, gate or test execution is claimed."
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
    canonical_scope: "Durable delivery state machine for the compile outbox: exclusive claim, lease recovery, idempotent acknowledgement, dead-letter handling and compile-effect idempotency"
    canonical_scope_id: "consistency-recovery/outbox-delivery-state-machine"
    canonical_scope_keywords:
      - compile-outbox
      - delivery-state-machine
      - lease
      - acknowledgement
      - idempotency
      - dead-letter
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Outbox 交付状态机

**Status: CANDIDATE**

**基线（审计时）：** `818b700c93204d2b46ff1e95c2aea1269d21cfef`；已 rebase 到 `e02afb91defc192ee4f2382b6cf96aef575ee11b`，其间 `crates/memory-event-store-sqlite` 与 `crates/memory-compiler` 的 outbox 代码未变，`crates/brain-cli/src/main.rs` 只有测试内改动。

**Target:** `10-storage-consistency/outbox-delivery-state-machine.md`

**Approval:** 需要 Owner 批准后方可实施。

## 1. 目的与范围

### 1.1 目的

本文档提出一种针对 `compile_outbox` 的持久化交付状态机。

现有实现已经确立了 accepted events、payloads 和 compile intents 的原子插入机制。但是，当前 outbox 不具备持久化交付状态、互斥领取、确认账本或基于租约的崩溃恢复机制。

本设计提出以下机制：

1. 互斥的领取所有权。
2. 持久化租约过期与回收。
3. 幂等确认。
4. 重试调度与死信处理。
5. 跨进程崩溃持久化的编译效果防重复机制。
6. Storage 物理投递簿记与 D 签发的逻辑 Fence/Cursor 权威之间的明确分离。

### 1.2 范围

本提案涵盖：

- `memory-event-store-sqlite` outbox schema。
- Outbox 领取、续租、确认、重试和死信语义。
- `brain-cli compile` 消费者集成。
- 持久化编译效果幂等性。
- Schema 迁移、验证和回滚。
- 现有 outbox 原子性测试所需的变更。

本提案不授权生产实现。

### 1.3 现有架构

现有消费者就是 `brain-cli compile` 本身。

当前执行顺序如下：

1. `accept_with_payload` 在一个 SQLite 事务中提交 accepted event、payload 和 compile intent。
2. `brain-cli` 调用 `pending_compile_intents()`。
3. 它找到与已接受 receipt 对应的 intent。
4. 它将该 intent 传递给 `run_compiler_stage`。
5. 编译分别写入独立的 `--store` 数据库和每次运行使用的临时 admission 数据库。

目前不存在：

- 后台 worker。
- 独立 drainer。
- 守护进程。
- 持久化 claim 操作。
- acknowledgement 操作。
- 租约恢复机制。

`pending_compile_intents()` 必须继续作为只读快照 API。不得悄然赋予它消费语义。

## 2. 架构不变量

建议的实现 MUST 保持以下不变量。

| ID | 不变量 | 必须满足的行为 |
|---|---|---|
| O1 | 原子入队 | Event、payload 和初始 outbox intent 在同一事务中提交 |
| O2 | 互斥领取 | 一个 intent 最多只有一个有效租约持有者 |
| O3 | 幂等确认 | 重复确认不能创建重复的交付效果 |
| O4 | 崩溃恢复 | 过期租约可以重新领取 |
| O5 | 物理顺序单调性 | 保持现有 event_row/outbox_row 顺序不变 |
| O6 | 持久化交付 | 编译失败不能导致 intent 被静默删除 |
| O7 | 完整性 | Payload digest 验证继续采用失败即关闭策略 |
| O8 | 逻辑权威 | Storage 不签发或推进 D 逻辑 Fence/Cursor 值 |
| O9 | 效果幂等性 | 同一事件的已提交编译效果不能被重复应用 |
| O10 | 状态分离 | 交付状态不能被悄然替代为 ProcessingState |

### 2.1 交付簿记不属于逻辑权威

以下字段属于 Storage 本地物理交付簿记：

- `status`
- `lease_owner`
- `lease_token`
- `lease_expires_at_ns`
- `attempt_count`
- `next_attempt_at_ns`
- `last_error`
- `delivered_at_ns`

它们 MUST NOT 被暴露为：

- 逻辑 generation。
- 逻辑 commit cursor。
- D 签发的 Fence。
- D 签发的权威序列。
- 权威 D cursor 的替代物。

`outbox_row` 仍然是 SQLite 物理行标识符。

本地交付账本 MUST NOT 引入独立的逻辑时钟。

### 2.2 时间权威

所有租约和重试时间戳 MUST 使用现有的 `SqliteEventStore::now()` 时间源。

实现可以将现有纳秒字符串解析为整数表示，以便执行算术运算。

实现 MUST NOT 引入：

- 外部 NTP 权威。
- 独立时间戳服务。
- 用作逻辑排序权威的进程本地单调计数器。
- 第二个逻辑时钟。

所有时间戳比较都属于本地交付调度决策，而不是逻辑事件排序决策。

## 3. 最小交付状态机

### 3.1 状态集合

建议的状态集合如下：

| 状态 | 含义 |
|---|---|
| `pending` | 可以进行首次交付，或在重试时间到达后进行重试 |
| `leased` | 由一个有效的消费者调用独占领取 |
| `delivered` | 持久化编译效果已确认，且 acknowledgement 已提交 |
| `dead_letter` | 自动重试次数已耗尽，需要人工介入 |

不引入额外的 `processing` 状态。

`leased` 表示一次交付尝试的所有权，而不是业务处理状态。

### 3.2 合法状态转移

| 起始状态 | 目标状态 | 触发者 | 必要条件 |
|---|---|---|---|
| `pending` | `leased` | `brain-cli compile` claim | 重试时间已到；原子领取成功 |
| `leased` | `leased` | 当前租约所有者续租 | 租约 token 匹配；租约尚未过期 |
| `leased` | `pending` | 消费者报告可重试失败 | 租约 token 匹配 |
| `leased` | `pending` | 租约恢复 | 已达到租约过期时间 |
| `leased` | `delivered` | 消费者确认 | 持久化编译效果已经提交 |
| `leased` | `dead_letter` | 消费者报告终止性失败 | 租约 token 匹配；达到重试上限 |
| `dead_letter` | `pending` | 获授权的操作人员重新投递 | 明确执行管理操作 |

以下状态转移被禁止：

- 没有成功的持久化编译效果时，`pending` → `delivered`。
- 没有交付尝试或明确管理决定时，`pending` → `dead_letter`。
- `delivered` → `pending`。
- `delivered` → `leased`。
- 没有成功处理时，`dead_letter` → `delivered`。
- 使用过期或不匹配的租约 token 执行任何状态变更。

### 3.3 状态转移所有权

只有 SQLite event-store delivery API 可以修改交付状态。

CLI 是该 API 的调用者，不得直接更新 delivery 列。

API 契约包括：

- `claim_next_compile_intent`
- `renew_compile_intent_lease`
- `ack_compile_intent`
- `retry_compile_intent`
- `recover_expired_compile_leases`
- `redrive_dead_letter_compile_intent`

这些是拟议接口，并非现有 API。

### 3.4 幂等键

需要三种不同的标识：

| 操作 | 幂等标识 |
|---|---|
| Intent 创建 | `event_row` |
| 交付所有权 | `outbox_row + lease_token` |
| 编译效果 | `event_row + payload_digest` |

`event_row` 在 `compile_outbox` 中仍然保持唯一。

Lease token 是一个随机的不透明所有权 token。它不是逻辑 cursor、事件序列或 generation。

编译效果标识在重试和进程重启后保持稳定。

### 3.5 失败与重试策略

自动重试上限为 **10 次交付尝试**。

初始重试延迟为 5 秒。

后续重试延迟采用指数退避：

`min(5 seconds × 2^(attempt_count - 1), 15 minutes)`

实际计划时间戳使用现有的 `now()` 时间源计算。

| 失败情况 | 处理方式 |
|---|---|
| 临时编译错误 | 设置退避时间后返回 `pending` |
| 临时存储错误 | 设置退避时间后返回 `pending` |
| 进程崩溃 | 通过租约过期恢复 |
| Payload 完整性不匹配 | 失败即关闭；不编译；需要调查 |
| 重试次数耗尽 | 转换为 `dead_letter` |
| 重复的成功编译效果 | 跳过重复效果并确认 |
| 无效或过期的租约 token | 拒绝状态变更 |

Payload 完整性错误 MUST NOT 被转换为成功确认。

终止性完整性错误可以通过显式失败转移进入 `dead_letter`，同时保留诊断信息。

## 4. Schema 设计

### 4.1 迁移策略

现有 `initialize()` 在每次打开数据库时执行。

因此，不允许将无条件 `ALTER TABLE` 语句加入现有初始化 SQL。

本设计采用显式 schema-version 门控。

实现 MUST：

1. 在不存在时创建 schema-version 表。
2. 读取当前 schema 版本。
3. 仅执行尚未应用的迁移。
4. 在写事务中执行迁移。
5. 在同一个事务中记录已完成的版本。
6. 保留现有的幂等历史 outbox 回填。

现有 `INSERT OR IGNORE` 回填在迁移之后仍 MUST 保持可运行。

### 4.2 建议的迁移 DDL

以下 DDL 是针对现有数据库的建议版本化迁移。

```sql
BEGIN IMMEDIATE;

ALTER TABLE compile_outbox
    ADD COLUMN status TEXT NOT NULL DEFAULT 'pending'
    CHECK (
        status IN ('pending', 'leased', 'delivered', 'dead_letter')
    );

ALTER TABLE compile_outbox
    ADD COLUMN lease_owner TEXT;

ALTER TABLE compile_outbox
    ADD COLUMN lease_token TEXT;

ALTER TABLE compile_outbox
    ADD COLUMN lease_expires_at_ns INTEGER;

ALTER TABLE compile_outbox
    ADD COLUMN attempt_count INTEGER NOT NULL DEFAULT 0
    CHECK (attempt_count >= 0);

ALTER TABLE compile_outbox
    ADD COLUMN next_attempt_at_ns INTEGER NOT NULL DEFAULT 0;

ALTER TABLE compile_outbox
    ADD COLUMN last_error TEXT;

ALTER TABLE compile_outbox
    ADD COLUMN delivered_at_ns INTEGER;

ALTER TABLE compile_outbox
    ADD COLUMN updated_at_ns INTEGER NOT NULL DEFAULT 0;

CREATE INDEX compile_outbox_pending_idx
    ON compile_outbox (
        status,
        next_attempt_at_ns,
        event_row,
        outbox_row
    );

CREATE INDEX compile_outbox_lease_expiry_idx
    ON compile_outbox (
        status,
        lease_expires_at_ns
    );

CREATE TABLE IF NOT EXISTS outbox_schema_metadata (
    schema_version INTEGER NOT NULL
);

INSERT INTO outbox_schema_metadata (schema_version)
SELECT 1
WHERE NOT EXISTS (
    SELECT 1 FROM outbox_schema_metadata
);

COMMIT;
```

**迁移执行要求：** 只有当 schema-version 门控判定版本 1 尚未应用时，才执行这些 DDL。MUST NOT 在每次打开数据库时无条件执行。

对于新数据库，规范的 `CREATE TABLE compile_outbox` 定义应包含相同的列和约束，以便全新安装不需要进行人为构造的版本 0 升级。

### 4.3 状态一致性约束

以下不变量必须由 delivery API 强制执行，并在实际可行时通过数据库约束或触发器强制执行：

| 状态 | Lease owner | Lease token | Expiry | Delivered timestamp |
|---|---|---|---|---|
| pending | NULL | NULL | NULL | NULL |
| leased | NOT NULL | NOT NULL | NOT NULL | NULL |
| delivered | NULL | NULL | NULL | NOT NULL |
| dead_letter | NULL | NULL | NULL | NULL |

状态转移必须在同一原子操作中更新所有关联字段。

例如，释放租约时，MUST 在将状态改为 `pending` 的同一事务中清除 owner、token 和 expiry。

### 4.4 历史数据回填

现有行按照以下规则迁移：

| 现有情况 | 新状态 |
|---|---|
| 已有 compile intent，但没有交付元数据 | `pending` |
| 已接受事件，但没有 outbox intent | 由现有回填机制创建 |
| 已有事件且已在 outbox 中表示 | 不创建重复 intent |
| 已有事件但没有 payload | 继续遵循现有 join 和完整性行为 |

现有回填 MUST 保持：

```sql
INSERT OR IGNORE INTO compile_outbox (
    event_row,
    intent_kind,
    created_at
)
SELECT
    event_row,
    'compile',
    accepted_at
FROM accepted_events;
```

回填 MUST NOT：

- 生成新的 event_row 值。
- 重新排列现有事件。
- 重置 delivered 状态。
- 重置 attempt 计数。
- 创建重复 intent。
- 根据 ProcessingState 推断交付完成。

对于现有数据库，新增加的列使用迁移默认值。不得仅仅因为历史 intent 曾被读取或编译，就假定它已经交付。

### 4.5 仅追加保护

不适合为本设计采用一条禁止整张表 UPDATE 的 `compile_outbox_no_update` 触发器。

新的交付状态机需要更新交付元数据。禁止整张表 UPDATE 会阻止领取、续租、重试和确认。

选定的方案是保护不可变的身份字段和 intent 字段，同时允许由状态机控制的更新。

建议触发器：

```sql
CREATE TRIGGER IF NOT EXISTS
    compile_outbox_immutable_fields
BEFORE UPDATE OF
    outbox_row,
    event_row,
    intent_kind,
    created_at
ON compile_outbox
BEGIN
    SELECT RAISE(
        ABORT,
        'compile_outbox immutable fields cannot be updated'
    );
END;
```

该触发器不会禁止合法的交付状态转移。

它也不声称 SQLite 本身能够验证哪个调用者有权执行状态转移。该授权仍属于 delivery API 契约的一部分。

当关联测试 fixture 更新时，必须删除过时的测试专用语句：

```sql
DROP TRIGGER IF EXISTS compile_outbox_no_update;
```

任何声称 `compile_outbox_no_update` 已经存在的注释也 MUST 修正。

## 5. 租约语义

### 5.1 租约时长

初始租约时长为 **5 分钟**。

正在运行的编译操作每 **60 秒**续租一次。

这些数值是初始运行默认值，而不是逻辑协议常量。

以后可以通过经过明确批准的配置策略进行调整。

### 5.2 原子领取

领取 MUST 在 `BEGIN IMMEDIATE` 中执行。

操作步骤：

1. 从现有 event-store 时钟读取当前时间戳。
2. 查找最早的符合条件的 intent。
3. 选择处于 `pending` 状态且重试时间已到的 intent，或者租约已过期的 `leased` intent。
4. 生成新的不透明 lease token。
5. 将 intent 更新为 `leased`。
6. 增加 attempt 计数。
7. 记录租约过期时间。
8. 提交事务。
9. 返回已领取的 intent 和 lease token。

领取选择顺序为：

```sql
ORDER BY event_row ASC, outbox_row ASC
```

时间戳 `created_at` 不是排序权威。

### 5.3 Claim SQL

以下示例说明所要求的事务行为：

```sql
BEGIN IMMEDIATE;

SELECT outbox_row, event_row
FROM compile_outbox
WHERE
    (
        status = 'pending'
        AND next_attempt_at_ns <= :now_ns
    )
    OR
    (
        status = 'leased'
        AND lease_expires_at_ns <= :now_ns
    )
ORDER BY event_row ASC, outbox_row ASC
LIMIT 1;
```

选中行之后，在同一个事务中执行：

```sql
UPDATE compile_outbox
SET
    status = 'leased',
    lease_owner = :lease_owner,
    lease_token = :lease_token,
    lease_expires_at_ns = :lease_expires_at_ns,
    attempt_count = attempt_count + 1,
    next_attempt_at_ns = 0,
    last_error = NULL,
    delivered_at_ns = NULL,
    updated_at_ns = :now_ns
WHERE
    outbox_row = :outbox_row
    AND (
        (
            status = 'pending'
            AND next_attempt_at_ns <= :now_ns
        )
        OR
        (
            status = 'leased'
            AND lease_expires_at_ns <= :now_ns
        )
    );
```

调用方 MUST 在提交之前验证恰好有一行被更新。

如果没有行被更新，则领取失败。

```sql
COMMIT;
```

实际实现还必须加载对应的 event、envelope 和 payload，并执行现有 digest 验证，然后才能将 intent 传递给编译器。

完整性检查失败不得导致成功交付。

### 5.4 租约续期

续期要求：

- `outbox_row` 匹配。
- `lease_owner` 匹配。
- `lease_token` 匹配。
- 当前状态为 `leased`。
- 租约尚未过期。

续期将过期时间延长至当前时间戳之后五分钟。

已被其他进程重新领取的租约，原持有者不能续期。

### 5.5 租约过期与崩溃恢复

进程崩溃后，该行会保留在 `leased` 状态。

下一个领取者可以在以下条件满足时重新领取：

```sql
lease_expires_at_ns <= :now_ns
```

回收操作作为原子领取事务的一部分执行。

不需要后台 worker。

下一次调用 `brain-cli compile` 时可以恢复过期租约。

租约过期并不意味着之前的编译失败。之前的进程可能恰好在崩溃之前提交了编译效果。

因此，每个被重新领取的事件在应用新的编译效果之前，MUST 经过编译效果幂等性检查。

### 5.6 租约 token 栅栏

消费者发起的每一次状态变更都必须包含 lease token。

持有过期或已被替换 token 的消费者不能：

- 续租。
- 重试。
- 确认。
- 将事件移入死信状态。

这可以防止过期进程修改当前已由另一个调用持有的交付任务。

## 6. 消费者契约

### 6.1 消费者身份

消费者仍然是：

`brain-cli compile`

本提案不引入守护进程、worker 进程或独立 drainer。

消费者一次只负责一个交付尝试。

### 6.2 建议的执行顺序

新的执行顺序如下：

1. 使用现有原子接受操作接受事件。
2. 领取对应的 compile intent。
3. 验证 payload digest 和 envelope 完整性。
4. 检查持久化编译效果账本。
5. 如果同一事件身份和 digest 的效果已经存在，则跳过重复效果应用。
6. 否则，执行编译阶段。
7. 在权威 storage 数据库中，将持久化编译效果及其幂等性记录原子提交。
8. 使用当前 lease token 确认 outbox intent。
9. 返回编译结果。

现有 receipt 可见性检查不能替代 claim。

### 6.3 编译事务边界

以下数据库仍然彼此独立：

| 数据库 | 职责 |
|---|---|
| Event-store SQLite | Accepted event、payload、outbox、delivery state |
| `--store` SQLite | 持久化编译存储效果 |
| Temporary admission SQLite | 每次运行使用的 admission 决策和临时状态 |

只有在持久化编译效果提交之后，才能确认 outbox intent。

MUST NOT 在编译器执行之前确认。

MUST NOT 将其视为 storage 数据库提交事务的一部分。

### 6.4 持久化编译效果账本

在以下两个步骤之间可能发生崩溃：

1. Storage 数据库提交编译效果。
2. Event-store 数据库提交 acknowledgement。

下一次调用会重新领取该 intent。

如果没有与编译效果处于同一事务的独立持久化幂等记录，这个执行序列可能造成重复编译。

因此，本提案要求在权威 `--store` 数据库中建立持久化账本。

建议 DDL：

```sql
CREATE TABLE IF NOT EXISTS compile_effect_ledger (
    event_row INTEGER PRIMARY KEY,
    payload_digest TEXT NOT NULL,
    committed_at_ns INTEGER NOT NULL
);
```

编译器集成 MUST 确保该账本的插入与持久化编译效果在同一个 SQLite 事务中提交。

事务契约：

```sql
BEGIN IMMEDIATE;

-- Verify whether the event already has a durable compile effect.
SELECT event_row, payload_digest
FROM compile_effect_ledger
WHERE event_row = :event_row;

-- If absent:
--   Perform the durable compile writes.
--   Insert the compile-effect ledger record.

INSERT INTO compile_effect_ledger (
    event_row,
    payload_digest,
    committed_at_ns
)
VALUES (
    :event_row,
    :payload_digest,
    :now_ns
);

COMMIT;
```

以上内容是事务契约，并不表示现有 `prepare_version` 实现已经支持这种集成。

实现必须在账本所代表的全部持久化编译效果之间提供单一原子事务边界。

如果发现已有事件身份：

- Payload digest 匹配意味着持久化效果已经存在。
- Payload digest 不匹配属于完整性冲突，MUST fail closed。

实现 MUST NOT 为同一事件插入第二份效果。

### 6.5 Admission 数据库行为

现有每次运行使用的临时 admission 数据库继续保持临时性质。

本提案不会将它改为持久化数据库。

重试可以重新评估 admission，这与现有不跨编译调用保留临时数据库的设计理由一致。

但是，持久化 storage 效果必须继续受到 compile-effect ledger 的保护。

如果 admission 重新评估产生了与已提交效果不兼容的结果，编译器不得静默覆盖已有效果。它必须识别已经存在的持久化事件身份，并返回之前已提交的结果，或者 fail closed。

### 6.6 确认契约

确认操作为：

`ack_compile_intent(outbox_row, lease_token)`

其条件为：

- 当前状态为 `leased`。
- Lease token 匹配。
- 持久化编译效果存在。
- Compile-effect payload digest 与已接受事件匹配。

成功确认时：

- 将状态改为 `delivered`。
- 清除 lease owner。
- 清除 lease token。
- 清除 lease expiry。
- 记录 `delivered_at_ns`。
- 更新 `updated_at_ns`。

所有变更都在同一个 event-store SQLite 事务中执行。

确认操作必须具有幂等性。

对于已经处于 delivered 状态的行，如果请求标识的是同一个事件，并且持久化效果已经过验证，则重复确认应作为幂等成功接受。

对于非 delivered 行，使用过期 token 的请求会被拒绝。

### 6.7 交付保证

最终提供的保证为：

- 至少一次 intent 交付。
- 有效租约所有权互斥。
- 持久化编译效果去重。
- 幂等 acknowledgement。
- 通过租约过期实现崩溃恢复。

这并不声称能够在相互独立的 event-store 和 storage 数据库之间实现分布式 exactly-once 事务处理。

Compile-effect ledger 提供持久化幂等边界，使重复交付能够安全处理。

## 7. ProcessingState 关系

现有枚举为：

```rust
pub enum ProcessingState {
    Pending,
    Suppressed,
    Processing,
    Compiled,
    DeadLetter,
}
```

它存储在：

`accepted_events.processing_state_json`

当前接受路径写入 `Pending`。

已观察到的实现没有将它推进到其他状态的写入路径。

### 7.1 选定策略：交付状态独立

`ProcessingState` 和 outbox `status` MUST 保持独立。

MUST NOT 采用双写方式尝试保持两个状态机同步。

两者的职责如下：

| 字段 | 职责 |
|---|---|
| `accepted_events.processing_state_json` | 现有业务处理状态 |
| `compile_outbox.status` | 持久化交付所有权与确认 |
| `compile_effect_ledger` | 持久化编译效果幂等性 |

交付状态机 MUST NOT 悄然将 `ProcessingState::Pending` 解释为 outbox intent 可以领取的证明。

同样，MUST NOT 仅仅因为 `status = 'delivered'` 就推断 `ProcessingState::Compiled`。

未来如果需要协调业务处理状态与交付状态，必须另行设计并获得批准。

## 8. Event-Store API 边界

当前 `EventStore` trait 包含：

- `accept`
- `status`
- `replay`

以下是建议增加的操作，初始阶段属于 SQLite 实现：

| 操作 | 职责 |
|---|---|
| `claim_next_compile_intent` | 互斥领取并创建租约 |
| `renew_compile_intent_lease` | 租约续期 |
| `ack_compile_intent` | 幂等确认 |
| `retry_compile_intent` | 重试调度 |
| `recover_expired_compile_leases` | 过期租约恢复 |
| `redrive_dead_letter_compile_intent` | 显式的操作人员重新投递 |

现有 `pending_compile_intents()` MUST 继续作为只读快照 API。

MUST NOT 为它赋予隐藏的 claim 或 acknowledgement 行为。

未来对 `EventStore` trait 的变更需要单独进行接口审查。本提案不会悄然扩展该 trait。

## 9. 迁移方案

迁移 MUST 分阶段进行。

生产代码变更不属于本文档范围。

### Phase 0 — 基线保留

记录基线：

```bash
git rev-parse origin/main
```

预期：

```text
818b700c93204d2b46ff1e95c2aea1269d21cfef
```

检查当前 schema 和现有测试：

```bash
git grep -n "compile_outbox" -- crates
git grep -n "pending_compile_intents" -- crates
git grep -n "compile_outbox_no_update" -- .
```

验收条件：

- 已理解现有三写原子性行为。
- 保留现有只读快照行为。
- 本阶段不修改生产实现。

### Phase 1 — Schema 迁移

引入版本化迁移。

验收命令：

```bash
cargo test -p memory-event-store-sqlite
```

还必须增加以下迁移测试：

1. 全新数据库初始化。
2. 现有数据库迁移。
3. 重复初始化。
4. 历史 accepted-event 回填。
5. 不产生重复 outbox 行。
6. 保留现有 outbox 顺序。
7. 不可变身份触发器强制执行。
8. 交付状态约束强制执行。

迁移必须在包含现有事件和 outbox intents 的数据库上进行测试。

失败处理：

- 停止迁移。
- 保留原始数据库。
- 不得手动删除或重写历史 outbox 行。
- 如需回滚，恢复迁移前的数据库备份。

### Phase 2 — Claim 和租约操作

实现 delivery API 和互斥领取行为。

验收条件：

- 两个独立连接不能同时拥有同一个有效租约。
- 有效租约在过期之前不能被抢占。
- 过期租约可以被重新领取。
- 过期 token 不能续租或确认。
- 事件顺序保持确定性。

运行：

```bash
cargo test -p memory-event-store-sqlite --test outbox_atomicity
```

失败处理：

- 停止启用新的消费者路径。
- 保留 pending intents。
- 不得确认未经验证的交付。

### Phase 3 — 编译效果幂等性

引入 storage 侧 compile-effect ledger。

验收条件：

- 新事件产生一份持久化编译效果。
- 使用相同事件和 digest 重新处理时，不会产生重复效果。
- 使用相同事件但不同 digest 重新处理时，fail closed。
- 在 storage 提交之后、acknowledgement 之前发生进程崩溃，不会导致持久化编译效果重复。
- 临时 admission 状态继续保持每次运行独立。

本阶段需要在 storage-commit/acknowledgement 边界附近增加专门的崩溃注入测试。

不能仅仅因为 ACK 测试通过，就认定本阶段完成。

### Phase 4 — 消费者集成

修改 `brain-cli compile` 路径，使其使用 claim、续租和 acknowledgement。

验收条件：

- Compile 命令领取其 intent。
- 编译器接收经过验证的已领取 intent。
- 成功的持久化编译会被确认。
- 编译失败会被重试。
- 崩溃后的编译可以恢复。
- 已提交的编译效果会在重新执行之前被识别。

运行：

```bash
cargo test -p memory-event-store-sqlite --test outbox_atomicity
cargo test -p memory-compiler
cargo test -p brain-cli
```

### Phase 5 — 运行验证

测试以下场景：

| 场景 | 预期结果 |
|---|---|
| 两个并发 compile 调用 | 只有一个有效租约 |
| 消费者在编译之前退出 | 租约最终可以被重新领取 |
| 消费者在 storage commit 之前的编译过程中退出 | 重试可以执行编译 |
| 消费者在 storage commit 之后、ACK 之前退出 | 重试识别已有效果并执行 ACK |
| ACK 提交两次 | 幂等成功 |
| 重新领取之后提交过期 ACK | 被拒绝 |
| 十次尝试均失败 | 进入死信 |
| 显式重新投递死信 | 返回 pending |

只有在这些测试通过并且 Owner 批准最终实现之后，才可以考虑将文档改为其他生命周期状态。

## 10. 回滚策略

回滚分为应用回滚和 schema 回滚。

### 10.1 应用回滚

在移除任何新的状态机 API 之前，必须先将消费者切回之前的只读快照路径。

但是，如果没有其他机制独立阻止重复编译，之前的消费者不能安全地替代对已交付 intents 的处理。

因此：

- 现有 pending intents 可以继续由之前的快照读取器读取。
- 不得盲目重新播放 delivered intents。
- 在移除 claim API 之前，必须先停止新的 claim 操作。
- 在确认重放安全之前，必须保留 compile-effect ledger。

### 10.2 Schema 回滚

首选方案是在保留新增 schema 的情况下执行应用回滚。

与删除交付列或删除 compile-effect ledger 相比，这种方式更安全。

只要以下任一情况仍然存在，就禁止破坏性 schema 回滚：

- Leased intents。
- Delivered intents。
- Dead-letter intents。
- 用于去重且仍然必需的 compile-effect ledger 记录。

如果明确授权执行完整回滚，则需要：

1. 停止所有 compile consumers。
2. 备份所有三个相关数据库。
3. 协调处理所有 leased intents。
4. 保留 compile-effect ledger。
5. 确认旧消费者无法重新播放任何 delivered intent。
6. 只有在此之后，才执行另行审查的 schema 降级。

数据库打开时，版本化迁移 MUST NOT 自动降级。

## 11. 现有测试变更

现有测试文件为：

`crates/memory-event-store-sqlite/tests/outbox_atomicity.rs`

以下五个测试名称定义了当前测试范围。

### 11.1 现有测试 1

`outbox_enqueue_and_business_commit_are_atomic`

保留此测试。

必要断言：

- 注入的 `BEFORE INSERT` 故障会中止事务。
- `accepted_events`、`event_payloads` 和 `compile_outbox` 的计数保持为 `(0, 0, 0)`。
- 成功接受会产生全部三条记录。
- 使用重复 idempotency key 再次接受不会产生重复 outbox 行。

### 11.2 现有测试 2

`outbox_claiming_is_not_exclusive_without_claim_state`

将当前的否定断言替换为肯定的互斥性断言。

必要断言：

- 第一个消费者成功领取一个 intent。
- 第二个消费者不能领取同一个有效 intent。
- 第一个消费者可以使用匹配的租约续期。
- 第二个消费者不能使用第一个消费者的 token。
- 过期 token 不能修改 intent。
- 租约过期后，该 intent 可以被重新领取。

测试名称应改为：

`outbox_claiming_is_exclusive_and_expired_leases_are_reclaimable`

### 11.3 现有测试 3

`outbox_acknowledgement_idempotency_is_not_implemented`

将当前的缺失断言替换为肯定的 ACK 断言。

必要断言：

- 没有持久化编译效果时，ACK 失败。
- 使用有效租约 token 和持久化效果时，ACK 成功。
- 对同一个已交付事件重复 ACK 时，幂等成功。
- 重复 ACK 不会创建另一条交付记录或编译效果。
- 重新领取 intent 之后，使用过期 token 的 ACK 不能确认该 intent。

测试名称应改为：

`outbox_acknowledgement_is_idempotent_and_requires_durable_compile_effect`

### 11.4 现有测试 4

`outbox_committed_intent_survives_process_crash`

保留其持久性断言并扩展测试范围。

必要断言：

- 已提交的 intent 在进程终止后仍然存在。
- Claim 在进程终止后仍作为持久化 leased 状态存在。
- 过期租约可以被重新领取。
- 被重新领取的 intent 保留其原始 `event_row` 和 `outbox_row`。
- 在进程终止之前已经提交的编译效果会在重试时被识别。
- 恢复过程不会创建重复编译效果。

测试名称应改为：

`outbox_committed_intent_survives_crash_and_recovers_without_duplicate_effect`

### 11.5 现有测试 5

`outbox_order_and_cursor_are_monotonic_across_retries`

保留现有物理顺序断言。

扩展验证以下内容：

- Claim 不修改 `event_row`。
- Claim 不修改 `outbox_row`。
- Retry 不创建另一个 intent。
- Reclamation 不创建另一个 event。
- 交付元数据不会变成逻辑 cursor。
- 排序仍然是 `event_row ASC, outbox_row ASC`。

### 11.6 其他必要测试

还需要以下测试：

| 测试 | 目的 |
|---|---|
| `outbox_lease_renewal_rejects_expired_owner` | 拒绝过期所有者续租 |
| `outbox_stale_owner_cannot_ack_reclaimed_intent` | 验证租约 token 栅栏 |
| `outbox_retry_backoff_is_enforced` | 验证重试调度 |
| `outbox_retry_limit_moves_intent_to_dead_letter` | 验证重试耗尽 |
| `outbox_dead_letter_redrive_requires_explicit_action` | 验证管理人员显式重新投递 |
| `outbox_compile_effect_is_deduplicated_after_ack_crash` | 验证跨数据库崩溃恢复 |
| `outbox_payload_digest_mismatch_fails_closed` | 保留完整性保证 |
| `outbox_schema_migration_is_idempotent` | 验证重复初始化 |

## 12. 明确的非目标与保留清单

本提案不改变以下现有架构。

| 现有机制 | 决定 |
|---|---|
| R14 `WAL LSN` | 不修改 |
| R14 `backend_epoch` | 不修改 |
| `PreparedHidden` | 不修改 |
| 双 `watermark` | 不修改 |
| `Snapshot+Delta` | 不修改 |

此外，本提案不：

- 引入第二个逻辑 Fence/Cursor 签发者。
- 引入 Storage 本地逻辑 generation 计数器。
- 使用 SQLite 行标识符替代 D 签发的逻辑 cursor 值。
- 将 `created_at` 变成排序权威。
- 引入守护进程或独立后台 worker。
- 将临时 admission 数据库改为持久化数据库。
- 改变现有 payload digest 验证策略。
- 删除 `compile_outbox.event_row` 上现有的唯一约束。
- 删除现有 `ON DELETE RESTRICT` 关系。
- 改变 `ProcessingState` 的业务语义。
- 声称能够在相互独立的 SQLite 数据库之间实现分布式 exactly-once 事务。

## 13. Owner 审查验收标准

只有满足以下条件，设计才具备进入实施审查的条件：

| ID | 审查条件 |
|---|---|
| A1 | Owner 接受四状态交付模型 |
| A2 | Owner 接受五分钟租约和 60 秒续租间隔 |
| A3 | Owner 接受十次尝试的重试上限 |
| A4 | Owner 接受 Storage 本地交付簿记 |
| A5 | Owner 接受持久化 compile-effect ledger |
| A6 | Owner 接受独立的 ProcessingState 策略 |
| A7 | Owner 接受移除过时的整体 no-update 触发器假设 |
| A8 | Owner 接受分阶段迁移与回滚流程 |
| A9 | Owner 接受采用持久化效果去重的至少一次交付机制 |

### 13.1 关键实施门槛

最重要的实施门槛是 compile-effect ledger 与持久化编译写入之间的原子性。

如果 ledger 可以独立于编译效果提交，则该设计无法提供所要求的重复效果保护。

如果编译效果可以独立于 ledger 提交，则该设计同样无法提供所要求的重复效果保护。

在新消费者被认为安全之前，MUST 通过崩溃注入测试证明这一边界。

### 13.2 生命周期

**Status: CANDIDATE**

本文档仅描述一项拟议设计。

本文档不声称已经完成任何实现、迁移执行、测试成功或 Owner 批准。

生产实施之前需要获得 Owner 的明确批准。
