---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: decision-record
  lifecycle:
    approval:
      decision_status: Under-Review
      evidence_reference:
        - "commit:21e71a403d51f6c1dee5e1a16e025dc256c95b90（采集时点 2026-12-02T01:00+08；此后 origin/main 前进至 c91bb39b872e7a28b5ef7e7931d5ac551e20860c，本裁定以采集时点 sha 为准）"
        - "08-bmcp-protocol/errata/1.2.17-errata-01-owner-snapshot-i-inventory-epoch-alias.en.md"
        - "08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json"
        - "08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json"
        - "crates/bmcp-protocol/src/lib.rs"
        - "crates/bmcp-protocol/tools/gen_branch_specs.py"
        - "crates/bmcp-protocol/src/unified_1_2_17.rs"
        - "08-bmcp-protocol/tests/conformance/unified_1_2_17/"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-01"
      last_verification_note: "路径、行号及所列内容以本次核对的 origin/main @ 21e71a403d 为准；统计性偏差数据未独立复算。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: "本文件首次确立 BMCP conformance claims、版本轴及结构性验证能力的治理裁定。"
      effective_date: "2026-12-01"
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "BMCP conformance claims, protocol freeze evidence, version-axis interpretation, and owner-level implementation boundaries"
    canonical_scope_id: "ai-development/owner-ruling-bmcp-conformance-claims-2026-12-01"
    canonical_scope_keywords:
      - "BMCP"
      - "conformance"
      - "protocol freeze"
      - "errata authority"
      - "wire schema version"
      - "schema artifact revision"
      - "validation completeness"
    canonical_conflict_status: None
    normative_status: Informative
---

> STATUS: PROPOSED — awaiting Owner acceptance. This record is not an Owner approval and must not be cited as one.

# OWNER RULING — BMCP Conformance Claims and Protocol Freeze

## §0 引用基线与裁定边界

### 0.1 基线声明

本 ADR 以仓库 `AiMemoryBrainArchitecture` 的 `origin/main`，commit `21e71a403d` 为唯一证据基线。

**引用以本次核对版本为准。**

本文路径、行号和事实均以该基线为依据，不将其他分支、工作区状态或未提供的材料作为事实。

本 ADR 裁定五项内容：

1. I 分支 owner snapshot errata 的效力及字段绑定关系。
2. ADE TIER_1 的实现额外约束。
3. BMCP wire schema version 与 schema artifact revision 的双轨关系。
4. Conformance fixture 与可验证性声明的关系。
5. 表、schema、生成器和运行时校验器之间的结构性验证边界。

### 0.2 三处引用更正

**更正一：protocol-index 中 OPEN 登记的定位。**

`08-bmcp-protocol/protocol-index.md:299` 明确记载：

`Disposition: **DIVERGENT (recorded, OPEN)**.`

Lane D 原文将 `:277`、`:279`、`:299`、`:310` 均描述为仍登记 OPEN，不准确。

实际定位为：

- `:277`：1.2.16 delta 行。
- `:279`：`### The 1.2.17 delta and its divergences` 标题。
- `:299`：明确记载 `DIVERGENT (recorded, OPEN)`。
- `:310`：冲突登记表 C-f 行，涉及 `OWNER-SNAPSHOT-CONTRACT-1.2.18`。
- `:303-310`：冲突登记表所在范围。

因此，只有 `:299` 可直接作为当前 I 分支 OPEN 登记的证据。不得将上述其他行号作为相同登记状态的独立证据。

**更正二：canonical current version 引用漂移。**

`08-bmcp-protocol/protocol-index.md:114` 实际内容为：

`- \`bmcp.recovery-cutoff-1.0.5.schema.json\``

该位置不包含 `canonical current version: NOT DECLARED`。

该短语实际出现在 `protocol-index.md:305` 的冲突登记 C-a 行。该登记行将 `08-bmcp-protocol/protocol-index.md:114` 引作短语出处，但其引用与当前 `:114` 实际内容不符。

因此：

- 不得引用 `:114` 证明该短语成立。
- 如需说明冲突登记中存在该短语，只能引用 `:305`。
- 必须同时注明 C-a 对 `:114` 的引用已经漂移。

**更正三：结构性实现文件路径。**

Lane D 原文所写的两个路径均须更正：

- 生成器实际路径：`crates/bmcp-protocol/tools/gen_branch_specs.py`，不是 `scripts/gen_branch_specs.py`。
- 运行时校验器实际路径：`crates/bmcp-protocol/src/unified_1_2_17.rs`，不是 `tests/unified_1_2_17.rs`。

本文后续仅使用更正后的路径。

### 0.3 统计数据的证据边界

Lane D 偏差矩阵提供以下未执行项统计：

| 偏差项目 | 数量 |
|---|---:|
| 信封 const | 4 |
| `owner_authority` enum | 1 |
| `minLength` | 251 |
| `maxLength` | 250 |
| `pattern` | 72 |
| `minimum` | 20 |
| 嵌套 `additionalProperties: false` | 16 |

上述统计由 Lane D 偏差矩阵提供，本裁定未逐项复算。

这些数字仅作为待落实的偏差清单，不作为本 ADR 独立验证的执行覆盖率、测试通过率或完整性证明。

---

## §1 逐条裁定

### 1.1 I 分支 errata 的效力与字段绑定关系

**条目**

I 分支 owner snapshot 的 `producer_domain_inventory_epoch_ref` 字段绑定、errata 的规范效力，以及当前 schema 与 protocol-index 登记状态之间的一致性。

**契约原文（文件:行）**

`08-bmcp-protocol/errata/1.2.17-errata-01-owner-snapshot-i-inventory-epoch-alias.en.md:43`：

`The two constraints cannot both hold, so no I-owner snapshot is valid, and`

`:76-79`：

- `## Resolution`
- `Restore the 1.2.16 binding — allOf[0]/then requires`
- `producer_domain_inventory_epoch_ref`.
- `No other constraint in 1.2.17 is touched;`

errata front matter 声明：

- `Draft`
- `Non-Canonical`
- `Informative`

该 front matter 的具体行号未定位，不将其伪装为已核实的行级引用。

**实现现状（文件:行）**

`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2553-2560`

其中 `:2557` 在 `owner_specific_high_waters` 的 `required` 数组中声明：

`"producer_domain_inventory_epoch_ref",`

schema 已按 errata 指定的字段名恢复绑定。

登记状态：

`08-bmcp-protocol/protocol-index.md:299`

`Disposition: **DIVERGENT (recorded, OPEN)**.`

**裁定（一句话）**

MUST 保持 1.2.17 的既有规范契约与字段绑定不变；Draft、Non-Canonical、Informative errata MUST NOT 单独改变契约，当前 schema 已恢复目标字段，但 protocol-index 仍登记 OPEN，因此二者尚未形成治理状态一致的闭环。

**依据**

1. errata 明确指出原约束不能同时成立，并要求恢复 1.2.16 binding。
2. errata 明确声明不触及 1.2.17 的其他约束。
3. 当前 schema 已将 `producer_domain_inventory_epoch_ref` 放入对应 `required` 数组。
4. errata 的 `Draft`、`Non-Canonical`、`Informative` 属性不构成已批准规范变更的证据。
5. `protocol-index.md:299` 仍登记 `DIVERGENT (recorded, OPEN)`，不能因为 schema 已落地修复就推定治理登记自动关闭。

**errata 改变契约的必要判据**

errata 只有同时满足以下条件，才有资格改变规范契约：

1. 对应决策记录的 `decision_status: Approved`。
2. 存在协议规定的双批准证据，能够识别两名批准责任方及其批准对象。
3. 明确给出受影响的协议版本、schema 路径、字段名及绑定关系。
4. 在 protocol-index 中对对应 OPEN 冲突作出正式关闭或替代登记。
5. 新旧契约之间存在可追溯的版本及 supersession 关系。

以上条件为本 ADR 确立的治理准入判据。当前提供的 errata 证据不满足该准入判据。

**当前 schema 与登记状态是否一致**

结论：**不一致。**

这里的一致性指规范变更的治理状态，而不是字段文本是否一致：

- schema 已体现 errata 的字段恢复结果。
- protocol-index 仍明确记录 OPEN。
- errata 本身仍为 Draft、Non-Canonical、Informative。

因此，schema 的当前实现结果不能被解释为 OPEN 冲突已经获得正式批准并关闭。

**反向选择的代价**

若允许未批准的 errata 直接改变契约，将导致 Draft 文档、实现提交和 Canonical 协议之间出现多套竞争性定义，破坏版本追溯、消费者兼容性和批准责任边界。

若完全忽略 schema 已落地的字段恢复，则会掩盖实际 schema 与登记状态之间的治理偏差。

**落地归属（泳道 + 目标 PR 角色）**

- 泳道：协议治理 / Protocol Contract。
- 目标 PR 角色：协议 Owner 负责正式裁定并关闭或替代对应 OPEN 冲突；Schema Owner 负责确保 schema 与获批契约一致；Conformance Owner 负责增加对应有效和无效 fixture。
- 不预设 PR 编号。

### 1.2 ADE TIER_1 的版本等式

**条目**

Applied Delivery Evidence 的 TIER_1 实现是否可以额外要求 `materialized_context_version` 与 `context_version` 相等。

**契约原文（文件:行）**

`08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json:304-320`

该区间定义：

- `if`：`evidence_tier` 为 `TIER_1`。
- `then`：要求 `managed_region_coverage` 为 `COMPLETE`。

该条件分支没有声明两个版本字段之间的等式约束。

**实现现状（文件:行）**

`crates/bmcp-protocol/src/lib.rs:990-999`

TIER_1 分支额外执行：

`evidence.materialized_context_version != evidence.context_version`

不相等时返回：

`EvidenceError::Tier1RequiresMaterializedVersionMatch { ... }`

**裁定（一句话）**

MUST 将该额外等式判定为越权约束，而不是允许的 fail-closed 加固；实现 MUST NOT 拒绝仅因两个版本值不相等、但满足 schema 明确要求的 TIER_1 输入。

**依据**

本 ADR 采用以下二分判据：

- **加固（fail-closed）**：拒绝的是语义上不可能安全的输入，即该输入即使符合表面结构，也无法满足已定义的安全或完整性不变量。
- **越权（over-constraint）**：拒绝的是 schema 明确允许的输入，而没有独立契约依据证明其在语义上不可能安全。

据此判定：

1. schema 对 TIER_1 明确要求 `managed_region_coverage = COMPLETE`。
2. schema 没有要求 `materialized_context_version = context_version`。
3. 两个版本字段不相等，并不由现有证据证明必然导致 managed region coverage 不完整。
4. 不能仅凭 TIER_1 的等级名称推导出两个版本必须相等。
5. 实现当前将不相等直接判为错误，因而拒绝了 schema 未禁止的输入。

因此，该条件属于越权加约束。

如果将来要把版本等式提升为契约要求，必须通过正式 schema 变更和相应批准，而不能仅依赖 Rust 实现的额外拒绝逻辑。

**反向选择的代价**

若将其视为合法加固，会使 schema 消费者与 Rust 实现消费者接受不同的输入集合，导致跨语言实现不兼容、合法历史材料被拒绝，以及协议契约无法独立描述实际验收条件。

若立即删除约束而不补充版本语义说明，则可能遗漏真正需要定义的物化上下文一致性不变量；但该风险不能反过来证明当前约束已有规范授权。

**落地归属（泳道 + 目标 PR 角色）**

- 泳道：BMCP Runtime Validation / ADE。
- 目标 PR 角色：Protocol Owner 负责确认是否存在版本等式的正式语义依据；Rust Implementation Owner 负责按批准契约调整实现；Conformance Owner 负责构造 schema 合法且版本不相等的边界 fixture。
- 不预设 PR 编号。

### 1.3 BMCP 协议版本轴

**条目**

Phase 1 一致性基准究竟采用 `1.2.17` artifact revision、`1.3.0` wire schema version，还是双轨声明。

**契约原文（文件:行）**

`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2113-2115`：

`"schema_version": { "const": "1.3.0", ... }`

其说明明确指出：

- Protocol-family wire version 为 `1.3.0`。
- Schema artifact revision `1.2.17` 由 `schema_artifact_revision` 单独携带。

同文件 `:2278-2280`：

`"schema_artifact_revision": { "const": "1.2.17", ... }`

其说明明确指出：

- `1.2.17` 是精确 JSON Schema artifact revision。
- 它与 wire `schema_version` `1.3.0` 不同。

**实现现状（文件:行）**

上述 schema 自身同时声明：

| 字段 | 当前值 | 语义 |
|---|---|---|
| `schema_version` | `1.3.0` | Protocol-family wire version |
| `schema_artifact_revision` | `1.2.17` | JSON Schema artifact revision |

另外，`08-bmcp-protocol/protocol-index.md:305` 的 C-a 冲突登记行出现 `canonical current version: NOT DECLARED`，但其引用的 `:114` 实际并不包含该短语。不得以 `:114` 作为当前版本轴未声明的直接证据。

**裁定（一句话）**

MUST 采用双轨版本声明，并以 `schema_version = 1.3.0` 作为 Phase 1 协议互操作与行为一致性的基准，以 `schema_artifact_revision = 1.2.17` 作为 schema 工件精确追溯基准。

**依据**

唯一结论为双轨声明，不将两个版本字段合并，也不允许二选一。

双轨各自用途如下：

1. `schema_version = 1.3.0`
   - 标识线上协议族的 wire 版本。
   - 用于消息兼容性、协议行为及跨实现互操作判断。
   - 用于 Phase 1 的协议一致性基准。

2. `schema_artifact_revision = 1.2.17`
   - 标识实际采用的 JSON Schema 工件版本。
   - 用于 schema 内容定位、生成器输入追溯、偏差矩阵定位和工件级复现。
   - 用于精确确定所执行的 schema 修订版本。

同一工件可以同时拥有两个不同用途的版本标识。这不是版本冲突，而是两个独立版本轴。

**反向选择的代价**

若仅使用 `1.2.17` 作为协议互操作版本，会将 schema 工件修订号错误地解释为 wire 协议版本。

若仅使用 `1.3.0`，则无法唯一定位 schema 工件，无法精确追溯生成器输入和工件级偏差。

若允许两个字段在实现中混用，则不同实现可能对同一消息采用不同的版本兼容性判断。

**落地归属（泳道 + 目标 PR 角色）**

- 泳道：Protocol Versioning / Schema Governance。
- 目标 PR 角色：Protocol Owner 负责维护双轨版本语义；Schema Owner 负责确保两个字段及其描述同步；Release Owner 负责版本发布和工件追溯；Conformance Owner 负责分别验证两个字段。
- 不预设 PR 编号。

### 1.4 并行支持证据与 fixture 基线

**条目**

基线是否必须携带同一套 conformance fixture，才能声称某一协议版本具备可验证性。

**契约原文（文件:行）**

本条可用证据为仓库中实际存在的 conformance fixture 目录：

`08-bmcp-protocol/tests/conformance/unified_1_2_17/`

其中：

- `fixtures/valid/`：11 个 fixture。
- `fixtures/invalid/`：19 个 fixture。
- 另有 `fixtures/expected.json`。

**实现现状（文件:行）**

上述目录在 `origin/main @ 21e71a403d` 中存在。

该证据证明基线包含对应版本的 fixture 集合，但不能单独证明 Rust 校验器执行了这些 fixture，也不能证明 fixture 与 schema 的全部约束覆盖一致。

**裁定（一句话）**

MUST 将可验证性声明绑定到同一基线中可机器检查、可执行且结果可复现的 fixture 集合；缺少对应 fixture 或执行证据时 MUST NOT 声称该基线已完成 conformance 验证。

**依据**

本 ADR 规定以下机器检查判据：

> 对于协议基线 B 和版本 V，只有当 B 同时包含版本标识 V、对应的 valid/invalid fixture 集合、fixture 清单及预期结果，并且 CI 能在 B 上执行全部 fixture、逐项比较实际结果与预期结果且返回成功时，才允许声明 V 在 B 上通过该 conformance 验证。

该判据至少要求：

1. fixture 与被验证协议版本有明确对应关系。
2. fixture 与 schema 工件修订号有明确对应关系。
3. valid 和 invalid 两类 fixture 均存在。
4. 预期结果可机器读取。
5. CI 对 fixture 执行实际校验，而不是只检查目录或文件存在。
6. CI 对每个 fixture 的实际接受或拒绝结果与预期结果进行比较。
7. CI 结果可追溯到具体 commit 和工具版本。

当前基线有 11 个 valid fixture、19 个 invalid fixture 和 `expected.json`，满足 fixture 存在性证据，但仅凭这些事实不能推出执行覆盖率或通过状态。

**反向选择的代价**

若允许没有同基线 fixture 的版本声明为可验证，将无法在提交间复现同一输入集合，也无法确认不同实现是否遵循相同接受与拒绝边界。

若将 fixture 文件存在等同于测试通过，则会把静态测试资产误报为运行时 conformance 证据。

**落地归属（泳道 + 目标 PR 角色）**

- 泳道：Conformance / Release Verification。
- 目标 PR 角色：Conformance Owner 维护 fixture 和 expected manifest；CI Owner 负责执行与结果比较；Release Owner 负责在发布记录中绑定 commit、版本轴及验证结果。
- 不预设 PR 编号。

### 1.5 结构性裁定：表、schema 与运行时校验器的验证边界

**条目**

在只有表与 schema 同源证据、没有运行时校验器执行 schema 证据时，`TAB-G3`（API/Protocol Freeze）与 conformance 套件能否声明通过。

**契约原文（文件:行）**

当前提供的证据不包含足以证明运行时校验器完整执行 JSON Schema 的规范性条款。

因此，本条以 schema 本身的结构性要求与运行时实现之间的可验证边界作为裁定对象，不推导未提供的契约文本。

**实现现状（文件:行）**

生成器：

`crates/bmcp-protocol/tools/gen_branch_specs.py:39-45`

其中：

`def collect_conditions(node, out, path=""):`

其递归逻辑使用：

`children = node.get("allOf") or []`

即仅递归 `allOf`，不进入 `$defs`。

调用点：

`crates/bmcp-protocol/tools/gen_branch_specs.py:156`

运行时校验器：

`crates/bmcp-protocol/src/unified_1_2_17.rs:129-181`

当前执行内容包括：

- `spec.envelope_required.chain(branch_required)`。
- `spec.enums`。
- 后续根闭合与条件检查。

`:183` 返回 `Unified1217ValidationReport`。

上述证据能够证明生成器和运行时校验器存在相应处理逻辑，但不能证明运行时校验器完整执行 JSON Schema 中的全部约束。

Lane D 偏差矩阵还提供以下未执行项统计：

- 信封 4 个 const。
- `owner_authority` enum。
- 251 个 `minLength`。
- 250 个 `maxLength`。
- 72 个 `pattern`。
- 20 个 `minimum`。
- 16 处嵌套 `additionalProperties: false`。

这些统计由 Lane D 偏差矩阵提供，本裁定未逐项复算，不作为独立实测覆盖率。

**裁定（一句话）**

MUST NOT 在仅有表与 schema 同源证据、缺少运行时执行 schema 的证据时声明 `TAB-G3` 或 conformance 套件通过。

**依据**

结构性验证至少包含四个不同层次：

1. **规范层**：schema 定义应接受和拒绝的输入集合。
2. **生成层**：生成器将 schema 中的约束映射为实现可使用的规格数据。
3. **执行层**：运行时校验器实际执行这些约束。
4. **验收层**：conformance fixture 通过运行时校验器执行，并验证实际结果与预期结果一致。

表与 schema 同源只能证明规范数据来源或映射关系，不能证明执行层完整性。

生成器只递归 `allOf`，不进入 `$defs`，意味着不能仅凭其存在就声称所有嵌套约束均已被提取。

运行时校验器当前证据展示的是 required、enum、根闭合和条件检查路径，不能据此推断所有 JSON Schema 关键字均已执行。

因此，`TAB-G3` 的 API/Protocol Freeze 通过声明必须以执行层和验收层证据为前提，不能由表格一致性或生成器成功单独替代。

**可直接写入文档的定稿措辞**

> 表与 Schema 同源不证明运行时完整执行；TAB-G3 与 Conformance 均不得声明通过。

**允许改口的证据判据**

只有同时提供以下证据，才允许将上述未通过状态改为通过：

1. 存在明确绑定目标 wire version 和 artifact revision 的 schema 基线。
2. 有可审计证据证明运行时校验器执行该 schema，或执行与其语义等价且可验证的完整约束集合。
3. 对 `$defs`、`allOf` 及嵌套条件的递归处理具有可复现测试证据。
4. 对 schema 中实际存在的关键字提供机器可检查的覆盖清单，至少涵盖 `const`、`enum`、`required`、`minLength`、`maxLength`、`pattern`、`minimum`、`additionalProperties` 和条件组合。
5. 生成器输出与运行时实际执行的规格之间具有可追溯映射。
6. 同一 commit 中存在完整的 valid/invalid fixture 集合及预期结果。
7. CI 实际执行所有 fixture，并逐项比较运行时结果。
8. 对未执行约束、无法表达的约束及语义偏差有明确登记；不存在未经批准的静默遗漏。
9. 验证结果绑定 commit SHA、schema artifact revision、wire version 和校验器版本。

只有这些证据全部成立，才能将 `TAB-G3` 与相应 conformance 套件声明为通过。

**反向选择的代价**

若仅凭表与 schema 同源就批准 `TAB-G3`，将使 API/Protocol Freeze 失去运行时语义保障，形成文档声明与实际接受输入集合之间的不可审计差异。

若将当前校验器一概视为无效，则会抹除已经存在的 required、enum、根闭合和条件检查能力。因此，本裁定否定的是完整 conformance 通过声明，而不是否定已存在的局部实现逻辑。

**落地归属（泳道 + 目标 PR 角色）**

- 泳道：Protocol Validation / Conformance Architecture。
- 目标 PR 角色：
  - Schema Owner：维护完整 schema 约束及版本绑定。
  - Generator Owner：补齐 `$defs` 和嵌套结构的约束提取。
  - Rust Implementation Owner：确保运行时执行约束与 schema 语义一致。
  - Conformance Owner：建立逐约束覆盖矩阵和完整 fixture 验收。
  - CI Owner：执行基线绑定的自动化验证。
  - Architecture Governance：复核 `TAB-G3` 通过声明的证据充分性。
- 不预设 PR 编号。

---

## §2 裁定汇总

| 条目 | 裁定一句话 |
|---|---|
| 1. I 分支 errata | Draft、Non-Canonical、Informative errata 不得单独改变契约；schema 已恢复字段绑定，但 protocol-index 仍 OPEN，治理状态不一致。 |
| 2. ADE TIER_1 | 版本等式属于越权加约束，schema 明确允许的版本不相等输入不得仅因该条件被拒绝。 |
| 3. 协议版本轴 | 必须双轨声明：`1.3.0` 为 wire 一致性基准，`1.2.17` 为 schema artifact 追溯基准。 |
| 4. Fixture 基线 | 同一基线必须携带版本绑定的 valid/invalid fixture、预期结果和成功执行证据，才允许声明可验证。 |
| 5. 结构性裁定 | 仅有表与 schema 同源证据时，不得声明 `TAB-G3` 或 conformance 套件通过。 |

---

## §3 交叉约束

### 3.1 契约优先于实现

实现不得通过额外拒绝逻辑静默扩大协议拒绝范围。

schema、协议索引、errata 与运行时实现之间必须具有明确的规范优先级和变更授权链。

任何实现侧额外约束都必须满足以下之一：

- 已经由正式协议契约明确规定。
- 已经通过批准的规范变更纳入对应版本。
- 属于有独立证据证明语义上不可能安全的 fail-closed 防护，且不改变规范允许输入的契约解释。

不得将单纯的实现偏好解释为安全不变量。

### 3.2 两个版本轴不得混用

`schema_version` 与 `schema_artifact_revision` 必须保持独立。

禁止：

- 使用 artifact revision 代替 wire version 进行协议互操作判断。
- 使用 wire version 代替 artifact revision 进行 schema 工件追溯。
- 在发布、fixture、CI 或偏差报告中省略其中一个字段而声称版本信息完整。

### 3.3 Fixture 存在不等于 Conformance 通过

fixture 目录存在仅证明测试资产存在。

fixture 被执行才构成运行时验证证据。

fixture 逐项执行并与预期结果一致，才构成该 fixture 集合的验证结果。

测试结果还必须与具体基线 commit 绑定。

### 3.4 表、生成器和运行时是不同证据对象

三者不得互相替代：

- 表与 schema 的一致性，不等于生成器覆盖完整。
- 生成器覆盖完整，不等于运行时实际执行。
- 运行时局部执行，不等于完整 schema 语义执行。
- schema 语义执行，不等于 conformance fixture 已全部通过。

任何跨层结论必须有对应的映射及执行证据。

### 3.5 OPEN 登记不能由实现提交自动关闭

schema 修复、代码合并、fixture 增加均不能单独替代正式治理裁定。

关闭 OPEN 冲突必须保留可追溯的批准记录和协议索引更新。

---

## §4 禁令

以下事项自本 ADR 生效起禁止：

1. MUST NOT 将 Draft、Non-Canonical、Informative errata 解释为已批准的规范变更。
2. MUST NOT 在 protocol-index 仍记录 OPEN 时宣称对应治理冲突已关闭。
3. MUST NOT 将 `protocol-index.md:277`、`:279` 或 `:310` 误报为当前 I 分支 OPEN 登记的直接证据。
4. MUST NOT 将 `protocol-index.md:114` 引用为 `canonical current version: NOT DECLARED` 的直接证据。
5. MUST NOT 将 `1.2.17` 与 `1.3.0` 当作同一版本轴。
6. MUST NOT 将 ADE TIER_1 实现额外等式包装成现有 schema 已定义的契约。
7. MUST NOT 以 fixture 文件数量或目录存在证明 conformance 通过。
8. MUST NOT 以表与 schema 同源证明运行时完整执行 schema。
9. MUST NOT 在缺少运行时执行证据时声明 `TAB-G3` 通过。
10. MUST NOT 将 Lane D 未独立复算的偏差统计作为本 ADR 的独立验证结果。
11. MUST NOT 将生成器递归 `allOf` 描述为已经覆盖 `$defs`。
12. MUST NOT 将局部 required、enum 或根闭合检查描述为完整 JSON Schema 验证。

---

## §5 落地归属与验收判据

### 5.1 泳道归属

| 泳道 | 目标 PR 角色 | 交付责任 | 验收判据 |
|---|---|---|---|
| Protocol Governance | Protocol Owner | 裁定 errata 效力，更新 OPEN 冲突登记 | 批准证据、双批准及 protocol-index 状态可追溯 |
| Schema Governance | Schema Owner | 维护字段绑定及双轨版本字段 | schema 与批准契约逐项一致 |
| ADE Runtime | Rust Implementation Owner | 消除未经批准的额外版本等式 | schema 合法的版本不相等输入不因该等式被拒绝 |
| Versioning | Protocol Owner / Release Owner | 固定 wire 与 artifact 双轨语义 | 两字段在 schema、发布记录和 fixture 中分别可追溯 |
| Conformance | Conformance Owner | 维护 valid/invalid fixture 和预期结果 | fixture 与协议版本、artifact revision 绑定 |
| Generator | Generator Owner | 补齐 schema 结构遍历和约束映射 | `$defs`、`allOf` 和嵌套约束有机器检查证据 |
| Runtime Validation | Rust Implementation Owner | 补齐实际运行时约束执行 | 运行时接受/拒绝行为与批准 schema 语义一致 |
| CI Verification | CI Owner | 自动执行 fixture 和约束覆盖检查 | CI 对全部 fixture 逐项比较预期结果 |
| Governance Acceptance | Architecture Governance | 审核 Freeze 和 Conformance 声明 | 满足本 ADR §1.5 全部改口条件 |

### 5.2 机器可检查的验收要求

以下条件必须纳入自动化验收：

**A. 版本绑定**

- 每个 conformance 基线必须声明 `schema_version`。
- 每个 conformance 基线必须声明 `schema_artifact_revision`。
- 两个字段必须分别与目标协议和 schema 工件匹配。

**B. Fixture 完整性**

- 必须存在 `fixtures/valid/`。
- 必须存在 `fixtures/invalid/`。
- 必须存在可机器读取的预期结果清单。
- 每个 fixture 必须在清单中有唯一标识和预期结果。
- 不得存在未登记却被执行结果忽略的 fixture。

**C. 执行完整性**

- CI 必须实际调用目标运行时校验器。
- 每个 fixture 必须获得明确的接受或拒绝结果。
- 实际结果必须逐项匹配预期结果。
- 任一 fixture 结果不匹配，整个 conformance job 必须失败。

**D. Schema 约束覆盖**

- 必须建立 schema 关键字到运行时执行点的映射。
- 必须识别 `$defs`、`allOf` 和嵌套条件。
- 必须对未实现约束明确登记。
- 不得以未实现约束未触发当前 fixture 为由，将其视为已实现。

**E. 发布声明**

- 验证结果必须绑定 commit SHA。
- 验证结果必须绑定 wire version。
- 验证结果必须绑定 artifact revision。
- 验证结果必须绑定校验器版本。
- 未满足上述条件，不得发布完整 Conformance 或 TAB-G3 通过声明。

### 5.3 通过状态的唯一判据

`TAB-G3` 和完整 conformance 通过声明采用同一证据门槛：

**规范完整性、生成映射完整性、运行时执行完整性、fixture 执行完整性和结果可追溯性必须全部成立。**

其中任一项缺失，即不得声明通过。

---

## §6 证据缺口

以下事项在本 ADR 的证据范围内尚未获得充分证明，必须保留为明确证据缺口，不得用推测补齐：

| 编号 | 证据缺口 | 当前可确认内容 | 不得推断的内容 |
|---|---|---|---|
| E-01 | errata front matter 行号未定位 | 状态为 Draft、Non-Canonical、Informative | 不得编造 front matter 行号 |
| E-02 | 双批准证据未提供 | 当前 errata 不具备已提供的批准证明 | 不得推断存在双批准 |
| E-03 | OPEN 关闭证据未提供 | `protocol-index.md:299` 仍记载 OPEN | 不得推断 schema 修复自动关闭 OPEN |
| E-04 | ADE 版本等式语义依据未提供 | schema 无版本等式，实现有额外等式 | 不得推断不相等必然不安全 |
| E-05 | 协议版本索引存在引用漂移 | `:305` 出现相关短语，`:114` 实际为另一条目 | 不得将 `:114` 作为该短语的直接出处 |
| E-06 | Fixture 实际执行结果未提供 | 同一基线存在 11 个 valid、19 个 invalid fixture 及 expected.json | 不得推断这些 fixture 已全部执行或通过 |
| E-07 | `$defs` 递归证据缺失 | 生成器递归 `allOf` | 不得推断生成器已递归 `$defs` |
| E-08 | 完整运行时 schema 执行证据缺失 | 校验器存在 required、enum、根闭合及条件检查 | 不得推断完整 JSON Schema 语义已经执行 |
| E-09 | Lane D 偏差统计未独立复算 | 存在其提供的统计数字 | 不得将数字表述为本裁定独立实测 |
| E-10 | 完整 CI 验收证据未提供 | 存在 fixture 目录及运行时实现文件 | 不得推断 TAB-G3 或完整 conformance 已通过 |

本 ADR 的最终治理状态为：

- I 分支字段恢复已反映在当前 schema，但 OPEN 冲突尚未形成治理闭环。
- ADE TIER_1 的额外版本等式属于未经 schema 授权的越权约束。
- Phase 1 必须采用 wire version 与 artifact revision 双轨声明。
- Fixture 必须与同一基线绑定并实际执行，才能形成可验证性证据。
- 表与 schema 同源不能证明运行时完整执行。
- 在完整执行及 conformance 证据出现之前，`TAB-G3` 与完整 conformance 不得声明通过。

## §7 与 R12 的接口

- 双轨版本基准必须明确 → `BMCP_TOOLS_LIST_HASH_ENFORCE`、`BMCP_REQUIRE_PROVENANCE` 共用校验器执行证据门槛。
- 表与 schema 同源但校验器未执行 schema → 上述两切片不得据此声称 conformance 通过。
- `--bmcp-readonly` 属于 R12 自身切片 → 不由本裁定解锁。
- `BMCP_BIND_PRINCIPAL` 属于 R12 自身切片 → 不由本裁定解锁。
- errata 不具单独改变契约效力 → 不改变 R12 切片的批准与验收边界。
- R12 的「仅记日志不算拦截」与本裁定的「无执行证据不得声称通过」同向，不冲突。

## Current `origin/main` Reconciliation Note

This note reconciles the historical audit above with the current
`origin/main` state (`c98d1d9c63552e52811d9914355da7bbc89bb664`).
It does not replace or retroactively alter the historical findings.

1. **I-branch artifact-level field-name mismatch — CLOSED.**
   The `protocol-index.md` entry for the C-c artifact-level I-branch
   field-name mismatch (`producer_domain_inventory_epoch_ref`) is now
   recorded as CLOSED on current `origin/main`. This closure applies
   to the schema/artifact-level mismatch only. It does not establish
   complete validator conformance.

2. **Rust validator nested field-name validation — OPEN.**
   The Rust validator still accepts the legacy alias because nested
   field-name validation remains incomplete. This is a distinct,
   unresolved implementation/conformance gap and must not be treated
   as closed by the artifact-level correction.

3. **Canonical current BMCP version — NOT DECLARED.**
   `protocol-index.md:114` now explicitly declares
   `canonical current version: NOT DECLARED`. The BMCP 1.2.17
   artifact revision and 1.3.0 wire version remain distinct version
   axes; neither declaration establishes a canonical current version.

Accordingly, the historical audit remains valid as a record of its
then-current evidence, while the current status distinctions above
govern reconciliation against `origin/main`. This note does not
constitute Owner acceptance, a production-conformance claim, or
closure of the remaining Rust validator gap.
