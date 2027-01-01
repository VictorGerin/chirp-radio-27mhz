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

    def simula(self, linhas, vetores):
        """Roda um circuito com .tran; devolve uma coluna de tempo e uma para cada vetor, em passos iguais."""
        if self.usado:
            for c in ("destroy all", "remcirc", "delete all"):
                self.comando(c)
        self.usado = True
        lista = " ".join(vetores)
        self.comando("save " + lista)
        linhas = [x for linha in linhas for x in linha.split("\n")]
        ponteiros = (C.c_char_p * (len(linhas) + 1))(*[x.encode() for x in linhas], None)
        assert self.dll.ngSpice_Circ(ponteiros) == 0, self.log[-15:]
        self.comando("run")
        self.comando("linearize " + lista)
        arquivo = f"tmp{os.getpid()}.txt"
        self.comando(f"wrdata {arquivo} {lista}")
        a = np.loadtxt(arquivo)
        os.remove(arquivo)
        return np.c_[a[:, 0], a[:, 1::2]]  # o ngspice repete o tempo antes de cada vetor
