"""Pacotes perdidos conforme a distancia: chirp ideal + ruido estimado -> receptor em C.

Uso: python alcance.py PASTA_TEMP        grava alcance_sf8.json; precisa do gcc no PATH
Com a variavel de ambiente SF=7, faz o mesmo para o SF7 e grava alcance_sf7.json.
"Sem correcao" conta como perdido todo pacote que so chegou porque o Reed-Solomon consertou algo.
"""

import json
import os
import sys
from multiprocessing import Pool

import numpy as np

from radio_c import MAX_DADOS, Receptor, monta
from sinal import FS, GANHO, NPOS, SF, TS, le_adc, onda, sinal_na_antena

DISTANCIAS = (100, 125, 150, 165, 175, 185, 200, 215, 230, 250)
CASOS = {7: (8, 250), MAX_DADOS: (20, 15)}  # palavras no pacote: (lotes, pacotes por lote)
MAX_PPM = 20  # erro de cada cristal


def testa_lote(distancia, semente, n_dados, pacotes):
    """Manda pacotes sorteados a um receptor; devolve (certos, certos sem precisar de conserto, falsos)."""
    sorteio = np.random.default_rng([semente, int(distancia), n_dados])
    receptor = Receptor()
    amplitude = sinal_na_antena(distancia) * GANHO
    certos = intactos = falsos = 0
    for _ in range(pacotes):
        dados = bytes(sorteio.integers(0, NPOS, n_dados, dtype=np.uint8))
        posicoes, sentidos = monta(dados)
        ppm_tx, ppm_rx = sorteio.uniform(-MAX_PPM, MAX_PPM, 2)
        inicio = sorteio.uniform(0.003, 0.02)
        n = int((inicio + len(posicoes) * TS + 2 * TS + 0.008) * FS) // 640 * 640
        fase, ligado = onda(posicoes, sentidos, n, inicio, ppm_tx, ppm_rx)
        v = amplitude * ligado * np.cos(2 * np.pi * (fase + sorteio.random()))
        ouvidos = receptor.ouve(le_adc(v, sorteio))
        certos += any(p.dados == dados for p in ouvidos)
        intactos += any(p.dados == dados and p.consertados == 0 for p in ouvidos)
        falsos += sum(p.dados != dados for p in ouvidos)
    return certos, intactos, falsos


if __name__ == "__main__":
    perdas = {}
    with Pool(max(1, (os.cpu_count() or 4) // 3)) as pool:
        for n_dados, (lotes, pacotes) in CASOS.items():
            com = perdas[f"{n_dados} palavras, com correção"] = {}
            sem = perdas[f"{n_dados} palavras, sem correção"] = {}
            pontos = [(d, 900 + k, n_dados, pacotes) for d in DISTANCIAS for k in range(lotes)]
            contas = np.reshape(pool.starmap(testa_lote, pontos, chunksize=1), (len(DISTANCIAS), lotes, 3)).sum(1)
            for d, (certos, intactos, falsos) in zip(DISTANCIAS, contas):
                com[d], sem[d] = (100 * (1 - int(c) / (lotes * pacotes)) for c in (certos, intactos))
                print(f"SF{SF}, {n_dados} palavras, {d} m: perda {com[d]:.2f}% ({sem[d]:.2f}% sem correcao), {falsos} falsos",
                      flush=True)  # fmt: skip
    with open(os.path.join(sys.argv[1], f"alcance_sf{SF}.json"), "w") as arquivo:
        json.dump(perdas, arquivo)
