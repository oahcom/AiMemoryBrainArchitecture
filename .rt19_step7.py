import json
import pathlib

p = pathlib.Path(r"D:\code\wt-rt19s4\scripts\ci\crate_layers.json")
config = json.loads(p.read_text(encoding="utf-8"))
dev = config["baseline"]["dev_edges"]
dev = [edge for edge in dev if (edge["from"], edge["to"]) != ("memory-compiler", "memory-compiler")]
dev.append({"from": "memory-compiler", "to": "memory-event-store"})
config["baseline"]["dev_edges"] = sorted(dev, key=lambda item: (item["from"], item["to"]))
p.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8", newline="")
print([e for e in config["baseline"]["dev_edges"] if e["from"] == "memory-compiler"])
