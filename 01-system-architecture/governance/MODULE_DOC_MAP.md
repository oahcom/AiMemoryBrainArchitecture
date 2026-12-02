# Module to Documentation Layer Mapping

- Document ID: ARCH-MODULE-DOC-MAP-001
- Version: 1.0
- Status: DECIDED

## 1. 目的与结论 / Purpose and Conclusion

**结论：当前仓库的十四个 crate 与十四个文档层构成一一对应的 14↔14 双射。**

本文件是 P4 文档层与代码模块映射清单（§A.6）。

目的：

- 消除没有代码归属的文档幽灵。
- 消除没有文档归属的代码孤儿。
- 建立 crate 到文档层的正向映射。
- 建立文档层到 crate 的反向映射。
- 为 CI 提供可执行的双向一致性检查。

本映射以仓库实际存在的 crate 和文档目录为依据。

顶层编号目录是规范正文（canonical）。

`docs/en/<层>/` 与 `docs/zh-CN/<层>/` 是双语镜像。

`12-testing-and-acceptance` 是特殊情况：仓库根目录不存在该目录，当前存在的路径为 `docs/zh-CN/12-testing-and-acceptance`。

该特殊路径仍属于本次十四层映射。

English:

This document establishes a one-to-one mapping between fourteen Rust crates and fourteen documentation layers. It prevents documentation layers without code ownership and code crates without documentation ownership. The canonical numbered directories and the existing mirrored testing documentation path are treated according to their actual repository locations.

## 2. 双射主表 / Bijection Table

| # | 文档层目录 | 文档根路径 | 承载 crate | crate 职责 | 文档职责 | 双向状态 |
|---:|---|---|---|---|---|---|
| 1 | `00-governance` | `00-governance` | `memory-authorization` | 授权与权限策略 | 治理规则与授权约束 | DECIDED |
| 2 | `01-system-architecture` | `01-system-architecture` | `bmcp-server` | BMCP 服务承载 | 系统架构与服务边界 | DECIDED |
| 3 | `02-domain-model` | `02-domain-model` | `memory-domain` | 领域类型与领域实体 | 领域模型与概念约束 | DECIDED |
| 4 | `03-memory-brain` | `03-memory-brain` | `memory-store` | Memory Store 承载 | Memory Brain 核心概念与整体组织 | DECIDED |
| 5 | `04-memory-compiler` | `04-memory-compiler` | `memory-compiler` | 编译阶段处理 | 编译流程与编译约束 | DECIDED |
| 6 | `05-memory-runtime` | `05-memory-runtime` | `memory-runtime` | 运行时处理 | Runtime 行为与运行时约束 | DECIDED |
| 7 | `06-memory-context` | `06-memory-context` | `memory-context` | Context 管理与投递生命周期 | Context 模型与上下文交付约束 | DECIDED |
| 8 | `07-agent-integration` | `07-agent-integration` | `agent-integration` | Agent 集成 | Agent 接入与集成边界 | DECIDED |
| 9 | `08-bmcp-protocol` | `08-bmcp-protocol` | `bmcp-protocol` | BMCP 协议类型与契约 | 协议结构与协议约束 | DECIDED |
| 10 | `09-security-governance` | `09-security-governance` | `memory-storage` | Memory Storage 承载 | 安全治理与存储访问约束 | DECIDED |
| 11 | `10-storage-consistency` | `10-storage-consistency` | `memory-storage-sqlite` | SQLite 存储实现 | 存储物理一致性与持久化约束 | TO_VALIDATE |
| 12 | `12-testing-and-acceptance` | `docs/zh-CN/12-testing-and-acceptance` | `brain-cli` | 命令行入口 | 测试与验收规范 | TO_VALIDATE |
| 13 | `13-engineering-decisions` | `13-engineering-decisions` | `memory-event-store` | Event Store 承载 | 工程决策与技术裁定 | DECIDED |
| 14 | `14-ai-development` | `14-ai-development` | `memory-event-store-sqlite` | SQLite Event Store 实现 | AI 开发治理与工程执行约束 | DECIDED |

English:

The table contains exactly fourteen rows. Each crate appears once and each documentation root appears once. `TO_VALIDATE` records known documentation completeness or path-layout gaps; it does not invalidate the structural 14-to-14 mapping.

## 3. 三个幽灵模块的归属 / Ownership of Three Ghost Modules

以下三个逻辑模块均由 `memory-runtime` 内部承载：

| 逻辑模块 | 归属 |
|---|---|
| `Memory Lifecycle Manager` | `memory-runtime` |
| `Activation Policy Engine` | `memory-runtime` |
| `Retrieval Engine` | `memory-runtime` |

这三个名称不构成新增 crate 的授权。

MUST NOT：

- 为 `Memory Lifecycle Manager` 新建 crate。
- 为 `Activation Policy Engine` 新建 crate。
- 为 `Retrieval Engine` 新建 crate。
- 将三个逻辑模块错误登记为独立承载 crate。

这些逻辑模块在文档层面可以独立描述，但代码归属统一为 `memory-runtime`。

English:

`Memory Lifecycle Manager`, `Activation Policy Engine`, and `Retrieval Engine` are internal responsibilities of `memory-runtime`. They do not authorize new crates. Their documentation may describe separate logical responsibilities, but their code ownership remains within `memory-runtime`.

## 4. 映射判据 / Mapping Criteria

### 4.1 有归属 / Mapped

一个 crate 或文档层被视为有归属，必须同时满足：

1. crate 在双射主表中出现。
2. 对应文档根路径存在。
3. 文档根路径是目录。
4. crate 与文档层之间只有一条映射关系。

仅在表格中写出名称，不代表实际路径存在。

English:

A mapping is valid only when the crate appears in the table, its documentation root exists as a directory, and the relationship is unique.

### 4.2 文档幽灵 / Documentation Ghost

满足以下任一条件即属于文档幽灵：

- 文档层指向不存在的路径。
- 文档层指向非目录路径。
- 文档层没有对应 crate。
- 文档层与另一行重复映射同一 crate。

文档目录存在但内容为空壳，也属于需要治理的文档幽灵或文档完整性缺口。

目录存在不等于文档内容完整。

### 4.3 代码孤儿 / Orphan Crate

满足以下任一条件即属于代码孤儿：

- crate 未出现在双射主表。
- crate 没有唯一文档层归属。
- crate 与其他 crate 被错误合并到同一映射行。

English:

A documentation ghost is a missing, non-directory, unowned, duplicated, or empty-shell documentation layer. An orphan crate is a crate without exactly one documentation-layer mapping.

## 5. 已知缺口 / Known Gaps

以下缺口必须如实登记，不得因双射判定而掩盖。

### 5.1 `10-storage-consistency` 文档缺口

当前 `10-storage-consistency` 仅有一篇文档：

`storage-physical-consistency-contract.md`

§A.6 要求的四篇 P0 存储文档中，另外三篇尚未落盘。

状态：

`TO_VALIDATE`

这是文档完整性缺口，不改变该文档层与 `memory-storage-sqlite` 的一对一映射。

### 5.2 `12-testing-and-acceptance` 路径缺口

仓库根目录不存在：

`12-testing-and-acceptance`

当前实际存在：

`docs/zh-CN/12-testing-and-acceptance`

另有英文镜像：

`docs/en/12-testing-and-acceptance`

本映射采用实际存在的中文路径：

`docs/zh-CN/12-testing-and-acceptance`

状态：

`TO_VALIDATE`

不得将不存在的根目录写入文档根路径列。

### 5.3 双射结论 / Bijection Conclusion

以上两个缺口必须持续登记，但不影响当前 14↔14 双射判定：

- crate 数量为 14。
- 文档层数量为 14。
- 每个 crate 仅出现一次。
- 每个文档根路径仅出现一次。
- 所有映射路径均必须通过实际目录存在性检查。

English:

The storage documentation is incomplete: only `storage-physical-consistency-contract.md` exists in `10-storage-consistency`, while three of the four required P0 storage documents have not been written. The testing documentation root also remains under `docs/zh-CN/12-testing-and-acceptance`, not at the repository root. Both are `TO_VALIDATE` gaps and do not invalidate the structural bijection.

## 6. 校验方式 / Validation

统一校验脚本：

`scripts/ci/check_module_doc_map.py`

执行方式：

```bash
python scripts/ci/check_module_doc_map.py
```

Ubuntu：

```bash
python3 scripts/ci/check_module_doc_map.py
```

脚本检查四件事：

1. 所有映射 crate 的 `crates/<name>/Cargo.toml` 必须存在。
2. 每个映射文档根路径必须存在且为目录。
3. crate 集合与文档层集合必须构成双射：不得重复、不得遗漏，必须逐行配对，且两个集合大小相等。
4. 表格行数必须等于 `crates/*` 下实际带有 `Cargo.toml` 的目录数。

### 6.1 退出码 / Exit Codes

| 退出码 | 语义 |
|---:|---|
| 0 | 全部检查通过 |
| 1 | 检测到映射违规 |
| 2 | 输入缺失或无法解析 |

### 6.2 输出契约 / Output Contract

每项检查必须输出：

- `PASS <check-id> <detail>`
- `FAIL <check-id> <detail>`

最终输出：

```text
RESULT: PASS (N rows, N crates, N doc roots)
```

或者：

```text
RESULT: FAIL (k problems)
```

其中 N 为实际统计值，k 为发现的问题数量。

English:

The CI script validates crate manifests, documentation-root directories, row-by-row bijection, and total row count against actual workspace crate directories. Exit code 0 means PASS, 1 means mapping violations, and 2 means missing or unparseable inputs.

## 7. 变更规则 / Change Rules

以下变更必须同步更新本文件和校验结果：

- 新增 crate。
- 删除 crate。
- 新增文档层。
- 删除文档层。
- 移动文档根路径。
- 修改 crate 的文档归属。
- 修改一个文档层的承载 crate。

新增 crate 或文档层必须在同一次变更内更新本表。

不得先合入 crate 或文档层，再通过后续变更补齐映射。

每次映射变更必须满足：

1. 更新本文件双射主表。
2. 保持 crate 与文档层一一对应。
3. 确认文档根路径存在。
4. 运行 `scripts/ci/check_module_doc_map.py`。
5. 校验退出码为 0。

未同步更新本表，或者校验失败，门禁必须 FAIL。

English:

Any addition, removal, relocation, or reassignment of a crate or documentation layer requires updating this table in the same change. The mapping checker must pass before the change can be accepted.

## 8. 状态定义 / Status Definitions

| 状态 | 含义 |
|---|---|
| `DECIDED` | 映射关系已裁定 |
| `TO_VALIDATE` | 存在待验证的文档完整性或路径缺口 |
| `OPEN` | 映射尚未确定 |

本文件的结构性映射为 DECIDED。

`10-storage-consistency` 的文档完整性及 `12-testing-and-acceptance` 的路径布局仍为 TO_VALIDATE。

不得将结构性双射 PASS 解释为所有文档内容均已完成。
