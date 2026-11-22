p = "a13_bitacora.py"
s = open(p, encoding="utf-8").read()
R = [
    # tabla de tareas
    ('''    ["Rodilla", "Baja masa ósea", "Normal / osteopenia u osteoporosis", "42, 43, 44", "18"],
    ["Cadera", "Fractura (FracAtlas)", "Sin fractura / fractura", "42, 43, 44", "18"],
    ["Cadera", "Fractura (PelviXNet)", "Normal / fractura de cadera o pelvis", "42, 43, 44", "18"],
    ["Mandíbula", "Diagnóstico dental (exploratoria)", "Caries, caries profunda, lesión periapical, diente retenido (multietiqueta)", "42, 43, 44", "18"],
    ["Rodilla", "Grado KL (control positivo)", "0 a 4", "42", "6"],
], [1200, 2200, 3400, 1300, 1200], size=9)''',
     '''    ["Rodilla — baja masa ósea vs. normal", "Zenodo y Mendeley", "Normal / osteopenia u osteoporosis", "42, 43, 44", "18"],
    ["Cadera (FracAtlas) — fractura vs. sin fractura", "FracAtlas", "Sin fractura / fractura", "42, 43, 44", "18"],
    ["Cadera (PelviXNet) — fractura vs. normal", "PelviXNet", "Normal / fractura de cadera o pelvis", "42, 43, 44", "18"],
    ["Mandíbula (DENTEX) — diagnósticos dentales (exploratoria)", "DENTEX", "Caries, caries profunda, lesión periapical, diente retenido (multietiqueta)", "42, 43, 44", "18"],
    ["Rodilla (Kaggle/OAI) — grado KL (control positivo)", "Kaggle (OAI)", "Grados 0 a 4", "42", "6"],
], [2900, 1500, 2700, 1200, 1000], size=8.5)
Pn("Cada tarea se nombra por la región, el dataset de donde vienen las imágenes (entre paréntesis) y lo que detecta el modelo. "
   "FracAtlas y PelviXNet son dos datasets de cadera: ambas tareas detectan fractura frente a normal, pero se entrenan por separado.")'''),
    ('tabla(["Región", "Tarea", "Clases (positiva al final)", "Semillas", "Corridas"], [',
     'tabla(["Tarea", "Imágenes", "Clases (positiva al final)", "Semillas", "Corridas"], ['),
    # nombres en la tabla binaria
    ('''for t, nom in (("osteoporosis_bin", "Rodilla"), ("fracatlas", "FracAtlas"), ("pelvixnet_bin", "PelviXNet")):''',
     '''for t, nom in (("osteoporosis_bin", "Rodilla — baja masa ósea vs. normal"), ("fracatlas", "Cadera (FracAtlas) — fractura vs. sin fractura"),
               ("pelvixnet_bin", "Cadera (PelviXNet) — fractura vs. normal")):'''),
    ('''      [950, 1450, 850, 1500, 750, 750, 650, 800, 800, 800], size=7.5)''',
     '''      [1350, 1350, 800, 1400, 700, 700, 650, 750, 750, 750], size=7.5)'''),
    ('''Pn("Mandíbula (promedio de los cuatro diagnósticos) y grado KL — exactitud balanceada y AUC de validación:")''',
     '''Pn("Mandíbula (DENTEX) — diagnósticos dentales (promedio de los cuatro diagnósticos) y Rodilla (Kaggle/OAI) — grado KL "
   "(control) — métricas de validación:")'''),
    ('''tabla(["Modelo", "DENTEX: exactitud", "DENTEX: exactitud balanceada", "DENTEX: AUC", "KL: exactitud", "KL: exactitud balanceada",
       "KL: AUC"],''',
     '''tabla(["Modelo", "Mandíbula: exactitud", "Mandíbula: exactitud balanceada", "Mandíbula: AUC", "Grado KL: exactitud",
       "Grado KL: exactitud balanceada", "Grado KL: AUC"],'''),
    ('''Pn("Mandíbula por diagnóstico — exactitud balanceada y AUC de validación (promedio de las tres semillas):")''',
     '''Pn("Mandíbula (DENTEX) — cada diagnóstico por separado: exactitud balanceada / AUC de validación (promedio de las tres semillas):")'''),
    # fuentes de las figuras
    ('"Fuente: entrenamientoModelos.", 6.5)\nfigura("a13_confusion.png"', '"Fuente: resultadosEntrenamiento.", 6.5)\nfigura("a13_confusion.png"'),
    ('entre paréntesis, porcentaje de cada clase real). Fuente: entrenamientoModelos.", 6.5)',
     'entre paréntesis, porcentaje de cada clase real). Fuente: resultadosEntrenamiento.", 6.5)'),
    ('"(abajo) por época, promedio de las semillas. Fuente: entrenamientoModelos.", 6.6)',
     '"(abajo) por época, promedio de las semillas. Fuente: resultadosEntrenamiento.", 6.6)'),
    # procedimiento: mencionar el notebook de analisis
    ('''"rodilla) y los pesos del modelo. Las métricas de prueba no se calcularon en esta actividad.")''',
     '''"rodilla) y los pesos del modelo. Las métricas de prueba no se calcularon en esta actividad. El notebook "
  "resultadosEntrenamiento analiza después esos resultados de validación (exactitud, matrices de confusión, curvas, DENTEX por "
  "diagnóstico y costo) sin reentrenar.")'''),
]
for a, b in R:
    assert s.count(a) == 1, a[:70]
    s = s.replace(a, b)
open(p, "w", encoding="utf-8").write(s)
print("ok")
