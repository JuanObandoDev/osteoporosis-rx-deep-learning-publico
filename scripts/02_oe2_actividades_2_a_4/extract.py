import json,glob,io,sys
sys.stdout.reconfigure(encoding='utf-8')
out=sys.argv[1]+"/"
for f in sorted(glob.glob("auditoriaDataset*.ipynb")):
    nb=json.load(open(f,encoding='utf-8'))
    buf=io.StringIO()
    for i,c in enumerate(nb['cells']):
        src=''.join(c['source'])
        if c['cell_type']=='markdown':
            buf.write(f"\n### MD[{i}]\n{src}\n"); continue
        buf.write(f"\n### CODE[{i}] ({src.splitlines()[0] if src else ''})\n")
        for o in c.get('outputs',[]):
            if 'text' in o: buf.write(''.join(o['text']))
            elif o.get('output_type')=='error': buf.write(f"ERROR {o['ename']}: {o['evalue']}\n")
            elif 'data' in o:
                d=o['data']
                if 'image/png' in d: buf.write("[IMG]\n")
                elif 'text/plain' in d: buf.write(''.join(d['text/plain'])+"\n")
    s=buf.getvalue()
    open(out+f.replace('.ipynb','.txt'),'w',encoding='utf-8').write(s)
    print(f,len(nb['cells']),len(s))
