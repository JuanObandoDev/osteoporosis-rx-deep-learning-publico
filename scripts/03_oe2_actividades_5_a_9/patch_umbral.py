"""Opcion A: umbral de copia = p99 del nulo (0,977), sin franja de 'solo particion'. Edita el notebook en sitio."""
import json, sys

RAIZ_R = [
    ('UMBRAL_SEGURO_MIN = 0.985             # copia segura: nunca por debajo de esto (y siempre sobre el nulo)\n'
     'UMBRAL_PARTICION_MIN = 0.975          # solo comparten particion: nunca por debajo de esto (y >= p99 del nulo)\n',
     'CUANTIL_NULO = 0.99                   # copia = por encima de este cuantil del modelo nulo\n'
     'UMBRAL_SEGURO_MIN = 0.975             # y nunca por debajo de esto\n'),
    ('4. **Umbrales**: *copia segura* (mismo grupo global) por encima del maximo del nulo y nunca bajo\n'
     '   0,985; *misma particion* por encima del cuantil 99 del nulo y nunca bajo 0,975.\n',
     '4. **Umbral**: es copia (mismo grupo global) lo que supera el cuantil 99 del nulo, y nunca bajo\n'
     '   0,975. En la primera corrida se usaba como copia solo lo que superaba el maximo del nulo (0,985)\n'
     '   y la franja 0,977-0,985 solo compartia particion; la revision visual mostro que esa franja\n'
     '   tambien son copias, asi que se unio a ellas (riesgo de unir radiografias distintas ~1 %).\n'),
    ('    UMBRAL_SEGURO = max(UMBRAL_SEGURO_MIN, float(np.ceil(NULO.max() * 1000) / 1000))\n'
     '    UMBRAL_PARTICION = max(UMBRAL_PARTICION_MIN, float(np.quantile(NULO, 0.99)))\n'
     '    UMBRAL_PARTICION = min(UMBRAL_PARTICION, UMBRAL_SEGURO)\n',
     '    UMBRAL_SEGURO = max(UMBRAL_SEGURO_MIN, float(np.floor(np.quantile(NULO, CUANTIL_NULO) * 1000) / 1000))\n'
     '    UMBRAL_PARTICION = UMBRAL_SEGURO      # sin franja intermedia: lo que la formaba eran copias\n'),
    ('    print("Umbral copia segura: %.3f | umbral misma particion: %.3f" % (UMBRAL_SEGURO, UMBRAL_PARTICION))\n',
     '    print("Umbral de copia (p%d del nulo): %.3f" % (round(100 * CUANTIL_NULO), UMBRAL_SEGURO))\n'),
    ('    mostrar_pares(E[(E["r_fino"] >= UMBRAL_PARTICION) & ~seg], "Solo misma particion (probables)")\n',
     '    mostrar_pares(E[seg & (E["r_fino"] < 0.985)], "Copias en la franja que antes solo compartia particion")\n'),
]

p = sys.argv[1]
txt = open(p, encoding="utf-8").read()
nb = json.loads(txt)
hechos = [0] * len(RAIZ_R)
for c in nb["cells"]:
    s = "".join(c["source"])
    for k, (a, b) in enumerate(RAIZ_R):
        if a in s:
            s = s.replace(a, b)
            hechos[k] += 1
    c["source"] = s.splitlines(keepends=True)
assert all(h == 1 for h in hechos), hechos
with open(p, "w", encoding="utf-8", newline="\n") as f:
    json.dump(nb, f, indent=2, ensure_ascii=False)
    f.write("\n")
print("ok", hechos)
