你是本次改动的唯一作者。我负责机械落盘与跑命令，不自行改写你的代码。请给我可直接替换文件的完整内容（不是 diff 说明），用标记块分隔。

## 背景（已实测事实，2026-12-03，Windows，仓库 D:\\code\\_wt\\s12）

门禁脚本 `scripts/ci/check_fence_issuer.py` 的目的：只允许 D 签发 Fence generation / commit cursor；crates 里出现「本地铸造」形状即失败。

实测复现输出（干净 main，commit bc0ff0a742）：
`
Fence/Cursor gate PASSED: scanned 212 Rust files; 0 allowlist occurrence(s) applied.
EXIT=0
`

**重要的实测校正**：计划书以为 allowlist 里还有 5 条 / 7 次 #2372 遗留条目（lib.rs 的 max_plus_one_fence=1、max_plus_one_commit=2、next_fence_sequence_definition=1、next_fence_sequence_call=2；forget.rs 的 next_fence_sequence_call=1）。**实际读文件后：这些条目已被 PR #2413（commit 512fa83aa1）清空，现在 `ALLOWLIST = ()`**。所以「删死条目」这一步在当前 main 上是空操作，不要假装删了东西。

**但真实缺陷仍然存在**：脚本对 allowlist 只做单向消费——条目存在但命中 0 次时没有任何提示，只打印 `0 allowlist occurrence(s) applied` 并 exit 0。这正是「给同形状回归预留额度」的机制：某天有人为了过门禁往 ALLOWLIST 塞一条 `expected_count: 2`，之后那两处铸造被删掉，条目就永远静静躺着，此后该文件该形状的前 2 次回归门禁完全看不见。门禁必须能自己发现自己带了死条目。

## 你要交的东西（两处文件）

### A. `scripts/ci/check_fence_issuer.py`
1. 保持 `ALLOWLIST` 为空元组（现在是空的，保持空）。把模块 docstring 里「The temporary allowlist records known #2372 legacy debt...」这段 #2372 时代的话改成当下语义：allowlist 默认必须为空；任何条目都会在被命中 0 次时失败关闭。
2. `build_allowlist_index()` 里 `entry.get(tracked_by) != #2372` 这条硬编码也要去掉（#2372 已合并，要求每个条目都声称 #2372 跟踪是过时的），改成只要求 `reason` 非空 + shape 合法 + expected_count >= 1。若你觉得保留 tracked_by 可选校验更稳，可以要求 tracked_by 为非空字符串，但不要硬编码 #2372。
3. **新增 stale-entry 失败关闭**：扫描结束后，对每条 allowlist 条目检查它的实际命中次数；命中为 0 的条目必须让门禁失败。失败输出要能让人一眼看懂，例如：
   `
   scripts/ci/check_fence_issuer.py: stale allowlist entry: crates/x/src/lib.rs:max_plus_one_fence (expected 2, found 0); delete the entry — 已失效的 allowlist 条目必须删除
   `
   然后 exit 1，并且汇总行要说明失效条目数（例如 `1 stale allowlist entry(ies) must be deleted`）。注意：stale 检查必须与「未登记命中」检查并存——两类错误都列出，不要先 return。
4. exit code 语义保持不变：0 通过、1 门禁失败、2 配置错误（RuntimeError/ValueError）。
5. 允许我在测试里进程内注入 allowlist：`scan()` 通过模块级 `ALLOWLIST` 读取，测试用 monkeypatch 替换模块属性即可（现在是这个行为，请保持，不要改成读命令行参数或环境变量——YAGNI）。
6. `self_test()` 那套内部不变，别删任何现有检测形状。

### B. `scripts/ci/test_check_fence_issuer.py`
现有 12 个 test 一个都不能少、不能改语义。追加且仅追加两个：
- ① 一条命中 0 次的 allowlist 条目 ⇒ main() 返回 1（进程内 monkeypatch ALLOWLIST 指向一个存在的 fixture 文件里的形状，但 fixture 里没有该形状；断言 stderr/stdout 里有 stale 字样与 exit code 1）。注意 subprocess 跑的 gate 读不到 monkeypatch，所以这一例必须进程内调用 `main()`（可以 monkeypatch `sys.argv` 或用 `main` 接受 root 的方式——你自己选最干净的，但别给生产代码加测试专用参数）。
- ② 无 allowlist 且无命中 ⇒ main() 返回 0。

其它约束：
- Python 3.12，`from __future__ import annotations`，纯 stdlib，不加依赖。
- 不要新增文件、不要新增 CLI 参数、不要引入 dataclass/抽象层。行数尽量少。
- 输出必须是**两个完整的文件正文**，用如下标记包裹（标记行必须独占一行、与原文字节一致）：
  `
  @@BEGIN scripts/ci/check_fence_issuer.py@@
  ...
  @@END scripts/ci/check_fence_issuer.py@@
  @@BEGIN scripts/ci/test_check_fence_issuer.py@@
  ...
  @@END scripts/ci/test_check_fence_issuer.py@@
  `
- 正文之外最多写 5 行说明（stale 断言实现方式一句话）。

## 现有文件全文

=== FILE: scripts/ci/check_fence_issuer.py ===
#!/usr/bin/env python3
"""Enforce the D-only Fence/Cursor issuance invariant.

D is the sole issuer of authoritative Fence generations and commit cursors.
Storage crates may accept and persist D-issued values, but must not mint
fence_sequence, commit_sequence, d_fence_generation, or d_commit_cursor.

The gate detects SQL MAX(...)+1 issuance, sequence increments, and local
sequence-generator definitions/calls. SQL detection deliberately preserves
string contents because Rust SQL statements commonly occur in string literals.
It requires an SQL verb and excludes comments and diagnostic/assertion macros.

Read-only MAX queries, MAX(a,b) comparisons, prose assertions, tests
directories, #[cfg(test)] modules, and #[test] functions are exempt.

The temporary allowlist records known #2372 legacy debt by file, shape,
and expected occurrence count, never by line number.

IMPORTANT: Delete ALL #2372 allowlist entries when #2372 lands. Otherwise
this gate becomes ineffective as a defense against local issuance.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any


# #2372 已落地，所有 #2372 allowlist 条目均已删除，防止本地签发重新获准。
ALLOWLIST: tuple[dict[str, Any], ...] = ()

SQL_VERB = re.compile(
    r"\b(?:SELECT|INSERT|UPDATE|REPLACE|VALUES)\b",
    re.IGNORECASE,
)

ASSERTION_MACRO = re.compile(
    r"\b(?:assert|assert_eq|assert_ne|debug_assert|"
    r"debug_assert_eq|debug_assert_ne|panic)\s*!",
)

MAX_PLUS_ONE: dict[str, re.Pattern[str]] = {
    "max_plus_one_fence": re.compile(
        r"\bMAX\s*\(\s*fence_sequence\s*\)"
        r"[^;\n]*?\+\s*1\b",
        re.IGNORECASE,
    ),
    "max_plus_one_commit": re.compile(
        r"\bMAX\s*\(\s*commit_sequence\s*\)"
        r"[^;\n]*?\+\s*1\b",
        re.IGNORECASE,
    ),
    "max_plus_one_d_fence": re.compile(
        r"\bMAX\s*\(\s*d_fence_generation\s*\)"
        r"[^;\n]*?\+\s*1\b",
        re.IGNORECASE,
    ),
    "max_plus_one_d_cursor": re.compile(
        r"\bMAX\s*\(\s*d_commit_cursor\s*\)"
        r"[^;\n]*?\+\s*1\b",
        re.IGNORECASE,
    ),
}

INCREMENT_PATTERNS: dict[str, re.Pattern[str]] = {
    "fence_sequence_increment": re.compile(
        r"\bfence_sequence\s*\+\s*1\b",
        re.IGNORECASE,
    ),
    "commit_sequence_increment": re.compile(
        r"\bcommit_sequence\s*\+\s*1\b",
        re.IGNORECASE,
    ),
    "d_fence_generation_increment": re.compile(
        r"\bd_fence_generation\s*\+\s*1\b",
        re.IGNORECASE,
    ),
    "d_commit_cursor_increment": re.compile(
        r"\bd_commit_cursor\s*\+\s*1\b",
        re.IGNORECASE,
    ),
}

GENERATOR_DEFINITIONS: dict[str, re.Pattern[str]] = {
    "next_fence_sequence_definition": re.compile(
        r"\bfn\s+next_fence_sequence\s*\("
    ),
    "next_seq_definition": re.compile(
        r"\bfn\s+next_seq\s*\("
    ),
}

GENERATOR_CALLS: dict[str, re.Pattern[str]] = {
    "next_fence_sequence_call": re.compile(
        r"(?:(?:Self|self)::\s*)?next_fence_sequence\s*\("
    ),
    "next_seq_call": re.compile(
        r"(?:(?:Self|self)::\s*)?next_seq\s*\("
    ),
}


def strip_line_comment(line: str) -> str:
    """Remove // comments while preserving all string contents."""
    in_string = False
    escaped = False
    index = 0

    while index < len(line):
        char = line[index]

        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue

        if char == '"':
            in_string = True
            index += 1
            continue

        if char == "/" and index + 1 < len(line):
            if line[index + 1] == "/":
                return line[:index]

        index += 1

    return line


def strip_strings_and_comments(line: str) -> str:
    """Mask ordinary strings and comments for Rust structural checks."""
    line = strip_line_comment(line)
    return re.sub(r'"(?:\\.|[^"\\])*"', '""', line)


def find_matching_brace(
    lines: list[str],
    opening_line: int,
    opening_column: int,
) -> int:
    """Find the matching closing brace of a Rust block."""
    depth = 0

    for index in range(opening_line, len(lines)):
        cleaned = strip_strings_and_comments(lines[index])
        start = opening_column if index == opening_line else 0

        for char in cleaned[start:]:
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    return index

    return len(lines) - 1


def find_block_end(
    lines: list[str],
    start_line: int,
) -> int:
    """Find the end of a function or module body."""
    for index in range(start_line, len(lines)):
        cleaned = strip_strings_and_comments(lines[index])
        opening = cleaned.find("{")
        if opening >= 0:
            return find_matching_brace(lines, index, opening)

    return len(lines) - 1


def exempt_lines(relative_path: str, lines: list[str]) -> set[int]:
    """Return zero-based lines exempted as test code."""
    if "/tests/" in f"/{relative_path}/":
        return set(range(len(lines)))

    exempt: set[int] = set()
    index = 0

    while index < len(lines):
        stripped = lines[index].strip()

        if re.search(r"#\[\s*cfg\s*\(\s*test\s*\)\s*\]", stripped):
            exempt.add(index)

            # #[cfg(test)] use ...;
            if re.search(r"\buse\b", stripped):
                index += 1
                continue

            # Find a following mod tests declaration.
            mod_index = index if re.search(
                r"\bmod\s+tests\b", stripped
            ) else -1

            if mod_index < 0:
                for candidate in range(index + 1, min(index + 10, len(lines))):
                    candidate_text = strip_line_comment(
                        lines[candidate]
                    )
                    if re.search(r"\bmod\s+tests\b", candidate_text):
                        mod_index = candidate
                        break
                    if ";" in candidate_text:
                        break

            if mod_index >= 0:
                exempt.update(range(index, mod_index + 1))
                closing = find_block_end(lines, mod_index)
                exempt.update(range(mod_index, closing + 1))
                index = closing + 1
                continue

        if re.search(
            r"#\[\s*(?:tokio::)?test\s*\]",
            stripped,
        ):
            exempt.add(index)
            function_index = index + 1

            while function_index < len(lines):
                exempt.add(function_index)
                if re.search(
                    r"\bfn\s+\w+\s*(?:<[^>]*>)?\s*\(",
                    lines[function_index],
                ):
                    break
                function_index += 1

            if function_index < len(lines):
                closing = find_block_end(lines, function_index)
                exempt.update(range(index, closing + 1))
                index = closing + 1
                continue

        index += 1

    return exempt


def detect_shapes(
    relative_path: str,
    source: str,
) -> list[tuple[int, str]]:
    """Detect issuance patterns, returning one-based line numbers."""
    lines = source.splitlines()
    exempt = exempt_lines(relative_path, lines)
    findings: list[tuple[int, str]] = []

    for index, original in enumerate(lines):
        if index in exempt:
            continue

        # SQL inspection intentionally uses the original line with only
        # // comments removed. Do not remove string contents here.
        sql_line = strip_line_comment(original)

        # Assertion and diagnostic messages are not issuance operations.
        is_assertion = bool(ASSERTION_MACRO.search(sql_line))

        if not is_assertion and SQL_VERB.search(sql_line):
            for shape, pattern in MAX_PLUS_ONE.items():
                if pattern.search(sql_line):
                    findings.append((index + 1, shape))

        # Rust expression checks use code with string literals masked.
        code_line = strip_strings_and_comments(original)

        for shape, pattern in GENERATOR_DEFINITIONS.items():
            if pattern.search(code_line):
                findings.append((index + 1, shape))

        for shape, pattern in GENERATOR_CALLS.items():
            # A function definition must never consume a call allowance.
            if re.search(r"\bfn\s+", code_line):
                continue
            if pattern.search(code_line):
                findings.append((index + 1, shape))

        for shape, pattern in INCREMENT_PATTERNS.items():
            if pattern.search(code_line):
                findings.append((index + 1, shape))

    return sorted(findings)


def build_allowlist_index() -> dict[tuple[str, str], dict[str, Any]]:
    """Validate and index file/shape occurrence allowances."""
    result: dict[tuple[str, str], dict[str, Any]] = {}

    known_shapes = (
        set(MAX_PLUS_ONE)
        | set(INCREMENT_PATTERNS)
        | set(GENERATOR_DEFINITIONS)
        | set(GENERATOR_CALLS)
    )

    for entry in ALLOWLIST:
        key = (entry["file"], entry["shape"])

        if key in result:
            raise ValueError(f"duplicate allowlist entry: {key}")

        if entry["shape"] not in known_shapes:
            raise ValueError(f"unknown allowlist shape: {entry['shape']}")

        if entry["expected_count"] < 1:
            raise ValueError(f"invalid expected_count: {key}")

        if entry.get("tracked_by") != "#2372":
            raise ValueError(f"missing #2372 tracking: {key}")

        if not entry.get("reason"):
            raise ValueError(f"missing allowlist reason: {key}")

        result[key] = entry

    return result


def scan(root: Path) -> tuple[list[str], int, int]:
    """Scan Rust files and enforce the occurrence-count allowlist."""
    allowlist = build_allowlist_index()
    files = sorted(root.glob("crates/**/*.rs"))

    counts: dict[tuple[str, str], list[int]] = {}

    for path in files:
        relative = path.relative_to(root).as_posix()

        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise RuntimeError(
                f"cannot read {relative}: {exc}"
            ) from exc

        for line, shape in detect_shapes(relative, source):
            counts.setdefault((relative, shape), []).append(line)

    errors: list[str] = []
    effective = 0

    for key in sorted(counts):
        occurrences = sorted(counts[key])
        entry = allowlist.get(key)

        if entry is None:
            for line in occurrences:
                errors.append(f"{key[0]}:{line}: {key[1]}")
            continue

        expected = entry["expected_count"]
        effective += min(len(occurrences), expected)

        # Additional occurrences are new issuance, even when the file
        # and shape already have a legacy allowlist entry.
        for line in occurrences[expected:]:
            errors.append(f"{key[0]}:{line}: {key[1]}")

    return sorted(errors), len(files), effective


def self_test() -> bool:
    """Test detector invariants, including Rust-wrapped single-line SQL."""
    tests: tuple[tuple[str, str], ...] = (
        (
            'let sql = "SELECT COALESCE(MAX(fence_sequence), 0) + 1 '
            'FROM canonical_forget_fences";',
            "max_plus_one_fence",
        ),
        (
            'let sql = "SELECT COALESCE(MAX(commit_sequence), 0) + 1 '
            'FROM commit_log";',
            "max_plus_one_commit",
        ),
        (
            'let sql = "SELECT MAX(d_fence_generation) + 1 FROM fences";',
            "max_plus_one_d_fence",
        ),
        (
            'let sql = "SELECT MAX(d_commit_cursor) + 1 FROM cursors";',
            "max_plus_one_d_cursor",
        ),
    )

    for source_line, expected_shape in tests:
        findings = detect_shapes(
            "crates/example/src/lib.rs",
            f"fn issue() {{ {source_line} }}",
        )
        if (1, expected_shape) not in findings:
            return False

    negative_cases = (
        # Read-only MAX.
        'let sql = "SELECT COALESCE(MAX(fence_sequence), 0) FROM fences";',
        # UPSERT two-argument MAX.
        'let sql = "UPDATE tasks SET fence_sequence = '
        'MAX(tasks.fence_sequence, excluded.fence_sequence)";',
        # Assertion text must not be considered SQL issuance.
        'assert!("legacy MAX(fence_sequence) + 1");',
        # Line comment must not be considered SQL issuance.
        '// SELECT COALESCE(MAX(fence_sequence), 0) + 1',
    )

    for source_line in negative_cases:
        findings = detect_shapes(
            "crates/example/src/lib.rs",
            source_line,
        )
        if any(shape.startswith("max_plus_one") for _, shape in findings):
            return False

    definition = detect_shapes(
        "crates/example/src/lib.rs",
        "fn next_fence_sequence() {}",
    )
    if definition != [(1, "next_fence_sequence_definition")]:
        return False

    call = detect_shapes(
        "crates/example/src/lib.rs",
        "Self::next_fence_sequence(&tx)?;",
    )
    if call != [(1, "next_fence_sequence_call")]:
        return False

    return True


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check D-only Fence/Cursor issuance."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="repository or fixture root",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="test internal detector invariants",
    )

    args = parser.parse_args()

    if args.self_test:
        if not self_test():
            print("Fence/Cursor self-test FAILED", file=sys.stderr)
            return 1
        print("Fence/Cursor self-test PASSED")
        return 0

    try:
        errors, file_count, effective = scan(args.root.resolve())
    except (RuntimeError, ValueError) as exc:
        print(f"Fence/Cursor gate ERROR: {exc}", file=sys.stderr)
        return 2

    for error in errors:
        print(error)

    if errors:
        print(
            f"Fence/Cursor gate FAILED: {len(errors)} unregistered "
            f"issuance occurrence(s); scanned {file_count} Rust files; "
            f"{effective} allowlist occurrence(s) applied."
        )
        return 1

    print(
        f"Fence/Cursor gate PASSED: scanned {file_count} Rust files; "
        f"{effective} allowlist occurrence(s) applied."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

=== FILE: scripts/ci/test_check_fence_issuer.py ===
#!/usr/bin/env python3
"""Regression tests for the D-only Fence/Cursor issuance gate."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest


SCRIPT = Path(__file__).with_name("check_fence_issuer.py")
sys.path.insert(0, str(SCRIPT.parent))

from check_fence_issuer import detect_shapes, self_test  # noqa: E402


def run_gate(
    root: Path,
    *arguments: str,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--root",
            str(root),
            *arguments,
        ],
        capture_output=True,
        text=True,
        check=False,
    )


def write_fixture(
    root: Path,
    relative: str,
    content: str,
) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def test_readonly_max_upsert_assertion_and_comments(
    tmp_path: Path,
) -> None:
    write_fixture(
        tmp_path,
        "crates/example/src/lib.rs",
        """
fn read_watermark() {
    let sql = "SELECT COALESCE(MAX(fence_sequence), 0) FROM fences";
}

fn upsert() {
    let sql = "UPDATE tasks SET fence_sequence = MAX(tasks.fence_sequence, excluded.fence_sequence)";
}

fn assertion() {
    assert!("SELECT MAX(fence_sequence) + 1 must never happen");
    assert_eq!(value, "SELECT MAX(commit_sequence) + 1");
}

// SELECT COALESCE(MAX(fence_sequence), 0) + 1 FROM fences
""",
    )

    result = run_gate(tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "PASSED" in result.stdout
    assert "0 allowlist occurrence(s) applied" in result.stdout


def test_cfg_test_module_and_increment_are_exempt(
    tmp_path: Path,
) -> None:
    write_fixture(
        tmp_path,
        "crates/example/src/lib.rs",
        """
#[cfg(test)]
mod tests {
    fn fake_storage() {
        self.next_fence_sequence += 1;
        let sql = "SELECT COALESCE(MAX(fence_sequence), 0) + 1 FROM fences";
    }
}

fn production() {
    let sql = "SELECT COALESCE(MAX(fence_sequence), 0) FROM fences";
}
""",
    )

    result = run_gate(tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr


def test_cfg_test_single_line_use_is_exempt(
    tmp_path: Path,
) -> None:
    write_fixture(
        tmp_path,
        "crates/example/src/lib.rs",
        """
#[cfg(test)] use crate::next_fence_sequence;

fn production() {
    let sql = "SELECT COALESCE(MAX(fence_sequence), 0) FROM fences";
}
""",
    )

    result = run_gate(tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr


def test_tests_directory_is_exempt(tmp_path: Path) -> None:
    write_fixture(
        tmp_path,
        "crates/example/tests/issuance.rs",
        """
fn test_helper() {
    let sql = "SELECT COALESCE(MAX(fence_sequence), 0) + 1 FROM fences";
}
""",
    )

    result = run_gate(tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr


def test_new_single_line_sql_issuer_fails(
    tmp_path: Path,
) -> None:
    relative = "crates/example/src/new_issuer.rs"

    write_fixture(
        tmp_path,
        relative,
        """
fn issue() {
    let sql = "SELECT COALESCE(MAX(fence_sequence), 0) + 1 FROM fences";
}
""",
    )

    result = run_gate(tmp_path)

    assert result.returncode == 1
    assert f"{relative}:3: max_plus_one_fence" in result.stdout


def test_real_query_row_single_line_regression(
    tmp_path: Path,
) -> None:
    relative = "crates/example/src/query.rs"

    write_fixture(
        tmp_path,
        relative,
        """
fn f() { let _ = conn.query_row("SELECT COALESCE(MAX(commit_sequence), 0) + 1 FROM commit_log", [], |r| r.get(0)); }
""",
    )

    result = run_gate(tmp_path)

    assert result.returncode == 1
    assert f"{relative}:2: max_plus_one_commit" in result.stdout


def test_multiline_sql_is_detected(
    tmp_path: Path,
) -> None:
    relative = "crates/example/src/multiline.rs"

    write_fixture(
        tmp_path,
        relative,
        """
fn issue() {
    let sql = "SELECT COALESCE(MAX(fence_sequence), 0) + 1
        FROM canonical_forget_fences";
}
""",
    )

    result = run_gate(tmp_path)

    assert result.returncode == 1
    assert f"{relative}:3: max_plus_one_fence" in result.stdout


def test_same_file_same_shape_count_increase_fails(
    tmp_path: Path,
) -> None:
    relative = "crates/memory-storage-sqlite/src/lib.rs"

    path = write_fixture(
        tmp_path,
        relative,
        """
fn first() {
    let sql = "SELECT COALESCE(MAX(fence_sequence), 0) + 1 FROM fences";
}
""",
    )

    result = run_gate(tmp_path)

    assert result.returncode == 1
    assert f"{relative}:3: max_plus_one_fence" in result.stdout


def test_definition_is_not_counted_as_call() -> None:
    findings = detect_shapes(
        "crates/example/src/lib.rs",
        "fn next_fence_sequence() {}",
    )

    assert findings == [
        (1, "next_fence_sequence_definition"),
    ]


def test_call_is_detected_without_definition_false_positive() -> None:
    findings = detect_shapes(
        "crates/example/src/lib.rs",
        "Self::next_fence_sequence(&tx)?;",
    )

    assert findings == [
        (1, "next_fence_sequence_call"),
    ]


def test_assertion_and_diagnostic_macros_are_exempt() -> None:
    lines = (
        'assert!("SELECT MAX(fence_sequence) + 1");\n'
        'assert_eq!(value, "SELECT MAX(commit_sequence) + 1");\n'
        'assert_ne!(value, "SELECT MAX(d_commit_cursor) + 1");\n'
        'debug_assert!("SELECT MAX(d_fence_generation) + 1");\n'
        'panic!("SELECT MAX(fence_sequence) + 1");\n'
    )

    findings = detect_shapes(
        "crates/example/src/lib.rs",
        lines,
    )

    assert not any(
        shape.startswith("max_plus_one")
        for _, shape in findings
    )


def test_self_test_checks_rust_wrapped_sql() -> None:
    assert self_test()

    result = run_gate(Path.cwd(), "--self-test")

    assert result.returncode == 0
    assert "Fence/Cursor self-test PASSED" in result.stdout


@pytest.fixture
def isolated_root(tmp_path: Path) -> Path:
    return tmp_path

