"""Desenha o esquema da versao com SAW (pip install schemdraw pillow)."""
import matplotlib; matplotlib.use("Agg")
import schemdraw, schemdraw.elements as e
from PIL import Image
schemdraw.use("matplotlib")
d = schemdraw.Drawing(show=False); d.config(fontsize=11, lw=1.4, bgcolor="white", font="DejaVu Sans")
AZ = "#257de0"
def L(*p):
    for a, b in zip(p, p[1:]): d.add(e.Line().at(a).to(b))
def dot(p): d.add(e.Dot().at(p))
def gnd(p): d.add(e.Ground().at(p))
def vcc(p): d.add(e.Vdd().at(p).label("5 V"))
def comp(k, a, b, t, loc="top"): d.add(k().at(a).to(b).label(t, loc=loc))
def shunt(k, x, y, t, loc="bottom", h=2.2): comp(k, (x, y), (x, y - h), t, loc); gnd((x, y - h)); dot((x, y))
def txt(x, y, t, s=11, al="left", **k): d.add(e.Label().at((x, y)).label(t, fontsize=s, halign=al, **k))
def porta(p, t, lado): d.add(e.Dot(open=True).at(p).label(t, loc=lado, fontsize=12))
def caixa(x, y, w, t, h=1.5):
    L((x, y - h/2), (x + w, y - h/2), (x + w, y + h/2), (x, y + h/2), (x, y - h/2)); txt(x + w/2 - .1, y + (.22 if "\n" in t else .08), t, 11, "center")
R, C, I = e.Resistor, e.Capacitor, e.Inductor2

# A: visao geral
y = 0; txt(-1, 2.6, "A. Cadeia completa", 14)
d.add(e.SourceSquare().at((0, y - 2.2)).to((0, y)).label("Pino\n2 MHz\n0–5 V", loc="top")); gnd((0, y - 2.2))
comp(R, (0, y), (2.4, y), "25 Ω\n(interna)"); comp(C, (2.4, y), (4.6, y), "10 pF")
x = 4.6
for t, w in (("SAW 1\n433,92 MHz", 2.8), ("Amp 1", 1.9), ("Amp 2", 1.9), ("SAW 2\n433,92 MHz", 2.8), ("Amp 3", 1.9)):
    L((x, y), (x + .5, y)); caixa(x + .5, y, w, t); x += .5 + w
L((x, y), (x + .8, y)); x += .8; shunt(R, x, y, "100 Ω"); comp(R, (x, y), (x + 2.4, y), "68 Ω"); x += 2.4; shunt(R, x, y, "100 Ω"); L((x, y), (x + 1.7, y)); x += 1.7
txt(x - 2.9, y + 1.2, "atenuador de 10 dB", 11, "center", color=AZ)
for t, w in (("Amp 4", 1.9), ("Amp 5\n(potência)", 2.3)): caixa(x, y, w, t); x += w; L((x, y), (x + .5, y)); x += .5
porta((x, y), "S", "right")

# B: amplificador
x, y = 0, -11.5; yo = y + 2.6; yt = y + 5.4
txt(-1, y + 7, "B. Circuito de cada amplificador (Amp 1 a 5)", 14)
porta((x, y), "Entrada", "left"); comp(C, (x, y), (x + 2.5, y), "100 pF"); L((x + 2.5, y), (x + 9, y))
q = d.add(e.BjtNpn(circle=True).at((x + 9, y)).anchor("base").label("Q (NPN de RF)", loc="right")); xc = q.collector[0]
xb = x + 3; comp(R, (xb, yt), (xb, y), "R1", "bottom"); vcc((xb, yt)); dot((xb, y)); comp(R, (xb, y), (xb, y - 2.6), "R2", "bottom"); gnd((xb, y - 2.6))
xf = x + 5; dot((xf, y)); L((xf, y), (xf, yo)); L(q.collector, (xc, yo)); dot((xc, yo))
comp(C, (xf, yo), (xf + 2.2, yo), "100 pF"); comp(R, (xf + 2.2, yo), (xc, yo), "470 Ω")
comp(I, (xc, yo), (xc, yt), "220 nH", "bottom"); vcc((xc, yt)); comp(C, (xc, yo), (xc + 3, yo), "100 pF *"); porta((xc + 3, yo), "Saída", "right")
ye = q.emitter[1]; comp(R, (xc, ye), (xc, ye - 1.9), "2,2 Ω", "top"); yf = ye - 1.9; dot((xc, yf))
comp(R, (xc, yf), (xc, yf - 2.2), "R3", "top"); gnd((xc, yf - 2.2)); L((xc, yf), (xc + 2, yf)); comp(C, (xc + 2, yf), (xc + 2, yf - 2.2), "1 nF", "bottom"); gnd((xc + 2, yf - 2.2))
xt = xc + 6.4; cols = (0, 3, 5.4, 7.8, 10)
for k, linha in enumerate((("", "R1", "R2", "R3", "Corrente"), ("Amp 1 a 4", "2,2 kΩ", "1,2 kΩ", "100 Ω", "9 mA"), ("Amp 5", "680 Ω", "390 Ω", "27 Ω", "32 mA"))):
    for dx, c in zip(cols, linha):
        if c: txt(xt + dx, y + 3.4 - k, c)
d.add(e.Line().at((xt, y + 3)).to((xt + 12, y + 3)).color("#898781"))
txt(xt, y - .6, "* Entre Amp 1 e 2, e entre Amp 4 e 5, um único", 10); txt(xt, y - 1.2, "   capacitor de 100 pF serve de saída e de entrada.", 10)
txt(xt, y - 2.1, "   Amp 5: transistor com área 4 vezes maior no modelo.", 10)

# C: saida
y = -21.5; txt(-1, y + 2.6, "C. Filtros finais, cabo, casador e antena", 14)
porta((-.5, y), "S", "left"); L((-.5, y), (1, y)); shunt(C, 1, y, "5,6 pF"); comp(I, (1, y), (4, y), "15 nH"); shunt(C, 4, y, "5,6 pF")
comp(I, (4, y), (7, y), "100 nH"); comp(C, (7, y), (9.5, y), "1,3 pF"); shunt(I, 9.5, y, "2 nH"); L((9.5, y), (11.7, y)); shunt(C, 11.7, y, "68 pF")
d.add(e.Coax(length=4).at((11.7, y)).to((16.1, y)).label("Cabo de 50 Ω, 1 m", loc="top", ofst=.2))
shunt(C, 16.1, y, "10 pF"); comp(I, (16.1, y), (19.5, y), "62 nH"); comp(I, (19.5, y), (22.1, y), "42,7 nH"); comp(C, (22.1, y), (24.5, y), "1,43 pF")
L((24.5, y), (25.5, y)); comp(R, (25.5, y), (25.5, y - 2.2), "13 Ω\n(irradia)", "bottom"); gnd((25.5, y - 2.2))
for a, b, t in ((.5, 4.9, "passa-baixa"), (5.1, 12.8, "passa-faixa final"), (15.5, 19.1, "casador"), (19.7, 26.1, "antena de 12 cm (modelo, não é peça)")):
    d.add(e.Line().at((a, y - 3.6)).to((b, y - 3.6)).color(AZ).linewidth(2)); txt((a + b) / 2, y - 4.4, t, 11, "center", color=AZ)
arq = "esquema_SAW_434MHz.png"; d.save(arq, dpi=110, transparent=False)
im = Image.open(arq).convert("RGBA"); fundo = Image.new("RGB", (im.width + 60, im.height + 60), "white")   # branco solido, com margem
fundo.paste(im, (30, 30), im); fundo.save(arq)
