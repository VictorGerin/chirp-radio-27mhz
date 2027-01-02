"""O ngspice que vem com o KiCad 6, chamado do Python pela DLL."""

import ctypes as C
import os

import numpy as np

KICAD = r"C:\Program Files\KiCad\6.0\bin"

# BC546, trocar Bf pelo hFE desejado
MODELO_BC546 = (
    ".model Q NPN(Is=7.05f Vaf=62.8 Bf={hfe} Ne=1.36 Ise=85f Ikf=81.6m Br=1.6 Nc=2 Isc=12f Rc=.6 Cjc=3.4p Mjc=.32 "
    "Vjc=.54 Cje=11.5p Mje=.336 Vje=.75 Tr=10n Tf=410p Itf=1.3 Vtf=4 Xtf=40 Rb=60)"
)


class Spice:
    """Uma instancia por processo: a DLL guarda estado global."""

    def __init__(self):
        os.add_dll_directory(KICAD)
        self.dll = C.CDLL(os.path.join(KICAD, "ngspice.dll"))
        self.log = []
        self.usado = False
        texto = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)
        saida = C.CFUNCTYPE(C.c_int, C.c_int, C.c_bool, C.c_bool, C.c_int, C.c_void_p)
        # guardadas em self para o Python nao apagar enquanto a DLL as usa
        self._avisos = (
            texto(lambda t, i, u: self.log.append(t.decode("latin1")) or 0),
            texto(lambda t, i, u: 0),
            saida(lambda *a: 0),
        )
        self.dll.ngSpice_Init(*self._avisos, None, None, None, None)

    def comando(self, texto):
        self.dll.ngSpice_Command(texto.encode())

    def simula(self, linhas, vetores, t0, t1, passo):
        """Roda um circuito com .tran; devolve uma coluna de tempo e uma para cada vetor, em passos iguais."""
        if self.usado:
            for c in ("destroy all", "remcirc", "delete all"):
                self.comando(c)
        self.usado = True
        # .save no circuito: o comando "save" dado antes dele e ignorado, e tudo seria guardado
        linhas = linhas[:-1] + [".save " + " ".join(vetores)] + linhas[-1:]
        linhas = [x for linha in linhas for x in linha.split("\n")]
        ponteiros = (C.c_char_p * (len(linhas) + 1))(*[x.encode() for x in linhas], None)
        assert self.dll.ngSpice_Circ(ponteiros) == 0, self.log[-15:]
        arquivo = f"tmp{os.getpid()}.raw"
        self.comando("set filetype=binary")
        self.comando("run " + arquivo)  # grava no disco enquanto simula: a RAM nao cresce com a duracao
        try:
            return em_passos_iguais(arquivo, vetores, np.arange(t0, t1 + passo / 2, passo))
        finally:
            os.remove(arquivo)


def em_passos_iguais(arquivo, vetores, t):
    """Le o arquivo binario do ngspice aos pedacos e devolve os vetores nos instantes t."""
    with open(arquivo, "rb") as bruto:
        linhas = []
        while not linhas or linhas[-1] != "Binary:":
            linhas.append(bruto.readline().decode("latin1").strip())
            assert len(linhas) < 1000, "arquivo do ngspice sem dados"
        inicio = bruto.tell()
    # com 9 algarismos o numero de pontos passa por cima da quebra de linha: "No. Points: 177000000Variables:"
    k = next(k for k, linha in enumerate(linhas) if linha.endswith("Variables:"))
    nomes = [linha.split()[1] for linha in linhas[k + 1 : -1]]
    colunas = [nomes.index(v if v in nomes else v[2:-1] + "#branch") for v in vetores]
    pontos = (os.path.getsize(arquivo) - inicio) // (8 * len(nomes))
    dados = np.memmap(arquivo, "<f8", "r", inicio, (pontos, len(nomes)))
    saida = np.empty((len(t), 1 + len(vetores)))
    saida[:, 0] = t
    pedaco, feitos = 1 << 20, 0
    for p in range(0, pontos - 1, pedaco):
        d = np.array(dados[p : p + pedaco + 1])  # 1 a mais: emenda com o proximo
        ate = len(t) if p + pedaco + 1 >= pontos else np.searchsorted(t, d[-1, 0])
        for j, c in enumerate(colunas):
            saida[feitos:ate, 1 + j] = np.interp(t[feitos:ate], d[:, 0], d[:, c])
        feitos = ate
    fim = dados[-1, 0]
    del dados  # o Windows so apaga o arquivo depois disso
    assert fim > t[-1] * 0.999, ("o ngspice parou antes do fim", fim)
    return saida
