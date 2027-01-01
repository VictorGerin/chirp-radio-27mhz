"""Gera os graficos de ../graficos a partir das simulacoes.

Uso: python graficos.py PASTA_TEMP [placa pacote fala alcance led]
Antes, na mesma PASTA_TEMP: circuito.py, pacote.py (30 e 80), fala_ouve.py, led.py e alcance.py (com SF=7 e SF=8).
O grafico do transmissor sai do proprio tx_rx.py.
"""

import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import circuito as c
from confere_pacote import leituras, pa0_simulado
from fala_ouve import FALA
from fala_ouve import INICIO as INICIO_FALA
from pacote import INICIO as INICIO_PACOTE
from sinal import AMOSTRAS_CHIRP, AQUI, BW, FI, FS, NPOS, TS, VCC

SAIDA = os.environ.get("GRAFICOS", os.path.join(AQUI, "..", "graficos"))
AZUL, LARANJA, VERDE, CINZA = "#1f77b4", "#e6761c", "#2a9d4a", "#888888"
plt.rcParams.update({
    "font.size": 10, "axes.grid": True, "grid.alpha": 0.3, "axes.spines.top": False, "axes.spines.right": False,
})  # fmt: skip


def salva(fig, nome):
    fig.tight_layout()
    fig.savefig(os.path.join(SAIDA, nome), dpi=110, facecolor="white")
    plt.close(fig)
    print(nome)


def desenha_iq(ax, x, z, **estilo):
    ax.plot(x, z.real, color=AZUL, label="I", **estilo)
    ax.plot(x, z.imag, color=LARANJA, label="Q", **estilo)


def janela(n):
    w = np.hanning(n + 2)[1:-1]
    return w / w.sum()


def em_iq(v, t, filtro, modo):
    """Leva a FI para 0 e filtra; em mV se v esta em volts."""
    return 2e3 * np.convolve(v * np.exp(-2j * np.pi * FI * t), filtro, modo)


# ---------- simulacao_placa.png ----------


def barras_de_ganho(ax, ganho):
    barras = [
        ("ideal", "sem placa", CINZA),
        ("placa_metade", "placa, parasitas\npela metade", AZUL),
        ("placa", "placa", AZUL),
        ("placa_dobro", "placa, parasitas\nem dobro", AZUL),
        ("placa_hfe200", "placa,\nhFE 200", LARANJA),
    ]
    casos, nomes, cores = zip(*barras)
    ax.bar_label(ax.bar(nomes, [ganho[k] for k in casos], color=cores), fmt="%.0f")
    ax.set(title="Ganho da antena ao PA0, em 80 kHz (vezes)")
    ax.tick_params(axis="x", labelsize=8)


def ganho_pela_junta(ax, ganho):
    x, y = [0, 0.5, 1, 2], [ganho[k] for k in ("placa", "cj05", "cj1", "cj2")]
    ajustada = ganho["cj2_ajustada"]
    ax.plot(x, y, "o-", color=AZUL, label="L2 sem mexer")
    ax.plot([2], [ajustada], "s", ms=9, color=VERDE, label="2 pF, com L2 ajustada de novo")
    for u, v in zip(x + [2], y + [ajustada]):
        ax.annotate("%.0f" % v, (u, v), xytext=(7, 6), textcoords="offset points")
    ax.set(
        title="Capacitância a mais na junção de L2 com a antena",
        xlabel="pF ao terra",
        ylabel="ganho (vezes)",
        ylim=(0, None),
    )
    ax.legend()


def pa0_com_tons(ax):
    for caso, cor, nome in (("ideal", CINZA, "sem placa"), ("placa", AZUL, "placa")):
        a = np.load(caso + ".npy")
        t, v = a[:, c.T] - a[0, c.T], a[:, c.PA0] - a[:, c.TERRA]
        ax.plot(t * 1e6, (v - v.mean()) * 1e3, color=cor, lw=1.1, label=nome)
    ax.set(title="PA0 com três tons de teste de 100 µV (70, 80 e 90 kHz)", xlabel="µs", ylabel="mV")
    ax.legend()


def chirp_na_placa(ax, ganhos):
    """Chirp de 10 uV com o ganho simulado, interpolado entre os tres tons."""
    t = np.linspace(0, TS, 4000)
    frequencia = BW * (t / TS - 0.5)
    ganhos = ganhos * np.exp(-1j * np.angle(ganhos[1]))
    fase = 2 * np.pi * (BW / TS / 2 * t**2 - BW / 2 * t)
    z = np.interp(frequencia, np.array(c.TONS) - FI, ganhos) * np.exp(1j * fase) * 10e-6 * 1e3
    desenha_iq(ax, t * 1e3, z)
    ax.set(title="I e Q de um chirp de 10 µV, calculados com o ganho da placa", xlabel="ms", ylabel="mV")
    ax.legend(loc="upper right")


def placa():
    ganhos = {k: c.mede(k)["ganho"] for k in c.CASOS if os.path.exists(k + ".npy")}
    em_80k = {k: abs(g[1]) for k, g in ganhos.items()}
    fig, ax = plt.subplots(2, 2, figsize=(13, 9))
    barras_de_ganho(ax[0, 0], em_80k)
    ganho_pela_junta(ax[0, 1], em_80k)
    pa0_com_tons(ax[1, 0])
    chirp_na_placa(ax[1, 1], ganhos["placa"])
    fig.suptitle("Placa em 3,3 V, simulada com parasitas estimados (nada foi medido)", fontsize=13)
    salva(fig, "simulacao_placa.png")


# ---------- pacote_80m.png ----------


def fft_do_segundo_chirp(ax, t, z):
    u = np.arange(AMOSTRAS_CHIRP) / FS
    i0 = np.searchsorted(t, TS)
    sem_chirp = z[i0 : i0 + AMOSTRAS_CHIRP] * np.exp(-2j * np.pi * (BW / TS / 2 * u**2 - BW / 2 * u))
    barras = np.abs(np.fft.fft(sem_chirp.reshape(NPOS, 40).mean(1))) / NPOS
    ax.stem(range(NPOS), barras, basefmt=" ")
    ax.set(
        title="FFT do segundo chirp: pico na posição %d (cristais 15 ppm diferentes)" % barras.argmax(),
        xlabel=f"posição (0 a {NPOS - 1})",
        ylabel="mV",
    )


def pacote():
    v = pa0_simulado("pacote_80m.npy")
    t0 = np.load("pacote_80m.npy", mmap_mode="r")[0, 0]
    t = t0 + 2e-6 - INICIO_PACOTE + np.arange(len(v)) / FS
    x = leituras(v, 80, 0) / 4095 * VCC
    z = em_iq(x - x.mean(), t, janela(64), "same")

    fig, ax = plt.subplots(2, 2, figsize=(13, 9))
    m = t > 0
    ax[0, 0].plot(t[m] * 1e3, (x[m] - x[m].mean()) * 1e3, lw=0.3, color=AZUL)
    ax[0, 0].set(
        title="O que o ADC lê no PA0: pacote inteiro a 80 m, com ruído",
        xlabel="ms",
        ylabel="mV em torno de 2,25 V",
    )
    m = (t > -0.2e-3) & (t < 1.5 * TS)
    desenha_iq(ax[0, 1], t[m] * 1e3, z[m], lw=0.9)
    ax[0, 1].set(title="I e Q do primeiro chirp e meio", xlabel="ms", ylabel="mV")
    ax[0, 1].legend(loc="upper right")
    imagem = ax[1, 0].specgram(z, NFFT=512, Fs=FS, noverlap=448, xextent=(t[0] * 1e3, t[-1] * 1e3))[3]
    maior = imagem.get_array().max()
    imagem.set_clim(maior - 45, maior)
    ax[1, 0].set(
        ylim=(-12e3, 12e3), title="Frequência ao longo do pacote", xlabel="ms", ylabel="Hz em torno do centro"
    )
    ax[1, 0].grid(False)
    fft_do_segundo_chirp(ax[1, 1], t, z)
    titulo = "Pacote com o dado 40 a 80 m, atravessando o circuito de 3,3 V (sem os parasitas da placa)"
    fig.suptitle(titulo, fontsize=13)
    salva(fig, "pacote_80m.png")


# ---------- fala_ouve.png ----------


def fala():
    a = np.load("fala_ouve.npy")
    por_us = int(round(1e-6 / (a[1, 0] - a[0, 0])))
    a = a[: len(a) // por_us * por_us].reshape(-1, por_us, 3)
    t_s, pa0, _ = a.mean(1).T  # media de 1 us
    t = (t_s - INICIO_FALA - FALA) * 1e3  # ms depois do fim da fala

    fig, ax = plt.subplots(3, 1, figsize=(11, 9), sharex=True)
    ax[0].plot(t, np.abs(a[:, :, 2]).max(1) * 1e3, color=VERDE)
    ax[0].set(title="Corrente na antena (pico)", ylabel="mA", ylim=(0, None))
    ax[1].plot(t, pa0, color=AZUL, lw=0.8)
    ax[1].set(title="PA0", ylabel="V")

    m = t > 0.85  # ja voltou: tira o resto da subida e olha o tom
    sem_subida = pa0[m] - np.polyval(np.polyfit(t[m], pa0[m], 5), t[m])
    filtro = janela(100)
    z = em_iq(sem_subida, t_s[m], filtro, "valid")
    desenha_iq(ax[2], np.convolve(t[m], filtro, "valid"), z)
    ax[2].axvspan(0, 0.9, color=CINZA, alpha=0.15)
    ax[2].text(0.45, 0, "receptor voltando", ha="center", va="center", color="#555555")
    ax[2].set(
        title="I e Q de um tom parado, com a força de quem está a 80 m",
        ylabel="mV",
        xlabel="ms depois do fim da fala",
    )
    ax[2].legend(loc="upper left")
    for q in ax:
        q.axvline(0, color="k", lw=0.8, ls=":")
    fig.suptitle("Falar e voltar a ouvir, circuito de 3,3 V", fontsize=13)
    salva(fig, "fala_ouve.png")


# ---------- alcance.png e led.png ----------


def le_json(nome):
    with open(nome) as arquivo:
        return json.load(arquivo)


def alcance():
    fig, eixos = plt.subplots(1, 2, figsize=(13, 5.5), sharey=True)
    for sf, cor in ((7, LARANJA), (8, AZUL)):
        for k, (nome, perdas) in enumerate(le_json(f"alcance_sf{sf}.json").items()):
            palavras, correcao = nome.split(", ")
            traco = "o-" if correcao.startswith("com") else "o:"
            rotulo = f"SF{sf}, {correcao}" if k < 2 else f"SF{sf} ({palavras}), {correcao}"
            eixos[k // 2].plot([int(d) for d in perdas], list(perdas.values()), traco, color=cor, label=rotulo)
    eixos[0].set(title="Pacote de 7 palavras (2.000 por ponto)", ylabel="% perdidos", ylim=(-3, 108))
    eixos[1].set(title="Pacote do tamanho máximo (300 por ponto)")
    for ax in eixos:
        ax.set_xlabel("distância (m)")
        ax.legend(loc="upper left")
    fig.suptitle("Pacotes perdidos em campo aberto, 3,3 V, ruído estimado", fontsize=13)
    salva(fig, "alcance.png")


def led():
    medidas = le_json("led.json")
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for (nome, ma), cor in zip(medidas["mA"].items(), (AZUL, LARANJA)):
        ax.plot(medidas["mV"], ma, "o-", color=cor, label="transistores com " + nome)
    ax.set(title="Corrente média do LED de sinal", xlabel="amplitude do sinal no PA0 (mV)", ylabel="mA")
    ax.legend()
    salva(fig, "led.png")


if __name__ == "__main__":
    os.chdir(sys.argv[1])
    for grafico in (placa, pacote, fala, alcance, led):
        if len(sys.argv) < 3 or grafico.__name__ in sys.argv[2:]:
            grafico()
