import json, pathlib, sys, urllib.request

ROOT = pathlib.Path(r"D:\code\_aimb\wt-rtgates")
sys.path.insert(0, str(ROOT))

TOK = pathlib.Path(r"D:\code\_aimb\.ghtok").read_text().strip()
req = urllib.request.Request(
    "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/2563",
    headers={"Authorization": "bearer " + TOK, "User-Agent": "x", "Accept": "application/vnd.github+json"},
)
with urllib.request.urlopen(req, timeout=60) as r:
    body = json.load(r)["body"]

from scripts.governance.session_evidence import validate as v

field = v._extract_field(body, "Session evidence reference(s)")
print("FIELD:", repr(field))
print("REFS:", v._parse_reference_lines(field, "PR"))
print("RELATED:", repr(v._extract_field(body, "Related issue(s)")))
print("AI:", repr(v._extract_field(body, "AI-assisted work")))
