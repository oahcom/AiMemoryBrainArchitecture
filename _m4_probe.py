import json, sys, glob, os
s = '08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json'
d = json.load(open(s, encoding='utf-8'))
print('top keys:', list(d.keys()))
for k in ('definitions', '$defs'):
    if k in d:
        print(k, 'count', len(d[k]))
oneof = d.get('oneOf', [])
print('oneOf branches:', len(oneof))
mts = []
for i, b in enumerate(oneof):
    try:
        mt = b['allOf'][1]['properties']['message_type']['const']
    except Exception as e:
        mt = '?? ' + str(e)
    mts.append(mt)
print('message_types:')
for m in mts:
    print(' ', m)
# any global enum of message types?
def walk(node, path=''):
    if isinstance(node, dict):
        if 'enum' in node and isinstance(node['enum'], list) and len(node['enum']) > 3:
            print('ENUM at', path, '=', node['enum'][:40])
        for k, v in node.items():
            walk(v, path + '/' + str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            walk(v, path + '/' + str(i))
print('--- large enums ---')
walk(d)
