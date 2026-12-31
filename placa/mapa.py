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
    "R1": ("100 Ω", {"1": "M18", "2": "I18"}), "C1": ("10 nF", {"1": "H18", "2": "F18"}),
    "L1": ("0,22 µH", {"1": "F22", "2": "I22"}), "C3": ("10 nF", {"1": "I21", "2": "K21"}),
    "C2": ("150 pF", {"1": "F16", "2": "H16"}), "R2": ("100 kΩ", {"1": "D18", "2": "D14"}),
    "Q1": ("BC546", {"E": "G15", "B": "G14", "C": "G13"}), "R3": ("2,2 kΩ", {"1": "E13", "2": "A13"}),
    "C4": ("330 pF", {"1": "G12", "2": "I12"}), "C5": ("10 nF", {"1": "G11", "2": "G9"}),
    "Q2": ("BC546", {"E": "G8", "B": "G7", "C": "G6"}), "R4": ("220 kΩ", {"1": "E9", "2": "E5"}),
    "R5": ("2,2 kΩ", {"1": "G4", "2": "K4"}), "C6": ("330 pF", {"1": "H6", "2": "J6"}),
    "C7": ("100 nF", {"1": "N19", "2": "N21"}), "R6": ("100 Ω", {"1": "K3", "2": "G3"}),
    "C8": ("100 nF", {"1": "B12", "2": "B10"}), "C9": ("100 µF", {"+": "D12", "-": "D10"}),
}
# barra de 20 pinos na linha R, na ordem de uma fileira da Blue Pill: VB no R1, ultimo G no R20
BARRA = ["VB", "C13", "C14", "C15", "PA0", "A1", "A2", "A3", "A4", "A5", "PA6", "A7", "B0", "B1", "B10", "B11", "R",
         "3.3", "G", "G"]
FIOS = {"L2": "E20", "PA0": "R5", "PA6": "R11", "3V3": "R18", "GND_1": "R19", "GND_2": "R20"}
# rede: (cor, trilhas no lado da solda)
T = {
    "PA6": ("#e67e22", ["M18 M17 Q17 Q11 R11"]), "N1": ("#8e44ad", ["I18 H18"]),
    "COMUM": ("#d62728", ["F22 F14 G14", "E20 F20"]), "L1B": ("#17a2b8", ["I21 I24 D24 D18"]),
    "COL1": ("#2ca02c", ["D14 D13 G13 G11", "E13 D13"]), "BASE2": ("#b8860b", ["G9 E9", "F9 F7 G7"]),
    "PA0": ("#1f77b4", ["G6 G4", "G5 E5", "G6 H6 H1 Q1 Q5 R5"]), "3V3F": ("#ff69b4", ["A13 A3 G3", "A12 D12"]),
    "3V3": ("#7f7f00", ["R18 Q18 Q19 K19 K3"]),
    "GND": ("#222222", ["R19 R20 J20 J2 L2", "J20 J21 K21", "N21 N20", "H16 J16", "G15 J15", "I12 J12",
                         "B10 J10", "G8 J8"]),
}
# ligacoes do esquema (esquemas/esquema.png), escritas a parte
ESQ = {
    "PA6": "R1.1 PA6", "N1": "R1.2 C1.1", "COMUM": "C1.2 L1.1 C2.1 Q1.B L2", "L1B": "L1.2 C3.1 R2.1",
    "COL1": "R2.2 Q1.C R3.1 C4.1 C5.1", "BASE2": "C5.2 Q2.B R4.1", "PA0": "Q2.C R4.2 R5.1 C6.1 PA0",
    "3V3F": "R3.2 R6.2 C8.1 C9.+", "3V3": "R6.1 R5.2 C7.1 3V3",
    "GND": "C2.2 C3.2 Q1.E C4.2 Q2.E C6.2 C7.2 C8.2 C9.- GND_1 GND_2",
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
PINO = {(1 + i, 18): n for i, n in enumerate(BARRA)}       # furo -> nome do pino
assert len(PINO) == 20
for k, f in FIOS.items():                                   # cada sinal no pino certo da Blue Pill
    assert k == "L2" or PINO[h(f)] == {"3V3": "3.3", "GND_1": "G", "GND_2": "G"}.get(k, k), k
assert {f for f in PINO if f in dono} == {h(f) for k, f in FIOS.items() if k != "L2"}, "pino sem uso ligado"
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
        return 20.2, 23.8, 6.3, 8.7
    if p == "C9":
        return 9.75, 12.25, 2.75, 5.25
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
    ax.set_ylim(19.5, -.8)
    ax.set_aspect("equal")
    ax.axis("off")
    for n, (c, cs) in T.items():
        for s in cs:
            ax.plot(*zip(*[h(x) for x in s.split()]), color=c, zorder=2, solid_capstyle="round",
                    lw=(9 if n == "GND" else 6) if esp else 2, alpha=1 if esp else .3)
    for p in term.values():
        ax.add_patch(Circle(p, .2, fc=T[dono[p]][0], ec="white", lw=.8, zorder=6))
    if esp:
        rot = {"GND": (13.2, 9.6), "COMUM": (20, 6.75), "L1B": (21.5, 3.3), "PA6": (14, 16.5), "N1": (19, 8.5),
               "COL1": (11.7, 6.3), "BASE2": (8, 5.4), "PA0": (2, 14), "3V3F": (7, .55),
               "3V3": (10, 11.5)}
        for n, (x, y) in rot.items():
            ax.text(x, y, n, ha="center", va="center", fontsize=9, weight="bold",
                    bbox=dict(fc="white", ec="none", pad=1), zorder=9)
    else:
        ax.add_patch(Rectangle((2.6, 11.55), 13.8, 4.9, fc="none", ec="#888", ls="--"))
        ax.text(9.5, 14, "Reservado para o LED de sinal", ha="center", color="#666", fontsize=13)
        for p, (v, d) in P.items():
            x0, x1, y0, y1 = B[p]
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            ax.plot(*zip(*[h(z) for z in d.values()]), color="#777", lw=1.5, zorder=3)
            cor = {"R": "#f3dfb8", "C": "#cfe3f7", "L": "#f7d3b5", "Q": "#d8d8d8"}[p[0]]
            if p == "C9":
                ax.add_patch(Circle((cx, cy), 1.25, fc=cor, ec="#333", zorder=4))
                ax.text(11.8, 3.35, "+", fontsize=13, weight="bold", zorder=8)
            else:
                ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=cor, ec="#333", zorder=4))
            if p[0] == "Q":
                ax.plot([x0, x1], [y1, y1], color="#000", lw=4, zorder=5)  # face plana
                for t, z in d.items():
                    ax.text(h(z)[0], cy - .45, t, ha="center", va="center", fontsize=8, zorder=7)
                ax.text(cx, cy + 1.1, p, ha="center", va="center", fontsize=10, weight="bold", zorder=7)
                continue
            vert = y1 - y0 > x1 - x0
            r = p[0] == "R"
            ax.text(cx, cy, p + " " + v if r else p + "\n" + v, ha="center", va="center", zorder=7,
                    fontsize=8.5 if r or p in ("L1", "C9") else 6.5, rotation=90 if vert and p != "L1" else 0,
                    linespacing=.9)
        ax.text(20, 4.45, "L2", ha="center", va="center", fontsize=10, weight="bold", color="#b00000", zorder=9)
    ax.add_patch(Rectangle((.55, 17.55), 19.9, .9, fc="none", ec="#222", lw=1.6, zorder=5))   # barra de 20 pinos
    for f, n in PINO.items():
        ax.text(f[0], 18.98, n, ha="center", va="center", fontsize=10 if f in dono else 8, zorder=9,
                weight="bold" if f in dono else "normal", color="#b00000" if f in dono else "#777")
    ax.text(20.6, 18.98, "Blue Pill", ha="right" if esp else "left", va="center", fontsize=9, color="#444")
    ax.set_title("Lado da solda (já espelhado: como você vê com a placa virada)" if esp
                 else "Lado das peças (faixa preta no transistor = face plana)", fontsize=15)
    fig.savefig(arq, dpi=110, bbox_inches="tight")
    plt.close(fig)


AQUI = os.path.dirname(os.path.abspath(__file__))
desenha(os.path.join(AQUI, "lado_pecas.png"), False)
desenha(os.path.join(AQUI, "lado_solda.png"), True)
