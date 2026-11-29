# SYS-RISK-001 独立审查记录

- 工作项：AID-2026-345
- 仓库：`oahcom/AiMemoryBrainArchitecture`
- 跟踪 Issue：#262（AC8 — Owner 审查最终评估结果）
- 审查会话：`6b0a4c67-d6e4-83ec-b877-6696d8452de8`（独立审查者；非 AID-2026-345 产出方）
- 最终结论：**ACCEPT_WITH_FINDINGS** — 仍有 1 条 finding 未闭合（finding 5，`BASELINE_NOT_AVAILABLE`）；AC8 仍为 `OUT-OF-SCOPE(dev-baseline)`
- 轮次：4 次往返 — 第 1 轮审 `b8e71782a`（REJECT）；第 2 轮审 2026-11-29 整改轮（ACCEPT_WITH_FINDINGS）；第 2 轮补充材料（结论不变，correction 9 闭合）；第 3 轮按 PR #1630 head `17cc5b920` 复核 AC8 findings 整改（ACCEPT_WITH_FINDINGS；finding 1–4 与 6 闭合；finding 5 未闭合）
- 权威性说明：英文记录 `reviews/architecture/SYS-RISK-001-REVIEW.md` 保存三轮回复原文。本文件为对应中文记录：第 2、3 轮正文直接取自审查者的中文回复原文；第 1 轮审查者以英文回复，本文件只记录其结论摘要与两表，逐字原文见英文记录 §A。

## 被审对象

| 路径 | Blob SHA（被审 HEAD b8e71782a） |
|---|---|
| `reviews/architecture/SYS-RISK-001.en.md` | `df5c05f4d26e5048bdd72e729a945380a4816322` |
| `reviews/architecture/SYS-RISK-001.zh-CN.md` | `0a00ea2d486c294e1721e502b635af9508e1a9c3` |
| `reviews/complexity/architecture-complexity-assessment.en.md` | `58f378108e9461c19ae606ac43768aa27f3f189a` |
| `reviews/complexity/architecture-complexity-assessment.zh-CN.md` | `7dbb512db8a192f86aa455ffff2edcb9f1dda119` |
| `14-ai-development/work-items/AID-2026-293/carrier-data.yaml` | `91eb79ef9f5051e747b89e48477b7f354c5007e6` |
| `scripts/ci/check_aid_2026_293_carriers.py` | `a51da04b3d3aa9ca91e0203a9d187ca300d80d33` |
| `scripts/ci/test_check_aid_2026_293_carriers.py` | `d90c8c0028c02257f81bdc4d5762f19bf99f6bb7` |
| `reviews/architecture/SYS-RISK-001-REVIEW.md` | `d2dda76b3c9d200e7e4c9b144847125c10e4da9e` |

## 第 1 轮 — 审 `b8e71782a`（2026-11-28）— 结论 REJECT

审查状态 `COMPLETED_WITH_FINDINGS`；被审 HEAD `b8e71782a`（分支 `pr1487`）；风险登记册基线 `31c1e5d83e7dad326dbd4b69d4a8e19534718ff1`。逐字原文见英文记录 §A。

**6 条未闭合 finding（摘要）**：

1. 风险引用的实质支撑缺口：R-01、R-02、R-05 引文与核心命题不符；R-03、R-04、R-06、R-07、R-08、R-10 仅获部分支撑。
2. R-09 的检索状态验证只基于声明：R3 不要求可独立检查的检索输出，也不校验检索命令与范围的充分性。
3. 校验器 PASS 措辞可能被过度解读：`10/10 structural and source-evidence rules satisfied` 不构成每条风险主张的实质支撑。
4. 全文档双语一致性未验证：完整中文 R-01 至 R-10 行与其余复杂度章节未提供。
5. 历史八列分数保留未验证：完整历史八列及其 prior baseline 未提供。
6. 评审记录模板中的 `Reviewed objects` 表过期：仍列四个旧 blob SHA，而非 §2 的八个对象。

**9 条 required corrections（摘要）**：

1. 重审 R-01/R-02/R-05 引用，或把命题收窄到现有行实际证明的范围。
2. 对 R-03/R-04/R-06/R-07/R-08/R-10 显式区分「已支持部分」与「未建立部分」。
3. 加固 R3，使 `NO_EVIDENCE_FOUND` 需要可验证的检索证据。
4. 增加伪造 `NO_EVIDENCE_FOUND` 声明的负例测试并断言拒绝。
5. 澄清校验器成功措辞，不得读作认证每条风险的语义支撑。
6. 保留 R-09 支撑行，改写任何 `NO_SUPPORTING_LINE` 描述，且不得把存在命中当作全部要求已解决。
7. 完成全文档双语比较后再声明一致性。
8. 与 prior baseline 比较历史八列分数后再声明保留。
9. 刷新 `Reviewed objects` 表。

## 第 2 轮 — 整改轮（2026-11-29）— 结论 ACCEPT_WITH_FINDINGS

## 1. DISPOSITION

**ACCEPT_WITH_FINDINGS**

本轮整改已实质收窄 R-01、R-02、R-05 的证据主张，为 R-03、R-04、R-06、R-07、R-08、R-10 明确划分支持范围，并修正 R-09 的检索判读。但校验器措辞、R3 检索证据加固、双语实际逐格核对及历史八列基线对比仍未完成或无法验证，因此不能作无保留 AC8 通过结论。

## 2. CLOSED FINDINGS

1. **原 Finding 1：风险主张与引用证据范围不匹配。**  
   就本轮提供的风险登记册文本，R-01、R-02、R-05 已收窄为引用实际支持的命题，并明确保留未被引用证明的部分。依据：§4 的 R-01、R-02、R-05；§27 的对应整改记录。R-03、R-04、R-06、R-07、R-08、R-10 也已增加支持范围与未支持剩余命题，依据：§4 对应行及 §27 R-03、R-04、R-06、R-07、R-08、R-10。

2. **原 Finding 6：Reviewed objects 信息过时。**  
   §26.4 明确记载 Correction 9 已落盘至 `reviews/architecture/SYS-RISK-001-REVIEW.md`。但本轮没有提供更新后的 REVIEW 表格正文，因此这里只能确认文本作出了已落盘声明，不能独立核验八个对象是否全部正确刷新。此项仍列为部分未闭合，详见 Correction Status。

## 3. OPEN FINDINGS

1. **R3 检索证据仍未加固。**  
   §26.4 明确记载 Correction 3 未落盘，且当前生效校验器是 `scripts/ci/aid_2026_345_carrier_validation.py`。本轮没有提供可验证的检索证据产物、检索范围充分性验证或对应实现。

2. **伪造 `NO_EVIDENCE_FOUND` 的负例测试仍缺失。**  
   §26.4 明确记载 Correction 4 未落盘。当前材料没有展示能够拒绝无关命令、无关范围或伪造检索结果的负例测试。

3. **校验器成功措辞仍未修正。**  
   §26.4 明确记载 Correction 5 未落盘，并说明成功输出仍位于 `scripts/ci/aid_2026_345_carrier_validation.py:625`。现有文本没有给出新的成功输出，因而仍不能排除将结构校验误读为风险主张语义证明的问题。

4. **双语逐字段实际核对未完成。**  
   §26.2 给出了 10 行 × 9 字段的核对方法和结论规则，但没有提供 90 个字段格的实际结果。§26.4 也明确表示不代为断言一致性结论。

5. **历史八列分数保留尚未验证。**  
   §26.3 明确表示没有取得完整历史基线，故不能判断历史八列是否保留。

6. **R-09 风险标题仍有超出所列证据的表述。**  
   R-09 行写明“尚无选定物理拓扑”，但其证据说明仅称所列来源“不能证明已选定部署架构”，这不能逻辑推出“尚无选定物理拓扑”。应将标题进一步改为证据边界表述，例如“**现有证据尚未建立与安全声明相匹配的部署拓扑和运维恢复模型。**”依据：§4 R-09 的风险标题与同一行的验证证据段。

## 4. REQUIRED CORRECTIONS

1. 完成 Correction 3：针对当前生效校验器加固 `NO_EVIDENCE_FOUND`，要求保存可检查的命令、精确 revision、搜索范围和命中结果，并验证检索范围与风险命题的相关性。
2. 完成 Correction 4：增加伪造或无关检索声明的负例测试，证明校验器拒绝不相关命令、范围或结果。
3. 完成 Correction 5：修正当前生效校验器的成功输出，使其明确只认证载体结构和指定的来源引用属性，不认证风险主张的真实性、语义支撑或完整性。
4. 完成 Correction 7：实际执行 R-01 至 R-10 的 90 格双语核对，记录每格结果及差异；在完成前不得声明完整双语一致。
5. 完成 Correction 8：取得本次评审前的历史基线，逐模块、逐列比较八列历史分数；未取得基线时继续明确标注 `BASELINE_NOT_AVAILABLE`。
6. 修正 R-09 风险标题，避免把“所列证据不能证明存在”写成“已证明不存在”。
7. 提供更新后的 REVIEW `Reviewed objects` 表格正文，以便核验 Correction 9 的实际内容和 SHA。

## 5. CORRECTION STATUS

| Correction | 状态 | 理由 |
|---|---|---|
| 1 | APPLIED | R-01、R-02、R-05 已按引用证据收窄命题，并明确引用未证明的内容。依据：§4 对应行、§27 R-01/R-02/R-05。 |
| 2 | APPLIED | R-03、R-04、R-06、R-07、R-08、R-10 已明确写出支持范围与未支持剩余命题。依据：§4 对应行、§27 对应整改记录。 |
| 3 | NOT_APPLIED | §26.4 明确记载未落盘；当前生效校验器及其位置已被指出，但没有实现或可验证的检索证据产物。 |
| 4 | NOT_APPLIED | §26.4 明确记载未落盘；没有展示针对伪造 `NO_EVIDENCE_FOUND` 的负例测试。 |
| 5 | NOT_APPLIED | §26.4 明确记载保留原措辞；没有提供当前生效校验器的修正输出。 |
| 6 | PARTIAL | R-09 登记册行已采纳支撑行并纠正 `NO_SUPPORTING_LINE` 判读；但本轮没有提供 carrier YAML 的更新正文，无法核验载体字段也已同步修正。 |
| 7 | PARTIAL | §26.2 已产出完整核对方法、90 格模板和判定规则；没有实际逐格结果，且 §26.4 明确不作一致性结论。 |
| 8 | PARTIAL | §26.3 已产出基线比较方法，并正确声明 `BASELINE_NOT_AVAILABLE`；没有历史基线及实际数值比较。 |
| 9 | PARTIAL | §26.4 声称已更新 REVIEW 文件，但本轮没有提供更新后的 `Reviewed objects` 表格，无法核验完整性及 SHA。 |

## 6. BILINGUAL PARITY

<badge color="warning">PARITY_INCOMPLETE</badge>

已检查的范围：

- 中文 §4 的 R-01 至 R-10 风险登记册。
- 中文 §26.2 的双语核对规则、90 格表格模板及最终结论定义。
- 中文 §27 对 R-01 至 R-10 的整改记录与所声明的改后行号。
- 英文风险登记册的对应内容只能依据本轮前已提供的审查上下文；当前材料没有同时呈现两份完整文档及其全部对应行，不能据此完成逐格复核。

**尚无可据以确认的 90 格实际核对结果，因此不能判定 `FULL_PARITY_PASS`。** 当前也没有足够的成对英文、中文行文本和行号，能够可靠列出一个具体的双语 `DIFF` 及其双方行号。这里的 `PARITY_INCOMPLETE` 表示核对证据不足，不代表已确认存在双语差异。

另有一项中文文本内部的证据范围问题：§4 R-09 的“尚无选定物理拓扑”强于同一行证据段“不能证明已选定部署架构”的表述。该问题是风险主张与证据之间的范围问题；在未核对英文对应行前，不将其认定为双语 `DIFF`。

## 7. HISTORICAL SCORE

**是。`BASELINE_NOT_AVAILABLE` 是当前所提供材料的正确结论。**

§26.3 明确说明没有提供完整历史八列基线及其 prior baseline，并规定未取得历史基线时不得判定 `PRESERVED` 或 `PASS`。因此当前不得声称历史八列已保留。

## 8. AC8 SIGN-OFF

**OUT-OF-SCOPE(dev-baseline)**

本轮材料足以支持部分整改项关闭，但 R3 检索证据、负例测试、校验器成功措辞、实际双语逐格核对和历史八列基线验证仍未完成或不可验证。不能据此签署完整 AC8 通过。

## 9. REVIEWED OBJECTS

本轮给定的两个风险登记册 Blob SHA：

| 文件 | Blob SHA |
|---|---|
| `reviews/architecture/SYS-RISK-001.en.md` | `df5c05f4d26e5048bdd72e729a945380a4816322` |
| `reviews/architecture/SYS-RISK-001.zh-CN.md` | `0a00ea2d486c294e1721e502b635af9508e1a9c3` |
## 第 2 轮补充材料 — Blob SHA 与 REVIEW 的 `Reviewed objects` 表 — 结论 ACCEPT_WITH_FINDINGS（不变）

## 1. DISPOSITION

**ACCEPT_WITH_FINDINGS**（不变）

针对同一份未改动的登记册字节，补充材料没有改变登记册本身的证据范围问题，也没有完成尚未执行的校验器整改、双语逐格核对或历史分数比较。因此维持上一轮结论。

## 2. CORRECTION STATUS 变更

| Correction | 上轮状态 | 更新状态 | 理由 |
|---|---|---|---|
| 9 | PARTIAL | **APPLIED** | 已提供 `SYS-RISK-001-REVIEW.md` 中实际落盘的 `Reviewed objects` 小节。表头明确限定为 `reviewed HEAD b8e71782a`，八个对象均列出对应 Blob SHA。该表记录的是 round-1 被审对象，不要求其 SHA 等于本轮 round-2 登记册 SHA。 |

**其余 Correction 1–8：不变。**

Correction 9 表中的 AID-2026-293 文件在当前 `main` 上不存在，不妨碍该表作为 `b8e71782a` 历史评审对象清单的准确记录；不能把历史评审对象清单误解为当前 `main` 文件清单。

## 3. CLOSED FINDINGS

1. **风险主张与引用证据范围不匹配：已关闭。**  
   R-01、R-02、R-05 已收窄主张；R-03、R-04、R-06、R-07、R-08、R-10 已区分支持范围与未支持剩余命题。依据：§4 对应风险行、§27 对应整改记录。

2. **Reviewed objects 表未按 Correction 9 刷新：已关闭。**  
   已提供实际落盘正文，表头明确标识 `reviewed HEAD b8e71782a`，并列出八个对象及其 Blob SHA。依据：`SYS-RISK-001-REVIEW.md` §A 的 `Reviewed objects` 小节。

## 4. OPEN FINDINGS

1. **R3 检索证据加固未完成。**  
   Correction 3 未落盘。依据：§26.4。

2. **伪造 `NO_EVIDENCE_FOUND` 的负例测试缺失。**  
   Correction 4 未落盘。依据：§26.4。

3. **当前生效校验器的成功措辞未修正。**  
   Correction 5 未落盘；当前成功行仍指向 `scripts/ci/aid_2026_345_carrier_validation.py:625`。依据：§26.4。

4. **双语逐字段实际核对未完成。**  
   §26.2 仅提供方法、模板和判定规则，没有提供 90 格实际核对结果；§26.4 明确不代为断言一致性。

5. **历史八列分数保留尚未验证。**  
   未取得完整历史基线，不能判定 `PRESERVED`。依据：§26.3。

6. **R-09 风险标题仍强于所列证据。**  
   “尚无选定物理拓扑”不能由“所列证据不能证明已选定部署架构”推出。建议改为“现有证据尚未建立与安全声明相匹配的部署拓扑和运维恢复模型”。依据：§4 R-09 的风险标题及同一行验证证据段。

## 5. REVIEWED OBJECTS

本轮实际被审字节的 Blob SHA：

| 文件 | Blob SHA |
|---|---|
| `reviews/architecture/SYS-RISK-001.en.md` | `66d0737e4780fa3dca1705bc6a2ae5dd1446af53` |
| `reviews/architecture/SYS-RISK-001.zh-CN.md` | `f362764aefb392aa1c945d87e9e040926a66a043` |

此前的 `df5c05f4d26e5048bdd72e729a945380a4816322` 和 `0a00ea2d486c294e1721e502b635af9508e1a9c3` 是 round-1 被审字节，不是本轮对象 SHA。

## 第 3 轮 — AC8 整改复核（2026-11-29）— 结论 ACCEPT_WITH_FINDINGS

PR #1630 在本记录落盘前已以 squash `c67ef50ae` 合入。复核本身已在 head `17cc5b920` 上完成，本节是事后落盘的复核记录；因此合入时 PR 正文中“已在本处记录”的说法先于仓库内容。

第 C 轮记录的六条 finding 在分支 `fix/262-ac8-findings-2026-11-29` 上处理，交付为 PR #1630。本轮按**交付字节**重新请求评审，不复用第 C 轮的字节。

### 1. REVIEWED OBJECTS

PR #1630 head `17cc5b920` 的交付字节：

| 文件 | Blob SHA |
|---|---|
| `reviews/architecture/SYS-RISK-001.en.md` | `4d9862c7d1f83581e99bf96ad1df161bdd29b150` |
| `reviews/architecture/SYS-RISK-001.zh-CN.md` | `abaa0bfb5839b34d05df36fef6f792cc93794199` |
| `tests/session_evidence/test_aid_2026_345_register_quotes.py` | `0cf0fa7e5b3252182017ca39fef8d48032b7693c` |
| `scripts/ci/aid_2026_345_carrier_validation.py` | `49ddfd12be5e1510d156148fac6e2c6b5f1f3b0a` |
| `tests/session_evidence/test_aid_2026_345_carriers.py` | `1413d999dcee063e0f6b0a895d3448a5221b2b69` |

### 2. 首次复核请求 — 回复引用了改动前字节

首次回复的 `REVIEWED OBJECTS` 表列出 `66d0737e4780fa3dca1705bc6a2ae5dd1446af53` 与 `f362764aefb392aa1c945d87e9e040926a66a043`。这两者是 `origin/main` 的字节，即本轮改动前的字节；其 finding 内容也重复第 C 轮原文（包括「成功行仍指向 `:625`」这一已不成立的判断）。因此该回复不构成本轮对交付字节的评审，不记为本轮结论。

### 3. 按交付字节重出的结论

在点名交付 Blob 后，评审回复原文：

```text
**本轮已按 PR #1630 的 head `17cc5b920` 重新读取，不沿用上一轮字节。** 三个 Blob SHA 均与本次指定值一致：

## 1. REVIEWED OBJECTS

| 文件 | 实际读取的 Blob SHA |
|---|---|
| `reviews/architecture/SYS-RISK-001.en.md` | `4d9862c7d1f83581e99bf96ad1df161bdd29b150` |
| `reviews/architecture/SYS-RISK-001.zh-CN.md` | `abaa0bfb5839b34d05df36fef6f792cc93794199` |
| `tests/session_evidence/test_aid_2026_345_register_quotes.py` | `0cf0fa7e5b3252182017ca39fef8d48032b7693c` |

## 2. Findings 1–6

1. **OPEN** — R3/R11 的职责划分在登记册中已具体记录：EN `SYS-RISK-001.en.md:1073-1081`。但本轮三个已读 Blob 不包含 `scripts/ci/aid_2026_345_carrier_validation.py`，因此我不能从实际读取的实现字节确认 `:531`、`:500-510` 及 `:68-189` 的执行行为。登记册中的说明本身不能替代实现核验。

2. **OPEN** — EN `SYS-RISK-001.en.md:1083-1091` 列出了两条 CLI 负例测试及 exit `1` 断言；但实际测试实现位于 `tests/session_evidence/test_aid_2026_345_carriers.py`，不在本轮三个已读 Blob 中。第三个已读 Blob 是 `test_aid_2026_345_register_quotes.py`，不能证明那两条 CLI 负例存在并执行。

3. **CLOSED** — EN `SYS-RISK-001.en.md:1096-1106` 已将成功输出引用更正为 `aid_2026_345_carrier_validation.py:642-643`，并将 Manifest 引用更正为 `:170-172`、`:288-290`；`:1106` 明确说明旧版 `:625` 和旧 Manifest 行号已纠正。此项关闭的是登记册中的错误引用修正；本轮没有读取 validator 或 manifest Blob，故不把它扩大解释为独立验证了输出与 Manifest 的运行时一致性。

4. **CLOSED** — EN `SYS-RISK-001.en.md:1160-1178` 给出 90 格逐格矩阵及初次 `88 PASS / 2 DIFF / 0 MISSING`；`:1264-1287` 记录两格修正后的 `90 PASS / 0 DIFF / 0 MISSING` 和 `FULL_PARITY_PASS`。中文对应结果见 ZH `SYS-RISK-001.zh-CN.md:1250-1290`。本轮读取的两份登记册字节中，最终结果和 §27 的引用一致。

5. **OPEN** — EN `SYS-RISK-001.en.md:1130-1136` 明确保留 `BASELINE_NOT_AVAILABLE`，并明确说无法建立历史八列分数是否保留，也不作 `PRESERVED` 判定。缺失的具体内容是完整历史八列基线及其可比较数据；当前字节没有提供它们。因此这项历史分数保留核验仍未完成。

6. **CLOSED** — EN `SYS-RISK-001.en.md:109` 已改为 “Operational architecture and disaster recovery are under-specified relative to safety claims”；ZH `SYS-RISK-001.zh-CN.md:109` 已改为“相对于安全声明，运维架构和灾难恢复定义不足”。两处都不再把“引用证据未建立拓扑”写成“已证明不存在已选拓扑”。

## 3. Disposition

**DISPOSITION: `ACCEPT_WITH_FINDINGS`**

**REMAINING: 2**

仍开放的两项是 Finding 1（R3/R11 实现行为未由本轮读取的实现 Blob 直接核验）和 Finding 2（两条 CLI 负例测试的测试实现未包含在本轮读取的 Blob 中）；另有 Finding 5 的历史基线仍不可用。
```

### 4. Finding 1 与 Finding 2 — 补交实现字节后关闭

上述回复中这两条仍为 OPEN，唯一理由是本轮提交未包含 `scripts/ci/aid_2026_345_carrier_validation.py` 与 `tests/session_evidence/test_aid_2026_345_carriers.py`。补交这两个 Blob 及实际执行输出后重新判定。

评审回复原文：

```text
1. **Finding 1 — CLOSED**
   - `scripts/ci/aid_2026_345_carrier_validation.py:493-510`：R3 的 `PATH_LINE` 分支调用 `validate_source_evidence`；`NO_EVIDENCE_FOUND` 分支检查检索命令、范围及 `search_executed is True`。
   - 同文件 `:192-215`：R11 对 `NO_EVIDENCE_FOUND` 执行式零命中检索进行校验。
   - 同文件 `:68-73`：来源证据校验声明了路径、行号或整行引文无效时 fail closed 的语义。
   - 同文件 `:531`：每个 risk 均调用 `validate_no_evidence_search`。
   - 成功输出位置为同文件 `:642-643`，与登记材料所引位置一致。

2. **Finding 2 — CLOSED**
   - `tests/session_evidence/test_aid_2026_345_carriers.py:303-320`：`run_cli` 通过子进程实际运行 validator，并捕获输出及退出码。
   - 同文件 `:322-338`：伪造 `PATH_LINE` 引文的负向测试，断言退出码为 `1` 且包含 `R10_QUOTE_MATCHES_LINE`。
   - 同文件 `:340-364`：声明 `NO_EVIDENCE_FOUND` 但检索命中的负向测试，断言退出码为 `1` 且输出包含 `expected zero`。
   - 提供的执行记录显示 150 项测试通过；validator 实际运行输出 PASS、退出码 `0`。

3. **DISPOSITION:** `ACCEPT_WITH_FINDINGS`

   **REMAINING:** `1` — 仍 OPEN：
   - **Finding 5**：`BASELINE_NOT_AVAILABLE`；历史八列基线及可比较数据仍不可用，历史分数是否保留尚未得到证明。
```

### 5. 结果

- Finding 1、2、3、4、6：`CLOSED`。
- Finding 5：`OPEN`。`BASELINE_NOT_AVAILABLE` 原样保留；未取得完整历史八列基线，因此不作 `PRESERVED` 判定。
- 结论：`ACCEPT_WITH_FINDINGS`。
- 剩余 finding 数：1（仅 finding 5）。

结论与剩余数为评审方给出。本记录不把它表述为 Owner 接受，本记录也不合并 PR #1630。
