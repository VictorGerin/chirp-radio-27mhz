"""LED de sinal (opcional): corrente media do LED conforme a amplitude do sinal no PA0.

Uso: python led.py PASTA_TEMP        grava led.json
"""

import json
import os
import sys
from multiprocessing import Pool

import numpy as np

from ngspice import MODELO_BC546, Spice

AMPLITUDES = (0, 0.01, 0.03, 0.06, 0.1, 0.3)  # V no PA0
CASOS = {"hFE 300": 300, "hFE 200": 200}
RESTO_9M = 0.04  # V de 9 MHz que sobram no PA0
R9 = 47

CIRCUITO = """led
{modelo}
.model D4148 D(Is=2.52n Rs=.568 N=1.752 Cjo=4p M=.4 Tt=20n)
.model LEDR D(Is=1e-19 N=1.9 Rs=4 Cjo=30p)
VCC v 0 3.3
BPA0 pa 0 V=2.25+{amplitude}*sin({w_fi}*time)+{resto}*sin({w_9m}*time)
RPA pa pa0 2.2k
C10 pa0 b3 10n ic=1.6
R7 c3 b3 100k
R8 v c3 2.2k
Q3 c3 b3 0 Q
C11 c3 0 330p ic=1.5
C12 c3 b4 10n ic=1.5
D1 0 b4 D4148
Q4 k b4 e4 Q
R9 e4 0 {r9}
D2 v k LEDR
.tran 50n 1.5m 1.25m 6n uic
.end"""

spice = None  # um por processo


def corrente(amplitude, hfe):
    """Corrente media do LED, em mA."""
    global spice
    spice = spice or Spice()
    texto = CIRCUITO.format(
        modelo=MODELO_BC546.format(hfe=hfe),
        amplitude=amplitude,
        w_fi=2 * np.pi * 80e3,
        resto=RESTO_9M,
        w_9m=2 * np.pi * 9e6,
        r9=R9,
    )
    a = spice.simula(texto.split("\n"), ["v(e4)"], 1.25e-3, 1.5e-3, 50e-9)
    return a[:, 1].mean() / R9 * 1e3


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    os.chdir(sys.argv[1])
    with Pool(6) as pool:
        pontos = [(a, hfe) for hfe in CASOS.values() for a in AMPLITUDES]
        ma = np.reshape(pool.starmap(corrente, pontos, chunksize=1), (len(CASOS), -1))
    mv = [round(a * 1e3) for a in AMPLITUDES]
    print("corrente media do LED (mA); amplitude no PA0 em mV:", mv)
    for nome, linha in zip(CASOS, ma):
        print(f"{nome:10s}", " ".join("%6.2f" % x for x in linha))
    with open("led.json", "w") as arquivo:
        json.dump(dict(mV=mv, mA={nome: list(linha) for nome, linha in zip(CASOS, ma)}), arquivo)
