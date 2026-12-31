"""Desenha o esquema do transmissor (pip install schemdraw)."""
import matplotlib; matplotlib.use("Agg")
import schemdraw, schemdraw.elements as e
schemdraw.use("matplotlib")
from tx434 import P
n = lambda x: f"{x:g}".replace(".", ",")
d = schemdraw.Drawing(show=False); d.config(fontsize=11, lw=1.4, bgcolor="white", font="DejaVu Sans")
def L(*p):
    for a, b in zip(p, p[1:]): d.add(e.Line().at(a).to(b))
def dot(p): d.add(e.Dot().at(p))
def gnd(p): d.add(e.Ground().at(p))
def vcc(p): d.add(e.Vdd().at(p).label("9 V"))
def comp(k, a, b, t, loc="top", ofst=None): d.add(k().at(a).to(b).label(t, loc=loc, **({"ofst": ofst} if ofst else {})))
def shunt(k, x, y, t, loc="bottom", h=2.2): comp(k, (x, y), (x, y - h), t, loc); gnd((x, y - h)); dot((x, y))
def titulo(x, y, t): d.add(e.Label().at((x, y)).label(t, fontsize=14, halign="left"))
def porta(p, t, lado): d.add(e.Dot(open=True).at(p).label(t, loc=lado, fontsize=12))
R, C, I = e.Resistor, e.Capacitor, e.Inductor2

# A: filtro de entrada
y = 0; titulo(-.5, 2, "A. Pino e passa-faixa de 434 MHz")
d.add(e.SourceSquare().at((0, y - 2.2)).to((0, y)).label("Pino\n2 MHz\n0–5 V", loc="top")); gnd((0, y - 2.2))
comp(R, (0, y), (2.5, y), "25 Ω\n(interna)"); comp(C, (2.5, y), (5, y), f"{n(P['cp'])} pF")
L((5, y), (7, y)); shunt(I, 5, y, "10 nH"); shunt(C, 7, y, f"{n(P['c1'])} pF")
comp(C, (7, y), (10, y), f"{n(P['c12'])} pF"); L((10, y), (12, y)); shunt(I, 10, y, "10 nH"); shunt(C, 12, y, f"{n(P['c2'])} pF")
L((12, y), (14, y)); porta((14, y), "1", "right")

# B: cascode
x, y = 0, -13; titulo(-.5, y + 8.6, "B. Amplificador cascode (3 estágios iguais em série)")
porta((x, y), "1", "left"); comp(C, (x, y), (x + 2.5, y), f"{n(P['ci'])} pF"); L((x + 2.5, y), (x + 6.2, y))
q1 = d.add(e.BjtNpn(circle=True).at((x + 6.2, y)).anchor("base").label("QA", loc="right")); xc = q1.collector[0]
q2 = d.add(e.BjtNpn(circle=True).at((x + 6.2, y + 3)).anchor("base").label("QB", loc="right"))
L(q1.collector, q2.emitter)
xb = x + 4.2; yt = y + 7
comp(R, (xb, yt), (xb, y + 3), "3,9 kΩ", "bottom"); vcc((xb, yt)); dot((xb, y + 3)); L((xb, y + 3), (x + 6.2, y + 3))
xd = x + 1.2; L((xb, y + 3), (xd, y + 3)); shunt(C, xd, y + 3, "1 nF", "top", 1.6)
# divisor: desvia pela esquerda, abaixo da base
xz = x - 3.2; L((xd, y + 3), (xz, y + 3)); comp(R, (xz, y + 3), (xz, y - 2), "1,8 kΩ", "top"); dot((xz, y - 2))
comp(R, (xz, y - 2), (xz, y - 4.6), "1,5 kΩ", "top"); gnd((xz, y - 4.6))
L((xz, y - 2), (x + 1, y - 2)); shunt(C, x + .2, y - 2, "1 nF", "bottom", 2.6)
L((x + 1, y - 2), (x + 3.4, y - 2)); comp(R, (x + 3.4, y - 2), (x + 3.4, y), "2,2 kΩ", "bottom"); dot((x + 3.4, y))
ye = q1.emitter[1]; comp(R, (xc, ye), (xc, ye - 2), f"{n(P['re'])} Ω", "top"); yf = ye - 2
dot((xc, yf)); comp(R, (xc, yf), (xc, yf - 2.2), "270 Ω", "top"); gnd((xc, yf - 2.2))
L((xc, yf), (xc + 2, yf)); comp(C, (xc + 2, yf), (xc + 2, yf - 2.2), "1 nF", "bottom"); gnd((xc + 2, yf - 2.2))
yo = q2.collector[1]; L((xc, yo), (xc, y + 4.6)); yo = y + 4.6; dot((xc, yo))
comp(I, (xc, yo), (xc, yt), "10 nH", "bottom"); vcc((xc, yt)); L((xc, yo), (xc + 4, yo)); porta((xc + 4, yo), "2", "right")
shunt(C, xc + 2, yo, "CT", "bottom")
d.add(e.Label().at((xc + 4, y + .2)).label(f"CT: {n(P['ct1'])} pF (1º)\n      {n(P['ct2'])} pF (2º)\n      {n(P['ct3'])} pF (3º)\nLiga ao próximo\nestágio por 0,3 pF", halign="left"))

# C: potencia
x = 19; titulo(x - .5, y + 8.6, "C. Amplificador de potência (classe A)")
porta((x, y), "2", "left"); comp(C, (x, y), (x + 2.5, y), f"{n(P['ci4'])} pF"); L((x + 2.5, y), (x + 5.6, y))
q = d.add(e.BjtNpn(circle=True).at((x + 5.6, y)).anchor("base").label("Q4\n(área ×4)", loc="right")); xq = q.collector[0]
xm = x + 3.6; dot((xm, y)); comp(R, (xm, y + 2.4), (xm, y), "330 Ω", "bottom"); dot((xm, y + 2.4))
comp(R, (xm, yt), (xm, y + 2.4), "2,2 kΩ", "bottom"); vcc((xm, yt))
L((xm, y + 2.4), (x - .2, y + 2.4)); shunt(C, x + .4, y + 2.4, "1 nF", "bottom", 1.5)
L((x - .2, y + 2.4), (x - .8, y + 2.4), (x - .8, y - 1.2)); comp(R, (x - .8, y - 1.2), (x - .8, y - 3.6), "680 Ω", "bottom"); gnd((x - .8, y - 3.6))
ye = q.emitter[1]; comp(R, (xq, ye), (xq, ye - 2), "4,7 Ω", "top"); yf = ye - 2; dot((xq, yf))
comp(R, (xq, yf), (xq, yf - 2.2), "33 Ω", "top"); gnd((xq, yf - 2.2)); L((xq, yf), (xq + 2, yf)); comp(C, (xq + 2, yf), (xq + 2, yf - 2.2), "1 nF", "bottom"); gnd((xq + 2, yf - 2.2))
L(q.collector, (xq, yo)); dot((xq, yo)); comp(I, (xq, yo), (xq, yt), "220 nH", "bottom"); vcc((xq, yt))
comp(C, (xq, yo), (xq + 3.2, yo), "100 pF"); porta((xq + 3.2, yo), "3", "right")

# D: saida
y = -24; titulo(-3.5, y + 2.6, "D. Passa-baixa, passa-faixa final, cabo, casador e antena")
porta((-3, y), "3", "left"); L((-3, y), (-1.5, y)); shunt(C, -1.5, y, "5,6 pF"); comp(I, (-1.5, y), (1.5, y), "15 nH"); shunt(C, 1.5, y, "5,6 pF")
comp(I, (1.5, y), (4.5, y), "100 nH"); comp(C, (4.5, y), (7, y), "1,34 pF"); shunt(I, 7, y, "2 nH"); L((7, y), (9.2, y)); shunt(C, 9.2, y, "67,2 pF")
d.add(e.Coax(length=4).at((9.2, y)).to((13.6, y)).label("Cabo de 50 Ω, 1 m", loc="top", ofst=.2))
shunt(C, 13.6, y, "11,4 pF"); comp(I, (13.6, y), (17, y), "59,7 nH"); comp(I, (17, y), (19.6, y), "42,7 nH"); comp(C, (19.6, y), (22, y), "1,43 pF")
L((22, y), (23, y)); comp(R, (23, y), (23, y - 2.2), "13 Ω\n(irradia)", "bottom"); gnd((23, y - 2.2))
for a, b, t in ((-2, 2.4, "passa-baixa"), (2.6, 10.3, "passa-faixa final"), (13, 16.6, "casador"), (17.2, 23.6, "modelo da antena de 12 cm")):
    d.add(e.Line().at((a, y - 4.1)).to((b, y - 4.1)).color("#257de0").linewidth(2)); d.add(e.Label().at(((a + b) / 2, y - 4.9)).label(t, color="#257de0"))
d.save("esquema_transmissor_434MHz.png", dpi=110); d.save("esquema_transmissor_434MHz.svg")
