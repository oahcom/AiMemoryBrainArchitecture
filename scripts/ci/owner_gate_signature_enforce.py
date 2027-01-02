#!/usr/bin/env python3
"""Compatibility entrypoint for signed Owner Gate receipts on legacy code.

Native release-branch Owner Gate scripts delegate to themselves. The older main
script gains signature verification and OIDC trigger behavior through this
module without editing the structurally divergent pr-gate workflow.
"""

from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

try:
    from markdown_strip import strip_markdown_blocks
except ModuleNotFoundError:
    from scripts.ci.markdown_strip import strip_markdown_blocks

SIGNING_PUBKEY_ENV = "AIMBA_OWNER_GATE_SIGNING_PUBKEY"
REQUIRE_SIG_ENV = "AIMBA_OWNER_GATE_REQUIRE_SIG"
TRIGGER_URL_ENV = "AIMBA_OWNER_GATE_TRIGGER_URL"
TRIGGER_AUDIENCE_ENV = "AIMBA_OWNER_GATE_OIDC_AUDIENCE"
DEFAULT_TRIGGER_AUDIENCE = "https://so-mcp.oachom0831.xyz/v1/owner-gate/trigger"
DEFAULT_TRUSTED_LOGINS = frozenset({"oahcom", "aimba-release-train", "github-actions[bot]"})
_RECEIPT_SIG_DOMAIN = "aimba-owner-gate-receipt-v1"
_SIG_HEX_RE = re.compile(r"^[0-9a-f]{128}$")
_NO_AUTO_TRIGGER_STATUSES = frozenset(
    {"changes_requested", "rejected", "owner_reject", "owner_rejected"}
)
_TRUTHY = frozenset({"1", "true", "yes", "on"})

# Fallback trust anchor for the legacy main workflow, which does not forward
# repository variables to the Owner Gate step (verified 2027-01-02). Explicit
# environment configuration always takes precedence.
PINNED_SIGNING_PUBKEY = (
    "-----BEGIN PUBLIC KEY-----\n"
    "MCowBQYDK2VwAyEAAJB62esZqoditDp+YUC2I390V/lEJh+5vFsOCRecHUs=\n"
    "-----END PUBLIC KEY-----"
)

RECEIPT_LINE_RE = re.compile(
    r"^[ \t]*<!--\s*aimba-owner-gate:\s*"
    r"run=(?P<run>[12])/2\s+"
    r"head=(?P<head>[0-9a-fA-F]{40})"
    r"(?:\s+fp=(?P<fp_before>[0-9a-fA-F]{16,64}))?"
    r"\s+status=(?P<status>passed|changes_requested|auto_bypassed|rejected|owner_reject|owner_rejected)"
    r"(?:\s+fp=(?P<fp_after>[0-9a-fA-F]{16,64}))?"
    r"(?:\s+sig=(?P<sig>[0-9a-fA-F]{128}))?"
    r"\s*-->[ \t]*$"
)


class GateCompatibilityError(Exception):
    """Fail-closed metadata or configuration error in the compatibility path."""


@dataclass(frozen=True)
class SignedReceipt:
    run: int
    head: str
    status: str
    fp: str | None = None
    sig: str | None = None


def _is_truthy(value: str | None) -> bool:
    return (value or "").strip().lower() in _TRUTHY


def normalize_public_key_pem(raw_pubkey: str) -> bytes:
    """Accept PEM text or base64-encoded PEM text and return PEM bytes."""
    cleaned = (raw_pubkey or "").strip()
    if not cleaned:
        raise GateCompatibilityError("Empty Ed25519 signing public key")
    if "BEGIN PUBLIC KEY" in cleaned:
        return (cleaned + "\n").encode("utf-8")
    try:
        decoded = base64.b64decode(cleaned, validate=True)
    except Exception as exc:
        raise GateCompatibilityError(
            "Invalid AIMBA_OWNER_GATE_SIGNING_PUBKEY format"
        ) from exc
    if b"BEGIN PUBLIC KEY" in decoded:
        return decoded
    raise GateCompatibilityError("Unsupported AIMBA_OWNER_GATE_SIGNING_PUBKEY encoding")


def signing_policy() -> tuple[bytes | None, bool]:
    """Return (public_key_pem_or_none, require_signature) for the legacy path."""
    pub_configured = SIGNING_PUBKEY_ENV in os.environ
    require_configured = REQUIRE_SIG_ENV in os.environ
    raw_pub = (os.environ.get(SIGNING_PUBKEY_ENV) or "").strip()
    raw_require = (os.environ.get(REQUIRE_SIG_ENV) or "").strip()
    if not raw_pub and not raw_require and not pub_configured and not require_configured:
        return normalize_public_key_pem(PINNED_SIGNING_PUBKEY), True
    require_sig = _is_truthy(raw_require)
    if not raw_pub:
        if require_sig:
            raise GateCompatibilityError(
                f"{REQUIRE_SIG_ENV}=1 requires {SIGNING_PUBKEY_ENV} to be configured"
            )
        return None, False
    return normalize_public_key_pem(raw_pub), True


def canonical_receipt_payload(event: dict[str, Any], receipt: SignedReceipt) -> bytes:
    """Build canonical UTF-8 payload matching the release-train Ed25519 signer."""
    norm_repo = str(event["repo"]).strip().lower()
    pr_number = int(event["number"])
    norm_head = receipt.head.strip().lower()
    norm_status = receipt.status.strip().lower()
    norm_fp = (receipt.fp or "").strip().lower()
    lines = (
        _RECEIPT_SIG_DOMAIN,
        f"repo={norm_repo}",
        f"pr={pr_number}",
        f"run={receipt.run}/2",
        f"head={norm_head}",
        f"status={norm_status}",
        f"fp={norm_fp}",
    )
    return "\n".join(lines).encode("utf-8")


def verify_receipt_signature(
    event: dict[str, Any], receipt: SignedReceipt, public_key_pem: bytes
) -> bool:
    """Verify an Ed25519 signature using cryptography or the openssl CLI."""
    sig_hex = (receipt.sig or "").strip().lower()
    if not _SIG_HEX_RE.fullmatch(sig_hex):
        return False
    sig_bytes = bytes.fromhex(sig_hex)
    payload = canonical_receipt_payload(event, receipt)
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.hazmat.primitives.serialization import load_pem_public_key

        key = load_pem_public_key(public_key_pem)
        if not isinstance(key, Ed25519PublicKey):
            return False
        try:
            key.verify(sig_bytes, payload)
            return True
        except InvalidSignature:
            return False
    except ImportError:
        pass
    except Exception:
        return False

    with tempfile.TemporaryDirectory(prefix="aimba_verify_") as tmp:
        pub_file = Path(tmp) / "pub.pem"
        msg_file = Path(tmp) / "msg.bin"
        sig_file = Path(tmp) / "sig.bin"
        pub_file.write_bytes(public_key_pem)
        msg_file.write_bytes(payload)
        sig_file.write_bytes(sig_bytes)
        try:
            proc = subprocess.run(
                [
                    "openssl", "pkeyutl", "-verify",
                    "-pubin", "-inkey", str(pub_file),
                    "-rawin", "-in", str(msg_file),
                    "-sigfile", str(sig_file),
                ],
                capture_output=True,
                timeout=10,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return False
        return proc.returncode == 0


def is_trusted_comment(comment: Any, trusted_logins: frozenset[str]) -> bool:
    """Trust comments strictly by explicit login allowlist."""
    if not isinstance(comment, dict):
        return False
    user = comment.get("user")
    if not isinstance(user, dict):
        return False
    login = user.get("login")
    return isinstance(login, str) and login.strip().lower() in trusted_logins


def extract_trusted_receipts(
    comments: list[dict[str, Any]],
    trusted_logins: frozenset[str] | None = None,
    *,
    event: dict[str, Any] | None = None,
    signing_pubkey_pem: bytes | None = None,
    require_signature: bool = False,
) -> list[SignedReceipt]:
    """Extract signature-verified owner-gate receipts from trusted comments."""
    logins = DEFAULT_TRUSTED_LOGINS if trusted_logins is None else trusted_logins
    enforce_sig = require_signature or signing_pubkey_pem is not None
    if enforce_sig and (signing_pubkey_pem is None or event is None):
        raise GateCompatibilityError(
            "Signature verification requested without public key or event context"
        )
    receipts: list[SignedReceipt] = []
    for comment in comments:
        if not is_trusted_comment(comment, logins):
            continue
        body = comment.get("body")
        if not isinstance(body, str) or not body:
            continue
        for line in strip_markdown_blocks(body):
            match = RECEIPT_LINE_RE.fullmatch(line)
            if not match:
                continue
            fp_before = match.group("fp_before")
            fp_after = match.group("fp_after")
            if fp_before and fp_after:
                continue
            fp_val = (fp_before or fp_after).lower() if (fp_before or fp_after) else None
            sig_raw = match.group("sig")
            receipt = SignedReceipt(
                int(match.group("run")),
                match.group("head").lower(),
                match.group("status"),
                fp=fp_val,
                sig=sig_raw.lower() if sig_raw else None,
            )
            if enforce_sig and not verify_receipt_signature(
                event, receipt, signing_pubkey_pem  # type: ignore[arg-type]
            ):
                continue
            receipts.append(receipt)
    return receipts


def should_trigger_owner_review(receipts: list[Any], gate_code: int) -> tuple[bool, str]:
    """Return (should_trigger, reason) for the immediate OIDC review trigger."""
    if gate_code == 0:
        return False, "gate_passed"
    if not receipts:
        return True, "missing_receipt"
    latest_status = receipts[-1].status.strip().lower()
    if latest_status in _NO_AUTO_TRIGGER_STATUSES:
        return False, f"awaiting_human_action:{latest_status}"
    return True, f"stale_{latest_status}"


def trigger_owner_gate_if_configured(
    event: dict[str, Any],
    *,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> tuple[bool, str]:
    """Send a best-effort GitHub Actions OIDC POST to the review trigger endpoint."""
    trigger_url = (os.environ.get(TRIGGER_URL_ENV) or "").strip()
    if not trigger_url:
        return False, "trigger_url_unset"
    oidc_url = (os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL") or "").strip()
    oidc_req_token = (os.environ.get("ACTIONS_ID_TOKEN_REQUEST_TOKEN") or "").strip()
    if not trigger_url.startswith("https://"):
        return False, "trigger_url_not_https"
    if not oidc_url or not oidc_req_token:
        return False, "oidc_env_unavailable"
    if not oidc_url.startswith("https://"):
        return False, "oidc_url_not_https"
    audience = (os.environ.get(TRIGGER_AUDIENCE_ENV) or "").strip() or DEFAULT_TRIGGER_AUDIENCE
    sep = "&" if "?" in oidc_url else "?"
    token_url = f"{oidc_url}{sep}audience={urllib.parse.quote(audience, safe='')}"
    token_req = urllib.request.Request(
        token_url,
        headers={
            "Authorization": f"Bearer {oidc_req_token}",
            "Accept": "application/json",
        },
        method="GET",
    )
    try:
        with opener(token_req, timeout=8) as resp:
            tok_data = json.loads(resp.read().decode("utf-8"))
        jwt_token = str(tok_data.get("value") or "").strip()
        if not jwt_token:
            return False, "oidc_token_empty"
        body = json.dumps(
            {
                "repo": event["repo"],
                "pr_number": event["number"],
                "head_sha": event["head_sha"],
            },
            separators=(",", ":"),
        ).encode("utf-8")
        trig_req = urllib.request.Request(
            trigger_url,
            data=body,
            headers={
                "Authorization": f"Bearer {jwt_token}",
                "Content-Type": "application/json",
                "User-Agent": "aimba-release-owner-gate",
            },
            method="POST",
        )
        with opener(trig_req, timeout=8) as resp:
            status = int(getattr(resp, "status", 0))
            return (200 <= status < 300), f"http_{status}"
    except Exception as exc:
        return False, f"trigger_error:{type(exc).__name__}"


def _legacy_main(module_globals: dict[str, Any]) -> int:
    raw_args = list(sys.argv[1:])
    trigger_only = "--trigger-only" in raw_args
    args = [a for a in raw_args if a != "--trigger-only"]
    event_path = args[0] if args else os.environ.get("GITHUB_EVENT_PATH", "")
    if not event_path:
        print(
            "::error::Release PR Owner Gate failed closed: GITHUB_EVENT_PATH is not set.",
            file=sys.stderr,
        )
        return 1
    write_summary = module_globals["_write_summary"]
    gate_error = module_globals["GateError"]
    try:
        event = module_globals["parse_event"](event_path)
        logins = module_globals["trusted_logins_from_env"]()
        token = os.environ.get("GITHUB_TOKEN", "")
        api_url = os.environ.get("GITHUB_API_URL", module_globals["DEFAULT_API_URL"])
        skipped = module_globals["check_skip"](
            event,
            logins,
            commits_loader=lambda: module_globals["fetch_pr_commits"](
                repo=event["repo"],
                pr_number=event["number"],
                token=token,
                api_url=api_url,
            ),
        )
        if skipped is not None:
            code, msg = skipped
        else:
            comments = module_globals["fetch_pr_comments"](
                repo=event["repo"],
                pr_number=event["number"],
                token=token,
                api_url=api_url,
            )
            signing_pubkey_pem, require_sig = signing_policy()
            receipts = extract_trusted_receipts(
                comments,
                logins,
                event=event,
                signing_pubkey_pem=signing_pubkey_pem,
                require_signature=require_sig,
            )
            legacy_receipts = [
                module_globals["OwnerReceipt"](r.run, r.head, r.status) for r in receipts
            ]
            code, msg = module_globals["evaluate_receipts"](event, legacy_receipts)
            do_trigger, trig_reason = should_trigger_owner_review(receipts, code)
            if do_trigger:
                triggered, trig_detail = trigger_owner_gate_if_configured(event)
                if triggered:
                    print(
                        f"[owner-gate] Immediate review trigger accepted "
                        f"({trig_detail}, reason={trig_reason})."
                    )
                    if trigger_only:
                        write_summary(
                            f"### Release PR Owner Gate OIDC Trigger: ACCEPTED\n\n"
                            f"Immediate review trigger accepted "
                            f"(`{trig_detail}`, reason=`{trig_reason}`).\n"
                        )
                elif trigger_only:
                    if trig_detail == "trigger_url_unset":
                        warn_msg = (
                            f"Release PR Owner Gate OIDC trigger skipped ({trig_detail}, "
                            f"reason={trig_reason}): set {TRIGGER_URL_ENV} to enable immediate "
                            f"OIDC triggering."
                        )
                        print(f"::warning::{warn_msg}", file=sys.stderr)
                        write_summary(
                            f"### Release PR Owner Gate OIDC Trigger: WARNING\n\n{warn_msg}\n"
                        )
                    else:
                        err_msg = (
                            f"Release PR Owner Gate OIDC trigger failed ({trig_detail}, "
                            f"reason={trig_reason}): verify {TRIGGER_URL_ENV}, vm-43-ubuntu "
                            f"127.0.0.1:8794 health, and GitHub Actions OIDC configuration."
                        )
                        print(f"::error::{err_msg}", file=sys.stderr)
                        write_summary(
                            f"### Release PR Owner Gate OIDC Trigger: FAILED\n\n{err_msg}\n"
                        )
                        return 1
                elif trig_detail != "trigger_url_unset":
                    print(
                        f"[owner-gate] WARNING: immediate review trigger skipped/failed "
                        f"({trig_detail}).",
                        file=sys.stderr,
                    )
            elif trigger_only and code != 0:
                print(f"[owner-gate-trigger] OIDC trigger suppressed ({trig_reason}).")
    except (gate_error, GateCompatibilityError) as exc:
        msg = f"Release PR Owner Gate failed closed: {exc}"
        print(f"::error::{msg}", file=sys.stderr)
        write_summary(f"### Release PR Owner Gate: FAILED CLOSED\n\n{msg}\n")
        return 1
    if trigger_only:
        print(f"[owner-gate-trigger] trigger-only complete (gate_code={code}): {msg}")
        return 0
    if code != 0:
        print(f"::error::{msg}", file=sys.stderr)
        write_summary(f"### Release PR Owner Gate: BLOCKED\n\n{msg}\n")
    else:
        print(msg)
        write_summary(f"### Release PR Owner Gate: PASSED\n\n{msg}\n")
    return code


def entry(main_func: Callable[[], int]) -> int:
    """Delegate native release gates; upgrade the legacy main gate at runtime."""
    module_globals = getattr(main_func, "__globals__", {})
    if {
        "SIGNING_PUBKEY_ENV",
        "verify_receipt_signature",
        "trigger_owner_gate_if_configured",
    } <= set(module_globals):
        return main_func()
    return _legacy_main(module_globals)
