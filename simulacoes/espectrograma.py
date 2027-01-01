"""Um pacote inteiro em espectrograma: preambulo, tamanho, 4 palavras de 7 bits e CRC.

Uso: python espectrograma.py [4 palavras de 0 a 127]     grava ../graficos/espectrograma_pacote.png
O envio sai do tx.c e a leitura e feita pelo radio.c; o ruido e estimado, para DISTANCIA metros.
"""

import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MultipleLocator
from scipy.signal import firwin, oaconvolve, spectrogram

from radio_c import Receptor, monta
from sinal import AMOSTRAS_CHIRP, AQUI, BW, FI, FS, GANHO, REPOUSO, TS, VCC, fase_chirp, le_adc, sinal_na_antena
from tx_rx import recebido

GRAFICO = os.path.join(AQUI, "..", "graficos", "espectrograma_pacote.png")
DISTANCIA = 80  # metros
INICIO, SOBRA = 0.006, 0.02  # silencio antes e depois do pacote, em segundos
CORES = {"preâmbulo": "tab:blue", "tamanho": "tab:purple", "palavra": "tab:green", "CRC": "tab:red"}


def no_centro(v):
    """Leva o centro do canal (80,357 kHz) para 0 Hz."""
    return v * np.exp(-2j * np.pi * FI / FS * np.arange(len(v)))


def valor(posicao):
    return posicao ^ posicao >> 1  # pacote_valor, em pacote.c


def legendas(posicoes, palavras):
    """(grupo, texto) de cada chirp."""
    v = [valor(p) for p in posicoes]
    textos = [("preâmbulo", "sobe"), ("preâmbulo", "sobe"), ("preâmbulo", "desce"), ("tamanho", f"tamanho\n{v[3]}")]
    textos += [("palavra", f"palavra {k + 1}\n{d}") for k, d in enumerate(palavras)]
    return textos + [("CRC", f"CRC 1\n{v[-2]}"), ("CRC", f"CRC 2\n{v[-1]}")]


def desenha_espectrograma(ax, z, titulo, vmin):
    f, t, p = spectrogram(z, FS, "hann", 1024, 1024 - 64, 4096, detrend=False, return_onesided=False)
    f, p = np.fft.fftshift(f), np.fft.fftshift(p, axes=0)
    m = abs(f) < 13e3
    db = 10 * np.log10(p[m] / p[m].max() + 1e-12)
    ax.pcolormesh((t - INICIO) * 1e3, f[m] / 1e3, db, cmap="Blues", vmin=vmin, vmax=0, shading="nearest", rasterized=True)
    for borda in (-BW / 2e3, BW / 2e3):
        ax.axhline(borda, color="gray", lw=0.8, ls=":")
    ax.set(ylabel="kHz em volta\nde 27,0804 MHz", ylim=(-13, 18))
    ax.set_title(titulo, loc="left", fontsize=11)


def marca_chirps(ax, textos, com_texto):
    for k, (grupo, texto) in enumerate(textos):
        a, b = k * TS * 1e3, (k + 1) * TS * 1e3
        ax.axvline(a, color="gray", lw=0.6)
        if com_texto:
            ax.axvspan(a, b, ymin=0.85, color=CORES[grupo], alpha=0.25, lw=0)
            ax.text((a + b) / 2, 0.925, texto, transform=ax.get_xaxis_transform(), ha="center", va="center", fontsize=8.5)
    ax.axvline(len(textos) * TS * 1e3, color="gray", lw=0.6)


def barras_da_fft(z, tipos):
    """Cada chirp vezes o chirp inverso e a FFT: devolve a forca das 128 posicoes, uma coluna por chirp."""
    t = np.arange(AMOSTRAS_CHIRP) / FS
    colunas = []
    for k, tipo in enumerate(tipos):
        a = round((INICIO + k * TS) * FS)
        tom = z[a : a + AMOSTRAS_CHIRP] * np.exp(-2j * np.pi * fase_chirp(0, tipo > 0, t))
        colunas.append(abs(np.fft.fft(tom[::40])))  # 1 de cada 40 leituras = largura do canal
    return np.array(colunas).T


def main(palavras):
    posicoes, tipos = monta(bytes(palavras))
    textos = legendas(posicoes, palavras)
    limpo = recebido(posicoes, tipos, inicio=INICIO, sobra=SOBRA)
    leituras = le_adc(sinal_na_antena(DISTANCIA) * GANHO * limpo.real, np.random.default_rng(1))
    pacotes = Receptor().ouve(leituras)
    lido = [list(p.dados) for p in pacotes]
    print("enviado", palavras, "posicoes", posicoes, "| lido pelo radio.c", lido)
    assert lido == [list(palavras)], "o receptor nao leu o pacote"

    filtro = firwin(801, 8.2e3, fs=FS)  # so o canal, no lugar do FIR do radio.c
    ruidoso = no_centro(leituras / 4095 * VCC - REPOUSO)
    canal = 2 * oaconvolve(ruidoso, filtro, "same")
    barras = barras_da_fft(canal, tipos)
    achadas = barras.argmax(0)
    print("maior barra de cada chirp:", achadas.tolist())

    fig, ax = plt.subplots(4, 1, figsize=(15, 15), sharex=True, facecolor="white", height_ratios=[1.3, 1.3, 0.9, 1.2])
    desenha_espectrograma(ax[0], no_centro(limpo), "1. Enviado (tx.c), sem ruído", -45)
    desenha_espectrograma(ax[1], ruidoso, f"2. Chegando a {DISTANCIA} m, com ruído estimado", -30)
    ms = (np.arange(len(canal)) / FS - INICIO) * 1e3
    ax[2].plot(ms, canal.real * 1e3, lw=0.7, label="I")
    ax[2].plot(ms, canal.imag * 1e3, lw=0.7, label="Q")
    ax[2].legend(loc="upper right")
    ax[2].set(ylabel="mV no PA0")
    ax[2].set_title("3. I e Q recebidos, depois do filtro do canal", loc="left", fontsize=11)
    bordas = np.arange(len(tipos) + 1) * TS * 1e3
    ax[3].pcolormesh(bordas, np.arange(129) - 0.5, barras / barras.max(0), cmap="Blues", vmin=0, vmax=1, rasterized=True)
    for k, posicao in enumerate(achadas):
        ax[3].annotate(f"{posicao}", ((k + 0.5) * TS * 1e3, posicao), (0, 7), textcoords="offset points", ha="center",
                       fontsize=9, fontweight="bold")
    ax[3].set(ylabel="posição (0 a 127)", ylim=(-3, 138), xlabel="milissegundos desde o começo do pacote")
    ax[3].set_title("4. Chirp inverso + FFT: a barra mais forte é a posição onde cada chirp começou", loc="left", fontsize=11)
    for k, a in enumerate(ax):
        marca_chirps(a, textos, k < 2)
    ax[3].set_xlim(-INICIO * 1e3, len(tipos) * TS * 1e3 + 6)
    ax[3].xaxis.set_major_locator(MultipleLocator(10))
    texto = ", ".join(map(str, palavras))
    duracao = f"{len(tipos) * TS * 1e3:.1f}".replace(".", ",")
    fig.suptitle(f"Um pacote completo com 4 palavras: {texto}   ({len(tipos)} chirps, {duracao} ms)", fontsize=14)
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    fig.savefig(GRAFICO, dpi=100)


if __name__ == "__main__":
    escolha = [int(a) for a in sys.argv[1:]] or [10, 40, 85, 120]
    assert len(escolha) == 4 and all(0 <= p < 128 for p in escolha), "passe 4 palavras de 0 a 127"
    main(escolha)
