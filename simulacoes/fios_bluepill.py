"""Variantes dos fios ate a Blue Pill. O circuito atual nao usa nenhuma delas.

Uso: python fios_bluepill.py rc|feixe|feixe_rc PASTA_TEMP
feixe: os 5 fios juntos, como fita (PA6, G, 3.3, G, PA0)
rc: 1 k em serie no PA0 e 150 pF ao G, junto da Blue Pill
"""

import os
import sys

import numpy as np

import circuito as c

MODOS = {
    "rc": dict(filtro_pa0=True),
    "feixe": dict(fita=True),
    "feixe_rc": dict(fita=True, filtro_pa0=True),
}

if __name__ == "__main__":
    modo, pasta = sys.argv[1:]
    os.makedirs(pasta, exist_ok=True)
    os.chdir(pasta)
    c.roda(modo, dict(escala=1, **MODOS[modo]))
    c.mostra(modo)
    a = np.load(modo + ".npy")
    pa0 = a[:, c.PA0] - a[:, c.TERRA]
    print("PA0 entre %.2f e %.2f V" % (pa0.min(), pa0.max()))
