import json,sys
sys.stdout.reconfigure(encoding='utf-8')
f=sys.argv[1]
nb=json.load(open(f,encoding='utf-8'))
for i,c in enumerate(nb['cells']):
    s=''.join(c['source'])
    print(f"\n######## [{i}] {c['cell_type']} id={c.get('id')}")
    print(s)
