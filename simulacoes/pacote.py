"""Pacote inteiro (dado 40) atravessando o circuito de 3,3 V no ngspice, sem os parasitas da placa.

Uso: python pacote.py PASTA_TEMP DISTANCIA_EM_METROS
Simula pedacos do pacote ao mesmo tempo. Cada um comeca um pouco antes, para o circuito estabilizar, e a
emenda e conferida no trecho que dois pedacos tem em comum.
Grava pacote_DISTANCIAm.npy (tempo e PA0), que confere_pacote.py entrega ao receptor em C.
"""

import os
import sys
from multiprocessing import Pool

import numpy as np

import circuito as c
from ngspice import Spice
from radio_c import monta
from sinal import BW, FI, NPOS, PORTADORA, TS, sinal_na_antena

DADOS = bytes([40])
INICIO = 1.2e-3
PASSO = 1e-7
# em us inteiros: sao 9 ciclos do PA6, e todo pedaco comeca com ele na mesma fase
PEDACO, ESPERA, COMUM = 18000, 2000, 400
PROCESSOS = max(1, min(6, (os.cpu_count() or 4) // 2))
PPM = 15  # o cristal de quem fala e mais rapido
DOIS_PI = "6.283185307179586"


def fonte_do_chirp(k, posicao, sobe, amplitude, zero):
    """O chirp k do pacote como expressao do ngspice; zero: instante do pacote em que a simulacao comeca."""
    ts, rampa = TS / (1 + PPM * 1e-6), BW / TS / 2
    x = f"(time-({INICIO + k * ts - zero:.10g}))"
    if sobe:
        volta = (NPOS - posicao) / NPOS * TS
        fase = f"{posicao * BW / NPOS - BW / 2:.9g}*{x}+{rampa:.10g}*{x}*{x}-{BW:.10g}*max({x}-{volta:.10g},0)"
    else:
        fase = f"{BW / 2:.9g}*{x}-{rampa:.10g}*{x}*{x}"
    centro = PORTADORA * (1 + PPM * 1e-6) + FI
    return f"{amplitude:.5g}*(u({x})-u({x}-{ts:.10g}))*sin({DOIS_PI}*({centro:.4f}*{x}+{fase}))"


def repouso():
    return c.repouso(Spice(), {})


def simula_pedaco(comeco, fim, amplitude, iniciais):
    """PA0 de comeco - COMUM ate fim, em us do pacote (o primeiro pedaco nao tem nada antes)."""
    zero = max(0, comeco - ESPERA)
    chirps = [
        fonte_do_chirp(k, p, t > 0, amplitude, zero * 1e-6)
        for k, (p, t) in enumerate(zip(*monta(DADOS)))
        if INICIO + (k + 1) * TS > zero * 1e-6 and INICIO + (k - 1) * TS < fim * 1e-6
    ]
    opcoes = dict(fonte_rf="+".join(chirps) or "0", iniciais=iniciais)
    t0 = max(0, comeco - COMUM) - zero
    a = c.simula(Spice(), opcoes, t0 * 1e-6, (fim - zero) * 1e-6, passo=PASSO, so_pa0=True)
    print(f"  {comeco / 1000:.0f} a {fim / 1000:.0f} ms", flush=True)
    return a[:-1, 1]


def emenda(partes):
    """Junta os pedacos; devolve o PA0 e a maior diferenca nos trechos em comum."""
    n = round(COMUM * 1e-6 / PASSO)
    v, maior = partes[0], 0.0
    for parte in partes[1:]:
        # a primeira amostra gravada pelo ngspice nao cai no instante pedido
        maior = max(maior, np.abs(parte[1:n] - v[1 - n :]).max())
        v = np.r_[v, parte[n:]]
    return v, maior


if __name__ == "__main__":
    pasta, distancia = sys.argv[1], int(sys.argv[2])
    os.makedirs(pasta, exist_ok=True)
    os.chdir(pasta)
    amplitude = sinal_na_antena(distancia)
    total = round((INICIO + len(monta(DADOS)[0]) * TS + 2.5e-3) * 1e6)
    with Pool(PROCESSOS, maxtasksperchild=1) as grupo:
        iniciais = grupo.apply(repouso)
        pedacos = [(k, min(k + PEDACO, total), amplitude, iniciais) for k in range(0, total, PEDACO)]
        v, maior = emenda(grupo.starmap(simula_pedaco, pedacos, chunksize=1))
    print(f"sinal na antena {amplitude * 1e6:.2f} uV; maior diferenca nas emendas {maior * 1e6:.2f} uV no PA0")
    assert maior < 1e-3, "os pedacos nao combinam"
    np.save(f"pacote_{distancia}m.npy", np.c_[np.arange(len(v)) * PASSO, v])
