# Agrega Grad-CAM++ a la propuesta v3: dos menciones y la referencia [111]. Guarda antes un respaldo.
# Uso: python propuesta_gradcam_pp.py <propuesta.docx> <respaldo.docx>
import copy, os, shutil, sys
import docx

F, RESPALDO = sys.argv[1], sys.argv[2]
assert not os.path.exists(os.path.join(os.path.dirname(F), "~$" + os.path.basename(F)[2:])), "la propuesta esta abierta en Word"
assert not os.path.exists(RESPALDO), "ya existe el respaldo"
shutil.copy2(F, RESPALDO)
d = docx.Document(F)
CAMBIOS = [("como Grad-CAM y LIME [27][28]", "como Grad-CAM [27], Grad-CAM++ [111] y LIME [28]"),
           ("con Grad-CAM [27] y, de forma complementaria, con LIME [28]",
            "con Grad-CAM [27] y, de forma complementaria, con Grad-CAM++ [111] y LIME [28]")]
for viejo, nuevo in CAMBIOS:
    rs = [r for p in d.paragraphs for r in p.runs if viejo in r.text]
    assert len(rs) == 1, viejo
    rs[0].text = rs[0].text.replace(viejo, nuevo)
ultima = [p for p in d.paragraphs if p.text.startswith("[110]")]
assert len(ultima) == 1 and not any(p.text.startswith("[111]") for p in d.paragraphs)
e = copy.deepcopy(ultima[0]._p)
ultima[0]._p.addnext(e)
p = docx.text.paragraph.Paragraph(e, ultima[0]._parent)
p.runs[0].text = "[111]"
p.runs[1].text = ("\tA. Chattopadhay, A. Sarkar, P. Howlader y V. N. Balasubramanian, «Grad-CAM++: Generalized Gradient-Based "
                  "Visual Explanations for Deep Convolutional Networks», en 2018 IEEE Winter Conference on Applications of "
                  "Computer Vision (WACV), pp. 839-847, 2018, doi: 10.1109/WACV.2018.00097.")
d.save(F)
print("ok")
