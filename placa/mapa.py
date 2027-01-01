"""Mapa furo a furo da placa de ilhas (24 x 18): a fonte de tudo que se desenha, simula ou gera no KiCad.

Aqui so ha dados e contas simples. Depois de mexer, rode desenha.py: ele confere o mapa contra o esquema
e refaz os desenhos dos dois lados. Um furo se escreve "F7" (linha F, coluna 7) ou (7, 6) = (coluna, linha).
"""

PASSO = 2.54  # mm
COLUNAS, LINHAS = 24, 18

# fmt: off
# peca: (valor, {terminal: furo})
PECAS = {
    "R1": ("100 Ω",   {"1": "M18", "2": "I18"}),
    "C1": ("10 nF",   {"1": "H18", "2": "F18"}),
    "L1": ("0,22 µH", {"1": "F22", "2": "I22"}),
    "C3": ("10 nF",   {"1": "I21", "2": "K21"}),
    "C2": ("150 pF",  {"1": "F16", "2": "H16"}),
    "R2": ("100 kΩ",  {"1": "D18", "2": "D14"}),
    "Q1": ("BC546",   {"E": "G15", "B": "G14", "C": "G13"}),
    "R3": ("2,2 kΩ",  {"1": "E13", "2": "A13"}),
    "C4": ("330 pF",  {"1": "G12", "2": "I12"}),
    "C5": ("10 nF",   {"1": "G11", "2": "G9"}),
    "Q2": ("BC546",   {"E": "G8", "B": "G7", "C": "G6"}),
    "R4": ("220 kΩ",  {"1": "E9", "2": "E5"}),
    "R5": ("2,2 kΩ",  {"1": "G4", "2": "K4"}),
    "C6": ("330 pF",  {"1": "H6", "2": "J6"}),
    "C7": ("100 nF",  {"1": "N19", "2": "N21"}),
    "R6": ("100 Ω",   {"1": "K3", "2": "G3"}),
    "C8": ("100 nF",  {"1": "B12", "2": "B10"}),
    "C9": ("100 µF",  {"+": "D12", "-": "D10"}),
}

# barra de 20 pinos na linha R, na ordem de uma fileira da Blue Pill: VB no R1, ultimo G no R20
BARRA = ["VB", "C13", "C14", "C15", "PA0", "A1", "A2", "A3", "A4", "A5",
         "PA6", "A7", "B0", "B1", "B10", "B11", "R", "3.3", "G", "G"]
# fios que saem da placa: a bobina L2 e os pinos usados da barra
FIOS = {"L2": "E20", "PA0": "R5", "PA6": "R11", "3V3": "R18", "GND_1": "R19", "GND_2": "R20"}

# rede: (cor no desenho, trilhas no lado da solda)
REDES = {
    "PA6":   ("#e67e22", ["M18 M17 Q17 Q11 R11"]),
    "N1":    ("#8e44ad", ["I18 H18"]),
    "COMUM": ("#d62728", ["F22 F14 G14", "E20 F20"]),
    "L1B":   ("#17a2b8", ["I21 I24 D24 D18"]),
    "COL1":  ("#2ca02c", ["D14 D13 G13 G11", "E13 D13"]),
    "BASE2": ("#b8860b", ["G9 E9", "F9 F7 G7"]),
    "PA0":   ("#1f77b4", ["G6 G4", "G5 E5", "G6 H6 H1 Q1 Q5 R5"]),
    "3V3F":  ("#ff69b4", ["A13 A3 G3", "A12 D12"]),
    "3V3":   ("#7f7f00", ["R18 Q18 Q19 K19 K3"]),
    "GND":   ("#222222", ["R19 R20 J20 J2 L2", "J20 J21 K21", "N21 N20", "H16 J16", "G15 J15", "I12 J12",
                          "B10 J10", "G8 J8"]),
}
# fmt: on


def furo(texto):
    """Coluna e linha de um furo: "F7" -> (7, 6)."""
    return int(texto[1:]), ord(texto[0]) - 64


def nome(p):
    """O contrario de furo: (7, 6) -> "F7"."""
    return chr(64 + p[1]) + str(p[0])


def pontos(trilha):
    """Todos os furos por onde passa uma trilha como "F22 F14 G14", em ordem."""
    cantos = [furo(x) for x in trilha.split()]
    lista = cantos[:1]
    for a, b in zip(cantos, cantos[1:]):
        assert a[0] == b[0] or a[1] == b[1], f"trilha torta: {trilha}"
        dx = (b[0] > a[0]) - (b[0] < a[0])
        dy = (b[1] > a[1]) - (b[1] < a[1])
        while a != b:
            a = (a[0] + dx, a[1] + dy)
            lista.append(a)
    return lista


def dono():
    """{furo: rede} de todos os furos com trilha"""
    d = {}
    for rede, (_, trilhas) in REDES.items():
        for trilha in trilhas:
            for p in pontos(trilha):
                assert d.setdefault(p, rede) == rede, f"curto em {nome(p)}: {rede} e {d[p]}"
    return d


def terminais():
    """{"R1.1": furo, ..., "L2": furo, "PA0": furo, ...}"""
    t = {f"{peca}.{t}": furo(f) for peca, (_, pernas) in PECAS.items() for t, f in pernas.items()}
    t.update({fio: furo(f) for fio, f in FIOS.items()})
    return t


def pinos():
    """{furo: nome do pino} da barra da Blue Pill"""
    return {(1 + i, LINHAS): pino for i, pino in enumerate(BARRA)}
