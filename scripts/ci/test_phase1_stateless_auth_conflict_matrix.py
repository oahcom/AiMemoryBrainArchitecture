#!/usr/bin/env python3
"""Machine-checkable conflict-regression validator for Issue #3229."""

from __future__ import annotations

import hashlib
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

ADR_PATHS = (
    REPO_ROOT / "09-security-governance/phase1-stateless-authorization-ruling-and-adr.md",
    REPO_ROOT / "docs/en/09-security-governance/phase1-stateless-authorization-ruling-and-adr.md",
    REPO_ROOT / "docs/zh-CN/09-security-governance/phase1-stateless-authorization-ruling-and-adr.md",
)

POLICY_PATHS = (
    REPO_ROOT / "09-security-governance/scope-and-revocation-policy.md",
    REPO_ROOT / "docs/en/09-security-governance/scope-and-revocation-policy.md",
    REPO_ROOT / "docs/zh-CN/09-security-governance/scope-and-revocation-policy.md",
)

AUTH_CONTRACT_PATHS = (
    REPO_ROOT / "09-security-governance/principal-actor-and-authorization-contract.md",
    REPO_ROOT / "docs/en/09-security-governance/principal-actor-and-authorization-contract.md",
    REPO_ROOT / "docs/zh-CN/09-security-governance/principal-actor-and-authorization-contract.md",
)

README_PATHS = (
    REPO_ROOT / "09-security-governance/README.md",
    REPO_ROOT / "docs/en/09-security-governance/README.md",
    REPO_ROOT / "docs/zh-CN/09-security-governance/README.md",
)

ADR_REF = "09-security-governance/phase1-stateless-authorization-ruling-and-adr.md"
PR3237_MERGE_COMMIT = "031ffbe8eef3fea8a19d94fbb8be7f249b9c6f13"
PR3237_MERGE_BRANCH = "release/2026-12-09"

STALE_ADR_CONTRADICTION_PATTERNS = (
    r"#3054\s*[\(（]OPEN[\)）]",
    r"until\s+PR\s+#3054\s+merges",
    r"在\s*PR\s*#3054\s*合入",
    r"On the current\s+`release/2026-12-10`",
    r"在当前\s*`release/2026-12-10`",
    r"Until the blocking synchronization in Section 6 completes",
    r"在第\s*6\s*节阻断性同步完成前",
    r"PR\s*`?#3237`?\s*is\s+already\s+merged\s+on\s+`?release/2026-12-13`?",
    r"PR\s*`?#3237`?\s*已合入\s*`?release/2026-12-13`?",
    r"§14,\s*line\s+291",
    r"§14，`291`\s*行",
    r"§4\.1,\s*lines?\s+134",
    r"§4\.1，`134",
    r"§4\.2,\s*line\s+141",
    r"§4\.2，`141`\s*行",
    r"§12,\s*lines?\s+279",
    r"§12，`279",
    r"§14,\s*lines?\s+293",
    r"§14，`293",
    r"§15,\s*line\s+301",
    r"§15，`301`\s*行",
)

STATELESS_GATE_TOKENS = (
    "Phase 1 Stateless Authorization Gate (DECIDED)",
    "Phase 1 无状态授权门禁（DECIDED）",
)

# Structured per-row contract for Negative Boundary Matrix N1-N9 (EN + ZH).
# Each entry maps case_id -> (precondition_re, violation_re, transition_exact, result_re).
NEGATIVE_MATRIX_SPEC: dict[str, tuple[str, str, str, str]] = {
    "N1": (
        r"VALIDATED",
        r"(?:reuse.*allow|复用.*allow)",
        "UNBOUND -> REJECTED",
        r"AUTHORIZATION_INDETERMINATE.*(?:no cache read|不读缓存)",
    ),
    "N2": (
        r"Phase 1",
        r"Decision Cache.*Decision Lease",
        "UNBOUND -> REJECTED",
        r"(?:Configuration rejected|配置拒绝).*(?:no implicit fallback|不允许隐式回退)",
    ),
    "N3": (
        r"(?:older or mismatched epoch|旧版或不匹配\s*epoch)",
        r"PermissionEpoch.*(?:advanced|推进)",
        "UNBOUND -> REJECTED",
        r"PERMISSION_EPOCH_STALE",
    ),
    "N4": (
        r"(?:authorization evaluation|授权评估)",
        r"D Fence.*(?:missing|stale|unverifiable|缺失|陈旧|不可验证)",
        "UNBOUND -> REJECTED",
        r"AUTHORIZATION_INDETERMINATE",
    ),
    "N5": (
        r"(?:unreachable|partitioned|不可达|网络分区)",
        r"(?:offline lease|bounded-stale|离线租约|有界陈旧)",
        "UNBOUND -> REJECTED",
        r"POLICY_UNAVAILABLE.*(?:offline lease forbidden|禁止离线租约)",
    ),
    "N6": (
        r"(?:another tuple|另一元组)",
        r"(?:Principal|principal).*tenant.*audience.*action.*scope",
        "UNBOUND -> REJECTED",
        r"SCOPE_MISMATCH",
    ),
    "N7": (
        r"(?:proof envelope|证明信封)",
        r"(?:nonce|request-ID).*(?:first-use|duplicate|reused|首次使用|重复|复用)",
        "UNBOUND -> REJECTED",
        r"AUTHORIZATION_INDETERMINATE.*(?:replay rejected|拒绝重放)",
    ),
    "N8": (
        r"(?:principal/action|retry|重试)",
        r"VALIDATED.*(?:new request|新请求)",
        "UNBOUND -> REJECTED",
        r"AUTHORIZATION_INDETERMINATE.*(?:no cross-request decision reuse|禁止跨请求复用决策)",
    ),
    "N9": (
        r"VALIDATED",
        r"(?:revoked.*PermissionEpoch.*(?:commit|disclosure)|(?:提交|披露).*撤销.*PermissionEpoch)",
        "VALIDATED -> REJECTED",
        r"PERMISSION_EPOCH_STALE.*POLICY_UNAVAILABLE.*(?:zero protected commit or disclosure|零提交/零披露)",
    ),
}

ADR_PHASE1_PROHIBITION_PATTERNS: tuple[tuple[str, str], ...] = (
    (
        "cross-request authorization caching prohibition",
        r"(?:MUST NOT\s+silently cache an authorization result across requests|"
        r"MUST NOT\s+跨请求静默缓存授权结果)",
    ),
    (
        "offline decision lease prohibition",
        r"(?:MUST NOT\s+issue or accept an offline lease|"
        r"MUST NOT\s+为新的受保护请求签发或接受离线租约)",
    ),
    (
        "bounded-stale / prior allow / lease reuse prohibition",
        r"(?:prohibits reusing a prior allow decision,\s*signed decision lease,\s*offline bounded-stale authorization result|"
        r"严禁复用先前\s*allow\s*决策、签名决策租约、离线有界陈旧授权结果)",
    ),
    (
        "conflict matrix fail-closed prohibition",
        r"(?:Decision Cache,\s*Decision Lease,\s*and offline bounded-stale authorization are uniformly\s*`CANDIDATE \(Phase 2\)`\s*and strictly forbidden in Phase 1|"
        r"Decision Cache、Decision Lease\s*与离线有界陈旧授权统一归属\s*`CANDIDATE \(Phase 2\)`，Phase 1\s*一律禁止)",
    ),
)

POLICY_PROHIBITION_RE = re.compile(
    r"(?:prohibited in Phase 1|Phase 1\s*(?:严禁|按\s*§14\s*禁止|禁止))",
    flags=re.IGNORECASE,
)


def extract_section(text: str, heading_regex: str, next_heading_level_regex: str) -> str:
    """Return the body of the first markdown section matching heading_regex."""
    m = re.search(heading_regex, text, flags=re.MULTILINE)
    if not m:
        return ""
    rest = text[m.start():]
    nxt = re.search(next_heading_level_regex, rest[len(m.group(0)):], flags=re.MULTILINE)
    return rest if not nxt else rest[: len(m.group(0)) + nxt.start()]


def parse_negative_matrix_rows(sec5: str) -> dict[str, tuple[str, str, str, str]]:
    """Parse markdown table rows under Section 5 into case_id -> 4 semantic columns."""
    rows: dict[str, tuple[str, str, str, str]] = {}
    for raw_line in sec5.splitlines():
        line = raw_line.strip()
        if not line.startswith("|") or not line.endswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) != 5:
            continue
        case_id = cells[0]
        if re.fullmatch(r"N[1-9]", case_id):
            rows[case_id] = (cells[1], cells[2], cells[3], cells[4])
    return rows


def validate_adr_text(text: str, label: str = "<adr>") -> list[str]:
    """Validate ADR invariants, Phase 1 prohibitions, N1-N9 semantics, and historical accuracy."""
    errors: list[str] = []
    if len(text.splitlines()) >= 1000:
        errors.append(f"{label}: exceeds 1000 lines")

    sec2 = extract_section(text, r"^##\s+2\.\s+.*$", r"^##\s+3\.\s+")
    if not sec2:
        errors.append(f"{label}: missing section 2")
    else:
        for desc, pat in ADR_PHASE1_PROHIBITION_PATTERNS:
            if not re.search(pat, sec2, flags=re.IGNORECASE):
                errors.append(f"{label}: section 2 missing required {desc}")

    for code in (
        "PERMISSION_EPOCH_STALE",
        "POLICY_UNAVAILABLE",
        "AUTHORIZATION_INDETERMINATE",
        "SCOPE_MISMATCH",
    ):
        if code not in text:
            errors.append(f"{label}: missing fail-closed error code {code}")

    sec5 = extract_section(text, r"^##\s+5\.\s+.*$", r"^##\s+6\.\s+")
    if not sec5:
        errors.append(f"{label}: missing section 5 negative boundary matrix")
    else:
        rows = parse_negative_matrix_rows(sec5)
        for case_id, (pre_re, viol_re, exp_trans, res_re) in NEGATIVE_MATRIX_SPEC.items():
            if case_id not in rows:
                errors.append(f"{label}: missing negative boundary case {case_id}")
                continue
            pre, viol, trans, res = rows[case_id]
            if not re.search(pre_re, pre, flags=re.IGNORECASE):
                errors.append(f"{label}: {case_id} precondition failed semantic check ({pre!r})")
            if not re.search(viol_re, viol, flags=re.IGNORECASE):
                errors.append(f"{label}: {case_id} violation condition failed semantic check ({viol!r})")
            if trans.strip("` ") != exp_trans:
                errors.append(
                    f"{label}: {case_id} expected transition {exp_trans!r}, got {trans!r}"
                )
            if not re.search(res_re, res, flags=re.IGNORECASE):
                errors.append(f"{label}: {case_id} fail-closed result failed semantic check ({res!r})")

    sec6 = extract_section(text, r"^##\s+6\.\s+.*$", r"^##\s+7\.\s+")
    if not sec6:
        errors.append(f"{label}: missing section 6")
    else:
        if PR3237_MERGE_BRANCH not in sec6 or PR3237_MERGE_COMMIT not in sec6:
            errors.append(
                f"{label}: section 6 must record PR #3237 merge branch {PR3237_MERGE_BRANCH} and commit {PR3237_MERGE_COMMIT}"
            )

    for pat in STALE_ADR_CONTRADICTION_PATTERNS:
        if re.search(pat, text, flags=re.IGNORECASE):
            errors.append(f"{label}: contains stale contradiction matching {pat!r}")
    return errors


def git_blob_sha(path: Path) -> str:
    """Compute Git blob SHA-1 for path without spawning subprocesses."""
    data = path.read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode("utf-8") + data).hexdigest()


def extract_all_markdown_sections(text: str, heading_pattern: str) -> list[str]:
    """Extract every level-two section matching heading_pattern."""
    matches = list(re.finditer(heading_pattern, text, flags=re.MULTILINE))
    sections: list[str] = []
    for match in matches:
        rest = text[match.end():]
        next_heading = re.search(r"^##\s+", rest, flags=re.MULTILINE)
        sections.append(rest if not next_heading else rest[:next_heading.start()])
    return sections


def validate_canonical_i_index(readme_path: Path) -> list[str]:
    """Reject linked non-canonical or informative records in every Canonical I list."""
    text = readme_path.read_text(encoding="utf-8")
    canonical_sections = extract_all_markdown_sections(
        text, r"^##\s+Canonical I (?:documents|文档)\s*$"
    )
    informative_sections = extract_all_markdown_sections(
        text, r"^##\s+Informative / Non-Canonical Decision Records\s*$"
    )
    errors: list[str] = []
    adr_name = "phase1-stateless-authorization-ruling-and-adr.md"
    if not canonical_sections:
        errors.append(f"{readme_path}: missing Canonical I documents section")
    if len(informative_sections) != len(canonical_sections):
        errors.append(
            f"{readme_path}: expected one Informative / Non-Canonical section per canonical index "
            f"({len(informative_sections)} != {len(canonical_sections)})"
        )
    for index, section in enumerate(canonical_sections, start=1):
        if adr_name in section:
            errors.append(f"{readme_path}: informative ADR appears under Canonical I documents section {index}")
        for link in re.findall(r"\[[^\]]+\]\(([^)]+\.md)(?:#[^)]+)?\)", section):
            target = (readme_path.parent / link.split("#", 1)[0]).resolve()
            if not target.is_file():
                errors.append(f"{readme_path}: canonical index target does not exist: {link}")
                continue
            repo_root = (
                readme_path.parents[3]
                if readme_path.parent.parent.name in {"en", "zh-CN"}
                else readme_path.parents[1]
            )
            metadata_path = target
            relative_target = target.relative_to(repo_root).as_posix()
            if relative_target.startswith(("docs/en/", "docs/zh-CN/")):
                mirror_content = target.read_text(encoding="utf-8")
                mirror_frontmatter = (
                    mirror_content.split("---", 2)[1]
                    if mirror_content.startswith("---\n")
                    else ""
                )
                source_match = re.search(
                    r"^[ \t]+source:\s*[\"']?([^\"'\s#]+)",
                    mirror_frontmatter,
                    flags=re.MULTILINE,
                )
                if not source_match:
                    errors.append(f"{readme_path}: mirror has no authoritative source pointer: {link}")
                    continue
                metadata_path = repo_root / source_match.group(1)
            content = metadata_path.read_text(encoding="utf-8")
            frontmatter = content.split("---", 2)[1] if content.startswith("---\n") else ""
            canonical_match = re.search(
                r"^[ \t]+canonical_status:\s*[\"']?([^\"'\s#]+)",
                frontmatter,
                flags=re.MULTILINE,
            )
            normative_match = re.search(
                r"^[ \t]+normative_status:\s*[\"']?([^\"'\s#]+)",
                frontmatter,
                flags=re.MULTILINE,
            )
            canonical_status = canonical_match.group(1) if canonical_match else ""
            normative_status = normative_match.group(1) if normative_match else ""
            if canonical_status != "Canonical" or normative_status == "Informative":
                errors.append(
                    f"{readme_path}: {link} is not eligible for Canonical I documents "
                    f"(canonical_status={canonical_status or 'missing'}, "
                    f"normative_status={normative_status or 'missing'})"
                )
    for index, section in enumerate(informative_sections, start=1):
        if adr_name not in section:
            errors.append(f"{readme_path}: informative section {index} omits the Phase 1 ADR")
    return errors


def validate_mirror_source_revision(root_path: Path, mirror_text: str, label: str) -> list[str]:
    """Verify bilingual mirror declares a Source revision / 源版本 matching root blob SHA."""
    expected_sha = git_blob_sha(root_path)
    m = re.search(
        r"^\s*-\s*(?:Source revision|源版本)[:：]\s*([0-9a-f]{40})\s*$",
        mirror_text,
        flags=re.MULTILINE,
    )
    if not m:
        return [f"{label}: missing 40-char Source revision / 源版本 pointer"]
    if m.group(1) != expected_sha:
        return [f"{label}: Source revision {m.group(1)} != root blob {expected_sha}"]
    return []



def extract_policy_header_fields(text: str, label: str = "<policy>") -> dict[str, object]:
    """Extract normalized top-level Scope Policy header fields for cross-mirror parity checks."""
    header = extract_section(text, r"^#\s+.*$", r"^##\s+1\.\s+")
    owner_m = re.search(r"^\s*-\s*Owner[:：]\s*(.+?)\s*$", header, flags=re.MULTILINE)
    owner = owner_m.group(1).strip() if owner_m else ""

    decided_clauses = tuple(
        sorted(
            name
            for name, pat in (
                ("revocation_semantics", r"(?:Revocation semantics|撤销语义)"),
                ("permission_epoch", r"(?:monotonic `PermissionEpoch` advancement and propagation|单调递增的 `PermissionEpoch` 推进与传播)"),
                ("reauth_matrix", r"(?:boundary-specific reauthorization matrix|按边界区分的重新授权矩阵)"),
                ("no_silent_reinstatement", r"(?:prohibition of silent reinstatement|禁止静默恢复)"),
            )
            if re.search(pat, header)
        )
    )
    open_gap_aligned = bool(
        re.search(
            r"(?:External recipient proof and end-to-end enforcement evidence remain \*\*OPEN\*\*;\s*these evidence gaps do not change or downgrade the DECIDED Phase 1 semantics|"
            r"外部接收方证明与端到端强制执行证据仍为\s*\*\*OPEN\*\*；这些证据缺口不改变也不降级已裁定的 DECIDED Phase 1 语义)",
            header,
        )
    )
    boundary_flags = tuple(
        sorted(
            name
            for name, pat in (
                ("owner_b_refs", r"(?:`ActorRef` and `ScopeRef`.*Owner B|`ActorRef` 和 `ScopeRef`.*Owner B)"),
                ("owner_i_security", r"(?:Security principal identity and authorization assertions.*Owner I|安全主体身份及授权断言.*Owner I)"),
            )
            if re.search(pat, header)
        )
    )
    rel_m = re.search(r"^\s*-\s*Related[:：]\s*(.+?)\s*$", header, flags=re.MULTILINE)
    related_ids = tuple(re.findall(r"INT-[A-Z0-9]+-[0-9]+", rel_m.group(1))) if rel_m else ()
    return {
        "owner": owner,
        "decided_clauses": decided_clauses,
        "open_gap_aligned": open_gap_aligned,
        "boundary_flags": boundary_flags,
        "related_ids": related_ids,
    }


def validate_policy_header_parity(root_text: str, en_text: str, zh_text: str) -> list[str]:
    """Verify Root, EN, and ZH Scope Policy top-level headers match across all normalized fields."""
    errors: list[str] = []
    root_f = extract_policy_header_fields(root_text, "root")
    en_f = extract_policy_header_fields(en_text, "en")
    zh_f = extract_policy_header_fields(zh_text, "zh-CN")
    expected_clauses = ("no_silent_reinstatement", "permission_epoch", "reauth_matrix", "revocation_semantics")
    expected_boundaries = ("owner_b_refs", "owner_i_security")
    if root_f["owner"] != "Session I":
        errors.append(f"root: unexpected Owner {root_f['owner']!r}")
    if root_f["decided_clauses"] != expected_clauses:
        errors.append(f"root: incomplete DECIDED clauses {root_f['decided_clauses']!r}")
    if not root_f["open_gap_aligned"]:
        errors.append("root: missing aligned OPEN evidence-gap non-downgrade clause")
    if root_f["boundary_flags"] != expected_boundaries:
        errors.append(f"root: incomplete Owner B/I boundary clauses {root_f['boundary_flags']!r}")
    if not root_f["related_ids"]:
        errors.append("root: missing Related IDs")
    for name, mirror_f in (("en", en_f), ("zh-CN", zh_f)):
        for key in ("owner", "decided_clauses", "open_gap_aligned", "boundary_flags", "related_ids"):
            if mirror_f[key] != root_f[key]:
                errors.append(f"{name}: header parity mismatch on {key}: {mirror_f[key]!r} != {root_f[key]!r}")
    return errors


def validate_policy_text(text: str, label: str = "<policy>") -> list[str]:
    """Validate scope-and-revocation-policy.md header status and §4.2, §12, §14, §15 invariants."""
    errors: list[str] = []
    if len(text.splitlines()) >= 1000:
        errors.append(f"{label}: exceeds 1000 lines")

    header = extract_section(text, r"^#\s+.*$", r"^##\s+1\.\s+")
    if not header:
        errors.append(f"{label}: missing top-level header before section 1")
    else:
        if "TO_VALIDATE" in header:
            errors.append(f"{label}: top-level status contains stale TO_VALIDATE marker")
        if not re.search(
            r"(?:External recipient proof and end-to-end enforcement evidence remain \*\*OPEN\*\*|"
            r"外部接收方证明与端到端强制执行证据仍为\s*\*\*OPEN\*\*)",
            header,
        ):
            errors.append(f"{label}: top-level status missing aligned OPEN evidence-gap wording")
        if re.search(r"(?:已注册密钥/算法版本校验|外部身份联邦)", header):
            errors.append(f"{label}: top-level header contains out-of-sync extra status bullets")

    sec42 = extract_section(text, r"^###\s+4\.2\s+.*$", r"^###?\s+")
    if not sec42:
        errors.append(f"{label}: missing section 4.2")
    else:
        if "CANDIDATE (Phase 2)" not in sec42:
            errors.append(f"{label}: section 4.2 missing CANDIDATE (Phase 2) tag")
        if ADR_REF not in sec42:
            errors.append(f"{label}: section 4.2 missing ADR cross-reference")
        if not POLICY_PROHIBITION_RE.search(sec42):
            errors.append(f"{label}: section 4.2 missing explicit Phase 1 prohibition semantics")
        if not re.search(
            r"(?:Decision leases.*cross-request decision caching.*offline bounded-staleness|"
            r"决策租约、跨请求授权缓存与离线有界陈旧模式)",
            sec42,
            flags=re.IGNORECASE,
        ):
            errors.append(
                f"{label}: section 4.2 must explicitly prohibit decision leases, cross-request caching, and offline bounded-staleness in Phase 1"
            )

    sec12 = extract_section(text, r"^###?\s+12\.\s+.*$", r"^###?\s+")
    if not sec12:
        errors.append(f"{label}: missing section 12")
    else:
        if sec12.count("CANDIDATE (Phase 2)") < 2:
            errors.append(f"{label}: section 12 must qualify both cache read/write and lease reuse as CANDIDATE (Phase 2)")
        if len(POLICY_PROHIBITION_RE.findall(sec12)) < 2:
            errors.append(f"{label}: section 12 must explicitly state Phase 1 prohibition for both cache and lease clauses")

    sec14 = extract_section(text, r"^###?\s+14\.\s+.*$", r"^###?\s+")
    if not sec14:
        errors.append(f"{label}: missing section 14")
    else:
        if not any(tok in sec14 for tok in STATELESS_GATE_TOKENS):
            errors.append(f"{label}: section 14 missing Phase 1 Stateless Authorization Gate (DECIDED)")
        if not re.search(
            r"(?:Phase 1 MUST NOT enable cross-request authorization decision caching or decision leases|"
            r"Phase 1 不得（MUST NOT）启用跨请求授权决策缓存或决策租约)",
            sec14,
            flags=re.IGNORECASE,
        ):
            errors.append(f"{label}: section 14 missing MUST NOT prohibition on Phase 1 cross-request caching and decision leases")
        if not re.search(r"PermissionEpoch.*ForgetFence", sec14):
            errors.append(f"{label}: section 14 missing stateless PermissionEpoch + ForgetFence evaluation requirement")

    sec15 = extract_section(text, r"^###?\s+15\.\s+.*$", r"^###?\s+")
    if not sec15:
        errors.append(f"{label}: missing section 15")
    else:
        if "CANDIDATE (Phase 2)" not in sec15:
            errors.append(f"{label}: section 15 missing CANDIDATE (Phase 2) qualification for cache/lease clauses")
        if not POLICY_PROHIBITION_RE.search(sec15):
            errors.append(f"{label}: section 15 missing explicit Phase 1 prohibition semantics")
    return errors


def validate_auth_contract_text(text: str, label: str = "<auth-contract>") -> list[str]:
    """Validate principal-actor-and-authorization-contract.md decision-contract Phase 1 prohibitions."""
    errors: list[str] = []
    if len(text.splitlines()) >= 1000:
        errors.append(f"{label}: exceeds 1000 lines")
    sec = extract_section(
        text,
        r"^##\s+[45]\.\s+(?:Authorization decision contract|授权决策契约).*$",
        r"^##\s+[56]\.\s+",
    )
    if not sec:
        errors.append(f"{label}: missing Authorization decision contract section")
    else:
        if sec.count("CANDIDATE (Phase 2)") < 2:
            errors.append(f"{label}: decision contract section requires CANDIDATE (Phase 2) in both cache and lease clauses")
        if ADR_REF not in sec:
            errors.append(f"{label}: decision contract section missing ADR cross-reference")
        if not re.search(
            r"(?:prohibited in Phase 1 per|Phase 1\s*严禁启用)",
            sec,
            flags=re.IGNORECASE,
        ):
            errors.append(f"{label}: decision contract section missing Phase 1 decision cache prohibition")
        if not re.search(
            r"(?:in Phase 1 cross-request decision reuse and leases are prohibited|"
            r"Phase 1\s*严禁跨请求复用或启用租约)",
            sec,
            flags=re.IGNORECASE,
        ):
            errors.append(f"{label}: decision contract section missing Phase 1 cross-request reuse and lease prohibition")
    return errors


class Phase1StatelessAuthConflictMatrixTests(unittest.TestCase):
    def test_all_files_under_1000_lines_and_readme_indexed(self) -> None:
        for path in ADR_PATHS + POLICY_PATHS + AUTH_CONTRACT_PATHS + README_PATHS:
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertLess(len(lines), 1000, f"{path} exceeds 1000 lines")
        for path in README_PATHS:
            text = path.read_text(encoding="utf-8")
            self.assertIn("phase1-stateless-authorization-ruling-and-adr.md", text, f"Missing ADR index link in {path}")

    def test_noncanonical_informative_docs_are_excluded_from_canonical_i_documents(self) -> None:
        for path in README_PATHS:
            errors = validate_canonical_i_index(path)
            self.assertEqual(errors, [], f"Canonical I index classification errors: {errors}")

    def test_adr_invariants_and_no_stale_contradictions_all_mirrors(self) -> None:
        for path in ADR_PATHS:
            errors = validate_adr_text(path.read_text(encoding="utf-8"), str(path))
            self.assertEqual(errors, [], f"ADR validation errors: {errors}")

    def test_policy_section_scoped_phase1_prohibitions_all_mirrors(self) -> None:
        for path in POLICY_PATHS:
            errors = validate_policy_text(path.read_text(encoding="utf-8"), str(path))
            self.assertEqual(errors, [], f"Policy validation errors: {errors}")

    def test_bilingual_mirror_source_revision_pointers_match_roots(self) -> None:
        for family in (ADR_PATHS, POLICY_PATHS, AUTH_CONTRACT_PATHS, README_PATHS):
            root_path = family[0]
            for mirror_path in family[1:]:
                errors = validate_mirror_source_revision(
                    root_path, mirror_path.read_text(encoding="utf-8"), str(mirror_path)
                )
                self.assertEqual(errors, [], f"Mirror source revision errors: {errors}")

    def test_auth_contract_section_scoped_phase1_prohibitions_all_mirrors(self) -> None:
        for path in AUTH_CONTRACT_PATHS:
            errors = validate_auth_contract_text(path.read_text(encoding="utf-8"), str(path))
            self.assertEqual(errors, [], f"Auth contract validation errors: {errors}")

    def test_negative_mutations_are_rejected(self) -> None:
        adr_text = ADR_PATHS[0].read_text(encoding="utf-8")
        # Stale PR #3054 / PR #3237 branch / stale line-number regressions
        self.assertTrue(validate_adr_text(adr_text + "\n| #3054 (OPEN) | stale |\n", "mutated-3054"))
        self.assertTrue(validate_adr_text(adr_text + "\nblocked until PR #3054 merges\n", "mutated-gate"))
        self.assertTrue(
            validate_adr_text(adr_text + "\nPR `#3237` is already merged on `release/2026-12-13`.\n", "mutated-3237")
        )
        self.assertTrue(validate_adr_text(adr_text + "\n(§14, line 291)\n", "mutated-line-num"))
        # Removing core Phase 1 prohibition wording while keeping CANDIDATE (Phase 2) tags
        self.assertTrue(
            validate_adr_text(
                adr_text.replace("Phase 1 MUST NOT silently cache an authorization result across requests.", ""),
                "mutated-adr-cache-prohibition",
            )
        )
        # Full N1-N9 per-row destructive mutation coverage (missing row, corrupted transition, corrupted result)
        for case_id in NEGATIVE_MATRIX_SPEC:
            self.assertTrue(
                validate_adr_text(adr_text.replace(f"| {case_id} |", f"| {case_id}_REMOVED |", 1), f"mutated-{case_id}-missing"),
                f"Expected missing {case_id} row to be rejected",
            )
            row_re = re.compile(rf"^(\|\s*{case_id}\s*\|[^|\n]+\|[^|\n]+\|)([^|\n]+)(\|)([^|\n]+)(\|)$", re.MULTILINE)
            m = row_re.search(adr_text)
            self.assertIsNotNone(m, f"Expected row {case_id} in ADR")
            bad_trans = row_re.sub(r"\1 `UNBOUND -> VALIDATED` \3\4\5", adr_text, count=1)
            self.assertTrue(
                validate_adr_text(bad_trans, f"mutated-{case_id}-transition"),
                f"Expected corrupted transition in {case_id} to be rejected",
            )
            bad_res = row_re.sub(r"\1\2\3 `ALLOW` \5", adr_text, count=1)
            self.assertTrue(
                validate_adr_text(bad_res, f"mutated-{case_id}-result"),
                f"Expected corrupted fail-closed result in {case_id} to be rejected",
            )

        # Policy: top-level status drift & removing Phase 1 prohibition wording MUST fail
        policy_text = POLICY_PATHS[0].read_text(encoding="utf-8")
        self.assertTrue(
            validate_policy_text(
                policy_text.replace("remain **OPEN**", "remain **TO_VALIDATE**"),
                "mutated-policy-stale-to-validate",
            )
        )
        zh_policy_text = POLICY_PATHS[2].read_text(encoding="utf-8")
        self.assertTrue(
            validate_policy_text(
                zh_policy_text.replace("- Related：", "- 已注册密钥/算法版本校验\n- Related：", 1),
                "mutated-policy-zh-extra-bullet",
            )
        )
        # Mirror Source revision pointer drift MUST fail
        en_adr_text = ADR_PATHS[1].read_text(encoding="utf-8")
        self.assertTrue(
            validate_mirror_source_revision(
                ADR_PATHS[0],
                re.sub(r"[0-9a-f]{40}", "0" * 40, en_adr_text, count=1),
                "mutated-en-adr-sha",
            )
        )
        self.assertTrue(validate_policy_text(policy_text.replace("CANDIDATE (Phase 2)", "REMOVED"), "mutated-policy-all"))
        self.assertTrue(
            validate_policy_text(
                policy_text.replace("prohibited in Phase 1", "allowed in Phase 1"),
                "mutated-policy-prohibition-removed",
            )
        )
        self.assertTrue(
            validate_policy_text(
                policy_text.replace(
                    "Phase 1 MUST NOT enable cross-request authorization decision caching or decision leases",
                    "Phase 1 may enable cross-request authorization decision caching or decision leases",
                ),
                "mutated-policy-s14-prohibition",
            )
        )
        sec15 = extract_section(policy_text, r"^###?\s+15\.\s+.*$", r"^###?\s+")
        self.assertTrue(
            validate_policy_text(policy_text.replace(sec15, sec15.replace("CANDIDATE (Phase 2)", "REMOVED")), "mutated-policy-s15")
        )

        # Auth contract: removing Phase 1 prohibition wording while keeping CANDIDATE (Phase 2) tags MUST fail
        auth_text = AUTH_CONTRACT_PATHS[0].read_text(encoding="utf-8")
        self.assertTrue(validate_auth_contract_text(auth_text.replace("CANDIDATE (Phase 2)", "REMOVED", 1), "mutated-auth-tag"))
        self.assertTrue(
            validate_auth_contract_text(
                auth_text.replace("in Phase 1 cross-request decision reuse and leases are prohibited", "Phase 1 allows leases"),
                "mutated-auth-prohibition",
            )
        )


    def test_policy_header_cross_mirror_parity_and_mutations(self) -> None:
        root_text = POLICY_PATHS[0].read_text(encoding="utf-8")
        en_text = POLICY_PATHS[1].read_text(encoding="utf-8")
        zh_text = POLICY_PATHS[2].read_text(encoding="utf-8")
        self.assertEqual([], validate_policy_header_parity(root_text, en_text, zh_text))
        # Destructive negative mutations across all 5 normalized header dimensions
        self.assertTrue(validate_policy_header_parity(root_text, en_text, zh_text.replace("Session I", "Session B", 1)))
        self.assertTrue(validate_policy_header_parity(root_text, en_text, zh_text.replace("禁止静默恢复", "允许静默恢复", 1)))
        self.assertTrue(
            validate_policy_header_parity(
                root_text, en_text, zh_text.replace("不改变也不降级已裁定的 DECIDED Phase 1 语义", "暂缓 Phase 1 语义", 1)
            )
        )
        self.assertTrue(validate_policy_header_parity(root_text, en_text, zh_text.replace("Owner B", "Owner C", 1)))
        self.assertTrue(validate_policy_header_parity(root_text, en_text, zh_text.replace("INT-X-04", "INT-X-99", 1)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
