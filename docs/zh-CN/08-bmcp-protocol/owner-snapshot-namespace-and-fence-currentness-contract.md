---
document_metadata:
  authority:
    canonical_conflict_status: "None"
    canonical_status: "Non-Canonical"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md"
    en: "docs/en/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md"
    zh-CN: null
  domain: "protocol"
  lifecycle:
    approval:
      approval_applicability: "Not-Applicable-To-Current-Version"
      approval_scope:
        type: "Full-document"
      approved_version: null
      approver: null
      decision_date: null
      decision_status: "Draft"
      evidence_reference: []
      revocation: null
    archival:
      archival_reason: null
      archival_reference: null
      archived_date: null
    evidence_verification:
      last_verification_note: "Body bytes below are preserved; only the section 1 version and status lines are updated for the Owner ruling. No implementation, conformance-vector or CI evidence is asserted."
      last_verified_date: null
      verification_status: "Unverified"
    modification_status: "Pending-Reapproval"
    supersession:
      effective_date: null
      supersedes: []
      supersession_reason: null
    usage_status: "Active"
  role: "design-specification"
  steward: "user-authorized operator (delegated by account owner)"
---

# 所有者快照命名空间与 Fence 当前性契约

## 中文

**1. 文档标识与状态**

- 文档名：Owner Snapshot Namespace and Fence Currentness Contract
- 版本：BMCP 1.2.17（**DECIDED；Phase 1 唯一协议基线**，`#2062`、`#1999`）。本文档承载的 1.3.0 修订，包括 NFKC 规范化流水线、段落级 trim 顺序、百分号等价范围及兼容派生斜线拒绝，统一归类为 **CANDIDATE (Phase-2)** 演进项，不得阻塞 Phase 1 基线冻结与合入。
- 修订：1.3.0 吸收第 3 轮审查发现——规范化由 NFC 改为 **NFKC**，使兼容等价输入不再分叉（此前全角 `Ａ` 与 ASCII `A` 得出不同 canonical）；段落级 trim 由「先 trim 再解码」改为「解码与规范化之后统一 trim」，使经 `%20` 编码到达或经 U+3000 兼容分解产生的空白与字面空白适用同一规则，闭合第二条分叉路径；第 5 步的百分号等价承诺限定于通过第 2 步的段；并因 NFKC 会把 U+FF0F 全角斜线映射为 ASCII `/`，将「规范化后含字面 `/` 的段」列为显式拒绝项。
- 修订：1.2.0 吸收第 2 轮审查发现——规范化流水线重排为「解码先于大小写折叠与 NFC」，消除 `%41UTH-A` 与 `AUTH-A` 产生不同 canonical 的非唯一性缺陷；第 1 步解析声明为第 2–6 步的单次权威解析；显式规定解码后字节必须为合法 UTF-8、编码分隔符注入必须拒绝；第 5 节英文列表重编号为 1–11（消除重复编号 6）；并将大小写折叠规定为 Unicode canonical caseless matching（NFC → 折叠 → NFC），补上同一缺陷类在规范化形式上的分叉口，同时要求幂等、NFC 为唯一规范形式。
- 修订：1.1.0 吸收第 1 轮审查发现——Ledger 生命周期判定与第 8 节判定表统一；恢复 Authority 级授权撤销规则；恢复已执行 fade/forget 不得自动回滚的约束；百分号编码字符集、前导零策略、Fence 替换判定及状态版本并发边界转为规范要求。
- 状态：Phase 1 协议基线为 **DECIDED**；1.3.0 增强项为 **CANDIDATE (Phase-2)**。实现与一致性仍**未验证**，**未执行任何一致性运行**。
- 本文记录 D 侧规范决定及其约束，不构成实现完成证明。
- 本文非 Owner 真人签署，非契约冻结，不得作为生产就绪证据。
- 本文中的规范决定不得被解释为现有 schema、validator 或 runtime 已经实现相应行为。
- 本文中明确标记为 **NEW DESIGN PROPOSAL — NOT A BMCP 1.2.17 APPROVED FACT** 的附加要求，是在其所述范围内新提出的规范设计约束，不得冒充 BMCP 1.2.17 已批准事实，不改变历史审批记录，也不证明相关实现或部署已经完成。

**2. 适用范围与不适用范围**

适用范围：

1. ProducerWork Registration Ledger 命名空间的身份、绑定、规范化及 currentness。
2. ForgetFence Currentness Proof 的构成、验证、双高水位比较、版本控制及撤销。
3. 第 2.1、3.1、6.1 节明确标记为新设计提案的 Owner Snapshot 捕获与命名空间隔离约束。

不适用范围：

1. 密码学签名算法及其具体实现。
2. 密钥注册表 schema、密钥存储及密钥分发实现。
3. Storage 物理映射、物理存储布局及底层数据迁移。
4. 未经本契约定义的 H、I 侧实现细节。
5. 声称新的 Owner Snapshot 捕获提案已经实现、测试，或已经属于 BMCP 1.2.17 已批准基线。

**2.1. Owner Snapshot 捕获边界——新设计提案，非 BMCP 1.2.17 已批准事实**

本小节是新增的规范性设计提案，规定 Owner Snapshot 捕获与发布必须具备的可观测原子性；不声称现有 BMCP 1.2.17 基线已经规定或实现该捕获协议。

对于同一代 Owner Snapshot，以下操作必须属于同一个逻辑原子捕获与发布窗口：

1. **Participant enumeration（参与者枚举）**：从同一个权威源版本或等价的一致性读取边界，取得完整参与者集合。
2. **Manifest assembly（清单组装）**：仅使用同一捕获边界内观察到的参与者集合及权威值，组装完整 manifest。
3. **Digest 计算**：针对精确组装后的 manifest 字节，或契约规定的 canonical manifest 表示计算 digest。digest 不得描述另一份参与者集合或另一 manifest 版本。
4. **签名生成与绑定**：对将要发布的精确 digest 和 snapshot identity 生成或验证签名。签名不得脱离该 manifest，也不得重新绑定到随后发生变化的 manifest。
5. **Installed 高水位推进**：将 Owner Snapshot installed high-water 的条件推进与不可变 snapshot 发布记录持久化，作为同一次原子提交的一部分。

以上五项属于同一个逻辑原子窗口。任何中间参与者集合、manifest、digest、signature 或 high-water 值都不得被暴露为已安装、可使用的 Owner Snapshot。

**线性化点：**线性化点是成功的、持久化的原子提交；该提交必须同时发布完整不可变 snapshot 记录及其关联的 installed high-water 推进。Owner Snapshot 这一代成为 current 且可使用的时刻，是成功提交本身，而不是枚举开始、hash 完成、签名生成或内存赋值的时刻。

实现必须提供具备以下可观测属性的原子性机制：

- Participant enumeration 必须绑定到权威源版本、读取时间戳、事务快照或等价的一致性捕获令牌。
- Manifest assembly 与 digest 计算只能使用属于该捕获边界的值。
- Signature 必须绑定到提交将要发布的精确 manifest digest 与 snapshot identity。
- Installed high-water 推进必须以捕获源版本及预期的先前 installed high-water 在提交时仍然 current 为条件。
- 不可变 manifest、digest、signature、capture identity 及结果 installed high-water 必须在线性化点一起可见。
- 读取方不得观察或接受这些字段的部分提交组合。

只有当密码学操作仍处于同一个逻辑捕获窗口内时，才允许在物理提交之前乐观计算签名：实现必须保留原捕获边界，在提交时验证源版本与预期 installed high-water 均未变化；若验证失败，必须丢弃候选签名并重新执行完整捕获。此类乐观计算不得移动线性化点，也不得在提交前令候选 snapshot 对外可用。

**窗口期间及窗口外变更的处理：**

1. 如果 participant 在达到线性化点之前发生增加、删除、替换，或其他会影响捕获 manifest 的变化，捕获必须使源版本校验或等价并发检查失败。实现必须中止并重试完整捕获，不得只修补候选 snapshot 的某一个阶段。
2. 如果任一权威 manifest 输入在枚举与提交之间发生变化，候选 snapshot 不得发布。禁止将旧 participant 列表与新 manifest 值拼接，也禁止将新 participant 列表与旧 manifest 值拼接。
3. 如果 installed high-water 并发变化，条件推进必须失败。实现不得覆盖更新后的值，也不得基于过期的预期值发布 snapshot。
4. 在线性化点之后提交的变更属于后续捕获代次，不得修改已经发布的不可变 snapshot。当前 snapshot 必须保持为精确提交的那一代，直到后续完整捕获成功发布。
5. 如果实现无法确定某项变更发生在线性化点之前还是之后，必须将候选 snapshot 拒绝为非 current，不得将其暴露为可用状态。

“半新半旧”snapshot 永远不是有效的中间状态或回退状态。任何消费者只有在完整 manifest、digest、signature、capture boundary 和 installed high-water 相互一致，且由同一次成功原子提交发布时，才可以接受该 snapshot。

**3. 命名空间定义（NS-PR-01..05）**

**NS-PR-01：名义定义**

1. ProducerWork Registration Ledger Namespace 是 D 权威管理的独立逻辑命名空间，用于标识生产者工作注册记录所属的注册域。
2. 该命名空间独立于 ForgetFence 高水位及通用 admission 水位。
3. 该命名空间不是 `admission_high_water` 的别名、派生值或替代字段。
4. 该命名空间不是 ForgetFence 高水位、生产者名称或单条工作记录 ID。
5. 不得通过通用水位字段推导命名空间身份。

**NS-PR-02：标识符组成**

命名空间标识符采用四段结构：

`<authority_id>/<producer_class>/<ledger_id>/<contract_version>`

四段分别表示：

- `authority_id`：Canonical Memory Authority 身份。
- `producer_class`：生产者类别。
- `ledger_id`：ProducerWork Registration Ledger 身份。
- `contract_version`：契约版本。

四段均为必需组成部分，不允许空段。

**NS-PR-03：绑定关系**

1. 命名空间必须绑定唯一的 Canonical Memory Authority。
2. 命名空间必须包含 Producer class 身份。
3. 命名空间必须绑定明确的 Ledger identity。
4. 契约版本参与命名空间身份；版本不同即为不同命名空间标识符。
5. Authority、Producer class、Ledger identity 或契约版本发生变化时，必须重新计算 canonical identifier。
6. 不得将 Ledger identity、Authority identity 或 Producer class 相互替代。

**NS-PR-04：Currentness**

命名空间在以下情况必须视为 `STALE`：

1. 原 Authority 绑定发生不兼容变更。
2. Producer class 定义发生不兼容变更。
3. Ledger identity 迁移、替换或重建，且原身份的连续性已被确认为不再 current；若连续性无法确认，则命名空间必须判定为 `UNKNOWN`，不得判定为 `STALE`。
4. 原契约版本被不兼容的新版本取代。
5. 命名空间的 canonical representation 不再符合当前规范。

`STALE` 表示历史上可能有效、但当前性已经失效；`INVALID` 表示输入本身违反身份或格式约束。两者不得自动互相转换。

Ledger 生命周期状态不得映射为 `STALE`。以下映射为规范性要求，必须严格按第 8 节判定表执行：

1. 指向已撤销 Ledger 的命名空间必须判定为 `INVALID`。
2. 指向已确认退役 Ledger 的命名空间必须判定为 `INVALID`。
3. 指向已迁移但连续性无法确认的 Ledger 的命名空间必须判定为 `UNKNOWN`。

当 Ledger 生命周期条件与命名空间身份失效条件同时看似成立时，以本节 Ledger 生命周期映射为准进行判定。命名空间不得仅以 Ledger 生命周期为由被报告为 `STALE`。

**NS-PR-05：禁止混用**

1. ProducerWork Registration Ledger Namespace 不可替代 ForgetFence namespace。
2. ProducerWork Registration Ledger Namespace 不可替代 I 侧 `inventory_epoch_ref`。
3. 组合路径中的 `producer_domain_inventory_epoch_ref` 不得未经明确契约映射就视为 `inventory_epoch_ref`。
4. ProducerWork Registration Ledger Namespace 不可替代 canonical commit cursor。
5. ProducerWork Registration Ledger Namespace 不可替代通用 `admission_high_water`。

**3.1. 三个独立命名空间及其判定点——新设计提案，非 BMCP 1.2.17 已批准事实**

本小节是新增的规范性设计提案。它不重新定义既有 NS-PR-01..05 ProducerWork Registration Ledger Namespace，也不声称 BMCP 1.2.17 以前已经批准额外的 Owner Snapshot 或 H 命名空间绑定。

以下是三个不同的逻辑命名空间。它们在身份构造、权威查询、生命周期及授权判定中必须保持分离：

1. **Owner Snapshot Namespace：**标识 Owner Snapshot 域，以及 manifest、digest、signature、capture boundary 和 installed snapshot generation 所属的精确权威 Owner snapshot identity。
2. **H Idempotency Namespace：**标识 H 请求去重身份，用于预留和解析幂等协议操作。该命名空间由 H 在权威幂等预留/查询边界判定。
3. **D ProducerWork Registration Ledger Namespace：**标识 D 管理的 ProducerWork 注册记录域。该命名空间由 D 在选择和验证权威 ProducerWork Registration Ledger 时判定。

Owner Snapshot Namespace 必须在 Owner Snapshot 捕获/发布边界解析并验证；消费者解析其准备使用的 snapshot 时也必须重新验证。它必须将 snapshot 绑定到权威 Owner/Authority 范围及 snapshot domain。不得仅因为 H 幂等 key 或 D ledger identifier 恰好匹配，就选择某个 snapshot。

H Idempotency Namespace 必须由 H 使用 H 幂等契约的完整身份 tuple，在 H 权威预留/查询边界解析。不得使用 Owner Snapshot identifier、snapshot digest、snapshot generation 或 D ProducerWork Registration Ledger Namespace 替代任何 H 幂等身份组成部分。

D ProducerWork Registration Ledger Namespace 必须继续依照 NS-PR-01..05 及第 4 节 canonicalization 规则确定。不得使用 H 幂等 key、H request identity、Owner Snapshot identifier、snapshot digest 或 snapshot generation 构造或选择 D ProducerWork Registration Ledger Namespace。

硬性禁止事项：

- 不得仅因三个命名空间的值都以字符串表示，就让它们共用同一个标识符字段。
- 不得从另一命名空间的 identifier、digest、key、generation、high-water 或查询结果推导任何命名空间。
- 不同命名空间之间的值相等，不得据此认定身份、等价性、授权或 currentness。
- 一个命名空间的成功查询或验证，不得满足另一个命名空间的查询或验证义务。
- 命名空间不匹配必须在其所属命名空间的判定边界处理，不得通过静默替换另一命名空间的值进行修复。
- 如果无法权威确定所属命名空间，必须依据第 6 节及新增第 6.1 节提案 fail-closed。

这些命名空间隔离要求属于新增设计提案。它们不改变现有 D 四段命名空间结构，也不声称 H 幂等命名空间属于 D 所有的本契约。

**4. Canonicalization 算法**

本节的六步 canonicalization 算法**仅适用于 NS-PR-01..05 定义的 D ProducerWork Registration Ledger Namespace**，即第 3.1 节第 3 项所述的 D 命名空间。不得将该算法应用于 Owner Snapshot Namespace 或 H Idempotency Namespace。

Owner Snapshot Namespace 由其所属 Owner/Authority 在第 3.1 节规定的 Owner Snapshot 捕获/发布边界解析和验证。H Idempotency Namespace，包括其唯一六字段身份元组（`tenant_id`、`owner_id`、`namespace`、`operation_type`、`idempotency_key`、`schema_major`），由 H 幂等契约定义并约束（`docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`）。本节不定义、不规范化，也不改变这两种标识符。除 D ProducerWork Registration Ledger Namespace 之外的任何命名空间标识符，均必须遵循其自身所属契约的标识符规则。

仅对 D ProducerWork Registration Ledger Namespace，标识符必须严格按以下六步顺序规范化。百分号解码必须先于规范化与大小写折叠；对仍处于编码态的段执行规范化或折叠属禁止行为。

1. **Trim 与拆段（单次权威解析）**：先移除整个输入首尾的 Unicode White_Space；再按 ASCII `/` 拆段，`/` 是唯一允许的段分隔符，必须恰好四段，禁止空段及重复分隔符。**本步不逐段 trim**：段落级 trim 放在第 3 步、即解码与规范化之后执行，从而使经百分号编码到达的空白与经兼容分解产生的空白，与字面空白适用完全相同的规则。此处得到的四段是第 2 至第 6 步的唯一权威解析结果，后续任何步骤不得重新解析输入。
2. **解码，且仅一次**：对四段各执行一次百分号解码。不以合法 `%HH` 三元组开头的 `%` 必须拒绝，不得原样透传。解码所得字节必须构成合法 UTF-8，否则输入必须拒绝。禁止二次解码。由于拆段已先行完成，某段解码后可能得到字面 `/`：这属于编码后的分隔符注入，必须拒绝，不得作为普通内容接受。
3. **规范化、大小写折叠与 trim**：对前三段依次执行 NFKC → Unicode Default Case Folding → 再次 NFKC，然后移除首尾 Unicode White_Space。经本步后为空的段必须拒绝。缺少前置规范化的大小写折叠属禁止行为。此处要求 NFKC 而非 NFC，以使兼容等价输入不会分叉；下表中的全角 `Ａ` 与 ASCII `A` 为必需的一致性向量。由于 NFKC 会把兼容字符映射为对应 ASCII 字符，**规范化之后必须再检查一次段内容**：规范化后含字面 `/` 的段必须拒绝——NFKC 会把 U+FF0F 全角斜线映射为 ASCII `/`，否则将注入一个第 2 步从未见到的段边界。下表中的全角斜线为必需的拒绝向量。第四段版本段必须移除首尾 Unicode White_Space 并执行 NFKC 规范，但不得执行大小写折叠。
4. **幂等性与规范形式**：Canonicalization 必须幂等——对已是 canonical 的标识符再次执行，必须逐字节复现该标识符。NFKC 是唯一被接受的规范形式；以 NFC、NFD 或 NFKD 形式提供的段不得被视为 canonical，也不得绕过第 3 步被直接接受。
5. **重新编码**：将各段按其 UTF-8 字节输出，属于 RFC 3986 unreserved 集合（`ALPHA / DIGIT / "-" / "." / "_" / "~"`）的字节原样写出，其余所有字节以大写 `%HH` 写出。输入中的小写 `%hh` 必须归一化为大写。对通过第 2 步的段，字面输入与解码后文本相同的百分号编码输入必须产生完全相同的 canonical representation；该等价承诺不得被解释为允许编码后的 `/`——后者由第 2 步拒绝。下表中的 `%41UTH-A` / `AUTH-A` 与 `%20` 均为必需的一致性向量。
6. **版本段处理**：第四段必须符合 `vMAJOR.MINOR.PATCH` 格式，三个部分均为非负十进制整数，不允许前导零，数字零本身除外。

Canonicalization 必须产生唯一、可重复的 canonical representation。

等价输入示例：

| 输入 | Canonical |
|---|---|
| `AUTH-A/Class-X/Ledger-1/v1.2.0` | `auth-a/class-x/ledger-1/v1.2.0` |
| ` AUTH-A / CLASS-X / LEDGER-1 / v1.2.0 ` | `auth-a/class-x/ledger-1/v1.2.0` |
| `auth-a/class-x/ledger-1/v1.2.0` | `auth-a/class-x/ledger-1/v1.2.0` |
| `%41UTH-A/Class-X/Ledger-1/v1.2.0` | `auth-a/class-x/ledger-1/v1.2.0` |
| `auth-a/class-x/ledger%2D1/v1.2.0` | `auth-a/class-x/ledger-1/v1.2.0` |
| `auth-a/class-x/ledger%2d1/v1.2.0` | `auth-a/class-x/ledger-1/v1.2.0` |
| `ＡUTH-A/Class-X/Ledger-1/v1.2.0`（U+FF21 全角拉丁大写字母 A） | `auth-a/class-x/ledger-1/v1.2.0` |
| `auth-a/class-x/%20ledger-1/v1.2.0` | `auth-a/class-x/ledger-1/v1.2.0` |
| `auth-a/class-x/%E3%80%80ledger-1/v1.2.0`（U+3000 表意空格） | `auth-a/class-x/ledger-1/v1.2.0` |

必须判定不等价：

1. `auth-a/class-x/ledger-1/v1.2.0` 与 `auth-a/class-x/ledger-1/v1.3.0`：契约版本不同。
2. `auth-a/class-x/ledger-1/v1.2.0` 与 `auth-a/class-x/ledger-2/v1.2.0`：Ledger identity 不同。

必须判定为 `INVALID` 并拒绝：

1. 段数不为四、存在空段或重复分隔符。
2. 任一段在第 3 步后为空，包括仅在 trim 掉解码所得空白或兼容分解所得空白后才变空的情形。
3. 版本段不符合 `vMAJOR.MINOR.PATCH`。
4. 存在不构成合法 `%HH` 三元组的 `%`。
5. 任一段解码所得字节不是合法 UTF-8。
6. 任一段解码后内容包含字面 `/`（编码后的分隔符注入），例如 `auth-a/class-x/led%2Fa/v1.2.0`。
7. 任一段规范化后含由兼容规范化产生的字面 `/`，例如 `auth-a/class-x/led／ger-1/v1.2.0`（U+FF0F 全角斜线）。

被拒绝的输入不得通过宽松解析转换为合法身份。

**5. 双高水位比较**

定义：

- `captured`：`CaptureProducerRegistrationHighWater` 实际捕获的 Producer Registration High Water，属于 D ProducerWork Registration Ledger Namespace。
- `installed`：`InstallForgetFence` 实际成功安装的 ForgetFence High Water，属于 ForgetFence namespace。

两者必须分别取得，不得相互伪造或推导。

两个值来自不同的权威操作及不同的逻辑命名空间。本契约没有定义这两个命名空间之间的共同权威序列域、排序关系、数值转换或映射。因此，禁止直接比较 `captured` 与 `installed` 的数值大小。不得仅因十进制表示的数值大小，就将其中一个判定为大于、等于或小于另一个。

每个值只能依据其自身操作的权威结果及命名空间绑定独立验证。源内验证成功，只能证明该单个值有效；不能证明两个值之间存在关系，也不能使组合后的双高水位条件成为 `VALID`。

| 条件 | 判定 | 处理 |
|---|---|---|
| 任一值采用格式错误、负数、非整数或超出支持范围的十进制表示 | INVALID | 拒绝证明 |
| `captured` 与 `CaptureProducerRegistrationHighWater` 的权威结果完全一致，且其 D namespace/source binding 已验证 | 仅 `captured` 为 VALID | 仅将该值作为源内证据接受 |
| `installed` 与 `InstallForgetFence` 的权威结果完全一致，且其 ForgetFence namespace/source binding 已验证 | 仅 `installed` 为 VALID | 仅将该值作为源内证据接受 |
| 任一值的权威结果或 namespace/source binding 无法取得或验证 | UNKNOWN | 拒绝；不得推定有效 |
| 需要或尝试对 `captured` 与 `installed` 作跨源数值比较或排序判断 | UNKNOWN | 拒绝；未定义跨源比较 |
| 证明是否接受取决于 `captured` 与 `installed` 之间的关系 | UNKNOWN | fail-closed；不得接受证明 |

补充约束：

1. 两个高水位必须采用非负整数十进制表达。
2. 非十进制表达、负数、非整数表达均判定为 `INVALID`。
3. 每个值必须精确对应其各自权威操作的实际结果。调用方提供的值或从其他字段重建的值不得替代该结果。
4. 禁止由 `admission_high_water` 推导 captured 或 installed。
5. 禁止由 `owner_high_water` 推导 captured 或 installed。
6. 除单独的 `0` 外，任何包含前导零的高水位字符串均为非规范输入，必须以 `INVALID_HIGH_WATER_FORMAT` 拒绝；不得先规范化再比较。
7. 全部由零构成的表示必须视为数值零，零的 canonical 渲染为 `0`。
8. 高水位值的 canonical 十进制渲染不得包含前导零；将收到的值按 canonical 形式重新输出时，必须精确保留其数值。
9. 前导 `+` 或 `-` 号、首尾空白、千位分隔符、指数记法及小数部分均判定为 `INVALID`，不得被归一化为合法值。
10. 实现必须至少支持至 2^63 - 1 的数值。超出实现支持范围的值必须判定为 `INVALID`；禁止静默截断、回绕及浮点强制转换。
11. 不得以字段存在或数值可解析推定 Fence 已安装或当前有效。
12. 仅当两个值属于同一个权威命名空间及同一个来源序列时，才允许进行数值比较。实现必须在比较前通过权威证据确立共同来源命名空间及序列。
13. 按本契约，`captured` 与 `installed` 尚未被确立为同一来源序列中的值。两者的跨源关系仍为 NOT_DECIDED。在适用契约定义权威共同序列域及其绑定证据之前，任何依赖该关系的判定都必须保持为 `UNKNOWN` 并 fail-closed。

**6. 当前性判定**

ForgetFence Currentness Proof 不采用显式 TTL，不设置时间有效期上限。

采用事件驱动失效与权威状态版本比对机制：

1. 每次 ForgetFence 状态发生影响有效性的变更，D 必须推进对应的单调递增状态版本。
2. Currentness Proof 必须携带签发时的 Fence 状态版本。
3. H 必须取得 D 权威当前状态版本。
4. 证明版本与当前版本一致，且 Fence 未撤销、未替换时，证明保持有效。
5. 证明版本与当前版本不一致时，证明判定为 `STALE`。
6. Fence 明确撤销时，证明判定为 `INVALID`。
7. Fence 被更新的 Fence 替换、且被替换的 Fence 未被明确撤销时，证明判定为 `STALE`，不得判定为 `INVALID`。
8. 无法取得权威当前状态版本时，判定为 `UNKNOWN`。
9. 禁止使用本地时钟、缓存时间或证明文件时间替代权威状态版本。
10. **并发校验边界。** 撤销/替换检查与状态版本比对必须针对同一次权威状态版本读取完成；禁止将其拆分到两次读取。
11. 证明必须在每次使用时对权威状态版本重新求值；禁止将 `VALID` 判定跨不同操作缓存复用。
12. 当状态版本在签发与验签之间推进时，验签结果必须反映实际读取到的版本；验签方不得为取得 `VALID` 而反复重读直至观察到匹配版本。

上述条款的边界：第 10–12 项是对验签方的行为义务。存储层字段名与事务机制（第 9 节第 4 项）、状态版本读取失败后的重试/缓存/恢复协议（第 9 节第 8 项）作为**机制**仍属未决。机制未决不得被解释为可以违反第 10–12 项；一致性按可观测属性判定，不按指定机制判定。

三态及有效状态定义：

- `VALID`：证明完整、绑定正确、版本匹配、安装有效且未撤销。
- `STALE`：证明曾经有效，但状态版本或 currentness 条件已经失效。
- `INVALID`：证明格式错误、必需字段缺失、明确绑定冲突、非法高水位或明确撤销。
- `UNKNOWN`：无法取得必要的权威状态或授权信息，尚不能确定有效性。

禁止事项：

1. UNKNOWN 不得按 VALID 处理。
2. STALE 不得作为当前操作的有效授权依据。
3. INVALID 不得通过宽松解析或字段替换恢复为 VALID。
4. 不得仅因证明文件存在就推定 currentness。
5. 当前性丧失、证明失效或降级为 `STALE`、`INVALID`、`UNKNOWN`，不得导致任何已执行的 fade 或 forget 操作被自动回滚、反向执行或重新执行。已执行 fade/forget 的效力独立于证明状态持续存在。
6. 已执行 fade/forget 操作的恢复、补偿与重放机制不属于本契约已定义内容，按第 9 节仍为未决项；未定义不得被解释为授权自动反向执行。

**6.1. 必须具备权威状态，否则拒绝——新设计提案，非 BMCP 1.2.17 已批准事实**

本小节新增显式 fail-closed 拒绝条件。不放宽、替换或重新解释第 6 节及第 8 节判定表中既有的 `STALE`、`INVALID` 或 `UNKNOWN` 语义。

凡依赖 Owner Snapshot 或 ForgetFence proof 的操作，只要用于确立身份、安装状态、currentness 或授权的权威状态缺失、不可用、不完整、相互矛盾或无法验证，该消费者就必须拒绝该操作。

以下情况必须拒绝：

1. 无法明确解析权威 Owner/Authority identity 或 Owner Snapshot Namespace。
2. 无法取得权威 participant set 或其 capture revision。
3. 无法证明完整 manifest、digest、signature、capture boundary 与 installed high-water 属于同一次成功原子发布。
4. 无法读取权威 installed Owner Snapshot high-water，或无法证明该读取对应正在评估的 snapshot。
5. 无法取得 D 权威 ForgetFence state version、撤销/替换状态或所需签发者授权状态。
6. 无法权威确定操作所需的 D ProducerWork Registration Ledger identity 或生命周期状态。
7. 状态读取不完整、内部矛盾、相对于所需判定边界已过期，或缺少必要的权威来源证据。
8. 验证方无法确定所需状态转换发生在相关线性化点之前还是之后。

拒绝语义必须保留既有三态分类：

- `INVALID`：权威证据明确证明身份格式错误、存在显式绑定冲突、高水位无效、明确撤销，或满足其他既有 INVALID 条件时使用。
- `STALE`：权威证据证明某个曾经有效的身份、proof 或 generation，依照既有规则已不再 current 时使用。
- `UNKNOWN`：所需权威状态或证据不可用、不完整、相互矛盾或不足以判定有效性时使用。

`UNKNOWN` 是拒绝结果，不是继续执行许可。实现可以暴露更具体的诊断错误码，但必须保留底层 `UNKNOWN` 判定，不得仅为允许处理而将其映射为 `VALID`、`STALE` 或 `INVALID`。

不得使用 timeout、本地缓存、last-known-good 值、进程内存、副本猜测、调用方断言或 fallback watermark，将不可用的权威状态转换为接受决定。可以尝试重试，但在新的权威评估确立所需状态之前，操作始终处于拒绝状态。重试不得复用先前操作缓存的 `VALID` verdict。

本提案不存在降级接受模式。无法建立权威状态时，依赖该状态的操作不得继续，不得发布新的可用 snapshot，不得将 Fence proof 接受为 current，也不得执行依赖该缺失判定的副作用。

**7. 签发主体与密钥**

签发主体身份采用 Authority 与 Key 分离的结构：

- `issuer_authority_id`：必需，标识 D 授权的签发 Authority。
- `issuer_key_id`：必需，标识实际签发所使用的 Key。

规范要求：

1. 签发主体归属 Authority。
2. 实际签名密钥由独立 Key identity 标识。
3. Ledger identity 不得替代签发主体身份。
4. 一个 Authority 允许管理多个 Key，并允许密钥轮换。
5. 新 Key 生效不自动撤销旧 Key 已签发的证明。
6. 正常轮换后，旧 Key 合法签发的历史证明，在 Fence 状态版本仍 current 且旧 Key 未被追溯撤销时继续有效。
7. 旧 Key 正常退役不自动导致历史证明失效。
8. 旧 Key 因泄露或授权违规被撤销时，受撤销范围影响的证明判定为 INVALID。
9. 签发 Authority 自身的授权被撤销时，依赖该授权的全部证明必须判定为 `INVALID`。此判定独立于 Key 自身状态：即使 Key 本身未被泄露、未过期、也未曾被单独撤销，也不得在底层 Authority 授权被撤销后继续维持证明有效。
10. 不得由 Key 级撤销推定 Authority 级撤销，也不得由 Authority 级撤销推定 Key 级撤销。两类撤销范围必须分别跟踪、分别求值。
11. H 必须验证 Key 与 Authority 的授权归属及签发时有效性。
12. 不得仅凭 `issuer_key_id` 存在就接受证明。

签名算法、密钥注册表 schema、密钥撤销时间戳及历史撤销证明格式不属于本契约的已定义内容。

**8. 判定表**

| 输入状态 | 判定 | 处理 |
|---|---|---|
| 命名空间标识符缺失 | INVALID | 拒绝 |
| 命名空间标识符为空串 | INVALID | 拒绝 |
| 大小写不同但规范化后相同 | VALID | 规范化后比较 |
| 存在无法合法解码的转义 | INVALID | 拒绝 |
| 契约版本与要求不匹配 | STALE | 不接受当前身份 |
| Authority 明确绑定错误 | INVALID | 拒绝 |
| Ledger 已撤销 | INVALID | 拒绝 |
| Ledger 已确认退役 | INVALID | 拒绝 |
| Ledger 迁移但连续性无法确认 | UNKNOWN | 暂停接受 |
| Fence 状态版本与当前版本一致 | VALID | 继续验证其他约束 |
| Fence 状态版本不一致 | STALE | 重新取得证明 |
| Fence 明确撤销 | INVALID | 拒绝 |
| Fence 被更新 Fence 替换且未明确撤销 | STALE | 重新取得证明 |
| 权威状态版本无法取得 | UNKNOWN | 不得通过 |
| `captured` 与其权威 D Producer Registration High Water 结果完全一致，且来源绑定已验证 | 仅 `captured` 为 VALID | 仅接受为源内证据 |
| `installed` 与其权威 ForgetFence High Water 结果完全一致，且来源绑定已验证 | 仅 `installed` 为 VALID | 仅接受为源内证据 |
| 任一高水位值格式错误、为负数、非整数或超出支持范围 | INVALID | 拒绝证明 |
| 任一高水位值的权威结果或来源绑定无法验证 | UNKNOWN | 拒绝；不得推定有效 |
| 需要或尝试对 `captured` 与 `installed` 作跨源数值比较或排序判断 | UNKNOWN | 拒绝；未定义跨源比较 |
| 证明接受取决于 `captured` 与 `installed` 之间的关系 | UNKNOWN | fail-closed；不得接受证明 |
| 高水位值包含前导零 | INVALID | 使用 `INVALID_HIGH_WATER_FORMAT` 拒绝；不得将非法输入规范化 |
| 必需签发主体字段缺失 | INVALID | 拒绝 |
| 签发 Key 授权状态无法确认 | UNKNOWN | 不得通过 |
| 签发 Authority 授权已撤销 | INVALID | 按范围拒绝 |
| 旧 Key 正常轮换退役且证明仍 current | VALID | 继续接受 |
| 旧 Key 明确被追溯撤销 | INVALID | 拒绝 |
| Owner Snapshot participant set 在原子发布前发生变化 | STALE 或 UNKNOWN，依据权威证据判定 | 中止完整捕获；不得发布 |
| Owner Snapshot manifest、digest、signature 或 installed high-water 不属于同一次原子发布 | INVALID | 拒绝候选 snapshot |
| 无法确定 Owner Snapshot 原子提交结果 | UNKNOWN | 拒绝；不得暴露候选 snapshot |
| 无法权威解析 Owner Snapshot Namespace | UNKNOWN | 拒绝；不得降级接受 |
| 使用 H Idempotency Namespace 代替 Owner Snapshot Namespace | INVALID | 拒绝命名空间替代 |
| 使用 D ProducerWork Registration Ledger Namespace 代替 Owner Snapshot Namespace | INVALID | 拒绝命名空间替代 |
| 使用 Owner Snapshot Namespace 代替 H Idempotency Namespace | INVALID | 拒绝命名空间替代 |
| 使用 Owner Snapshot Namespace 代替 D ProducerWork Registration Ledger Namespace | INVALID | 拒绝命名空间替代 |
| 所需权威状态不可用或不完整 | UNKNOWN | 拒绝；不得降级接受 |


STALE / INVALID 边界（Owner 裁决 #3324）：低于当前权威 Fence generation，或被更新 Fence 替换但未被明确撤销的历史 proof，必须判定为 `STALE`，不得折叠为 `INVALID`。只有格式/字段非法、明确绑定冲突、明确撤销或签发授权撤销才判定为 `INVALID`；权威状态不可用仍为 `UNKNOWN`。

**9. 未决项（NOT_DECIDED）**

以下事项不属于本版本已经确定的规范：

1. 具体密码学签名算法、签名封装及验签实现。
2. 密钥注册表的物理及逻辑 schema。
3. 密钥撤销时间戳、撤销传播协议及历史证明追溯撤销范围的具体表示。
4. Fence 状态版本在存储层的字段名、事务机制及持久化方式。
5. Currentness Proof 的具体序列化 schema 和字段编码。
6. Unicode 规范化及 Case Folding 所采用的 Unicode 数据版本。
7. 命名空间迁移、历史身份继承及跨版本迁移协议。
8. 状态版本读取失败后的重试、缓存及恢复协议。
9. Fade/forget 已执行操作的审计保留、重放及补偿机制。
10. D、H 之间权威状态查询接口及其传输协议。
11. 用于实现新增 Owner Snapshot 原子捕获窗口的具体存储事务技术、锁策略或等价机制。
12. Owner Snapshot Namespace 的具体序列化及字段编码，但前提是继续满足第 3.1 节的独立命名空间与权威绑定要求。
13. D 通过 `CaptureProducerRegistrationHighWater` 捕获的 Producer Registration High Water 与 `InstallForgetFence` 安装的 ForgetFence High Water 之间是否存在权威关系，包括共同序列域、映射或可比较性的证明。在适用契约定义该关系并提供权威绑定证据之前，跨源比较仍为 NOT_DECIDED；任何依赖该关系的判定都必须保持为 `UNKNOWN` 并 fail-closed。

百分号编码字符集合（第 4 节）、高水位前导零策略（第 5 节）、Fence 替换的判定边界（第 6 节）及 Authority 级撤销范围（第 7 节）属于本版本已经确定的内容，不得被列为未决项，也不得交由实现方自行裁量。

第 2.1、3.1、6.1 节的新设计提案，仅在各自明确规定的范围内构成规范性要求。其实现机制仍可按上述内容保持未决；但机制未决不得被解释为允许削弱这些提案规定的可观测原子性、命名空间隔离或 fail-closed 要求。

未决项不得由实现自行推定为已经获得 D 契约授权。

**10. 一致性状态**

| 检查项目 | 状态 |
|---|---|
| IMPLEMENTATION | NOT_IMPLEMENTED |
| CONFORMANCE VECTORS | SPECIFIED_NOT_RUN |
| EXACT-HEAD CI | NOT_RUN |

本版本仅记录规范决定，不证明代码实现、组合 runtime 验证、CI 验证或生产环境一致性。

任何实现方在宣称符合本契约前，必须完成相应实现、精确版本验证及完整 conformance vectors 执行，并提供可核验的证据。

---
