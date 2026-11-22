import re
p = "a10_bitacora.py"
L = open(p, encoding="utf-8").read().splitlines(keepends=True)
i = [k for k, l in enumerate(L) if "return re.sub(" in l and "ACENTOS" in l]
assert len(i) == 1
L[i[0]] = '    return re.sub(r"\b(%s)\b" % "|".join(ACENTOS), lambda m: ACENTOS[m.group(1)], s)\n'
open(p, "w", encoding="utf-8").writelines(L)
print(repr(L[i[0]]))
