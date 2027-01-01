"""Entrega ao receptor em C o PA0 simulado por pacote.py, com ruido estimado somado, 50 vezes por distancia.

Uso: python confere_pacote.py PASTA_TEMP [arquivo_bin]
arquivo_bin: grava as amostras de 80 m no formato do exemplo_pc.c
"""

import os
import sys

import numpy as np

from pacote import DADOS
from radio_c import Receptor
from sinal import FS, le_adc

VEZES = 50


def pa0_simulado(arquivo):
    """Tensao do PA0 nos instantes do ADC."""
    a = np.load(arquivo)
    t = a[:, 0]
    # media de 1 us: tira o resto de 9 MHz, que o passo de 0,1 us mostraria torto
    v = np.convolve(a[:, 1], np.ones(10) / 10, "same")
    n = np.arange(int((t[-1] - t[0] - 4e-6) * FS))
    return np.interp(t[0] + 2e-6 + n / FS, t, v)


def leituras(v, distancia, vez):
    return le_adc(v, np.random.default_rng([distancia, vez]), repouso=0)


if __name__ == "__main__":
    for d in (30, 80):
        v = pa0_simulado(os.path.join(sys.argv[1], f"pacote_{d}m.npy"))
        v = np.r_[v, np.full(int(0.03 * FS), v[-200:].mean())]  # silencio depois do pacote
        certos = falsos = 0
        for k in range(VEZES):
            ouvidos = [p.dados for p in Receptor().ouve(leituras(v, d, k))]
            certos += DADOS in ouvidos
            falsos += sum(x != DADOS for x in ouvidos)
        print(f"{d} m: {certos} de {VEZES} pacotes certos, {falsos} falsos")
        if d == 80 and len(sys.argv) > 2:
            x = leituras(v, d, 0)
            x[: len(x) // 640 * 640].astype("<u2").tofile(sys.argv[2])
