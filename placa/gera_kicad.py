"""Gera kicad/radio27.kicad_pcb a partir de mapa.py. Rodar com o python do KiCad 6:

   "C:/Program Files/KiCad/6.0/bin/python.exe" gera_kicad.py [arquivo_de_saida]
ATENCAO: sobrescreve o .kicad_pcb, inclusive edicoes feitas a mao no KiCad.
"""

import os
import sys

import pcbnew as k
import wx

# sem isto, as vezes o KiCad para numa janela de aviso sobre a virgula decimal do Windows
app = wx.App(False)
app.SetAssertMode(wx.APP_ASSERT_SUPPRESS)

import mapa
from mapa import PASSO, furo

AQUI = os.path.dirname(os.path.abspath(__file__))
PADRAO = os.path.join(AQUI, "kicad", "radio27.kicad_pcb")
BIBLIOTECA = os.path.join(os.path.dirname(os.path.dirname(sys.executable)), "share", "kicad", "footprints")
X0, Y0 = 50.8, 50.8  # mm: onde fica o furo A1

# tipo: (biblioteca, desenho)
MODELOS = {
    "R": ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"),
    "C": ("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P5.00mm"),
    "Q": ("Package_TO_SOT_THT", "TO-92_Inline_Wide"),
    "L": ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"),
    "C9": ("Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm"),
    "FIO": ("Connector_PinHeader_2.54mm", "PinHeader_1x01_P2.54mm_Vertical"),
    "BARRA": ("Connector_PinHeader_2.54mm", "PinHeader_1x20_P2.54mm_Vertical"),
}
PINO = {"+": "1", "-": "2", "C": "1", "B": "2", "E": "3"}  # BC546: 1=C 2=B 3=E
DONO = mapa.dono()


def mm(x, y):
    return k.wxPointMM(x, y)


def na_grade(coluna, linha):
    """Posicao em furos, com A1 = (1, 1); aceita fracao."""
    return mm(X0 + (coluna - 1) * PASSO, Y0 + (linha - 1) * PASSO)


# ---------- ligacoes ----------


def poe_redes(placa):
    redes = {}
    for nome in mapa.REDES:
        redes[nome] = k.NETINFO_ITEM(placa, nome)
        placa.Add(redes[nome])
    return redes


def poe_trilhas(placa, redes):
    for nome, (_, trilhas) in mapa.REDES.items():
        for trilha in trilhas:
            cantos = [na_grade(*furo(f)) for f in trilha.split()]
            for a, b in zip(cantos, cantos[1:]):
                t = k.PCB_TRACK(placa)
                t.SetStart(a)
                t.SetEnd(b)
                t.SetWidth(k.FromMM(1.5 if nome == "GND" else 1.0))
                t.SetLayer(k.B_Cu)
                t.SetNet(redes[nome])
                placa.Add(t)


# ---------- pecas ----------


def gira_e_encaixa(peca, alvo):
    """Escolhe a rotacao em que os pinos caem mais perto dos furos."""

    def erro(graus):
        peca.SetOrientationDegrees(graus)
        peca.SetPosition(mm(0, 0))
        peca.SetPosition(alvo["1"] - peca.FindPadByNumber("1").GetPosition())
        distancia = 0
        for pad in peca.Pads():
            p, q = pad.GetPosition(), alvo[pad.GetNumber()]
            distancia += abs(p.x - q.x) + abs(p.y - q.y)
        return distancia

    melhor = min((0, 90, 180, 270), key=erro)
    assert erro(melhor) < k.FromMM(2.7), (peca.GetReference(), erro(melhor) / 1e6)


def poe_peca(placa, redes, referencia, valor, terminais, tipo):
    biblioteca, desenho = MODELOS[tipo]
    peca = k.FootprintLoad(os.path.join(BIBLIOTECA, biblioteca + ".pretty"), desenho)
    assert peca, desenho
    furos = {PINO.get(t, t): furo(f) for t, f in terminais.items()}
    alvo = {pino: na_grade(*p) for pino, p in furos.items()}
    peca.SetReference(referencia)
    peca.SetValue(valor)
    placa.Add(peca)
    gira_e_encaixa(peca, alvo)
    for pad in peca.Pads():
        pino = pad.GetNumber()
        pad.SetPosition(alvo[pino])  # encaixa exatamente no furo da placa
        pad.SetLocalCoord()
        if furos[pino] in DONO:  # pino sem uso da barra fica sem rede
            pad.SetNet(redes[DONO[furos[pino]]])
    if len(alvo) == 2:  # nome no meio da peca, para nao cair sobre a vizinha
        a, b = (pad.GetPosition() for pad in peca.Pads())
        peca.Reference().SetPosition(k.wxPoint((a.x + b.x) // 2, (a.y + b.y) // 2))
    if tipo in ("FIO", "BARRA"):
        peca.Value().SetVisible(False)
        peca.Reference().SetVisible(False)


def poe_pecas(placa, redes):
    for nome, (valor, terminais) in mapa.PECAS.items():
        poe_peca(placa, redes, nome, valor, terminais, "C9" if nome == "C9" else nome[0])
    poe_peca(placa, redes, "FIO_L2", "L2", {"1": mapa.FIOS["L2"]}, "FIO")
    barra = {str(i): f"R{i}" for i in range(1, len(mapa.BARRA) + 1)}
    poe_peca(placa, redes, "BLUE_PILL", "fileira PA0-PA6-3.3-G", barra, "BARRA")


# ---------- desenhos e textos ----------


def poe_forma(placa, tipo, camada, a, b, largura):
    s = k.PCB_SHAPE(placa)
    s.SetShape(tipo)
    s.SetLayer(camada)
    s.SetStart(a)
    s.SetEnd(b)
    s.SetWidth(k.FromMM(largura))
    placa.Add(s)


def poe_texto(placa, texto, posicao, camada, tamanho):
    t = k.PCB_TEXT(placa)
    t.SetText(texto)
    t.SetPosition(posicao)
    t.SetLayer(camada)
    t.SetTextSize(k.wxSizeMM(tamanho, tamanho))
    t.SetTextThickness(k.FromMM(0.15))
    placa.Add(t)


def poe_contornos(placa):
    fim_x, fim_y = X0 + (mapa.COLUNAS - 1) * PASSO, Y0 + (mapa.LINHAS - 1) * PASSO
    poe_forma(placa, k.SHAPE_T_RECT, k.Edge_Cuts, mm(X0 - 3, Y0 - 3), mm(fim_x + 3, fim_y + 4), 0.1)
    poe_forma(placa, k.SHAPE_T_RECT, k.Dwgs_User, na_grade(2.6, 11.55), na_grade(16.4, 16.45), 0.15)
    poe_texto(placa, "Reservado para o LED de sinal", na_grade(9.5, 14), k.Dwgs_User, 1.3)
    # bobina L1: 9 mm de diametro, 6 mm de comprimento
    poe_forma(placa, k.SHAPE_T_RECT, k.Dwgs_User, na_grade(20.2, 6.3), na_grade(23.8, 8.7), 0.2)


def poe_nomes_dos_pinos(placa):
    poe_texto(placa, "L2", na_grade(20.9, 5), k.F_SilkS, 0.8)
    for i, nome in enumerate(mapa.BARRA):
        poe_texto(placa, nome, na_grade(1 + i, 18.95), k.F_SilkS, 0.8)


def poe_guia_dos_furos(placa):
    """Circulos, letras e numeros da placa de ilhas, so para orientar."""
    for x in range(mapa.COLUNAS):
        poe_texto(placa, str(x + 1), mm(X0 + x * PASSO, Y0 - 4.5), k.Dwgs_User, 1)
        for y in range(mapa.LINHAS):
            centro = na_grade(x + 1, y + 1)
            borda = k.wxPoint(centro.x + k.FromMM(0.5), centro.y)
            poe_forma(placa, k.SHAPE_T_CIRCLE, k.Dwgs_User, centro, borda, 0.08)
    for y in range(mapa.LINHAS):
        poe_texto(placa, chr(65 + y), mm(X0 - 4.5, Y0 + y * PASSO), k.Dwgs_User, 1)


def gera(arquivo):
    os.makedirs(os.path.dirname(arquivo), exist_ok=True)
    placa = k.NewBoard(arquivo)
    redes = poe_redes(placa)
    poe_trilhas(placa, redes)
    poe_pecas(placa, redes)
    poe_contornos(placa)
    poe_nomes_dos_pinos(placa)
    poe_guia_dos_furos(placa)
    placa.GetDesignSettings().SetGridOrigin(mm(X0, Y0))
    placa.GetDesignSettings().SetAuxOrigin(mm(X0, Y0))
    k.SaveBoard(arquivo, placa)
    print("gravado:", arquivo, "|", len(placa.GetFootprints()), "itens,", len(placa.GetTracks()), "trilhas")


if __name__ == "__main__":
    gera(os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else PADRAO)
