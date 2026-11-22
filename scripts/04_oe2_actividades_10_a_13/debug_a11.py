import json, re, sys
sys.stdout.reconfigure(encoding="utf-8")
nb = json.load(open("estrategiaModelos.ipynb", encoding="utf-8"))
g = {"__name__": "__main__"}
for c in nb["cells"]:
    if c["cell_type"] != "code":
        continue
    s = "".join(c["source"])
    if s.startswith("# ---------- Corridas"):
        break
    exec(compile(s, "celda", "exec"), g)
    if "CONFIGURACION" in s:
        g["SALIDA"] = g["SALIDA"] + "_debug"
torch, np = g["torch"], g["np"]
Multitarea, DATOS, lote, perdida, plan_epoca = g["Multitarea"], g["DATOS"], g["lote"], g["perdida"], g["plan_epoca"]
torch.manual_seed(42); rng = np.random.default_rng(42)
m = Multitarea("efficientnet_b3", ["dental"]).to(g["DEVICE"])
opt = torch.optim.AdamW([{"params": m.backbone.parameters(), "lr": 1e-4}, {"params": m.cabezas.parameters(), "lr": 1e-3}], weight_decay=1e-4)
sc = torch.amp.GradScaler("cuda")
m.train()
for k, (t, pos) in enumerate(plan_epoca(["dental"], rng)):
    dt = DATOS[(t, "tr")]
    x = lote(t, dt["idx"][pos], True, rng); y = torch.from_numpy(dt["y"][pos]).to(g["DEVICE"])
    with torch.autocast("cuda", dtype=torch.float16):
        z = m(x, t); l = perdida(t, z, y)
    opt.zero_grad(); sc.scale(l).backward(); sc.step(opt); sc.update()
    bad_p = [n for n, p in m.named_parameters() if not torch.isfinite(p).all()]
    bad_b = [n for n, b in m.named_buffers() if b.is_floating_point() and not torch.isfinite(b).all()]
    if k % 10 == 0 or bad_p or bad_b or not torch.isfinite(l):
        print(k, "loss %.4f" % l.item(), "x finito", bool(torch.isfinite(x).all()), "|z|max %.1f" % z.float().abs().max().item(), "scale", sc.get_scale(), "params NaN", bad_p[:3], "buffers NaN", bad_b[:3], flush=True)
    if bad_p or bad_b:
        break
p16 = g["predecir"](m, "dental")
print("pred fp16 NaN:", int(np.isnan(p16).sum()), "de", p16.size)
m.eval()
dv = DATOS[("dental", "va")]
with torch.no_grad():
    xs = lote("dental", dv["idx"][:32], False, None)
    f32 = m.backbone(xs)
    with torch.autocast("cuda", dtype=torch.float16):
        f16 = m.backbone(xs)
    print("feat fp32 finito", bool(torch.isfinite(f32).all()), "max %.1f" % f32.abs().max().item(),
          "| feat fp16 finito", bool(torch.isfinite(f16).all()))
    bn = [(n, b.max().item()) for n, b in m.named_buffers() if "running_var" in n]
    print("running_var max:", sorted(bn, key=lambda t: -t[1])[:3])
