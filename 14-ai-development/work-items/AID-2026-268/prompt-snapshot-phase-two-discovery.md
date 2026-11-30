---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-268/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Byte-for-byte executed prompt snapshot (multiple delivery rounds concatenated in order); SHA-256 and byte count are recorded in the corresponding session evidence document."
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
    canonical_status: Non-Canonical
    canonical_scope: "Executed prompt snapshot for the phase-two shape discovery slice"
    canonical_scope_id: "ai-development/aid-2026-268-phase-two-shape-discovery-prompt"
    canonical_scope_keywords:
      - "manifest"
      - "blob-pin"
      - "shape-discovery"
      - "candidate-occurrence"
      - "phase-two"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

<!-- prompt: p2_discovery.md -->
# #1350 阶段二：通用形状发现模块（第一个交付物）

阶段一（固定字段清单 A–F、六分类、双台账）已合并进 main。现在进阶段二：实现 #1350 第 2 节「shape-based candidate discovery」。本文件只做**发现层**，不做验证、不做 Git 查询、不做 scope 判定。

## 契约原文（逐字，必须全部满足）

```
### 2.1 Discovery is independent of registration

The checker MUST use full YAML scalar occurrence discovery.

`blob_pins` is optional supplementary metadata. It is not the source of truth for candidate discovery, and its absence is not an error.

The candidate universe is determined by scalar shape, not field names.

For every manifest under the manifest root, recursively inspect every YAML scalar occurrence at arbitrary nesting depth.

A scalar is a candidate when either:

1. Its value is a 40-character hexadecimal string, case-insensitive.
2. Its value is a 64-character hexadecimal string, case-insensitive.
3. Its value is one of the explicit sentinel values, and the same structural occurrence was previously established as a 40-hex or 64-hex candidate in the corresponding trusted PR base manifest.

The explicit sentinel set is: NOT_VERIFIED, NOT_RECORDED, PENDING, NOT_APPLICABLE

No maximum nesting depth is permitted.
```

```
### 2.2 Candidate categories

| mapping_hex_instances | A YAML mapping value whose scalar value is a 40-hex or 64-hex string |
| list_scalar_hex_instances | A YAML list element whose scalar value is a 40-hex or 64-hex string |
| sentinel_instances | An explicit sentinel at a structural occurrence that contained a 40-hex or 64-hex candidate in the corresponding trusted PR base manifest |
| malformed_registration_instances | An invalid, duplicated, ambiguous, or unmatched explicit `blob_pins` registration record |

The first three categories are discovered from source YAML. The fourth category represents invalid optional registration metadata.

A sentinel is identified using: (manifest_path, structural_field_path)

The corresponding PR base manifest is used to establish whether that exact structural occurrence previously held a hex candidate.

A sentinel at a previously unknown structural occurrence does not become a candidate merely because its text matches a sentinel value.
```

```
### 2.3 Scalar matching

^[0-9a-fA-F]{40}$
^[0-9a-fA-F]{64}$

1. Matching is case-insensitive.
2. The original scalar value must be preserved.
3. Matching must not depend on YAML mapping key names.
4. Matching must not depend on nesting depth.
5. Both mapping values and list scalar elements must be discovered.
6. Nested mappings and lists must be traversed recursively.
7. A scalar occurrence must never be deduplicated by its value.
8. YAML parsing must preserve scalar textual values sufficiently to distinguish the declared hexadecimal representation from its normalized comparison representation.
```

```
### 2.4 Explicitly prohibited discovery heuristics

The checker must not:
- Enumerate candidates through a field-name registry.
- Filter candidates because their field name contains `commit`.
- Exclude `stdout_sha256`.
- Exclude fields because their names do not contain `blob`, `sha`, or `digest`.
- Skip list scalar values.
- Skip nested occurrences.
- Apply an arbitrary nesting-depth limit.
- Deduplicate identical digest values.
- Deduplicate using Python object memory addresses.
- Infer that a value is non-blob merely from its field name or naming convention.

Every qualifying scalar occurrence is independently discovered.
```

```
### 2.5 Occurrence identity

(manifest_path, structural_field_path)

- Include every mapping key in the path.
- Include every list index.
- Identify exactly one YAML scalar occurrence.
- Remain stable across repeated values.
- Be suitable for occurrence-level multiset comparison.

例：manifest=14-ai-development/work-items/AID-2026-900/manifest.yaml  field=related_evidence[2].en_mirror_blob
```

## 集成契约（我作为 Owner 定的接口，逐字节实现）

新文件 `scripts/ci/manifest_blob_pin_discovery.py`，只依赖标准库：

```python
@dataclass(frozen=True)
class Candidate:
    manifest: str        # repo 相对路径，POSIX 分隔
    field: str           # 结构路径，如 "related_evidence[2].en_mirror_blob"，顶层键不带前导点
    value: str           # 原始标量文本（保留大小写与前后空格之外的原样）
    kind: str            # "hex40" | "hex64" | "sentinel"
    category: str        # "mapping_hex" | "list_scalar_hex" | "sentinel"

def structural_path(parts: tuple[str | int, ...]) -> str            # ("a", 0, "b") -> "a[0].b"
def iter_scalars(node, parts=()) -> Iterator[tuple[tuple[str | int, ...], str]]
def discover_candidates(
    document: object,
    manifest_path: str,
    base_document: object | None = None,
) -> list[Candidate]
def count_categories(candidates: list[Candidate]) -> dict[str, int]
    # 返回 {"mapping_hex": n1, "list_scalar_hex": n2, "sentinel": n3}，始终含三个键
```

行为要求：

1. `iter_scalars` 只产出**标量叶子**，路径含全部 mapping key 与 list index；空 mapping / 空 list 不产出。
2. 40-hex / 64-hex 用 `re.fullmatch(r"[0-9a-f]{40}", v, re.I)` 与 `r"[0-9a-f]{64}"` 完整匹配；`value` 保留原始文本。
3. `sentinel` 只在 `base_document` 的**同一 structural path** 上是 40/64-hex 时才产出；`base_document is None` 时零 sentinel。base 用 `iter_scalars(base_document)` 建 dict 精确匹配路径。
4. 同一个标量值出现多次必须产出多个 Candidate（绝不按值去重）。
5. YAML `bool` / `int` 等非字符串标量：先看原始文本形态。`iter_scalars` 对 `bool` 返回 `"True"/"False"` 这类 Python 字面量没有意义——**要求**调用方传入保留原始文本的解析结果（`yaml.compose()` 的 `ScalarNode.value`）。因此本模块另外提供：
   `def iter_document_scalars(text: str) -> Iterator[tuple[tuple[str | int, ...], str, str]]`
   返回 `(path_parts, node.value, node.tag)`，用 `yaml.compose(text)` 遍历 `MappingNode`/`SequenceNode`/`ScalarNode`，**不**先 safe_load。`discover_candidates` 增加可选参数 `raw_text: str | None`，给了就用 compose 路径（保留原始文本），否则用 `iter_scalars(document)`。
6. 结构性 key 里的 `/`、`~`、`[`、`]` 不转义（阶段一只要求可读稳定，不做 JSON pointer 编码）；list index 用 `[i]`。
7. 不读文件、不跑 git、不打印、不 sys.exit；纯函数。

## 交付格式

分多块给完整文件内容，每块 ≤ 3500 字符：

```text
<<<FILE scripts/ci/manifest_blob_pin_discovery.py>>>
<该块内容>
<<<END FILE>>>
```

第二块继续用同一路径。写完模块后再给测试文件 `scripts/ci/test_manifest_blob_pin_discovery.py`（unittest，覆盖：40/64-hex 大小写、mapping 与 list、深层嵌套、重复值多候选、sentinel 命中/未命中 base、`yaml.compose` 保留原始文本、空容器、结构路径形态）。

我收到第一块后会回 `continue`，你继续下一块，直到两个文件写完。不要解释、不要总结、不要输出与 FILE 块无关的内容。

<!-- prompt: p2_integration.md -->
两件事。

## 1. 导入风格修正（必须）

`scripts/ci/test_manifest_blob_pin_discovery.py` 现在是：

```python
from scripts.ci.manifest_blob_pin_discovery import (
```

仓库约定与 CI 实际执行方式是 `python3 scripts/ci/test_check_manifest_blob_pins.py`（脚本目录入 `sys.path`），所以必须改成扁平导入：

```python
from manifest_blob_pin_discovery import (
```

改完在仓库根用 `python3 scripts/ci/test_manifest_blob_pin_discovery.py` 必须能跑通。只给这一个文件的 EDIT 块。

## 2. 集成设计（先设计，不写实现）

阶段二不允许改变阶段一现有默认行为（默认模式下 `conservation_occurrences=NOT_APPLICABLE_PHASE_ONE`、双台账、退出码都不变）。因此形状发现必须以**显式开关**接入。

请给出设计文档，回答这些点，每条都要落到具体函数/行号位置（基于我给的现状）：

1. 开关名称与取值范围（建议 `--discovery=shape|off`，但要你定并给理由）。
2. 开关打开后，`verify()` 里在哪一步、用哪个 commit 作为 candidate 树、哪个 commit 作为 base 树（提示：现有 `--diff-base` 已解析出 base commit，但 `verify()` 目前不接收它）。
3. 第二守恒等式怎么算：`candidate_instances` 从哪里来（阶段一来自 `pins_checked`），四类别计数怎么并入、`malformed_registration_instances` 从哪里来（依赖 `manifest_blob_pin_registration.validate_registrations`）。
4. `conservation_occurrences=` 的新输出行格式（要能被 `filter_manifest_blob_pin_diagnostics.py` 的 `is_summary()` 识别为已知摘要；给出需要新增的正则）。
5. 形状候选进入现有验证流水线的方式：是复用 `Pin`/`extract_manifest_pins` 的 add() 通道，还是新写一条 `verify_shape_candidates()`；给出理由与对 `pins`/`pins_checked`/`ok` 计数的影响。
6. 阶段二里程碑切分：哪几个 PR、每个 PR 的验收命令与期望输出。

现状关键事实（已核实）：

- `verify()` 签名：`verify(root, commit, *, verbose, allow_missing_ledger, allow_missing_reference_mode, allow_legacy_prompt_pairs, findings=None, mismatch_identities=None, diff_base=...)`（`diff_base` 具体是否已存在请按实际代码确认后再回答，不要臆测）。
- 摘要打印在 `verify()` 末尾：`sixclass:` / `conservation_classifications=` / `conservation_occurrences=NOT_APPLICABLE_PHASE_ONE` / `integrity:` / `ledger_violations=`。
- `Tally.candidate_instances` = 六类之和；`integrity.silent = pins_checked - len(classified)`。
- 过滤器 `is_summary()` 已识别前缀：`sixclass: `、`conservation_classifications=`、`conservation_occurrences=`、`integrity: `、`ledger_violations=`、`ledger_records=`，但 `OCCURRENCE_SUMMARY_RE` 只匹配字面 `NOT_APPLICABLE_PHASE_ONE`。

输出：一份设计文档（Markdown），不要代码。不要解释你为什么这么做，直接给结论。

<!-- prompt: p2_slice1.md -->
# 切片 1：把 shape discovery 接进 checker（默认关闭）

按你给的设计文档实现第一片。**默认 `off` 时输出与退出码必须与现在逐字节一致。**

## 现状原文（逐字节，SEARCH 用）

### `verify()` 摘要块

```python
        if ledger_records is not None:
            print(f"ledger_records={ledger_records}")
        print("sixclass: " + " ".join(tally.summary_fields()))
        print(
            f"conservation_classifications={tally.candidate_instances}="
            f"{tally.verified}+{tally.mismatch}+{tally.path_missing}+"
            f"{tally.unresolved}+{tally.non_blob}+{tally.unclassified} "
            f"pins_total={pins_total} pins_checked={pins_checked} "
            f"candidate_instances_equals_pins_checked="
            f"{tally.candidate_instances == pins_checked}"
        )
        print("conservation_occurrences=NOT_APPLICABLE_PHASE_ONE")
```

### `verify()` 签名

```python
def verify(
    root: Path,
    commit: str,
    verbose: bool = True,
    allow_missing_ledger: bool = False,
    allow_missing_reference_mode: bool = False,
    allow_legacy_prompt_pairs: bool = False,
    findings: list[Finding] | None = None,
) -> int:
```

### `main()` 里 `--allow-legacy-prompt-pairs` 之后到 `args = parser.parse_args(argv)` 与调用处

```python
    parser.add_argument(
        "--allow-legacy-prompt-pairs",
        action="store_true",
        help="Allow historical prompt-pair inconsistencies when measuring a "
             "base tree; never use for candidate verification. This option is "
             "forbidden with --diff-base because a differential scan already "
             "measures its base side in legacy mode and its candidate side "
             "strictly.",
    )
    args = parser.parse_args(argv)
```

```python
        if args.diff_base:
            return diff_failure_sets(args.root, args.diff_base, commit)
        return verify(
            args.root,
            commit,
            allow_missing_ledger=args.allow_missing_ledger,
            allow_missing_reference_mode=args.allow_missing_reference_mode,
            allow_legacy_prompt_pairs=args.allow_legacy_prompt_pairs,
        )
```

## 要求

1. 新增 CLI：

```python
    parser.add_argument(
        "--discovery",
        choices=("off", "shape"),
        default="off",
    )
    parser.add_argument(
        "--shape-base",
        help="Trusted PR base commit used for sentinel comparison in --discovery=shape.",
    )
```

并在 `args = parser.parse_args(argv)` 之后加校验：`args.discovery == "shape"` 且缺 `--shape-base` → `parser.error(...)`；`--discovery=off` 且给了 `--shape-base` → 也 `parser.error(...)`（避免无效参数静默生效）。

2. `verify()` 增加关键字参数：

```python
    discovery: str = "off",
    shape_base: str | None = None,
```

3. `main()` 的 `verify(...)` 调用传入 `discovery=args.discovery, shape_base=args.shape_base`。`--diff-base` 分支保持不变。

4. `verify()` 里在摘要打印**之前**计算（仅 `discovery == "shape"` 时）：

```python
    shape_counts = None
    if discovery == "shape":
        shape_counts = measure_shape_discovery(
            git, resolved, shape_base, manifests
        )
```

新函数 `measure_shape_discovery(git, commit, base_commit, manifests)` 放在 `verify()` 之前，返回 dict：
`{"candidate_instances": int, "discovered_occurrences": int, "mapping_hex_instances": int, "list_scalar_hex_instances": int, "sentinel_instances": int, "malformed_registration_instances": int}`。

实现要点：

- 对每个 manifest 路径用 `git.object_bytes(commit, path)` 取候选文本；base 侧用 `git.object_bytes(base_commit, path)`，抛 `Violation`/`Incomplete` 时 base 文本记 `None`。
- 用 `manifest_blob_pin_discovery.iter_document_scalars(text)` 与 `discover_candidates(..., raw_text=...)` 产出候选；base 侧同样解析后传入 base 文本，用于 sentinel 判定。
- 注册校验：`manifest_blob_pin_registration.validate_registrations(document, path, candidates)`，按长度累加 `malformed_registration_instances`。`document` 用 `yaml.safe_load` 结果（注册校验只需要结构）。
- `discovered_occurrences = mapping + list_scalar + sentinel`；`candidate_instances = 阶段一 pins_checked + discovered_occurrences`（与该设计一致）。

5. 摘要打印：`discovery == "shape"` 时替换那一行为

```python
        print(
            "conservation_occurrences="
            f"candidate_instances={shape_counts['candidate_instances']} "
            f"discovered_occurrences={shape_counts['discovered_occurrences']} "
            f"mapping_hex_instances={shape_counts['mapping_hex_instances']} "
            f"list_scalar_hex_instances={shape_counts['list_scalar_hex_instances']} "
            f"sentinel_instances={shape_counts['sentinel_instances']} "
            f"malformed_registration_instances={shape_counts['malformed_registration_instances']}"
        )
```

`off` 时仍打印字面 `conservation_occurrences=NOT_APPLICABLE_PHASE_ONE`。

6. 导入：`check_manifest_blob_pins.py` 顶部已 `import yaml`；新增 `from manifest_blob_pin_discovery import discover_candidates, iter_document_scalars` 与 `from manifest_blob_pin_registration import validate_registrations`。若该文件现有导入是 `from scripts.ci...` 形式，按现有风格统一。

7. `scripts/ci/filter_manifest_blob_pin_diagnostics.py` 的 `OCCURRENCE_SUMMARY_RE` 扩成同时接受两种形态：

```python
OCCURRENCE_SUMMARY_RE = re.compile(
    r"^conservation_occurrences="
    r"(?:NOT_APPLICABLE_PHASE_ONE|"
    r"candidate_instances=\d+ "
    r"discovered_occurrences=\d+ "
    r"mapping_hex_instances=\d+ "
    r"list_scalar_hex_instances=\d+ "
    r"sentinel_instances=\d+ "
    r"malformed_registration_instances=\d+)$"
)
```

8. 不要改动 `--diff-base` 路径、`scan_failure_set`、任何既有计数语义。

先只给 `check_manifest_blob_pins.py` 的 EDIT 块（可能多个）。SEARCH 逐字节取自上面原文；新增函数的 REPLACE 直接给完整函数体。不要解释。

<!-- prompt: p2_slice1b.md -->
你的 6 个 EDIT 里「插入 `measure_shape_discovery()` 定义」那一块没有落成函数定义，现在文件里只有调用：

```text
2569:        shape_counts = measure_shape_discovery(
```

`grep "def measure_shape_discovery"` 零命中 → 一跑 `--discovery=shape` 就 NameError。

请补一个 EDIT：

- SEARCH 用这两行（逐字节，出现在 `verify()` 定义之前）：

```python
def verify(
    root: Path,
```

- REPLACE = 完整函数定义 + 原样保留上面两行，即：

```python
def measure_shape_discovery(
    git: Git,
    commit: str,
    base_commit: str,
    manifests: list[str],
) -> dict[str, int]:
    ...（你按切片 1 的要求写完整实现）...


def verify(
    root: Path,
```

函数要求（与切片 1 一致，重述以免遗漏）：

- 用 `git.object_bytes(commit, path)` 取候选 manifest 文本；`git.object_bytes(base_commit, path)` 取 base 文本，抛 `Violation`/`Incomplete` 时该 manifest 的 base 文本记 `None`。
- 用 `iter_document_scalars(text)` 得到 `(parts, value, tag)`；用 `discover_candidates(..., raw_text=text, base_raw_text=base_text)`（若你的发现模块签名不是这样，就按发现模块实际签名写，并保持语义：base 文本用于 sentinel 判定）产出候选。
- 注册校验用 `yaml.safe_load(text)` 的结果调 `validate_registrations(document, path, candidates)`，累加 `len(issues)`。
- 返回 dict，键必须齐全：`candidate_instances`（这里先放 0，由调用方覆盖）、`discovered_occurrences`（= mapping+list_scalar+sentinel）、`mapping_hex_instances`、`list_scalar_hex_instances`、`sentinel_instances`、`malformed_registration_instances`。
- 任一 manifest 文本无法解码/解析 → 抛 `Incomplete`（阶段二不允许静默跳过）。
- 不打印、不改全局状态。

只输出这一个 EDIT 块，SEARCH 逐字节。不要解释。

<!-- prompt: p2_slice2.md -->
# 切片 2：过滤器正则 + checker 新参数测试

## 1. `scripts/ci/filter_manifest_blob_pin_diagnostics.py`

当前原文（逐字节）：

```python
OCCURRENCE_SUMMARY_RE = re.compile(
    r"^conservation_occurrences=NOT_APPLICABLE_PHASE_ONE$"
)
```

改成同时接受阶段二形态：

```python
OCCURRENCE_SUMMARY_RE = re.compile(
    r"^conservation_occurrences="
    r"(?:NOT_APPLICABLE_PHASE_ONE|"
    r"candidate_instances=\d+ "
    r"discovered_occurrences=\d+ "
    r"mapping_hex_instances=\d+ "
    r"list_scalar_hex_instances=\d+ "
    r"sentinel_instances=\d+ "
    r"malformed_registration_instances=\d+)$"
)
```

## 2. `scripts/ci/test_check_manifest_blob_pins.py` 新增测试

文件里已有：

```python
    def run_gate(self, commit="HEAD", *extra_args):
        p = subprocess.run(
            [
                sys.executable,
                str(GATE),
                "--root",
                str(self.root),
                "--commit",
                commit,
                *extra_args,
            ],
            text=True,
            capture_output=True,
        )
        return p.returncode, p.stdout, p.stderr
```

以及 `commit_tree(self.root, {...})`、`self.blob_sha(data)`、`self.manifest(path, digest)` 这些夹具。文件末尾是：

```python
if __name__ == "__main__":
    unittest.main(verbosity=2)
```

请在 `if __name__` 之前追加一个新测试类 `ShapeDiscoveryTests(unittest.TestCase)`，复用同文件的夹具（若夹具在别的类里，用同一个 mixin/基类或复制最小夹具；以文件实际结构为准，不要臆测）：

覆盖四点：

1. **默认仍是阶段一**：跑一次默认 gate（不带 `--discovery`），断言 stdout 含字面 `conservation_occurrences=NOT_APPLICABLE_PHASE_ONE`，且不含 `discovered_occurrences=`。
2. **缺 `--shape-base` 报错**：`run_gate("HEAD", "--discovery=shape")` → returncode 2，stderr 含 `--discovery=shape requires --shape-base`。
3. **`--shape-base` 不能单独使用**：`run_gate("HEAD", "--shape-base=HEAD")` → returncode 2，stderr 含 `--shape-base requires --discovery=shape`。
4. **shape 模式输出自洽**：构造一个有两个 manifest 的夹具（base commit 里同一路径是 40-hex，candidate commit 里同一路径是 `NOT_VERIFIED` 哨兵，另加一个 64-hex 与一个 list 内 40-hex），用 `run_gate("HEAD", "--discovery=shape", f"--shape-base={base_commit}")`，然后用正则解析该行六个数字，断言：
   - `discovered_occurrences == mapping_hex_instances + list_scalar_hex_instances + sentinel_instances`
   - `sentinel_instances >= 1`（哨兵被识别）
   - `malformed_registration_instances == 0`（夹具没有 blob_pins）
   - `candidate_instances >= discovered_occurrences`

注意：第 4 点的夹具需要先 `commit_tree` 出 base commit 再改文件 `commit_tree` 出 candidate，`--commit` 用 `"HEAD"`，`--shape-base` 用 base commit 的 sha（`commit_tree` 的返回值）。

只输出两个文件的 EDIT 块（过滤器一处 + 测试一处），SEARCH 逐字节且唯一。不要解释。
