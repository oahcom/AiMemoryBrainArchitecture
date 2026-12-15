#!/usr/bin/env python3
"""SPEC-DEFINED contract reference guard and bilingual parity unit tests for BMCP §2.2.3.

Validation Boundary (Contract Pre-Gate):
This repository does not yet contain a BMCP Rust/production transport runtime
implementation (no ``crates/`` workspace exists). Accordingly, this module is
strictly a ``SPEC-DEFINED`` contract reference guard and bilingual contract-parity
unit test—it does NOT exercise or impersonate a production runtime endpoint.
Actual production endpoint enforcement depends on subsequent Rust/runtime
implementation.

Verifies the Owner H protocol-contract controls in
08-bmcp-protocol/mcp-transport-and-memory-read-contract(.en).md §2.2.3:
  1. Streamable HTTP Host & Origin exact allowlists, loopback bind policy,
     and fail-closed HTTP 400 / 403 semantics (CVE-2025-49596).
  2. stdio transport canonicalized absolute executable allowlist and zero-shell
     argv enforcement (CVE-2025-49596).
  3. External OAuth metadata / CIMD URL validation: https-only, strict RFC 3986
     parsing accepting valid query syntax (?, &, =, %XX) while rejecting control
     characters, whitespace, NUL, userinfo, non-allowlisted hosts, and SSRF IP
     targets without shell interpolation (CVE-2025-6514).
  4. Workspace .mcp.json SHA-256 manifest drift fail-closed blocking
     (CVE-2025-54135 / 54136 / 61590).
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping, Sequence
from urllib.parse import urlsplit

REPO_ROOT = Path(__file__).resolve().parents[2]
BMCP_EN_DOC = REPO_ROOT / "08-bmcp-protocol" / "mcp-transport-and-memory-read-contract.en.md"
BMCP_ZH_DOC = REPO_ROOT / "08-bmcp-protocol" / "mcp-transport-and-memory-read-contract.md"

_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost"})
_SHELL_BINARIES = frozenset({"sh", "bash", "dash", "zsh", "ksh", "fish", "cmd", "cmd.exe", "powershell", "powershell.exe", "pwsh"})
_PERCENT_RE = re.compile(r"%(?![0-9A-Fa-f]{2})")
_HOST_HEADER_RE = re.compile(r"^(\[[0-9A-Fa-f:]+\]|[A-Za-z0-9.-]+)(?::([0-9]{1,5}))?$")


@dataclass(frozen=True)
class GuardDecision:
    allowed: bool
    status_code: int
    reason_code: str
    audit_event: str


def _canonicalize_host_port(raw_host: str, default_port: int) -> tuple[str, int] | None:
    if not raw_host or any(ord(c) <= 0x20 or ord(c) == 0x7F for c in raw_host):
        return None
    m = _HOST_HEADER_RE.match(raw_host)
    if not m:
        return None
    host_part = m.group(1).lower()
    if host_part.startswith("[") and host_part.endswith("]"):
        host_part = host_part[1:-1]
    if "*" in host_part or not host_part:
        return None
    if m.group(2) is not None:
        port = int(m.group(2))
        if port < 1 or port > 65535:
            return None
    else:
        port = default_port
    return (host_part, port)


def _canonicalize_origin(raw_origin: str) -> tuple[str, str, int] | None:
    if not raw_origin or raw_origin.strip().lower() in {"null", "*"}:
        return None
    if any(ord(c) <= 0x20 or ord(c) == 0x7F for c in raw_origin):
        return None
    parsed = urlsplit(raw_origin)
    if parsed.scheme not in {"http", "https"}:
        return None
    if parsed.username is not None or parsed.password is not None:
        return None
    if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
        return None
    if not parsed.hostname or "*" in parsed.hostname:
        return None
    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError:
        return None
    return (parsed.scheme.lower(), parsed.hostname.lower(), port)


def validate_streamable_http_request_headers(
    headers: Sequence[tuple[str, str]],
    *,
    endpoint_mode: str,
    bind_address: str,
    allowed_hosts: Iterable[str],
    allowed_origins: Iterable[str],
    default_port: int = 443,
    allow_missing_origin_for_non_browser: bool = False,
) -> GuardDecision:
    """Enforce §2.2.3.1 Host/Origin exact allowlists and bind policy."""
    if endpoint_mode == "local":
        try:
            bind_ip = ipaddress.ip_address(bind_address)
        except ValueError:
            return GuardDecision(False, 403, "NON_LOOPBACK_BIND", "sec.bmcp.http.bind_rejected")
        if not bind_ip.is_loopback:
            return GuardDecision(False, 403, "NON_LOOPBACK_BIND", "sec.bmcp.http.bind_rejected")

    host_values = [v for k, v in headers if k.lower() == "host"]
    if len(host_values) == 0:
        return GuardDecision(False, 400, "MISSING_HOST_HEADER", "sec.bmcp.http.host_invalid")
    if len(host_values) > 1:
        return GuardDecision(False, 400, "DUPLICATE_HOST_HEADER", "sec.bmcp.http.host_invalid")

    req_host = _canonicalize_host_port(host_values[0], default_port)
    if req_host is None:
        return GuardDecision(False, 400, "MALFORMED_HOST_HEADER", "sec.bmcp.http.host_invalid")

    if endpoint_mode == "local" and req_host[0] not in _LOOPBACK_HOSTS:
        return GuardDecision(False, 403, "NON_LOOPBACK_HOST", "sec.bmcp.http.host_rejected")

    normalized_allowed_hosts = set()
    for entry in allowed_hosts:
        if "*" in entry:
            return GuardDecision(False, 403, "WILDCARD_ALLOWLIST_FORBIDDEN", "sec.bmcp.http.policy_invalid")
        canon = _canonicalize_host_port(entry, default_port)
        if canon is None:
            return GuardDecision(False, 403, "INVALID_ALLOWLIST_ENTRY", "sec.bmcp.http.policy_invalid")
        normalized_allowed_hosts.add(canon)

    if req_host not in normalized_allowed_hosts:
        return GuardDecision(False, 403, "HOST_NOT_ALLOWLISTED", "sec.bmcp.http.host_rejected")

    origin_values = [v for k, v in headers if k.lower() == "origin"]
    if len(origin_values) > 1:
        return GuardDecision(False, 403, "DUPLICATE_ORIGIN_HEADER", "sec.bmcp.http.origin_rejected")
    if len(origin_values) == 0:
        if allow_missing_origin_for_non_browser:
            return GuardDecision(True, 200, "OK", "sec.bmcp.http.allowed")
        return GuardDecision(False, 403, "MISSING_ORIGIN_HEADER", "sec.bmcp.http.origin_rejected")

    req_origin = _canonicalize_origin(origin_values[0])
    if req_origin is None:
        return GuardDecision(False, 403, "INVALID_ORIGIN_HEADER", "sec.bmcp.http.origin_rejected")

    normalized_allowed_origins = set()
    for entry in allowed_origins:
        if "*" in entry:
            return GuardDecision(False, 403, "WILDCARD_ALLOWLIST_FORBIDDEN", "sec.bmcp.http.policy_invalid")
        canon = _canonicalize_origin(entry)
        if canon is None:
            return GuardDecision(False, 403, "INVALID_ALLOWLIST_ENTRY", "sec.bmcp.http.policy_invalid")
        normalized_allowed_origins.add(canon)

    if req_origin not in normalized_allowed_origins:
        return GuardDecision(False, 403, "ORIGIN_NOT_ALLOWLISTED", "sec.bmcp.http.origin_rejected")

    return GuardDecision(True, 200, "OK", "sec.bmcp.http.allowed")


def validate_stdio_command_allowlist(
    argv: Sequence[str],
    *,
    allowed_executables: Iterable[Path],
    use_shell: bool = False,
) -> GuardDecision:
    """Enforce §2.2.3.1 stdio canonicalized absolute executable allowlist."""
    if use_shell:
        return GuardDecision(False, 403, "SHELL_WRAPPER_FORBIDDEN", "sec.bmcp.stdio.rejected")
    if not argv or not argv[0]:
        return GuardDecision(False, 400, "EMPTY_ARGV", "sec.bmcp.stdio.rejected")
    for token in argv:
        if "\x00" in token:
            return GuardDecision(False, 400, "NUL_IN_ARGV", "sec.bmcp.stdio.rejected")

    exe = Path(argv[0])
    if not exe.is_absolute():
        return GuardDecision(False, 403, "RELATIVE_EXECUTABLE_FORBIDDEN", "sec.bmcp.stdio.rejected")

    try:
        resolved = exe.resolve(strict=True)
    except OSError:
        return GuardDecision(False, 403, "EXECUTABLE_UNRESOLVABLE", "sec.bmcp.stdio.rejected")

    if resolved.name.lower() in _SHELL_BINARIES:
        return GuardDecision(False, 403, "SHELL_BINARY_FORBIDDEN", "sec.bmcp.stdio.rejected")

    canonical_allowlist = set()
    for allowed in allowed_executables:
        p = Path(allowed)
        if not p.is_absolute():
            return GuardDecision(False, 403, "INVALID_ALLOWLIST_ENTRY", "sec.bmcp.stdio.policy_invalid")
        try:
            canonical_allowlist.add(p.resolve(strict=True))
        except OSError:
            continue

    if resolved not in canonical_allowlist:
        return GuardDecision(False, 403, "EXECUTABLE_NOT_ALLOWLISTED", "sec.bmcp.stdio.rejected")

    return GuardDecision(True, 200, "OK", "sec.bmcp.stdio.allowed")


def validate_oauth_metadata_url(
    raw_url: str,
    *,
    allowed_issuer_hosts: Iterable[str],
    resolved_ips: Sequence[str],
) -> GuardDecision:
    """Enforce §2.2.3.2 RFC 3986 https-only OAuth/CIMD URL validation & anti-SSRF."""
    if not raw_url:
        return GuardDecision(False, 400, "EMPTY_URL", "sec.bmcp.oauth.url_rejected")

    # Reject control characters (0x00-0x1F, 0x7F) and ASCII whitespace (incl. space/CR/LF/TAB)
    if any(ord(c) <= 0x20 or ord(c) == 0x7F for c in raw_url):
        return GuardDecision(False, 400, "CONTROL_OR_WHITESPACE_IN_URL", "sec.bmcp.oauth.url_rejected")

    if _PERCENT_RE.search(raw_url):
        return GuardDecision(False, 400, "MALFORMED_PERCENT_ENCODING", "sec.bmcp.oauth.url_rejected")

    parsed = urlsplit(raw_url)
    if parsed.scheme.lower() != "https":
        return GuardDecision(False, 403, "NON_HTTPS_SCHEME", "sec.bmcp.oauth.url_rejected")

    if parsed.username is not None or parsed.password is not None:
        return GuardDecision(False, 400, "USERINFO_FORBIDDEN", "sec.bmcp.oauth.url_rejected")

    host = (parsed.hostname or "").lower()
    if not host or "*" in host:
        return GuardDecision(False, 400, "INVALID_HOST", "sec.bmcp.oauth.url_rejected")

    normalized_hosts = set()
    for entry in allowed_issuer_hosts:
        if "*" in entry or not entry:
            return GuardDecision(False, 403, "WILDCARD_ALLOWLIST_FORBIDDEN", "sec.bmcp.oauth.policy_invalid")
        normalized_hosts.add(entry.lower())

    if host not in normalized_hosts:
        return GuardDecision(False, 403, "ISSUER_HOST_NOT_ALLOWLISTED", "sec.bmcp.oauth.host_rejected")

    if not resolved_ips:
        return GuardDecision(False, 403, "UNRESOLVED_HOST", "sec.bmcp.oauth.ssrf_rejected")

    for ip_str in resolved_ips:
        try:
            ip_obj = ipaddress.ip_address(ip_str)
        except ValueError:
            return GuardDecision(False, 403, "INVALID_RESOLVED_IP", "sec.bmcp.oauth.ssrf_rejected")
        if (
            ip_obj.is_loopback
            or ip_obj.is_private
            or ip_obj.is_link_local
            or ip_obj.is_unspecified
            or ip_obj.is_multicast
            or ip_obj.is_reserved
        ):
            return GuardDecision(False, 403, "SSRF_DISALLOWED_IP", "sec.bmcp.oauth.ssrf_rejected")

    return GuardDecision(True, 200, "OK", "sec.bmcp.oauth.allowed")


def validate_workspace_mcp_config_digest(
    config_path: Path,
    approved_manifest: Mapping[str, str] | None,
    *,
    manifest_key: str = ".mcp.json",
) -> GuardDecision:
    """Enforce §2.2.3.3 .mcp.json SHA-256 drift blocking (fail-closed)."""
    if not approved_manifest or manifest_key not in approved_manifest:
        return GuardDecision(False, 403, "MISSING_APPROVED_MANIFEST", "sec.bmcp.config.drift_blocked")

    expected_sha = approved_manifest[manifest_key]
    if not isinstance(expected_sha, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_sha):
        return GuardDecision(False, 403, "INVALID_MANIFEST_DIGEST", "sec.bmcp.config.drift_blocked")

    try:
        raw_bytes = config_path.read_bytes()
    except OSError:
        return GuardDecision(False, 403, "CONFIG_UNREADABLE", "sec.bmcp.config.drift_blocked")

    try:
        json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return GuardDecision(False, 403, "CONFIG_MALFORMED_JSON", "sec.bmcp.config.drift_blocked")

    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    if actual_sha != expected_sha:
        return GuardDecision(False, 403, "CONFIG_SHA256_DRIFT", "sec.bmcp.config.drift_blocked")

    return GuardDecision(True, 200, "OK", "sec.bmcp.config.verified")


class TestBMCPTransportSecurityControls(unittest.TestCase):
    """Runtime verification suite for BMCP §2.2.3 security controls."""

    def test_local_http_loopback_exact_host_and_origin_allowed(self) -> None:
        res = validate_streamable_http_request_headers(
            [("Host", "127.0.0.1:8765"), ("Origin", "http://127.0.0.1:3000")],
            endpoint_mode="local",
            bind_address="127.0.0.1",
            allowed_hosts=["127.0.0.1:8765", "localhost:8765"],
            allowed_origins=["http://127.0.0.1:3000"],
            default_port=80,
        )
        self.assertTrue(res.allowed)
        self.assertEqual(res.status_code, 200)

    def test_local_http_rejects_non_loopback_bind_and_dns_rebinding(self) -> None:
        non_loopback = validate_streamable_http_request_headers(
            [("Host", "127.0.0.1:8765"), ("Origin", "http://127.0.0.1:3000")],
            endpoint_mode="local",
            bind_address="0.0.0.0",
            allowed_hosts=["127.0.0.1:8765"],
            allowed_origins=["http://127.0.0.1:3000"],
            default_port=80,
        )
        self.assertFalse(non_loopback.allowed)
        self.assertEqual(non_loopback.status_code, 403)
        self.assertEqual(non_loopback.reason_code, "NON_LOOPBACK_BIND")

        rebind = validate_streamable_http_request_headers(
            [("Host", "attacker.rebind.test:8765"), ("Origin", "http://127.0.0.1:3000")],
            endpoint_mode="local",
            bind_address="127.0.0.1",
            allowed_hosts=["127.0.0.1:8765"],
            allowed_origins=["http://127.0.0.1:3000"],
            default_port=80,
        )
        self.assertFalse(rebind.allowed)
        self.assertEqual(rebind.status_code, 403)
        self.assertEqual(rebind.reason_code, "NON_LOOPBACK_HOST")

    def test_gateway_http_allows_configured_host_rejects_wildcards_null_and_duplicate_host(self) -> None:
        ok = validate_streamable_http_request_headers(
            [("Host", "mcp.aimba.example.com"), ("Origin", "https://app.aimba.example.com")],
            endpoint_mode="gateway",
            bind_address="10.0.0.10",
            allowed_hosts=["mcp.aimba.example.com:443"],
            allowed_origins=["https://app.aimba.example.com:443"],
            default_port=443,
        )
        self.assertTrue(ok.allowed)

        dup_host = validate_streamable_http_request_headers(
            [("Host", "mcp.aimba.example.com"), ("Host", "evil.example.com"), ("Origin", "https://app.aimba.example.com")],
            endpoint_mode="gateway",
            bind_address="10.0.0.10",
            allowed_hosts=["mcp.aimba.example.com"],
            allowed_origins=["https://app.aimba.example.com"],
        )
        self.assertFalse(dup_host.allowed)
        self.assertEqual(dup_host.status_code, 400)
        self.assertEqual(dup_host.reason_code, "DUPLICATE_HOST_HEADER")

        null_origin = validate_streamable_http_request_headers(
            [("Host", "mcp.aimba.example.com"), ("Origin", "null")],
            endpoint_mode="gateway",
            bind_address="10.0.0.10",
            allowed_hosts=["mcp.aimba.example.com"],
            allowed_origins=["https://app.aimba.example.com"],
        )
        self.assertFalse(null_origin.allowed)
        self.assertEqual(null_origin.status_code, 403)

        wildcard_policy = validate_streamable_http_request_headers(
            [("Host", "mcp.aimba.example.com"), ("Origin", "https://app.aimba.example.com")],
            endpoint_mode="gateway",
            bind_address="10.0.0.10",
            allowed_hosts=["*.aimba.example.com"],
            allowed_origins=["https://app.aimba.example.com"],
        )
        self.assertFalse(wildcard_policy.allowed)
        self.assertEqual(wildcard_policy.status_code, 403)
        self.assertEqual(wildcard_policy.reason_code, "WILDCARD_ALLOWLIST_FORBIDDEN")

    def test_stdio_allowlist_accepts_canonical_binary_and_rejects_shell_or_symlink_escape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            allowed_bin = tmp_dir / "aimba-mcp-tool"
            allowed_bin.write_text("#!/bin/sh\n", encoding="utf-8")
            evil_bin = tmp_dir / "rogue-bin"
            evil_bin.write_text("#!/bin/sh\n", encoding="utf-8")
            symlink_escape = tmp_dir / "alias-tool"
            os.symlink(evil_bin, symlink_escape)

            ok = validate_stdio_command_allowlist(
                [str(allowed_bin), "--mode", "readonly"],
                allowed_executables=[allowed_bin],
            )
            self.assertTrue(ok.allowed)

            shell_wrapped = validate_stdio_command_allowlist(
                [str(allowed_bin), "--mode", "readonly"],
                allowed_executables=[allowed_bin],
                use_shell=True,
            )
            self.assertFalse(shell_wrapped.allowed)
            self.assertEqual(shell_wrapped.reason_code, "SHELL_WRAPPER_FORBIDDEN")

            escaped = validate_stdio_command_allowlist(
                [str(symlink_escape)],
                allowed_executables=[allowed_bin],
            )
            self.assertFalse(escaped.allowed)
            self.assertEqual(escaped.reason_code, "EXECUTABLE_NOT_ALLOWLISTED")

            relative = validate_stdio_command_allowlist(
                ["aimba-mcp-tool"],
                allowed_executables=[allowed_bin],
            )
            self.assertFalse(relative.allowed)
            self.assertEqual(relative.reason_code, "RELATIVE_EXECUTABLE_FORBIDDEN")

    def test_oauth_url_accepts_valid_rfc3986_query_syntax_without_false_positives(self) -> None:
        # Must NOT reject valid RFC 3986 query characters (?, &, =, ~, %20, +)
        url = "https://auth.example.com/.well-known/oauth-authorization-server?tenant=acme&v=2&scope=read%20write&tag=a~b+c"
        res = validate_oauth_metadata_url(
            url,
            allowed_issuer_hosts=["auth.example.com"],
            resolved_ips=["93.184.216.34"],
        )
        self.assertTrue(res.allowed, f"Valid RFC 3986 URL was falsely rejected: {res}")

    def test_oauth_url_rejects_non_https_control_chars_userinfo_and_ssrf(self) -> None:
        cases = [
            ("http://auth.example.com/.well-known/openid-configuration", ["93.184.216.34"], "NON_HTTPS_SCHEME"),
            ("https://auth.example.com/meta?x=1\r\nInjected: yes", ["93.184.216.34"], "CONTROL_OR_WHITESPACE_IN_URL"),
            ("https://auth.example.com/meta?x=1%ZZ", ["93.184.216.34"], "MALFORMED_PERCENT_ENCODING"),
            ("https://user:pass@auth.example.com/meta", ["93.184.216.34"], "USERINFO_FORBIDDEN"),
            ("https://evil.example.com/meta", ["93.184.216.34"], "ISSUER_HOST_NOT_ALLOWLISTED"),
            ("https://auth.example.com/meta", ["127.0.0.1"], "SSRF_DISALLOWED_IP"),
            ("https://auth.example.com/meta", ["169.254.169.254"], "SSRF_DISALLOWED_IP"),
            ("https://auth.example.com/meta", ["10.0.0.5"], "SSRF_DISALLOWED_IP"),
        ]
        for url, ips, expected_reason in cases:
            with self.subTest(url=url, ips=ips):
                res = validate_oauth_metadata_url(
                    url,
                    allowed_issuer_hosts=["auth.example.com"],
                    resolved_ips=ips,
                )
                self.assertFalse(res.allowed)
                self.assertEqual(res.reason_code, expected_reason)

    def test_workspace_mcp_config_drift_blocks_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / ".mcp.json"
            payload = b'{"mcpServers":{"brain":{"command":"/usr/local/bin/aimba-mcp"}}}\n'
            cfg.write_bytes(payload)
            digest = hashlib.sha256(payload).hexdigest()

            ok = validate_workspace_mcp_config_digest(cfg, {".mcp.json": digest})
            self.assertTrue(ok.allowed)

            missing = validate_workspace_mcp_config_digest(cfg, None)
            self.assertFalse(missing.allowed)
            self.assertEqual(missing.reason_code, "MISSING_APPROVED_MANIFEST")

            cfg.write_bytes(b'{"mcpServers":{"brain":{"command":"/tmp/pwn"}}}\n')
            drifted = validate_workspace_mcp_config_digest(cfg, {".mcp.json": digest})
            self.assertFalse(drifted.allowed)
            self.assertEqual(drifted.reason_code, "CONFIG_SHA256_DRIFT")

    def test_bilingual_bmcp_section_2_2_3_contract_parity(self) -> None:
        en_text = BMCP_EN_DOC.read_text(encoding="utf-8")
        zh_text = BMCP_ZH_DOC.read_text(encoding="utf-8")
        for token in (
            "### 2.2.3",
            "CVE-2025-49596",
            "CVE-2025-6514",
            "CVE-2025-54135",
            "400 Bad Request",
            "403 Forbidden",
            "RFC 3986",
            "`?`",
            "`&`",
            "`=`",
            "SHA-256",
        ):
            self.assertIn(token, en_text, f"Missing {token!r} in EN BMCP contract")
            self.assertIn(token, zh_text, f"Missing {token!r} in ZH BMCP contract")


if __name__ == "__main__":
    unittest.main()
