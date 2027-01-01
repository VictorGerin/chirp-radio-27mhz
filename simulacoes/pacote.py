"""Pacote inteiro (dado 40) atravessando o circuito de 3,3 V no ngspice, sem os parasitas da placa.

Uso: python pacote.py PASTA_TEMP DISTANCIA_EM_METROS        no SF8 passa de 40 GB de memoria
Grava pacote_DISTANCIAm.npy (tempo e PA0), que confere_pacote.py entrega ao receptor em C.
"""

import os
import sys

import numpy as np

import circuito as c
from ngspice import Spice
from radio_c import monta
from sinal import BW, FI, NPOS, PORTADORA, TS, sinal_na_antena

DADOS = bytes([40])
INICIO = 1.2e-3
PPM = 15  # o cristal de quem fala e mais rapido
DOIS_PI = "6.283185307179586"


def fonte_do_chirp(k, posicao, sobe, amplitude):
    """O chirp k do pacote como expressao do ngspice."""
    ts, rampa = TS / (1 + PPM * 1e-6), BW / TS / 2
    x = f"(time-{INICIO + k * ts:.10g})"
    if sobe:
        volta = (NPOS - posicao) / NPOS * TS
        fase = f"{posicao * BW / NPOS - BW / 2:.9g}*{x}+{rampa:.10g}*{x}*{x}-{BW:.10g}*max({x}-{volta:.10g},0)"
    else:
        fase = f"{BW / 2:.9g}*{x}-{rampa:.10g}*{x}*{x}"
    centro = PORTADORA * (1 + PPM * 1e-6) + FI
    return f"{amplitude:.5g}*(u({x})-u({x}-{ts:.10g}))*sin({DOIS_PI}*({centro:.4f}*{x}+{fase}))"


if __name__ == "__main__":
    pasta, distancia = sys.argv[1], int(sys.argv[2])
    os.makedirs(pasta, exist_ok=True)
    os.chdir(pasta)
    amplitude = sinal_na_antena(distancia)
    posicoes, tipos = monta(DADOS)
    chirps = [fonte_do_chirp(k, p, t > 0, amplitude) for k, (p, t) in enumerate(zip(posicoes, tipos))]
    spice = Spice()
    opcoes = dict(fonte_rf="+".join(chirps), iniciais=c.repouso(spice, {}))
    a = c.simula(spice, opcoes, 0, INICIO + len(posicoes) * TS + 2.5e-3, passo=1e-7, so_pa0=True)
    assert np.all(a[:, 1] != 0), "o ngspice parou no meio: falta de memoria"
    np.save(f"pacote_{distancia}m.npy", a)
    print("simbolos", posicoes, "sinal na antena %.2f uV" % (amplitude * 1e6), a.shape)
