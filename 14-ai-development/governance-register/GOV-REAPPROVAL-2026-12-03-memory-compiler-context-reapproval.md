---
document_metadata:
  domain: ai-development
  role: review-report
  steward: "USER-PRINCIPAL-DELEGATED (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
---

# 2026-12-03 Memory Compiler 与 Memory Context 文档重批记录

## 1. 记录目的与责任主体

本记录用于追溯 `origin/main` 基线 `77d679e8fd8db49494c2d59581a1e4ac9ff8224f` 上六份治理文档的结构与元数据核对，以及对应的 approval front-matter 更新。

基线时间：`2026-12-03T13:46:20+08:00`。

工作树状态：detached at `77d679e8fd8db49494c2d59581a1e4ac9ff8224f`。

本次 actor：

`USER-PRINCIPAL-DELEGATED`

由协调会话代为行使。

本次操作不构成 Architecture Owner 的独立签署，不构成第三方批准，也不构成独立评审。

**仅完成结构/元数据核对，未做语义级独立评审。**

本记录不得被解释为独立评审意见、语义正确性确认或代码实现一致性证明。

## 2. 重批机制与规范依据

本次重批依据以下仓库内规范及门禁实现。

### 2.1 重批触发与状态要求

`00-governance/architecture-document-management-policy.md:191`（L1）规定：

当 `approval_scope` 内的内容在 `approved_version` 之后发生变化时：

- `modification_status` MUST 为 `Pending-Reapproval`。
- `approval_applicability` MUST 为 `Not-Applicable-To-Current-Version`。
- 历史 Approved 记录必须保留，不得改写。

该要求适用于内容变更后、尚未完成新批准时的 stale 标记阶段：旧 pin 必须保留为历史批准所对应的版本依据，当前版本必须标记为待重批且不适用于当前版本。它不禁止在明确的新批准动作发生后，以新的 `approved_version` 替换 front-matter 中的旧 pin。

同一文件 `:195` 规定：

- `scheme: git` 时，`approved_version.value` MUST 为完整 40-hex commit id。
- 正文哈希按 §9.1 规范化计算：CRLF/CR 转换为 LF；忽略行尾空格和制表符；忽略首尾空行；其余内容逐字节处理。

### 2.2 Schema 约束

`00-governance/architecture-document-metadata.schema.yaml:92-139` 定义：

- `approved_version` 支持 `git` 和 `content-hash`，其 `value` 为 string 或 null。
- `approval_scope.type` 仅允许 `Full-document`。
- `approval_applicability` 允许：
  - `Applicable-To-Current-Version`
  - `Not-Applicable-To-Current-Version`
- `modification_status` 枚举包含 `Unchanged`。

### 2.3 门禁实际判定

`scripts/check_document_management.py:1338-1456`（DM-10）实际判定：

1. 比较 pin 时点文件正文的 `body_hash` 与当前正文的 `body_hash`。
2. 两者不相等时，文件处于 stale 状态。
3. stale 时必须同时满足：
   - `modification_status: Pending-Reapproval`
   - `approval_applicability: Not-Applicable-To-Current-Version`
4. 不 stale 时，如果 applicability 仍为 `Not-Applicable-To-Current-Version`，门禁仅记录 note；这种保守状态允许存在。

`scripts/check_document_management.py:1116-1122`（DM-03）规定，Approved 文件必须提供：

- `approved_version.value`
- `approval_scope.type`
- `approval_applicability`

### 2.4 本次重批的实际操作定义

本仓库门禁没有独立的「重批登记表」机制，也没有作为门禁输入的批准载体文件。

本次重批是在明确的新批准动作下，直接更新六份目标文件各自的 approval front-matter：

- `decision_status: Approved`
- `approver: USER-PRINCIPAL-DELEGATED`
- `decision_date: "2026-12-03"`
- `approved_version.scheme: content-hash`
- `approved_version.value` 设置为该文件当前正文按门禁 `body_hash` 规则计算所得的哈希
- `approval_scope.type: Full-document`
- `approval_applicability: Applicable-To-Current-Version`
- `modification_status: Unchanged`

因此，本次重批以新的 `approved_version` 覆盖各文件 front-matter 中的旧 pin，属于新的批准动作。旧 pin 的具体值保留在本记录 §3 的逐文件对照表中，作为历史批准版本的证据；不得将本次操作描述为旧 pin 从未变更，也不得把新批准动作与此前的历史批准混为一谈。

L1 所要求保留的历史 Approved 记录，是指内容变更后 stale 阶段的历史批准依据不得被伪造或抹去；本次记录通过保留旧 pin 值及对应文件、提交信息，提供该历史对照。新批准完成后，front-matter 的当前 `approved_version` 指向本次批准所对应的正文版本。

本记录只作为 `evidence_reference` 指向的可追溯载体，不是门禁输入，也不替代目标文件自身的 front-matter。

**本记录不是门禁输入，门禁只读 front-matter。**

## 3. 本轮六份文件的逐文件核对记录

基线：

`77d679e8fd8db49494c2d59581a1e4ac9ff8224f`

下表中的 blob SHA 是目标文件在基线中的 blob SHA；merge commit 是引入相应变更的合并提交。旧 `approved_version` 是本次重批前的历史 pin。当前正文哈希为按门禁 `body_hash` 规则计算的值。

| 文件路径 | 被审阅的确切 SHA（blob / merge commit） | 旧 approved_version（content-hash） | 当前正文哈希 | 核对范围 | 未核对范围 |
|---|---|---|---|---|---|
| `04-memory-compiler/README.md` | blob: `793c8b23fa6ec2dfdf9537e295913272e049c510`；merge: `ccf78a534f96eccb6c321de6ed71457f7c886a71`（#2454） | `367acd663af41085a5c580105d245deec37c52682cf7c08ca9494547f53a58ca` | `bad5cd8c2a426ed2a439342d0fdf1c62ef17897974d3cd5e9f2a4855ab0bf99e` | 结构/元数据/双语配对/链接完整性 | 语义正确性；与代码实现的一致性结论是否成立 |
| `docs/en/04-memory-compiler/README.md` | blob: `7d23c934adba7131678e2c103b88eb17f72ac2f0`；merge: `ccf78a534f96eccb6c321de6ed71457f7c886a71`（#2454） | `06e66a08bca13210af704ee6c113553beff619e9da4ed259784ae60dcb53e43d` | `520e9b01baa6e3c1c88aea190cfd6f1fdf6a168fbee38d81270e1acbb27650dd` | 结构/元数据/双语配对/链接完整性 | 语义正确性；与代码实现的一致性结论是否成立 |
| `docs/zh-CN/04-memory-compiler/README.md` | blob: `d1beced7d756f991f2f5d1ab69215c0a48cdd577`；merge: `ccf78a534f96eccb6c321de6ed71457f7c886a71`（#2454） | `2e1ec23789727ae50107dd713ed8bdb5024f76d8e58cd9132e855888eb3edcad` | `4bc5e1891bed49886e0667978c374a217aa2d31e9ac36bcd534dcb5579fb7ef9` | 结构/元数据/双语配对/链接完整性 | 语义正确性；与代码实现的一致性结论是否成立 |
| `06-memory-context/context-architecture.md` | blob: `3b4dc928028a086260692680e59908934545bd48`；merge: `087cba0ebd57423c92cb708df3220e320272892e`（#2459） | `5e4f3a3934209a882681cd258a159c8a426f48ec0683d45f396aba9019c12cf7` | `a12f525426264b25a0e3023f9dcd588df66543b0bae073b00e7b17241d6e26e1` | 结构/元数据/双语配对/链接完整性 | 语义正确性；与代码实现的一致性结论是否成立 |
| `docs/en/06-memory-context/context-architecture.md` | blob: `55e1be7941c6b7ab5ad501c8edfa7c9a8027d9ae`；merge: `087cba0ebd57423c92cb708df3220e320272892e`（#2459） | `5e4f3a3934209a882681cd258a159c8a426f48ec0683d45f396aba9019c12cf7` | `a12f525426264b25a0e3023f9dcd588df66543b0bae073b00e7b17241d6e26e1` | 结构/元数据/双语配对/链接完整性 | 语义正确性；与代码实现的一致性结论是否成立 |
| `docs/zh-CN/06-memory-context/context-architecture.md` | blob: `20d90ab2a18255826d1ab33477a7cc67cfe1701a`；merge: `087cba0ebd57423c92cb708df3220e320272892e`（#2459） | `11e908a314962ac9514606cd525b1b7f302166f858df0f9f53801fef0fb7cec1` | `02c47470f4073da93302b0b5d39d039a21afa4219d82e669e48ea0e9708ac9d2` | 结构/元数据/双语配对/链接完整性 | 语义正确性；与代码实现的一致性结论是否成立 |

### 3.1 核对范围说明

表格中的逐文件核对范围均限定为：

1. **结构核对**：文档及 front-matter 的结构性信息。
2. **元数据核对**：approval 相关字段、状态值、版本 pin 和 evidence reference 的字段设置。
3. **双语配对核对**：上述文件在英文、中文目录中的配对关系。
4. **链接完整性核对**：文档引用路径及 evidence reference 的完整性。

### 3.2 未核对范围说明

表格中的逐文件未核对范围均包括：

1. **语义正确性**：未对文件中的技术论断、架构描述、规范性内容进行语义级独立评审。
2. **与代码实现的一致性结论是否成立**：未验证文档描述是否与当前 Rust workspace、实际运行行为、测试结果或实现状态一致。

因此，逐文件记录中的核对范围不构成语义正确性或代码实现一致性结论。

## 4. 四项机检与结果记录

以下四项机检由对应脚本在 PR head 上执行：

- `scripts/check_document_management.py`
- `scripts/check_bilingual_docs.py`
- `scripts/check_line_endings.py`
- `scripts/check_markdown_link_integrity.py`

机检结果记录于 PR 正文。

本记录不预先宣称上述检查通过，也不预先宣称 PR head 满足全部门禁要求。实际结果以 PR head 上的执行结果为准。

## 5. Actor 与自授权治理约束

本次 actor 为：

`USER-PRINCIPAL-DELEGATED`

由协调会话代为行使。

本记录不将协调会话描述为独立 Architecture Owner，不将代理执行描述为第三方批准，也不声称存在独立评审。

必须遵守：

`14-ai-development/governance-register/GOV-NC-2026-11-20-SELF-AUTH-002.md`

该治理登记已将冒充自授权（self-authorization misrepresentation）定为缺陷。

因此：

- 不得将本次 delegated actor 表述为独立 Architecture Owner。
- 不得将 front-matter 的 Approved 状态解释为独立评审已经发生。
- 不得将本记录的存在解释为第三方批准。
- 不得将本次结构/元数据核对扩大解释为语义评审或实现一致性验证。
- 不得在后续 PR 描述中使用超出本记录实际核对范围的批准声明。

## 6. 本记录不能替代的独立评审事项

本记录不能替代以下后续工作：

1. 对 `04-memory-compiler/README.md` 及其英文、中文配对文件进行语义正确性评审。
2. 对 `06-memory-context/context-architecture.md` 及其英文、中文配对文件进行语义正确性评审。
3. 独立核对上述六份文档与对应代码实现、测试、实际运行行为之间的一致性。
4. 核实双语文档的技术语义是否等价，而不仅仅是文件配对和结构完整。
5. 由具有相应授权的责任主体完成所需的独立评审和批准程序。
6. 对任何后续发现的语义问题或实现不一致问题，另行记录、修订和处理。

在这些事项完成之前，不得引用本记录作为它们已经完成的证明。

## 7. 历史遗留 Pending-Reapproval 文件的边界

基线中另有六份 Pending-Reapproval 文件，本轮不处理，仅作为状态边界对照：

- #2401 的四个 protocol-index 文件：合并前即为 Draft/Pending-Reapproval，自 `a8cb09165f` 起。
- #2442 的两个 architecture-freeze-v3-contract 文件：合并前即为 Approved/Pending-Reapproval。

上述六份文件不属于本次六文件重批范围。

本次记录不改变它们的状态，不更新它们的 `approved_version`，也不对其作出批准结论。

## 8. 结论与证据边界

本次记录确认的事项仅限于：

- 已明确六份目标文件及其基线 blob SHA。
- 已明确引入变更的 merge commit。
- 已保留旧 `approved_version` 与当前正文哈希的逐文件对照。
- 已明确本次新批准动作所使用的 front-matter 字段。
- 已明确结构、元数据、双语配对和链接完整性的逐文件核对范围。
- 已明确未进行语义级独立评审及代码实现一致性验证。
- 已明确 actor 为 `USER-PRINCIPAL-DELEGATED`，由协调会话代为行使。
- 已明确四项机检应在 PR head 上执行，结果记录于 PR 正文。

本记录本身的状态为：

- Approval: Draft
- Evidence verification: Unverified
- Usage: Active
- Modification: Modified
- Canonical status: Non-Canonical
- Normative status: Informative

**本记录不是门禁输入，门禁只读 front-matter。**

六份目标文件是否通过文档管理门禁及相关机检，最终以 PR head 上的实际 front-matter 和机检运行结果为准。

本记录不预先宣称门禁通过，也不宣称本轮已完成语义级独立评审。
