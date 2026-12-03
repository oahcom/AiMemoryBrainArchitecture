import json
s='08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json'
d=json.load(open(s,encoding='utf-8'))
for i,b in enumerate(d['oneOf']):
    mt=b['allOf'][1]['properties']['message_type']['const']
    found=[]
    def walk(n,p):
        if isinstance(n,dict):
            if isinstance(n.get('enum'),list):
                found.append((p,n['enum']))
            for k,v in n.items(): walk(v,p+'/'+k)
        elif isinstance(n,list):
            for j,v in enumerate(n): walk(v,p+'/'+str(j))
    walk(b,'')
    print(mt)
    for p,e in found: print('   ',p,'=',e)
