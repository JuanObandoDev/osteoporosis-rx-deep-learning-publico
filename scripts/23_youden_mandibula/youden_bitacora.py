# Inserta en la Bitacora OE2 la comparacion umbral 0,5 / Youden de mandibula (capa 3), debajo de las tablas de resultados.
import copy, sys, docx
from docx.table import Table
from docx.text.paragraph import Paragraph
RUTA, RESPALDO = sys.argv[1], sys.argv[2]
d = docx.Document(RUTA); d.save(RESPALDO)
B = list(d.element.body.iterchildren())
def buscar(prefijo):
    return [i for i, e in enumerate(B) if e.tag.endswith('}p') and Paragraph(e, d).text.startswith(prefijo)]
assert not any('Youden' in Paragraph(e, d).text for e in B if e.tag.endswith('}p')) or print('AVISO: ya menciona Youden')
i = buscar('Las tres mejores arquitecturas de cada capa')[-1]
assert B[i+1].tag.endswith('}tbl') and B[i-1].tag.endswith('}tbl')
intro0, tabla_top, tabla_base = B[i], B[i+1], B[i-1]
interp0 = B[buscar('Interpretación. Las capas 1 y 2 funcionan casi sin error')[0]]
orden = [Table(tabla_base, d).rows[k].cells[0].text for k in range(1, 7)]
print(orden)
V = {'ResNet50': [('0,5','0,523','0,526','0,102','0,989','0,058'),('0,998','0,739','0,568','0,278','0,728','0,750')],
 'EfficientNet-B3': [('0,5','0,562','0,585','0,230','0,989','0,135'),('0,997','0,738','0,576','0,281','0,745','0,731')],
 'Swin-T': [('0,5','0,605','0,619','0,242','0,959','0,250'),('0,999','0,717','0,520','0,239','0,645','0,789')],
 'DenseNet121': [('0,5','0,592','0,631','0,333','0,992','0,192'),('0,988','0,673','0,609','0,251','0,864','0,481')],
 'VGG19-BN': [('0,5','0,537','0,549','0,209','0,997','0,077'),('0,996','0,652','0,533','0,179','0,727','0,577')],
 'ResNet34-OAI': [('0,5','0,515','0,512','0,080','0,992','0,038'),('0,998','0,582','0,481','0,093','0,665','0,500')]}
assert set(orden) == set(V), orden
def poner(p, t):
    rs = p.runs
    assert not p._p.xpath('.//w:fldChar|.//w:instrText')
    rs[0].text = t
    for r in rs[1:]: r._r.getparent().remove(r._r)
# Parrafo introductorio
intro = copy.deepcopy(intro0)
poner(Paragraph(intro, d), 'Capa 3 de mandíbula con el umbral 0,5 y con el umbral de Youden, para comparar ambos (validación cruzada, 611 lesiones y 52 normales). No reentrenamos: usamos las probabilidades fuera de pliegue ya guardadas. Elegimos el umbral de cada pliegue con los otros cuatro, de modo que ninguna placa interviene en la elección de su propio umbral; la columna de umbral muestra la mediana de los cinco:')
# Tabla: filas encabezado + 12, se parte de la tabla base (7 columnas)
tb = copy.deepcopy(tabla_base); T = Table(tb, d)
filas = tb.xpath('./w:tr')
modelo = filas[1]
for f in filas[2:]: tb.remove(f)
for _ in range(11): tb.append(copy.deepcopy(modelo))
T = Table(tb, d)
def celda(c, t):
    p = c.paragraphs[0]
    if p.runs: poner(p, t)
    else: p.add_run(t)
for c, t in zip(T.rows[0].cells, ['Arquitectura', 'Umbral', 'Exactitud balanceada', 'F1 macro', 'MCC', 'Sensibilidad', 'Especificidad']): celda(c, t)
k = 1
for a in orden:
    for j, fila in enumerate(V[a]):
        um = fila[0] if j == 0 else 'Youden (%s)' % fila[0]
        for c, t in zip(T.rows[k].cells, (a if j == 0 else '', um) + fila[1:]): celda(c, t)
        k += 1
# Interpretacion
interp = copy.deepcopy(interp0); P = Paragraph(interp, d)
rs = P.runs; print([ (r.text[:20], r.bold) for r in rs[:3]])
assert rs[0].text.startswith('Interpretación')
txt = 'El umbral de Youden no cambia el AUC-ROC: solo mueve el punto de corte. Frente a 0,5, sube la exactitud balanceada y la especificidad en las seis arquitecturas, y baja la sensibilidad. EfficientNet-B3 pasa de 0,562 a 0,738 de exactitud balanceada, con especificidad de 0,135 a 0,731 y sensibilidad de 0,989 a 0,745. El F1 macro baja en cinco arquitecturas y el MCC solo mejora de forma clara en ResNet50 y EfficientNet-B3, porque con 611 lesiones y 52 normales perder lesiones pesa mucho en esas métricas. Los umbrales quedan entre 0,988 y 0,999, señal de probabilidades saturadas, y con 52 normales la estimación es incierta: el IC95 por remuestreo de la especificidad de EfficientNet-B3 va de 0,60 a 0,85. Registramos esta comparación sin cambiar la configuración de referencia, que sigue con el umbral 0,5.'
if rs[0].text.strip() == 'Interpretación.':
    rs[1].text = txt
    for r in rs[2:]: r._r.getparent().remove(r._r)
else:
    raise SystemExit('formato inesperado de Interpretación')
ancla = tabla_top
for e in (intro, tb, interp):
    ancla.addnext(e); ancla = e
d.save(RUTA); print('ok')
