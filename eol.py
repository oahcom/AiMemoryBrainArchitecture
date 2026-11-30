import subprocess
for ref,path in [("origin/main","14-ai-development/work-items/INDEX.md"),("HEAD","14-ai-development/work-items/INDEX.md")]:
    b=subprocess.run(["git","show",f"{ref}:{path}"],capture_output=True).stdout
    print(ref, "CRLF", b.count(b"\r\n"), "LF", b.count(b"\n"), "bytes", len(b))
