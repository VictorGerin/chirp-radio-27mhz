"""Parasitas da placa de ilhas, estimados (nao medidos) do desenho em placa/mapa.py.

- cada trecho de fio: indutancia parcial de fio reto (0,8 mm; terra 1,2 mm)
- capacitancia entre todas as redes: metodo dos momentos, uma carga por furo, com as ilhas vazias flutuando
- os 5 fios paralelos de 8 cm ate a Blue Pill
Fora do modelo: indutancia mutua entre trilhas, perdas do fenolite, campo da antena sobre a placa.
Unidades: mm, nH e pF.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "placa"))
import mapa

EPS0 = 8.854e-3  # pF/mm
ER_PLACA = 2.5  # efetivo: metade ar, metade fenolite
ER_CAPA = 1.3  # capa do fio
RAIO_FIO, RAIO_ILHA = 0.96, 0.6  # equivalentes: fio com solda, ou ilha vazia

DONO = mapa.dono()


def vizinhos():
    """furo -> furos ligados a ele por fio."""
    v = {}
    for _, trilhas in mapa.REDES.values():
        for trilha in trilhas:
            pontos = mapa.pontos(trilha)
            for a, b in zip(pontos, pontos[1:]):
                v.setdefault(a, set()).add(b)
                v.setdefault(b, set()).add(a)
    return v


def indutancia_reta(comprimento, diametro):
    """O valor por mm e o de um fio de 20 mm, para a soma dos trechos nao depender de onde se corta."""
    return 0.2 * comprimento * (np.log(4 * 20 / diametro) - 0.75)


def trechos():
    """Fios entre terminais ou emendas: lista de (furo, furo, nH)."""
    viz, terminais = vizinhos(), set(mapa.terminais().values())
    nos = {p for p in DONO if p in terminais or len(viz[p]) != 2}
    lista = []
    for a in nos:
        for b in viz[a]:
            anterior, p, n = a, b, 1
            while p not in nos:
                anterior, p = p, next(x for x in viz[p] if x != anterior)
                n += 1
            if a < p:
                lista.append((a, p, indutancia_reta(n * mapa.PASSO, 1.2 if DONO[a] == "GND" else 0.8)))
    return lista


def fios_paralelos(posicoes, comprimento=80.0, diametro=0.6):
    """Matrizes de indutancia e de capacitancia de fios paralelos nas posicoes dadas."""
    d = np.abs(np.subtract.outer(posicoes, posicoes))
    np.fill_diagonal(d, 1)
    ind = 0.2 * comprimento * (np.arcsinh(comprimento / d) - np.hypot(1, d / comprimento) + d / comprimento)
    np.fill_diagonal(ind, 0.2 * comprimento * (np.log(4 * comprimento / diametro) - 0.75))
    cap = np.linalg.inv(ind) * comprimento**2 / 89.9 * ER_CAPA  # L C = comprimento2 / c2, em nH pF
    return ind, cap


def capacitancias():
    """{(rede, rede): pF}. O que iria ao infinito vai para o terra."""
    furos = [(x, y) for x in range(1, mapa.COLUNAS + 1) for y in range(1, mapa.LINHAS + 1)]
    redes = list(mapa.REDES)
    # potencial de cada furo por carga nos outros; invertido, da a capacitancia furo a furo
    xy = np.array(furos) * mapa.PASSO
    distancia = np.hypot(*(xy[:, None] - xy[None]).transpose(2, 0, 1))
    np.fill_diagonal(distancia, [RAIO_FIO if p in DONO else RAIO_ILHA for p in furos])
    cap = np.linalg.inv(1 / distancia) * 4 * np.pi * EPS0 * ER_PLACA
    # elimina as ilhas vazias, que flutuam
    com = [i for i, p in enumerate(furos) if p in DONO]
    sem = [i for i, p in enumerate(furos) if p not in DONO]
    cap = cap[np.ix_(com, com)] - cap[np.ix_(com, sem)] @ np.linalg.solve(
        cap[np.ix_(sem, sem)], cap[np.ix_(sem, com)]
    )
    # junta os furos de cada rede
    pertence = np.array([[DONO[furos[i]] == n for n in redes] for i in com], float)
    m = pertence.T @ cap @ pertence

    pares = {(redes[i], redes[j]): -m[i, j] for i in range(len(redes)) for j in range(i)}
    for i, n in enumerate(redes):
        if n != "GND":
            par = tuple(sorted((n, "GND"), key=redes.index, reverse=True))
            pares[par] = pares.get(par, 0) + m[i].sum()
    return pares


def mostra():
    cap = sorted(capacitancias().items(), key=lambda x: -x[1])
    entre = {frozenset(par): c for par, c in cap}
    ind = sorted(trechos(), key=lambda x: -x[2])
    print("capacitancias (pF):", ", ".join(f"{a}-{b} {c:.2f}" for (a, b), c in cap[:14]))
    print(
        "PA0-COMUM %.4f pF, PA0-PA6 %.4f pF"
        % (entre[frozenset(("PA0", "COMUM"))], entre[frozenset(("PA0", "PA6"))])
    )
    print("indutancias (nH):", ", ".join(f"{mapa.nome(a)}-{mapa.nome(b)} {nh:.1f}" for a, b, nh in ind[:10]))


if __name__ == "__main__":
    mostra()
