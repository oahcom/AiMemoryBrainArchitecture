import subprocess, io
base = subprocess.run(["git","show","2fc0d1277:14-ai-development/work-items/INDEX.md"],capture_output=True).stdout.decode("utf-8")
cur = io.open("14-ai-development/work-items/INDEX.md",encoding="utf-8").read()
row = [l for l in cur.splitlines() if "AID-2026-500" in l][0]
io.open("14-ai-development/work-items/INDEX.md","w",encoding="utf-8",newline="\n").write(base.rstrip("\n")+"\n"+row+"\n")
print("ok")
