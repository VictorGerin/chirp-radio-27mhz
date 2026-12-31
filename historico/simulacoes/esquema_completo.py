"""Esquema completo da versao com SAW, sem blocos resumidos (pip install schemdraw pillow)."""
import matplotlib; matplotlib.use("Agg")
import schemdraw, schemdraw.elements as e
from PIL import Image
schemdraw.use("matplotlib")
d = schemdraw.Drawing(show=False); d.config(fontsize=11, lw=1.4, bgcolor="white", font="DejaVu Sans")
AZ = "#257de0"; R, C, I = e.Resistor, e.Capacitor, e.Inductor2; cont = {}
def L(*p, **k):
    for a, b in zip(p, p[1:]):
        l = d.add(e.Line().at(a).to(b))
        if k: l.color(k["cor"])
def dot(p): d.add(e.Dot().at(p))
def gnd(p): d.add(e.Ground().at(p))
def vcc(p): d.add(e.Vdd().at(p).label("5 V"))
def ref(t): cont[t] = cont.get(t, 0) + 1; return f"{t}{cont[t]}"
import json
POT = json.load(open("potencias.json"))            # gerado por potencia.py
def amps(n, co=True): return [f"CI{n}", f"RB{n}1", f"RB{n}2", f"CR{n}", f"RF{n}", f"LC{n}", f"RE{n}1", f"RE{n}2", f"CE{n}"] + ([f"CO{n}"] if co else [])
ORDEM = ["CP"] + amps(1, False) + amps(2) + amps(3) + ["RP1", "RP2", "RP3"] + amps(4, False) + amps(5) + ["CL1", "LL", "CL2", "LS", "CS", "LP", "CP2", "CM", "LM"]
REFS = {}                                          # nome no desenho -> nome no ngspice
def pot(n):
    p = POT[n][0]
    return "< 0,01 mW" if p < .01 else (f"{p:.2f}" if p < 1 else f"{p:.1f}" if p < 100 else f"{p:.0f}").replace(".", ",") + " mW"
def comp(k, a, b, t, loc="top", nome=True):
    if nome:
        r = ref({R: "R", C: "C", I: "L"}[k]); n = ORDEM[len(REFS)]; assert n[0] == r[0], (r, n); REFS[r] = n
        t = f"{r}\n{t}\n{pot(n)}"
    d.add(k().at(a).to(b).label(t, loc=loc))
def shunt(k, x, y, t, loc="bottom", h=2.2, nome=True): comp(k, (x, y), (x, y - h), t, loc, nome); gnd((x, y - h)); dot((x, y))
def txt(x, y, t, s=11, al="left", **k): d.add(e.Label().at((x, y)).label(t, fontsize=s, halign=al, **k))
def porta(p, t, lado): d.add(e.Dot(open=True).at(p).label(t, loc=lado, fontsize=13))
def caixa(x, y, w, h, cor="black"): L((x, y - h/2), (x + w, y - h/2), (x + w, y + h/2), (x, y + h/2), (x, y - h/2), cor=cor)

def saw(x, y):
    n = ref("SAW"); caixa(x, y, 3, 2.2); L((x, y), (x + .5, y)); L((x + 2.5, y), (x + 3, y))
    for k in range(3): L((x + .5 + .25 * k, y - .5), (x + .5 + .25 * k, y + .5)); L((x + 2 + .25 * k, y - .5), (x + 2 + .25 * k, y + .5))
    L((x + 1.5, y - 1.1), (x + 1.5, y - 2.2)); gnd((x + 1.5, y - 2.2)); txt(x + 1.4, y + 1.5, f"{n}: 433,92 MHz", 11, "center"); return x + 3

def amp(x, y, r1, r2, r3, saida=True):
    """Desenha um estagio com entrada em (x, y); devolve o x da saida, tambem na altura y."""
    yo, yt = y + 2.6, y + 5.4; n = ref("Amp"); q = ref("Q")
    txt(x + 4.6, yt + 1.3, f"{n[:3]} {n[3:]}" + (" (potência)" if n == "Amp5" else ""), 13, "center", color=AZ)
    comp(C, (x, y), (x + 2.2, y), "100 pF"); xb = x + 2.7; L((x + 2.2, y), (x + 8, y))
    comp(R, (xb, yt), (xb, y), r1, "bottom"); vcc((xb, yt)); dot((xb, y)); comp(R, (xb, y), (xb, y - 2.6), r2, "bottom"); gnd((xb, y - 2.6))
    t = d.add(e.BjtNpn(circle=True).theta(0).at((x + 8, y)).anchor("base").label(f"{q}\n{pot(q)}", loc="right")); xc = t.collector[0]
    xf = x + 4.7; dot((xf, y)); L((xf, y), (xf, yo)); comp(C, (xf, yo), (xf + 1.8, yo), "100 pF"); comp(R, (xf + 1.8, yo), (xc, yo), "470 Ω")
    L(t.collector, (xc, yo)); dot((xc, yo)); comp(I, (xc, yo), (xc, yt), "220 nH", "bottom"); vcc((xc, yt))
    ye = t.emitter[1]; comp(R, (xc, ye), (xc, ye - 1.9), "2,2 Ω", "top"); yf = ye - 1.9; dot((xc, yf))
    comp(R, (xc, yf), (xc, yf - 2.2), r3, "top"); gnd((xc, yf - 2.2)); L((xc, yf), (xc + 1.6, yf)); comp(C, (xc + 1.6, yf), (xc + 1.6, yf - 2.2), "1 nF", "bottom"); gnd((xc + 1.6, yf - 2.2))
    xs = xc + 2.6
    if saida: comp(C, (xc, yo), (xs, yo), "100 pF", "bottom")
    else: L((xc, yo), (xs, yo))
    L((xs, yo), (xs, y)); return xs

P = ("2,2 kΩ", "1,2 kΩ", "100 Ω")
# linha 1
y = 0; txt(-2, y + 8.3, "1. Pino, filtro SAW e primeiros amplificadores", 15)
txt(22, y + 8.3, "Terceira linha de cada peça: potência dissipada (alimentação total: 5 V, 78 mA, 390 mW)", 11, color=AZ)
d.add(e.SourceSquare().at((0, y - 2.2)).to((0, y)).label("Pino\n2 MHz\n0–5 V", loc="top")); gnd((0, y - 2.2))
comp(R, (0, y), (2.4, y), "25 Ω\n(interna do pino)", nome=False); comp(C, (2.4, y), (4.8, y), "10 pF"); L((4.8, y), (5.4, y))
x = saw(5.4, y); L((x, y), (x + .6, y)); x = amp(x + .6, y, *P, saida=False); L((x, y), (x + .4, y)); x = amp(x + .4, y, *P)
L((x, y), (x + .8, y)); x = saw(x + .8, y); L((x, y), (x + .8, y)); porta((x + .8, y), "A", "right")
# linha 2
y = -17; txt(-2, y + 8.3, "2. Amplificadores finais", 15); porta((-1, y), "A", "left"); L((-1, y), (0, y))
x = amp(0, y, *P); L((x, y), (x + 1.2, y)); x += 1.2; shunt(R, x, y, "100 Ω"); comp(R, (x, y), (x + 2.6, y), "68 Ω"); x += 2.6; shunt(R, x, y, "100 Ω")
txt(x - 1.4, y + 2.1, "atenuador de 10 dB", 11, "center", color=AZ)
L((x, y), (x + 1.6, y)); x = amp(x + 1.6, y, *P, saida=False); L((x, y), (x + .4, y)); x = amp(x + .4, y, "680 Ω", "390 Ω", "27 Ω"); L((x, y), (x + .8, y)); porta((x + .8, y), "B", "right")
# linha 3
y = -29; txt(-2, y + 2.8, "3. Filtros finais, cabo, casador e antena", 15); porta((-1, y), "B", "left"); L((-1, y), (1, y))
shunt(C, 1, y, "5,6 pF"); comp(I, (1, y), (4.2, y), "15 nH"); shunt(C, 4.2, y, "5,6 pF"); comp(I, (4.2, y), (7.6, y), "100 nH"); comp(C, (7.6, y), (10.2, y), "1,3 pF")
shunt(I, 10.2, y, "2 nH"); L((10.2, y), (12.8, y)); shunt(C, 12.8, y, "68 pF")
d.add(e.Coax(length=5).at((12.8, y)).to((18.4, y)).label("Cabo de 50 Ω, 1 m", loc="top", ofst=.2))
shunt(C, 18.4, y, "3,3 pF"); L((18.4, y), (20.8, y))
d.add(e.CapacitorTrim().at((20.8, y)).to((20.8, y - 2.2)).label("CV1\n0,8–10 pF\n" + pot("CV1"), loc="bottom")); gnd((20.8, y - 2.2)); dot((20.8, y))
comp(I, (20.8, y), (24, y), "82 nH"); d.add(e.CapacitorTrim().at((24, y)).to((26.8, y)).label("CV2\n0,8–10 pF\n" + pot("CV2"), loc="top", ofst=.25))
L((26.8, y), (28, y)); d.add(e.Antenna().at((28, y))); txt(29, y + .8, "Antena de 12 cm\nsobre plano de terra\nirradia " + pot("RRAD"))
for a, b, t in ((.5, 5.4, "passa-baixa"), (5.7, 14.4, "passa-faixa final"), (17.8, 27, "casador ajustável")): L((a, y - 3.6), (b, y - 3.6), cor=AZ); txt((a + b) / 2, y - 4.4, t, 11, "center", color=AZ)
# linha 4: por dentro do SAW
y = -39; txt(-2, y + 3.4, "4. O que há dentro do SAW (uma peça só, não se monta)", 15)
x = 0; caixa(x, y - .4, 12, 3.4); txt(x + 5.9, y + 1.75, "cristal piezoelétrico", 11, "center")
for x0 in (1.6, 8): 
    L((x0, y + .8), (x0 + 2.4, y + .8)); L((x0, y - 1.4), (x0 + 2.4, y - 1.4))
    for k in range(7): L((x0 + .4 * k, y + .8 if k % 2 == 0 else y + .4), (x0 + .4 * k, y - 1 if k % 2 == 0 else y - 1.4))
L((-1.2, y + .8), (1.6, y + .8)); porta((-1.2, y + .8), "Entrada", "left"); L((10.4, y + .8), (13.2, y + .8)); porta((13.2, y + .8), "Saída", "right")
for q in (2.8, 9.2): L((q, y - 1.4), (q, y - 2.9)); gnd((q, y - 2.9))
for k in range(3): d.add(e.Line(arrow="->").at((4.6 + k * 1.05, y - .3)).to((5.5 + k * 1.05, y - .3)).color(AZ))
txt(5.95, y + .1, "onda acústica", 11, "center", color=AZ)
txt(18.6, y + 1.9, "Modelo elétrico usado na simulação", 12)
y -= 0; porta((17.6, y), "Entrada", "left"); L((17.6, y), (19, y))
for k, (xk, c) in enumerate(((19, "1763 pF"), (25, "1758 pF"), (31, "1763 pF"))):
    shunt(I, xk, y, "76 pH", nome=False); L((xk, y), (xk + 2.2, y)); shunt(C, xk + 2.2, y, c, nome=False)
    if k < 2: comp(C, (xk + 2.2, y), (xk + 6, y), "5,2 pF", nome=False)
L((33.2, y), (35, y)); porta((35, y), "Saída", "right")
txt(18.6, y - 4, "Omitidos: perda de cada indutor (0,12 mΩ) e fuga direta de 0,01 pF entre entrada e saída.", 10)
txt(18.6, y - 4.7, "Só reproduz a resposta do SAW: indutores de 76 pH não existem como peça.", 10)
arq = "esquema_completo_434MHz.png"; d.save(arq, dpi=100, transparent=False)
im = Image.open(arq).convert("RGBA"); f = Image.new("RGB", (im.width + 80, im.height + 80), "white"); f.paste(im, (40, 40), im); f.save(arq)
print(f.size, cont, len(REFS), len(ORDEM)); json.dump(REFS, open("refs.json", "w"))
