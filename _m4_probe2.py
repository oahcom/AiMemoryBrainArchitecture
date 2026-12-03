import json, re
s = '08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json'
d = json.load(open(s, encoding='utf-8'))
oneof = d['oneOf']
defs = d['$defs']

def count_if(node):
    n = 0
    if isinstance(node, dict):
        if 'if' in node and 'then' in node:
            n += 1
        for v in node.values():
            n += count_if(v)
    elif isinstance(node, list):
        for v in node:
            n += count_if(v)
    return n

def enum_count(node):
    n = 0
    if isinstance(node, dict):
        if isinstance(node.get('enum'), list):
            n += 1
        for v in node.values():
            n += enum_count(v)
    elif isinstance(node, list):
        for v in node:
            n += enum_count(v)
    return n

print('%-40s %6s %8s %6s %6s %8s %6s' % ('message_type','req','props','enum','if/then','declared','consts'))
for b in oneof:
    br = b['allOf'][1]
    mt = br['properties']['message_type']['const']
    req = len(br.get('required', []))
    props = len(br.get('properties', {}))
    # merge base envelope declared props count
    env = b['allOf'][0]
    env_ref = env.get('$ref')
    env_props = 0
    if env_ref:
        env_props = len(defs[env_ref.split('/')[-1]].get('properties', {}))
    print('%-40s %6d %8d %6d %6d %8d' % (mt, req, props, enum_count(br), count_if(br), props+env_props))

# root-level message_type enum?
print('root requires:', d.get('required'))
print('defs:', list(defs))
print('schema_version const in commonEnvelope:', defs['commonEnvelope'].get('properties',{}).get('schema_version'))
