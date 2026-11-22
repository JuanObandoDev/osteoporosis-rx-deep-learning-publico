"""Referencias del informe en formato IEEE (verificadas en Crossref, DataCite y NCBI)."""
import html, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
V3 = json.load(open(os.path.join(HERE, "v3_referencias.json"), encoding="utf-8"))["referencias"]
DV = json.load(open(os.path.join(HERE, "dois_verificados.json"), encoding="utf-8"))
NU = json.load(open(os.path.join(HERE, "refs_nuevas.json"), encoding="utf-8"))


def iniciales(nombre):
    out = []
    for p in re.split(r"\s+", nombre.strip()):
        if p:
            out.append("-".join(s[0].upper() + "." for s in p.split("-") if s))
    return " ".join(out)


def limpiar(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", t or ""))).strip()


def autores(lista):
    nombres = []
    for g, f in lista:
        if not f:
            continue
        g = g.strip()
        if g and len(g.replace(".", "").replace(" ", "")) <= 3 and g.replace(".", "").replace(" ", "").isupper():
            ini = " ".join(c + "." for c in g.replace(".", "").replace(" ", ""))
        else:
            ini = iniciales(g) if g else ""
        nombres.append(("%s %s" % (ini, f.strip())).strip())
    if len(nombres) > 6:
        return nombres[0] + " et al."
    if len(nombres) > 1:
        return ", ".join(nombres[:-1]) + " y " + nombres[-1]
    return nombres[0] if nombres else ""


def articulo(m, revista=None):
    partes = [autores(m["autores"]), "«%s»" % limpiar(m["titulo"]).rstrip(".")]
    rev = revista or limpiar(m.get("revista"))
    if m.get("tipo") in ("proceedings-article", "book-chapter"):
        rev = "en " + rev
    partes.append(rev)
    if m.get("vol"):
        partes.append("vol. %s" % m["vol"])
    if m.get("num"):
        partes.append("n.º %s" % m["num"])
    if m.get("pag"):
        partes.append(("pp. %s" if "-" in m["pag"] else "p. %s") % m["pag"].replace("--", "-"))
    elif m.get("art"):
        partes.append("art. %s" % m["art"])
    partes.append(str(m["anio"]))
    t = ", ".join(p for p in partes if p)
    if m.get("doi"):
        t += ", doi: %s" % m["doi"].replace("bf", "BF") if m["doi"].startswith("10.1007/bf") else ", doi: %s" % m["doi"]
    elif m.get("pmid"):
        t += ", PMID: %s" % m["pmid"]
    return t + "."


def dataset(m, editor=None, tipo="Conjunto de datos"):
    return "%s, «%s», [%s], %s, %s, doi: %s." % (autores(m["autores"]), limpiar(m["titulo"]), tipo, editor or m["editor"],
                                                 m["anio"], m["doi"])


REFS = dict(V3)
for k in ("koot1996", "cannon2009", "klemetti1994", "devlin2007"):
    REFS[k] = articulo(DV[k])
REFS["koot1996"] = REFS["koot1996"].replace("EVALUATION OF THE SINGH INDEX FOR MEASURING OSTEOPOROSIS",
                                            "Evaluation of the Singh index for measuring osteoporosis")

c5 = dict(NU["c5"]); c5["revista"] = "Hawaii Medical Journal"; c5["pag"] = "185-187"
REFS.update({
    "jergas1994": articulo(NU["c1"]),
    "epstein1986": articulo(NU["c2"]),
    "dheeraj2022": articulo(dict(NU["c3"], vol="14", num="3", art="e23131")),
    "yen2024": articulo(NU["c4"]),
    "aboyoussef2007": articulo(c5),
    "bottai2016": articulo(dict(NU["c6"], vol="13", num="2", pag="119-122",
                                autores=[("V.", "Bottai"), ("S.", "Giannotti"), ("G.", "Raffaetà"), ("M.", "Mazzantini"),
                                         ("F.", "Casella"), ("G.", "De Paola"), ("X", "et al.")])),
    "gomez2026": articulo(NU["c8"]),
    "choksi2023": articulo(NU["c9"]),
    "ivanovic2025": articulo(NU["c10"]),
    "kasalak2023": articulo(NU["c11"]),
    "imexhs": "IMEXHS, «Panorama laboral de la radiología en Colombia», blog institucional, con base en la Política "
              "Pública de Talento Humano en Salud 2025-2035 del Ministerio de Salud y Protección Social. [En línea]. "
              "Disponible: https://imexhs.com/blog/panorama-laboral-de-la-radiologia-en-colombia. Consultado: sep. 2026.",
    "abedeen2023": articulo(NU["fracatlas"]),
    "cheng2021": articulo(NU["pelvixnet"]),
    "hamamci2023": articulo(dict(NU["dentex"], revista="Medical Image Computing and Computer Assisted Intervention – MICCAI 2023, Lecture Notes in Computer Science, vol. 14225")),
    "tiulpin2018": articulo(NU["tiulpin2018"]),
    "nyul2000": articulo(NU["nyul"]).replace("Xuan Zhang", "X. Zhang"),
    "pizer1987": "S. M. Pizer et al., «Adaptive histogram equalization and its variations», Computer Vision, Graphics, and "
                 "Image Processing, vol. 39, n.º 3, pp. 355-368, 1987, doi: 10.1016/S0734-189X(87)80186-X.",
    "abdi2015": articulo(NU["hxt"]),
    "mei2022": articulo(NU["radimagenet"]),
    "kellgren1957": articulo(NU["kl"]),
    "harris2020": articulo(NU["numpy"]),
    "simonyan2015": "K. Simonyan y A. Zisserman, «Very deep convolutional networks for large-scale image recognition», en "
                    "International Conference on Learning Representations (ICLR), 2015, doi: 10.48550/arXiv.1409.1556.",
    "tan2019": "M. Tan y Q. V. Le, «EfficientNet: Rethinking model scaling for convolutional neural networks», en Proceedings "
               "of the 36th International Conference on Machine Learning (ICML), PMLR, vol. 97, pp. 6105-6114, 2019.",
    "cohen2022": "J. P. Cohen et al., «TorchXRayVision: A library of chest X-ray datasets and models», en Proceedings of the "
                 "5th International Conference on Medical Imaging with Deep Learning (MIDL), PMLR, vol. 172, pp. 231-249, 2022.",
    "oquab2024": "M. Oquab et al., «DINOv2: Learning robust visual features without supervision», Transactions on Machine "
                 "Learning Research, 2024, doi: 10.48550/arXiv.2304.07193.",
    "loshchilov2019": "I. Loshchilov y F. Hutter, «Decoupled weight decay regularization», en International Conference on "
                      "Learning Representations (ICLR), 2019, doi: 10.48550/arXiv.1711.05101.",
    "vandermaaten2008": "L. van der Maaten y G. Hinton, «Visualizing data using t-SNE», Journal of Machine Learning Research, "
                        "vol. 9, n.º 86, pp. 2579-2605, 2008.",
    "pedregosa2011": "F. Pedregosa et al., «Scikit-learn: Machine learning in Python», Journal of Machine Learning Research, "
                     "vol. 12, pp. 2825-2830, 2011.",
    "ds_zenodo_rod": dataset(NU["ds_zenodo_rod"]),
    "ds_mend_rod": dataset(dict(NU["ds_mend_rod"], autores=[("I. M.", "Wani")])),
    "ds_chen": dataset(NU["ds_chen"]),
    "ds_fracatlas": dataset(NU["ds_fracatlas"]),
    "ds_mend_cad": dataset(NU["ds_mend_cad"]),
    "ds_pelvix": dataset(NU["ds_pelvix"]),
    "ds_hxt": dataset(NU["ds_hxt"]),
    "ds_73n": dataset(dict(NU["ds_73n"], autores=[("W.", "Brahmi"), ("I.", "Jdey"), ("F.", "Drira")])),
    "ds_dentex": dataset(NU["ds_dentex"]),
    "ds_cluj": dataset(NU["ds_cluj"]),
    "w_oai": dataset(NU["w_oai"], tipo="Pesos de modelo"),
})
# Bottai: más de seis autores
REFS["bottai2016"] = REFS["bottai2016"].replace("V. Bottai, S. Giannotti, G. Raffaetà, M. Mazzantini, F. Casella, G. De Paola y X et al.", "V. Bottai et al.")

if __name__ == "__main__":
    for k in ["jergas1994", "epstein1986", "dheeraj2022", "yen2024", "aboyoussef2007", "bottai2016", "gomez2026", "choksi2023",
              "ivanovic2025", "kasalak2023", "koot1996", "cannon2009", "klemetti1994", "devlin2007", "abedeen2023", "cheng2021",
              "hamamci2023", "tiulpin2018", "nyul2000", "abdi2015", "mei2022", "kellgren1957", "harris2020", "ds_zenodo_rod",
              "ds_mend_rod", "ds_chen", "ds_fracatlas", "ds_mend_cad", "ds_pelvix", "ds_hxt", "ds_73n", "ds_dentex", "ds_cluj", "w_oai"]:
        print(k, "|", REFS[k])
