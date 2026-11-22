p = "build_a11.py"
s = open(p, encoding="utf-8").read()
R = [
("        historias[nombre], probas.update(p)\n", "        historias[nombre] = h\n        probas.update(p)\n"),
('MEDIA = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)\nDESV = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)',
 'MEDIA = torch.tensor([0.485, 0.456, 0.406], device=DEVICE).view(1, 3, 1, 1)\nDESV = torch.tensor([0.229, 0.224, 0.225], device=DEVICE).view(1, 3, 1, 1)'),
('''    x = np.stack([aumentar(BASE[i], pol, rng) if pol else BASE[i] for i in idx]).astype(np.float32) / 255.0
    x = torch.from_numpy(x)[:, None].expand(-1, 3, -1, -1)
    return ((x - MEDIA) / DESV).to(DEVICE, non_blocking=True)''',
 '''    x = torch.from_numpy(np.stack([aumentar(BASE[i], pol, rng) if pol else BASE[i] for i in idx])).to(DEVICE)
    return (x[:, None].float() / 255.0 - MEDIA) / DESV          # gris -> 3 canales normalizados (ImageNet)'''),
('PRUEBA_RAPIDA = False       # True: 1 epoca con pocas imagenes, para medir tiempo y memoria',
 'PRUEBA_RAPIDA = os.environ.get("A11_PRUEBA") == "1"   # True: 1 epoca con pocas imagenes (tiempo y memoria)'),
]
for a, b in R:
    assert s.count(a) == 1, a[:50]
    s = s.replace(a, b)
open(p, "w", encoding="utf-8").write(s)
