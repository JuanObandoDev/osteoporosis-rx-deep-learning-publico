import docx,sys,os
from docx.oxml.ns import qn
src,out,imgdir=sys.argv[1:4]; os.makedirs(imgdir,exist_ok=True)
d=docx.Document(src); rels=d.part.rels
body=d.element.body; lines=[]; n=0; ti=0
from docx.table import Table; from docx.text.paragraph import Paragraph
for el in body.iterchildren():
    if el.tag==qn('w:p'):
        p=Paragraph(el,d)
        for b in el.iter(qn('a:blip')):
            rid=b.get(qn('r:embed')); part=rels[rid].target_part; n+=1
            ext=os.path.splitext(part.partname)[1]; fn=f'img{n:02d}{ext}'
            open(os.path.join(imgdir,fn),'wb').write(part.blob); lines.append(f'[[IMAGEN {fn}]]')
        if p.text.strip(): lines.append(f'<{p.style.name}> {p.text}')
    elif el.tag==qn('w:tbl'):
        t=Table(el,d); ti+=1; lines.append(f'[[TABLA {ti}]]')
        for r in t.rows: lines.append(' | '.join(c.text.replace('\n',' ') for c in r.cells))
        lines.append('[[FIN TABLA]]')
open(out,'w',encoding='utf-8').write('\n'.join(lines)); print(n,ti,len(lines))
