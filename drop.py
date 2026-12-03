import json, re

p = 'scripts/ci/rt_gates.json'
raw = open(p, encoding='utf-8').read()
hdr = '  "registered_pending": [\n'
i = raw.index(hdr) + len(hdr)
j = raw.index('\n  ],\n  "gates": [')
body = raw[i:j]
blocks = re.findall(r'    \{\n      "path".*?\n    \}', body, re.S)
drop = {'RT-02', 'RT-05', 'RT-07', 'RT-15', 'RT-19', 'RT-20'}
keep, dropped = [], []
for b in blocks:
    t = re.search(r'"owner_track": "(RT-\d+)"', b).group(1)
    (dropped if t in drop else keep).append((t, b))
print('blocks', len(blocks), 'kept', len(keep), 'dropped', [t for t, _ in dropped])
print('kept order', [t for t, _ in keep])
out = raw[:i] + ',\n'.join(b for _, b in keep) + raw[j:]
open(p, 'w', encoding='utf-8', newline='\n').write(out)
o = json.loads(out)
print('pending', len(o['registered_pending']), [e['owner_track'] for e in o['registered_pending']])
print('gates', len(o['gates']), 'exclusions', len(o['exclusions']))
