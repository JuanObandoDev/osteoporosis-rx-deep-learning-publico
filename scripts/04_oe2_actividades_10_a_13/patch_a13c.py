p = "a13_bitacora.py"
s = open(p, encoding="utf-8").read()
R = [
# datos adicionales
('''ORDEN = list(PROTO)
''', '''ORDEN = list(PROTO)
ACC = pd.read_csv(os.path.join(SP, IMGDIR, "a13_exactitud.csv"))
DEN = pd.read_csv(os.path.join(SP, IMGDIR, "a13_dentex_diagnostico.csv"))
TIE = pd.read_csv(os.path.join(SP, IMGDIR, "a13_tiempos.csv"))


def acc(t, a):
    return ACC[(ACC.tarea == t) & (ACC.modelo == a)]["exactitud_simple"].mean()
'''),
# tabla binaria con exactitud simple
('''        filas.append([nom if a == ORDEN[0] else "", NOMBRE[a], ms(u, "exactitud"), c(u["sensibilidad"].mean()),''',
 '''        filas.append([nom if a == ORDEN[0] else "", NOMBRE[a], c(acc(t, a)), ms(u, "exactitud"), c(u["sensibilidad"].mean()),'''),
('''tabla(["Tarea", "Modelo", "Exactitud balanceada", "Sensib.", "Especif.", "F1", "AUC-ROC", "AUC-PR", "MCC"], filas,
      [1050, 1600, 1650, 850, 850, 750, 900, 850, 800], size=8)''',
 '''tabla(["Tarea", "Modelo", "Exactitud", "Exactitud balanceada", "Sensib.", "Especif.", "F1", "AUC-ROC", "AUC-PR", "MCC"], filas,
      [950, 1450, 850, 1500, 750, 750, 650, 800, 800, 800], size=7.5)'''),
('''Pn("Tareas binarias — métricas de validación (media ± desviación entre las tres semillas; exactitud balanceada):")''',
 '''Pn("Tareas binarias — métricas de validación (promedio de las tres semillas; la exactitud balanceada con su desviación). "
   "Exactitud: proporción total de aciertos; exactitud balanceada: promedio de sensibilidad y especificidad; umbral 0,5:")'''),
# dental + KL con exactitud
('''    filas.append([NOMBRE[a], ms(u, "exactitud"), c(u["auc"].mean()), c(k["exactitud"].mean()), c(k["auc"].mean())])
tabla(["Modelo", "DENTEX: exactitud balanceada", "DENTEX: AUC", "Grado KL: exactitud balanceada", "Grado KL: AUC"], filas,
      [1900, 2100, 1500, 2300, 1500], size=9)''',
 '''    filas.append([NOMBRE[a], c(acc("dental", a)), ms(u, "exactitud"), c(u["auc"].mean()), c(acc("kl", a)),
                  c(k["exactitud"].mean()), c(k["auc"].mean())])
tabla(["Modelo", "DENTEX: exactitud", "DENTEX: exactitud balanceada", "DENTEX: AUC", "KL: exactitud", "KL: exactitud balanceada",
       "KL: AUC"], filas, [1600, 1150, 1750, 1000, 1100, 1450, 1250], size=8)
Pn("Mandíbula por diagnóstico — exactitud balanceada y AUC de validación (promedio de las tres semillas):")
filas = []
DG = [("Caries", "Caries"), ("Deep Caries", "Caries profunda"), ("Periapical Lesion", "Lesión periapical"), ("Impacted", "Diente retenido")]
for a in ORDEN:
    fila = [NOMBRE[a]]
    for dg, _ in DG:
        u = DEN[(DEN.modelo == a) & (DEN.diagnostico == dg)]
        fila.append("%s / %s" % (c(u["exactitud_balanceada"].mean()), c(u["auc"].mean())))
    filas.append(fila)
prev = DEN.groupby("diagnostico")["prevalencia"].first()
filas.append(["Prevalencia"] + [c(prev[dg], 2) for dg, _ in DG])
tabla(["Modelo"] + [n for _, n in DG], filas, [1900, 1850, 1850, 1850, 1850], size=8.5, negritas=(len(filas) - 1,))'''),
# texto mandibula
('''B("Mandíbula y control. ", "En DENTEX la exactitud balanceada queda entre 0,62 y 0,66, por encima del azar pero baja, coherente con "
  "su carácter exploratorio. En el grado KL todos los modelos superan con claridad el azar (0,20), entre 0,65 y 0,69.")''',
 '''B("Mandíbula y control. ", "En DENTEX la exactitud balanceada promedio queda entre 0,62 y 0,66, por encima del azar pero baja, "
  "coherente con su carácter exploratorio. Por diagnóstico, el diente retenido se reconoce bien (exactitud balanceada de 0,78 a "
  "0,90, AUC de 0,86 a 0,96), mientras que la caries queda prácticamente en el azar (0,49 a 0,56): está en el 87 % de las "
  "panorámicas, por lo que casi no hay casos sin caries para aprender. En el grado KL todos los modelos superan con claridad el "
  "azar (0,20), entre 0,65 y 0,69.")
B("Exactitud frente a exactitud balanceada. ", "En las tareas desbalanceadas la exactitud simple es más alta que la balanceada: en "
  "FracAtlas llega a 0,93 frente a 0,87, y en DENTEX a 0,76 frente a 0,66, porque el modelo acierta sobre todo en la clase "
  "mayoritaria. En rodilla, con clases más parejas, ambas coinciden (0,83 a 0,87). Por eso la comparación se basa en la "
  "exactitud balanceada y en las métricas por clase.")'''),
# figuras y tablas nuevas
('''figura("a13_validacion.png", "Exactitud balanceada de validación por tarea y modelo (puntos: semillas; línea: media). "
       "Fuente: entrenamientoModelos.", 6.5)''',
 '''figura("a13_validacion.png", "Exactitud balanceada de validación por tarea y modelo (puntos: semillas; línea: media). "
       "Fuente: entrenamientoModelos.", 6.5)
figura("a13_confusion.png", "Matrices de confusión en validación de las tareas binarias (casos por semilla, promedio de las tres; "
       "entre paréntesis, porcentaje de cada clase real). Fuente: entrenamientoModelos.", 6.5)
B("Matrices de confusión. ", "En rodilla, los errores se reparten entre ambas clases: entre 9 % y 14 % de los casos con baja masa "
  "ósea se clasifican como normales y entre 17 % y 20 % de los normales como baja masa ósea. En FracAtlas casi no hay falsos "
  "positivos (1 % a 8 % de los casos sin fractura), y el error está en las fracturas no detectadas (25 % a 44 %). En PelviXNet, "
  "ResNet50 y VGG19-BN detectan casi todas las fracturas pero clasifican como fractura muchos casos normales (67 % y 42 %).")
figura("a13_curvas.png", "Curvas de entrenamiento: pérdida de entrenamiento (arriba) y exactitud balanceada de validación "
       "(abajo) por época, promedio de las semillas. Fuente: entrenamientoModelos.", 6.6)
B("Curvas de entrenamiento. ", "La pérdida de entrenamiento baja de forma sostenida en todos los modelos y llega casi a cero en "
  "rodilla, FracAtlas y el grado KL, mientras que la exactitud de validación se estabiliza antes: los modelos alcanzan su nivel "
  "en las primeras 10 épocas y después siguen ajustando el entrenamiento sin mejorar la validación. Swin-T, con la tasa más "
  "baja (3e-5, elegida en rodilla), no termina de bajar la pérdida en PelviXNet y DENTEX: en esas tareas chicas 15 épocas le "
  "quedan cortas.")
Pn("Costo de entrenamiento — minutos por corrida en la RX 9070 XT (promedio de las semillas):")
tm = TIE.groupby(["modelo", "tarea"])["minutos"].mean().unstack()
filas = []
for a in ORDEN:
    tot = TIE[TIE.modelo == a]["minutos"].sum()
    filas.append([NOMBRE[a], "%d" % PROTO[a]["epocas"]] + [c(tm.loc[a, t], 1) for t in
                 ("osteoporosis_bin", "fracatlas", "pelvixnet_bin", "dental", "kl")] + [c(tot, 0)])
filas.append(["Total", ""] + [c(TIE[TIE.tarea == t]["minutos"].sum(), 0) for t in
             ("osteoporosis_bin", "fracatlas", "pelvixnet_bin", "dental", "kl")] + [c(TIE["minutos"].sum(), 0)])
tabla(["Modelo", "Épocas", "Rodilla", "FracAtlas", "PelviXNet", "DENTEX", "Grado KL", "Total (todas las corridas)"], filas,
      [1700, 800, 1000, 1000, 1000, 1000, 1100, 1700], size=8.5, negritas=(len(filas) - 1,))
B("Costo. ", "VGG19-BN y EfficientNet-B3 son los más costosos (unos 6,6 minutos por modelo de rodilla y más de 35 en el grado KL); "
  "ResNet34-OAI, el más liviano (1,2 y 8,1 minutos). El grado KL concentra cerca de la mitad del tiempo total. En la RTX 3050 de la "
  "PC principal el mismo entrenamiento habría tomado unas tres veces más.")'''),
# observacion de ajustes antes de la A14
('B("Hardware. ",',
 'B("Posibles ajustes antes de la Actividad 14. ", "Dos puntos que podrían ajustarse con la validación antes de evaluar en la "\n'
 '  "prueba: el umbral de decisión (hoy 0,5 en todas las tareas) y más épocas para Swin-T en las tareas chicas de cadera y "\n'
 '  "mandíbula. Se dejan para decidir con el asesor; una vez evaluada la prueba no deben ajustarse.")\nB("Hardware. ",'),
]
for a, b in R:
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, b)
open(p, "w", encoding="utf-8").write(s)
print("ok")
