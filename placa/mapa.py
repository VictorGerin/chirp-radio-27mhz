"""Mapa furo a furo da placa de ilhas (24 x 18). Confere contra o esquema e desenha os dois lados."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from itertools import combinations


def h(s):  # "F7" -> (coluna 7, linha 6)
    return int(s[1:]), ord(s[0]) - 64


def nome(p):
    return chr(64 + p[1]) + str(p[0])


P = {
    "R1": ("100 Ω", {"1": "M7", "2": "I7"}), "C1": ("10 nF", {"1": "H7", "2": "F7"}),
    "L1": ("0,22 µH", {"1": "F3", "2": "I3"}), "C3": ("10 nF", {"1": "I4", "2": "K4"}),
    "C2": ("150 pF", {"1": "F9", "2": "H9"}), "R2": ("100 kΩ", {"1": "D7", "2": "D11"}),
    "Q1": ("BC546", {"E": "G10", "B": "G11", "C": "G12"}), "R3": ("2,2 kΩ", {"1": "E12", "2": "A12"}),
    "C4": ("330 pF", {"1": "G13", "2": "I13"}), "C5": ("10 nF", {"1": "G14", "2": "G16"}),
    "Q2": ("BC546", {"E": "G17", "B": "G18", "C": "G19"}), "R4": ("220 kΩ", {"1": "E16", "2": "E20"}),
    "R5": ("2,2 kΩ", {"1": "E21", "2": "A21"}), "C6": ("330 pF", {"1": "G21", "2": "I21"}),
    "C7": ("100 nF", {"1": "B22", "2": "B24"}), "R6": ("100 Ω", {"1": "A18", "2": "A14"}),
    "C8": ("100 nF", {"1": "B13", "2": "B15"}), "C9": ("100 µF", {"+": "D13", "-": "D15"}),
}
FIOS = {"PA6": "N7", "GND_PA6": "N8", "L2": "E5",
        "3V3": "A23", "GND_3V3": "A24", "PA0": "G23", "GND_PA0": "H23"}
ROTULO = {"PA6": (6.8, 15, "right"), "GND_PA6": (8.2, 15, "left"), "L2": (5, 4.45, "center"),
          "3V3": (22.8, .5, "right"), "GND_3V3": (24.1, .5, "center"),
          "PA0": (23.3, 6.5, "left"), "GND_PA0": (23.3, 8.5, "left")}
# rede: (cor, trilhas no lado da solda)
T = {
    "PA6": ("#e67e22", ["N7 M7"]), "N1": ("#8e44ad", ["I7 H7"]),
    "COMUM": ("#d62728", ["F3 F11 G11", "E5 F5"]), "L1B": ("#17a2b8", ["I4 I1 D1 D7"]),
    "COL1": ("#2ca02c", ["D11 D12 G12 G14", "E12 D12"]), "BASE2": ("#b8860b", ["G16 E16", "F16 F18 G18"]),
    "PA0": ("#1f77b4", ["G19 G23", "G20 E20 E21"]), "3V3F": ("#ff69b4", ["A12 A14", "A13 D13"]),
    "3V3": ("#7f7f00", ["A18 A23", "A22 B22"]),
    "GND": ("#222222", ["K4 K24", "N8 K8", "H9 K9", "G10 K10", "I13 K13", "B15 K15",
                         "G17 K17", "I21 K21", "H23 K23", "A24 K24"]),
}
# ligacoes do esquema (esquemas/esquema.png), escritas a parte
ESQ = {
    "PA6": "R1.1 PA6", "N1": "R1.2 C1.1", "COMUM": "C1.2 L1.1 C2.1 Q1.B L2", "L1B": "L1.2 C3.1 R2.1",
    "COL1": "R2.2 Q1.C R3.1 C4.1 C5.1", "BASE2": "C5.2 Q2.B R4.1", "PA0": "Q2.C R4.2 R5.1 C6.1 PA0",
    "3V3F": "R3.2 R6.2 C8.1 C9.+", "3V3": "R6.1 R5.2 C7.1 3V3",
    "GND": "C2.2 C3.2 Q1.E C4.2 Q2.E C6.2 C7.2 C8.2 C9.- GND_PA6 GND_3V3 GND_PA0",
}


def furos(c):
    pts = [h(x) for x in c.split()]
    o = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        assert a[0] == b[0] or a[1] == b[1], c
        dx = (b[0] > a[0]) - (b[0] < a[0])
        dy = (b[1] > a[1]) - (b[1] < a[1])
        while a != b:
            a = (a[0] + dx, a[1] + dy)
            o.append(a)
    return o


dono = {}
for n, (_, cs) in T.items():
    for c in cs:
        for f in furos(c):
            assert dono.setdefault(f, n) == n, ("curto", nome(f), n, dono[f])
    g = [set(furos(c)) for c in cs]
    junto = g.pop(0)
    while g:
        k = next((x for x in g if x & junto), None)
        assert k, ("rede partida", n)
        junto |= k
        g.remove(k)
term = {f"{p}.{t}": h(f) for p, (v, d) in P.items() for t, f in d.items()}
term.update({k: h(f) for k, f in FIOS.items()})
assert len(set(term.values())) == len(term), "dois terminais no mesmo furo"
assert all(1 <= x <= 24 and 1 <= y <= 18 for x, y in list(term.values()) + list(dono))
real = {n: set() for n in T}
for k, f in term.items():
    assert f in dono, ("solto", k)
    real[dono[f]].add(k)
for n in T:
    assert real[n] == set(ESQ[n].split()), (n, real[n] ^ set(ESQ[n].split()))


def corpo(p):
    q = [h(f) for f in P[p][1].values()]
    x0, x1 = min(a for a, _ in q), max(a for a, _ in q)
    y0, y1 = min(b for _, b in q), max(b for _, b in q)
    if p == "L1":
        return 1.2, 4.8, 6.3, 8.7
    if p == "C9":
        return 12.75, 15.25, 2.75, 5.25
    if p[0] == "Q":
        return x0 - .1, x1 + .1, y0 - .75, y1 + .75
    m = .75 if p[0] == "R" else .1
    if y0 == y1:
        return x0 + m, x1 - m, y0 - .48, y0 + .48
    return x0 - .48, x0 + .48, y0 + m, y1 - m


B = {p: corpo(p) for p in P}
for a, b in combinations(P, 2):
    A, C = B[a], B[b]
    assert not (A[0] < C[1] and C[0] < A[1] and A[2] < C[3] and C[2] < A[3]), ("corpos se tocam", a, b)
print("OK:", len(P), "pecas,", len(term), "terminais,", len(T), "redes iguais ao esquema")


def desenha(arq, esp):
    fig, ax = plt.subplots(figsize=(15, 11.3), facecolor="white")
    ax.add_patch(Rectangle((.3, .3), 24.4, 18.4, fc="#fbf7ec", ec="#888"))
    for x in range(1, 25):
        ax.text(x, -.1, x, ha="center", va="center", fontsize=9)
        for y in range(1, 19):
            ax.add_patch(Circle((x, y), .13, fc="white", ec="#c9a96a", lw=.8))
    for y in range(1, 19):
        for x in (-.1, 25.1):
            ax.text(x, y, chr(64 + y), ha="center", va="center", fontsize=9)
    ax.set_xlim((26.2, -1.2) if esp else (-1.2, 26.2))
    ax.set_ylim(19.2, -.8)
    ax.set_aspect("equal")
    ax.axis("off")
    for n, (c, cs) in T.items():
        for s in cs:
            ax.plot(*zip(*[h(x) for x in s.split()]), color=c, zorder=2, solid_capstyle="round",
                    lw=(9 if n == "GND" else 6) if esp else 2, alpha=1 if esp else .3)
    for p in term.values():
        ax.add_patch(Circle(p, .2, fc=T[dono[p]][0], ec="white", lw=.8, zorder=6))
    if esp:
        rot = {"GND": (19.3, 11.8), "COMUM": (5, 6.75), "L1B": (3.5, 3.3), "PA6": (6, 13.5), "N1": (6, 8.5),
               "COL1": (13.3, 6.3), "BASE2": (17, 5.4), "PA0": (22, 6.3), "3V3F": (14.1, 2.6),
               "3V3": (20, .55)}
        for n, (x, y) in rot.items():
            ax.text(x, y, n, ha="center", va="center", fontsize=9, weight="bold",
                    bbox=dict(fc="white", ec="none", pad=1), zorder=9)
    else:
        ax.add_patch(Rectangle((9.6, 11.6), 14.8, 6.8, fc="none", ec="#888", ls="--"))
        ax.text(17, 15, "Reservado para o LED de sinal", ha="center", color="#666", fontsize=13)
        for p, (v, d) in P.items():
            x0, x1, y0, y1 = B[p]
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            ax.plot(*zip(*[h(z) for z in d.values()]), color="#777", lw=1.5, zorder=3)
            cor = {"R": "#f3dfb8", "C": "#cfe3f7", "L": "#f7d3b5", "Q": "#d8d8d8"}[p[0]]
            if p == "C9":
                ax.add_patch(Circle((cx, cy), 1.25, fc=cor, ec="#333", zorder=4))
                ax.text(12.95, 3.35, "+", fontsize=13, weight="bold", zorder=8)
            else:
                ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=cor, ec="#333", zorder=4))
            if p[0] == "Q":
                ax.plot([x0, x1], [y0, y0], color="#000", lw=4, zorder=5)  # face plana
                for t, z in d.items():
                    ax.text(h(z)[0], cy + .45, t, ha="center", va="center", fontsize=8, zorder=7)
                ax.text(cx, cy + 1.1, p, ha="center", va="center", fontsize=10, weight="bold", zorder=7)
                continue
            vert = y1 - y0 > x1 - x0
            r = p[0] == "R"
            ax.text(cx, cy, p + " " + v if r else p + "\n" + v, ha="center", va="center", zorder=7,
                    fontsize=8.5 if r or p in ("L1", "C9") else 6.5, rotation=90 if vert and p != "L1" else 0,
                    linespacing=.9)
        for k, (x, y, a) in ROTULO.items():
            ax.text(x, y, k.split("_")[0], ha=a, va="center", fontsize=10, weight="bold", color="#b00000", zorder=9)
    ax.set_title("Lado da solda (já espelhado: como você vê com a placa virada)" if esp
                 else "Lado das peças (faixa preta no transistor = face plana)", fontsize=15)
    fig.savefig(arq, dpi=110, bbox_inches="tight")
    plt.close(fig)


AQUI = os.path.dirname(os.path.abspath(__file__))
desenha(os.path.join(AQUI, "lado_pecas.png"), False)
desenha(os.path.join(AQUI, "lado_solda.png"), True)
