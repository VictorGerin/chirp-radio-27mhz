"""Gera os graficos de ../graficos a partir das simulacoes. Uso: python graficos.py PASTA_TEMP [placa pacote fala alcance led]
Antes, na mesma PASTA_TEMP: circuito.py, pacote.py (30 e 80), fala_ouve.py, led.py e alcance.py."""
import json, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import circuito as c
from alcance import BW, FI, FS, TS, G, adc
from confere_pacote import amostras

SAI = os.path.join(c.AQUI, "..", "graficos")
AZ, LA, VE, CZ = "#1f77b4", "#e6761c", "#2a9d4a", "#888888"
plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": .3, "axes.spines.top": False, "axes.spines.right": False})


def salva(f, nome):
    f.tight_layout(); f.savefig(os.path.join(SAI, nome), dpi=110, facecolor="white"); plt.close(f); print(nome)


def placa():
    r = {k: c.mede(k) for k in c.CASOS if os.path.exists(k + ".npy")}
    g = lambda k: abs(r[k]["G"][1])
    f, ax = plt.subplots(2, 2, figsize=(13, 9))
    b = [("ideal", "sem placa"), ("placa_metade", "placa, parasitas\npela metade"), ("placa", "placa"),
         ("placa_dobro", "placa, parasitas\nem dobro"), ("placa_hfe200", "placa,\nhFE 200")]
    z = ax[0, 0].bar([n for _, n in b], [g(k) for k, _ in b], color=[CZ, AZ, AZ, AZ, LA])
    ax[0, 0].bar_label(z, fmt="%.0f")
    ax[0, 0].set(title="Ganho da antena ao PA0, em 80 kHz (vezes)"); ax[0, 0].tick_params(axis="x", labelsize=8)
    x, y = [0, .5, 1, 2], [g(k) for k in ("placa", "cj05", "cj1", "cj2")]
    ax[0, 1].plot(x, y, "o-", color=AZ, label="L2 sem mexer")
    ax[0, 1].plot([2], [g("cj2_ajustada")], "s", ms=9, color=VE, label="2 pF, com L2 ajustada de novo")
    for u, v in zip(x + [2], y + [g("cj2_ajustada")]):
        ax[0, 1].annotate("%.0f" % v, (u, v), xytext=(7, 6), textcoords="offset points")
    ax[0, 1].set(title="Capacitância a mais na junção de L2 com a antena", xlabel="pF ao terra", ylabel="ganho (vezes)", ylim=(0, None))
    ax[0, 1].legend()
    for k, cor, n in (("ideal", CZ, "sem placa"), ("placa", AZ, "placa")):
        a = np.load(k + ".npy"); t, v = a[:, 0] - a[0, 0], a[:, 1] - a[:, 2]
        ax[1, 0].plot(t * 1e6, (v - v.mean()) * 1e3, color=cor, lw=1.1, label=n)
    ax[1, 0].set(title="PA0 com três tons de teste de 100 µV (70, 80 e 90 kHz)", xlabel="µs", ylabel="mV"); ax[1, 0].legend()
    tc = np.linspace(0, TS, 4000); fr = BW * (tc / TS - .5); h = np.array(r["placa"]["G"]); h = h * np.exp(-1j * np.angle(h[1]))
    s = np.interp(fr, np.array(c.TONS) - FI, h) * np.exp(2j * np.pi * (BW / TS / 2 * tc ** 2 - BW / 2 * tc)) * 10e-6 * 1e3
    ax[1, 1].plot(tc * 1e3, s.real, color=AZ, label="I"); ax[1, 1].plot(tc * 1e3, s.imag, color=LA, label="Q")
    ax[1, 1].set(title="I e Q de um chirp de 10 µV, calculados com o ganho da placa", xlabel="ms", ylabel="mV")
    ax[1, 1].legend(loc="upper right")
    f.suptitle("Placa em 3,3 V, simulada com parasitas estimados (nada foi medido)", fontsize=13); salva(f, "simulacao_placa.png")


def pacote():
    v = amostras("pacote_80m.npy"); a = np.load("pacote_80m.npy", mmap_mode="r")
    t = a[0, 0] + 2e-6 - 1.2e-3 + np.arange(len(v)) / FS
    x = adc(v, np.random.default_rng([80, 0]), G, rep=0) / 4095 * 3.3
    w = np.hanning(66)[1:-1]; w /= w.sum()
    z = 2e3 * np.convolve((x - x.mean()) * np.exp(-2j * np.pi * FI * t), w, "same")
    f, ax = plt.subplots(2, 2, figsize=(13, 9))
    m = t > 0; ax[0, 0].plot(t[m] * 1e3, (x[m] - x[m].mean()) * 1e3, lw=.3, color=AZ)
    ax[0, 0].set(title="O que o ADC lê no PA0: pacote inteiro a 80 m, com ruído", xlabel="ms", ylabel="mV em torno de 2,25 V")
    m = (t > -.2e-3) & (t < 1.5 * TS)
    for y, n, cor in ((z.real, "I", AZ), (z.imag, "Q", LA)):
        ax[0, 1].plot(t[m] * 1e3, y[m], lw=.9, color=cor, label=n)
    ax[0, 1].set(title="I e Q do primeiro chirp e meio", xlabel="ms", ylabel="mV"); ax[0, 1].legend(loc="upper right")
    ax[1, 0].specgram(z, NFFT=512, Fs=FS, noverlap=448, xextent=(t[0] * 1e3, t[-1] * 1e3))
    im = ax[1, 0].images[0]; im.set_clim(im.get_array().max() - 45, im.get_array().max())
    ax[1, 0].set(ylim=(-12e3, 12e3), title="Frequência ao longo do pacote", xlabel="ms", ylabel="Hz em torno do centro"); ax[1, 0].grid(False)
    u = np.arange(5120) / FS; i0 = np.searchsorted(t, TS)
    q = z[i0:i0 + 5120] * np.exp(-2j * np.pi * (BW / TS / 2 * u ** 2 - BW / 2 * u))
    F = np.abs(np.fft.fft(q.reshape(128, 40).mean(1))) / 128
    ax[1, 1].stem(range(128), F, basefmt=" ")
    ax[1, 1].set(title="FFT do segundo chirp: pico na posição %d (cristais 15 ppm diferentes)" % F.argmax(), xlabel="posição (0 a 127)", ylabel="mV")
    f.suptitle("Pacote com o dado 40 a 80 m, atravessando o circuito de 3,3 V (sem os parasitas da placa)", fontsize=13)
    salva(f, "pacote_80m.png")


def fala():
    b = np.load("fala_ouve.npy"); n = int(round(1e-6 / (b[1, 0] - b[0, 0])))
    k = len(b) // n * n; m = b[:k].reshape(-1, n, b.shape[1]).mean(1)      # media de 1 us
    t = (m[:, 0] - 1.6e-3) * 1e3
    pico = np.abs(b[:k, 2]).reshape(-1, n).max(1) * 1e3
    f, ax = plt.subplots(3, 1, figsize=(11, 9), sharex=True)
    ax[0].plot(t, pico, color=VE); ax[0].set(title="Corrente na antena (pico)", ylabel="mA", ylim=(0, None))
    ax[1].plot(t, m[:, 1], color=AZ, lw=.8); ax[1].set(title="PA0", ylabel="V")
    w = np.hanning(102)[1:-1]; w /= w.sum()
    s = t > .85; y = m[s, 1] - np.polyval(np.polyfit(t[s], m[s, 1], 5), t[s])
    z = 2e3 * np.convolve(y * np.exp(-2j * np.pi * FI * m[s, 0]), w, "valid"); tz = np.convolve(t[s], w, "valid")
    ax[2].plot(tz, z.real, color=AZ, label="I"); ax[2].plot(tz, z.imag, color=LA, label="Q")
    ax[2].axvspan(0, .9, color=CZ, alpha=.15); ax[2].text(.45, 0, "receptor voltando", ha="center", va="center", color="#555555")
    ax[2].set(title="I e Q de um tom parado, com a força de quem está a 80 m", ylabel="mV", xlabel="ms depois do fim da fala")
    ax[2].legend(loc="upper left")
    for q in ax:
        q.axvline(0, color="k", lw=.8, ls=":")
    f.suptitle("Falar e voltar a ouvir, circuito de 3,3 V", fontsize=13); salva(f, "fala_ouve.png")


def alcance():
    o = json.load(open("alcance.json")); f, ax = plt.subplots(figsize=(9, 5.5))
    for (n, r), cor in zip(o.items(), (AZ, LA)):
        ax.plot([int(k) for k in r], list(r.values()), "o-", color=cor, label=n)
    for k, v in list(o.values())[0].items():
        ax.annotate(("%.2f%%" if v < 10 else "%.0f%%") % v, (int(k), v), xytext=(-4, 8), textcoords="offset points", ha="right", fontsize=9)
    ax.set(title="Pacotes perdidos em campo aberto, 3,3 V (2.000 por ponto, ruído estimado)", xlabel="distância (m)", ylabel="% perdidos", ylim=(-3, 108))
    ax.legend(loc="center left"); salva(f, "alcance.png")


def led():
    o = json.load(open("led.json")); f, ax = plt.subplots(figsize=(9, 5.5))
    for (n, y), cor in zip(o["mA"].items(), (AZ, LA)):
        ax.plot(o["mV"], y, "o-", color=cor, label="transistores com " + n)
    ax.set(title="Corrente média do LED de sinal", xlabel="amplitude do sinal no PA0 (mV)", ylabel="mA"); ax.legend(); salva(f, "led.png")


if __name__ == "__main__":
    os.chdir(sys.argv[1])
    for fn in (placa, pacote, fala, alcance, led):
        if len(sys.argv) < 3 or fn.__name__ in sys.argv[2:]:
            fn()
