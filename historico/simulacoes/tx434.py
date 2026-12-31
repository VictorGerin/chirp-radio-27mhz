"""Transmissor QPSK em 434 MHz a partir da 217a harmonica de um pino em 2 MHz.
Uso: python3 tx434.py   (precisa de ngspice, numpy e matplotlib)"""
import os, random, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rf434 import circuito

CLK, TR, T0, PERIODOS = 62.5e-9, 5e-9, 1e-6, 10      # simbolo de 5 us
ATRASOS = [0, 2, 4, 6]
FIM = T0 + len(ATRASOS) * PERIODOS * 8 * CLK
# valores ja sintonizados (pF)
P = dict(Q=100, cp=.5, c12=.1, ci=.3, ci4=.7, re=22, c1=12.847, c2=13.090, ct1=12.950, ct2=12.950, ct3=12.45)

def pino(ppm, jitter, deriva):
    random.seed(1); tick = ant = 0; ac = 0.0; pts = [(0, 0)]
    for d in ATRASOS:
        for _ in range(PERIODOS * 8):
            v = 5 if (tick - d) % 8 < 4 else 0
            if v != ant:
                t = T0 + tick * CLK * (1 + ppm * 1e-6) + ac + random.gauss(0, jitter)
                pts += [(t, ant), (t + TR, v)]; ant = v
            ac += random.gauss(0, deriva); tick += 1
    return pts

def simula(pts):
    pwl = "\n+ ".join(f"{t:.15e} {v}" for t, v in pts)
    with tempfile.TemporaryDirectory() as d:
        net = circuito(P, f"VPIN pino_i 0 PWL(\n+ {pwl} )",
            f"save v(pino_i) v(t2) v(o1) v(o2) v(o3) v(pb) v(saida)\ntran 20p {FIM} 0 20p\nwrite {d}/r v(pino_i) v(t2) v(o1) v(o2) v(o3) v(pb) v(saida)")
        r = subprocess.run(["ngspice", "-b"], input=net, text=True, capture_output=True)
        try: b = open(d + "/r", "rb").read()
        except FileNotFoundError: raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
    cab, dados = b.split(b"Binary:\n", 1)
    n = int([l for l in cab.decode().splitlines() if l.startswith("No. Variables")][0].split(":")[1])
    return np.frombuffer(dados, float).reshape(-1, n)

def reamostra(m, c, a, b, dt=1e-10):
    t = a + np.arange(round((b - a) / dt)) * dt
    return t, np.interp(t, m[:, 0], m[:, c])

def fft(m, c, a, b):
    t, x = reamostra(m, c, a, b)
    A = 2 * np.abs(np.fft.rfft(x)) / len(x)
    return np.fft.rfftfreq(len(x), 1e-10) / 1e6, 20 * np.log10(np.maximum(A, 1e-9))

def iq(m, c=7):
    """Receptor: media de 0,5 us (1 periodo de 2 MHz) com a portadora ideal de 434 MHz."""
    t, x = reamostra(m, c, 0, FIM)
    z = 2 * x * np.exp(-2j * np.pi * 434e6 * t); n = 5000
    s = np.cumsum(np.r_[0, z]); return t[n - 1:], (s[n:] - s[:-n]) / n

def graficos(res):
    AZUL, LAR, INK, SEC, BG = "#257de0", "#f47230", "#0b0b0b", "#52514e", "#fcfcfb"
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#c3c2b7", "axes.facecolor": BG, "figure.facecolor": BG,
        "axes.spines.top": False, "axes.spines.right": False, "xtick.color": SEC, "ytick.color": SEC,
        "axes.labelcolor": SEC, "axes.titlecolor": INK, "axes.titlelocation": "left", "axes.grid": True,
        "grid.color": "#e1e0d9", "grid.linewidth": .7, "axes.axisbelow": True})
    m = res["Clock ideal"]
    etapas = [("1. Pino do Arduino (2 MHz)", 1, 1, "V"), ("2. Depois do passa-faixa de 434 MHz", 2, 1e3, "mV"),
              ("3. Depois do 1º amplificador", 3, 1e3, "mV"), ("4. Depois do 2º amplificador", 4, 1e3, "mV"),
              ("5. Depois do 3º amplificador", 5, 1, "V"), ("6. Amplificador de potência + passa-baixa", 6, 1, "V"),
              ("7. Depois do passa-faixa final, em 50 Ω", 7, 1, "V")]
    fig, ax = plt.subplots(7, 3, figsize=(17, 22), gridspec_kw={"width_ratios": [1.1, .9, 1.2]}, layout="constrained")
    for (a, b, c), (nome, col, k, un) in zip(ax, etapas):
        t, x = reamostra(m, col, 4.9e-6, 7.5e-6); x = x * k
        if col in (3, 4, 5): x = x - 9 * k                      # tira os 9 V da alimentacao
        a.plot(t * 1e6, x, color=AZUL, lw=1.4 if col == 1 else .5)
        lo, hi = x.min(), x.max(); a.set_ylim(lo - .1 * (hi - lo), hi + .28 * (hi - lo))
        a.axvline(6, color=SEC, lw=1, ls="--"); a.text(6.04, hi + .13 * (hi - lo), "troca de fase", color=SEC, fontsize=9)
        a.set(title=nome, ylabel=f"Tensão ({un})", xlim=(4.9, 7.5))
        s = (t > 5.5e-6) & (t < 5.512e-6); b.plot((t[s] - 5.5e-6) * 1e9, x[s], color=AZUL, lw=1.8)
        b.set(title="Zoom de 12 ns", xlim=(0, 12))
        if col == 1: b.set_ylim(-.5, 5.5)
        f, A = fft(m, col, 3e-6, 5.5e-6); s = (f > 1) & (f <= 1000) & (A > -140)
        c.vlines(f[s], -140, A[s], color=AZUL, lw=1.2)
        j = np.argmin(abs(f - 434)); c.plot(434, A[j], "o", color=LAR, ms=7)
        c.annotate(f"434 MHz: {A[j]:.0f} dBV", (434, A[j]), (470, min(A[j] + 12, 14)), color=INK)
        if col >= 5:
            h = np.argmin(abs(f - 868)); c.text(868, max(A[h], -132) + 5, f"868 MHz: {A[h]:.0f}", ha="center", color=INK)
        c.set(title="FFT", ylabel="dBV de pico", ylim=(-140, 25), xlim=(0, 1000))
        print(nome, "434 MHz: %.1f dBV" % A[j], "| 868 MHz: %.1f" % A[np.argmin(abs(f - 868))], "| 430/438: %.1f %.1f" % (A[np.argmin(abs(f - 430))], A[np.argmin(abs(f - 438))]))
    for a, x in zip(ax[-1], ("Tempo (µs)", "Tempo (ns)", "Frequência (MHz)")): a.set_xlabel(x)
    fig.savefig("cadeia_434MHz.png", dpi=110)

    fig, ax = plt.subplots(1, 3, figsize=(17, 5.6), layout="constrained")
    for a, col, nome in ((ax[0], 1, "No pino"), (ax[1], 7, "Na saída de 50 Ω")):
        f, A = fft(m, col, 3e-6, 5.5e-6); s = abs(f - 434) < 21
        a.vlines(f[s], -120, np.maximum(A[s], -120), color=AZUL, lw=3)
        j = np.argmin(abs(f - 434)); a.vlines(434, -120, A[j], color=LAR, lw=4)
        for q in (430, 434, 438):
            v = A[np.argmin(abs(f - q))]; a.text(q, v + 2, f"{v:.0f}", ha="center", color=INK)
        a.set(title=nome + ": FFT perto de 434 MHz", xlabel="Frequência (MHz)", ylabel="dBV de pico", ylim=(-120, 12), xlim=(414, 454))
    c = ax[2]
    for (nome, r), cor, mk in zip(res.items(), (AZUL, LAR), "os"):
        t, z = iq(r); ppm = 50 if "ppm" in nome else 0
        v = np.array([z[np.argmin(abs(t - (T0 + 5e-6 * (k + 1) - .1e-6)))] for k in range(4)])
        if ppm: v = v * np.exp(2j * np.pi * 434e6 * ppm * 1e-6 * (T0 * 0 + 5e-6 * (np.arange(4) + 1) - .1e-6))
        else: base = v
        print(nome, "modulo", np.round(abs(v), 2), "erro de fase", np.round(np.degrees(np.angle(v / base)), 1))
        c.plot(v.real, v.imag, mk, color=cor, ms=11, mec=BG, mew=2, label=nome + (" (frequência corrigida)" if ppm else ""))
        if not ppm:
            for k, u in enumerate(v): c.text(u.real * 1.28, u.imag * 1.28, f"{ATRASOS[k]} clocks", ha="center", va="center", color=SEC)
    c.set(title="Constelação na saída", xlabel="I (V)", ylabel="Q (V)", xlim=(-1.9, 1.9), ylim=(-1.6, 2.1), aspect="equal"); c.legend(frameon=False, loc="upper center", fontsize=9)
    fig.savefig("espectro_e_constelacao_434MHz.png", dpi=110)

if __name__ == "__main__":
    casos = {"Clock ideal": (0, 0, 0), "50 ppm + jitter de 100 ps": (50, 100e-12, 10e-12)}
    with ThreadPoolExecutor() as ex:
        res = dict(zip(casos, ex.map(lambda c: simula(pino(*c)), casos.values())))
    graficos(res)
