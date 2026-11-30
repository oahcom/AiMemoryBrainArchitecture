import subprocess, io
base = subprocess.run(["git","show","origin/main:14-ai-development/work-items/INDEX.md"],capture_output=True).stdout.decode("utf-8")
cur = io.open("14-ai-development/work-items/INDEX.md",encoding="utf-8").read()
row = [l for l in cur.splitlines() if "AID-2026-500" in l][0]
out = base.rstrip("\n") + "\n" + row + "\n"
io.open("14-ai-development/work-items/INDEX.md","w",encoding="utf-8",newline="\n").write(out)
print("row:", row[:90])
