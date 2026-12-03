import re
p = 'crates/bmcp-protocol/src/unified_1_2_17_specs.rs'
t = open(p, encoding='utf-8').read()
start = t.index('pub static BRANCHES')
body = t[start:]
blocks = body.split('    BranchSpec {')[1:]
print('blocks', len(blocks))
for b in blocks:
    mt = re.search(r'message_type: "([^"]+)"', b).group(1)
    def arr_count(name):
        m = re.search(name + r': &\[(.*?)\n        \]', b, re.S)
        if not m: return -1
        return len(re.findall(r'"[^"]*"', m.group(1)))
    enums_block = re.search(r'enums: &\[(.*?)\n        \]', b, re.S)
    enum_entries = 0
    if enums_block:
        enum_entries = len(re.findall(r'\("([^"]+)"', enums_block.group(1)))
    cond = 0
    cond_block = re.search(r'conditions: &\[(.*?)\n        \]', b, re.S)
    if cond_block:
        cond = len(re.findall(r'ConditionSpec \{', cond_block.group(1)))
    print('%-40s env=%-3s br=%-3s decl=%-3s enums=%-2d cond=%-2d schema=%s' % (
        mt, arr_count('envelope_required'), arr_count('branch_required'),
        arr_count('declared'), enum_entries, cond,
        re.search(r'schema: &(\w+)', b).group(1)))
