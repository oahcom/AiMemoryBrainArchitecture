import io
p=".github/workflows/required-context-drift.yml"
t=io.open(p,encoding="utf-8").read()
old="          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}"
new="          GITHUB_TOKEN: ${{ secrets.REPO_ADMIN_TOKEN || secrets.PROTECTION_FINGERPRINT_TOKEN || secrets.GITHUB_TOKEN }}"
assert t.count(old)==2,t.count(old)
io.open(p,"w",encoding="utf-8",newline="\n").write(t.replace(old,new))
print("ok")
