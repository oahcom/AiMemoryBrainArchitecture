#!/usr/bin/env python3
"""Check workspace crate layering, dependency baselines, and development edges."""

from __future__ import annotations

import argparse
import copy
import json
import sys
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "scripts" / "ci" / "crate_layers.json"
FEATURE_SETS = ("default", "all-features")


class CheckError(Exception):
    """A failure that prevents a trustworthy architecture check."""


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CheckError(f"cannot read JSON file {path}: {exc}") from exc


def run_metadata() -> dict[str, Any]:
    import subprocess

    try:
        result = subprocess.run(
            ["cargo", "metadata", "--format-version", "1", "--no-deps"],
            cwd=ROOT,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except OSError as exc:
        raise CheckError(f"cannot execute cargo metadata: {exc}") from exc

    if result.returncode != 0:
        raise CheckError(
            "cargo metadata failed: "
            + (result.stderr.strip() or result.stdout.strip())
        )
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise CheckError(f"cargo metadata returned invalid JSON: {exc}") from exc


def workspace_packages(metadata: dict[str, Any]) -> list[dict[str, Any]]:
    member_ids = set(metadata.get("workspace_members", []))
    return [
        package
        for package in metadata.get("packages", [])
        if package.get("id") in member_ids
    ]


def package_maps(
    metadata: dict[str, Any],
    config: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
    packages = workspace_packages(metadata)
    by_name = {package["name"]: package for package in packages}

    layers = config["layers"]
    layer_by_name: dict[str, str] = {}
    for layer, names in layers.items():
        for name in names:
            if name in layer_by_name:
                raise CheckError(f"package {name!r} appears in multiple layers")
            layer_by_name[name] = layer

    out_of_scope = config.get("out_of_scope", {})
    expected = set(layer_by_name) | set(out_of_scope)
    actual = set(by_name)
    if expected != actual:
        raise CheckError(
            "workspace package set differs from crate_layers.json: "
            f"missing={sorted(expected - actual)}, "
            f"unexpected={sorted(actual - expected)}"
        )
    return by_name, layer_by_name


def activated_optional_aliases(
    package: dict[str, Any],
    feature_set: str,
) -> set[str]:
    features = package.get("features", {})
    dependencies = package.get("dependencies", [])
    optional_aliases = {
        dependency.get("rename") or dependency["name"]
        for dependency in dependencies
        if dependency.get("optional", False)
    }

    if feature_set == "default":
        pending = list(features.get("default", []))
    elif feature_set == "all-features":
        pending = list(features.keys())
    else:
        raise CheckError(f"unknown feature set {feature_set!r}")

    seen_features: set[str] = set()
    active_aliases: set[str] = set()

    while pending:
        feature = pending.pop()
        if feature in seen_features:
            continue
        seen_features.add(feature)

        if feature.startswith("dep:"):
            alias = feature[4:]
            if alias not in optional_aliases:
                raise CheckError(
                    f"{package['name']}: feature references unknown optional "
                    f"dependency alias {alias!r}"
                )
            active_aliases.add(alias)
            continue

        if "/" in feature:
            left, _right = feature.split("/", 1)
            weak = left.endswith("?")
            alias = left[:-1] if weak else left
            if alias in optional_aliases and not weak:
                active_aliases.add(alias)
            continue

        if feature in features:
            pending.extend(features[feature])
            continue

        if feature in optional_aliases:
            active_aliases.add(feature)

    return active_aliases


def dependency_edges(
    packages: dict[str, dict[str, Any]],
    *,
    kind: str,
    feature_set: str | None = None,
) -> list[dict[str, Any]]:
    edges: list[dict[str, Any]] = []

    for source_name, package in packages.items():
        active_optional: set[str] = set()
        if feature_set is not None:
            active_optional = activated_optional_aliases(package, feature_set)

        for dependency in package.get("dependencies", []):
            dependency_kind = dependency.get("kind")
            normalized_kind = "normal" if dependency_kind is None else dependency_kind
            if normalized_kind != kind:
                continue

            target_name = dependency["name"]
            if target_name not in packages:
                continue

            optional = bool(dependency.get("optional", False))
            alias = dependency.get("rename") or target_name
            if optional and feature_set is not None and alias not in active_optional:
                continue

            edges.append(
                {
                    "from": source_name,
                    "to": target_name,
                    "kind": kind,
                    "optional": optional,
                    "rename": dependency.get("rename"),
                    "target": dependency.get("target"),
                }
            )

    return sorted(
        edges,
        key=lambda edge: (
            edge["from"],
            edge["to"],
            edge["kind"],
            edge["optional"],
            edge["rename"] or "",
            edge["target"] or "",
        ),
    )


def edge_pairs(edges: list[dict[str, Any]]) -> set[tuple[str, str]]:
    return {(edge["from"], edge["to"]) for edge in edges}


def baseline_pairs(items: list[dict[str, str]]) -> set[tuple[str, str]]:
    try:
        return {(item["from"], item["to"]) for item in items}
    except (KeyError, TypeError) as exc:
        raise CheckError(f"invalid edge entry in baseline: {exc}") from exc


def dev_baseline_drift(
    config: dict[str, Any],
    workspace_dev: set[tuple[str, str]],
) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """Return (missing, unexpected) dev edges between baseline and workspace."""
    baseline = baseline_pairs(config["baseline"]["dev_edges"])
    return sorted(workspace_dev - baseline), sorted(baseline - workspace_dev)


def format_edge_names(edges: list[tuple[str, str]]) -> str:
    return ", ".join(f"{source}->{target}" for source, target in edges) or "none"


def expand_rules(config: dict[str, Any]) -> list[tuple[str, str, str]]:
    """Expand architecture rules into forbidden source/target/rule triples."""
    layers = config["layers"]
    all_crates = sorted(
        name
        for names in layers.values()
        for name in names
    )
    pairs: list[tuple[str, str, str]] = []

    for rule in config["rules"]:
        rule_id = rule["id"]
        kind = rule["kind"]
        rule_pairs: list[tuple[str, str, str]] = []

        if kind == "layer":
            for source_layer in rule["source_layers"]:
                for target_layer in rule["target_layers"]:
                    for source in layers[source_layer]:
                        for target in layers[target_layer]:
                            rule_pairs.append((source, target, rule_id))

        elif kind == "pair":
            rule_pairs.append((rule["from"], rule["to"], rule_id))

        elif kind == "adapter":
            for source_layer in rule["source_layers"]:
                for source in layers[source_layer]:
                    for target in rule["targets"]:
                        rule_pairs.append((source, target, rule_id))

        elif kind == "allowlist":
            source = rule["source"]
            allowed_targets = set(rule["allowed_targets"])

            unknown_targets = allowed_targets - set(all_crates)
            if unknown_targets:
                raise CheckError(
                    f"allowlist {rule_id} for {source} contains unknown "
                    f"workspace targets: {sorted(unknown_targets)}"
                )

            if source not in all_crates:
                raise CheckError(
                    f"allowlist {rule_id} has unknown source crate {source!r}"
                )

            if len(allowed_targets) != len(rule["allowed_targets"]):
                raise CheckError(
                    f"allowlist {rule_id} contains duplicate allowed targets"
                )

            for target in all_crates:
                if target not in allowed_targets:
                    rule_pairs.append((source, target, rule_id))

        else:
            raise CheckError(f"unknown rule kind {kind!r} in {rule_id}")

        # Exceptions may only remove a prohibition generated by this rule.
        for exception in rule.get("exceptions", []):
            if not str(exception.get("reason", "")).strip():
                raise CheckError(
                    f"exception in {rule_id} must carry a reason: "
                    f"{exception.get('from')}->{exception.get('to')}"
                )

            pair = (exception["from"], exception["to"], rule_id)
            if pair not in rule_pairs:
                raise CheckError(
                    f"exception {exception['from']}->{exception['to']} in "
                    f"{rule_id} is not a pair the rule would otherwise forbid; "
                    "an exception may only narrow an existing prohibition"
                )
            rule_pairs.remove(pair)

        pairs.extend(rule_pairs)

    if len(pairs) != len(set(pairs)):
        raise CheckError(
            "forbidden rule set contains duplicate source/target/rule triples"
        )

    return pairs


def rule_ids_for_pair(
    rules: list[tuple[str, str, str]],
    source: str,
    target: str,
) -> set[str]:
    return {
        rule_id
        for rule_source, rule_target, rule_id in rules
        if rule_source == source and rule_target == target
    }


def forbidden_rule_map(
    rules: list[tuple[str, str, str]],
) -> dict[tuple[str, str], list[str]]:
    result: dict[tuple[str, str], list[str]] = defaultdict(list)
    for source, target, rule_id in rules:
        result[(source, target)].append(rule_id)
    return {
        pair: sorted(rule_ids)
        for pair, rule_ids in result.items()
    }


def record_violations(
    edges: list[dict[str, Any]],
    feature_set: str,
    forbidden: dict[tuple[str, str], list[str]],
    config: dict[str, Any],
    layer_by_name: dict[str, str],
    *,
    mode: str = "hard",
) -> list[dict[str, str]]:
    """Apply all architecture rules to one edge collection.

    Production feature sets contain normal+build edges. Dev edges are supplied
    separately exactly once with feature_set='dev'. Dev edges are deliberately
    excluded from UNSCOPED_EDGE auditing because out-of-scope benchmark crates
    have legitimate benchmark-only dependencies.
    """
    violations: list[dict[str, str]] = []

    for edge in edges:
        source = edge["from"]
        target = edge["to"]

        if (
            feature_set != "dev"
            and source in config.get("out_of_scope", {})
            and target in layer_by_name
        ):
            violations.append(
                {
                    "from": source,
                    "to": target,
                    "rule_id": "UNSCOPED_EDGE",
                    "feature_set": feature_set,
                }
            )
            continue

        for rule_id in forbidden.get((source, target), []):
            # known_violations is intentionally not a suppression mechanism.
            violations.append(
                {
                    "from": source,
                    "to": target,
                    "rule_id": rule_id,
                    "feature_set": feature_set,
                }
            )

    return violations


def topological_cycle_nodes(
    nodes: set[str],
    edges: list[dict[str, Any]],
) -> list[str]:
    adjacency: dict[str, set[str]] = defaultdict(set)
    indegree = {node: 0 for node in nodes}

    for edge in edges:
        source = edge["from"]
        target = edge["to"]
        if source not in nodes or target not in nodes or target in adjacency[source]:
            continue
        adjacency[source].add(target)
        indegree[target] += 1

    queue = deque(sorted(node for node, degree in indegree.items() if degree == 0))
    visited = 0

    while queue:
        source = queue.popleft()
        visited += 1
        for target in sorted(adjacency[source]):
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)

    return sorted(node for node, degree in indegree.items() if degree > 0)


def known_violation_map(
    config: dict[str, Any],
) -> dict[tuple[str, str, str], set[str]]:
    known: dict[tuple[str, str, str], set[str]] = {}
    for item in config["baseline"].get("known_violations", []):
        key = (item["from"], item["to"], item["rule_id"])
        known[key] = set(item.get("feature_sets", []))
    return known


def compare_edges(
    current: set[tuple[str, str]],
    baseline: set[tuple[str, str]],
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    unexpected = sorted(current - baseline)
    removed = sorted(baseline - current)
    return (
        [{"from": source, "to": target} for source, target in unexpected],
        [{"from": source, "to": target} for source, target in removed],
    )


def self_test(config: dict[str, Any]) -> int:
    rules = expand_rules(config)

    allowlist_pairs = [
        pair for pair in rules if pair[2].startswith("DEP-ALLOW-")
    ]

    if len(allowlist_pairs) != 150:
        raise CheckError(
            "self-test failed: expected 150 allowlist forbidden pairs, "
            f"got {len(allowlist_pairs)}"
        )

    if len(rules) != 229:
        raise CheckError(
            f"self-test failed: expected 229 forbidden pairs, got {len(rules)}"
        )

    known = known_violation_map(config)
    if known:
        raise CheckError(
            "self-test failed: known_violations must be empty; "
            f"found {len(known)} rule-level suppressions"
        )

    if config["baseline"].get("known_violations", []) != []:
        raise CheckError(
            "self-test failed: baseline known_violations must be an empty list"
        )

    # The allowlist must include self-dependencies in its target universe.
    if (
        "memory-compiler",
        "memory-compiler",
        "DEP-ALLOW-10",
    ) not in rules:
        raise CheckError(
            "self-test failed: memory-compiler self-dependency must be forbidden"
        )

    # The BMCP protocol crate has no allowed workspace-crate dependencies.
    protocol_rule = next(
        rule for rule in config["rules"] if rule["id"] == "DEP-ALLOW-12"
    )
    if protocol_rule["allowed_targets"] != []:
        raise CheckError(
            "self-test failed: bmcp-protocol must allow no workspace crate targets"
        )

    # V3 explicitly excludes memory-storage from both application crate lists.
    for rule_id in ("DEP-ALLOW-09", "DEP-ALLOW-10"):
        rule = next(
            rule for rule in config["rules"] if rule["id"] == rule_id
        )
        if "memory-storage" in rule["allowed_targets"]:
            raise CheckError(
                f"self-test failed: {rule_id} must not allow memory-storage"
            )

    context_rule = next(
        rule for rule in config["rules"] if rule["id"] == "DEP-ALLOW-05"
    )
    if context_rule["allowed_targets"] != ["memory-domain"]:
        raise CheckError(
            "self-test failed: memory-context must allow only memory-domain"
        )

    # V3 #2180: exactly one L3 -> L4 edge is permitted.
    permitted = ("agent-integration", "memory-runtime")
    rule_map = forbidden_rule_map(rules)

    if "DEP-UP-04" in rule_map.get(permitted, []):
        raise CheckError(
            "self-test failed: DEP-UP-04 must permit "
            "agent-integration -> memory-runtime"
        )

    l3 = config["layers"]["L3"]
    l4 = config["layers"]["L4"]

    for source in l3:
        for target in l4:
            if (source, target) == permitted:
                continue
            if "DEP-UP-04" not in rule_map.get((source, target), []):
                raise CheckError(
                    "self-test failed: DEP-UP-04 must forbid every other "
                    f"L3 -> L4 edge; missing {source} -> {target}"
                )

    narrowing = [
        exception
        for rule in config["rules"]
        if rule["id"] == "DEP-UP-04"
        for exception in rule.get("exceptions", [])
    ]
    if len(narrowing) != 1:
        raise CheckError(
            "self-test failed: DEP-UP-04 must carry exactly one exception"
        )

    # Exceptions cannot widen either layer, pair, adapter, or allowlist rules.
    for rule in config["rules"]:
        if rule["kind"] == "allowlist":
            widened = copy.deepcopy(config)

            # An allowlist's explicitly allowed targets are outside its
            # generated prohibition. When that list is empty, use a
            # deterministic synthetic target outside the workspace universe.
            # In both cases the generated exception pair is guaranteed not
            # to belong to this rule's forbidden source/target pairs.
            allowed_targets = rule["allowed_targets"]
            outside_target = (
                allowed_targets[0]
                if allowed_targets
                else "__self_test_not_forbidden_target__"
            )

            for candidate in widened["rules"]:
                if candidate["id"] == rule["id"]:
                    candidate["exceptions"] = [
                        {
                            "from": rule["source"],
                            "to": outside_target,
                            "reason": "self-test: exception outside prohibition",
                        }
                    ]
                    break

            try:
                expand_rules(widened)
            except CheckError:
                pass
            else:
                raise CheckError(
                    "self-test failed: an allowlist exception outside its "
                    "generated prohibition must be rejected"
                )

    widened = copy.deepcopy(config)
    for rule in widened["rules"]:
        if rule["id"] == "DEP-UP-04":
            rule["exceptions"] = [
                {
                    "from": "agent-integration",
                    "to": "memory-domain",
                    "reason": "self-test: DEP-UP-04 does not forbid L3 -> L0",
                }
            ]

    try:
        expand_rules(widened)
    except CheckError:
        pass
    else:
        raise CheckError(
            "self-test failed: an exception outside a layer rule's pairs "
            "must be rejected"
        )

    if "DEP-UP-01" not in rule_map.get(
        ("memory-domain", "memory-storage"), []
    ):
        raise CheckError(
            "self-test failed: L0 -> L1 forbidden direction must be DEP-UP-01"
        )

    if rule_map.get(("brain-cli", "memory-domain")):
        raise CheckError(
            "self-test failed: L4 -> L0 reverse direction must remain legal"
        )

    if "DEP-UP-02" not in rule_map.get(
        ("memory-storage", "memory-compiler"), []
    ):
        raise CheckError(
            "self-test failed: L1 -> L4 forbidden direction must be DEP-UP-02"
        )

    if "DEP-PORT-01" not in rule_map.get(
        ("memory-storage", "memory-storage-sqlite"), []
    ):
        raise CheckError(
            "self-test failed: storage port rule must be DEP-PORT-01"
        )

    if "DEP-ADAPTER-02" not in rule_map.get(
        ("memory-compiler", "memory-event-store-sqlite"), []
    ):
        raise CheckError(
            "self-test failed: RT-19 compiler adapter prohibition "
            "must be DEP-ADAPTER-02"
        )

    # Dev edges must enter the same architecture-rule evaluation path.
    dev_fixture = [
        {
            "from": "memory-context",
            "to": "memory-store",
            "kind": "dev",
            "optional": False,
            "rename": None,
            "target": None,
        }
    ]
    fixture_violations = record_violations(
        dev_fixture,
        "dev",
        forbidden_rule_map(rules),
        config,
        {
            name: layer
            for layer, names in config["layers"].items()
            for name in names
        },
    )
    if not any(
        violation["from"] == "memory-context"
        and violation["to"] == "memory-store"
        and violation["feature_set"] == "dev"
        and violation["rule_id"] == "DEP-ALLOW-05"
        for violation in fixture_violations
    ):
        raise CheckError(
            "self-test failed: dev edges must execute architecture "
            "allowlist evaluation"
        )

    # UNSCOPED_EDGE must not turn benchmark-only dev dependencies into failures.
    bench_fixture = [
        {
            "from": "brain-bench",
            "to": "memory-domain",
            "kind": "dev",
            "optional": False,
            "rename": None,
            "target": None,
        }
    ]
    bench_violations = record_violations(
        bench_fixture,
        "dev",
        forbidden_rule_map(rules),
        config,
        {
            name: layer
            for layer, names in config["layers"].items()
            for name in names
        },
    )
    if bench_violations:
        raise CheckError(
            "self-test failed: out-of-scope benchmark dev edges "
            "must skip UNSCOPED_EDGE"
        )

    fixture_nodes = {"a", "b", "c"}
    acyclic = [
        {"from": "a", "to": "b"},
        {"from": "b", "to": "c"},
    ]
    cyclic = acyclic + [{"from": "c", "to": "a"}]

    if topological_cycle_nodes(fixture_nodes, acyclic):
        raise CheckError("self-test failed: acyclic graph reported a cycle")

    if not topological_cycle_nodes(fixture_nodes, cyclic):
        raise CheckError("self-test failed: cyclic graph was not detected")

    metadata = run_metadata()
    packages, _ = package_maps(metadata, config)
    workspace_dev = edge_pairs(dependency_edges(packages, kind="dev"))

    if len(workspace_dev) != 14:
        raise CheckError(
            f"self-test failed: expected 14 workspace dev edges, "
            f"got {len(workspace_dev)}"
        )

    missing_dev, unexpected_dev = dev_baseline_drift(config, workspace_dev)
    if missing_dev or unexpected_dev:
        raise CheckError(
            "self-test failed: DEV_AUDIT baseline must mirror workspace dev "
            f"edges; missing={format_edge_names(missing_dev)}; "
            f"unexpected={format_edge_names(unexpected_dev)}"
        )

    dropped_edge = sorted(workspace_dev)[0]
    dropped = copy.deepcopy(config)
    dropped["baseline"]["dev_edges"] = [
        item
        for item in dropped["baseline"]["dev_edges"]
        if (item["from"], item["to"]) != dropped_edge
    ]

    missing_dev, unexpected_dev = dev_baseline_drift(dropped, workspace_dev)
    if missing_dev != [dropped_edge] or unexpected_dev:
        raise CheckError(
            "self-test failed: a missing dev baseline edge must be reported"
        )

    synthetic_edge = ("self-test-synthetic", "self-test-synthetic")
    padded = copy.deepcopy(config)
    padded["baseline"]["dev_edges"].append(
        {"from": synthetic_edge[0], "to": synthetic_edge[1]}
    )

    missing_dev, unexpected_dev = dev_baseline_drift(padded, workspace_dev)
    if unexpected_dev != [synthetic_edge] or missing_dev:
        raise CheckError(
            "self-test failed: an extra dev baseline edge must be reported"
        )

    print(
        "SELF_TEST PASS (229 forbidden pairs; "
        "150 allowlist pairs; "
        "known_violations empty; "
        "DEP-UP-01 direction; reverse L4->L0 allowed; "
        "DEP-UP-02 direction; DEP-PORT-01; DEP-ADAPTER-02; "
        "DEP-UP-04 narrowed to the single V3 edge "
        "agent-integration->memory-runtime; "
        "dev architecture evaluation; "
        "benchmark dev UNSCOPED exemption; "
        "cycle detection; "
        f"{len(workspace_dev)}-edge workspace DEV_AUDIT baseline derived "
        "from cargo metadata)"
    )
    return 0


def build_report(
    *,
    mode: str,
    packages: dict[str, dict[str, Any]],
    layer_by_name: dict[str, str],
    normal_declared: list[dict[str, Any]],
    optional_declared: list[dict[str, Any]],
    dev_edges: list[dict[str, Any]],
    build_edges: list[dict[str, Any]],
    active_edges: dict[str, list[dict[str, Any]]],
    violations: list[dict[str, str]],
    cycles: dict[str, list[str]],
    unexpected_normal: list[dict[str, str]],
    removed_normal: list[dict[str, str]],
    unexpected_optional: list[dict[str, str]],
    removed_optional: list[dict[str, str]],
    unexpected_dev: list[dict[str, str]],
    removed_dev: list[dict[str, str]],
) -> dict[str, Any]:
    return {
        "status": "FAIL" if (
            violations
            or any(cycles.values())
            or unexpected_normal
            or removed_normal
            or unexpected_optional
            or removed_optional
            or unexpected_dev
            or removed_dev
        ) else "PASS",
        "mode": mode,
        "workspace_packages": sorted(packages),
        "layer_by_package": dict(sorted(layer_by_name.items())),
        "declared_normal_edges": normal_declared,
        "declared_optional_edges": optional_declared,
        "dev_edge_scope": "all_workspace_packages_including_out_of_scope",
        "current_dev_edges": [
            {"from": edge["from"], "to": edge["to"]}
            for edge in dev_edges
        ],
        "build_edges": build_edges,
        "active_edges_by_feature_set": active_edges,
        "violations": violations,
        "cycles": cycles,
        "unexpected_normal_edges": unexpected_normal,
        "removed_normal_edges": removed_normal,
        "unexpected_optional_edges": unexpected_optional,
        "removed_optional_edges": removed_optional,
        "unexpected_dev_edges": unexpected_dev,
        "removed_dev_edges": removed_dev,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("hard", "ratchet"), default="ratchet")
    parser.add_argument("--metadata", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--list-rules", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    try:
        config = load_json(CONFIG_PATH)
        rules = expand_rules(config)

        if args.list_rules:
            for source, target, rule_id in sorted(rules):
                print(f"{source} -> {target} [{rule_id}]")
            print(f"TOTAL_FORBIDDEN_PAIRS={len(rules)}")
            return 0

        if args.self_test:
            return self_test(config)

        metadata = load_json(args.metadata) if args.metadata else run_metadata()
        packages, layer_by_name = package_maps(metadata, config)
        baseline = config["baseline"]

        normal_declared = dependency_edges(packages, kind="normal")
        optional_declared = [
            edge for edge in normal_declared if edge["optional"]
        ]
        required_declared = [
            edge for edge in normal_declared if not edge["optional"]
        ]
        dev_edges = dependency_edges(packages, kind="dev")
        build_edges = dependency_edges(packages, kind="build")

        current_required = edge_pairs(required_declared)
        current_optional = edge_pairs(optional_declared)
        current_dev = edge_pairs(dev_edges)

        unexpected_normal, removed_normal = compare_edges(
            current_required,
            baseline_pairs(baseline["declared_normal_edges"]),
        )
        unexpected_optional, removed_optional = compare_edges(
            current_optional,
            baseline_pairs(baseline["declared_optional_edges"]),
        )
        unexpected_dev, removed_dev = compare_edges(
            current_dev,
            baseline_pairs(baseline["dev_edges"]),
        )

        forbidden = forbidden_rule_map(rules)
        violations: list[dict[str, str]] = []
        cycles: dict[str, list[str]] = {}
        active_edges: dict[str, list[dict[str, Any]]] = {}

        # Production architecture evaluation: normal + build, twice.
        # Production DAG cycle detection consumes exactly these same edges.
        for feature_set in FEATURE_SETS:
            active_normal = dependency_edges(
                packages,
                kind="normal",
                feature_set=feature_set,
            )
            active_build = dependency_edges(
                packages,
                kind="build",
                feature_set=feature_set,
            )
            combined = active_normal + active_build
            active_edges[feature_set] = combined

            violations.extend(
                record_violations(
                    combined,
                    feature_set,
                    forbidden,
                    config,
                    layer_by_name,
                    mode=args.mode,
                )
            )

            cycles[feature_set] = topological_cycle_nodes(
                set(layer_by_name),
                combined,
            )

        # Development architecture evaluation: exactly one pass.
        # Dev edges never enter the production DAG cycle detector.
        violations.extend(
            record_violations(
                dev_edges,
                "dev",
                forbidden,
                config,
                layer_by_name,
                mode=args.mode,
            )
        )

        baseline_drift = bool(
            unexpected_normal
            or removed_normal
            or unexpected_optional
            or removed_optional
            or unexpected_dev
            or removed_dev
        )
        if args.mode == "hard":
            baseline_drift = False

        report = build_report(
            mode=args.mode,
            packages=packages,
            layer_by_name=layer_by_name,
            normal_declared=normal_declared,
            optional_declared=optional_declared,
            dev_edges=dev_edges,
            build_edges=build_edges,
            active_edges=active_edges,
            violations=violations,
            cycles=cycles,
            unexpected_normal=unexpected_normal,
            removed_normal=removed_normal,
            unexpected_optional=unexpected_optional,
            removed_optional=removed_optional,
            unexpected_dev=unexpected_dev,
            removed_dev=removed_dev,
        )

        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(
                json.dumps(report, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
                newline="\n",
            )

        print(f"MODE: {args.mode}")
        print(f"WORKSPACE_PACKAGES: {len(packages)}")
        print(f"DECLARED_NORMAL_EDGES: {len(required_declared)}")
        print(f"DECLARED_OPTIONAL_EDGES: {len(optional_declared)}")
        print(f"BUILD_EDGES: {len(build_edges)}")
        print(f"FORBIDDEN_RULE_PAIRS: {len(rules)}")

        print("[DEV_AUDIT]")
        print("DEV_EDGE_SCOPE: all workspace packages, including out_of_scope")
        print(f"DEV_EDGES: {len(dev_edges)}")
        for edge in dev_edges:
            print(f"{edge['from']} -> {edge['to']} [DEV-EDGE]")

        print("[DEV_BASELINE]")
        print(f"BASELINE_DEV_EDGES: {len(baseline['dev_edges'])}")
        print(f"CURRENT_DEV_EDGES: {len(current_dev)}")
        print(f"UNEXPECTED_DEV_EDGES: {len(unexpected_dev)}")
        for edge in unexpected_dev:
            print(f"+ {edge['from']} -> {edge['to']}")
        print(f"REMOVED_DEV_EDGES: {len(removed_dev)}")
        for edge in removed_dev:
            print(f"- {edge['from']} -> {edge['to']}")

        print("[VIOLATIONS]")
        for violation in sorted(
            violations,
            key=lambda item: (
                item["from"],
                item["to"],
                item["rule_id"],
                item["feature_set"],
            ),
        ):
            print(
                f"{violation['from']} -> {violation['to']} "
                f"[{violation['rule_id']}] {violation['feature_set']}"
            )

        print("[CYCLES]")
        for feature_set, nodes in cycles.items():
            print(f"{feature_set}: {', '.join(nodes) if nodes else 'none'}")

        if baseline_drift:
            print("[BASELINE_DRIFT]")
            for label, items in (
                ("UNEXPECTED_NORMAL_EDGES", unexpected_normal),
                ("REMOVED_NORMAL_EDGES", removed_normal),
                ("UNEXPECTED_OPTIONAL_EDGES", unexpected_optional),
                ("REMOVED_OPTIONAL_EDGES", removed_optional),
            ):
                if items:
                    print(label)
                    for edge in items:
                        print(f"  {edge['from']} -> {edge['to']}")

        failed = bool(
            violations
            or any(cycles.values())
            or baseline_drift
        )
        print("RESULT: FAIL" if failed else "RESULT: PASS")
        return 1 if failed else 0

    except CheckError as exc:
        print(f"CHECK_ERROR: {exc}", file=sys.stderr)
        return 2
    except (KeyError, TypeError, ValueError) as exc:
        print(f"CHECK_ERROR: invalid configuration or metadata: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
