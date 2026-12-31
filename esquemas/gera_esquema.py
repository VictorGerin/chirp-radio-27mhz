"""Desenha esquema.png. Uso: python gera_esquema.py      precisa de: pip install schemdraw pillow"""
import os
import matplotlib
matplotlib.use("Agg")
import schemdraw
import schemdraw.elements as e
from PIL import Image
schemdraw.use("matplotlib")
ARQ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "esquema.png")
AZ, SEC = "#257de0", "#52514e"
C, R, I = e.Capacitor, e.Resistor, e.Inductor2
d = schemdraw.Drawing(show=False)
d.config(fontsize=11, lw=1.4, bgcolor="white", font="DejaVu Sans")


def L(*p):
    for a, b in zip(p, p[1:]):
        d.add(e.Line().at(a).to(b))


def T(x, y, t, s=11, al="center", c="black"): d.add(e.Label().at((x, y)).label(t, fontsize=s, halign=al, color=c))
def K(k, a, b, t, loc="top"): d.add(k().at(a).to(b).label(t, loc=loc))
def G(p): d.add(e.Ground().at(p))
def D(p): d.add(e.Dot().at(p))
def sh(x, y, t, k=C): K(k, (x, y), (x, y - 2.4), t, "bottom"); G((x, y - 2.4)); D((x, y))


def estagio(q, xb, vcc, rc, cc, cv):
    n = d.add(e.BjtNpn(circle=True).theta(0).anchor("base").at((xb, Y)))
    X, yc = n.absanchors["collector"]
    ye = n.absanchors["emitter"][1]
    L((X, ye), (X, Y - 1.4)); G((X, Y - 1.4)); T(X + .75, Y - .15, q, 12, "left")
    L((X, yc), (X, Y + 1.7)); D((X, Y + 1.7))
    K(R, (X, Y + 1.7), (X, Y + 4.1), f"{rc}\n2,2 kΩ", "bottom"); T(X, Y + 4.35, vcc)
    L((X, Y + 1.7), (X + 2.4, Y + 1.7)); sh(X + 2.4, Y + 1.7, f"{cc}\n{cv}")
    return X


def realimenta(xb, X, t):
    D((xb - 1, Y)); L((xb - 1, Y), (xb - 1, Y + 1.7)); K(R, (xb - 1, Y + 1.7), (X, Y + 1.7), t)


T(0, 8.6, "Módulo half duplex de 27,080 MHz, só 3,3 V (monte dois iguais)", 20, "left")
T(0, 6.4, "1. Falar e ouvir, no mesmo ponto", 17, "left", AZ)
Y = 0
L((0, -1.2), (3.4, -1.2), (3.4, 1.2), (0, 1.2), (0, -1.2)); T(1.7, .3, "Blue Pill", 12); T(1.7, -.5, "PA6 fala, PA0 ouve", 10, c=SEC)
T(3.55, .25, "PA6", 11, "left", AZ); L((3.4, 0), (4.6, 0)); K(R, (4.6, 0), (7.4, 0), "R1  100 Ω"); K(C, (7.4, 0), (10, 0), "C1  10 nF"); L((10, 0), (21, 0))
D((14, 0)); K(I, (14, 0), (14, 3.4), ""); T(14.7, 2.2, "L2, ajustável\ncerca de 15 µH\n32 a 36 voltas", 11, "left")
d.add(e.Line().at((14, 3.4)).to((14, 7)).linewidth(4)); T(14.5, 5.4, "Antena telescópica\nde rádio, 30 cm", 12, "left")
D((12, 0)); K(I, (12, 0), (12, -3), "L1  0,22 µH\n5 voltas", "bottom"); D((12, -3)); K(C, (12, -3), (12, -5.2), "C3\n10 nF", "bottom"); G((12, -5.2))
sh(16.4, 0, "C2\n150 pF")
x1 = estagio("Q1", 21, "+3,3 V (F)", "R3", "C4", "330 pF")
xx = x1 + 4.6
L((12, -3), (13.6, -3), (13.6, -6.4), (17, -6.4)); K(R, (17, -6.4), (20.4, -6.4), "R2  100 kΩ"); L((20.4, -6.4), (xx, -6.4), (xx, 1.7)); D((xx, 1.7)); L((x1 + 2.4, 1.7), (xx + .6, 1.7), (xx + .6, 0))
K(C, (xx + .6, 0), (xx + 3.2, 0), "C5  10 nF"); L((xx + 3.2, 0), (xx + 6.2, 0))
x2 = estagio("Q2", xx + 6.2, "+3,3 V", "R5", "C6", "330 pF"); realimenta(xx + 6.2, x2, "R4  220 kΩ")
L((x2 + 2.4, 1.7), (x2 + 6, 1.7)); T(x2 + 6.2, 1.6, "PA0 (ADC)", 11, "left", AZ)

Y = -13
T(0, Y + 5.4, "2. LED de sinal, opcional (continua do pino PA0)", 17, "left", AZ)
T(0, Y + .3, "PA0", 11, "left", AZ); L((0, Y), (1, Y)); K(C, (1, Y), (3.6, Y), "C10  10 nF"); L((3.6, Y), (6.6, Y))
x3 = estagio("Q3", 6.6, "+3,3 V", "R8", "C11", "330 pF"); realimenta(6.6, x3, "R7  100 kΩ")
xa = x3 + 4.4
L((x3 + 2.4, Y + 1.7), (xa, Y + 1.7), (xa, Y)); K(C, (xa, Y), (xa + 2.8, Y), "C12  10 nF"); L((xa + 2.8, Y), (xa + 7, Y)); D((xa + 3.8, Y))
d.add(e.Diode().at((xa + 3.8, Y - 2.4)).to((xa + 3.8, Y)).label("D1\n1N4148", loc="top")); G((xa + 3.8, Y - 2.4))
n = d.add(e.BjtNpn(circle=True).theta(0).anchor("base").at((xa + 7, Y))); X, yc = n.absanchors["collector"]; ye = n.absanchors["emitter"][1]
T(X + .75, Y - .15, "Q4", 12, "left"); K(R, (X, ye), (X, Y - 3), "R9\n47 Ω", "bottom"); G((X, Y - 3)); L((X, yc), (X, Y + 1.4))
d.add(e.LED().at((X, Y + 3.8)).to((X, Y + 1.4)).label("LED\nvermelho", loc="top")); T(X, Y + 4.05, "+3,3 V")

xf = X + 4.5
T(xf, Y + 5.4, "3. Alimentação", 17, "left", AZ)
T(xf, Y + 2.05, "3,3 V da Blue Pill", 11, "left"); L((xf, Y + 1.7), (xf + 5.6, Y + 1.7)); sh(xf + 4.6, Y + 1.7, "C7\n100 nF")
K(R, (xf + 5.6, Y + 1.7), (xf + 8.6, Y + 1.7), "R6  100 Ω"); L((xf + 8.6, Y + 1.7), (xf + 13, Y + 1.7)); sh(xf + 9.2, Y + 1.7, "C8\n100 nF")
D((xf + 11.8, Y + 1.7)); d.add(e.Capacitor(polar=True).at((xf + 11.8, Y + 1.7)).to((xf + 11.8, Y - .7)).label("C9\n100 µF", loc="bottom")); G((xf + 11.8, Y - .7)); T(xf + 13.2, Y + 1.6, "+3,3 V (F)", 11, "left")
T(0, Y - 5, "O PA6 fica sempre ligado. Falando: 9 MHz com a fase mudando (o chirp). Ouvindo: 9 MHz parado, que serve de oscilador do receptor.", 11, "left")
T(0, Y - 5.7, "O terra é a outra metade da antena: quatro fios de 10 cm no terra, ou o cabo USB na base.", 11, "left")
T(0, Y - 6.4, "Q1 a Q4: BC546 com hFE de 200 ou mais. O diodo pode ser um BC546: base e coletor no terra, emissor no fio.", 11, "left", SEC)
d.save(ARQ, dpi=90)
im = Image.open(ARQ).convert("RGBA")
o = Image.new("RGB", (im.width + 80, im.height + 80), "white")
o.paste(im, (40, 40), im)
o.save(ARQ)
print(ARQ, o.size)
