"""Pacotes perdidos conforme a distancia: chirp ideal + ruido estimado -> receptor em C.

Uso: python alcance.py PASTA_TEMP        grava alcance.json; precisa do gcc no PATH
"""

import json
import os
import sys
from multiprocessing import Pool

import numpy as np

from radio_c import Receptor, monta
from sinal import FS, GANHO, TS, le_adc, onda, sinal_na_antena

DISTANCIAS = (60, 100, 150, 175, 185, 200, 215, 225, 250)
GANHOS = {"ganho 267 (normal)": GANHO, "ganho 134 (metade)": 134}
LOTES, PACOTES = 8, 250  # por ponto
N_DADOS = 3
MAX_PPM = 20  # erro de cada cristal


def testa_lote(distancia, semente, ganho, pacotes=PACOTES):
    """Manda pacotes sorteados a um receptor; devolve (certos, falsos)."""
    sorteio = np.random.default_rng([semente, int(distancia)])
    receptor = Receptor()
    amplitude = sinal_na_antena(distancia) * ganho
    certos = falsos = 0
    for _ in range(pacotes):
        dados = bytes(sorteio.integers(0, 128, N_DADOS, dtype=np.uint8))
        posicoes, tipos = monta(dados)
        ppm_tx, ppm_rx = sorteio.uniform(-MAX_PPM, MAX_PPM, 2)
        inicio = sorteio.uniform(0.003, 0.02)
        n = int((inicio + len(posicoes) * TS + 0.024) * FS) // 640 * 640
        fase, ligado = onda(posicoes, tipos, n, inicio, ppm_tx, ppm_rx)
        v = amplitude * ligado * np.cos(2 * np.pi * (fase + sorteio.random()))
        ouvidos = [p.dados for p in receptor.ouve(le_adc(v, sorteio, ganho))]
        certos += dados in ouvidos
        falsos += sum(x != dados for x in ouvidos)
    return certos, falsos


if __name__ == "__main__":
    perdas = {}
    with Pool(max(1, (os.cpu_count() or 4) // 2)) as pool:
        for nome, ganho in GANHOS.items():
            perdas[nome] = {}
            for d in DISTANCIAS:
                lotes = pool.starmap(testa_lote, [(d, 900 + k, ganho) for k in range(LOTES)])
                certos, falsos = np.sum(lotes, axis=0)
                perdas[nome][d] = 100 * (1 - certos / (LOTES * PACOTES))
                print(f"{nome} {d} m: perda {perdas[nome][d]:.2f}%, {falsos} falsos", flush=True)
    with open(os.path.join(sys.argv[1], "alcance.json"), "w") as arquivo:
        json.dump(perdas, arquivo)
