"""Transmissor QPSK em 434 MHz com filtros SAW, amplificadores de banda larga e valores comerciais.
Uso: python3 saw434.py  (rf434.py e tx434.py na mesma pasta)"""
import math, random, re, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from rf434 import W, antena, roda

def saw(n, e, s, f0=433.92e6, bw=1.8e6, perda=2.5):
    """Modelo eletrico de um SAW de 50 ohms: 3 polos, 2,5 dB de perda e fuga direta de ~50 dB."""
    w = 2 * math.pi * f0; fb = bw / f0; X = 50 * fb; L = X / w; C = 1 / (w * X)
    r = X / (4.343 * 4 / (fb * perda)); k = fb / math.sqrt(2) * C
    o = [f"* SAW {n} (modelo equivalente)"]
    for i, (no, c) in enumerate(((e, C - k), (f"w{n}", C - 2 * k), (s, C - k))):
        o += [f"LW{n}{i} {no} wr{n}{i} {L:.7g}", f"RW{n}{i} wr{n}{i} 0 {r:.6g}", f"CW{n}{i} {no} 0 {c:.8g}"]
    return o + [f"CK{n}a {e} w{n} {k:.6g}", f"CK{n}b w{n} {s} {k:.6g}", f"CF{n} {e} {s} 0.01p"]

def amp(n, e, s, r1, r2, re2, area=1):  # s=None: liga direto ao proximo pelo capacitor dele
    """Emissor comum com realimentacao resistiva, ~50 ohms na entrada e na saida."""
    return [f"* Amplificador {n}", f"CI{n} {e} b{n} 100p", f"RB{n}1 vcc b{n} {r1}", f"RB{n}2 b{n} 0 {r2}",
        f"Q{n} c{n} b{n} e{n} NRF {area}", f"RE{n}1 e{n} f{n} 2.2", f"RE{n}2 f{n} 0 {re2}", f"CE{n} f{n} 0 1n",
        f"LC{n} c{n} vcc 220n", f"RF{n} c{n} g{n} 470", f"CR{n} g{n} b{n} 100p"] + ([f"CO{n} c{n} {s} 100p"] if s else [])

def circuito(fonte, controle, carga="50 ohms"):
    if carga == "12cm+casador":
        a = ["CM ent 0 10p", "LM ent am 62n", f"RM am ax {W*62e-9/100:.4g}"] + \
            [l.replace(" ent ", " ax ", 1) for l in antena("12cm")[0]]
    elif carga == "12cm+ajustavel":                      # casador com trimmers CV1 e CV2, ja ajustados
        a = ["CM ent 0 3.3p", "CV1 ent 0 7.77p", "LM ent am 82n", f"RM am ay {W*82e-9/100:.4g}", "CV2 ay ax 6.04p", "RDX ax 0 1meg"] + \
            [l.replace(" ent ", " ax ", 1) for l in antena("12cm")[0]]
    else: a = antena(carga)[0]
    s = ["* Transmissor 434 MHz: SAW + banda larga", fonte, "RPINO pino_i pino 25", "VCC vcc 0 5",
         ".model NRF NPN(IS=0.4f BF=100 VAF=60 IKF=0.15 CJE=1.2p CJC=0.45p TF=22p RB=8 RC=2 RE=0.3)", "CP pino n1 10p"]
    s += saw(1, "n1", "n2") + amp(1, "n2", None, "2.2k", "1.2k", 100) + amp(2, "c1", "n4", "2.2k", "1.2k", 100)
    s += saw(2, "n4", "n5") + amp(3, "n5", "n6", "2.2k", "1.2k", 100) + \
         ["* Atenuador de ~10 dB", "RP1 n6 0 100", "RP2 n6 n7 68", "RP3 n7 0 100"] + amp(4, "n7", None, "2.2k", "1.2k", 100)
    s += amp(5, "c4", "p1", 680, 390, 27, 4)
    s += ["* Passa-baixa", "CL1 p1 0 5.6p", "LL p1 pb 15n", "CL2 pb 0 5.6p", "RDC pb 0 100k", "* Passa-faixa final",
          "LS pb x1 100n", f"RLS x1 x2 {W*100e-9/100:.4g}", "CS x2 saida 1.3p", "LP saida x3 2n", f"RLP x3 0 {W*2e-9/100:.4g}",
          "CP2 saida 0 68p", "* Cabo e antena", "RCAB saida cab1 1m", "TCABO cab1 0 cab2 0 Z0=50 TD=5.003n", "VE cab2 ent 0"] + a
    return "\n".join(s + [".options method=trap reltol=1e-4", ".control", controle, ".endc", ".end"])

def tolerancia(net, tol, rng):
    """Sorteia R (1%), L e C (tol); nao mexe nos SAW, na antena nem no modelo do transistor."""
    def f(l):
        m = re.match(r"((?:CI|CO|CR|CE|CL|CS|CP|CM|LC|LL|LS|LP|LM|RB|RE|RF|RP)\w*) (\S+) (\S+) ([\d.]+)(\w*)$", l)
        if not m or m[1] in ("RPINO",): return l
        t = .01 if m[1][0] == "R" else tol
        return f"{m[1]} {m[2]} {m[3]} {float(m[4]) * (1 + rng.uniform(-t, t)):.6g}{m[5]}"
    return "\n".join(map(f, net.split("\n")))

def ganho(net_mod=lambda n: n, f=(434e6,), no="saida", carga="50 ohms"):
    lin = f"ac lin {len(f)} {f[0]} {f[-1]}"
    m, _ = roda(net_mod(circuito("VPIN pino_i 0 DC 2.5 AC 1", f"op\n{lin}\nwrdata @@ vm({no})", carga)), 0)
    return 20 * np.log10(np.atleast_2d(m)[:, 1])

ETAPAS = [("1. Pino do Arduino (2 MHz)", "pino_i", 0, 1, "V"), ("2. Depois do 1º SAW", "n2", 0, 1e6, "µV"),
    ("3. Depois de 2 amplificadores", "n4", 0, 1e3, "mV"), ("4. Depois do 2º SAW", "n5", 0, 1e3, "mV"),
    ("5. Depois do 4º amplificador", "c4", 5, 1e3, "mV"), ("6. Amplificador de potência + passa-baixa", "pb", 0, 1, "V"),
    ("7. Saída, depois do passa-faixa final", "saida", 0, 1, "V")]

def simula(caso):
    clk, carga, tol = caso
    from tx434 import FIM, pino
    pwl = "\n+ ".join(f"{t:.15e} {v}" for t, v in pino(*clk))
    vs = " ".join(f"v({e[1]})" for e in ETAPAS) + (" v(rad)" if carga != "50 ohms" else " v(ent)") + " i(ve) v(ent)"
    net = circuito(f"VPIN pino_i 0 PWL(\n+ {pwl} )", f"save {vs}\ntran 20p {FIM} 0 20p\nwrite @@ {vs}", carga)
    if tol: net = tolerancia(net, tol, random.Random(7))
    for td in ("5.003n", "5.0071n", "4.9937n", "5.0113n"):   # o ngspice as vezes aborta com um atraso e nao com outro
        m, err = _roda_tran(net.replace("TD=5.003n", "TD=" + td))
        if m[-1, 0] > FIM * .999: return m
        print("aviso: repetindo", carga, td, "parou em %.2f us" % (m[-1, 0] * 1e6), err[-250:].strip())
    raise SystemExit("simulacao abortou")

def _roda_tran(net):
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run(["ngspice", "-b"], input=net.replace("@@", d + "/r"), text=True, capture_output=True)
        if "failed" in r.stderr: print("aviso: ponto DC dificil")
        m = np.frombuffer(open(d + "/r", "rb").read().split(b"Binary:\n", 1)[1], float).reshape(-1, 11)
    return m, r.stderr

if __name__ == "__main__":
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from tx434 import ATRASOS, FIM, T0, fft, iq, reamostra
    print("ganho em 434 MHz: %.1f dB" % ganho()[0]); g0 = ganho()[0]; TOL = {}
    for tol in (.02, .05, .10):
        rng = random.Random(3); sem = [random.Random(rng.random()) for _ in range(200)]
        with ThreadPoolExecutor() as ex: d = np.array(list(ex.map(lambda q: ganho(lambda n: tolerancia(n, tol, q))[0], sem))) - g0
        TOL[tol] = d; print("tolerancia %.0f%%: mediana %.2f dB, p5 %.2f, pior %.2f" % (100 * tol, np.median(d), np.percentile(d, 5), d.min()))
    casos = {"Clock ideal, 50 Ω": ((0, 0, 0), "50 ohms", 0), "50 ppm + jitter": ((50, 100e-12, 10e-12), "50 ohms", 0),
             "antena": ((0, 0, 0), "12cm+casador", 0), "Componentes com ±5%": ((0, 0, 0), "50 ohms", .05)}
    with ThreadPoolExecutor(2) as ex: res = dict(zip(casos, ex.map(simula, casos.values())))
    AZUL, LAR, AQUA, INK, SEC, BG = "#257de0", "#f47230", "#00b894", "#0b0b0b", "#52514e", "white"
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#c3c2b7", "axes.facecolor": BG, "figure.facecolor": BG, "savefig.transparent": False,
        "axes.spines.top": False, "axes.spines.right": False, "xtick.color": SEC, "ytick.color": SEC,
        "axes.labelcolor": SEC, "axes.titlecolor": INK, "axes.titlelocation": "left", "axes.grid": True,
        "grid.color": "#e1e0d9", "grid.linewidth": .7, "axes.axisbelow": True})
    m = res["Clock ideal, 50 Ω"]
    fig, ax = plt.subplots(7, 3, figsize=(17, 22), gridspec_kw={"width_ratios": [1.1, .9, 1.2]}, layout="constrained")
    for c0, ((a, b, c), (nome, no, dc, k, un)) in enumerate(zip(ax, ETAPAS), 1):
        t, x = reamostra(m, c0, 4.9e-6, 8.5e-6); x = (x - dc) * k
        a.plot(t * 1e6, x, color=AZUL, lw=1.4 if c0 == 1 else .5); lo, hi = x.min(), x.max(); a.set_ylim(lo - .1*(hi-lo), hi + .28*(hi-lo))
        a.axvline(6, color=SEC, lw=1, ls="--"); a.text(6.05, hi + .13*(hi-lo), "troca de fase no pino", color=SEC, fontsize=9)
        a.set(title=nome, ylabel=f"Tensão ({un})", xlim=(4.9, 8.5))
        s = (t > 5.5e-6) & (t < 5.512e-6); b.plot((t[s] - 5.5e-6) * 1e9, x[s], color=AZUL, lw=1.8); b.set(title="Zoom de 12 ns", xlim=(0, 12))
        if c0 == 1: b.set_ylim(-.5, 5.5)
        f, A = fft(m, c0, 3.4e-6, 5.9e-6); s = (f > 1) & (f <= 1000) & (A > -160); c.vlines(f[s], -160, A[s], color=AZUL, lw=1.2)
        g = lambda q: A[np.argmin(abs(f - q))]
        c.plot(434, g(434), "o", color=LAR, ms=7); c.annotate(f"434 MHz: {g(434):.0f} dBV", (434, g(434)), (470, min(g(434) + 12, 14)), color=INK)
        if c0 >= 5: c.text(868, max(g(868), -150) + 6, f"868 MHz: {g(868):.0f}", ha="center", color=INK)
        c.set(title="FFT", ylabel="dBV de pico", ylim=(-160, 25), xlim=(0, 1000))
        print(nome, "434: %.1f  430: %.1f  438: %.1f  868: %.1f dBV" % tuple(map(g, (434, 430, 438, 868))))
    for a, x in zip(ax[-1], ("Tempo (µs)", "Tempo (ns)", "Frequência (MHz)")): a.set_xlabel(x)
    fig.savefig("cadeia_SAW_434MHz.png", dpi=110, facecolor="white", transparent=False)

    fig, ax = plt.subplots(1, 3, figsize=(17, 5.6), layout="constrained")
    a = ax[0]; f, A = fft(m, 7, 3.4e-6, 5.9e-6); s = abs(f - 434) < 21; a.vlines(f[s], -140, np.maximum(A[s], -140), color=AZUL, lw=3)
    for q in (430, 434, 438): v = A[np.argmin(abs(f - q))]; a.text(q, v + 2, f"{v:.0f}", ha="center", color=INK)
    a.vlines(434, -140, A[np.argmin(abs(f - 434))], color=LAR, lw=4)
    a.set(title="Saída: FFT perto de 434 MHz", xlabel="Frequência (MHz)", ylabel="dBV de pico", ylim=(-140, 12), xlim=(414, 454))
    c = ax[1]
    for (nome, cor, mk) in (("Clock ideal, 50 Ω", AZUL, "o"), ("50 ppm + jitter", LAR, "s"), ("Componentes com ±5%", AQUA, "^")):
        t, z = iq(res[nome]); v = np.array([z[np.argmin(abs(t - (T0 + 5e-6*(k+1) - .1e-6)))] for k in range(4)])
        if "ppm" in nome: v = v * np.exp(2j*np.pi*434e6*50e-6*(5e-6*(np.arange(4)+1) - .1e-6))
        if nome[0] == "C" and "ideal" in nome: base = v
        e = np.degrees(np.angle(v / base)); print(nome, "modulo", np.round(abs(v), 2), "erro", np.round(e, 1), "passos", np.round(np.degrees(np.angle(v[1:]/v[:-1])), 1))
        c.plot(v.real, v.imag, mk, color=cor, ms=11, mec=BG, mew=2, label=nome + (" (freq. corrigida)" if "ppm" in nome else ""))
    for k, u in enumerate(base): c.text(u.real*.6, u.imag*.6, f"{ATRASOS[k]} clocks", ha="center", va="center", color=SEC)
    c.set(title="Constelação na saída", xlabel="I (V)", ylabel="Q (V)", xlim=(-2, 2), ylim=(-1.5, 2.3), aspect="equal"); c.legend(frameon=False, loc="upper center", fontsize=9)
    a = ax[2]; velho = {"±2%": -20.2, "±5%": -33.8}; novo = {"±2%": np.median(TOL[.02]), "±5%": np.median(TOL[.05])}
    x = np.arange(2)
    for dx, dd, cor, n in ((-.18, velho, LAR, "5 LCs sintonizados"), (.18, novo, AZUL, "Com SAW")):
        a.bar(x + dx, [-v for v in dd.values()], .33, color=cor, label=n)
        for q, v in zip(x + dx, dd.values()): a.text(q, -v + .5, f"{-v:.1f} dB".replace(".", ","), ha="center", color=INK)
    a.set_xticks(x, ["Tolerância de ±2%", "Tolerância de ±5%"]); a.grid(axis="x", visible=False)
    a.set(title="Perda típica de ganho por tolerância", ylabel="Perda (dB)", ylim=(0, 42)); a.legend(frameon=False, loc="upper left")
    fig.savefig("resultado_SAW_434MHz.png", dpi=110, facecolor="white", transparent=False)
    for nome, R in (("Clock ideal, 50 Ω", 50), ("Componentes com ±5%", 50), ("antena", 13)):
        q = res[nome]; T = lambda c: 2*np.mean((lambda t: np.interp(t, q[:,0], q[:,c])*np.exp(-2j*np.pi*434e6*t))(3.4e-6 + np.arange(25000)*1e-10))
        v, i = T(10), T(9); print(nome, "potencia na carga %.2f mW" % (abs(T(8))**2/2/R*1e3), "| refletida %.1f%%" % (100*abs((v-50*i)/(v+50*i))**2))
