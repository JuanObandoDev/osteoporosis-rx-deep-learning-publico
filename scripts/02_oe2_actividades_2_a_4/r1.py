import json,sys
sys.stdout.reconfigure(encoding='utf-8')
nb=json.load(open("auditoriaDatasetRodilla1.ipynb",encoding='utf-8'))
for i in (2,5,10):
    s=''.join(nb['cells'][i]['source'])
    print(f"--- cell {i} exec_count={nb['cells'][i].get('execution_count')}")
    print(s[:1200] if i!=10 else '\n'.join(l for l in s.splitlines() if 'comparativa' in l.lower() or 'csv' in l.lower()))
