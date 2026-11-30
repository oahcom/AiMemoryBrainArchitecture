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
    canonical_scope: "Executed prompt snapshot for the phase-two shape verification slice"
    canonical_scope_id: "ai-development/aid-2026-268-phase-two-shape-verification-prompt"
    canonical_scope_keywords:
      - "manifest"
      - "blob-pin"
      - "shape-verification"
      - "occurrence-ledger"
      - "phase-two"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

<!-- prompt: p2_slice3.md -->

# 阶段二切片 3：验证形状发现的候选（只设计 + 代码，默认仍关闭）

现在 `--discovery=shape` 只统计不验证。真实仓库实测：

```text
conservation_occurrences=candidate_instances=1934 discovered_occurrences=1275 mapping_hex_instances=1181 list_scalar_hex_instances=94 sentinel_instances=0 malformed_registration_instances=0
```

即 1275 个候选一个都没被验证。切片 3 要把它们送进六分类。

## 必须遵守

1. 默认 `off` 时输出、退出码、既有台账**完全不变**。
2. shape 候选的验证结果**只**进入 `sixclass` 六分类统计与新增的 occurrence 台账，不得改变 `pins`/`pins_checked`/`ok` 的既有含义（它们仍是阶段一的 659 个固定字段 pin）。
3. 候选校验规则按契约：
   - 40-hex：先 `git.object_type()`；`commit`/`tree`/`tag` → `NON_BLOB`（带 `object_type=`）；blob 或无法解析 → 继续按 locator 判定（阶段一同一套：路径存在但内容不符 → `MISMATCH`；路径不存在 → `PATH_MISSING`）。
   - 64-hex：用结构路径反查同容器里的 locator（阶段一 `bind_blob_sha256_path()` 同款语义）→ 无 locator → `UNRESOLVED(LOCATOR_MISSING)`；有 locator → 读文件算 SHA-256，比对 `MISMATCH`/`PATH_MISSING`/`VERIFIED`。
   - sentinel：不验证内容，按 `UNCLASSIFIED`？——**不要**。sentinel 是契约里的独立类别，本切片把它记为 `NON_BLOB`（无对象可查）并带 `object_type=<not-queried>`；如果你判定应给独立 classification，必须同时给出对六分类守恒等式的调整方案与理由，否则按 `NON_BLOB`。
4. 新发现的问题行必须是 `MISMATCH`/`PATH_MISSING`/`INCOMPLETE UNRESOLVED(...)` 前缀，能被现有过滤器识别；`field=` 必须用结构路径（如 `related_evidence[2].en_mirror_blob`）。
5. 新增独立台账基线文件 `scripts/ci/baselines/manifest-blob-pins-shape.txt`（先只有注释，0 条目），并在 `gate_ratchet.BASELINES` 注册 `manifest-blob-pins-shape`。
6. `require --shape-base` 语义不变；`--diff-base` 与 `--discovery=shape` 同时出现要 `parser.error`（差分扫描与形状扫描语义不同，不得静默组合）。

## 交付

先给**设计**（1 页，含：函数签名、在 `verify()` 的插入点、六分类与 pins 计数如何并存、`integrity.silent` 如何处理 shape 候选、失败集 key 如何含结构路径、台账 id 与 workflow 步骤命令），不要代码。

我审阅后再要代码。


<!-- prompt: p2_slice3a.md -->

# 切片 3 实施（Owner 裁定后）

设计整体通过，只改一处：**sentinel 不能记成 `NON_BLOB`**。契约 §0 逐字：“`NON_BLOB` 仅适用于已确认存在且对象类型为 `commit`、`tree` 或 `tag` 的对象”；§3.3 又把 `UNCLASSIFIED` 限定给畸形登记。所以：

- sentinel 候选**不产出 Finding**，不进入 shape 六分类；
- 它们单独计入 `sentinel_instances`（已有）；
- shape 守恒改为两条并列可审计等式：

```text
discovered_occurrences = shape_classified_occurrences + sentinel_instances
shape_classified_occurrences = VERIFIED + MISMATCH + PATH_MISSING + UNRESOLVED + NON_BLOB + UNCLASSIFIED
```

- 输出行扩展为：

```text
conservation_occurrences=candidate_instances=<n> discovered_occurrences=<n> classified_occurrences=<n> mapping_hex_instances=<n> list_scalar_hex_instances=<n> sentinel_instances=<n> malformed_registration_instances=<n> shape_classified=verified=<n>+mismatch=<n>+path_missing=<n>+unresolved=<n>+non_blob=<n>+unclassified=<n>
```

（过滤器正则同步扩这一形态；`off` 模式仍是字面 `NOT_APPLICABLE_PHASE_ONE`。）

其余按你的设计执行：`ShapeDiscoveryResult` / `ShapeVerificationResult` / `collect_shape_candidates()` / `verify_shape_candidate()` / `verify_shape_candidates()`；`integrity.silent` 用阶段一分类数；shape occurrence identity `(manifest, structural_field_path)`；失败行走 `MISMATCH`/`PATH_MISSING`/`INCOMPLETE UNRESOLVED(...)`；`--diff-base` + `--discovery=shape` → `parser.error`。

## 本批交付（先代码，后测试）

按这个顺序给，每批一个 `<<<EDIT n: path>>>` 块序列：

1. `scripts/ci/check_manifest_blob_pins.py`：`ShapeOccurrenceLedger`、`ShapeDiscoveryResult`、`ShapeVerificationResult`、三个函数、`verify()` 插入点、摘要行扩展、`--diff-base` 组合校验。
2. `scripts/ci/filter_manifest_blob_pin_diagnostics.py`：`OCCURRENCE_SUMMARY_RE` 接受新形态（含 `classified_occurrences` 与 `shape_classified=`）。
3. `scripts/ci/baselines/manifest-blob-pins-shape.txt`：新文件，只有注释（说明这是阶段二 shape 台账，初始 0 条目）。
4. `scripts/ci/gate_ratchet.py`：`BASELINES` 注册 `manifest-blob-pins-shape`（按该 dict 现有写法逐字补一条）。

先只给第 1 项，分多次回复（每块 SEARCH 逐字节取自真实文件；新增函数整段给出）。我回 `continue` 你再给下一项。

如果你认为第 3 项文件名/第 4 项注册键需要不同命名，直接按你的命名给，但必须在块前一行写清楚最终文件名。


<!-- prompt: p2_slice3a2.md -->

# 你要的仓库状态：分支 `aid/1350-phase-two-discovery`，HEAD `4a01a690d`

切片 1/2 已经落盘（`manifest_blob_pin_discovery.py`、`manifest_blob_pin_registration.py` 存在；checker 已有 `--discovery`/`--shape-base` 与 `measure_shape_discovery()`）。下面是**当前真实文件内容**的三段，SEARCH 请逐字节取自它们。

## A. 导入区（`check_manifest_blob_pins.py` 顶部）

```python
from manifest_blob_pin_findings import (
    Finding as ClassifiedFinding,
    Integrity,
    Tally,
    check_occurrence_identity,
)
from manifest_blob_pin_discovery import (
    discover_candidates,
    iter_document_scalars,
)
from manifest_blob_pin_registration import validate_registrations


```

## B. `verify()` 签名（当前）

```python
def verify(
    root: Path,
    commit: str,
    verbose: bool = True,
    allow_missing_ledger: bool = False,
    allow_missing_reference_mode: bool = False,
    allow_legacy_prompt_pairs: bool = False,
    findings: list[Finding] | None = None,
    *,
    discovery: str = "off",
    shape_base: str | None = None,
) -> int:
    import json

    git = Git(root)
    findings = findings if findings is not None else []
```

## C. `verify()` 内 shape 计数块（当前，紧跟 `pins_checked` 计算之后）

```python
    shape_counts = None
    if discovery == "shape":
        if not shape_base:
            raise Incomplete(
                "--discovery=shape requires a trusted --shape-base commit"
            )
        shape_counts = measure_shape_discovery(
            git, resolved, shape_base, manifests
        )
        shape_counts["candidate_instances"] = (
            pins_checked + shape_counts["discovered_occurrences"]
        )

    duplicate_messages = check_occurrence_identity(classified)
    integrity.duplicate_classifications = len(duplicate_messages)

    if verbose:
        print(
            f"main={resolved} manifests={len(manifests)} pins={pins} "
            f"ok={ok} mismatch={misma```

## D. 摘要打印块（当前）

```python
        if discovery == "shape":
            print(
                "conservation_occurrences="
                f"candidate_instances={shape_counts['candidate_instances']} "
                f"discovered_occurrences={shape_counts['discovered_occurrences']} "
                f"mapping_hex_instances={shape_counts['mapping_hex_instances']} "
                f"list_scalar_hex_instances={shape_counts['list_scalar_hex_instances']} "
                f"sentinel_instances={shape_counts['sentinel_instances']} "
                f"malformed_registration_instances={shape_counts['malformed_registration_instances']}"
            )
        else:
            print("conservation_occurrences=NOT_APPLICABLE_PHASE_ONE")
        print("integrity: " + " ".join(integrity.summary_fields()))
        print(f"ledger_violations={ledger_violations_count}")
        for finding in classified:
            if finding.clas```

## 需要你做的（切片 3 第 1 项）

1. **在 `def verify(` 之前**插入（整段新代码）：
   - `ShapeOccurrenceLedger`（identity `(manifest, structural_field_path)`，含 `add()`、`duplicate_occurrence_ids` 计数、`summary_fields()`）
   - `ShapeDiscoveryResult` / `ShapeVerificationResult` 两个 dataclass
   - `collect_shape_candidates(git, commit, base_commit, manifests)`（把现有 `measure_shape_discovery()` 的发现与注册校验逻辑抽出来复用，返回 counts + candidates + documents）
   - `verify_shape_candidate(git, commit, document, candidate)`（40-hex：`git.object_type()` → commit/tree/tag 为 `NON_BLOB`（带 `object_type=`）；否则按 locator 语义比对 blob，`VERIFIED`/`MISMATCH`/`PATH_MISSING`。64-hex：用 `bind_blob_sha256_path(document_container, field_tail)` 反查 locator，无 locator → `UNRESOLVED`+`LOCATOR_MISSING`，有 locator → 读文件算 SHA-256。sentinel：返回 `None`，不产 Finding）
   - `verify_shape_candidates(git, commit, discovery)`（遍历候选，收集 `ClassifiedFinding`，把 sentinel 计入 sentinel_instances 但不产 finding）
2. `measure_shape_discovery()` 改为调用 `collect_shape_candidates()` 并返回 `counts`（保持现有调用点不变，签名不变）。
3. `verify()` 里在 C 块之后补：调用 `verify_shape_candidates()`，把 shape findings 追加进 `classified` **但**：
   - 先保存 `phase1_classified_count = len(classified)`；
   - `integrity.silent` 继续用 `pins_checked - phase1_classified_count`（现在用的是 `len(classified)`，必须改）；
   - shape findings 单独喂给新的 `ShapeOccurrenceLedger`，不混入阶段一 `Integrity`。
4. D 块里把 `conservation_occurrences=` 的 shape 分支扩展成（按 Owner 裁定）：

```text
conservation_occurrences=candidate_instances=<n> discovered_occurrences=<n> classified_occurrences=<n> mapping_hex_instances=<n> list_scalar_hex_instances=<n> sentinel_instances=<n> malformed_registration_instances=<n> shape_classified=verified=<n>+mismatch=<n>+path_missing=<n>+unresolved=<n>+non_blob=<n>+unclassified=<n>
```

其中 `classified_occurrences = discovered_occurrences - sentinel_instances`，`shape_classified=` 是 shape findings 的六分类分解。
5. `main()`：`--diff-base` 与 `--discovery=shape` 同时出现 → `parser.error("--diff-base cannot be combined with --discovery=shape")`（放在现有两条 `--diff-base` 校验旁边）。

只给 `check_manifest_blob_pins.py` 的 EDIT 块（可能多条，SEARCH 逐字节且唯一）。不要给其它文件。不要解释。


<!-- prompt: p2_slice3a3.md -->

# 基准：分支 `aid/1350-phase-two-discovery`，完整 HEAD `4a01a690d14936daebaa238c96592d45fd7a3f48`

你的 GitHub 只读得到默认分支，所以我直接把该 HEAD 上 `scripts/ci/check_manifest_blob_pins.py` 的**真实内容**分四段贴给你。SEARCH 必须逐字节取自这些段落；段落完整，未省略任何行。

同一 HEAD 上已存在：

- `scripts/ci/manifest_blob_pin_discovery.py`：`Candidate(category, manifest, structural_path, declared, value)`、`structural_path(...)`、`iter_scalars(...)`、`iter_document_scalars(text)`、`discover_candidates(document, manifest_path, *, base_document=None, raw_text=None)`、`count_categories(candidates)`
- `scripts/ci/manifest_blob_pin_registration.py`：`validate_registrations(document, manifest_path, candidates)` -> list[RegistrationIssue]
- 本文件内已有：`bind_blob_sha256_path(container, field) -> (path|None, reason|None)`、`git_blob_sha(data)`、`Git.object_type()`、`Git.object_bytes(commit, path)`、`ClassifiedFinding`、`Finding`、`Integrity`

## 段 1：文件头与导入（1-45 行）

```python
#!/usr/bin/env python3
"""Verify manifest blob pins against committed Git objects and their append-only ledger.

Exit status:
  0 PASS
  1 VIOLATION (a pin mismatch, a declared path is missing, an unbound
    blob_sha256 declaration, or an unledgered pin transition)
  2 INCOMPLETE (required Git data, commit history, or ledger evidence is unavailable)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

from failure_set_diff import (
    Failure,
    FailureSetError,
    compare_failure_sets,
    make_failure_key,
)

from manifest_blob_pin_findings import (
    Finding as ClassifiedFinding,
    Integrity,
    Tally,
    check_occurrence_identity,
)
from manifest_blob_pin_discovery import (
    discover_candidates,
    iter_document_scalars,
)
from manifest_blob_pin_registration import validate_registrations


MANIFEST_ROOT = "14-ai-development/work-items"```

## 段 2：`measure_shape_discovery()`（2040-2124 行，全文）

```python
def measure_shape_discovery(
    git: Git,
    commit: str,
    base_commit: str,
    manifests: list[str],
) -> dict[str, int]:
    counts = {
        "candidate_instances": 0,
        "discovered_occurrences": 0,
        "mapping_hex_instances": 0,
        "list_scalar_hex_instances": 0,
        "sentinel_instances": 0,
        "malformed_registration_instances": 0,
    }

    for manifest_path in manifests:
        try:
            candidate_bytes = git.object_bytes(commit, manifest_path)
        except (Violation, Incomplete):
            raise

        try:
            text = candidate_bytes.decode("utf-8")
            # Force complete scalar traversal so malformed YAML cannot be
            # silently ignored by discovery.
            list(iter_document_scalars(text))
            document = yaml.safe_load(text)
        except (UnicodeDecodeError, yaml.YAMLError) as exc:
            raise Incomplete(
                f"cannot decode or parse candidate manifest "
                f"{manifest_path}: {exc}"
            ) from exc

        base_text = None
        try:
            base_bytes = git.object_bytes(base_commit, manifest_path)
        except (Violation, Incomplete):
            base_bytes = None

        if base_bytes is not None:
            try:
                base_text = base_bytes.decode("utf-8")
                list(iter_document_scalars(base_text))
                yaml.safe_load(base_text)
            except (UnicodeDecodeError, yaml.YAMLError):
                base_text = None

        # The discovery module's current interface accepts base_document,
        # rather than base_raw_text. Parse the base text and pass that
        # document so sentinel matching uses the same structural paths.
        base_document = None
        if base_text is not None:
            try:
                base_document = yaml.safe_load(base_text)
            except yaml.YAMLError:
                base_document = None

        candidates = discover_candidates(
            document,
            manifest_path,
            base_document=base_document,
            raw_text=text,
        )

        for candidate in candidates:
            if candidate.category == "mapping_hex":
                counts["mapping_hex_instances"] += 1
            elif candidate.category == "list_scalar_hex":
                counts["list_scalar_hex_instances"] += 1
            elif candidate.category == "sentinel":
                counts["sentinel_instances"] += 1

        issues = validate_registrations(
            document,
            manifest_path,
            candidates,
        )
        counts["malformed_registration_instances"] += len(issues)

    counts["discovered_occurrences"] = (
        counts["mapping_hex_instances"]
        + counts["list_scalar_hex_instances"]
        + counts["sentinel_instances"]
    )
    return counts

```

## 段 3：`verify()`（2127-2728 行，全文）

```python
def verify(
    root: Path,
    commit: str,
    verbose: bool = True,
    allow_missing_ledger: bool = False,
    allow_missing_reference_mode: bool = False,
    allow_legacy_prompt_pairs: bool = False,
    findings: list[Finding] | None = None,
    *,
    discovery: str = "off",
    shape_base: str | None = None,
) -> int:
    import json

    git = Git(root)
    findings = findings if findings is not None else []
    classified: list[ClassifiedFinding] = []
    integrity = Integrity()
    tally = Tally()

    resolved = git.resolve_commit(commit, "candidate commit")

    manifests, pin_collection = read_all_pins(
        git,
        resolved,
        allow_missing_reference_mode=allow_missing_reference_mode,
        allow_legacy_prompt_pairs=allow_legacy_prompt_pairs,
    )
    pins_list = pin_collection
    reference_mode_issues = pin_collection.policy_findings

    ok = mismatch = missing = incomplete = 0
    excluded = 0
    invalid = 0
    unbound = 0

    problems: list[str] = []
    mismatch_identities: set[tuple[str, str, str, str, str]] = set()

    pins = len(pins_list)
    pins_checked = 0

    def quoted(value: str) -> str:
        return json.dumps(value, ensure_ascii=False)

    (
        historical_ok,
        historical_mismatch,
        historical_incomplete,
        historical_problems,
    ) = verify_reference_modes(
        git,
        resolved,
        pin_collection,
        reference_mode_issues,
        mismatch_identities,
        findings,
        classified=classified,
    )

    ok += historical_ok
    mismatch += historical_mismatch
    incomplete += historical_incomplete
    problems.extend(historical_problems)

    for pin in pins_list:
        if pin.excluded:
            excluded += 1
            continue

        if pin.reference_mode == "invalid":
            invalid += 1
            continue

        if pin.reference_mode == "historical":
            pins_checked += 1
            continue

        pins_checked += 1

        declared = str(pin.declared)
        path = pin.path or ""
        kind = pin.field
        algorithm = pin.algorithm

        is_related_evidence = kind.startswith("related_evidence[")

        if algorithm in {"bytes", "prompt-history-bytes"}:
            if not declared or not re.fullmatch(r"[0-9]+", declared):
                incomplete += 1
                evidence = (
                    f"invalid byte-count declaration {declared!r}"
                )
                problems.append(
                    f"INCOMPLETE {kind} algorithm={algorithm} "
                    f"declared={declared!r}: invalid byte-count declaration"
                )
                add_finding(
                    findings,
                    "INCOMPLETE",
                    pin.manifest,
                    pin.field,
                    path or "<not-declared>",
                    algorithm,
                    evidence,
                )
                continue

        elif algorithm in {"sha256", "prompt-history-sha256"}:
            if not HEX64.fullmatch(declared):
                incomplete += 1
                evidence = (
                    f"invalid SHA-256 declaration {declared!r}"
                )
                problems.append(
                    f"INCOMPLETE {kind} algorithm={algorithm} "
                    f"declared={declared!r}: invalid SHA-256 declaration"
                )
                add_finding(
                    findings,
                    "INCOMPLETE",
                    pin.manifest,
                    pin.field,
                    path or "<not-declared>",
                    algorithm,
                    evidence,
                )
                continue

        elif algorithm == "git":
            if not HEX40.fullmatch(declared):
                incomplete += 1
                evidence = (
                    f"invalid Git blob declaration {declared!r}"
                )
                problems.append(
                    f"INCOMPLETE {kind} algorithm={algorithm} "
                    f"declared={declared!r}: invalid Git object ID"
                )
                add_finding(
                    findings,
                    "INCOMPLETE",
                    pin.manifest,
                    pin.field,
                    path or "<not-declared>",
                    algorithm,
                    evidence,
                )
                continue

        else:
            incomplete += 1
            evidence = (
                f"invalid Git blob declaration {declared!r}"
            )
            problems.append(
                f"INCOMPLETE {kind} algorithm={algorithm!r}: "
                "unsupported algorithm"
            )
            add_finding(
                findings,
                "INCOMPLETE",
                pin.manifest,
                pin.field,
                path or "<not-declared>",
                algorithm,
                evidence,
            )
            continue

        if algorithm == "git":
            try:
                object_type = git.object_type(declared)
            except Incomplete as exc:
                incomplete += 1
                problems.append(
                    f"INCOMPLETE {kind} declared={declared}: {exc}"
                )
                continue

            if object_type in {"commit", "tree", "tag"}:
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="NON_BLOB",
                        reason="NON_BLOB_OBJECT",
                        declared=declared,
                        actual="<not-applicable>",
                        path=path,
                        object_type=object_type,
                        algorithm=algorithm,
                    )
                )
                continue

        if not path:
            if is_related_evidence:
                mismatch += 1
                mismatch_identities.add(pin.value_identity)

                evidence = (
                    "current reference has no declared path"
                )
                problems.append(
                    "CURRENT_REFERENCE_MISMATCH "
                    f"manifest={quoted(pin.manifest)} "
                    f"field={quoted(kind)} "
                    'scope="candidate-tree" '
                    'locator="<not-declared>" '
                    f"declared={quoted(declared)} "
                    'actual="" '
                    f"reason={quoted(evidence)} "
                    'classification="current" '
                    f"basis={quoted(pin.source_commit or resolved)}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="UNRESOLVED",
                        reason="LOCATOR_MISSING",
                        declared=declared,
                        actual="<not-queried>",
                        path="",
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "CURRENT_REFERENCE_MISMATCH",
                    pin.manifest,
                    pin.field,
                    "<not-declared>",
                    algorithm,
                    evidence,
                )
            else:
                missing += 1
                problems.append(
                    f"PATH_MISSING {kind} path=<not-declared> "
                    f"declared={declared}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="PATH_MISSING",
                        reason="PATH_ABSENT",
                        declared=declared,
                        actual="<not-queried>",
                        path="",
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "PATH_MISSING",
                    pin.manifest,
                    pin.field,
                    "<not-declared>",
                    algorithm,
                    f"declared={declared}",
                )
            continue

        try:
            data = git.object_bytes(pin.source_commit, path)

        except Violation as exc:
            if is_related_evidence:
                mismatch += 1
                mismatch_identities.add(pin.value_identity)

                evidence = (
                    "declared path is absent from candidate tree"
                )
                problems.append(
                    "CURRENT_REFERENCE_MISMATCH "
                    f"manifest={quoted(pin.manifest)} "
                    f"field={quoted(kind)} "
                    'scope="candidate-tree" '
                    f"locator={quoted(path)} "
                    f"declared={quoted(declared)} "
                    'actual="" '
                    f"reason={quoted(evidence)} "
                    'classification="current" '
                    f"basis={quoted(pin.source_commit or resolved)}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="PATH_MISSING",
                        reason="PATH_ABSENT",
                        declared=declared,
                        actual="<not-queried>",
                        path=path,
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "CURRENT_REFERENCE_MISMATCH",
                    pin.manifest,
                    pin.field,
                    path,
                    algorithm,
                    evidence,
                )
            else:
                missing += 1
                problems.append(
                    f"{exc}; declared={declared}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="PATH_MISSING",
                        reason="PATH_ABSENT",
                        declared=declared,
                        actual="<not-queried>",
                        path=path,
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "PATH_MISSING",
                    pin.manifest,
                    pin.field,
                    path,
                    algorithm,
                    f"{exc}; declared={declared}",
                )
            continue

        except Incomplete as exc:
            incomplete += 1
            problems.append(
                f"INCOMPLETE {kind} path={path}: {exc}"
            )
            add_finding(
                findings,
                "INCOMPLETE",
                pin.manifest,
                pin.field,
                path,
                algorithm,
                str(exc),
            )
            continue

        if algorithm in {"sha256", "prompt-history-sha256"}:
            actual = hashlib.sha256(data).hexdigest()
        elif algorithm in {"bytes", "prompt-history-bytes"}:
            actual = str(len(data))
        else:
            actual = git_blob_sha(data)

        if actual != declared.lower():
            mismatch += 1
            if algorithm not in HISTORICAL_PROMPT_ALGORITHMS:
                mismatch_identities.add(pin.value_identity)

            if is_related_evidence:
                evidence = (
                    "current reference does not match candidate bytes"
                )
                problems.append(
                    "CURRENT_REFERENCE_MISMATCH "
                    f"manifest={quoted(pin.manifest)} "
                    f"field={quoted(kind)} "
                    'scope="candidate-tree" '
                    f"locator={quoted(path)} "
                    f"declared={quoted(declared)} "
                    f"actual={quoted(actual)} "
                    f"reason={quoted(evidence)} "
                    'classification="current" '
                    f"basis={quoted(pin.source_commit or resolved)}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="MISMATCH",
                        reason="DIGEST_MISMATCH",
                        declared=declared,
                        actual=actual,
                        path=path,
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "CURRENT_REFERENCE_MISMATCH",
                    pin.manifest,
                    pin.field,
                    path,
                    algorithm,
                    (
                        f"declared={declared} actual={actual}; "
                        f"reason={evidence}"
                    ),
                )
            else:
                problems.append(
                    f"MISMATCH {kind} path={path} "
                    f"declared={declared} actual={actual}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="MISMATCH",
                        reason="DIGEST_MISMATCH",
                        declared=declared,
                        actual=actual,
                        path=path,
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "MISMATCH",
                    pin.manifest,
                    pin.field,
                    path,
                    algorithm,
                    f"declared={declared} actual={actual}",
                )
        else:
            ok += 1
            classified.append(
                ClassifiedFinding(
                    manifest=pin.manifest,
                    field=pin.field,
                    classification="VERIFIED",
                    reason="DIGEST_MATCH",
                    declared=declared,
                    actual=actual,
                    path=path,
                    algorithm=algorithm,
                )
            )

    (
        blob_pins,
        blob_ok,
        blob_mismatch,
        blob_missing,
        blob_incomplete,
        blob_unbound,
        blob_problems,
    ) = verify_blob_sha256_declarations(
        git,
        resolved,
        manifests,
        findings=findings,
        classified=classified,
    )

    pins += blob_pins
    ok += blob_ok
    mismatch += blob_mismatch
    missing += blob_missing
    incomplete += blob_incomplete
    unbound += blob_unbound
    problems.extend(blob_problems)

    # Blob declarations have no excluded/invalid reference-mode state.
    # The population identity includes them in pins_checked.
    pins_checked = pins - excluded - invalid

    ledger_records: int | None = None
    ledger_violations_count = 0
    try:
        ledger_violations, ledger_records = verify_ledger(
            git,
            resolved,
            manifests,
            pins_list,
            mismatch_identities,
            allow_missing_ledger=allow_missing_ledger,
            findings=findings,
        )
        ledger_violations_count += len(ledger_violations)
        problems.extend(ledger_violations)

    except Violation as exc:
        ledger_violations_count += 1
        problems.append(f"VIOLATION ledger={LEDGER_PATH}: {exc}")
    except Incomplete as exc:
        incomplete += 1
        problems.append(
            f"INCOMPLETE ledger={LEDGER_PATH}: {exc}"
        )

    for finding in classified:
        integrity.add_occurrence(
            finding.manifest,
            finding.field,
            finding.algorithm,
        )
        tally.add(finding)

    pins_total = pins
    pins_checked = pins_total - excluded - invalid
    if pins_checked < 0:
        raise Violation(
            "pin accounting underflow: "
            f"pins={pins_total} excluded={excluded} invalid={invalid}"
        )

    integrity.silent = pins_checked - len(classified)
    if integrity.silent < 0:
        raise Violation(
            "classification accounting overflow: "
            f"pins_checked={pins_checked} classified={len(classified)}"
        )
    integrity.unclassified = tally.unclassified

    shape_counts = None
    if discovery == "shape":
        if not shape_base:
            raise Incomplete(
                "--discovery=shape requires a trusted --shape-base commit"
            )
        shape_counts = measure_shape_discovery(
            git, resolved, shape_base, manifests
        )
        shape_counts["candidate_instances"] = (
            pins_checked + shape_counts["discovered_occurrences"]
        )

    duplicate_messages = check_occurrence_identity(classified)
    integrity.duplicate_classifications = len(duplicate_messages)

    if verbose:
        print(
            f"main={resolved} manifests={len(manifests)} pins={pins} "
            f"ok={ok} mismatch={mismatch} path_missing={missing} "
            f"incomplete={incomplete} unbound={unbound} "
            f"excluded={excluded} invalid={invalid} "
            f"pins_checked={pins_checked}"
        )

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
        if discovery == "shape":
            print(
                "conservation_occurrences="
                f"candidate_instances={shape_counts['candidate_instances']} "
                f"discovered_occurrences={shape_counts['discovered_occurrences']} "
                f"mapping_hex_instances={shape_counts['mapping_hex_instances']} "
                f"list_scalar_hex_instances={shape_counts['list_scalar_hex_instances']} "
                f"sentinel_instances={shape_counts['sentinel_instances']} "
                f"malformed_registration_instances={shape_counts['malformed_registration_instances']}"
            )
        else:
            print("conservation_occurrences=NOT_APPLICABLE_PHASE_ONE")
        print("integrity: " + " ".join(integrity.summary_fields()))
        print(f"ledger_violations={ledger_violations_count}")
        for finding in classified:
            if finding.classification != "VERIFIED":
                print(finding.render_line())
        for problem in problems:
            if problem.startswith(("MISMATCH ", "PATH_MISSING ", "UNBOUND_BLOB_SHA256 ")):
                continue
            print(problem)

    has_violation = (
        mismatch > 0
        or missing > 0
        or unbound > 0
        or tally.unresolved > 0
        or tally.unclassified > 0
        or ledger_violations_count > 0
        or any(
            problem.startswith("VIOLATION ")
            for problem in problems
        )
    )

    if incomplete:
        return 2

    if has_violation:
        return 1

    return 0

```

## 段 4：`main()` 到文件末尾（2779 行起，全文）

```python
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
    )
    parser.add_argument(
        "--commit",
        required=True,
        help="Commit to measure; when --diff-base is set, this is the candidate.",
    )
    parser.add_argument(
        "--diff-base",
        help="Compare structured findings at this base commit against --commit.",
    )
    parser.add_argument(
        "--allow-missing-ledger",
        action="store_true",
        help="Allow a pre-ledger base measurement to omit the ledger; "
             "never use for candidate verification. This option is forbidden "
             "with --diff-base because both sides of a differential scan must "
             "have complete ledger evidence.",
    )
    parser.add_argument(
        "--allow-missing-reference-mode",
        action="store_true",
        help="Treat an absent related_evidence.reference_mode as legacy "
             "current mode for base measurement only; invalid values still fail.",
    )
    parser.add_argument(
        "--allow-legacy-prompt-pairs",
        action="store_true",
        help="Allow historical prompt-pair inconsistencies when measuring a "
             "base tree; never use for candidate verification. This option is "
             "forbidden with --diff-base because a differential scan already "
             "measures its base side in legacy mode and its candidate side "
             "strictly.",
    )
    parser.add_argument(
        "--discovery",
        choices=("off", "shape"),
        default="off",
    )
    parser.add_argument(
        "--shape-base",
        help="Trusted PR base commit used for sentinel comparison in --discovery=shape.",
    )
    args = parser.parse_args(argv)

    if args.discovery == "shape" and not args.shape_base:
        parser.error("--discovery=shape requires --shape-base")

    if args.discovery == "off" and args.shape_base:
        parser.error("--shape-base requires --discovery=shape")

    if args.diff_base and args.allow_missing_ledger:
        parser.error(
            "--diff-base cannot be combined with --allow-missing-ledger: "
            "both base and candidate scans must have complete ledger evidence"
        )

    if args.diff_base and args.allow_legacy_prompt_pairs:
        parser.error(
            "--diff-base cannot be combined with --allow-legacy-prompt-pairs: "
            "the candidate side of a differential scan must stay strict"
        )

    try:
        git = Git(args.root)
        commit = git.resolve_commit(args.commit, "candidate commit")
        if args.diff_base:
            return diff_failure_sets(args.root, args.diff_base, commit)
        return verify(
            args.root,
            commit,
            allow_missing_ledger=args.allow_missing_ledger,
            allow_missing_reference_mode=args.allow_missing_reference_mode,
            allow_legacy_prompt_pairs=args.allow_legacy_prompt_pairs,
            discovery=args.discovery,
            shape_base=args.shape_base,
        )
    except (Incomplete, FailureSetError) as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())




```

## 任务：切片 3 第 1 项，只改这个文件

按 Owner 已裁定的设计实现：

1. 在 `def measure_shape_discovery(` 之前插入整段新代码：
   - `ShapeOccurrenceLedger`：identity `(manifest, structural_field_path)`，含 `add()`、`duplicate_occurrence_ids` 计数、`summary_fields()`
   - `ShapeDiscoveryResult`（counts / documents / candidates）、`ShapeVerificationResult`（findings / diagnostics / occurrence_ledger / sentinel_instances / incomplete / violations）
   - `collect_shape_candidates(git, commit, base_commit, manifests)`：把段 2 的发现与注册校验逻辑抽出来，返回 counts + documents + candidates；`measure_shape_discovery()` 改为薄封装调用它，签名不变
   - `verify_shape_candidate(git, commit, document, candidate)`：
     - 40-hex：先 `git.object_type()`；`commit`/`tree`/`tag`  ->  `NON_BLOB`（detail 带 `object_type=`）；blob 或无法解析  ->  走阶段一 locator 语义（路径存在但内容不符 `MISMATCH`；路径不存在 `PATH_MISSING`；其余 `VERIFIED`）
     - 64-hex：用结构路径在同容器反查 locator（复用 `bind_blob_sha256_path()` 语义） -> 无 locator 则 `UNRESOLVED` + `LOCATOR_MISSING`；有 locator 则读文件算 SHA-256  ->  `MISMATCH`/`PATH_MISSING`/`VERIFIED`
     - sentinel：返回 `None`，**不产出 Finding**（契约 §0 的 `NON_BLOB` 只给已确认的 commit/tree/tag 对象）
   - `verify_shape_candidates(git, commit, discovery)`：遍历候选收集 `ClassifiedFinding`，sentinel 计入 `sentinel_instances` 但不产 finding
2. `verify()` 里在 `pins_checked` 计算之后：
   - 先存 `phase1_classified_count = len(classified)`；
   - 调 `verify_shape_candidates()`，把 shape findings 追加进 `classified`；
   - `integrity.silent` 改用 `phase1_classified_count` 计算（当前用 `len(classified)`，必须改）；
   - shape findings 单独喂给新的 `ShapeOccurrenceLedger`，不混进阶段一 `Integrity`；
   - `discovery == "off"` 时这一段一律不执行。
3. 摘要行 `conservation_occurrences=` 的 shape 分支扩展为：

```text
conservation_occurrences=candidate_instances=<n> discovered_occurrences=<n> classified_occurrences=<n> mapping_hex_instances=<n> list_scalar_hex_instances=<n> sentinel_instances=<n> malformed_registration_instances=<n> shape_classified=verified=<n>+mismatch=<n>+path_missing=<n>+unresolved=<n>+non_blob=<n>+unclassified=<n>
```

其中 `classified_occurrences = discovered_occurrences - sentinel_instances`，`shape_classified=` 是 shape findings 的六分类分解。`off` 模式仍打印字面 `NOT_APPLICABLE_PHASE_ONE`。
4. `main()`：`--diff-base` 与 `--discovery=shape` 同时出现  ->  `parser.error("--diff-base cannot be combined with --discovery=shape")`，放在现有 `--shape-base` 校验旁边。

只输出本文件的 `<<<EDIT n: scripts/ci/check_manifest_blob_pins.py>>>` 块（可多条，SEARCH 逐字节唯一）。不要解释，不要给测试。


<!-- prompt: p2_slice3b.md -->

# 继续：切片 3 第 2-4 项（同一 HEAD `4a01a690d14936daebaa238c96592d45fd7a3f48`）

第 1 项已落盘并跑通（我补了你漏掉的 `field` 导入，改成 `from dataclasses import dataclass, field` + `field(default_factory=set)`）。

下面是你要改的两个文件的**真实当前内容**，SEARCH 逐字节取自这里。

## A. `scripts/ci/filter_manifest_blob_pin_diagnostics.py`（相关段）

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

## B. `scripts/ci/gate_ratchet.py` 的 `BASELINES`（全文）

```python
BASELINES = {
    "manifest-blob-pins": "scripts/ci/baselines/manifest-blob-pins.txt",
    "manifest-blob-pins-unresolved": (
        "scripts/ci/baselines/manifest-blob-pins-unresolved.txt"
    ),
    "bilingual-docs": "scripts/ci/baselines/bilingual-docs.txt",
    "manifest-base-pointers": "scripts/ci/baselines/manifest-base-pointers.txt",
    "red-required-merges": "scripts/ci/baselines/red-required-merges.txt",
}
```

## C. 已实现的摘要行（`check_manifest_blob_pins.py` 输出的 shape 分支）

```text
conservation_occurrences=candidate_instances=<n> discovered_occurrences=<n> classified_occurrences=<n> mapping_hex_instances=<n> list_scalar_hex_instances=<n> sentinel_instances=<n> malformed_registration_instances=<n> shape_classified=verified=<n>+mismatch=<n>+path_missing=<n>+unresolved=<n>+non_blob=<n>+unclassified=<n>
```

## 任务

按顺序输出三块，每块一个 `<<<EDIT n: path>>>`：

1. `scripts/ci/filter_manifest_blob_pin_diagnostics.py`：`OCCURRENCE_SUMMARY_RE` 接受新区间形态（含 `classified_occurrences` 与 `shape_classified=verified=..+mismatch=..+path_missing=..+unresolved=..+non_blob=..+unclassified=..`），同时保留 `NOT_APPLICABLE_PHASE_ONE` 与**旧的**阶段二形态（无 `classified_occurrences`）以兼容。
2. `scripts/ci/baselines/manifest-blob-pins-shape.txt`：新建，只有注释，声明这是 #1350 阶段二 shape occurrence 台账，初始 0 条目。SEARCH 为空行，REPLACE 为文件全文。
3. `scripts/ci/gate_ratchet.py`：在 `BASELINES` 里注册 `"manifest-blob-pins-shape": "scripts/ci/baselines/manifest-blob-pins-shape.txt",`，插在 `manifest-blob-pins-unresolved` 之后。

只给这三块。不要解释，不要给测试。


<!-- prompt: p2_slice3fix.md -->

# 切片 3 第 1 项实测结果：形状候选验证全线失真，需要按契约重写 `verify_shape_candidate`

我在真实仓库（HEAD `90380cdf8`，224 个 manifest）跑了 `--discovery=shape --shape-base HEAD~20`，exit 1。汇总行：

```text
conservation_occurrences=candidate_instances=1937 discovered_occurrences=1276 classified_occurrences=1276 mapping_hex_instances=1182 list_scalar_hex_instances=94 sentinel_instances=0 malformed_registration_instances=0 shape_classified=verified=0+mismatch=0+path_missing=196+unresolved=383+non_blob=697+unclassified=0
```

`verified=0` 是错的：阶段一在同一 HEAD 上有 661 个固定字段 pin 全部 `ok`，其中大量就是这些候选。实际输出样本：

```text
PATH_MISSING manifest=14-ai-development/work-items/AID-2026-001/manifest.yaml field=reference_model_validation.model.git_blob_sha classification=PATH_MISSING reason=LOCATOR_MISSING declared=d06df53bb5ec24f77848df21c65bb07b9574c272 actual=<not-queried> algorithm=git path=
NON_BLOB manifest=14-ai-development/work-items/FIX-2026-P1-T1/manifest.yaml field=base.sha classification=NON_BLOB reason=NON_BLOB_OBJECT declared=c33a1bcd36f767c96f641d2a154f34d102ce2645 actual=<not-applicable> algorithm=git object_type=commit
```

## 三处根因（都已核对契约第 6 节原文）

1. **40-hex 根本不需要 locator。** 契约 §6.1 的处理顺序只有四步：`git cat-file -t` → 不存在则 `UNRESOLVED(GIT_OBJECT_MISSING)` → blob 则对该对象自身字节算 Git blob OID 比对 → commit/tree/其他非 blob 则 `NON_BLOB`。原文还写明：“40-hex blob 的验证不得仅凭 manifest 中声明的路径或摘要自述通过”。现在的实现先算 locator，`git_blob_sha` 这类键过不了 `BLOB_SHA256_KEY`，于是被记成 `PATH_MISSING reason=LOCATOR_MISSING` —— 分类与 reason 都错。
2. **64-hex 的 locator 反查把绝大多数判成 `UNRESOLVED(LOCATOR_MISSING)`（383 条）。** 契约 §7：`scope 已确定，但缺少 locator` → `UNRESOLVED(LOCATOR_MISSING)`；`locator 已解析但路径不存在` → `PATH_MISSING`。现在是 383 unresolved + 196 path_missing 全挂在 40-hex 与错误绑定上，等于 64-hex 一个都没真正比对。
3. **sentinel 处理违反 §6.4。** 契约要求：若该 occurrence 在 PR base manifest 中曾是 40-hex 或 64-hex 候选，则 `UNRESOLVED(DECLARED_NOT_VERIFIED)`；不得静默跳过。现在 `verify_shape_candidate()` 对 sentinel 直接 `return None`，`sentinel_instances` 也恒为 0（真实仓库该值应大于 0）。

## 契约原文（必须逐字遵守）

## 6. 40-hex 与 64-hex 验证路径

### 6.1 40-hex：Git object database

40-hex 声明必须通过 Git 对象库验证。

处理顺序：

1. 使用 `git cat-file -t` 查询对象类型。
2. 对象不存在时，分类为 `UNRESOLVED(GIT_OBJECT_MISSING)`。
3. 对象类型为 blob 时，使用该对象自身的 Git blob 内容计算 Git blob OID。
4. 对象类型为 commit、tree 或其他非 blob Git 对象时，分类为 `NON_BLOB`。
5. 不得因为字段名称或字段语义推断其为非 blob。

对于已确认的 blob：

```text
actual = SHA1("blob " + byte_length + NUL + actual_bytes)
```

必须与声明的 40-hex 值比较。

40-hex blob 的验证不得仅凭 manifest 中声明的路径或摘要自述通过。

### 6.2 64-hex：locator + SHA-256

64-hex 声明必须使用 locator 取得实际内容字节，再计算 SHA-256。

```text
actual = SHA256(locator_retrieved_bytes)
```

规则：

1. 必须使用该 occurrence 自己的 locator。
2. 不得使用 `git cat-file` 的 missing 结果作为 64-hex 分类依据。
3. 不得用 Git object existence 替代内容读取。
4. 不得将 64-hex 当作 Git object ID。
5. 报告必须记录：

   ```text
   object_type=not_queried
   ```

6. locator 缺失或无法解析时，按 `UNRESOLVED` 处理。
7. locator 已解析但指定树中路径不存在时，按 `PATH_MISSING` 处理。

### 6.3 Normalization

- 40-hex 和 64-hex 比较均大小写不敏感。
- 比较前使用 `.lower()`。
- 原始声明值必须保留。
- 不得将原始声明值覆盖为规范化值。

### 6.4 Sentinel handling

适用位置出现以下值时：

```text
NOT_VERIFIED
NOT_RECORDED
PENDING
NOT_APPLICABLE
```

如果该 occurrence 在对应 PR base manifest 中曾经是 40-hex 或 64-hex 候选，则分类为：

```text
UNRESOLVED(DECLARED_NOT_VERIFIED)
```

不得静默跳过或将其当作有效摘要。



## 要你改的

仍然只改 `scripts/ci/check_manifest_blob_pins.py`，逐字节 SEARCH 我随后按你的要求回贴；这一轮**先给设计确认，不要给 EDIT 块**：

1. `ShapeDiscoveryResult` 需要携带 `base_documents: dict[str, Any]`（base 与 candidate 用同一 manifest 路径为键，base 不存在时值为 `None`），供 §6.4 判定 sentinel。
2. `verify_shape_candidate()` 改为两条互不依赖的路径：
   - 40-hex：只查 `git.object_type()`；不存在/查询失败 → `UNRESOLVED` + `GIT_OBJECT_MISSING`；`commit`/`tree`/`tag` → `NON_BLOB`（detail 带 `object_type=`）；`blob` → 只对该对象自身字节算 Git blob OID，比对 `MISMATCH`/`VERIFIED`。**不读 manifest 路径，不算 locator，不产出 PATH_MISSING。**
   - 64-hex：按 occurrence 自己的 locator（结构路径同容器反查）取字节算 SHA-256；无 locator → `UNRESOLVED` + `LOCATOR_MISSING`；locator 存在但树中无此路径 → `PATH_MISSING`；比对 `MISMATCH`/`VERIFIED`；不查 Git object 存在性。
   - sentinel：取 base 文档同结构路径比较；base 是 40/64-hex → `UNRESOLVED` + `DECLARED_NOT_VERIFIED`；base 也是 sentinel 或 base 不存在 → 不产 Finding，但仍计入 `sentinel_instances`。
3. 摘要行语义不变（`classified_occurrences = discovered_occurrences - sentinel_instances`），但 `sentinel_instances` 现在必须有真实值，且 `shape_classified` 的六类之和必须等于 `classified_occurrences`。
4. 给出你会新增的测试用例清单（每条一句话，覆盖：40-hex blob 命中、40-hex 对象缺失、40-hex commit、64-hex 命中、64-hex 无 locator、64-hex 路径缺失、sentinel 由 hex 退化、sentinel 一直 sentinel、守恒等式）。

确认设计后我再回贴真实代码段。


<!-- prompt: p2_slice3fix2.md -->

# Owner 裁定：采纳双计数；下面是真实代码，请给 EDIT 块

**sentinel 口径定稿**：

- `sentinel_instances` = 全部 sentinel occurrence 数（含退化的与被抑制的）
- 新增 `sentinel_suppressed_instances` = base 非 hex / base 缺失 / base 不可解析、因而不产 Finding 的 sentinel 数
- `classified_occurrences = discovered_occurrences - sentinel_suppressed_instances`
- 摘要行改为：

```text
conservation_occurrences=candidate_instances=<n> discovered_occurrences=<n> classified_occurrences=<n> mapping_hex_instances=<n> list_scalar_hex_instances=<n> sentinel_instances=<n> sentinel_suppressed_instances=<n> malformed_registration_instances=<n> shape_classified=verified=<n>+mismatch=<n>+path_missing=<n>+unresolved=<n>+non_blob=<n>+unclassified=<n>
```

`off` 模式仍打印字面 `NOT_APPLICABLE_PHASE_ONE`。

## 段 A：`ShapeOccurrenceLedger` 到 `collect_shape_candidates` 结束（2041–2219 行，全文）

```python
@dataclass
class ShapeOccurrenceLedger:
    occurrence_ids: set[tuple[str, str]] = field(default_factory=set)
    duplicate_occurrence_ids: int = 0

    def add(self, manifest: str, structural_field_path: str) -> None:
        identity = (manifest, structural_field_path)
        if identity in self.occurrence_ids:
            self.duplicate_occurrence_ids += 1
        else:
            self.occurrence_ids.add(identity)

    def summary_fields(self) -> list[str]:
        return [
            f"occurrence_ids={len(self.occurrence_ids)}",
            f"duplicate_occurrence_ids={self.duplicate_occurrence_ids}",
        ]


@dataclass
class ShapeDiscoveryResult:
    counts: dict[str, int]
    documents: dict[str, Any]
    candidates: list[Any]


@dataclass
class ShapeVerificationResult:
    findings: list[ClassifiedFinding]
    diagnostics: list[str]
    occurrence_ledger: ShapeOccurrenceLedger
    sentinel_instances: int
    incomplete: int
    violations: int


def _shape_candidate_container(
    document: Any,
    candidate: Any,
) -> tuple[Any | None, str | int | None]:
    target = candidate.field

    def visit(
        node: Any,
        parts: tuple[str | int, ...],
    ) -> tuple[Any | None, str | int | None] | None:
        if isinstance(node, dict):
            for key, value in node.items():
                child_parts = parts + (str(key),)
                if structural_path(child_parts) == target:
                    return node, key
                found = visit(value, child_parts)
                if found is not None:
                    return found
        elif isinstance(node, list):
            for index, value in enumerate(node):
                child_parts = parts + (index,)
                if structural_path(child_parts) == target:
                    return node, index
                found = visit(value, child_parts)
                if found is not None:
                    return found
        return None

    return visit(document, ()) or (None, None)


def _shape_candidate_locator(
    document: Any,
    candidate: Any,
) -> tuple[str | None, str | None]:
    container, field_tail = _shape_candidate_container(
        document,
        candidate,
    )
    if not isinstance(container, dict) or field_tail is None:
        return None, "LOCATOR_MISSING"

    locator, reason = bind_blob_sha256_path(
        container,
        str(field_tail),
    )
    if locator is None:
        return None, reason or "LOCATOR_MISSING"
    return str(locator), None


def collect_shape_candidates(
    git: Git,
    commit: str,
    base_commit: str,
    manifests: list[str],
) -> ShapeDiscoveryResult:
    counts = {
        "candidate_instances": 0,
        "discovered_occurrences": 0,
        "mapping_hex_instances": 0,
        "list_scalar_hex_instances": 0,
        "sentinel_instances": 0,
        "malformed_registration_instances": 0,
    }
    documents: dict[str, Any] = {}
    all_candidates: list[Any] = []

    for manifest_path in manifests:
        try:
            candidate_bytes = git.object_bytes(commit, manifest_path)
        except (Violation, Incomplete):
            raise

        try:
            text = candidate_bytes.decode("utf-8")
            list(iter_document_scalars(text))
            document = yaml.safe_load(text)
        except (UnicodeDecodeError, yaml.YAMLError) as exc:
            raise Incomplete(
                f"cannot decode or parse candidate manifest "
                f"{manifest_path}: {exc}"
            ) from exc

        documents[manifest_path] = document

        base_text = None
        try:
            base_bytes = git.object_bytes(base_commit, manifest_path)
        except (Violation, Incomplete):
            base_bytes = None

        if base_bytes is not None:
            try:
                base_text = base_bytes.decode("utf-8")
                list(iter_document_scalars(base_text))
                yaml.safe_load(base_text)
            except (UnicodeDecodeError, yaml.YAMLError):
                base_text = None

        base_document = None
        if base_text is not None:
            try:
                base_document = yaml.safe_load(base_text)
            except yaml.YAMLError:
                base_document = None

        candidates = discover_candidates(
            document,
            manifest_path,
            base_document=base_document,
            raw_text=text,
        )
        all_candidates.extend(candidates)

        for candidate in candidates:
            if candidate.category == "mapping_hex":
                counts["mapping_hex_instances"] += 1
            elif candidate.category == "list_scalar_hex":
                counts["list_scalar_hex_instances"] += 1
            elif candidate.category == "sentinel":
                counts["sentinel_instances"] += 1

        issues = validate_registrations(
            document,
            manifest_path,
            candidates,
        )
        counts["malformed_registration_instances"] += len(issues)

    counts["discovered_occurrences"] = (
        counts["mapping_hex_instances"]
        + counts["list_scalar_hex_instances"]
        + counts["sentinel_instances"]
    )

    return ShapeDiscoveryResult(
        counts=counts,
        documents=documents,
        candidates=all_candidates,
    )


```

## 段 B：`verify_shape_candidate` 与 `verify_shape_candidates`（2220–2413 行，全文）

```python
def verify_shape_candidate(
    git: Git,
    commit: str,
    document: Any,
    candidate: Any,
) -> ClassifiedFinding | None:
    if candidate.category == "sentinel":
        return None

    declared = str(
        candidate.value
        if candidate.value is not None
        else candidate.value
    )
    field = candidate.field
    algorithm = "git" if HEX40.fullmatch(declared) else "sha256"

    locator, locator_reason = _shape_candidate_locator(
        document,
        candidate,
    )

    if algorithm == "git":
        try:
            object_type = git.object_type(declared)
        except (Incomplete, Violation):
            object_type = None

        if object_type in {"commit", "tree", "tag"}:
            return ClassifiedFinding(
                manifest=candidate.manifest,
                field=field,
                classification="NON_BLOB",
                reason="NON_BLOB_OBJECT",
                declared=declared,
                actual="<not-applicable>",
                path=locator or "",
                object_type=object_type,
                algorithm=algorithm,
            )

    if not locator:
        if algorithm == "sha256":
            return ClassifiedFinding(
                manifest=candidate.manifest,
                field=field,
                classification="UNRESOLVED",
                reason="LOCATOR_MISSING",
                declared=declared,
                actual="<not-queried>",
                path="",
                algorithm=algorithm,
            )
        return ClassifiedFinding(
            manifest=candidate.manifest,
            field=field,
            classification="PATH_MISSING",
            reason=locator_reason or "PATH_ABSENT",
            declared=declared,
            actual="<not-queried>",
            path="",
            algorithm=algorithm,
        )

    try:
        data = git.object_bytes(commit, locator)
    except Violation:
        return ClassifiedFinding(
            manifest=candidate.manifest,
            field=field,
            classification="PATH_MISSING",
            reason="PATH_ABSENT",
            declared=declared,
            actual="<not-queried>",
            path=locator,
            algorithm=algorithm,
        )

    if algorithm == "sha256":
        actual = hashlib.sha256(data).hexdigest()
    else:
        actual = git_blob_sha(data)

    if actual != declared.lower():
        return ClassifiedFinding(
            manifest=candidate.manifest,
            field=field,
            classification="MISMATCH",
            reason="DIGEST_MISMATCH",
            declared=declared,
            actual=actual,
            path=locator,
            algorithm=algorithm,
        )

    return ClassifiedFinding(
        manifest=candidate.manifest,
        field=field,
        classification="VERIFIED",
        reason="DIGEST_MATCH",
        declared=declared,
        actual=actual,
        path=locator,
        algorithm=algorithm,
    )


def verify_shape_candidates(
    git: Git,
    commit: str,
    discovery: ShapeDiscoveryResult,
) -> ShapeVerificationResult:
    findings: list[ClassifiedFinding] = []
    diagnostics: list[str] = []
    occurrence_ledger = ShapeOccurrenceLedger()
    sentinel_instances = 0
    incomplete = 0
    violations = 0

    for candidate in discovery.candidates:
        if candidate.category == "sentinel":
            sentinel_instances += 1
            continue

        document = discovery.documents[candidate.manifest]
        try:
            finding = verify_shape_candidate(
                git,
                commit,
                document,
                candidate,
            )
        except Incomplete as exc:
            incomplete += 1
            finding = ClassifiedFinding(
                manifest=candidate.manifest,
                field=candidate.field,
                classification="UNCLASSIFIED",
                reason="GIT_DATA_UNAVAILABLE",
                declared=str(candidate.value),
                actual="<not-queried>",
                path="",
            )
            diagnostics.append(
                f"INCOMPLETE {candidate.manifest} "
                f"field={candidate.field}: {exc}"
            )
        except Violation as exc:
            violations += 1
            finding = ClassifiedFinding(
                manifest=candidate.manifest,
                field=candidate.field,
                classification="UNCLASSIFIED",
                reason="SHAPE_VERIFICATION_VIOLATION",
                declared=str(candidate.value),
                actual="<not-queried>",
                path="",
            )
            diagnostics.append(
                f"VIOLATION {candidate.manifest} "
                f"field={candidate.field}: {exc}"
            )

        if finding is None:
            continue

        findings.append(finding)
        occurrence_ledger.add(
            finding.manifest,
            finding.field,
        )

        if finding.classification != "VERIFIED":
            diagnostics.append(finding.render_line())

        if finding.classification in {
            "MISMATCH",
            "PATH_MISSING",
            "UNRESOLVED",
            "NON_BLOB",
            "UNCLASSIFIED",
        }:
            violations += 1

    return ShapeVerificationResult(
        findings=findings,
        diagnostics=diagnostics,
        occurrence_ledger=occurrence_ledger,
        sentinel_instances=sentinel_instances,
        incomplete=incomplete,
        violations=violations,
    )


```

## 段 C：摘要打印块（3085–3120 行，全文）

```python
            shape_tally = Tally()
            for finding in shape_result.findings:
                shape_tally.add(finding)

            classified_occurrences = (
                shape_counts["discovered_occurrences"]
                - shape_result.sentinel_instances
            )
            print(
                "conservation_occurrences="
                f"candidate_instances={shape_counts['candidate_instances']} "
                f"discovered_occurrences={shape_counts['discovered_occurrences']} "
                f"classified_occurrences={classified_occurrences} "
                f"mapping_hex_instances={shape_counts['mapping_hex_instances']} "
                f"list_scalar_hex_instances={shape_counts['list_scalar_hex_instances']} "
                f"sentinel_instances={shape_result.sentinel_instances} "
                f"malformed_registration_instances={shape_counts['malformed_registration_instances']} "
                "shape_classified="
                f"verified={shape_tally.verified}+"
                f"mismatch={shape_tally.mismatch}+"
                f"path_missing={shape_tally.path_missing}+"
                f"unresolved={shape_tally.unresolved}+"
                f"non_blob={shape_tally.non_blob}+"
                f"unclassified={shape_tally.unclassified}"
            )
            print(
                "shape_occurrence_ledger: "
                + " ".join(shape_result.occurrence_ledger.summary_fields())
            )
            for diagnostic in shape_result.diagnostics:
                print(diagnostic)
        else:
            print("conservation_occurrences=NOT_APPLICABLE_PHASE_ONE")
        print("integrity: " + " ".join(integrity.summary_fields()))
        print(f"ledger_violations={ledger_violations_count}")
        for finding in classified:
```

## 要求

只改 `scripts/ci/check_manifest_blob_pins.py`：

1. `ShapeDiscoveryResult` 加 `base_documents: dict[str, Any]`，`collect_shape_candidates()` 填充（base 缺失/不可解析 → `None`）。
2. 按你上一轮确认的设计重写 `verify_shape_candidate()` 与 `verify_shape_candidates()`：
   - 40-hex 只查 Git 对象库，不碰 locator；对象缺失 → `UNRESOLVED` + `GIT_OBJECT_MISSING`；blob → 对自身字节算 blob OID 比对；commit/tree/tag → `NON_BLOB` + `object_type=`
   - 64-hex 只走自身 locator；无 locator → `UNRESOLVED` + `LOCATOR_MISSING`；路径不存在 → `PATH_MISSING`；带 `object_type=not_queried`
   - sentinel 与 base 同结构路径比较：base 是 40/64-hex → `UNRESOLVED` + `DECLARED_NOT_VERIFIED`；否则不产 Finding 且计入 `sentinel_suppressed_instances`
3. 摘要行按上面的定稿形态输出（含 `sentinel_suppressed_instances`）。
4. 只输出 `<<<EDIT n: scripts/ci/check_manifest_blob_pins.py>>>` 块（SEARCH 逐字节取自 A/B/C，唯一）。不要解释，不要给测试。


<!-- prompt: p2_slice3fix3.md -->

# 补贴你缺的三段真实 API

## 1. `Git` 类（229–451 行，全文；含 `object_type()`、`object_bytes()`、`run()`）

```python


class Git:
    def __init__(self, root: Path):
        self.root = root
        self._historical_blob_cache: dict[
            tuple[str, str, str], bool
        ] = {}

    def run(self, *args: str) -> bytes:
        try:
            result = subprocess.run(
                ["git", *args],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise Incomplete(f"cannot execute git: {exc}") from exc
        if result.returncode:
            detail = result.stderr.decode("utf-8", "replace").strip()
            raise Incomplete(
                detail or f"git {' '.join(args)} failed ({result.returncode})"
            )
        return result.stdout

    def resolve_commit(self, ref: str, description: str = "commit") -> str:
        if not isinstance(ref, str) or not ref.strip():
            raise Incomplete(f"{description} is absent")
        try:
            resolved = self.run(
                "rev-parse", "--verify", f"{ref.strip()}^{{commit}}"
            ).decode("ascii", "strict").strip()
        except (Incomplete, UnicodeError) as exc:
            raise Incomplete(
                f"{description} cannot be resolved: {ref!r}"
            ) from exc
        if not HEX40.fullmatch(resolved):
            raise Incomplete(
                f"{description} did not resolve to a full commit SHA: {ref!r}"
            )
        return resolved

    def object_type(self, sha: str) -> str | None:
        """Return an existing Git object's type; absence is not an execution error."""
        if not isinstance(sha, str) or not HEX40.fullmatch(sha):
            raise Incomplete(f"invalid Git object SHA for type probe: {sha!r}")
        try:
            result = subprocess.run(
                ["git", "cat-file", "-t", sha],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise Incomplete(f"cannot execute git cat-file: {exc}") from exc
        if result.returncode:
            # cat-file -t returns nonzero when the object is absent. Verify that
            # Git itself remains usable so execution failures are not hidden.
            self.run("rev-parse", "--git-dir")
            return None
        try:
            object_type = result.stdout.decode("ascii", "strict").strip()
        except UnicodeError as exc:
            raise Incomplete(f"invalid object type response for {sha}") from exc
        if object_type not in {"blob", "tree", "commit", "tag"}:
            raise Incomplete(f"unexpected Git object type {object_type!r} for {sha}")
        return object_type

    def object_bytes(self, commit: str, path: str) -> bytes:
        """Read a blob from a commit tree, distinguishing absent paths from bad commits."""
        if not isinstance(path, str) or not path.strip():
            raise Violation("PATH_MISSING path=<not-declared>")
        resolved = self.resolve_commit(commit, f"source commit for {path}")
        spec = f"{resolved}:{path}"
        try:
            result = subprocess.run(
                ["git", "cat-file", "blob", spec],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise Incomplete(f"cannot read Git blob {spec}: {exc}") from exc
        if result.returncode:
            raise Violation(f"PATH_MISSING path={path}")
        return result.stdout

    def historical_blob_exists(
        self,
        commit: str,
        path: str,
        declared_blob: str,
    ) -> bool:
        """Prove a declared blob existed at this path anywhere in reachable history."""
        resolved = self.resolve_commit(commit, "historical reference commit")
        if not path or path.startswith("/") or ".." in Path(path).parts:
            raise Incomplete(f"invalid historical reference path: {path!r}")
        if not HEX40.fullmatch(declared_blob):
            raise Incomplete(
                f"historical reference is not a full Git blob SHA: "
                f"{declared_blob!r}"
            )

        cache_key = (resolved, path, declared_blob)
        cached = self._historical_blob_cache.get(cache_key)
        if cached is not None:
            return cached

        output = self.run(
            "log",
            "--format=%H",
            "--diff-filter=AMR",
            resolved,
            "--",
            path,
        )
        commits = [
            line.strip()
            for line in output.decode("ascii", "strict").splitlines()
            if line.strip()
        ]

        found = False
        for historical_commit in commits:
            if not HEX40.fullmatch(historical_commit):
                raise Incomplete(
                    f"invalid commit in historical path log: "
                    f"{historical_commit!r}"
                )
            spec = f"{historical_commit}:{path}"
            object_type = self.run("cat-file", "-t", spec)
            if object_type.decode("ascii", "strict").strip() != "blob":
                continue
            blob_sha = self.run("rev-parse", "--verify", spec)
            resolved_blob = blob_sha.decode("ascii", "strict").strip()
            if not HEX40.fullmatch(resolved_blob):
                raise Incomplete(
                    f"historical path did not resolve to a full blob SHA: {spec}"
                )
            if resolved_blob == declared_blob:
                found = True
                break

        self._historical_blob_cache[cache_key] = found
        return found

    def has_path(self, commit: str, path: str) -> bool:
        """Test tree membership without turning an expected absent path into an error."""
        resolved = self.resolve_commit(commit)
        result = subprocess.run(
            ["git", "cat-file", "-e", f"{resolved}:{path}"],
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode == 0:
            return True
        self.run("cat-file", "-e", f"{resolved}^{{commit}}")
        return False

    def first_parent(self, commit: str) -> str | None:
        resolved = self.resolve_commit(commit)
        fields = self.run("rev-list", "--parents", "-n", "1", resolved)
        parts = fields.decode("ascii", "strict").strip().split()
        if len(parts) < 2:
            return None
        if not HEX40.fullmatch(parts[1]):
            raise Incomplete(f"invalid first parent for commit {resolved}")
        return parts[1]

    def is_ancestor(self, ancestor: str, descendant: str) -> bool:
        a = self.resolve_commit(ancestor, "ancestor commit")
        d = self.resolve_commit(descendant, "descendant commit")
        result = subprocess.run(
            ["git", "merge-base", "--is-ancestor", a, d],
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode == 0:
            return True
        if result.returncode == 1:
            return False
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise Incomplete(detail or f"cannot establish ancestry: {a} -> {d}")

    def first_parent_commits(self, older: str, newer: str) -> list[str]:
        old = self.resolve_commit(older, "history start")
        new = self.resolve_commit(newer, "history end")
        if not self.is_ancestor(old, new):
            raise Incomplete(f"history start {old} is not an ancestor of {new}")
        output = self.run(
            "rev-list", "--first-parent", "--reverse", f"{old}..{new}"
        )
        commits = [
            line.strip()
            for line in output.decode("ascii", "strict").splitlines()
            if line.strip()
        ]
        for commit in commits:
            if not HEX40.fullmatch(commit):
                raise Incomplete(
                    f"invalid commit in first-parent history: {commit!r}"
                )
        return commits

    def changed_manifest_paths(self, parent: str, commit: str) -> list[str]:
        output = self.run(
            "diff", "--name-only", "--diff-filter=ACMR",
            parent, commit, "--", MANIFEST_ROOT,
        )
        return sorted(
            path for path in output.decode("utf-8", "strict").splitlines()
            if path.startswith(MANIFEST_ROOT + "/")
            and path.endswith("/manifest.yaml")
        )

```

## 2. `git_blob_sha()`（452–455 行）

```python

def git_blob_sha(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()
```

## 3. `Finding`（本文件里的 `ClassifiedFinding` 别名）与 `add_finding()`（93–137 行）

```python
    """A declared path is absent or a pin transition is unauthorized."""


@dataclass(frozen=True)
class Finding:
    violation_type: str
    manifest: str
    field: str
    path: str
    algorithm: str
    evidence: str

    def as_failure(self) -> Failure:
        return Failure(
            key=make_failure_key(
                "manifest-blob-pins",
                self.violation_type,
                self.manifest,
                self.field,
                self.path,
                self.algorithm,
            ),
            evidence=self.evidence,
        )


def add_finding(
    findings: list[Finding],
    violation_type: str,
    manifest: str,
    field: str,
    path: str,
    algorithm: str,
    evidence: str,
) -> None:
    findings.append(
        Finding(
            violation_type=violation_type,
            manifest=manifest,
            field=field,
            path=path,
            algorithm=algorithm,
            evidence=evidence,
        )
    )
```

## 4. `Candidate`（`scripts/ci/manifest_blob_pin_discovery.py`，真实定义）

```python
@dataclass(frozen=True)
class Candidate:
    manifest: str
    field: str
    value: str
    kind: str
```

要点：

- `Candidate.field` 就是结构路径字符串（如 `reference_model_validation.model.git_blob_sha`、`related_evidence[2].en_mirror_blob`），`Candidate.value` 是声明原文，`Candidate.manifest` 是 manifest 路径，`Candidate.category` 取 `mapping_hex` / `list_scalar_hex` / `sentinel`。
- `ClassifiedFinding` 的字段顺序是 `(manifest, field, classification, reason, declared, actual, path, algorithm, object_type=...)` 这种关键字用法——按段 3 的真实字段名给。
- `Git` 没有“按任意 OID 读字节”的方法。40-hex 走对象库时需要新增一个（例如 `object_bytes_by_oid(sha)`，内部 `git cat-file blob <sha>`，对象缺失 → `Incomplete`）。

## 现在请给 EDIT 块

仍然只改 `scripts/ci/check_manifest_blob_pins.py`，按已定稿设计（40-hex 只走对象库；64-hex 只走自身 locator；sentinel 与 base 同路径比较；`sentinel_instances` 全量 + `sentinel_suppressed_instances` 抑制量；`classified_occurrences = discovered_occurrences - sentinel_suppressed_instances`）。

我上一轮已贴过 `ShapeDiscoveryResult` / `collect_shape_candidates`（2041–2219）与 `verify_shape_candidate` / `verify_shape_candidates`（2220–2413）与摘要打印块（3085–3120）的真实内容，SEARCH 直接用那些段落。若 `Git` 需要新增方法，单独给一条 EDIT 插在 `object_bytes()` 之后。

只输出 `<<<EDIT n: scripts/ci/check_manifest_blob_pins.py>>>` 块。不要解释，不要给测试。


<!-- prompt: p2_slice3fix4.md -->

# 修复后实测：守恒差 3，且 64-hex locator 只认同基名兄弟键

修完 40-hex/sentinel 后，真实仓库（HEAD `90380cdf8`，224 manifest）`--discovery=shape --shape-base HEAD~20`：

```text
conservation_occurrences=candidate_instances=1937 discovered_occurrences=1276 classified_occurrences=1276 mapping_hex_instances=1182 list_scalar_hex_instances=94 sentinel_instances=0 sentinel_suppressed_instances=0 malformed_registration_instances=0 shape_classified=verified=187+mismatch=0+path_missing=2+unresolved=387+non_blob=697+unclassified=0
```

两个缺陷：

## 缺陷 A：六类之和 = 1273，比 `classified_occurrences=1276` 少 3

`187 + 0 + 2 + 387 + 697 = 1273`。`sentinel_instances=0`，`unclassified=0`，`duplicate_occurrence_ids=0`。所以有 3 个候选既没进六分类、也没被记为 sentinel。请给出定位手段与修复（怀疑是 `verify_shape_candidate()` 某些分支 `return None`，或 `verify_shape_candidates()` 跳过了非 `sentinel` 却无法分类的候选）。修完必须让等式在代码里被断言或至少被输出为独立布尔量（如 `shape_conservation_holds=True`）。

## 缺陷 B：locator 反查漏掉跨基名兄弟键，760 条（去重 380 条）被记 `UNRESOLVED(LOCATOR_MISSING)`

`reason` 分布（每条 Finding 打印两次，故除 2）：`NON_BLOB_OBJECT=697`、`LOCATOR_MISSING=380`、`GIT_OBJECT_MISSING=7`、`PATH_ABSENT=2`。

真实样本（同一 manifest 内、同一 mapping 里就有现成 locator）：

```text
field=prompt_sha256            sibling: prompt_file=14-ai-development/work-items/AID-2026-001/prompt-v2.md
field=executed_prompt_sha256   sibling: executed_prompt_snapshot_file=...
field=model_blob_sha256_lf     sibling: model_path=..., tests_path=...
field=tests_blob_sha256_lf     sibling: model_path=..., tests_path=...
field=model_working_copy_sha256_crlf sibling: model_path=...
```

`bind_blob_sha256_path()` 只按 `base` 前缀找 `{base}_path` / `{base}_file` / `path` / `file`，因此 `prompt_sha256`（base 为空）、`executed_prompt_sha256`、`*_sha256_lf`、`*_sha256_crlf` 全部绑不上。

契约 §7 只要求“该 occurrence 自己的 locator”，没有规定键名规则。请给一个**确定性、可审计、不猜语义**的 locator 解析顺序（例如：同 mapping 内 `{base}_path`/`{base}_file` → 同 mapping 内 `path`/`file` → 同 mapping 内**唯一**一个以 `_path` 或 `_file` 结尾且值看起来是仓内相对路径的兄弟键（多于一个则 `LOCATOR_UNRESOLVED`，不是 `LOCATOR_MISSING`）），并说明为什么它不算“按字段名推断语义”（§2.4 禁止的是靠字段名猜对象类型，不是猜 locator 兄弟键）。若你判定该方案不可接受，给出你的替代方案与对 `UNRESOLVED` 计数的影响。

## 交付

1. 先给**设计**（缺陷 A 的定位与修法；缺陷 B 的 locator 解析顺序与 reason 码映射；`LOCATOR_MISSING` 与 `LOCATOR_UNRESOLVED` 的边界）。
2. 我确认后你再给 EDIT 块。测试代码已收到（10 个 `def test_`），等代码定稿后一起跑。


<!-- prompt: p2_slice3fix5.md -->

# Owner 确认：三级 locator 顺序 + 歧义规则 + 守恒布尔量，全部按你写的执行

现在给 EDIT 块。下面是**当前真实代码**，SEARCH 逐字节取自这里。

## 段 A：`_shape_candidate_locator` 到 `_shape_value_at_path`（2131–2179 行，全文）

```python
def _shape_candidate_locator(
    document: Any,
    candidate: Any,
) -> tuple[str | None, str | None]:
    container, field_tail = _shape_candidate_container(
        document,
        candidate,
    )
    if not isinstance(container, dict) or field_tail is None:
        return None, "LOCATOR_MISSING"

    locator, reason = bind_blob_sha256_path(
        container,
        str(field_tail),
    )
    if locator is None:
        return None, reason or "LOCATOR_MISSING"
    return str(locator), None


def _shape_value_at_path(document: Any, target: str) -> Any:
    missing = object()

    def visit(
        node: Any,
        parts: tuple[str | int, ...],
    ) -> Any:
        if isinstance(node, dict):
            for key, value in node.items():
                child_parts = parts + (str(key),)
                if structural_path(child_parts) == target:
                    return value
                found = visit(value, child_parts)
                if found is not missing:
                    return found
        elif isinstance(node, list):
            for index, value in enumerate(node):
                child_parts = parts + (index,)
                if structural_path(child_parts) == target:
                    return value
                found = visit(value, child_parts)
                if found is not missing:
                    return found
        return missing

    value = visit(document, ())
    return None if value is missing else value


```

## 段 B：`verify_shape_candidate`（2269–2405 行，全文）

```python
def verify_shape_candidate(
    git: Git,
    commit: str,
    document: Any,
    candidate: Any,
) -> ClassifiedFinding | None:
    declared = str(candidate.value)
    field = candidate.field

    if candidate.category == "sentinel":
        return None

    if HEX40.fullmatch(declared):
        algorithm = "git"
        try:
            object_type = git.object_type(declared)
        except (Incomplete, Violation):
            object_type = None

        if object_type is None:
            return ClassifiedFinding(
                manifest=candidate.manifest,
                field=field,
                classification="UNRESOLVED",
                reason="GIT_OBJECT_MISSING",
                declared=declared,
                actual="<not-queried>",
                path="",
                algorithm=algorithm,
                object_type="not_queried",
            )

        if object_type != "blob":
            return ClassifiedFinding(
                manifest=candidate.manifest,
                field=field,
                classification="NON_BLOB",
                reason="NON_BLOB_OBJECT",
                declared=declared,
                actual="<not-applicable>",
                path="",
                algorithm=algorithm,
                object_type=object_type,
            )

        try:
            data = git.object_bytes_by_oid(declared)
        except (Incomplete, Violation):
            return ClassifiedFinding(
                manifest=candidate.manifest,
                field=field,
                classification="UNRESOLVED",
                reason="GIT_OBJECT_MISSING",
                declared=declared,
                actual="<not-queried>",
                path="",
                algorithm=algorithm,
                object_type="not_queried",
            )

        actual = git_blob_sha(data)
        classification = (
            "VERIFIED" if actual == declared.lower() else "MISMATCH"
        )
        return ClassifiedFinding(
            manifest=candidate.manifest,
            field=field,
            classification=classification,
            reason=(
                "DIGEST_MATCH"
                if classification == "VERIFIED"
                else "DIGEST_MISMATCH"
            ),
            declared=declared,
            actual=actual,
            path="",
            algorithm=algorithm,
            object_type=object_type,
        )

    if HEX64.fullmatch(declared):
        algorithm = "sha256"
        locator, _locator_reason = _shape_candidate_locator(
            document,
            candidate,
        )
        if not locator:
            return ClassifiedFinding(
                manifest=candidate.manifest,
                field=field,
                classification="UNRESOLVED",
                reason="LOCATOR_MISSING",
                declared=declared,
                actual="<not-queried>",
                path="",
                algorithm=algorithm,
                object_type="not_queried",
            )

        try:
            data = git.object_bytes(commit, locator)
        except Violation:
            return ClassifiedFinding(
                manifest=candidate.manifest,
                field=field,
                classification="PATH_MISSING",
                reason="PATH_ABSENT",
                declared=declared,
                actual="<not-queried>",
                path=locator,
                algorithm=algorithm,
                object_type="not_queried",
            )

        actual = hashlib.sha256(data).hexdigest()
        classification = (
            "VERIFIED" if actual == declared.lower() else "MISMATCH"
        )
        return ClassifiedFinding(
            manifest=candidate.manifest,
            field=field,
            classification=classification,
            reason=(
                "DIGEST_MATCH"
                if classification == "VERIFIED"
                else "DIGEST_MISMATCH"
            ),
            declared=declared,
            actual=actual,
            path=locator,
            algorithm=algorithm,
            object_type="not_queried",
        )

    return None


```

## 段 C：`verify_shape_candidates`（2406–2524 行，全文）

```python
def verify_shape_candidates(
    git: Git,
    commit: str,
    discovery: ShapeDiscoveryResult,
) -> ShapeVerificationResult:
    findings: list[ClassifiedFinding] = []
    diagnostics: list[str] = []
    occurrence_ledger = ShapeOccurrenceLedger()
    sentinel_instances = 0
    sentinel_suppressed_instances = 0
    incomplete = 0
    violations = 0

    for candidate in discovery.candidates:
        if candidate.category == "sentinel":
            sentinel_instances += 1
            base_document = discovery.base_documents.get(candidate.manifest)
            base_value = _shape_value_at_path(
                base_document,
                candidate.field,
            ) if base_document is not None else None
            base_declared = str(base_value) if base_value is not None else ""

            if HEX40.fullmatch(base_declared):
                algorithm = "git"
            elif HEX64.fullmatch(base_declared):
                algorithm = "sha256"
            else:
                sentinel_suppressed_instances += 1
                continue

            finding = ClassifiedFinding(
                manifest=candidate.manifest,
                field=candidate.field,
                classification="UNRESOLVED",
                reason="DECLARED_NOT_VERIFIED",
                declared=base_declared,
                actual="<not-queried>",
                path="",
                algorithm=algorithm,
                object_type="not_queried",
            )
            findings.append(finding)
            occurrence_ledger.add(finding.manifest, finding.field)
            diagnostics.append(finding.render_line())
            violations += 1
            continue

        document = discovery.documents[candidate.manifest]
        try:
            finding = verify_shape_candidate(
                git,
                commit,
                document,
                candidate,
            )
        except Incomplete as exc:
            incomplete += 1
            finding = ClassifiedFinding(
                manifest=candidate.manifest,
                field=candidate.field,
                classification="UNCLASSIFIED",
                reason="GIT_DATA_UNAVAILABLE",
                declared=str(candidate.value),
                actual="<not-queried>",
                path="",
            )
            diagnostics.append(
                f"INCOMPLETE {candidate.manifest} "
                f"field={candidate.field}: {exc}"
            )
        except Violation as exc:
            violations += 1
            finding = ClassifiedFinding(
                manifest=candidate.manifest,
                field=candidate.field,
                classification="UNCLASSIFIED",
                reason="SHAPE_VERIFICATION_VIOLATION",
                declared=str(candidate.value),
                actual="<not-queried>",
                path="",
            )
            diagnostics.append(
                f"VIOLATION {candidate.manifest} "
                f"field={candidate.field}: {exc}"
            )

        if finding is None:
            continue

        findings.append(finding)
        occurrence_ledger.add(
            finding.manifest,
            finding.field,
        )

        if finding.classification != "VERIFIED":
            diagnostics.append(finding.render_line())

        if finding.classification in {
            "MISMATCH",
            "PATH_MISSING",
            "UNRESOLVED",
            "NON_BLOB",
            "UNCLASSIFIED",
        }:
            violations += 1

    return ShapeVerificationResult(
        findings=findings,
        diagnostics=diagnostics,
        occurrence_ledger=occurrence_ledger,
        sentinel_instances=sentinel_instances,
        sentinel_suppressed_instances=sentinel_suppressed_instances,
        incomplete=incomplete,
        violations=violations,
    )


```

## 段 D：摘要打印块（3196–3231 行附近，含 `conservation_occurrences=`）

```python
        if discovery == "shape":
            shape_tally = Tally()
            for finding in shape_result.findings:
                shape_tally.add(finding)

            classified_occurrences = (
                shape_counts["discovered_occurrences"]
                - shape_result.sentinel_suppressed_instances
            )
            print(
                "conservation_occurrences="
                f"candidate_instances={shape_counts['candidate_instances']} "
                f"discovered_occurrences={shape_counts['discovered_occurrences']} "
                f"classified_occurrences={classified_occurrences} "
                f"mapping_hex_instances={shape_counts['mapping_hex_instances']} "
                f"list_scalar_hex_instances={shape_counts['list_scalar_hex_instances']} "
                f"sentinel_instances={shape_result.sentinel_instances} "
                f"sentinel_suppressed_instances={shape_result.sentinel_suppressed_instances} "
                f"malformed_registration_instances={shape_counts['malformed_registration_instances']} "
                "shape_classified="
                f"verified={shape_tally.verified}+"
                f"mismatch={shape_tally.mismatch}+"
                f"path_missing={shape_tally.path_missing}+"
                f"unresolved={shape_tally.unresolved}+"
                f"non_blob={shape_tally.non_blob}+"
                f"unclassified={shape_tally.unclassified}"
            )
            print(
                "shape_occurrence_ledger: "
                + " ".join(shape_result.occurrence_ledger.summary_fields())
            )
```

## 要你落地的

1. `_shape_candidate_locator()` 实现三级顺序：`{base}_path`/`{base}_file` → `path`/`file` → 同 mapping 内唯一 `_path`/`_file` 兄弟键；每级多候选 → `LOCATOR_UNRESOLVED`；全无 → `LOCATOR_MISSING`。有效路径判定按你写的语法规则（非空、不以 `/` 开头、无 `..`、非 URL/URI）。
2. `verify_shape_candidates()` 逐候选记终态：`mapping_hex`/`list_scalar_hex` 必须产出六类之一；`verify_shape_candidate()` 返回 `None` 的非 sentinel 候选 → `UNCLASSIFIED` + `SHAPE_CANDIDATE_NOT_CLASSIFIED`；非 40/64-hex 的非 sentinel 候选 → `UNCLASSIFIED` + `INVALID_DISCOVERED_CANDIDATE`。
3. 输出 `unaccounted_occurrences=<n>`、`shape_conservation_holds=True|False`，并在不成立时打印漏项明细（manifest/field/category/declared）。
4. 摘要行最终形态（追加在 `shape_classified=` 之后）：

```text
... shape_classified=verified=<n>+mismatch=<n>+path_missing=<n>+unresolved=<n>+non_blob=<n>+unclassified=<n> unaccounted_occurrences=<n> shape_conservation_holds=<True|False>
```

只输出 `<<<EDIT n: scripts/ci/check_manifest_blob_pins.py>>>` 块（用 `<<<<<<< SEARCH` / `=======` / `>>>>>>> REPLACE` 或围栏 SEARCH/REPLACE 均可）。不要解释。


<!-- prompt: p2_slice3fix6.md -->

# 三级 locator 生效，守恒已成立；两处收尾

实测（HEAD `90380cdf8`，224 manifest）：

```text
conservation_occurrences=candidate_instances=1937 discovered_occurrences=1276 classified_occurrences=1276 mapping_hex_instances=1182 list_scalar_hex_instances=94 sentinel_instances=0 sentinel_suppressed_instances=0 malformed_registration_instances=0 shape_classified=verified=555+mismatch=1+path_missing=0+unresolved=20+non_blob=697+unclassified=3 unaccounted_occurrences=0 shape_conservation_holds=True
shape_occurrence_ledger: occurrence_ids=1276 duplicate_occurrence_ids=0
```

`555+1+0+20+697+3 = 1276` ✓，`unaccounted_occurrences=0` ✓。

## 收尾 1：3 条 `UNCLASSIFIED(INVALID_DISCOVERED_CANDIDATE)` 是**大写 64-hex**

```text
UNCLASSIFIED field=execution_evidence.pure_rust.stdout_sha256_recorded declared=C18EF5FC121EEB9B486000180F52BAE8385385722A369ADDAB873FCF8716D7B9
UNCLASSIFIED field=execution_evidence.windows_workspace_negative.stdout_sha256_recorded declared=93BCDC26AB0B29CEDBEC56DD11BB735C8050DB18366A3F296B45C699C072C2B2
UNCLASSIFIED field=evidence.pure_rust.stdout_sha256_recorded declared=C18EF5FC121EEB9B486000180F52BAE8385385722A369ADDAB873FCF8716D7B9
```

契约 §6.3：40-hex 与 64-hex 比较均大小写不敏感，“比较前使用 `.lower()`，原始声明值必须保留”。发现模块的 `HEX64` 带 `re.I` 所以能发现，但判定分支用的是本文件里大小写敏感的 `HEX64`/`HEX40`，于是被记成 UNCLASSIFIED。修法：判定用规范化副本，Finding 的 `declared` 保留原文。

## 收尾 2：过滤器正则要跟上新摘要尾

`scripts/ci/filter_manifest_blob_pin_diagnostics.py` 现在只认到 `shape_classified=...`，新增的 `sentinel_suppressed_instances=`、`unaccounted_occurrences=`、`shape_conservation_holds=` 会让该行不被识别。请给正则补丁，同时保留旧形态兼容。

## 段：`verify_shape_candidate` 当前全文

```python
def verify_shape_candidate(
    git: Git,
    commit: str,
    document: Any,
    candidate: Any,
) -> ClassifiedFinding | None:
    declared = str(candidate.value)
    field = candidate.field

    if candidate.category == "sentinel":
        return None

    if HEX40.fullmatch(declared):
        algorithm = "git"
        try:
            object_type = git.object_type(declared)
        except (Incomplete, Violation):
            object_type = None

        if object_type is None:
            return ClassifiedFinding(
                manifest=candidate.manifest,
                field=field,
                classification="UNRESOLVED",
                reason="GIT_OBJECT_MISSING",
                declared=declared,
                actual="<not-queried>",
                path="",
                algorithm=algorithm,
                object_type="not_queried",
            )

        if object_type != "blob":
            return ClassifiedFinding(
                manifest=candidate.manifest,
                field=field,
                classification="NON_BLOB",
                reason="NON_BLOB_OBJECT",
                declared=declared,
                actual="<not-applicable>",
                path="",
                algorithm=algorithm,
                object_type=object_type,
            )

        try:
            data = git.object_bytes_by_oid(declared)
        except (Incomplete, Violation):
            return ClassifiedFinding(
                manifest=candidate.manifest,
                field=field,
                classification="UNRESOLVED",
                reason="GIT_OBJECT_MISSING",
                declared=declared,
                actual="<not-queried>",
                path="",
                algorithm=algorithm,
                object_type="not_queried",
            )

        actual = git_blob_sha(data)
        classification = (
            "VERIFIED" if actual == declared.lower() else "MISMATCH"
        )
        return ClassifiedFinding(
            manifest=candidate.manifest,
            field=field,
            classification=classification,
            reason=(
                "DIGEST_MATCH"
                if classification == "VERIFIED"
                else "DIGEST_MISMATCH"
            ),
            declared=declared,
            actual=actual,
            path="",
            algorithm=algorithm,
            object_type=object_type,
        )

    if HEX64.fullmatch(declared):
        algorithm = "sha256"
        locator, locator_reason = _shape_candidate_locator(
            document,
            candidate,
        )
        if not locator:
            return ClassifiedFinding(
                manifest=candidate.manifest,
                field=field,
                classification="UNRESOLVED",
                reason=locator_reason or "LOCATOR_MISSING",
                declared=declared,
                actual="<not-queried>",
                path="",
                algorithm=algorithm,
                object_type="not_queried",
            )

        try:
            data = git.object_bytes(commit, locator)
        except Violation:
            return ClassifiedFinding(
                manifest=candidate.manifest,
                field=field,
                classification="PATH_MISSING",
                reason="PATH_ABSENT",
                declared=declared,
                actual="<not-queried>",
                path=locator,
                algorithm=algorithm,
                object_type="not_queried",
            )

        actual = hashlib.sha256(data).hexdigest()
        classification = (
            "VERIFIED" if actual == declared.lower() else "MISMATCH"
        )
        return ClassifiedFinding(
            manifest=candidate.manifest,
            field=field,
            classification=classification,
            reason=(
                "DIGEST_MATCH"
                if classification == "VERIFIED"
                else "DIGEST_MISMATCH"
            ),
            declared=declared,
            actual=actual,
            path=locator,
            algorithm=algorithm,
            object_type="not_queried",
        )

    return ClassifiedFinding(
        manifest=candidate.manifest,
        field=field,
        classification="UNCLASSIFIED",
        reason="INVALID_DISCOVERED_CANDIDATE",
        declared=declared,
        actual="<not-queried>",
        path="",
    )


```

## 交付

只给两组 EDIT 块：

1. `scripts/ci/check_manifest_blob_pins.py` —— 大小写规范化（SEARCH 取自上面这段）。
2. `scripts/ci/filter_manifest_blob_pin_diagnostics.py` —— `OCCURRENCE_SUMMARY_RE` 补新尾（SEARCH 用你上一轮自己写的那个版本，逐字节；若不确定就只给新正则整段，我按当前文件替换）。

不要解释。


<!-- prompt: p2_slice3tests.md -->

# 切片 3 测试批（代码已落盘，现在给测试）

4 条 EDIT 已按你的 diff 落盘，`ast.parse` 通过。现在给测试。

## 交付

1. `scripts/ci/test_check_manifest_blob_pins.py` 里为 `ShapeDiscoveryTests` 追加用例（覆盖你上一轮列的 9 条）。SEARCH 用该文件已有的 `ShapeDiscoveryTests` 类末尾真实内容作为锚点——如果你没有该文件当前内容，先只给我**新增的测试方法整段**，并注明插在类内末尾，不要给 SEARCH。
2. `scripts/ci/test_manifest_blob_pin_discovery.py` 若需补 `base_documents` 相关用例，同样只给新增方法整段。

约束：

- 测试必须能离线跑通：用 `unittest`、用临时 Git 仓库（`tempfile` + `git init`），不依赖当前仓库状态。
- 40-hex 用例必须真的构造一个 blob 对象（`git hash-object -w`）与一个 commit 对象，验证 `NON_BLOB` 分支和 `UNRESOLVED(GIT_OBJECT_MISSING)` 分支。
- 64-hex 用例用临时文件 + `hashlib.sha256`，需要 locator 反查（容器里 `path` 兄弟键）。
- sentinel 用例要覆盖 base 为 hex 的退化 → `UNRESOLVED(DECLARED_NOT_VERIFIED)`，以及 base 亦 sentinel → 无 Finding。
- 守恒用例断言 `classified_occurrences == discovered_occurrences - sentinel_suppressed_instances` 且六类之和等于 `classified_occurrences`。

只给代码，不要解释。


<!-- prompt: p2_slice3tests2.md -->

# 测试批 2：既有 shape 用例与契约退出码冲突

`test_check_manifest_blob_pins.py` 里 `ShapeDiscoveryTests.test_shape_discovery_summary_is_self_consistent` 现在失败：

```text
AssertionError: 1 != 0 : ... conservation_occurrences=candidate_instances=3 discovered_occurrences=3 classified_occurrences=3 mapping_hex_instances=1 list_scalar_hex_instances=1 sentinel_instances=1 sentinel_suppressed_instances=0 malformed_registration_instances=0 shape_classified=verified=0+mismatch=0+path_missing=0+unresolved=3+non_blob=0+unclassified=0 unaccounted_occurrences=0 shape_conservation_holds=True
```

契约 §10：存在任何 `MISMATCH`/`PATH_MISSING`/`UNRESOLVED`/`UNCLASSIFIED` 就是 exit 1，即使已入 baseline。该 fixture 有 3 条 `UNRESOLVED`，所以正确期望是 `1`，不是 `0`。

## 交付

1. 该用例的修正版（整段方法体），断言：`code == 1`、守恒行各字段值、`shape_conservation_holds=True`、`unaccounted_occurrences=0`。
2. 你上一轮给的 10 个新用例里，凡是断言 `code == 0` 而 fixture 含 UNRESOLVED/UNCLASSIFIED 的，一并改成 `1`。
3. 新增两个用例：
   - 大写 64-hex（如 `C18EF5...`）必须被识别为 sha256 并产出 `VERIFIED`/`MISMATCH`，不得是 `UNCLASSIFIED`。
   - `--diff-base` 与 `--discovery=shape` 同时出现 → `SystemExit` 且 stderr 含 `cannot be combined`。

只给代码（整段方法，注明插入位置/替换的方法名）。不要解释。


<!-- prompt: p2_slice3tests3.md -->

# 你要的真实内容：`ShapeDiscoveryTests` 全类 + `main()` 的互斥校验

## 1. `scripts/ci/test_check_manifest_blob_pins.py` 中 `ShapeDiscoveryTests`（2328 行到文件末尾，全文）

```python
class ShapeDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        git(self.root, "init", "-q")

    def tearDown(self):
        self.tmp.cleanup()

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

    def test_default_discovery_remains_phase_one(self):
        commit_tree(
            self.root,
            {
                "14-ai-development/work-items/AID-2026-910/manifest.yaml": (
                    "work_item_id: AID-2026-910\n"
                ),
            },
        )

        code, out, err = self.run_gate()

        self.assertEqual(code, 0, out + err)
        self.assertIn(
            "conservation_occurrences=NOT_APPLICABLE_PHASE_ONE",
            out,
        )
        self.assertNotIn("discovered_occurrences=", out)

    def test_shape_discovery_requires_shape_base(self):
        commit_tree(
            self.root,
            {
                "14-ai-development/work-items/AID-2026-911/manifest.yaml": (
                    "work_item_id: AID-2026-911\n"
                ),
            },
        )

        code, out, err = self.run_gate(
            "HEAD",
            "--discovery=shape",
        )

        self.assertEqual(code, 2, out + err)
        self.assertIn(
            "--discovery=shape requires --shape-base",
            err,
        )

    def test_shape_base_requires_shape_discovery(self):
        commit_tree(
            self.root,
            {
                "14-ai-development/work-items/AID-2026-912/manifest.yaml": (
                    "work_item_id: AID-2026-912\n"
                ),
            },
        )

        code, out, err = self.run_gate(
            "HEAD",
            "--shape-base=HEAD",
        )

        self.assertEqual(code, 2, out + err)
        self.assertIn(
            "--shape-base requires --discovery=shape",
            err,
        )

    def test_shape_discovery_summary_is_self_consistent(self):
        first_manifest = (
            "14-ai-development/work-items/AID-2026-913/manifest.yaml"
        )
        second_manifest = (
            "14-ai-development/work-items/AID-2026-914/manifest.yaml"
        )

        base_commit = commit_tree(
            self.root,
            {
                first_manifest: (
                    "work_item_id: AID-2026-913\n"
                    f"shape_probe: {'a' * 40}\n"
                ),
            },
        )

        commit_tree(
            self.root,
            {
                first_manifest: (
                    "work_item_id: AID-2026-913\n"
                    "shape_probe: NOT_VERIFIED\n"
                ),
                second_manifest: (
                    "work_item_id: AID-2026-914\n"
                    f"mapping_probe: {'b' * 64}\n"
                    "list_probe:\n"
                    f"  - {'c' * 40}\n"
                ),
            },
        )

        code, out, err = self.run_gate(
            "HEAD",
            "--discovery=shape",
            f"--shape-base={base_commit}",
        )

        self.assertEqual(code, 0, out + err)

        match = re.search(
            r"^conservation_occurrences="
            r"candidate_instances=(\d+) "
            r"discovered_occurrences=(\d+) "
            r"mapping_hex_instances=(\d+) "
            r"list_scalar_hex_instances=(\d+) "
            r"sentinel_instances=(\d+) "
            r"malformed_registration_instances=(\d+)$",
            out,
            re.MULTILINE,
        )
        self.assertIsNotNone(match, out)

        (
            candidate_instances,
            discovered_occurrences,
            mapping_hex_instances,
            list_scalar_hex_instances,
            sentinel_instances,
            malformed_registration_instances,
        ) = map(int, match.groups())

        self.assertEqual(
            discovered_occurrences,
            mapping_hex_instances
            + list_scalar_hex_instances
            + sentinel_instances,
        )
        self.assertGreaterEqual(sentinel_instances, 1)
        self.assertEqual(malformed_registration_instances, 0)
        self.assertGreaterEqual(
            candidate_instances,
            discovered_occurrences,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)




```

## 2. `scripts/ci/check_manifest_blob_pins.py` 中 `main()` 的互斥校验（3480–3505 行）

```python
    )
    args = parser.parse_args(argv)

    if args.discovery == "shape" and not args.shape_base:
        parser.error("--discovery=shape requires --shape-base")

    if args.discovery == "off" and args.shape_base:
        parser.error("--shape-base requires --discovery=shape")

    if args.diff_base and args.discovery == "shape":
        parser.error(
            "--diff-base cannot be combined with --discovery=shape"
        )

    if args.diff_base and args.allow_missing_ledger:
        parser.error(
            "--diff-base cannot be combined with --allow-missing-ledger: "
            "both base and candidate scans must have complete ledger evidence"
        )

    if args.diff_base and args.allow_legacy_prompt_pairs:
        parser.error(
            "--diff-base cannot be combined with --allow-legacy-prompt-pairs: "
            "the candidate side of a differential scan must stay strict"
        )

```

`--diff-base` + `--discovery=shape` 的 `parser.error` 已经存在，测的是 `argparse` 抛 `SystemExit(2)` 且 stderr 含 `cannot be combined with --discovery=shape`。

## 交付

1. `test_shape_discovery_summary_is_self_consistent` 的替换版（整段方法体，用上面类里已有的 `_make_shape_test_repo` / `run_checker` 等接口；断言 `code == 1` + 逐字段值 + `shape_conservation_holds=True` + `unaccounted_occurrences=0`）。
2. 新增 10 个用例，全部作为该类的新方法整段给出（不写 SEARCH，我按方法顺序追加到类末尾）。
3. 若 `_make_shape_test_repo` 需要扩展（例如造大写 hex、造 commit 对象、造 `blob_pins` 登记），把**替换后的完整 `_make_shape_test_repo`** 也给出。

只给代码，不要解释。


<!-- prompt: p2_slice3tests4.md -->

# 用例跑完：1 error + 1 failure，都是测试自身问题

`Ran 92 tests in 134.475s / FAILED (failures=1, errors=1)`

## error：`test_shape_discovery_result_retains_base_document_per_manifest`（3097 行）

```text
    Git(root),
    ^^^
NameError: name 'Git' is not defined. Did you mean: 'git'?
```

测试文件顶部只有 `import check_manifest_blob_pins as checker`，没有 `Git`。请改用 `checker.Git(root)`（或说明要加的 import）。

## failure：`test_shape_discovery_uppercase_sha256_is_classified`（2548 行）

```text
AssertionError: 'field=execution_evidence.pure_rust.stdout_sha256_recorded' not found in ...
```

原因：主流程只打印**非 VERIFIED** 的 finding（阶段一既有行为，`for finding in classified: if finding.classification != "VERIFIED": print(...)`），所以 VERIFIED 的候选不会有输出行。该断言与既有输出契约冲突。请改为断言 `conservation_occurrences=` 行里 `verified=1`（或该 fixture 的实际值）且 `unclassified=0`，不要依赖 VERIFIED 明细行。

## 该用例当前全文

```python
            r"unresolved=(\d+)\+"
            r"non_blob=(\d+)\+"
            r"unclassified=(\d+) "
            r"unaccounted_occurrences=(\d+) "
            r"shape_conservation_holds=(True|False)$",
            out,
            re.MULTILINE,
        )
        self.assertIsNotNone(match, out)

        values = match.groups()
        self.assertEqual(
            tuple(map(int, values[:15])),
            (
                3,  # candidate_instances
                3,  # discovered_occurrences
                3,  # classified_occurrences
                1,  # mapping_hex_instances
                1,  # list_scalar_hex_instances
                1,  # sentinel_instances
                0,  # sentinel_suppressed_instances
                0,  # malformed_registration_instances
                0,  # verified
                0,  # mismatch
                0,  # path_missing
                3,  # unresolved
                0,  # non_blob
                0,  # unclassified
                0,  # unaccounted_occurrences
            ),
        )
        self.assertEqual(values[15], "True")

        ledger_match = re.search(
            r"^shape_occurrence_ledger: "
            r"occurrence_ids=(\d+) duplicate_occurrence_ids=(\d+)$",
            out,
            re.MULTILINE,
        )
        self.assertIsNotNone(ledger_match, out)
        self.assertEqual(
            tuple(map(int, ledger_match.groups())),
            (3, 0),
        )


    def test_shape_discovery_uppercase_sha256_is_classified(self):
        manifest = (
            "14-ai-development/work-items/AID-2026-915/manifest.yaml"
        )
        blob_path = (
            "14-ai-development/work-items/AID-2026-915/stdout.txt"
        )
        blob_data = b"shape discovery uppercase sha256 fixture\n"
        uppercase_digest = hashlib.sha256(blob_data).hexdigest().upper()

        commit_tree(
            self.root,
            {
                manifest: (
                    "work_item_id: AID-2026-915\n"
                    "execution_evidence:\n"
                    "  pure_rust:\n"
                    f"    stdout_sha256_recorded: {uppercase_digest}\n"
                    "    stdout_path: "
                    "14-ai-development/work-items/AID-2026-915/stdout.txt\n"
                ),
                blob_path: blob_data,
            },
        )

        code, out, err = self.run_gate(
            "HEAD",
            "--discovery=shape",
            "--shape-base=HEAD",
        )

        self.assertEqual(code, 0, out + err)
        self.assertIn(
            "field=execution_evidence.pure_rust.stdout_sha256_recorded",
            out,
        )
        self.assertIn("classification=VERIFIED", out)
        self.assertNotIn("INVALID_DISCOVERED_CANDIDATE", out)
        self.assertNotIn("SHAPE_CANDIDATE_NOT_CLASSIFIED", out)
        self.assertIn("unaccounted_occurrences=0", out)
        self.assertIn("shape_conservation_holds=True", out)

```

## 交付

只给这两处的修正版（整段方法体），不要解释。
