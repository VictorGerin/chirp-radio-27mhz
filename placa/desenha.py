"""Confere mapa.py contra o esquema e desenha lado_pecas.png e lado_solda.png.

Uso: python desenha.py [PASTA_DE_SAIDA]
"""

import os
import sys
from itertools import combinations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

import mapa
from mapa import BARRA, COLUNAS, FIOS, LINHAS, PECAS, REDES, furo

# ligacoes do esquema (esquemas/esquema.png), escritas a parte de proposito: sao a prova do mapa
ESQUEMA = {
    "PA6": "R1.1 PA6",
    "N1": "R1.2 C1.1",
    "COMUM": "C1.2 L1.1 C2.1 Q1.B L2",
    "L1B": "L1.2 C3.1 R2.1",
    "COL1": "R2.2 Q1.C R3.1 C4.1 C5.1",
    "BASE2": "C5.2 Q2.B R4.1",
    "PA0": "Q2.C R4.2 R5.1 C6.1 PA0",
    "3V3F": "R3.2 R6.2 C8.1 C9.+",
    "3V3": "R6.1 R5.2 C7.1 3V3",
    "GND": "C2.2 C3.2 Q1.E C4.2 Q2.E C6.2 C7.2 C8.2 C9.- GND_1 GND_2",
}
PINO_DO_FIO = {"PA0": "PA0", "PA6": "PA6", "3V3": "3.3", "GND_1": "G", "GND_2": "G"}

DONO, TERMINAIS, PINOS = mapa.dono(), mapa.terminais(), mapa.pinos()


def corpo(peca):
    """Retangulo ocupado pela peca, em furos: x0, x1, y0, y1"""
    if peca == "L1":
        return 20.2, 23.8, 6.3, 8.7
    if peca == "C9":
        return 9.75, 12.25, 2.75, 5.25
    xs, ys = zip(*[furo(f) for f in PECAS[peca][1].values()])
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    if peca[0] == "Q":
        return x0 - 0.1, x1 + 0.1, y0 - 0.75, y1 + 0.75
    perna = 0.75 if peca[0] == "R" else 0.1  # quanto sobra de fio em cada ponta
    if y0 == y1:
        return x0 + perna, x1 - perna, y0 - 0.48, y0 + 0.48
    return x0 - 0.48, x0 + 0.48, y0 + perna, y1 - perna


CORPOS = {peca: corpo(peca) for peca in PECAS}


# ---------- conferencia ----------


def confere_redes_inteiras():
    for rede, (_, trilhas) in REDES.items():
        soltas = [set(mapa.pontos(t)) for t in trilhas]
        junto = soltas.pop(0)
        while soltas:
            emenda = next((s for s in soltas if s & junto), None)
            assert emenda, f"rede partida: {rede}"
            junto |= emenda
            soltas.remove(emenda)


def confere_esquema():
    ligados = {rede: set() for rede in REDES}
    for terminal, p in TERMINAIS.items():
        assert p in DONO, f"terminal solto: {terminal}"
        ligados[DONO[p]].add(terminal)
    for rede in REDES:
        diferenca = ligados[rede] ^ set(ESQUEMA[rede].split())
        assert not diferenca, f"{rede} difere do esquema: {diferenca}"


def confere_barra():
    assert len(BARRA) == 20
    usados = {fio: furo(f) for fio, f in FIOS.items() if fio != "L2"}
    for fio, p in usados.items():
        assert PINOS[p] == PINO_DO_FIO[fio], f"{fio} no pino errado da Blue Pill"
    assert {p for p in PINOS if p in DONO} == set(usados.values()), "pino sem uso ligado"


def confere_espaco():
    assert len(set(TERMINAIS.values())) == len(TERMINAIS), "dois terminais no mesmo furo"
    assert all(
        1 <= x <= COLUNAS and 1 <= y <= LINHAS for x, y in [*TERMINAIS.values(), *DONO]
    ), "fora da placa"
    for a, b in combinations(PECAS, 2):
        ax0, ax1, ay0, ay1 = CORPOS[a]
        bx0, bx1, by0, by1 = CORPOS[b]
        assert not (ax0 < bx1 and bx0 < ax1 and ay0 < by1 and by0 < ay1), f"corpos se tocam: {a} e {b}"


def confere():
    confere_redes_inteiras()
    confere_esquema()
    confere_barra()
    confere_espaco()
    print("OK:", len(PECAS), "pecas,", len(TERMINAIS), "terminais,", len(REDES), "redes iguais ao esquema")


# ---------- desenho ----------

COR_PECA = {"R": "#f3dfb8", "C": "#cfe3f7", "L": "#f7d3b5", "Q": "#d8d8d8"}
VERMELHO = "#b00000"
# onde escrever o nome de cada rede no lado da solda
ROTULOS = {
    "GND": (13.2, 9.6), "COMUM": (20, 6.75), "L1B": (21.5, 3.3), "PA6": (14, 16.5), "N1": (19, 8.5),
    "COL1": (11.7, 6.3), "BASE2": (8, 5.4), "PA0": (2, 14), "3V3F": (7, 0.55), "3V3": (10, 11.5),
}  # fmt: skip


def escreve(ax, x, y, texto, **estilo):
    ax.text(x, y, texto, **{"ha": "center", "va": "center", **estilo})


def desenha_furos(ax):
    ax.add_patch(Rectangle((0.3, 0.3), 24.4, 18.4, fc="#fbf7ec", ec="#888"))
    for x in range(1, COLUNAS + 1):
        escreve(ax, x, -0.1, x, fontsize=9)
        for y in range(1, LINHAS + 1):
            ax.add_patch(Circle((x, y), 0.13, fc="white", ec="#c9a96a", lw=0.8))
    for y in range(1, LINHAS + 1):
        for x in (-0.1, 25.1):
            escreve(ax, x, y, chr(64 + y), fontsize=9)


def desenha_trilhas(ax, solda):
    for rede, (cor, trilhas) in REDES.items():
        largura = (9 if rede == "GND" else 6) if solda else 2
        for trilha in trilhas:
            xs, ys = zip(*[furo(f) for f in trilha.split()])
            ax.plot(
                xs, ys, color=cor, zorder=2, solid_capstyle="round", lw=largura, alpha=1 if solda else 0.3
            )
    for p in TERMINAIS.values():
        ax.add_patch(Circle(p, 0.2, fc=REDES[DONO[p]][0], ec="white", lw=0.8, zorder=6))


def desenha_nomes_das_redes(ax):
    for rede, (x, y) in ROTULOS.items():
        fundo = dict(fc="white", ec="none", pad=1)
        escreve(ax, x, y, rede, fontsize=9, weight="bold", bbox=fundo, zorder=9)


def desenha_transistor(ax, peca):
    x0, x1, y0, y1 = CORPOS[peca]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ax.plot([x0, x1], [y1, y1], color="#000", lw=4, zorder=5)  # face plana
    for terminal, f in PECAS[peca][1].items():
        escreve(ax, furo(f)[0], cy - 0.45, terminal, fontsize=8, zorder=7)
    escreve(ax, cx, cy + 1.1, peca, fontsize=10, weight="bold", zorder=7)


def desenha_peca(ax, peca):
    valor, pernas = PECAS[peca]
    x0, x1, y0, y1 = CORPOS[peca]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    cor = COR_PECA[peca[0]]
    ax.plot(*zip(*[furo(f) for f in pernas.values()]), color="#777", lw=1.5, zorder=3)
    if peca == "C9":
        ax.add_patch(Circle((cx, cy), 1.25, fc=cor, ec="#333", zorder=4))
        ax.text(11.8, 3.35, "+", fontsize=13, weight="bold", zorder=8)
    else:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=cor, ec="#333", zorder=4))
    if peca[0] == "Q":
        desenha_transistor(ax, peca)
        return
    resistor, em_pe = peca[0] == "R", y1 - y0 > x1 - x0
    escreve(
        ax,
        cx,
        cy,
        f"{peca} {valor}" if resistor else f"{peca}\n{valor}",
        zorder=7,
        linespacing=0.9,
        fontsize=8.5 if resistor or peca in ("L1", "C9") else 6.5,
        rotation=90 if em_pe and peca != "L1" else 0,
    )


def desenha_pecas(ax):
    ax.add_patch(Rectangle((2.6, 11.55), 13.8, 4.9, fc="none", ec="#888", ls="--"))
    ax.text(9.5, 14, "Reservado para o LED de sinal", ha="center", color="#666", fontsize=13)
    for peca in PECAS:
        desenha_peca(ax, peca)
    escreve(ax, 20, 4.45, "L2", fontsize=10, weight="bold", color=VERMELHO, zorder=9)


def desenha_barra(ax, solda):
    ax.add_patch(Rectangle((0.55, 17.55), 19.9, 0.9, fc="none", ec="#222", lw=1.6, zorder=5))
    for p, pino in PINOS.items():
        usado = p in DONO
        escreve(
            ax,
            p[0],
            18.98,
            pino,
            fontsize=10 if usado else 8,
            zorder=9,
            weight="bold" if usado else "normal",
            color=VERMELHO if usado else "#777",
        )
    ax.text(20.6, 18.98, "Blue Pill", ha="right" if solda else "left", va="center", fontsize=9, color="#444")


def desenha(arquivo, solda):
    fig, ax = plt.subplots(figsize=(15, 11.3), facecolor="white")
    ax.set_xlim((26.2, -1.2) if solda else (-1.2, 26.2))
    ax.set_ylim(19.5, -0.8)
    ax.set_aspect("equal")
    ax.axis("off")
    desenha_furos(ax)
    desenha_trilhas(ax, solda)
    if solda:
        desenha_nomes_das_redes(ax)
        ax.set_title("Lado da solda (já espelhado: como você vê com a placa virada)", fontsize=15)
    else:
        desenha_pecas(ax)
        ax.set_title("Lado das peças (faixa preta no transistor = face plana)", fontsize=15)
    desenha_barra(ax, solda)
    fig.savefig(arquivo, dpi=110, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    saida = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    confere()
    desenha(os.path.join(saida, "lado_pecas.png"), solda=False)
    desenha(os.path.join(saida, "lado_solda.png"), solda=True)
