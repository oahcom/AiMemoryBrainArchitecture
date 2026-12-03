import json
import pathlib

root = pathlib.Path(r"D:\code\wt-rt19s4")

p = root / "scripts/ci/crate_layers.json"
config = json.loads(p.read_text(encoding="utf-8"))
baseline = config["baseline"]

normal = baseline["declared_normal_edges"]
if {"from": "memory-compiler", "to": "memory-event-store"} not in normal:
    normal.append({"from": "memory-compiler", "to": "memory-event-store"})
normal.sort(key=lambda item: (item["from"], item["to"]))

baseline["declared_optional_edges"] = []
baseline["known_violations"] = []

p.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8", newline="")

p = root / "scripts/ci/rt19_pending_removal.json"
p.write_text(
    json.dumps(
        {
            "schema_version": 1,
            "remove_by": "#2295/#2300",
            "edges": [],
        },
        indent=2,
    )
    + "\n",
    encoding="utf-8",
    newline="",
)
print("json updated")
