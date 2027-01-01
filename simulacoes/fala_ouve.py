"""O modulo fala por 1,5 ms e volta a ouvir um sinal fraco (o de 80 m).

Uso: python fala_ouve.py PASTA_TEMP        grava fala_ouve.npy: tempo, PA0 e corrente da antena
"""

import os
import sys

import numpy as np

import circuito as c
from ngspice import Spice
from sinal import FI, FS, PORTADORA, sinal_na_antena

INICIO, FALA, OUVE = 100e-6, 1.5e-3, 1.4e-3
DISTANCIA = 80
DOIS_PI = 2 * np.pi


def onda_falando():
    """Falando, a fase dos 9 MHz avanca 3/8 de volta a cada 14 ciclos: 45 graus em 27 MHz, 642.857 vezes por segundo."""
    trocas = f"floor({FS:.6f}*min(max(time-{INICIO},0),{FALA}))"
    return f"BLO lx 0 V=1.65+1.65*tanh(8*sin({DOIS_PI:.12g}*(9e6*time+.375*{trocas})))"


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    os.chdir(sys.argv[1])
    spice = Spice()
    opcoes = dict(
        fonte_pa6=onda_falando(),
        fonte_rf=f"{sinal_na_antena(DISTANCIA):.6g}*sin({DOIS_PI * (PORTADORA + FI):.12g}*time)",
        iniciais=c.repouso(spice, {}),
    )
    a = c.simula(spice, opcoes, 0, INICIO + FALA + OUVE, passo=2e-8)
    np.save("fala_ouve.npy", a[:, [c.T, c.PA0, c.I_ANTENA]])
    print(a.shape)
