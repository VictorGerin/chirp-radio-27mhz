"""Gera kicad/radio27.kicad_pcb a partir de mapa.py. Rodar com o python do KiCad 6:
   "C:/Program Files/KiCad/6.0/bin/python.exe" gera_kicad.py
ATENCAO: sobrescreve o .kicad_pcb, inclusive edicoes feitas a mao no KiCad."""
import ast
import locale
import os
import sys
import pcbnew as k
import wx   # sem isto, as vezes o KiCad para numa janela de aviso sobre a virgula decimal do Windows
app = wx.App(False); app.SetAssertMode(wx.APP_ASSERT_SUPPRESS)

AQUI = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(os.path.dirname(os.path.dirname(sys.executable)), "share", "kicad", "footprints")
PASSO, X0, Y0 = 2.54, 50.8, 50.8  # furo A1 em (50,8; 50,8) mm

# le so os dados de mapa.py, sem executar o desenho
dados = {}
for no in ast.parse(open(os.path.join(AQUI, "mapa.py"), encoding="utf-8").read()).body:
    if isinstance(no, ast.Assign) and getattr(no.targets[0], "id", "") in ("P", "FIOS", "T", "BARRA"):
        dados[no.targets[0].id] = ast.literal_eval(no.value)
P, FIOS, T, BARRA = dados["P"], dados["FIOS"], dados["T"], dados["BARRA"]


def mm(x, y):
    return k.wxPointMM(x, y)


def furo(s):
    return mm(X0 + (int(s[1:]) - 1) * PASSO, Y0 + (ord(s[0]) - 65) * PASSO)


os.makedirs(os.path.join(AQUI, "kicad"), exist_ok=True)
b = k.NewBoard(os.path.join(AQUI, "kicad", "radio27.kicad_pcb"))
redes = {}
for n in T:
    redes[n] = k.NETINFO_ITEM(b, n)
    b.Add(redes[n])

dono = {}
for n, (_, trilhas) in T.items():
    for t in trilhas:
        q = [furo(s) for s in t.split()]
        for a, c in zip(q, q[1:]):
            tr = k.PCB_TRACK(b)
            tr.SetStart(a)
            tr.SetEnd(c)
            tr.SetWidth(k.FromMM(1.5 if n == "GND" else 1.0))
            tr.SetLayer(k.B_Cu)
            tr.SetNet(redes[n])
            b.Add(tr)
            i, j = ((round((v.x - k.FromMM(X0)) / k.FromMM(PASSO)), round((v.y - k.FromMM(Y0)) / k.FromMM(PASSO))) for v in (a, c))
            for x in range(min(i[0], j[0]), max(i[0], j[0]) + 1):
                for y in range(min(i[1], j[1]), max(i[1], j[1]) + 1):
                    dono[(x, y)] = n


def rede_de(s):
    return redes[dono[(int(s[1:]) - 1, ord(s[0]) - 65)]]


MOD = {"R": ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"),
       "C": ("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P5.00mm"),
       "Q": ("Package_TO_SOT_THT", "TO-92_Inline_Wide"),
       "L": ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"),
       "C9": ("Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm"),
       "FIO": ("Connector_PinHeader_2.54mm", "PinHeader_1x01_P2.54mm_Vertical"),
       "BARRA": ("Connector_PinHeader_2.54mm", "PinHeader_1x20_P2.54mm_Vertical")}
PINO = {"+": "1", "-": "2", "C": "1", "B": "2", "E": "3"}  # BC546: 1=C 2=B 3=E


def poe(ref, valor, terminais, tipo):
    lib, nome = MOD[tipo]
    f = k.FootprintLoad(os.path.join(LIB, lib + ".pretty"), nome)
    assert f, nome
    alvo = {PINO.get(t, t): s for t, s in terminais.items()}
    f.SetReference(ref)
    f.SetValue(valor)
    b.Add(f)

    def erro(g):
        f.SetOrientationDegrees(g)
        f.SetPosition(mm(0, 0))
        f.SetPosition(furo(alvo["1"]) - f.FindPadByNumber("1").GetPosition())
        return sum(abs(p.GetPosition().x - furo(alvo[p.GetNumber()]).x)
                   + abs(p.GetPosition().y - furo(alvo[p.GetNumber()]).y) for p in f.Pads())
    g = min((0, 90, 180, 270), key=erro)
    assert erro(g) < k.FromMM(2.7), (ref, erro(g) / 1e6)
    for p in f.Pads():
        s = alvo[p.GetNumber()]
        p.SetPosition(furo(s))  # encaixa exatamente no furo da placa
        p.SetLocalCoord()
        if (int(s[1:]) - 1, ord(s[0]) - 65) in dono:   # pino sem uso da barra fica sem rede
            p.SetNet(rede_de(s))
    if len(terminais) == 2:                                   # nome no meio da peca, para nao cair sobre a vizinha
        q = [p.GetPosition() for p in f.Pads()]
        f.Reference().SetPosition(k.wxPoint((q[0].x + q[1].x) // 2, (q[0].y + q[1].y) // 2))
    if tipo in ("FIO", "BARRA"):
        f.Value().SetVisible(False)
        f.Reference().SetVisible(False)
    return f


for ref, (valor, terminais) in P.items():
    poe(ref, valor, terminais, "C9" if ref == "C9" else ref[0])
poe("FIO_L2", "L2", {"1": FIOS["L2"]}, "FIO")
poe("BLUE_PILL", "fileira PA0-PA6-3.3-G", {str(i + 1): f"R{1 + i}" for i in range(20)}, "BARRA")


def forma(tipo, camada, a, c, larg):
    s = k.PCB_SHAPE(b)
    s.SetShape(tipo)
    s.SetLayer(camada)
    s.SetStart(a)
    s.SetEnd(c)
    s.SetWidth(k.FromMM(larg))
    b.Add(s)


def texto(t, p, camada, tam=1.2):
    x = k.PCB_TEXT(b)
    x.SetText(t)
    x.SetPosition(p)
    x.SetLayer(camada)
    x.SetTextSize(k.wxSizeMM(tam, tam))
    x.SetTextThickness(k.FromMM(.15))
    b.Add(x)


W, H = X0 + 23 * PASSO, Y0 + 17 * PASSO
forma(k.SHAPE_T_RECT, k.Edge_Cuts, mm(X0 - 3, Y0 - 3), mm(W + 3, H + 4), .1)
forma(k.SHAPE_T_RECT, k.Dwgs_User, mm(X0 + 1.6 * PASSO, Y0 + 10.55 * PASSO), mm(X0 + 15.4 * PASSO, Y0 + 15.45 * PASSO), .15)
for t, x, y in [("L2", 20.9, 5)] + [(n, 1 + i, 18.95) for i, n in enumerate(BARRA)]:
    texto(t, mm(X0 + (x - 1) * PASSO, Y0 + (y - 1) * PASSO), k.F_SilkS, .8)   # nome de cada fio, ao lado do furo
texto("Reservado para o LED de sinal", mm(X0 + 8.5 * PASSO, Y0 + 13 * PASSO), k.Dwgs_User, 1.3)
# contorno da bobina L1: 9 mm de diametro, 6 mm de comprimento
forma(k.SHAPE_T_RECT, k.Dwgs_User, mm(X0 + 19.2 * PASSO, Y0 + 5.3 * PASSO), mm(X0 + 22.8 * PASSO, Y0 + 7.7 * PASSO), .2)
for x in range(24):  # os furos da placa, so como guia
    texto(str(x + 1), mm(X0 + x * PASSO, Y0 - 4.5), k.Dwgs_User, 1)
    for y in range(18):
        c = mm(X0 + x * PASSO, Y0 + y * PASSO)
        forma(k.SHAPE_T_CIRCLE, k.Dwgs_User, c, k.wxPoint(c.x + k.FromMM(.5), c.y), .08)
for y in range(18):
    texto(chr(65 + y), mm(X0 - 4.5, Y0 + y * PASSO), k.Dwgs_User, 1)
b.GetDesignSettings().SetGridOrigin(mm(X0, Y0))
b.GetDesignSettings().SetAuxOrigin(mm(X0, Y0))

os.makedirs(os.path.join(AQUI, "kicad"), exist_ok=True)
arq = os.path.join(AQUI, "kicad", "radio27.kicad_pcb")
k.SaveBoard(arq, b)
print("gravado:", arq, "|", len(b.GetFootprints()), "itens,", len(b.GetTracks()), "trilhas")
