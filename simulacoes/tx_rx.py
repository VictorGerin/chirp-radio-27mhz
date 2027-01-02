"""Transmissor em C (tx.c) -> onda do PA6 tique a tique -> canal com ruido -> receptor em C (radio.c).

Uso: python tx_rx.py        cerca de 1 minuto; grava ../graficos/tx_rx.png
O circuito entra so como ganho (267) e dois filtros RC (2,2 k e 330 pF); o ruido e estimado.
"""

import os
from multiprocessing import Pool

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import lfilter, welch

from radio_c import Receptor, intervalos, monta
from sinal import (
    AMOSTRAS_CHIRP,
    AQUI,
    CLOCK,
    COMPENSA_RC,
    FILTRO_RC,
    FS,
    GANHO,
    NPOS,
    OSCILADOR,
    PORTADORA,
    TIQUES_AMOSTRA,
    TS,
    le_adc,
    nivel_pa6,
    onda,
    sinal_na_antena,
)

DISTANCIAS = (30, 80, 150, 175, 185)
LOTES, PACOTES = 40, 10  # por distancia
MAX_PPM = 40  # diferenca entre os cristais
GRAFICO = os.path.join(AQUI, "..", "graficos", "tx_rx.png")


def com_oscilador(nivel):
    """Multiplica o nivel do PA6 pelo oscilador de 27 MHz: leva a portadora para 0 Hz."""
    return nivel * OSCILADOR[np.arange(len(nivel)) & 7]


def recebido(posicoes, sentidos, ppm=0.0, inicio=0.004, sobra=0.02):
    """I + jQ (amplitude 1) no PA0 do outro modulo, nos instantes do ADC dele. ppm = diferenca dos cristais."""

    def repouso(segundos):
        return np.full(int(segundos * CLOCK) // TIQUES_AMOSTRA, TIQUES_AMOSTRA)

    todos = np.concatenate([repouso(inicio), intervalos(posicoes, sentidos), repouso(sobra)])
    z = com_oscilador(nivel_pa6(todos))
    z /= abs(z[:800].mean())
    for _ in range(2):
        z = lfilter(*FILTRO_RC, z).astype(np.complex64)
    z *= COMPENSA_RC
    # le entre dois tiques, porque o relogio do receptor nao bate com o do transmissor
    t = np.arange(0, len(z) - 1, TIQUES_AMOSTRA * (1 + ppm * 1e-6))
    i = t.astype(int)
    resto = t - i
    lido = z[i] * (1 - resto) + z[i + 1] * resto
    return lido * np.exp(2j * np.pi * PORTADORA * ppm * 1e-6 * t / CLOCK)


def testa_lote(distancia, semente):
    """O mesmo pacote com fases e ruidos sorteados; devolve certos com (tx.c, chirp ideal)."""
    sorteio = np.random.default_rng([semente, distancia])
    amplitude = sinal_na_antena(distancia) * GANHO
    dados = bytes(sorteio.integers(0, NPOS, 6, dtype=np.uint8))
    posicoes, sentidos = monta(dados)
    ppm = sorteio.uniform(-MAX_PPM, MAX_PPM)
    z = recebido(posicoes, sentidos, ppm, sorteio.uniform(0.003, 0.012))
    fase, ligado = onda(posicoes, sentidos, len(z), inicio=0.005, ppm_tx=ppm)
    certos = [0, 0]
    for _ in range(PACOTES):
        giro = np.exp(2j * np.pi * sorteio.random())
        ruido = sorteio.integers(1 << 30)  # o mesmo ruido para os dois
        do_tx = (z * giro).real
        ideal = ligado * np.cos(2 * np.pi * fase + np.angle(giro))
        for k, v in enumerate((do_tx, ideal)):
            leituras = le_adc(amplitude * v, np.random.default_rng(ruido))
            certos[k] += any(p.dados == dados for p in Receptor().ouve(leituras))
    return certos


# ---------- graficos ----------


def desenha_iq(ax, z, inicio):
    canal = np.hanning(81)
    v = np.convolve(z, canal / canal.sum(), "same")
    ms = (np.arange(len(v)) - inicio) / FS * 1e3
    meio = 2.6 * TS * 1e3  # dentro do terceiro chirp
    m = (ms > meio - 1.5) & (ms < meio + 1.5)
    ax.plot(ms[m], v.real[m], label="I")
    ax.plot(ms[m], v.imag[m], label="Q")
    ax.legend()
    ax.set(title="I e Q no receptor, trecho do chirp que desce", xlabel="ms", ylabel="amplitude relativa")
    ax.grid(alpha=0.3)


def desenha_frequencia(ax, z):
    ax.specgram(z, NFFT=512, Fs=FS / 1e3, noverlap=448, cmap="viridis", vmin=-90)
    ax.set(
        ylim=(-15, 15),
        title="Pacote com o dado 40: preâmbulo, tamanho, dado, CRC e correção",
        xlabel="ms",
        ylabel="kHz em volta de 27,0804 MHz",
    )


def desenha_espectro(ax, tiques):
    f, p = welch(com_oscilador(nivel_pa6(tiques)), CLOCK, nperseg=1 << 17, return_onesided=False)
    ordem = np.argsort(f)
    khz, db = f[ordem] / 1e3, 10 * np.log10(p[ordem] / p.max())
    m = abs(khz) < 2500
    ax.plot(khz[m] / 1e3 + 27, db[m], lw=0.7)
    ax.set(title="Espectro no PA6, antes do filtro da antena", xlabel="MHz", ylabel="dB", ylim=(-90, 3))
    ax.grid(alpha=0.3)


def desenha_erro_de_fase(ax, z, fase):
    """z ja comeca no inicio do pacote. Devolve o desvio padrao do erro, em graus."""
    erro = np.unwrap(np.angle(z[: len(fase)])) / 2 / np.pi - fase
    erro = (erro - np.median(erro)) * 360
    ax.plot(np.arange(len(erro)) / FS * 1e3, erro, lw=0.5)
    ax.set(
        title="Erro de fase contra o chirp ideal (com o atraso dos filtros RC)",
        xlabel="ms",
        ylabel="graus",
        ylim=(-90, 90),
    )
    ax.grid(alpha=0.3)
    return erro[2000:-2000].std()


def grafico(arquivo):
    posicoes, sentidos = monta(bytes([40]))
    z = recebido(posicoes, sentidos, inicio=0.004)
    k0 = int(0.004 * FS)
    no_centro = z * np.exp(-2j * np.pi * np.arange(len(z)) / 8)  # leva o centro do canal para 0
    fase, _ = onda(posicoes, sentidos, len(posicoes) * AMOSTRAS_CHIRP)
    fig, ax = plt.subplots(2, 2, figsize=(14, 9), facecolor="white")
    desenha_iq(ax[0, 0], no_centro, k0)
    desenha_frequencia(ax[0, 1], no_centro)
    desenha_espectro(ax[1, 0], intervalos(posicoes, sentidos))
    erro = desenha_erro_de_fase(ax[1, 1], z[k0:], fase)
    fig.tight_layout()
    fig.savefig(arquivo, dpi=90)
    print("erro de fase, desvio padrao: %.1f graus" % erro)


if __name__ == "__main__":
    posicoes, sentidos = monta(bytes(range(24)))
    tiques = intervalos(posicoes, sentidos)
    print("intervalos usados:", sorted(set(tiques.tolist())))
    print("tempo por chirp: %.4f ms" % (tiques.sum() / len(posicoes) / CLOCK * 1e3))
    grafico(GRAFICO)
    with Pool(max(1, (os.cpu_count() or 4) // 3)) as pool:
        for d in DISTANCIAS:
            certos = np.sum(pool.starmap(testa_lote, [(d, 50 + k) for k in range(LOTES)]), axis=0)
            print(
                f"{d} m: {LOTES * PACOTES} pacotes, certos: tx.c {certos[0]}, chirp ideal {certos[1]}",
                flush=True,
            )
