import subprocess, io
cur=io.open("14-ai-development/work-items/INDEX.md",encoding="utf-8").read()
main=subprocess.run(["git","show","origin/main:14-ai-development/work-items/INDEX.md"],capture_output=True).stdout.decode()
def rows(t): return {l.split("](")[0].split("[")[1]: l for l in t.splitlines() if l.startswith("| [AID-")}
c,m=rows(cur),rows(main)
diff=[k for k in c if k in m and c[k]!=m[k]]
print("differing existing rows:", diff)
print("only in cur:", [k for k in c if k not in m])
