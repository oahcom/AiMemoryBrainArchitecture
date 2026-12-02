#!/usr/bin/env python3
"""V3 authoritative crate dependency matrix guard.

Exit codes:
    0 = PASS
    1 = FAIL
    2 = CHECK_ERROR
"""

import argparse
import json
import sys
import subprocess
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple


SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_PATH = SCRIPT_DIR / "crate_layers.json"
FEATURE_SETS = ("default", "all-features")

Edge = Tuple[str, str]
RuleEdge = Tuple[str, str, str]


class CheckError(Exception):
    pass


def load_json(path: Path) -> Dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as handle:
            result = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise CheckError("cannot read {}: {}".format(path, exc))
    if not isinstance(result, dict):
        raise CheckError("JSON root must be an object")
    return result


def edge_set(items: Iterable[Dict[str, str]]) -> Set[Edge]:
    return {(item["from"], item["to"]) for item in items}


def validate_config(config: Dict[str, Any]) -> None:
    expected = {
        "schema_version": 2,
        "layer_map_version": 2,
        "rules_version": 3,
    }
    for key, value in expected.items():
        if config.get(key) != value:
            raise CheckError("{} must equal {}".format(key, value))

    if not config.get("v3_basis"):
        raise CheckError("missing v3_basis")

    layers = config.get("layers")
    matrix = config.get("matrix")
    baseline = config.get("baseline")
    prohibitions = config.get("hard_prohibitions")

    if not isinstance(layers, dict):
        raise CheckError("layers must be an object")
    if not isinstance(matrix, dict):
        raise CheckError("matrix must be an object")
    if not isinstance(baseline, dict):
        raise CheckError("baseline must be an object")
    if not isinstance(prohibitions, list):
        raise CheckError("hard_prohibitions must be an array")

    known = set()
    for layer, names in layers.items():
        if not isinstance(names, list):
            raise CheckError("layer {} must contain an array".format(layer))
        for name in names:
            if name in known:
                raise CheckError("duplicate crate in layers: {}".format(name))
            known.add(name)

    out_of_scope = set(config.get("out_of_scope", {}))
    if known.intersection(out_of_scope):
        raise CheckError("out_of_scope crate also occurs in layers")

    allowed_list = matrix.get("allowed_internal_edges")
    required_list = matrix.get("required_internal_edges")
    if not isinstance(allowed_list, list):
        raise CheckError("allowed_internal_edges must be an array")
    if not isinstance(required_list, list):
        raise CheckError("required_internal_edges must be an array")

    allowed = edge_set(allowed_list)
    required = edge_set(required_list)

    if len(allowed) != len(allowed_list):
        raise CheckError("duplicate allowed_internal_edges")
    if len(required) != len(required_list):
        raise CheckError("duplicate required_internal_edges")
    if not required.issubset(allowed):
        raise CheckError("required_internal_edges must be a subset of allowed")

    for source, target in allowed:
        if source not in known or target not in known:
            raise CheckError(
                "unknown matrix crate: {} -> {}".format(source, target)
            )
        if source == target:
            raise CheckError("matrix self-loop: {}".format(source))

    ids = [item.get("id") for item in prohibitions]
    if any(not item for item in ids) or len(ids) != len(set(ids)):
        raise CheckError("hard_prohibitions IDs must be unique and nonempty")

    for key in (
        "declared_normal_edges",
        "declared_optional_edges",
        "dev_edges",
    ):
        if not isinstance(baseline.get(key), list):
            raise CheckError("baseline.{} must be an array".format(key))

    if not isinstance(config.get("rules", []), list):
        raise CheckError("rules must be an array")


def load_config() -> Dict[str, Any]:
    config = load_json(CONFIG_PATH)
    validate_config(config)
    return config


def run_metadata(path: Optional[Path]) -> Dict[str, Any]:
    if path is not None:
        return load_json(path)

    try:
        result = subprocess.run(
            ["cargo", "metadata", "--format-version", "1", "--no-deps"],
            cwd=SCRIPT_DIR.parent.parent,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
    except OSError as exc:
        raise CheckError("cannot execute cargo metadata: {}".format(exc))

    if result.returncode != 0:
        raise CheckError(
            "cargo metadata failed ({}): {}".format(
                result.returncode, result.stderr.strip()
            )
        )

    try:
        metadata = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise CheckError("invalid cargo metadata JSON: {}".format(exc))

    if not isinstance(metadata, dict):
        raise CheckError("metadata root must be an object")
    return metadata


def package_maps(
    metadata: Dict[str, Any],
    config: Dict[str, Any],
) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, str]]:
    packages = metadata.get("packages")
    members = metadata.get("workspace_members")

    if not isinstance(packages, list) or not isinstance(members, list):
        raise CheckError("metadata requires packages and workspace_members")

    by_id = {}
    for package in packages:
        if not isinstance(package, dict):
            raise CheckError("invalid package metadata entry")
        if package.get("id") and package.get("name"):
            by_id[package["id"]] = package

    workspace = {}
    for package_id in members:
        package = by_id.get(package_id)
        if package is None:
            raise CheckError("workspace member missing: {}".format(package_id))
        name = package["name"]
        if name in workspace:
            raise CheckError("duplicate workspace package: {}".format(name))
        workspace[name] = package

    configured = set()
    for names in config["layers"].values():
        configured.update(names)
    configured.update(config.get("out_of_scope", {}))

    actual = set(workspace)
    if configured != actual:
        raise CheckError(
            "workspace/config mismatch; unconfigured={}, absent={}".format(
                sorted(actual - configured),
                sorted(configured - actual),
            )
        )

    return workspace, {
        package_id: package["name"]
        for package_id, package in by_id.items()
    }


def dependency_alias(dependency: Dict[str, Any]) -> str:
    return dependency.get("rename") or dependency.get("name", "")


def normalized_kind(dependency: Dict[str, Any]) -> str:
    """Cargo metadata represents normal dependency kind as null."""
    kind = dependency.get("kind")
    return "normal" if kind is None else kind


def feature_closure(
    package: Dict[str, Any],
    feature_set: str,
) -> Tuple[Set[str], Set[str]]:
    features = package.get("features") or {}
    dependencies = package.get("dependencies") or []

    if not isinstance(features, dict):
        raise CheckError(
            "invalid feature map in {}".format(package.get("name"))
        )

    optional_aliases = {
        dependency_alias(dep)
        for dep in dependencies
        if dep.get("optional", False)
    }

    if feature_set == "default":
        active_features = {"default"} if "default" in features else set()
    elif feature_set == "all-features":
        active_features = set(features)
    else:
        raise CheckError("unknown feature set: {}".format(feature_set))

    active_dependencies = set()
    changed = True

    while changed:
        changed = False

        for feature_name in list(active_features):
            values = features.get(feature_name, [])
            if not isinstance(values, list):
                raise CheckError(
                    "feature {} in {} must be an array".format(
                        feature_name, package.get("name")
                    )
                )

            for value in values:
                if not isinstance(value, str):
                    continue

                if value.startswith("dep:"):
                    alias = value[4:]
                    if alias and alias not in active_dependencies:
                        active_dependencies.add(alias)
                        changed = True
                    continue

                if "/" in value:
                    alias, subfeature = value.split("/", 1)
                    weak = alias.endswith("?")
                    alias = alias[:-1] if weak else alias

                    if alias in optional_aliases and not weak:
                        if alias not in active_dependencies:
                            active_dependencies.add(alias)
                            changed = True

                    if not weak and subfeature in features:
                        if subfeature not in active_features:
                            active_features.add(subfeature)
                            changed = True
                    continue

                if value in features:
                    if value not in active_features:
                        active_features.add(value)
                        changed = True
                    continue

                if value in optional_aliases:
                    if value not in active_dependencies:
                        active_dependencies.add(value)
                        changed = True

        if feature_set == "all-features":
            for alias in optional_aliases:
                if alias not in active_dependencies:
                    active_dependencies.add(alias)
                    changed = True

    return active_features, active_dependencies


def dependency_edges(
    workspace: Dict[str, Dict[str, Any]],
    feature_set: str,
    kind: str,
    workspace_names: Optional[Set[str]] = None,
) -> Set[Edge]:
    result = set()
    known = workspace_names if workspace_names is not None else set(workspace)

    for package_name, package in workspace.items():
        _, active_optional = feature_closure(package, feature_set)

        for dependency in package.get("dependencies", []):
            dep_kind = dependency.get("kind")
            if dep_kind is None:
                dep_kind = "normal"
            if dep_kind != kind:
                continue

            alias = dependency_alias(dependency)
            if dependency.get("optional", False) and alias not in active_optional:
                continue

            target = dependency.get("name")
            if target in known:
                result.add((package_name, target))

    return result


def declared_edges(
    workspace: Dict[str, Dict[str, Any]],
    kind: str,
    optional: Optional[bool],
) -> Set[Edge]:
    result = set()
    known = set(workspace)

    for package_name, package in workspace.items():
        for dependency in package.get("dependencies", []):
            dep_kind = dependency.get("kind")
            if dep_kind is None:
                dep_kind = "normal"
            if dep_kind != kind:
                continue

            is_optional = bool(dependency.get("optional", False))
            if optional is not None and is_optional != optional:
                continue

            target = dependency.get("name")
            if target in known:
                result.add((package_name, target))

    return result


def external_dependencies(
    workspace: Dict[str, Dict[str, Any]],
    feature_set: str,
    package_name: str,
    kind: str = "normal",
) -> Set[str]:
    package = workspace.get(package_name)
    if package is None:
        return set()

    _, active_optional = feature_closure(package, feature_set)
    result = set()

    for dependency in package.get("dependencies", []):
        dep_kind = dependency.get("kind")
        if dep_kind is None:
            dep_kind = "normal"
        if dep_kind != kind:
            continue

        alias = dependency_alias(dependency)
        if dependency.get("optional", False) and alias not in active_optional:
            continue

        target = dependency.get("name")
        if target not in workspace:
            result.add(target)

    return result


def expand_rules(
    config: Dict[str, Any],
    workspace_names: Set[str],
) -> List[RuleEdge]:
    layer_for = {}
    for layer, names in config["layers"].items():
        for name in names:
            layer_for[name] = layer

    expanded = []

    def add(source: str, target: str, rule_id: str) -> None:
        if source not in workspace_names or target not in workspace_names:
            raise CheckError(
                "rule {} references unknown crate {} -> {}".format(
                    rule_id, source, target
                )
            )
        expanded.append((source, target, rule_id))

    for rule in config.get("rules", []):
        rule_id = rule.get("id")
        kind = rule.get("kind")
        if not rule_id:
            raise CheckError("rule without ID")

        if kind == "layer":
            for source in sorted(workspace_names):
                if layer_for.get(source) not in rule.get("source_layers", []):
                    continue
                for target in sorted(workspace_names):
                    if layer_for.get(target) in rule.get("target_layers", []):
                        add(source, target, rule_id)

        elif kind == "pair":
            add(rule["from"], rule["to"], rule_id)

        elif kind == "adapter":
            for source in sorted(workspace_names):
                if layer_for.get(source) not in rule.get("source_layers", []):
                    continue
                for target in rule.get("targets", []):
                    add(source, target, rule_id)

        else:
            raise CheckError("unknown rule kind: {}".format(kind))

    if len(expanded) != len(set(expanded)):
        raise CheckError("duplicate expanded rule triples")

    return expanded


def hard_prohibition_hits(
    config: Dict[str, Any],
    workspace: Dict[str, Dict[str, Any]],
    active_edges: Dict[str, Set[Edge]],
) -> List[Dict[str, str]]:
    hits = []

    for prohibition in config.get("hard_prohibitions", []):
        rule_id = prohibition["id"]
        kind = prohibition["kind"]

        if kind == "internal_edge":
            edge = (prohibition["from"], prohibition["to"])
            for feature_set in prohibition.get("feature_sets", FEATURE_SETS):
                if edge in active_edges.get(feature_set, set()):
                    hits.append({
                        "from": edge[0],
                        "to": edge[1],
                        "rule_id": rule_id,
                        "feature_set": feature_set,
                    })

        elif kind == "external_dependency":
            package_name = prohibition["package"]
            dependency_name = prohibition["dependency"]

            for feature_set in prohibition.get("feature_sets", FEATURE_SETS):
                if dependency_name in external_dependencies(
                    workspace, feature_set, package_name
                ):
                    hits.append({
                        "from": package_name,
                        "to": dependency_name,
                        "rule_id": rule_id,
                        "feature_set": feature_set,
                    })

        elif kind == "default_feature":
            package_name = prohibition["package"]
            feature_name = prohibition["feature"]
            package = workspace.get(package_name)

            if package is None:
                continue

            features = package.get("features") or {}
            default_features = features.get("default", [])
            activated, _ = feature_closure(package, "default")

            if feature_name in default_features or feature_name in activated:
                hits.append({
                    "from": package_name,
                    "to": feature_name,
                    "rule_id": rule_id,
                    "feature_set": "default",
                })

        elif kind == "external_allowlist":
            package_name = prohibition["package"]
            allowed = set(prohibition["allowed"])

            for feature_set in FEATURE_SETS:
                actual = external_dependencies(
                    workspace, feature_set, package_name
                )
                for dependency_name in sorted(actual - allowed):
                    hits.append({
                        "from": package_name,
                        "to": dependency_name,
                        "rule_id": rule_id,
                        "feature_set": feature_set,
                    })

        else:
            raise CheckError(
                "unknown hard prohibition kind: {}".format(kind)
            )

    return hits


def matrix_edge_violations(
    config: Dict[str, Any],
    active_edges: Dict[str, Set[Edge]],
) -> Set[Edge]:
    allowed = edge_set(config["matrix"]["allowed_internal_edges"])
    actual = set()
    for edges in active_edges.values():
        actual.update(edges)
    return actual - allowed


def matrix_coverage_gaps(
    config: Dict[str, Any],
    active_edges: Dict[str, Set[Edge]],
) -> Set[Edge]:
    required = edge_set(config["matrix"]["required_internal_edges"])
    actual = set()
    for edges in active_edges.values():
        actual.update(edges)
    return required - actual


def compare_baseline(
    config: Dict[str, Any],
    normal: Set[Edge],
    optional: Set[Edge],
    dev: Set[Edge],
) -> Dict[str, Dict[str, List[Edge]]]:
    baseline = config["baseline"]
    comparisons = {
        "declared_normal_edges": (
            edge_set(baseline["declared_normal_edges"]), normal
        ),
        "declared_optional_edges": (
            edge_set(baseline["declared_optional_edges"]), optional
        ),
        "dev_edges": (
            edge_set(baseline["dev_edges"]), dev
        ),
    }

    return {
        name: {
            "missing": sorted(expected - actual),
            "unexpected": sorted(actual - expected),
        }
        for name, (expected, actual) in comparisons.items()
    }


def cycles_in_graph(edges: Set[Edge]) -> List[List[str]]:
    graph = defaultdict(list)
    nodes = set()

    for source, target in edges:
        graph[source].append(target)
        nodes.update((source, target))

    visiting = set()
    visited = set()
    stack = []
    cycles = []

    def visit(node: str) -> None:
        if node in visiting:
            start = stack.index(node)
            cycle = stack[start:] + [node]
            if cycle not in cycles:
                cycles.append(cycle)
            return

        if node in visited:
            return

        visiting.add(node)
        stack.append(node)

        for target in sorted(graph[node]):
            if target in visiting:
                start = stack.index(target)
                cycle = stack[start:] + [target]
                if cycle not in cycles:
                    cycles.append(cycle)
            elif target not in visited:
                visit(target)

        stack.pop()
        visiting.remove(node)
        visited.add(node)

    for node in sorted(nodes):
        if node not in visited:
            visit(node)

    return cycles


def self_test(config: Dict[str, Any]) -> None:
    workspace_names = set()
    for names in config["layers"].values():
        workspace_names.update(names)

    expanded = expand_rules(config, workspace_names)
    assert len(expanded) == len(set(expanded)), (
        "expanded rules contain duplicates"
    )

    allowed_list = config["matrix"]["allowed_internal_edges"]
    allowed = edge_set(allowed_list)

    assert len(allowed) == len(allowed_list), (
        "allowed matrix contains duplicates"
    )

    for source, target in allowed:
        assert source in workspace_names
        assert target in workspace_names
        assert source != target

    required_v3_edges = {
        ("memory-runtime", "memory-store"),
        ("memory-compiler", "memory-event-store"),
        ("memory-store", "memory-event-store"),
    }
    assert required_v3_edges.issubset(allowed), (
        "V3 mandatory edges missing"
    )

    required = edge_set(config["matrix"]["required_internal_edges"])
    assert required.issubset(allowed)

    dev_baseline = config["baseline"]["dev_edges"]
    assert len(dev_baseline) == len(edge_set(dev_baseline)), (
        "dev baseline contains duplicate entries"
    )
    assert len(dev_baseline) == len(config["baseline"]["dev_edges"]), (
        "dev baseline configuration count mismatch"
    )

    assert cycles_in_graph({
        ("fixture-a", "fixture-b"),
        ("fixture-b", "fixture-c"),
        ("fixture-c", "fixture-a"),
    }), "cycle fixture was not detected"

    assert not cycles_in_graph({
        ("fixture-a", "fixture-b"),
        ("fixture-b", "fixture-c"),
    }), "acyclic fixture incorrectly detected as cyclic"

    compiler = {
        "name": "memory-compiler",
        "features": {
            "default": ["sqlite"],
            "sqlite": [
                "dep:rusqlite",
                "dep:memory-event-store",
                "dep:memory-event-store-sqlite",
            ],
        },
        "dependencies": [
            {
                "name": "rusqlite",
                "rename": None,
                "optional": True,
                "kind": None,
            },
            {
                "name": "memory-event-store",
                "rename": None,
                "optional": True,
                "kind": None,
            },
            {
                "name": "memory-event-store-sqlite",
                "rename": None,
                "optional": True,
                "kind": None,
            },
        ],
    }

    bmcp = {
        "name": "bmcp-protocol",
        "features": {},
        "dependencies": [
            {"name": "serde", "optional": False, "kind": None},
            {"name": "serde_json", "optional": False, "kind": None},
            {"name": "sha2", "optional": False, "kind": None},
        ],
    }

    fake_workspace = {
        "memory-compiler": compiler,
        "bmcp-protocol": bmcp,
        "memory-event-store": {
            "name": "memory-event-store",
            "features": {},
            "dependencies": [],
        },
        "memory-event-store-sqlite": {
            "name": "memory-event-store-sqlite",
            "features": {},
            "dependencies": [],
        },
    }

    fixture_config = {
        "hard_prohibitions": [
            item for item in config["hard_prohibitions"]
            if item["id"] in {
                "V3-COMPILER-NO-RUSQLITE",
                "V3-COMPILER-NO-SQLITE-ADAPTER",
                "V3-COMPILER-NO-DEFAULT-SQLITE",
                "V3-BMCP-PROTOCOL-PURE",
            }
        ]
    }

    fixture_edges = {
        feature_set: dependency_edges(
            fake_workspace,
            feature_set,
            "normal",
            set(fake_workspace),
        )
        for feature_set in FEATURE_SETS
    }

    fixture_hits = hard_prohibition_hits(
        fixture_config,
        fake_workspace,
        fixture_edges,
    )

    hit_tuples = {
        (hit["rule_id"], hit["feature_set"])
        for hit in fixture_hits
    }

    for rule_id in (
        "V3-COMPILER-NO-RUSQLITE",
        "V3-COMPILER-NO-SQLITE-ADAPTER",
    ):
        for feature_set in FEATURE_SETS:
            assert (rule_id, feature_set) in hit_tuples, (
                "{} did not trigger for {}".format(rule_id, feature_set)
            )

    assert (
        "V3-COMPILER-NO-DEFAULT-SQLITE", "default"
    ) in hit_tuples, "default sqlite prohibition did not trigger"

    assert not any(
        hit["rule_id"] == "V3-BMCP-PROTOCOL-PURE"
        for hit in fixture_hits
    ), "clean bmcp-protocol fixture incorrectly failed its allowlist"

    print("SELF_TEST: PASS")
    print("SELF_TEST_RULE_EXPANSION: PASS")
    print("SELF_TEST_MATRIX_INTEGRITY: PASS")
    print("SELF_TEST_V3_REQUIRED_EDGES: PASS")
    print("SELF_TEST_DEV_BASELINE_CONFIG: PASS")
    print("SELF_TEST_CYCLE_FIXTURES: PASS")
    print("SELF_TEST_COMPILER_HARD_PROHIBITIONS: PASS")
    print("SELF_TEST_BMCP_PROTOCOL_ALLOWLIST: PASS")


def edge_text(edge: Edge) -> str:
    return "{} -> {}".format(edge[0], edge[1])


def list_rules(config: Dict[str, Any]) -> int:
    names = set()
    for layer in config["layers"].values():
        names.update(layer)

    expanded = expand_rules(config, names)
    for source, target, rule_id in sorted(expanded):
        print("{} [{}]".format(edge_text((source, target)), rule_id))

    print("TOTAL_FORBIDDEN_PAIRS={}".format(len(expanded)))

    matrix_allowed = edge_set(
        config["matrix"]["allowed_internal_edges"]
    )
    total_possible = len(names) * max(0, len(names) - 1)
    print(
        "TOTAL_MATRIX_FORBIDDEN_PAIRS={}".format(
            total_possible - len(matrix_allowed)
        )
    )

    for prohibition in config["hard_prohibitions"]:
        print("HARD [{}]".format(prohibition["id"]))

    return 0


def make_report(
    config: Dict[str, Any],
    workspace: Dict[str, Dict[str, Any]],
    active_edges: Dict[str, Set[Edge]],
    normal: Set[Edge],
    optional: Set[Edge],
    dev: Set[Edge],
    violations: Set[Edge],
    hard_hits: List[Dict[str, str]],
    coverage_gaps: Set[Edge],
    baseline_drift: Dict[str, Dict[str, List[Edge]]],
    cycles: Dict[str, List[List[str]]],
    mode: str,
) -> Dict[str, Any]:
    failed_baseline = any(
        value["missing"] or value["unexpected"]
        for value in baseline_drift.values()
    )

    failed_cycles = any(cycles.values())

    return {
        "schema_version": 2,
        "mode": mode,
        "v3_basis": config["v3_basis"],
        "workspace_packages": len(workspace),
        "declared_normal_edges": len(normal),
        "declared_optional_edges": len(optional),
        "dev_edges": len(dev),
        "matrix_allowed_edges": len(
            config["matrix"]["allowed_internal_edges"]
        ),
        "matrix_edge_violations": [
            {"from": source, "to": target}
            for source, target in sorted(violations)
        ],
        "hard_prohibition_hits": hard_hits,
        "matrix_coverage_gaps": [
            {"from": source, "to": target}
            for source, target in sorted(coverage_gaps)
        ],
        "feature_edges": {
            feature_set: [
                {"from": source, "to": target}
                for source, target in sorted(edges)
            ]
            for feature_set, edges in active_edges.items()
        },
        "baseline_drift": {
            name: {
                "missing": [
                    {"from": source, "to": target}
                    for source, target in values["missing"]
                ],
                "unexpected": [
                    {"from": source, "to": target}
                    for source, target in values["unexpected"]
                ],
            }
            for name, values in baseline_drift.items()
        },
        "cycles": cycles,
        "result": (
            "FAIL"
            if violations or hard_hits or failed_baseline or failed_cycles
            else "PASS"
        ),
    }


def write_report(
    path: Optional[Path],
    report: Dict[str, Any],
) -> None:
    if path is None:
        return

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            json.dump(report, handle, indent=2, sort_keys=True)
            handle.write("\n")
    except OSError as exc:
        raise CheckError("cannot write report {}: {}".format(path, exc))


def run_check(
    config: Dict[str, Any],
    metadata: Dict[str, Any],
    mode: str,
    report_path: Optional[Path],
) -> int:
    workspace, _ = package_maps(metadata, config)
    workspace_names = set(workspace)

    expand_rules(config, workspace_names)

    normal = declared_edges(workspace, "normal", False)
    optional = declared_edges(workspace, "normal", True)
    dev = declared_edges(workspace, "dev", None)

    active_edges = {
        feature_set: dependency_edges(
            workspace,
            feature_set,
            "normal",
            workspace_names,
        )
        for feature_set in FEATURE_SETS
    }

    violations = matrix_edge_violations(config, active_edges)
    hard_hits = hard_prohibition_hits(
        config, workspace, active_edges
    )
    coverage_gaps = matrix_coverage_gaps(config, active_edges)

    baseline_drift = compare_baseline(
        config, normal, optional, dev
    )

    cycles = {
        feature_set: cycles_in_graph(edges)
        for feature_set, edges in active_edges.items()
    }

    baseline_failed = any(
        values["missing"] or values["unexpected"]
        for values in baseline_drift.values()
    )
    cycles_failed = any(cycles.values())

    fail = bool(
        violations or hard_hits or baseline_failed or cycles_failed
    )

    print("MODE: {}".format(mode))
    print("WORKSPACE_PACKAGES: {}".format(len(workspace)))
    print("DECLARED_NORMAL_EDGES: {}".format(len(normal)))
    print("DECLARED_OPTIONAL_EDGES: {}".format(len(optional)))
    print("DEV_EDGES: {}".format(len(dev)))
    print("DEV_BASELINE: {}".format(
        len(config["baseline"]["dev_edges"])
    ))

    for feature_set in FEATURE_SETS:
        print(
            "ACTIVE_NORMAL_EDGES[{}]: {}".format(
                feature_set, len(active_edges[feature_set])
            )
        )

    print("MATRIX_ALLOWED_EDGES: {}".format(
        len(config["matrix"]["allowed_internal_edges"])
    ))
    print("MATRIX_VIOLATIONS: {}".format(len(violations)))
    print("HARD_PROHIBITIONS: {}".format(len(hard_hits)))
    print("COVERAGE_GAPS: {}".format(len(coverage_gaps)))
    print("[MATRIX_PROVENANCE] v3_basis={}".format(
        config["v3_basis"]
    ))

    print("[MATRIX_EDGE_VIOLATIONS]")
    for source, target in sorted(violations):
        print("{} [MATRIX_EDGE_VIOLATION]".format(
            edge_text((source, target))
        ))

    print("[HARD_PROHIBITIONS]")
    for hit in sorted(
        hard_hits,
        key=lambda item: (
            item["from"],
            item["to"],
            item["rule_id"],
            item["feature_set"],
        ),
    ):
        print("{} [{}] {}".format(
            edge_text((hit["from"], hit["to"])),
            hit["rule_id"],
            hit["feature_set"],
        ))

    print("[MATRIX_COVERAGE_GAPS]")
    for source, target in sorted(coverage_gaps):
        print("{} [MATRIX_COVERAGE_GAP]".format(
            edge_text((source, target))
        ))

    print("[BASELINE_DRIFT]")
    for name, values in baseline_drift.items():
        for source, target in values["missing"]:
            print("{} baseline={} [MISSING]".format(
                edge_text((source, target)), name
            ))
        for source, target in values["unexpected"]:
            print("{} baseline={} [UNEXPECTED]".format(
                edge_text((source, target)), name
            ))

    print("[CYCLES]")
    for feature_set, found_cycles in cycles.items():
        for cycle in found_cycles:
            print("{}: {}".format(
                feature_set, " -> ".join(cycle)
            ))

    report = make_report(
        config,
        workspace,
        active_edges,
        normal,
        optional,
        dev,
        violations,
        hard_hits,
        coverage_gaps,
        baseline_drift,
        cycles,
        mode,
    )

    write_report(report_path, report)

    print("RESULT: {}".format("FAIL" if fail else "PASS"))
    return 1 if fail else 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="V3 authoritative crate dependency matrix guard"
    )
    parser.add_argument(
        "--mode",
        choices=("hard", "ratchet"),
        default="hard",
        help="compatibility mode; hard prohibitions always fail",
    )
    parser.add_argument(
        "--metadata",
        type=Path,
        default=None,
        help="Cargo metadata JSON input",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=None,
        help="machine-readable JSON report output",
    )
    parser.add_argument(
        "--list-rules",
        action="store_true",
        help="list expanded forbidden rules and matrix counts",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="run configuration and fixture assertions",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    try:
        config = load_config()

        if args.self_test:
            self_test(config)
            return 0

        if args.list_rules:
            return list_rules(config)

        metadata = run_metadata(args.metadata)
        return run_check(
            config,
            metadata,
            args.mode,
            args.report,
        )

    except CheckError as exc:
        print("CHECK_ERROR: {}".format(exc), file=sys.stderr)
        return 2

    except AssertionError as exc:
        print("SELF_TEST_FAILURE: {}".format(exc), file=sys.stderr)
        return 1

    except (KeyError, TypeError, ValueError) as exc:
        print(
            "CHECK_ERROR: invalid metadata/configuration: {}".format(exc),
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    sys.exit(main())
