"""Antena, reflexoes e casador de impedancia em 434 MHz.
Uso: python3 antena434.py  (rf434.py e tx434.py na mesma pasta)"""
import subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rf434 import antena, circuito
from tx434 import P, pino, fft

CASOS = [("50 ohms", "Carga ideal de 50 Ω", 50), ("17cm", "Antena de 17 cm (¼ de onda)", 36),
         ("12cm", "Antena curta de 12 cm", 13), ("12cm+casador", "Antena de 12 cm + casador", 13)]

def ngspice(net, n):
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run(["ngspice", "-b"], input=net.replace("@@", d + "/r"), text=True, capture_output=True)
        try: b = open(d + "/r", "rb").read()
        except FileNotFoundError: raise SystemExit(r.stdout[-1500:] + r.stderr[-1500:])
    if "stepping failed" in r.stderr + r.stdout: print("aviso: ponto DC dificil")
    return np.frombuffer(b.split(b"Binary:\n", 1)[1], float).reshape(-1, n)

def cadeia(tipo):
    """Transmissor completo ligado a antena: potencia entregue em 434 MHz."""
    pwl = "\n+ ".join(f"{t:.15e} {v}" for t, v in pino(0, 0, 0) if t < 6e-6)
    m = ngspice(circuito({**P, "antena": tipo}, f"VPIN pino_i 0 PWL(\n+ {pwl} )",
        f"save v(ent) v({antena(tipo)[1]}) i(ve) v(saida)\ntran 20p 5.6u 0 20p\nwrite @@ v(ent) v({antena(tipo)[1]}) i(ve)"), 4)
    if m[-1, 0] < 5.55e-6: raise SystemExit(f"simulacao abortou em {m[-1, 0]:.3g} s ({tipo})")
    return m

def tom(m, c, a=3e-6, b=5.5e-6):
    t = a + np.arange(round((b - a) / 1e-10)) * 1e-10
    return 2 * np.mean(np.interp(t, m[:, 0], m[:, c]) * np.exp(-2j * np.pi * 434e6 * t))

def gama(tipo):
    """|reflexao| no fim do cabo em funcao da frequencia (analise AC)."""
    net = "\n".join(["* gama", "V1 g 0 AC 2", "R1 g ent 50"] + antena(tipo)[0] +
        ["RX ent 0 1G", ".control", "ac lin 401 334e6 534e6", "write @@ v(ent)", ".endc", ".end"])
    m = ngspice(net, 4); return m[:, 0] / 1e6, m[:, 2] + 1j * m[:, 3] - 1

def eco(tipo):
    """Pulso de 200 ns de 434 MHz em 40 m de cabo (200 ns de ida)."""
    net = "\n".join(["* eco", "B1 g 0 V=(time<200n)?2*sin(2*pi*434e6*time)*sin(pi*time/200n)^2:0", "R1 g ini 50",
        "T1 ini 0 ent 0 Z0=50 TD=200n"] + antena(tipo)[0] +
        [".control", "tran 50p 700n 0 50p", "write @@ v(ini)", ".endc", ".end"])
    m = ngspice(net, 2); return m[:, 0] * 1e9, m[:, 1]

if __name__ == "__main__":
    AZUL, LAR, AQUA, INK, SEC, BG = "#257de0", "#f47230", "#00b894", "#0b0b0b", "#52514e", "#fcfcfb"
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#c3c2b7", "axes.facecolor": BG, "figure.facecolor": BG,
        "axes.spines.top": False, "axes.spines.right": False, "xtick.color": SEC, "ytick.color": SEC,
        "axes.labelcolor": SEC, "axes.titlecolor": INK, "axes.titlelocation": "left", "axes.grid": True,
        "grid.color": "#e1e0d9", "grid.linewidth": .7, "axes.axisbelow": True})
    with ThreadPoolExecutor() as ex: sims = list(ex.map(lambda c: cadeia(c[0]), CASOS))
    pot = []
    for (tipo, nome, R), m in zip(CASOS, sims):
        v, r, i = tom(m, 1), tom(m, 2), tom(m, 3)
        inc, ref = abs((v + 50 * i) / 2)**2 / 100e-3, abs((v - 50 * i) / 2)**2 / 100e-3
        irr = abs(r)**2 / 2 / R * 1e3; pot.append(irr)
        f, A = fft(m, 2, 3e-6, 5.5e-6); g = lambda q: A[np.argmin(abs(f - q))]
        print(f"{nome}: Z={v/i:.1f} | ida {inc:.2f} mW, volta {ref:.2f} mW ({100*ref/inc:.1f}%), na antena {irr:.2f} mW | "
              f"868: {g(868)-g(434):.0f} dBc, 438: {g(438)-g(434):.0f} dBc")

    fig = plt.figure(figsize=(16, 9.5), layout="constrained"); cima, baixo = fig.subfigures(2, 1); a, ab = cima.subplots(1, 2); ecos = baixo.subplots(1, 3, sharey=True)
    cores = [None, AZUL, LAR, AQUA]
    for (tipo, nome, _), cor in list(zip(CASOS, cores))[1:]:
        f, G = gama(tipo); y = 100 * abs(G)**2; a.plot(f, y, color=cor, lw=2, label=nome)
        print(nome, "refletido em 434: %.1f%%" % y[np.argmin(abs(f - 434))], "faixa <10%%: %s" % (f[y < 10][[0, -1]] if (y < 10).any() else "-"))
    a.axvline(434, color=SEC, lw=1, ls="--"); a.text(436, 103, "434 MHz", color=SEC)
    a.set(title="Potência refletida pela antena", xlabel="Frequência (MHz)", ylabel="Refletida (%)", ylim=(0, 142), yticks=range(0, 101, 20), xlim=(334, 534)); a.legend(frameon=False, loc="upper left")
    a = ab; a.barh([c[1] for c in CASOS][::-1], pot[::-1], color=AZUL, height=.55); a.grid(axis="y", visible=False)
    for k, v in enumerate(pot[::-1]): a.text(v + .15, k, f"{v:.1f} mW".replace(".", ","), va="center", color=INK)
    a.set(title="Transmissor completo: potência que chega à antena", xlabel="mW em 434 MHz", xlim=(0, max(pot) * 1.18))
    ref_ini = None
    for k, (tipo, nome, _) in enumerate(CASOS[1:]):
        a = ecos[k]; t, x = eco(tipo); a.plot(t, x, color=AZUL, lw=.6)
        e = abs(x[t > 390]).max(); print(nome, "eco %.2f V" % e)
        a.text(110, 1.08, "pulso enviado", ha="center", color=SEC); a.text(500, e + .08, f"eco: {e:.2f} V".replace(".", ","), ha="center", color=INK)
        a.set(title=f"Eco no cabo de 40 m: {nome[0].lower() + nome[1:]}", xlabel="Tempo (ns)", ylim=(-1.2, 1.25), xlim=(0, 700))
    ecos[0].set_ylabel("Tensão no início do cabo (V)")
    fig.savefig("antena_e_casamento.png", dpi=110)
