#!/usr/bin/env python3
"""Check the Rust workspace dependency DAG against the V3 frozen matrix.

Source of EXPECTED: Issue #2180, V3 frozen matrix.

Exit codes:
    0: Complete consistency: no unexpected, missing, or layer-violation edges.
    1: Architecture mismatch: at least one of the three difference classes
       (UNEXPECTED_EDGE, MISSING_EDGE, LAYER_VIOLATION) is non-empty.
    2: Parsing or workspace validation failure. This is distinct from
       architectural inconsistency.

Only Python standard-library modules are used.
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------------------
# V3 frozen matrix, Issue #2180.
#
# Each pair means: source crate -> dependency crate.
#
# brain-cli is a partially specified composition root. The frozen matrix
# says "memory-runtime + adapters" without enumerating all adapter edges.
# Therefore, memory-runtime is enforced as an explicit expected edge, while
# other brain-cli outgoing edges are exempt from UNEXPECTED_EDGE comparison.
# They remain subject to layer checking.
#
# Optional dependencies inside [dependencies] count as normal edges.
# Their optional flag is retained for auditing and future ratcheting.
# Default-feature activation does not change the frozen dependency graph.
#
# agent-integration -> memory-runtime is explicitly required by #2180,
# despite crossing from L3 to L4. Layer violations are evaluated exclusively
# against ACTUAL, never EXPECTED. Contradictory expected edges are exposed
# through expected_layer_warnings.
#
# bmcp-server retains all nine frozen dependencies. Missing migration edges
# must be reported rather than hidden by weakening EXPECTED.
# ---------------------------------------------------------------------------

EXPECTED: dict[str, set[str]] = {
    "memory-domain": set(),
    "memory-storage": {
        "memory-domain",
    },
    "memory-event-store": {
        "memory-domain",
    },
    "memory-authorization": {
        "memory-domain",
    },
    "memory-context": {
        "memory-domain",
    },
    "memory-storage-sqlite": {
        "memory-storage",
        "memory-domain",
    },
    "memory-event-store-sqlite": {
        "memory-event-store",
        "memory-storage-sqlite",
        "memory-domain",
    },
    "memory-store": {
        "memory-storage",
        "memory-event-store",
        "memory-domain",
    },
    "memory-runtime": {
        "memory-domain",
        "memory-authorization",
        "memory-store",
    },
    "memory-compiler": {
        "memory-domain",
        "memory-context",
        "memory-authorization",
        "memory-store",
        "memory-event-store",
    },
    "agent-integration": {
        "memory-domain",
        "memory-runtime",
    },
    "bmcp-protocol": set(),
    "bmcp-server": {
        "bmcp-protocol",
        "memory-domain",
        "memory-authorization",
        "memory-storage",
        "memory-event-store",
        "memory-storage-sqlite",
        "memory-event-store-sqlite",
        "memory-store",
        "memory-runtime",
    },
    "brain-cli": {
        "memory-runtime",
    },
    "brain-bench": set(),
}

# brain-cli's expected set is intentionally non-exhaustive.
NON_EXHAUSTIVE_EXPECTED_SOURCES = {
    "brain-cli",
}

# Benchmark-only package: a workspace member, but not a DAG layer node.
OUT_OF_SCOPE = {
    "brain-bench",
}

# Layer assignments from the V3 rules_version 3 layer model.
# This script intentionally owns its own copy.
LAYERS: dict[str, int] = {
    "memory-domain": 0,

    "memory-storage": 1,
    "memory-event-store": 1,
    "memory-authorization": 1,
    "bmcp-protocol": 1,

    "memory-storage-sqlite": 2,
    "memory-context": 2,

    "memory-event-store-sqlite": 3,
    "memory-store": 3,
    "agent-integration": 3,

    "memory-runtime": 4,
    "memory-compiler": 4,
    "brain-cli": 4,
    "bmcp-server": 4,
}

EXPECTED_CRATES = set(EXPECTED)

EXPECTED_EDGE_PAIRS = {
    (source, target)
    for source, targets in EXPECTED.items()
    for target in targets
}

EXPECTED_LAYER_WARNINGS = [
    {
        "from": source,
        "to": target,
        "from_layer": LAYERS[source],
        "to_layer": LAYERS[target],
        "reason": "EXPECTED_EDGE_CROSSES_UPWARD_LAYER_BOUNDARY",
    }
    for source, target in sorted(EXPECTED_EDGE_PAIRS)
    if source in LAYERS
    and target in LAYERS
    and LAYERS[source] < LAYERS[target]
]


@dataclass(frozen=True, order=True)
class Edge:
    from_: str
    to: str
    optional: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "from": self.from_,
            "to": self.to,
            "optional": self.optional,
        }


class ValidationError(Exception):
    """A workspace or manifest cannot be validated."""


def read_toml(path: Path) -> dict[str, Any]:
    """Read TOML, accepting an optional UTF-8 BOM.

    Cargo accepts UTF-8 BOM-prefixed manifests. tomllib.loads() expects
    a decoded string without the BOM, so decode with utf-8-sig first.
    Invalid UTF-8 and genuine TOML syntax errors remain exit-code-2 errors.
    """
    try:
        raw = path.read_bytes()
    except FileNotFoundError as exc:
        raise ValidationError(
            f"Missing Cargo.toml: {path}"
        ) from exc
    except PermissionError as exc:
        raise ValidationError(
            f"Cannot read Cargo.toml: {path}: {exc}"
        ) from exc
    except OSError as exc:
        raise ValidationError(
            f"Cannot access Cargo.toml: {path}: {exc}"
        ) from exc

    try:
        # utf-8-sig removes EF BB BF when present and behaves like UTF-8
        # otherwise. It does not suppress invalid UTF-8 sequences.
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValidationError(
            f"Invalid UTF-8 in {path}: {exc}"
        ) from exc

    try:
        return tomllib.loads(content)
    except tomllib.TOMLDecodeError as exc:
        raise ValidationError(
            f"Invalid TOML in {path}: {exc}"
        ) from exc


def resolve_workspace_members(
    root_manifest: dict[str, Any],
) -> list[Path]:
    """Resolve workspace member paths and validate their manifests."""
    workspace = root_manifest.get("workspace")

    if not isinstance(workspace, dict):
        raise ValidationError(
            "Root Cargo.toml does not contain [workspace]."
        )

    members = workspace.get("members")

    if not isinstance(members, list) or not members:
        raise ValidationError(
            "[workspace].members must be a non-empty array."
        )

    resolved: set[Path] = set()

    for member in members:
        if not isinstance(member, str):
            raise ValidationError(
                f"Invalid workspace member entry: {member!r}"
            )

        if any(char in member for char in "*?["):
            matches = [
                path
                for path in ROOT.glob(member)
                if path.is_dir()
            ]
        else:
            matches = [ROOT / member]

        if not matches:
            raise ValidationError(
                f"Workspace member pattern matched nothing: {member}"
            )

        for path in matches:
            try:
                resolved_path = path.resolve(strict=True)
            except OSError as exc:
                raise ValidationError(
                    f"Workspace member does not exist: {path}"
                ) from exc

            if not resolved_path.is_dir():
                raise ValidationError(
                    f"Workspace member is not a directory: {path}"
                )

            manifest_path = resolved_path / "Cargo.toml"

            if not manifest_path.is_file():
                raise ValidationError(
                    f"Workspace member Cargo.toml missing: {manifest_path}"
                )

            resolved.add(resolved_path)

    return sorted(resolved)


def package_name(
    manifest: dict[str, Any],
    manifest_path: Path,
) -> str:
    package = manifest.get("package")

    if not isinstance(package, dict):
        raise ValidationError(
            f"Workspace member has no [package]: {manifest_path}"
        )

    name = package.get("name")

    if not isinstance(name, str) or not name.strip():
        raise ValidationError(
            f"Invalid [package].name in {manifest_path}"
        )

    return name


def validate_workspace_packages(
    packages: dict[str, Path],
) -> None:
    """Ensure the actual workspace has precisely the frozen crate set."""
    actual_names = set(packages)

    missing = sorted(EXPECTED_CRATES - actual_names)
    unknown = sorted(actual_names - EXPECTED_CRATES)

    if missing or unknown:
        details = []

        if missing:
            details.append(
                "missing expected workspace packages: "
                + ", ".join(missing)
            )

        if unknown:
            details.append(
                "unknown workspace packages: "
                + ", ".join(unknown)
            )

        raise ValidationError("; ".join(details))


def dependency_package_name(
    dependency_name: str,
    specification: Any,
    manifest_path: Path,
) -> tuple[str, bool]:
    """Extract the effective Cargo package name and optional flag."""
    if isinstance(specification, str):
        return dependency_name, False

    if not isinstance(specification, dict):
        raise ValidationError(
            f"Invalid dependency specification "
            f"{dependency_name!r} in {manifest_path}"
        )

    actual_name = specification.get("package", dependency_name)
    optional = specification.get("optional", False)

    if not isinstance(actual_name, str) or not actual_name.strip():
        raise ValidationError(
            f"Invalid package name for dependency "
            f"{dependency_name!r} in {manifest_path}"
        )

    if not isinstance(optional, bool):
        raise ValidationError(
            f"Invalid optional flag for dependency "
            f"{dependency_name!r} in {manifest_path}"
        )

    return actual_name, optional


def is_workspace_path_dependency(
    specification: Any,
    manifest_path: Path,
) -> bool:
    """Identify path dependencies that resolve inside this workspace."""
    if not isinstance(specification, dict):
        return False

    dependency_path = specification.get("path")

    if not isinstance(dependency_path, str):
        return False

    resolved = (
        manifest_path.parent / dependency_path
    ).resolve()

    try:
        resolved.relative_to(ROOT)
    except ValueError:
        return False

    return True


def collect_dependencies(
    crate: str,
    manifest: dict[str, Any],
    manifest_path: Path,
    workspace_packages: set[str],
    section: str,
) -> tuple[set[Edge], list[str]]:
    """Collect internal dependencies from a Cargo dependency section."""
    dependencies = manifest.get(section, {})

    if dependencies is None:
        return set(), []

    if not isinstance(dependencies, dict):
        raise ValidationError(
            f"[{section}] must be a TOML table in {manifest_path}"
        )

    edges: set[Edge] = set()
    errors: list[str] = []

    for dependency_name, specification in dependencies.items():
        if not isinstance(dependency_name, str):
            raise ValidationError(
                f"Invalid dependency name in {manifest_path}"
            )

        # Inherited dependencies are resolved in a separate pass.
        # Skipping them here prevents duplicate edges and ensures their
        # optional flag comes from the workspace dependency declaration.
        if (
            isinstance(specification, dict)
            and specification.get("workspace") is True
        ):
            continue

        actual_name, optional = dependency_package_name(
            dependency_name,
            specification,
            manifest_path,
        )

        if actual_name in workspace_packages:
            edges.add(
                Edge(
                    from_=crate,
                    to=actual_name,
                    optional=optional,
                )
            )
            continue

        if is_workspace_path_dependency(
            specification,
            manifest_path,
        ):
            errors.append(
                f"{crate} -> {actual_name}: "
                f"workspace path dependency references unknown crate"
            )

    return edges, errors


def analyze_workspace() -> dict[str, Any]:
    """Parse workspace manifests and construct actual dependency graphs."""
    root_manifest_path = ROOT / "Cargo.toml"
    root_manifest = read_toml(root_manifest_path)

    member_paths = resolve_workspace_members(root_manifest)

    manifests: dict[str, tuple[dict[str, Any], Path]] = {}

    for member_path in member_paths:
        manifest_path = member_path / "Cargo.toml"
        manifest = read_toml(manifest_path)
        name = package_name(manifest, manifest_path)

        if name in manifests:
            raise ValidationError(
                f"Duplicate workspace package name: {name}"
            )

        manifests[name] = (manifest, manifest_path)

    validate_workspace_packages(
        {
            name: path
            for name, (_, path) in manifests.items()
        }
    )

    workspace_packages = set(manifests)

    normal_edges: set[Edge] = set()
    dev_edges: set[Edge] = set()
    build_edges: set[Edge] = set()

    errors: list[str] = []

    for crate, (manifest, manifest_path) in sorted(
        manifests.items()
    ):
        for section, destination in (
            ("dependencies", normal_edges),
            ("dev-dependencies", dev_edges),
            ("build-dependencies", build_edges),
        ):
            edges, section_errors = collect_dependencies(
                crate,
                manifest,
                manifest_path,
                workspace_packages,
                section,
            )

            destination.update(edges)
            errors.extend(section_errors)

    if errors:
        raise ValidationError("; ".join(sorted(errors)))

    # Resolve dependency.workspace = true using [workspace.dependencies].
    workspace_dependencies = (
        root_manifest
        .get("workspace", {})
        .get("dependencies", {})
    )

    if not isinstance(workspace_dependencies, dict):
        raise ValidationError(
            "[workspace.dependencies] must be a TOML table."
        )

    for crate, (manifest, manifest_path) in sorted(
        manifests.items()
    ):
        for section, destination in (
            ("dependencies", normal_edges),
            ("dev-dependencies", dev_edges),
            ("build-dependencies", build_edges),
        ):
            dependencies = manifest.get(section, {})

            if not isinstance(dependencies, dict):
                continue

            for dependency_name, specification in dependencies.items():
                if not isinstance(specification, dict):
                    continue

                if specification.get("workspace") is not True:
                    continue

                inherited = workspace_dependencies.get(
                    dependency_name
                )

                if inherited is None:
                    raise ValidationError(
                        f"{crate}: dependency {dependency_name!r} "
                        f"uses workspace = true but is absent from "
                        f"[workspace.dependencies] in {root_manifest_path}"
                    )

                actual_name, optional = dependency_package_name(
                    dependency_name,
                    inherited,
                    root_manifest_path,
                )

                if actual_name in workspace_packages:
                    destination.add(
                        Edge(
                            from_=crate,
                            to=actual_name,
                            optional=optional,
                        )
                    )
                elif is_workspace_path_dependency(
                    inherited,
                    root_manifest_path,
                ):
                    raise ValidationError(
                        f"{crate} -> {actual_name}: "
                        "workspace path dependency references unknown crate"
                    )

    return {
        "actual_edges": sorted(normal_edges),
        "dev_edges": sorted(dev_edges),
        "build_edges": sorted(build_edges),
        "workspace_members": sorted(workspace_packages),
    }


def layer_violation(edge: Edge) -> dict[str, Any] | None:
    """Return a violation when a lower layer depends on a higher layer."""
    source_layer = LAYERS.get(edge.from_)
    target_layer = LAYERS.get(edge.to)

    if source_layer is None or target_layer is None:
        return None

    if source_layer >= target_layer:
        return None

    return {
        **edge.to_dict(),
        "from_layer": source_layer,
        "to_layer": target_layer,
        "reason": "LOWER_LAYER_DEPENDS_ON_HIGHER_LAYER",
    }


def compare(
    actual_edges: list[Edge],
) -> dict[str, Any]:
    """Compare ACTUAL against EXPECTED with mutually exclusive classes."""
    actual_pairs = {
        (edge.from_, edge.to)
        for edge in actual_edges
    }

    unexpected_edges: list[dict[str, Any]] = []
    layer_violations: list[dict[str, Any]] = []

    for edge in actual_edges:
        violation = layer_violation(edge)

        if violation is not None:
            # Layer violations take precedence over unexpected edges.
            # Thus an actual edge can never occupy both classifications.
            layer_violations.append(violation)
            continue

        if (
            (edge.from_, edge.to) not in EXPECTED_EDGE_PAIRS
            and edge.from_ not in NON_EXHAUSTIVE_EXPECTED_SOURCES
        ):
            unexpected_edges.append(edge.to_dict())

    # Edge identity is determined by endpoints. optional is implementation
    # metadata and does not make an expected endpoint a different edge.
    missing_edges = [
        {
            "from": source,
            "to": target,
        }
        for source, target in sorted(EXPECTED_EDGE_PAIRS)
        if (source, target) not in actual_pairs
    ]

    expected_edges = [
        {
            "from": source,
            "to": target,
            "optional": False,
        }
        for source, target in sorted(EXPECTED_EDGE_PAIRS)
    ]

    counts = {
        "actual_edges": len(actual_edges),
        "expected_edges": len(expected_edges),
        "unexpected_edges": len(unexpected_edges),
        "missing_edges": len(missing_edges),
        "layer_violations": len(layer_violations),
        "dev_edges": None,
        "build_edges": None,
        "expected_layer_warnings": len(
            EXPECTED_LAYER_WARNINGS
        ),
    }

    # Zero means complete consistency. Any one of the three difference
    # classes makes the result an architectural mismatch.
    exit_code = (
        1
        if unexpected_edges or missing_edges or layer_violations
        else 0
    )

    status = "PASS" if exit_code == 0 else "FAIL"

    return {
        "status": status,
        "actual_edges": [
            edge.to_dict()
            for edge in actual_edges
        ],
        "expected_edges": expected_edges,
        "unexpected_edges": unexpected_edges,
        "missing_edges": missing_edges,
        "layer_violations": layer_violations,
        "expected_layer_warnings": EXPECTED_LAYER_WARNINGS,
        "non_exhaustive_expected_sources": sorted(
            NON_EXHAUSTIVE_EXPECTED_SOURCES
        ),
        "counts": counts,
        "exit_code": exit_code,
    }


def error_result(message: str) -> dict[str, Any]:
    return {
        "status": "ERROR",
        "error": message,
        "actual_edges": [],
        "expected_edges": [
            {
                "from": source,
                "to": target,
                "optional": False,
            }
            for source, target in sorted(EXPECTED_EDGE_PAIRS)
        ],
        "unexpected_edges": [],
        "missing_edges": [],
        "layer_violations": [],
        "expected_layer_warnings": EXPECTED_LAYER_WARNINGS,
        "non_exhaustive_expected_sources": sorted(
            NON_EXHAUSTIVE_EXPECTED_SOURCES
        ),
        "counts": {
            "actual_edges": 0,
            "expected_edges": len(EXPECTED_EDGE_PAIRS),
            "unexpected_edges": 0,
            "missing_edges": 0,
            "layer_violations": 0,
            "dev_edges": None,
            "build_edges": None,
            "expected_layer_warnings": len(
                EXPECTED_LAYER_WARNINGS
            ),
        },
        "exit_code": 2,
    }


def print_human(result: dict[str, Any]) -> None:
    print("Crate DAG check — #2180 V3 frozen matrix")
    print(f"Repository: {ROOT}")
    print(f"Status: {result['status']}")

    if result.get("error"):
        print(f"\nERROR: {result['error']}")
        print(f"Exit code: {result['exit_code']}")
        return

    counts = result["counts"]

    print(
        "\nCounts: "
        f"actual={counts['actual_edges']} "
        f"expected={counts['expected_edges']} "
        f"unexpected={counts['unexpected_edges']} "
        f"missing={counts['missing_edges']} "
        f"layer_violations={counts['layer_violations']}"
    )

    print(
        "\nNon-exhaustive expected sources: "
        + ", ".join(
            result["non_exhaustive_expected_sources"]
        )
    )

    for label, key in (
        ("UNEXPECTED_EDGE", "unexpected_edges"),
        ("MISSING_EDGE", "missing_edges"),
        ("LAYER_VIOLATION", "layer_violations"),
    ):
        entries = result[key]
        print(f"\n{label} ({len(entries)}):")

        if not entries:
            print("  None")
            continue

        for entry in entries:
            suffix = ""

            if entry.get("optional"):
                suffix += " [optional]"

            if "from_layer" in entry:
                suffix += (
                    f" [L{entry['from_layer']} -> "
                    f"L{entry['to_layer']}]"
                )

            print(
                f"  {entry['from']} -> {entry['to']}{suffix}"
            )

    warnings = result["expected_layer_warnings"]

    print(
        f"\nEXPECTED_LAYER_WARNING ({len(warnings)}):"
    )

    for warning in warnings:
        print(
            f"  {warning['from']} -> {warning['to']} "
            f"[L{warning['from_layer']} -> "
            f"L{warning['to_layer']}]"
        )

    print(f"\nExit code: {result['exit_code']}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Check Rust workspace crate dependencies against "
            "the #2180 V3 frozen dependency matrix."
        )
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Print structured JSON output.",
    )

    args = parser.parse_args()

    try:
        analysis = analyze_workspace()
        result = compare(analysis["actual_edges"])

        result["dev_edges"] = [
            edge.to_dict()
            for edge in analysis["dev_edges"]
        ]

        result["build_edges"] = [
            edge.to_dict()
            for edge in analysis["build_edges"]
        ]

        result["workspace_members"] = (
            analysis["workspace_members"]
        )

        result["counts"]["dev_edges"] = len(
            analysis["dev_edges"]
        )

        result["counts"]["build_edges"] = len(
            analysis["build_edges"]
        )

    except ValidationError as exc:
        result = error_result(str(exc))

    except Exception as exc:
        result = error_result(
            f"Unexpected validation failure: "
            f"{type(exc).__name__}: {exc}"
        )

    if args.json:
        print(
            json.dumps(
                result,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print_human(result)

        if result.get("dev_edges"):
            print(
                "\nDev-dependencies are excluded from "
                "normal DAG comparison."
            )

        if result.get("build_edges"):
            print(
                "\nBuild-dependencies are excluded from "
                "normal DAG comparison."
            )

    return result["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
