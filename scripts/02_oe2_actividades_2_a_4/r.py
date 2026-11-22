import json,sys
sys.stdout.reconfigure(encoding='utf-8')
for f in ["datasetRodillas1.ipynb","datasetRodillas2.ipynb","datasetRodillas3.ipynb"]:
    nb=json.load(open(f,encoding='utf-8'))
    ran=sum(1 for c in nb['cells'] if c['cell_type']=='code' and c.get('outputs'))
    code=sum(1 for c in nb['cells'] if c['cell_type']=='code')
    print(f"===== {f}: {code} celdas de codigo, {ran} con salida")
    for c in nb['cells']:
        s=''.join(c['source'])
        if c['cell_type']=='markdown':
            for l in s.splitlines():
                if l.startswith('#'): print(l)
        else:
            for o in c.get('outputs',[]):
                t=''.join(o.get('text',''))
                for l in t.splitlines():
                    if any(k in l for k in ('VEREDICTO','ARI','NMI','AUC','silhouette','Silhouette','accuracy','Accuracy','control positivo','CONCLUS','indice_auditado')): print('   >',l[:160])
