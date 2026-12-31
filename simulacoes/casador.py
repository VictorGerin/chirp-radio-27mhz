"""Casador ajustavel (2 trimmers) em 434 MHz: mapa, processo de ajuste e verificacao no ngspice."""
import re, math
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import saw434
from rf434 import W, antena, roda
LS, CF, CMIN, CMAX = 82e-9, 3.3e-12, .8, 10.0          # indutor fixo, C fixo em paralelo, faixa dos trimmers (pF)
RS = W * LS / 100
def refl(za, cp, cs, w=W):
    """Fracao refletida. cp = trimmer em paralelo, cs = trimmer em serie (pF)."""
    z = za + RS * w / W + 1j * (w * LS - 1 / (w * cs * 1e-12)); z = 1 / (1 / z + 1j * w * (CF + cp * 1e-12))
    return abs((z - 50) / (z + 50))**2
def ajusta(za, cp, cs, voltas=6):
    """Como na bancada: gira um trimmer ate o minimo, depois o outro, e repete."""
    g = np.linspace(CMIN, CMAX, 1841); cam = [(cp, cs, refl(za, cp, cs))]
    for _ in range(voltas):
        cs = g[refl(za, cp, g).argmin()]; cam.append((cp, cs, refl(za, cp, cs)))
        cp = g[refl(za, g, cs).argmin()]; cam.append((cp, cs, refl(za, cp, cs)))
    return cam
CASOS = [("Antena de 12 cm (nominal)", 13 - 139.9j), ("Mão ou metal por perto", 20 - 115j), ("Fio cortado em 11 cm", 11 - 163j),
         ("Plano de terra pequeno", 9.5 - 150j), ("Antena de 17 cm", 36 + 21.2j)]
if __name__ == "__main__":
    nom = ajusta(CASOS[0][1], 2.5, 3, 30); print("RS", RS)
    for k, p in enumerate(nom[:14]): print(k, "paralelo %.2f serie %.2f refletido %.2f%%" % (p[0], p[1], 100 * p[2]))
    cp0, cs0, _ = nom[-1]; print("nominal", nom[-1]); res = []
    for n, za in CASOS:
        a, f = refl(za, cp0, cs0), ajusta(za, cp0, cs0, 60)[-1]; res.append((n, 100 * a, 100 * f[2]))
        print(n, za, "sem casador %.0f%% | sem reajuste %.1f%% | reajustado %.2f%% com paralelo %.2f serie %.2f | perda no indutor %.0f%%" % (100 * abs((za-50)/(za+50))**2, 100*a, 100*f[2], f[0], f[1], 100 * RS / (RS + za.real)))
    for d in (.1, .25, .5): print("erro de %.2f pF: serie %.1f%% paralelo %.1f%%" % (d, 100*max(refl(CASOS[0][1], cp0, cs0+s*d) for s in (1,-1)), 100*max(refl(CASOS[0][1], cp0+s*d, cs0) for s in (1,-1))))
    # conferencia no circuito completo
    orig = saw434.antena
    AJ = [f"CM ent 0 {CF*1e12:.4g}p", f"CV1 ent 0 {cp0:.4g}p", "LM ent am 82n", f"RM am ay {RS:.4g}", f"CV2 ay ax {cs0:.4g}p", "RDX ax 0 1meg"] + [l.replace(" ent ", " ax ", 1) for l in orig("12cm")[0]]
    saw434.antena = lambda t, q=100: (AJ, "rad") if t == "aj" else orig(t, q)
    for t in ("12cm", "aj", "12cm+casador"):
        m, r = roda(saw434.circuito("VPIN pino_i 0 DC 2.5 AC 1", "op\nac lin 1 434e6 434e6\nwrdata @@ vm(rad) vr(ent) vi(ent) vr(ve#branch) vi(ve#branch)".replace("vr(ve#branch) vi(ve#branch)", "real(i(ve)) imag(i(ve))"), t), 0); m = m[1::2] if m.ndim == 1 else m[0][1::2]
        v, i = m[1] + 1j*m[2], m[3] + 1j*m[4]; print(t, "ngspice: Z=%.1f%+.1fj refletido %.2f%% P rel. na antena %.2f mW" % ((v/i).real, (v/i).imag, 100*abs((v-50*i)/(v+50*i))**2, m[0]**2/2/13*(1.095e-3)**2*1e3))

    AZUL, LAR, INK, SEC = "#257de0", "#f47230", "#0b0b0b", "#52514e"
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#c3c2b7", "xtick.color": SEC, "ytick.color": SEC, "axes.labelcolor": SEC, "axes.titlecolor": INK,
        "axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False, "grid.color": "#e1e0d9", "axes.axisbelow": True, "figure.facecolor": "white"})
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(18, 5.8), layout="constrained", gridspec_kw={"width_ratios": [1.1, .9, 1.25]})
    g = np.linspace(CMIN, CMAX, 300); X, Y = np.meshgrid(g, g); Z = 100 * refl(CASOS[0][1], X, Y)
    from matplotlib.colors import LinearSegmentedColormap
    im = a.pcolormesh(X, Y, Z, cmap=LinearSegmentedColormap.from_list("az", ["#0d366b", "#257de0", "#cde2fb", "#f6faff"]), vmin=0, vmax=100, shading="auto", rasterized=True)
    fig.colorbar(im, ax=a, label="Potência refletida (%)"); q = np.array(nom[:13]); a.plot(q[:, 0], q[:, 1], "-o", color=LAR, ms=5, lw=2)
    a.text(q[0, 0], q[0, 1] - .55, "início", color=INK, ha="center"); a.text(cp0 + .25, cs0 - .15, "casado", color="white")
    a.set(title="Mapa do ajuste (antena de 12 cm)", xlabel="Trimmer em paralelo, CV1 (pF)", ylabel="Trimmer em série, CV2 (pF)")
    q = q[:8]; b.plot(range(len(q)), 100 * q[:, 2], "-o", color=AZUL, lw=2, ms=6); b.grid(True)
    for k in (0, 1, 2, 3, 4): b.text(k + .1, 100 * q[k, 2] + 2, f"{100*q[k,2]:.1f}%".replace(".", ","), color=INK)
    b.set(title="Refletida a cada giro (alternando CV2 e CV1)", xlabel="Número do ajuste", ylabel="Potência refletida (%)", ylim=(-2, 100), xlim=(-.4, 7.4))
    y = np.arange(len(res))[::-1]; c.grid(axis="x")
    c.barh(y + .19, [r[1] for r in res], .35, color=LAR, label="Trimmers parados no valor nominal"); c.barh(y - .19, [r[2] for r in res], .35, color=AZUL, label="Depois de reajustar")
    for k, r in zip(y, res):
        for dy, v in ((.19, r[1]), (-.19, r[2])): c.text(v + 1, k + dy, f"{v:.1f}%".replace(".", ","), va="center", color=INK)
    c.set_yticks(y, [r[0] for r in res]); c.set(title="Se a antena mudar", xlabel="Potência refletida (%)", xlim=(0, 112), ylim=(-.6, 5.6)); c.legend(frameon=False, loc="upper right")
    fig.savefig("casador_ajustavel.png", dpi=110, facecolor="white")
