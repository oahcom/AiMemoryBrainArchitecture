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
      approval_applicability: "Applicable-To-Current-Version"
      approval_scope:
        type: "Full-document"
      approved_version:
        scheme: "content-hash"
        value: "70af38e67ef9415e9e0a17b3de7c5441e6784b64d6d791b3b05818449df49146"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      decision_status: "Approved"
      evidence_reference:
        - "Issue #25 comments 7008208052 (NS-PR-01..05), 7008249894 (FC-01..04), 7009205234 (four decisions)"
        - "Owner Architecture Ruling 2026-12-01 decision 2: Phase 1 DECIDED protocol baseline is BMCP 1.2.17 (#2062, #1999)"
        - "Owner H design-stage approval 2026-12-02 (Phase 1 BMCP 1.2.17 DECIDED; 1.3.0 remains CANDIDATE Phase-2; implementation unverified)"
      revocation: null
    archival:
      archival_reason: null
      archival_reference: null
      archived_date: null
    evidence_verification:
      last_verification_note: "Body bytes below are preserved; only the section 1 version and status lines are updated for the Owner ruling. No implementation, conformance-vector or CI evidence is asserted."
      last_verified_date: null
      verification_status: "Unverified"
    modification_status: "Modified"
    supersession:
      effective_date: null
      supersedes: []
      supersession_reason: null
    usage_status: "Active"
  role: "design-specification"
  steward: "user-authorized operator (delegated by account owner)"
---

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

**2. 适用范围与不适用范围**

适用范围：

1. ProducerWork Registration Ledger 命名空间的身份、绑定、规范化及 currentness。
2. ForgetFence Currentness Proof 的构成、验证、双高水位比较、版本控制及撤销。

不适用范围：

1. 密码学签名算法及其具体实现。
2. 密钥注册表 schema、密钥存储及密钥分发实现。
3. Storage 物理映射、物理存储布局及底层数据迁移。
4. 未经本契约定义的 H、I 侧实现细节。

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

**4. Canonicalization 算法**

所有命名空间标识符必须按以下六步顺序规范化。百分号解码必须先于规范化与大小写折叠；对仍处于编码态的段执行规范化或折叠属禁止行为。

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

- `captured`：`CaptureProducerRegistrationHighWater` 实际捕获的 Producer Registration High Water。
- `installed`：`InstallForgetFence` 实际成功安装的 ForgetFence High Water。

两者必须分别取得，不得相互伪造或推导。

| 比较关系 | 判定 | 处理 |
|---|---|---|
| installed = captured | VALID | 允许通过 |
| installed > captured | VALID | 允许通过 |
| installed < captured | INVALID | 拒绝证明 |

补充约束：

1. 两个高水位必须采用非负整数十进制表达。
2. 非十进制表达、负数、非整数表达均判定为 `INVALID`。
3. 两个值必须分别对应其权威操作的实际结果。
4. 禁止由 `admission_high_water` 推导 captured 或 installed。
5. 禁止由 `owner_high_water` 推导 captured 或 installed。
6. 前导零必须被接受，且不得改变数值；比较必须基于数值进行，不得基于字符串形式进行。
7. 全部由零构成的表示必须视为数值零，零的 canonical 渲染为 `0`。
8. 高水位值的 canonical 十进制渲染不得包含前导零；将收到的值按 canonical 形式重新输出时，必须精确保留其数值。
9. 前导 `+` 或 `-` 号、首尾空白、千位分隔符、指数记法及小数部分均判定为 `INVALID`，不得被归一化为合法值。
10. 实现必须至少支持至 2^63 - 1 的数值。超出实现支持范围的值必须判定为 `INVALID`；禁止静默截断、回绕及浮点强制转换。
11. 不得以字段存在或数值可解析推定 Fence 已安装或当前有效。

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
| installed = captured | VALID | 允许 |
| installed > captured | VALID | 允许 |
| installed < captured | INVALID | 拒绝 |
| 高水位包含非十进制字符 | INVALID | 拒绝 |
| 高水位包含前导零 | VALID | 规范化后按数值比较 |
| 高水位超出支持范围 | INVALID | 拒绝 |
| 必需签发主体字段缺失 | INVALID | 拒绝 |
| 签发 Key 授权状态无法确认 | UNKNOWN | 不得通过 |
| 签发 Authority 授权已撤销 | INVALID | 按范围拒绝 |
| 旧 Key 正常轮换退役且证明仍 current | VALID | 继续接受 |
| 旧 Key 明确被追溯撤销 | INVALID | 拒绝 |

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

百分号编码字符集合（第 4 节）、高水位前导零策略（第 5 节）、Fence 替换的判定边界（第 6 节）及 Authority 级撤销范围（第 7 节）属于本版本已经确定的内容，不得被列为未决项，也不得交由实现方自行裁量。

未决项不得由实现自行推定为已经获得 D 契约授权。

**10. 一致性状态**

| 检查项目 | 状态 |
|---|---|
| IMPLEMENTATION | NOT_IMPLEMENTED |
| CONFORMANCE VECTORS | SPECIFIED_NOT_RUN |
| EXACT-HEAD CI | NOT_RUN |

本版本仅记录规范决定，不证明代码实现、组合 runtime 验证、CI 验证或生产环境一致性。

任何实现方在宣称符合本契约前，必须完成相应实现、精确版本验证及完整 conformance vectors 执行，并提供可核验的证据。