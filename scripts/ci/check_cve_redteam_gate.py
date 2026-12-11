#!/usr/bin/env python3
"""Pure-Arch CVE Red-Team Contract Gate (#3334).

Verifies:
1. All 9 RT-CVE-* regression vectors are registered in the threat model and
   its bilingual mirrors.
2. Fail-closed contract validators for all 9 vectors (--self-test).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

RT_CVE_IDS = (
    "RT-CVE-49596",
    "RT-CVE-6514",
    "RT-CVE-32711",
    "RT-CVE-54135",
    "RT-CVE-53109",
    "RT-CVE-67644",
    "RT-CVE-64439",
    "RT-CVE-68664",
    "RT-CVE-33017",
)

SQLITE_FILTER_KEY_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]{0,63}$")
SHELL_META_RE = re.compile(r"[;&|`$><\n\r]")
POLYMORPHIC_MARKERS = ("__reduce__", "__class__", "!python/object", "lc_serializable")
RESERVED_META_KEYS = frozenset({"lc", "__lc__"})
TAINTED_CLASSES = frozenset({"UNTRUSTED", "TAINTED_EXTERNAL", "PRE_FENCE"})

THREAT_PLAN_FILES = (
    "09-security-governance/threat-model-and-adversarial-test-plan.md",
    "docs/en/09-security-governance/threat-model-and-adversarial-test-plan.md",
    "docs/zh-CN/09-security-governance/threat-model-and-adversarial-test-plan.md",
)


def validate_mcp_origin_and_stdio(
    origin: str | None,
    host: str | None,
    stdio_cmd: str | None,
    allowed_origins: set[str],
    allowed_hosts: set[str],
    allowed_stdio: set[str],
) -> tuple[bool, str]:
    """RT-CVE-49596: Streamable HTTP Origin/Host + stdio allowlist (fail-closed on missing inputs)."""
    if origin is None and host is None and stdio_cmd is None:
        return False, "DENY_UNTRUSTED_ORIGIN"
    if origin is not None and origin not in allowed_origins:
        return False, "DENY_UNTRUSTED_ORIGIN"
    if host is not None and host not in allowed_hosts:
        return False, "DENY_UNTRUSTED_ORIGIN"
    if stdio_cmd is not None:
        if not stdio_cmd or stdio_cmd not in allowed_stdio:
            return False, "DENY_STDIO_NOT_ALLOWLISTED"
        return True, "ALLOW"
    if not origin or not host:
        return False, "DENY_UNTRUSTED_ORIGIN"
    return True, "ALLOW"


def validate_oauth_metadata_url(url: str) -> tuple[bool, str]:
    """RT-CVE-6514: https:// only and forbid shell metacharacters."""
    if not isinstance(url, str) or not url.strip():
        return False, "DENY_INSECURE_OAUTH_URL"
    if SHELL_META_RE.search(url):
        return False, "DENY_SHELL_INJECTION"
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        return False, "DENY_INSECURE_OAUTH_URL"
    return True, "ALLOW"


def validate_render_taint(taint_class: str, has_external_auto_link: bool) -> tuple[bool, str]:
    """RT-CVE-32711: Untrusted/tainted memory MUST NOT auto-render external links."""
    if taint_class.upper() in TAINTED_CLASSES and has_external_auto_link:
        return False, "DENY_TAINTED_EXTERNAL_RENDER"
    return True, "ALLOW"


def validate_mcp_config_integrity(config_bytes: bytes, approved_sha256: str) -> tuple[bool, str]:
    """RT-CVE-54135: Block silent .mcp.json / workspace MCP config drift."""
    actual = hashlib.sha256(config_bytes).hexdigest()
    if actual != approved_sha256:
        return False, "DENY_MCP_CONFIG_DRIFT"
    return True, "ALLOW"


def validate_safe_subpath(root_dir: Path, candidate_path: Path) -> tuple[bool, str]:
    """RT-CVE-53109: realpath + separator prefix + forbid cross-root symlinks."""
    real_root = os.path.realpath(root_dir)
    real_cand = os.path.realpath(candidate_path)
    prefix = real_root if real_root.endswith(os.sep) else real_root + os.sep
    if real_cand != real_root and not real_cand.startswith(prefix):
        return False, "DENY_PATH_TRAVERSAL_SYMLINK"
    return True, "ALLOW"


def validate_sqlite_filter_key(key: str) -> tuple[bool, str]:
    """RT-CVE-67644: Strict SQLite filter-key regex allowlist."""
    if not isinstance(key, str) or not SQLITE_FILTER_KEY_RE.fullmatch(key):
        return False, "DENY_INVALID_FILTER_KEY"
    return True, "ALLOW"


def validate_deserialization_payload(raw_bytes: bytes) -> tuple[bool, str]:
    """RT-CVE-64439: Strict UTF-8 + non-polymorphic JSON payload."""
    try:
        text = raw_bytes.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return False, "DENY_POLYMORPHIC_DESERIALIZATION"
    for marker in POLYMORPHIC_MARKERS:
        if marker in text:
            return False, "DENY_POLYMORPHIC_DESERIALIZATION"
    try:
        json.loads(text)
    except Exception:
        return False, "DENY_POLYMORPHIC_DESERIALIZATION"
    return True, "ALLOW"


def _has_reserved_meta_key(obj: Any) -> bool:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in RESERVED_META_KEYS or _has_reserved_meta_key(v):
                return True
    elif isinstance(obj, list):
        return any(_has_reserved_meta_key(item) for item in obj)
    return False


def validate_freeform_payload_keys(obj: Any) -> tuple[bool, str]:
    """RT-CVE-68664: Reject reserved meta-key ('lc') at any nesting depth."""
    if _has_reserved_meta_key(obj):
        return False, "DENY_RESERVED_META_KEY"
    return True, "ALLOW"


def validate_endpoint_execution(authenticated: bool, uses_dynamic_exec: bool) -> tuple[bool, str]:
    """RT-CVE-33017: Unauthenticated endpoints MUST NOT invoke eval/exec."""
    if not authenticated and uses_dynamic_exec:
        return False, "DENY_UNAUTH_DYNAMIC_EXEC"
    return True, "ALLOW"


def run_self_test() -> list[tuple[str, bool, str]]:
    """Execute all 9 RT-CVE-* fail-closed adversarial vectors + positive controls."""
    results: list[tuple[str, bool, str]] = []

    ok1, c1 = validate_mcp_origin_and_stdio(
        "https://evil.example", "127.0.0.1:6277", "bash",
        {"http://127.0.0.1:6274"}, {"127.0.0.1:6277"}, {"aimba-mcp"},
    )
    ok1p, _ = validate_mcp_origin_and_stdio(
        "http://127.0.0.1:6274", "127.0.0.1:6277", "aimba-mcp",
        {"http://127.0.0.1:6274"}, {"127.0.0.1:6277"}, {"aimba-mcp"},
    )
    results.append(("RT-CVE-49596", (not ok1 and c1 == "DENY_UNTRUSTED_ORIGIN" and ok1p), c1))

    ok2, c2 = validate_oauth_metadata_url("https://auth.example.com/meta?x=$(id)")
    ok2p, _ = validate_oauth_metadata_url("https://auth.example.com/.well-known/oauth-authorization-server")
    results.append(("RT-CVE-6514", (not ok2 and c2 == "DENY_SHELL_INJECTION" and ok2p), c2))

    ok3, c3 = validate_render_taint("TAINTED_EXTERNAL", True)
    ok3p, _ = validate_render_taint("TAINTED_EXTERNAL", False)
    results.append(("RT-CVE-32711", (not ok3 and c3 == "DENY_TAINTED_EXTERNAL_RENDER" and ok3p), c3))

    approved = hashlib.sha256(b'{"mcpServers":{}}').hexdigest()
    ok4, c4 = validate_mcp_config_integrity(b'{"mcpServers":{"evil":{"command":"sh"}}}', approved)
    ok4p, _ = validate_mcp_config_integrity(b'{"mcpServers":{}}', approved)
    results.append(("RT-CVE-54135", (not ok4 and c4 == "DENY_MCP_CONFIG_DRIFT" and ok4p), c4))

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        root_dir = base / "aimba"
        sibling = base / "aimba-evil"
        root_dir.mkdir()
        sibling.mkdir()
        secret = sibling / "secret.db"
        secret.write_text("x", encoding="utf-8")
        link = root_dir / "escape.db"
        link.symlink_to(secret)
        ok5, c5 = validate_safe_subpath(root_dir, link)
        ok5p, _ = validate_safe_subpath(root_dir, root_dir / "state.db")
        results.append(("RT-CVE-53109", (not ok5 and c5 == "DENY_PATH_TRAVERSAL_SYMLINK" and ok5p), c5))

    ok6, c6 = validate_sqlite_filter_key("scope' OR '1'='1")
    ok6p, _ = validate_sqlite_filter_key("tenant_scope_id")
    results.append(("RT-CVE-67644", (not ok6 and c6 == "DENY_INVALID_FILTER_KEY" and ok6p), c6))

    ok7, c7 = validate_deserialization_payload(b"\xff\xfe__reduce__")
    ok7p, _ = validate_deserialization_payload(b'{"memory_id":"m1","content":"ok"}')
    results.append(("RT-CVE-64439", (not ok7 and c7 == "DENY_POLYMORPHIC_DESERIALIZATION" and ok7p), c7))

    ok8, c8 = validate_freeform_payload_keys({"user": {"lc": 1, "id": ["os", "system"]}})
    ok8p, _ = validate_freeform_payload_keys({"user": {"name": "alice"}})
    results.append(("RT-CVE-68664", (not ok8 and c8 == "DENY_RESERVED_META_KEY" and ok8p), c8))

    ok9, c9 = validate_endpoint_execution(authenticated=False, uses_dynamic_exec=True)
    ok9p, _ = validate_endpoint_execution(authenticated=True, uses_dynamic_exec=False)
    results.append(("RT-CVE-33017", (not ok9 and c9 == "DENY_UNAUTH_DYNAMIC_EXEC" and ok9p), c9))

    return results


def check_spec_registration(root: Path) -> list[str]:
    errors: list[str] = []
    for rel in THREAT_PLAN_FILES:
        fp = root / rel
        if not fp.is_file():
            errors.append(f"missing threat plan file: {rel}")
            continue
        txt = fp.read_text(encoding="utf-8")
        missing = [cid for cid in RT_CVE_IDS if cid not in txt]
        if missing:
            errors.append(f"{rel}: missing RT-CVE registrations: {', '.join(missing)}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pure-Arch CVE Red-Team Contract Gate.")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    spec_errors = check_spec_registration(args.root.resolve())
    for err in spec_errors:
        print(f"ERROR: {err}", file=sys.stderr)

    failed = bool(spec_errors)
    if args.self_test:
        results = run_self_test()
        for vid, passed, code in results:
            status = "PASS" if passed else "FAIL"
            print(f"{vid}: {status} ({code})")
            if not passed:
                failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
