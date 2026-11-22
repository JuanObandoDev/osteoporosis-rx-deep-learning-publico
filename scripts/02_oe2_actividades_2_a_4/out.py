import json,sys
sys.stdout.reconfigure(encoding='utf-8')
f=sys.argv[1]
nb=json.load(open(f,encoding='utf-8'))
for i,c in enumerate(nb['cells']):
    if c['cell_type']!='code': continue
    src=''.join(c['source']).splitlines()
    txt=[]
    for o in c.get('outputs',[]):
        if 'text' in o: txt.append(''.join(o['text']))
        elif o.get('output_type')=='error': txt.append("ERROR %s: %s"%(o['ename'],o['evalue']))
        elif 'data' in o:
            d=o['data']
            if 'image/png' in d: txt.append('[IMG]')
            elif 'text/plain' in d: txt.append(''.join(d['text/plain']))
    t='\n'.join(txt)
    t='\n'.join(l for l in t.splitlines() if '%|' not in l and '━' not in l)
    print(f"\n#### [{i}] exec={c.get('execution_count')} {src[0] if src else ''}\n{t[:6000]}")
