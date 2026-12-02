#!/usr/bin/env python3
"""Check the Rust workspace dependency DAG against the #2180 V3 matrix.

Exit codes:
    0: Normal mode: complete consistency across all three difference classes.
       Legacy comparison mode: no authority conflicts.
    1: Normal mode: unexpected, missing, or layer-violation edges exist.
       Legacy comparison mode: at least one authority conflict exists.
    2: Cargo/workspace parsing or validation failure; additionally, legacy
       configuration failure is exit 2 when comparison mode is requested.

EXPECTED is the Owner-approved #2180 V3 frozen matrix. The legacy layering
configuration is an independent authority and is never used to weaken EXPECTED.
Only Python standard-library modules are required.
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
LEGACY_CONFIG_PATH = ROOT / "scripts" / "ci" / "crate_layers.json"


# ===========================================================================
# V3 frozen matrix — Issue #2180.
#
# Every pair means source crate -> dependency crate.
#
# brain-cli is a non-exhaustive composition root: the specification says
# "memory-runtime + adapters". Only memory-runtime is an explicit mandatory
# edge. Other brain-cli edges are excluded from V3 unexpected/missing
# comparison, but remain visible in ACTUAL and subject to layer checking.
#
# Optional dependencies in [dependencies] count as normal edges regardless
# of default-feature activation. Their optional attribute is retained.
#
# agent-integration -> memory-runtime is explicitly required by V3 even
# though it crosses L3 -> L4. Actual layer violations are evaluated against
# ACTUAL only. Expected cross-layer edges receive separate warnings.
#
# bmcp-server retains all nine V3 dependencies. Missing edges are not
# removed merely because the current implementation has not migrated.
# ===========================================================================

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

NON_EXHAUSTIVE_EXPECTED_SOURCES = {
    "brain-cli",
}

OUT_OF_SCOPE = {
    "brain-bench",
}

# Self-contained layer model. No read of crate_layers.json is needed for
# ordinary DAG comparison or ACTUAL layer-violation evaluation.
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


class ValidationError(Exception):
    """A Cargo workspace or manifest cannot be validated."""


class LegacyConfigError(Exception):
    """The legacy layering configuration cannot be interpreted."""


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


# ===========================================================================
# Cargo workspace parsing
# ===========================================================================

def read_toml(path: Path) -> dict[str, Any]:
    """Read TOML, accepting Cargo-compatible UTF-8 BOM-prefixed files."""
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ValidationError(
            f"Cannot read Cargo.toml {path}: {exc}"
        ) from exc

    try:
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

        # Resolve workspace-inherited dependencies in a separate pass.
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
        elif is_workspace_path_dependency(
            specification,
            manifest_path,
        ):
            errors.append(
                f"{crate} -> {actual_name}: "
                "workspace path dependency references unknown crate"
            )

    return edges, errors


def analyze_workspace() -> dict[str, Any]:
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

    sections = (
        ("dependencies", normal_edges),
        ("dev-dependencies", dev_edges),
        ("build-dependencies", build_edges),
    )

    for crate, (manifest, manifest_path) in sorted(
        manifests.items()
    ):
        for section, destination in sections:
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
        for section, destination in sections:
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


# ===========================================================================
# Legacy layering configuration
# ===========================================================================

def require_string_list(
    value: Any,
    description: str,
) -> list[str]:
    if (
        not isinstance(value, list)
        or any(not isinstance(item, str) for item in value)
    ):
        raise LegacyConfigError(
            f"{description} must be an array of strings"
        )
    return value


def parse_legacy_edge(
    value: Any,
    description: str,
) -> tuple[str, str]:
    if not isinstance(value, dict):
        raise LegacyConfigError(
            f"{description} must be an object"
        )

    source = value.get("from")
    target = value.get("to")

    if (
        not isinstance(source, str)
        or not source.strip()
        or not isinstance(target, str)
        or not target.strip()
    ):
        raise LegacyConfigError(
            f"{description} requires non-empty from/to strings"
        )

    return source, target


def expand_legacy_rules(
    layers: dict[str, list[str]],
    rules: list[dict[str, Any]],
) -> dict[tuple[str, str], set[str]]:
    """Expand layer, pair and adapter rules into forbidden endpoint pairs.

    Semantics:
      layer:
        Cartesian product of source_layers x target_layers.
      pair:
        The single from -> to pair.
      adapter:
        Cartesian product of source_layers x targets.

    Each forbidden pair retains every rule ID that prohibits it.
    """
    expanded: dict[tuple[str, str], set[str]] = {}

    def add_pair(
        source: str,
        target: str,
        rule_id: str,
    ) -> None:
        if source not in EXPECTED_CRATES:
            raise LegacyConfigError(
                f"Rule {rule_id}: unknown source crate {source!r}"
            )

        if target not in EXPECTED_CRATES:
            raise LegacyConfigError(
                f"Rule {rule_id}: unknown target crate {target!r}"
            )

        expanded.setdefault(
            (source, target),
            set(),
        ).add(rule_id)

    for index, rule in enumerate(rules):
        if not isinstance(rule, dict):
            raise LegacyConfigError(
                f"rules[{index}] must be an object"
            )

        rule_id = rule.get("id")
        kind = rule.get("kind")

        if not isinstance(rule_id, str) or not rule_id.strip():
            raise LegacyConfigError(
                f"rules[{index}] has no valid id"
            )

        if kind == "layer":
            source_layers = require_string_list(
                rule.get("source_layers"),
                f"{rule_id}.source_layers",
            )
            target_layers = require_string_list(
                rule.get("target_layers"),
                f"{rule_id}.target_layers",
            )

            for layer_name in source_layers + target_layers:
                if layer_name not in layers:
                    raise LegacyConfigError(
                        f"{rule_id}: unknown layer {layer_name!r}"
                    )

            for source_layer in source_layers:
                for target_layer in target_layers:
                    for source in layers[source_layer]:
                        for target in layers[target_layer]:
                            add_pair(source, target, rule_id)

        elif kind == "pair":
            source, target = parse_legacy_edge(
                rule,
                f"rule {rule_id}",
            )
            add_pair(source, target, rule_id)

        elif kind == "adapter":
            source_layers = require_string_list(
                rule.get("source_layers"),
                f"{rule_id}.source_layers",
            )
            targets = require_string_list(
                rule.get("targets"),
                f"{rule_id}.targets",
            )

            for layer_name in source_layers:
                if layer_name not in layers:
                    raise LegacyConfigError(
                        f"{rule_id}: unknown layer {layer_name!r}"
                    )

            for target in targets:
                if target not in EXPECTED_CRATES:
                    raise LegacyConfigError(
                        f"{rule_id}: unknown target crate {target!r}"
                    )

            for source_layer in source_layers:
                for source in layers[source_layer]:
                    for target in targets:
                        add_pair(source, target, rule_id)

        else:
            raise LegacyConfigError(
                f"{rule_id}: unsupported rule kind {kind!r}"
            )

    return expanded


def load_legacy_config() -> dict[str, Any]:
    """Read and validate the legacy layering JSON without modifying it."""
    try:
        raw = LEGACY_CONFIG_PATH.read_bytes()
    except OSError as exc:
        raise LegacyConfigError(
            f"Cannot read {LEGACY_CONFIG_PATH}: {exc}"
        ) from exc

    try:
        content = raw.decode("utf-8-sig")
        config = json.loads(content)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LegacyConfigError(
            f"Invalid legacy JSON {LEGACY_CONFIG_PATH}: {exc}"
        ) from exc

    if not isinstance(config, dict):
        raise LegacyConfigError(
            "Legacy configuration root must be an object"
        )

    rules_version = config.get("rules_version")
    if not isinstance(rules_version, int):
        raise LegacyConfigError(
            "Legacy rules_version must be an integer"
        )

    raw_layers = config.get("layers")
    if not isinstance(raw_layers, dict):
        raise LegacyConfigError(
            "Legacy layers must be an object"
        )

    layers: dict[str, list[str]] = {}

    for layer_name, members in raw_layers.items():
        if not isinstance(layer_name, str):
            raise LegacyConfigError(
                "Legacy layer names must be strings"
            )

        layers[layer_name] = require_string_list(
            members,
            f"layers.{layer_name}",
        )

        for crate in layers[layer_name]:
            if crate not in EXPECTED_CRATES:
                raise LegacyConfigError(
                    f"Unknown crate {crate!r} in legacy layer {layer_name}"
                )

    rules = config.get("rules")
    if not isinstance(rules, list):
        raise LegacyConfigError(
            "Legacy rules must be an array"
        )

    forbidden_pairs = expand_legacy_rules(layers, rules)

    baseline = config.get("baseline")
    if not isinstance(baseline, dict):
        raise LegacyConfigError(
            "Legacy baseline must be an object"
        )

    normal_raw = baseline.get("declared_normal_edges")
    optional_raw = baseline.get("declared_optional_edges")

    if not isinstance(normal_raw, list):
        raise LegacyConfigError(
            "baseline.declared_normal_edges must be an array"
        )

    if not isinstance(optional_raw, list):
        raise LegacyConfigError(
            "baseline.declared_optional_edges must be an array"
        )

    normal_edges = {
        parse_legacy_edge(
            item,
            f"baseline.declared_normal_edges[{index}]",
        )
        for index, item in enumerate(normal_raw)
    }

    optional_edges = {
        parse_legacy_edge(
            item,
            f"baseline.declared_optional_edges[{index}]",
        )
        for index, item in enumerate(optional_raw)
    }

    # Preserve the raw declared counts while using endpoint identity for
    # comparisons, as optional is metadata rather than a separate endpoint.
    return {
        "config_path": str(LEGACY_CONFIG_PATH),
        "rules_version": rules_version,
        "layers": layers,
        "rules": rules,
        "forbidden_pairs": forbidden_pairs,
        "normal_edges": normal_edges,
        "optional_edges": optional_edges,
        "baseline_edges": normal_edges | optional_edges,
        "baseline_counts": {
            "declared_normal_edges": len(normal_raw),
            "declared_optional_edges": len(optional_raw),
            "declared_normal_unique_pairs": len(normal_edges),
            "declared_optional_unique_pairs": len(optional_edges),
            "dev_edges": (
                len(baseline["dev_edges"])
                if isinstance(baseline.get("dev_edges"), list)
                else None
            ),
            "forbidden_pairs": len(forbidden_pairs),
            "rules": len(rules),
        },
    }


def legacy_verdict(
    pair: tuple[str, str],
    legacy: dict[str, Any] | None,
) -> str:
    if legacy is None:
        return "LEGACY_CONFIG_UNREADABLE"

    if pair in legacy["forbidden_pairs"]:
        return "RULE_FORBIDDEN"

    if pair in legacy["normal_edges"]:
        return "BASELINED_NORMAL"

    if pair in legacy["optional_edges"]:
        return "BASELINED_OPTIONAL"

    return "NOT_BASELINED"


def legacy_conflicts_with_v3(
    pair: tuple[str, str],
    v3_requires: bool,
    legacy: dict[str, Any] | None,
) -> bool:
    if legacy is None:
        return False

    verdict = legacy_verdict(pair, legacy)

    if v3_requires:
        # V3 requires the edge, while legacy does not baseline it or
        # explicitly prohibits it.
        return verdict in {
            "NOT_BASELINED",
            "RULE_FORBIDDEN",
        }

    # V3 does not require the edge, while legacy accepts it in its baseline.
    return verdict in {
        "BASELINED_NORMAL",
        "BASELINED_OPTIONAL",
    }


def annotate_difference(
    item: dict[str, Any],
    legacy: dict[str, Any] | None,
    v3_requires: bool,
) -> dict[str, Any]:
    pair = (item["from"], item["to"])
    verdict = legacy_verdict(pair, legacy)

    if legacy is None:
        return item

    if legacy_conflicts_with_v3(
        pair,
        v3_requires,
        legacy,
    ):
        item["authority_conflict"] = True
        item["legacy_verdict"] = verdict

    return item


# ===========================================================================
# Ordinary V3 comparison
# ===========================================================================

def layer_violation(edge: Edge) -> dict[str, Any] | None:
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
    legacy: dict[str, Any] | None,
) -> dict[str, Any]:
    actual_pairs = {
        (edge.from_, edge.to)
        for edge in actual_edges
    }

    unexpected_edges: list[dict[str, Any]] = []
    layer_violations: list[dict[str, Any]] = []

    for edge in actual_edges:
        violation = layer_violation(edge)

        if violation is not None:
            # An actual upward-layer violation takes precedence over
            # UNEXPECTED_EDGE, keeping the classifications mutually exclusive.
            layer_violations.append(violation)
            continue

        pair = (edge.from_, edge.to)

        if (
            pair not in EXPECTED_EDGE_PAIRS
            and edge.from_ not in NON_EXHAUSTIVE_EXPECTED_SOURCES
        ):
            unexpected_edges.append(
                annotate_difference(
                    edge.to_dict(),
                    legacy,
                    v3_requires=False,
                )
            )

    missing_edges = []

    for source, target in sorted(EXPECTED_EDGE_PAIRS):
        pair = (source, target)

        if pair in actual_pairs:
            continue

        if source in NON_EXHAUSTIVE_EXPECTED_SOURCES:
            continue

        item = {
            "from": source,
            "to": target,
        }

        missing_edges.append(
            annotate_difference(
                item,
                legacy,
                v3_requires=True,
            )
        )

    expected_edges = [
        {
            "from": source,
            "to": target,
            "optional": False,
        }
        for source, target in sorted(EXPECTED_EDGE_PAIRS)
    ]

    exit_code = (
        1
        if unexpected_edges or missing_edges or layer_violations
        else 0
    )

    return {
        "status": "PASS" if exit_code == 0 else "FAIL",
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
        "legacy_config_status": (
            "LOADED" if legacy is not None
            else "LEGACY_CONFIG_UNREADABLE"
        ),
        "counts": {
            "actual_edges": len(actual_edges),
            "expected_edges": len(expected_edges),
            "unexpected_edges": len(unexpected_edges),
            "missing_edges": len(missing_edges),
            "layer_violations": len(layer_violations),
            "authority_conflicts": sum(
                bool(item.get("authority_conflict"))
                for item in unexpected_edges + missing_edges
            ),
            "expected_layer_warnings": len(
                EXPECTED_LAYER_WARNINGS
            ),
        },
        "exit_code": exit_code,
    }


# ===========================================================================
# Legacy comparison mode
# ===========================================================================

def legacy_pair_item(
    pair: tuple[str, str],
    rule_ids: set[str] | None = None,
    optional: bool = False,
    authority_conflict: bool = False,
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "from": pair[0],
        "to": pair[1],
    }

    if rule_ids:
        item["rule_id"] = sorted(rule_ids)

    if optional:
        item["optional"] = True

    if authority_conflict:
        item["authority_conflict"] = True

    return item


def compare_legacy_layering(
    legacy: dict[str, Any],
) -> dict[str, Any]:
    normal = legacy["normal_edges"]
    optional = legacy["optional_edges"]
    baseline = legacy["baseline_edges"]
    forbidden = legacy["forbidden_pairs"]

    # A: V3 requires the edge, but a legacy rule explicitly forbids it.
    authority_conflict_rule = []

    for pair in sorted(EXPECTED_EDGE_PAIRS & set(forbidden)):
        authority_conflict_rule.append(
            legacy_pair_item(
                pair,
                rule_ids=forbidden[pair],
                authority_conflict=True,
            )
        )

    # B: V3 requires the edge, but it is absent from the legacy baseline.
    # Rule-forbidden pairs already appear in A and are not duplicated here.
    # brain-cli is non-exhaustive and is deliberately excluded.
    legacy_unbaselined = []

    for pair in sorted(EXPECTED_EDGE_PAIRS - baseline):
        source, target = pair

        if source in NON_EXHAUSTIVE_EXPECTED_SOURCES:
            continue

        if pair in forbidden:
            continue

        # Self-consistency invariant: for the same pair,
        # authority_conflict MUST be identical in ordinary and legacy
        # comparison modes. Both modes therefore use the same
        # legacy_conflicts_with_v3() predicate; do not duplicate its logic.
        authority_conflict = legacy_conflicts_with_v3(
            pair,
            v3_requires=True,
            legacy=legacy,
        )

        legacy_unbaselined.append(
            legacy_pair_item(
                pair,
                rule_ids=forbidden.get(pair),
                authority_conflict=authority_conflict,
            )
            | {
                "legacy_verdict": legacy_verdict(pair, legacy),
            }
        )

    # C: Legacy baseline accepts an edge that V3 does not require.
    # A baseline optional edge is explicitly marked [optional].
    # brain-cli edges are excluded because its V3 declaration is
    # intentionally non-exhaustive.
    legacy_permits_absent_from_v3 = []

    for pair in sorted(baseline - EXPECTED_EDGE_PAIRS):
        source, target = pair

        if source in NON_EXHAUSTIVE_EXPECTED_SOURCES:
            continue

        authority_conflict = legacy_conflicts_with_v3(
            pair,
            v3_requires=False,
            legacy=legacy,
        )

        legacy_permits_absent_from_v3.append(
            legacy_pair_item(
                pair,
                rule_ids=forbidden.get(pair),
                optional=(
                    pair in optional and pair not in normal
                ),
                authority_conflict=authority_conflict,
            )
        )

    # D: V3 edges that cross upward in the self-contained layer model.
    # These are reported independently from A; an edge can appear in both.
    upward_layer_crossing = []

    for source, target in sorted(EXPECTED_EDGE_PAIRS):
        source_layer = LAYERS.get(source)
        target_layer = LAYERS.get(target)

        if (
            source_layer is None
            or target_layer is None
            or source_layer >= target_layer
        ):
            continue

        upward_layer_crossing.append({
            "from": source,
            "to": target,
            "from_layer": source_layer,
            "to_layer": target_layer,
            "rule_id": sorted(
                forbidden.get((source, target), set())
            ),
        })

    # Count the deduplicated union A ∪ B ∪ C by edge pair.
    # A pair present in multiple groups contributes exactly once.
    conflict_pairs = {
        (item["from"], item["to"])
        for group in (
            authority_conflict_rule,
            legacy_unbaselined,
            legacy_permits_absent_from_v3,
        )
        for item in group
        if item.get("authority_conflict") is True
    }
    conflict_count = len(conflict_pairs)

    return {
        "config_path": legacy["config_path"],
        "rules_version": legacy["rules_version"],
        "baseline_counts": legacy["baseline_counts"],
        "AUTHORITY-CONFLICT_RULE": authority_conflict_rule,
        "LEGACY_UNBASELINED": legacy_unbaselined,
        "LEGACY_PERMITS_ABSENT_FROM_V3": (
            legacy_permits_absent_from_v3
        ),
        "UPWARD_LAYER_CROSSING": upward_layer_crossing,
        "conflict_count": conflict_count,
        "status": "FAIL" if conflict_count else "PASS",
        "exit_code": 1 if conflict_count else 0,
    }


# ===========================================================================
# Output
# ===========================================================================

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
            "authority_conflicts": 0,
            "expected_layer_warnings": len(
                EXPECTED_LAYER_WARNINGS
            ),
        },
        "exit_code": 2,
    }


def print_difference_group(
    title: str,
    entries: list[dict[str, Any]],
) -> None:
    print(f"\n{title} ({len(entries)}):")

    if not entries:
        print("  None")
        return

    for item in entries:
        suffix = ""

        if item.get("optional"):
            suffix += " [optional]"

        if item.get("authority_conflict"):
            suffix += " [AUTHORITY-CONFLICT]"

        if item.get("rule_id"):
            rule_ids = item["rule_id"]
            if isinstance(rule_ids, list):
                suffix += " [" + ", ".join(rule_ids) + "]"
            else:
                suffix += f" [{rule_ids}]"

        if "from_layer" in item:
            suffix += (
                f" [L{item['from_layer']} -> L{item['to_layer']}]"
            )

        if item.get("legacy_verdict"):
            suffix += f" [legacy: {item['legacy_verdict']}]"

        print(
            f"  {item['from']} -> {item['to']}{suffix}"
        )


def print_human(
    result: dict[str, Any],
    compare_mode: bool,
) -> None:
    print("Crate DAG check — #2180 V3 frozen matrix")
    print(f"Repository: {ROOT}")
    print(f"Status: {result['status']}")

    if result.get("error"):
        print(f"\nERROR: {result['error']}")
        print(f"Exit code: {result['exit_code']}")
        return

    if compare_mode:
        legacy = result["legacy_layering"]

        print(
            f"\nLegacy configuration: {legacy['config_path']}"
        )
        print(
            f"Legacy rules_version: {legacy['rules_version']}"
        )

        for key in (
            "AUTHORITY-CONFLICT_RULE",
            "LEGACY_UNBASELINED",
            "LEGACY_PERMITS_ABSENT_FROM_V3",
            "UPWARD_LAYER_CROSSING",
        ):
            print_difference_group(key, legacy[key])

        print(
            f"\nAuthority conflicts: {legacy['conflict_count']}"
        )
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

    if result["legacy_config_status"] == "LEGACY_CONFIG_UNREADABLE":
        print(
            "\nLEGACY_CONFIG_UNREADABLE: "
            "legacy authority annotations are unavailable; "
            "ordinary V3 comparison continues."
        )

    for title, key in (
        ("UNEXPECTED_EDGE", "unexpected_edges"),
        ("MISSING_EDGE", "missing_edges"),
        ("LAYER_VIOLATION", "layer_violations"),
    ):
        print_difference_group(title, result[key])

    print_difference_group(
        "EXPECTED_LAYER_WARNING",
        result["expected_layer_warnings"],
    )

    print(f"\nExit code: {result['exit_code']}")


# ===========================================================================
# Main
# ===========================================================================

def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Check Rust workspace crate dependencies against the "
            "#2180 V3 frozen matrix."
        )
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Print structured JSON output.",
    )

    parser.add_argument(
        "--compare-legacy-layering",
        action="store_true",
        help=(
            "Compare the #2180 V3 matrix against the legacy "
            "crate layering rules and baseline."
        ),
    )

    args = parser.parse_args()

    # Cargo parsing is always required. Its failure is always exit 2,
    # independently of the selected comparison mode.
    try:
        analysis = analyze_workspace()
    except ValidationError as exc:
        result = error_result(str(exc))

        if args.json:
            print(json.dumps(
                result,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            ))
        else:
            print_human(result, args.compare_legacy_layering)

        return 2

    # The legacy configuration is read exactly once per invocation.
    # In ordinary mode, failure only disables annotations and is not
    # allowed to turn a V3 architecture result into a parsing failure.
    try:
        legacy = load_legacy_config()
        legacy_error = None
    except LegacyConfigError as exc:
        legacy = None
        legacy_error = str(exc)

    if args.compare_legacy_layering:
        if legacy is None:
            result = error_result(
                f"Legacy comparison requires readable configuration: "
                f"{legacy_error}"
            )
            result["legacy_layering"] = {
                "config_path": str(LEGACY_CONFIG_PATH),
                "rules_version": None,
                "baseline_counts": {},
                "AUTHORITY-CONFLICT_RULE": [],
                "LEGACY_UNBASELINED": [],
                "LEGACY_PERMITS_ABSENT_FROM_V3": [],
                "UPWARD_LAYER_CROSSING": [],
                "conflict_count": 0,
                "error": legacy_error,
                "exit_code": 2,
            }
        else:
            legacy_result = compare_legacy_layering(legacy)

            result = {
                "status": legacy_result["status"],
                "mode": "compare-legacy-layering",
                "legacy_layering": legacy_result,
                "workspace_members": analysis["workspace_members"],
                "actual_edges": [
                    edge.to_dict()
                    for edge in analysis["actual_edges"]
                ],
                "dev_edges": [
                    edge.to_dict()
                    for edge in analysis["dev_edges"]
                ],
                "build_edges": [
                    edge.to_dict()
                    for edge in analysis["build_edges"]
                ],
                "exit_code": legacy_result["exit_code"],
            }

    else:
        result = compare(
            analysis["actual_edges"],
            legacy,
        )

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

        if legacy_error is not None:
            result["legacy_config_error"] = legacy_error

    if args.json:
        print(json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        ))
    else:
        print_human(
            result,
            args.compare_legacy_layering,
        )

        if not args.compare_legacy_layering:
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
