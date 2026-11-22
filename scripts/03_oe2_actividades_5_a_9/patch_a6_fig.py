import sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
def rep(a, b):
    global s
    assert s.count(a) == 1, a[:70]
    s = s.replace(a, b)
rep('''        ax.text(1.002, i, "baja la senal", fontsize=7, va="center", color="gray")''',
    '''        ax.text(1.01, i, "baja la senal", fontsize=7, va="center", color="gray", transform=ax.get_yaxis_transform())''')
rep('''ax.legend(fontsize=8, frameon=False, loc="lower left")''',
    '''ax.legend(fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12 - 0.3 / len(TODOS)), ncol=2)''')
open(p, "w", encoding="utf-8").write(s); print("ok")
