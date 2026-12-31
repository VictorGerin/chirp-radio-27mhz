"""Uso: python3 graficos.py  (gera.py na mesma pasta; precisa de ngspice, numpy e matplotlib)"""
import os, re, subprocess, sys, tempfile
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

net = subprocess.run([sys.executable, "gera.py"], capture_output=True, text=True, check=True).stdout
bloco = net.split("PWL(")[1].split(")")[0]
nums = np.array([float(x) for l in bloco.split("\n") for x in l.lstrip("+ ").split()])
pt, pv = nums[::2], nums[1::2]

with tempfile.TemporaryDirectory() as d:
    arq = os.path.join(d, "w")
    n2 = re.sub(r"^fourier.*$", f"wrdata {arq} v(pino_i) v(tanque) v(saida)", net, flags=re.M)
    subprocess.run(["ngspice", "-b"], input=n2, text=True, capture_output=True)
    m = np.loadtxt(arq if os.path.exists(arq) else arq + ".data")

AZUL, INK, SEC, GRID, BG = "#2a78d6", "#0b0b0b", "#52514e", "#e1e0d9", "#fcfcfb"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#c3c2b7", "axes.facecolor": BG, "figure.facecolor": BG,
    "axes.spines.top": False, "axes.spines.right": False, "xtick.color": SEC, "ytick.color": SEC,
    "axes.labelcolor": SEC, "axes.titlecolor": INK, "axes.titlelocation": "left", "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": .7, "axes.axisbelow": True})

def fft(t, v, a, b, dt):
    x = np.interp(a + np.arange(round((b - a) / dt)) * dt, t, v)
    A = 2 * np.abs(np.fft.rfft(x)) / len(x); A[0] /= 2
    return np.fft.rfftfreq(len(x), dt) / 1e6, 20 * np.log10(np.maximum(A, 1e-9))

# FFT em 10 periodos do 1o simbolo, ja em regime (6 a 11 us)
sinais = [("Pino do Arduino (digital)", 1), ("Depois do filtro LC", 3), ("Amplificado, na carga de 50 Ω", 5)]
fig, ax = plt.subplots(3, 2, figsize=(13, 10.5), gridspec_kw={"width_ratios": [1.15, 1]}, layout="constrained")
for i, (nome, c) in enumerate(sinais):
    a, b = ax[i]
    s = (m[:, 0] > 9.5e-6) & (m[:, 0] < 14e-6)
    a.plot(m[s, 0] * 1e6, m[s, c], color=AZUL, lw=1.6)
    a.axvline(11, color=SEC, lw=1, ls="--")
    lo, hi = m[s, c].min(), m[s, c].max(); a.set_ylim(lo - .1*(hi-lo), hi + .25*(hi-lo))
    a.text(11.05, hi + .13*(hi-lo), "troca de fase (90°)", color=SEC, fontsize=9)
    a.set(title=nome + ": tempo", ylabel="Tensão (V)", xlim=(9.5, 14))
    f, A = fft(m[:, 0], m[:, c], 6e-6, 11e-6, 1e-9)
    s = (f > .5) & (f <= 50)
    b.vlines(f[s], -100, np.maximum(A[s], -100), color=AZUL, lw=1.8)
    print(nome)
    for n in range(1, 26, 2):
        j = np.argmin(abs(f - 2 * n)); print(f"  {n:2d}a {2*n:3d} MHz {A[j]:7.1f} dBV {10**(A[j]/20)*1e3:9.3f} mV")
        if n <= 5: b.text(2 * n + .4, A[j] + 2, f"{n}ª: {A[j]:.0f}", color=INK, fontsize=9)
    b.set(title=nome + ": FFT", ylabel="Amplitude (dBV de pico)", ylim=(-100, 22), xlim=(0, 50))
for a, x in zip(ax[2], ("Tempo (µs)", "Frequência (MHz)")): a.set_xlabel(x)
fig.savefig("sinais_e_fft.png", dpi=150)

# Pino ate 450 MHz, direto dos pontos PWL (sem erro do simulador)
f, A = fft(pt, pv, 6e-6, 11e-6, 1e-10)
h = np.arange(1, 226, 2); j = [np.argmin(abs(f - 2 * n)) for n in h]
fig, a = plt.subplots(figsize=(13, 5), layout="constrained")
a.vlines(2 * h, -90, A[j], color=AZUL, lw=2)
k = np.linspace(2, 450, 2000)
a.plot(k, 20 * np.log10(6.3662 / k), color=SEC, lw=1.2, ls="--")
a.text(215, 20 * np.log10(6.3662 / 215) + 4, "limite ideal (borda instantânea): 3,18/n", color=SEC)
z = A[j[108]]; a.annotate(f"217ª harmônica, 434 MHz\n{z:.0f} dBV ({10**(z/20)*1e3:.2f} mV)".replace(".", ","),
    (434, z), (345, -12), color=INK, arrowprops={"arrowstyle": "-", "color": SEC})
a.set(title="Pino do Arduino: harmônicas ímpares até 450 MHz (borda de 5 ns)", xlabel="Frequência (MHz)",
      ylabel="Amplitude (dBV de pico)", ylim=(-90, 15), xlim=(0, 452))
fig.savefig("harmonicas_ate_450MHz.png", dpi=150); print("434 MHz", z, 10**(z/20)*1e3)
