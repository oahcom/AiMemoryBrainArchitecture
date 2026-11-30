import subprocess, io
head = subprocess.run(["git","show","HEAD:14-ai-development/work-items/INDEX.md"],capture_output=True).stdout.decode("utf-8")
main = subprocess.run(["git","show","origin/main:14-ai-development/work-items/INDEX.md"],capture_output=True).stdout.decode("utf-8")
def line_for(text, aid):
    for l in text.splitlines():
        if f"[{aid}](" in l: return l
    return None
lines = head.rstrip("\n").splitlines()
for aid in ["AID-2026-385","AID-2026-440"]:
    good = line_for(main, aid)
    for i,l in enumerate(lines):
        if f"[{aid}](" in l:
            lines[i] = good
out = "\n".join(lines) + "\n"
if "[AID-2026-500]" not in out:
    out = out.rstrip("\n") + "\n" + line_for(head, "AID-2026-500") + "\n"
io.open("14-ai-development/work-items/INDEX.md","w",encoding="utf-8",newline="\n").write(out)
print("done")
