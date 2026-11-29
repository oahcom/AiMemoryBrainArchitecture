---
document_metadata:
  domain: ai-development
  role: work-record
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
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-351/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Prompt snapshot is an authoring reference. Exact transmission provenance has not been independently verified."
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
    canonical_scope: "Corrective instructions for AID-2026-351: test reachability wiring for the new self-tests."
    canonical_scope_id: "ai-development/aid-2026-351-prompt-v2"
    canonical_scope_keywords:
      - "AID-2026-351"
      - "prompt"
      - "test reachability"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

三件事。

# 1. 第二个失败是我的测试写错了，不是实现错了

当前实现：

```python
resolved = posixpath.normpath(posixpath.join(posixpath.dirname(source_path), target))
if resolved == ".." or resolved.startswith("../"):
    return resolved
```

对 `source_path="a/b/source.md"`, `raw_target="../../outside.md"`：
`a/b/../../outside.md` → `outside.md`。这是**正确**的规范化：`a/b` 上溯两级正好是仓库根，所以目标落在仓库根的 `outside.md`，没有逃出仓库。

测试断言 `== "../outside.md"` 是错的。请改测试：把目标改成 `../../../outside.md`，期望 `../outside.md`（这时确实逃出仓库根一级）；或者保留 `../../outside.md` 并把期望改成 `outside.md`。二选一，但要让测试真正验证"逃出仓库根时保留 `..` 前缀"这件事。

# 2. 这个新测试文件没被任何 workflow 执行，required 门禁会红

仓库有 `scripts/ci/check_test_reachability.py`：新增的 `test_*.py` 必须被某个 workflow 的 `run:` 引用或落在 `unittest discover` 根下，否则 `Repository hygiene (hard gate)` 直接失败。

需要在两个既有 workflow 里各加一行，把新测试接上。当前上下文：

`.github/workflows/bilingual-docs.yml:29-35`

```yaml
      - name: Self-check changed-path fail-closed behavior
        run: python3 scripts/test_check_bilingual_docs.py

      # Builds fixture repositories under a temporary ROOT, so it must run
      # before the real gate below and does not read this checkout's index.
      - name: Self-check the pairing and root-departure rules
        run: python3 -m unittest scripts.governance.evidence.test_gate_normative_roots
```

`.github/workflows/repository-hygiene.yml:213-219`

```yaml
      # Run from this directory because test_check_traceability imports its checker by bare name.
      - name: Self-check the traceability gate
        shell: bash
        run: |
          set -euo pipefail
          cd scripts
          python3 -m unittest test_check_traceability
```

要求：

- `scripts/test_check_bilingual_docs_outside_root.py` 接进 `bilingual-docs.yml`（它 import 同级模块，需 `cd scripts` 或用 `python3 -m unittest`；请选一个在该文件里不会踩 import 路径的写法，并在注释里说明为什么）；
- `scripts/test_check_traceability_sanitize.py` 接进 `repository-hygiene.yml` 那个 step（它用 `importlib.util.spec_from_file_location` 按 `Path(__file__).with_name(...)` 加载，不受 cwd 影响，但 `cd scripts` 之后仍可跑）；
- 不要新增 workflow 文件，不要改其它 step。

# 3. 输出

只输出编辑块：

- `===FILE: scripts/ci/test_check_markdown_link_integrity.py|REPLACE===`（第 1 项的测试修正）
- `===FILE: .github/workflows/bilingual-docs.yml|REPLACE===`
- `===FILE: .github/workflows/repository-hygiene.yml|REPLACE===`

`OLD` 必须逐字可匹配上面给出的上下文。不要输出计划。
