"""Desenha esquema.png. Uso: python gera_esquema.py [arquivo]      precisa de: pip install schemdraw pillow

Coordenadas em unidades do schemdraw, com y para cima. Cada parte tem a sua linha de base (y).
"""

import os
import sys

import matplotlib

matplotlib.use("Agg")
import schemdraw
import schemdraw.elements as e
from PIL import Image

schemdraw.use("matplotlib")
AZUL, CINZA = "#257de0", "#52514e"
C, R, L = e.Capacitor, e.Resistor, e.Inductor2

desenho = schemdraw.Drawing(show=False)
desenho.config(fontsize=11, lw=1.4, bgcolor="white", font="DejaVu Sans")

# ---------- pecas do desenho ----------


def fio(*pontos):
    for a, b in zip(pontos, pontos[1:]):
        desenho.add(e.Line().at(a).to(b))


def texto(x, y, t, tamanho=11, lado="center", cor="black"):
    desenho.add(e.Label().at((x, y)).label(t, fontsize=tamanho, halign=lado, color=cor))


def titulo(x, y, t):
    texto(x, y, t, 17, "left", AZUL)


def peca(tipo, a, b, rotulo, lado="top"):
    desenho.add(tipo().at(a).to(b).label(rotulo, loc=lado))


def terra(p):
    desenho.add(e.Ground().at(p))


def ponto(p):
    desenho.add(e.Dot().at(p))


def ao_terra(x, y, rotulo, tipo=C):
    """Peca pendurada do fio em (x, y) ate o terra."""
    peca(tipo, (x, y), (x, y - 2.4), rotulo, "bottom")
    terra((x, y - 2.4))
    ponto((x, y))


def transistor(nome, x, y):
    """Base em (x, y); devolve x do coletor e do emissor, y do coletor e y do emissor."""
    q = desenho.add(e.BjtNpn(circle=True).theta(0).anchor("base").at((x, y)))
    xc, yc = q.absanchors["collector"]
    texto(xc + 0.75, y - 0.15, nome, 12, "left")
    return xc, yc, q.absanchors["emitter"][1]


def estagio(nome, x, y, alimentacao, rc, cc):
    """Amplificador de emissor comum; o coletor sai 1,7 acima da base. Devolve o x do coletor."""
    xc, yc, ye = transistor(nome, x, y)
    saida = y + 1.7
    fio((xc, ye), (xc, y - 1.4))
    terra((xc, y - 1.4))
    fio((xc, yc), (xc, saida))
    ponto((xc, saida))
    peca(R, (xc, saida), (xc, y + 4.1), f"{rc}\n2,2 kΩ", "bottom")
    texto(xc, y + 4.35, alimentacao)
    fio((xc, saida), (xc + 2.4, saida))
    ao_terra(xc + 2.4, saida, f"{cc}\n330 pF")
    return xc


def realimenta(x, y, xc, rotulo):
    """Resistor do coletor para a base, que polariza o transistor."""
    ponto((x - 1, y))
    fio((x - 1, y), (x - 1, y + 1.7))
    peca(R, (x - 1, y + 1.7), (xc, y + 1.7), rotulo)


# ---------- as partes ----------


def radio(y):
    titulo(0, y + 6.4, "1. Falar e ouvir, no mesmo ponto")
    # Blue Pill e saida do PA6
    fio((0, y - 1.2), (3.4, y - 1.2), (3.4, y + 1.2), (0, y + 1.2), (0, y - 1.2))
    texto(1.7, y + 0.3, "Blue Pill", 12)
    texto(1.7, y - 0.5, "PA6 fala, PA0 ouve", 10, cor=CINZA)
    texto(3.55, y + 0.25, "PA6", 11, "left", AZUL)
    fio((3.4, y), (4.6, y))
    peca(R, (4.6, y), (7.4, y), "R1  100 Ω")
    peca(C, (7.4, y), (10, y), "C1  10 nF")
    fio((10, y), (21, y))
    # antena
    ponto((14, y))
    peca(L, (14, y), (14, y + 3.4), "")
    texto(14.7, y + 2.2, "L2, ajustável\ncerca de 15 µH\n32 a 36 voltas", 11, "left")
    desenho.add(e.Line().at((14, y + 3.4)).to((14, y + 7)).linewidth(4))
    texto(14.5, y + 5.4, "Antena telescópica\nde rádio, 30 cm", 12, "left")
    # circuito sintonizado
    ponto((12, y))
    peca(L, (12, y), (12, y - 3), "L1  0,22 µH\n5 voltas", "bottom")
    ponto((12, y - 3))
    peca(C, (12, y - 3), (12, y - 5.2), "C3\n10 nF", "bottom")
    terra((12, y - 5.2))
    ao_terra(16.4, y, "C2\n150 pF")
    # Q1, com a realimentacao R2 passando por baixo
    x1 = estagio("Q1", 21, y, "+3,3 V (F)", "R3", "C4")
    volta, saida = x1 + 4.6, y + 1.7
    fio((12, y - 3), (13.6, y - 3), (13.6, y - 6.4), (17, y - 6.4))
    peca(R, (17, y - 6.4), (20.4, y - 6.4), "R2  100 kΩ")
    fio((20.4, y - 6.4), (volta, y - 6.4), (volta, saida))
    ponto((volta, saida))
    # Q2 e saida para o PA0
    x = volta + 0.6
    fio((x1 + 2.4, saida), (x, saida), (x, y))
    peca(C, (x, y), (volta + 3.2, y), "C5  10 nF")
    base2 = volta + 6.2
    fio((volta + 3.2, y), (base2, y))
    x2 = estagio("Q2", base2, y, "+3,3 V", "R5", "C6")
    realimenta(base2, y, x2, "R4  220 kΩ")
    fio((x2 + 2.4, saida), (x2 + 6, saida))
    texto(x2 + 6.2, y + 1.6, "PA0 (ADC)", 11, "left", AZUL)


def led(y):
    """Devolve o x do LED."""
    titulo(0, y + 5.4, "2. LED de sinal, opcional (continua do pino PA0)")
    texto(0, y + 0.3, "PA0", 11, "left", AZUL)
    fio((0, y), (1, y))
    peca(C, (1, y), (3.6, y), "C10  10 nF")
    fio((3.6, y), (6.6, y))
    x3 = estagio("Q3", 6.6, y, "+3,3 V", "R8", "C11")
    realimenta(6.6, y, x3, "R7  100 kΩ")
    x = x3 + 4.4
    fio((x3 + 2.4, y + 1.7), (x, y + 1.7), (x, y))
    peca(C, (x, y), (x + 2.8, y), "C12  10 nF")
    fio((x + 2.8, y), (x + 7, y))
    ponto((x + 3.8, y))
    peca(e.Diode, (x + 3.8, y - 2.4), (x + 3.8, y), "D1\n1N4148")
    terra((x + 3.8, y - 2.4))
    x4, yc, ye = transistor("Q4", x + 7, y)
    peca(R, (x4, ye), (x4, y - 3), "R9\n47 Ω", "bottom")
    terra((x4, y - 3))
    fio((x4, yc), (x4, y + 1.4))
    peca(e.LED, (x4, y + 3.8), (x4, y + 1.4), "LED\nvermelho")
    texto(x4, y + 4.05, "+3,3 V")
    return x4


def alimentacao(x, y):
    titulo(x, y + 5.4, "3. Alimentação")
    linha = y + 1.7
    texto(x, y + 2.05, "3,3 V da Blue Pill", 11, "left")
    fio((x, linha), (x + 5.6, linha))
    ao_terra(x + 4.6, linha, "C7\n100 nF")
    peca(R, (x + 5.6, linha), (x + 8.6, linha), "R6  100 Ω")
    fio((x + 8.6, linha), (x + 13, linha))
    ao_terra(x + 9.2, linha, "C8\n100 nF")
    ponto((x + 11.8, linha))
    c9 = e.Capacitor(polar=True).at((x + 11.8, linha)).to((x + 11.8, y - 0.7))
    desenho.add(c9.label("C9\n100 µF", loc="bottom"))
    terra((x + 11.8, y - 0.7))
    texto(x + 13.2, y + 1.6, "+3,3 V (F)", 11, "left")


def notas(y):
    texto(
        0,
        y,
        "O PA6 fica sempre ligado. Falando: 9 MHz com a fase mudando (o chirp). "
        "Ouvindo: 9 MHz parado, que serve de oscilador do receptor.",
        11,
        "left",
    )
    texto(
        0,
        y - 0.7,
        "O terra é a outra metade da antena: quatro fios de 10 cm no terra, " "ou o cabo USB na base.",
        11,
        "left",
    )
    texto(
        0,
        y - 1.4,
        "Q1 a Q4: BC546 com hFE de 200 ou mais. "
        "O diodo pode ser um BC546: base e coletor no terra, emissor no fio.",
        11,
        "left",
        CINZA,
    )


def salva_com_margem(arquivo, margem=40):
    desenho.save(arquivo, dpi=90)
    imagem = Image.open(arquivo).convert("RGBA")
    folha = Image.new("RGB", (imagem.width + 2 * margem, imagem.height + 2 * margem), "white")
    folha.paste(imagem, (margem, margem), imagem)
    folha.save(arquivo)
    print(arquivo, folha.size)


if __name__ == "__main__":
    padrao = os.path.join(os.path.dirname(os.path.abspath(__file__)), "esquema.png")
    texto(0, 8.6, "Módulo half duplex de 27,080 MHz, só 3,3 V (monte dois iguais)", 20, "left")
    radio(y=0)
    x_led = led(y=-13)
    alimentacao(x_led + 4.5, y=-13)
    notas(y=-18)
    salva_com_margem(sys.argv[1] if len(sys.argv) > 1 else padrao)
