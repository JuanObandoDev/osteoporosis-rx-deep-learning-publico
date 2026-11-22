p = "build_a11.py"
s = open(p, encoding="utf-8").read()
R = [
# prediccion: repetir en fp32 si sale no finita
('''    out = []
    for k in range(0, len(dv["idx"]), 32):
        with torch.autocast("cuda", dtype=torch.float16, enabled=DEVICE.type == "cuda"):
            z = modelo(lote(t, dv["idx"][k:k + 32], False, None), t).float()
        out.append''',
'''    out = []
    for k in range(0, len(dv["idx"]), 32):
        x = lote(t, dv["idx"][k:k + 32], False, None)
        with torch.autocast("cuda", dtype=torch.float16, enabled=DEVICE.type == "cuda"):
            z = modelo(x, t).float()
        if not torch.isfinite(z).all():          # desborde de fp16: se repite en fp32
            z = modelo(x, t).float()
        assert torch.isfinite(z).all(), "predicciones no finitas en %s" % t
        out.append'''),
# entrenamiento: proteger las estadisticas de BatchNorm y omitir pasos no finitos
('''    historia, t0 = [], time.time()
    for ep in range(1, epocas + 1):
        modelo.train()
        perdidas = {t: [] for t in tareas}''',
'''    historia, t0 = [], time.time()
    buffers = [b for b in modelo.buffers() if b.is_floating_point()]
    for ep in range(1, epocas + 1):
        modelo.train()
        perdidas, omitidos = {t: [] for t in tareas}, 0'''),
('''            y = torch.from_numpy(dt["y"][pos]).to(DEVICE)
            with torch.autocast("cuda", dtype=torch.float16, enabled=DEVICE.type == "cuda"):
                l = perdida(t, modelo(x, t), y)
            opt.zero_grad(set_to_none=True)
            scaler.scale(l).backward()
            scaler.step(opt)
            scaler.update()
            sched.step()
            perdidas[t].append(l.item())''',
'''            y = torch.from_numpy(dt["y"][pos]).to(DEVICE)
            copia = [b.clone() for b in buffers]
            with torch.autocast("cuda", dtype=torch.float16, enabled=DEVICE.type == "cuda"):
                l = perdida(t, modelo(x, t), y)
            if not torch.isfinite(l) or not all(torch.isfinite(b).all() for b in buffers):
                # desborde de fp16 en este lote: se restauran las estadisticas de BatchNorm y se omite el paso
                for b, c in zip(buffers, copia):
                    b.copy_(c)
                omitidos += 1
                sched.step()
                continue
            opt.zero_grad(set_to_none=True)
            scaler.scale(l).backward()
            scaler.step(opt)
            scaler.update()
            sched.step()
            perdidas[t].append(l.item())'''),
('''        fila = {"epoca": ep, "min": (time.time() - t0) / 60}''',
 '''        fila = {"epoca": ep, "min": (time.time() - t0) / 60, "pasos_omitidos": omitidos}'''),
('''        log("%s | ep %d/%d | %.1f min | %s" % (etiqueta, ep, epocas, fila["min"],
            " ".join("%s %.3f" % (t, fila["val_" + t]) for t in tareas)))''',
 '''        log("%s | ep %d/%d | %.1f min | %s%s" % (etiqueta, ep, epocas, fila["min"],
            " ".join("%s %.3f" % (t, fila["val_" + t]) for t in tareas), " | omitidos %d" % omitidos if omitidos else ""))'''),
]
for a, b in R:
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, b)
open(p, "w", encoding="utf-8").write(s)
