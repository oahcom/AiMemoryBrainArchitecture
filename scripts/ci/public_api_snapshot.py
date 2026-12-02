#!/usr/bin/env python3
"""Generate and check deterministic public API snapshots for workspace libraries."""

from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "scripts" / "ci" / "crate_layers.json"
SNAPSHOT_ROOT = ROOT / "scripts" / "ci" / "api-snapshot"

GENERATOR_VERSION = "0.53.0"
GENERATOR_TOOLCHAIN = "nightly-2026-11-30"
TARGET = "x86_64-unknown-linux-gnu"
FEATURE_SETS = ("default", "all-features")
REPORT_ROOT = ROOT / "target" / "public-api-snapshot"


class SnapshotError(Exception):
    """An error that prevents a reliable snapshot check."""


def run(
    command: list[str],
    *,
    cwd: Path = ROOT,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except OSError as exc:
        raise SnapshotError(f"cannot execute {command[0]!r}: {exc}") from exc

    if check and result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip()
        raise SnapshotError(
            f"command failed ({result.returncode}): {' '.join(command)}"
            + (f"\n{detail}" if detail else "")
        )
    return result


def load_config() -> dict[str, Any]:
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SnapshotError(f"cannot read {CONFIG}: {exc}") from exc


def workspace_packages(metadata: dict[str, Any]) -> list[dict[str, Any]]:
    member_ids = set(metadata.get("workspace_members", []))
    packages = [
        package
        for package in metadata.get("packages", [])
        if package.get("id") in member_ids
    ]
    return sorted(packages, key=lambda package: package["name"])


def library_packages(
    metadata: dict[str, Any],
    config: dict[str, Any],
) -> list[dict[str, Any]]:
    layer_names = {
        name
        for names in config["layers"].values()
        for name in names
    }
    out_of_scope_names = set(config.get("out_of_scope", {}).keys())
    expected_names = layer_names | out_of_scope_names

    packages = workspace_packages(metadata)
    actual_names = {package["name"] for package in packages}
    if actual_names != expected_names:
        missing = sorted(expected_names - actual_names)
        unexpected = sorted(actual_names - expected_names)
        raise SnapshotError(
            "workspace package set differs from crate_layers.json: "
            f"missing={missing}, unexpected={unexpected}"
        )

    libraries: list[dict[str, Any]] = []
    for package in packages:
        if package["name"] not in layer_names:
            continue
        targets = package.get("targets", [])
        if any(
            set(target.get("kind", []))
            & {"lib", "rlib", "dylib", "cdylib", "proc-macro"}
            for target in targets
        ):
            libraries.append(package)

    return libraries


def metadata_json() -> dict[str, Any]:
    result = run(["cargo", "+stable", "metadata", "--format-version", "1", "--no-deps"])
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise SnapshotError(f"cargo metadata returned invalid JSON: {exc}") from exc


def generator_version() -> str:
    result = run(["cargo", "+stable", "public-api", "--version"])
    match = re.search(r"\b(\d+\.\d+\.\d+)\b", result.stdout)
    if not match:
        raise SnapshotError(
            "cannot parse cargo-public-api version from "
            f"{result.stdout.strip()!r}"
        )
    version = match.group(1)
    if version != GENERATOR_VERSION:
        raise SnapshotError(
            f"cargo-public-api version mismatch: expected {GENERATOR_VERSION}, "
            f"found {version}"
        )
    return version


def generator_rustc_version() -> str:
    # This is the compiler used by cargo-public-api to produce rustdoc JSON.
    # Do not use `rustc --version`: the active stable toolchain installs and
    # launches the subcommand, but snapshot generation explicitly uses nightly.
    result = run(
        [
            "rustup",
            "run",
            GENERATOR_TOOLCHAIN,
            "rustc",
            "--version",
        ]
    )
    return result.stdout.strip()


def normalize_api_output(value: str) -> str:
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in value.split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines) + "\n"


def snapshot_header(feature_set: str, rustc_version: str) -> str:
    return (
        "# public-api-snapshot "
        f"generator={GENERATOR_VERSION} "
        f"rustc={rustc_version} "
        f"target={TARGET} "
        f"features={feature_set}"
    )


def snapshot_path(package_name: str, feature_set: str) -> Path:
    return SNAPSHOT_ROOT / f"{package_name}__{feature_set}.txt"


def generate_snapshot(
    package: dict[str, Any],
    feature_set: str,
    rustc_version: str,
) -> str:
    manifest_path = package["manifest_path"]
    command = [
        "cargo",
        f"+{GENERATOR_TOOLCHAIN}",
        "public-api",
        "--manifest-path",
        manifest_path,
        "--target",
        TARGET,
    ]
    if feature_set == "all-features":
        command.append("--all-features")

    result = run(command)
    api = normalize_api_output(result.stdout)
    return snapshot_header(feature_set, rustc_version) + "\n" + api


def write_snapshot(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def read_snapshot(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SnapshotError(f"cannot read snapshot {path}: {exc}") from exc


def write_report(name: str, content: str) -> None:
    REPORT_ROOT.mkdir(parents=True, exist_ok=True)
    (REPORT_ROOT / name).write_text(content, encoding="utf-8", newline="\n")


def all_snapshot_paths(packages: list[dict[str, Any]]) -> list[Path]:
    return [
        snapshot_path(package["name"], feature_set)
        for package in packages
        for feature_set in FEATURE_SETS
    ]


def run_mode(mode: str) -> int:
    config = load_config()
    metadata = metadata_json()
    packages = library_packages(metadata, config)

    expected_paths = all_snapshot_paths(packages)
    existing_paths = [path for path in expected_paths if path.exists()]
    rustc_version = generator_rustc_version()

    if mode == "check" and not existing_paths:
        mode = "bootstrap"
        print("No API golden files exist; bootstrapping the initial baseline.")

    if mode == "check" and len(existing_paths) != len(expected_paths):
        missing = [str(path.relative_to(ROOT)) for path in expected_paths if not path.exists()]
        raise SnapshotError(
            "partial API golden set; refusing implicit bootstrap. "
            f"Missing: {missing}"
        )

    generator_version()

    differences: list[str] = []
    created: list[str] = []

    for package in packages:
        for feature_set in FEATURE_SETS:
            path = snapshot_path(package["name"], feature_set)
            generated = generate_snapshot(package, feature_set, rustc_version)

            if mode == "bootstrap" and path.exists():
                continue

            if mode == "update" or mode == "bootstrap":
                write_snapshot(path, generated)
                created.append(str(path.relative_to(ROOT)))
                continue

            current = read_snapshot(path)

            # The header is a provenance contract. A different generator,
            # rustc, target, or feature set requires an explicit regeneration.
            current_header = current.split("\n", 1)[0]
            expected_header = generated.split("\n", 1)[0]
            if current_header != expected_header:
                raise SnapshotError(
                    f"snapshot provenance mismatch in {path.relative_to(ROOT)}:\n"
                    f"expected: {expected_header}\n"
                    f"actual:   {current_header}"
                )

            if current != generated:
                diff = difflib.unified_diff(
                    current.splitlines(keepends=True),
                    generated.splitlines(keepends=True),
                    fromfile=str(path.relative_to(ROOT)),
                    tofile=f"{path.relative_to(ROOT)} (generated)",
                )
                differences.extend(diff)

    if created:
        print(f"Created {len(created)} snapshot file(s):")
        for item in created:
            print(f"  {item}")
        if mode == "bootstrap":
            print("Initial API baseline bootstrapped; no comparison was performed.")
        return 0

    if differences:
        diff_text = "".join(differences)
        write_report("api-diff.txt", diff_text)
        print(diff_text, end="")
        print("Public API snapshots differ. Review the diff, then run --mode update.")
        return 1

    print(
        f"Public API snapshots PASS: {len(packages)} libraries × "
        f"{len(FEATURE_SETS)} feature sets = {len(expected_paths)} snapshots."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode",
        choices=("check", "update", "bootstrap"),
        default="check",
    )
    args = parser.parse_args()

    try:
        return run_mode(args.mode)
    except SnapshotError as exc:
        print(f"API_SNAPSHOT_ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
