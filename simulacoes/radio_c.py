"""O codigo C do radio (../codigo) chamado do Python. Precisa do gcc no PATH.

    posicoes, tipos = monta(b"abc")            pacote_monta()
    tiques = intervalos(posicoes, tipos)       tx_gera()
    pacotes = Receptor().ouve(leituras)        radio_adc() e radio_processa()
"""

import ctypes as C
import glob
import os
import shutil
import subprocess
from collections import namedtuple

import numpy as np

from sinal import NPOS, SF

AQUI = os.path.dirname(os.path.abspath(__file__))
CODIGO = os.path.join(AQUI, "..", "codigo")
FONTES = [os.path.join(CODIGO, nome) for nome in ("radio.c", "pacote.c", "reed_solomon.c", "tx.c")]
MAX_DADOS = NPOS - 1
MAX_QUADRO = 3 + MAX_DADOS + 2 + 8
MAX_CHIRPS = 3 + MAX_QUADRO
BLOCO_DMA = 640  # amostras que o DMA entrega por vez
FALTA_SINAL, FEZ_PASSO, TEM_PACOTE = range(3)  # radio_passo_t, em radio.h


def compila():
    """Compila a biblioteca em saida/, se o codigo mudou desde a ultima vez."""
    pasta = os.path.join(AQUI, "saida")
    os.makedirs(pasta, exist_ok=True)
    lib = os.path.join(pasta, f"libradio_sf{SF}" + (".dll" if os.name == "nt" else ".so"))
    mudou = max(os.path.getmtime(f) for f in FONTES + glob.glob(os.path.join(CODIGO, "*.h")))
    if os.path.exists(lib) and os.path.getmtime(lib) >= mudou:
        return lib
    gcc = shutil.which("gcc")
    assert gcc, "gcc nao encontrado no PATH"
    ambiente = {k: v for k, v in os.environ.items() if k != "C_INCLUDE_PATH"}
    ambiente["PATH"] = os.path.dirname(gcc) + os.pathsep + ambiente["PATH"]  # as DLLs do proprio gcc primeiro
    opcoes = ["-std=c99", f"-DSF={SF}", "-O2", "-shared", "-fPIC", "-static-libgcc"]
    subprocess.run([gcc, *opcoes, "-o", lib, *FONTES], check=True, env=ambiente)
    return lib


# ---------- as mesmas estruturas de radio.h e tx.h ----------


class PacoteC(C.Structure):
    _fields_ = [
        ("n", C.c_uint8),
        ("dados", C.c_uint8 * MAX_DADOS),
        ("desvio_q16", C.c_int32),
        ("sinal_q16", C.c_int32),
        ("relacao", C.c_int32),
        ("inicio", C.c_uint32),
        ("consertados", C.c_uint8),
    ]


class RadioC(C.Structure):
    _fields_ = [
        ("re", C.c_int16 * (2048 + 45)),
        ("im", C.c_int16 * (2048 + 45)),
        ("escrito", C.c_uint32),
        ("t", C.c_uint32),
        ("t_volta", C.c_uint32),
        ("inicio_q8", C.c_uint64),
        ("passo_q8", C.c_int32),
        ("desvio_q16", C.c_int32),
        ("corr_q16", C.c_int32),
        ("estado", C.c_uint8),
        ("fracos", C.c_uint8),
        ("conta", C.c_uint16),
        ("total", C.c_uint16),
        ("quadro", C.c_uint8 * MAX_QUADRO),
        ("relacao", C.c_int32),
        ("soma_pico", C.c_int64),
        ("e_ref", C.c_uint64),
        ("cont_alarme", C.c_uint32),
        ("cont_crc_ruim", C.c_uint32),
        ("cont_ok", C.c_uint32),
        ("cont_atraso", C.c_uint32),
        ("cont_consertados", C.c_uint32),
        ("x", C.c_int32 * NPOS),
        ("y", C.c_int32 * NPOS),
    ]


class TxC(C.Structure):
    _fields_ = [
        ("simb", C.c_void_p),
        ("tipo", C.c_void_p),
        ("passo", C.c_int32),
        ("resta", C.c_int32),
        ("tiques", C.c_int32),
        ("n", C.c_uint16),
        ("chirp", C.c_uint16),
        ("amostra", C.c_uint16),
    ]


LIB = C.CDLL(compila())
VETOR_U16 = np.ctypeslib.ndpointer(np.uint16)
LIB.radio_adc.argtypes = [C.c_void_p, VETOR_U16, C.c_int]
LIB.radio_processa.argtypes = [C.c_void_p, C.POINTER(PacoteC)]
LIB.tx_gera.argtypes = [C.c_void_p, VETOR_U16, C.c_int]
assert C.sizeof(RadioC) == {7: 9624, 8: 10776}[SF], "radio_t mudou em radio.h: atualize RadioC"

# ---------- transmissao ----------


def monta(dados):
    """Dados de SF bits -> (posicao, tipo) de cada chirp; tipo +1 sobe, -1 desce."""
    posicoes, tipos = (C.c_uint8 * MAX_CHIRPS)(), (C.c_int8 * MAX_CHIRPS)()
    n = LIB.pacote_monta(bytes(dados), len(dados), posicoes, tipos)
    return list(posicoes[:n]), list(tipos[:n])


def intervalos(posicoes, tipos, por_vez=128):
    """O que o DMA entrega ao TIM2, em tiques, gerado em pedacos como na interrupcao."""
    n = len(posicoes)
    c_posicoes, c_tipos = (C.c_uint8 * n)(*posicoes), (C.c_int8 * n)(*tipos)
    tx, partes = TxC(), []
    LIB.tx_inicia(C.byref(tx), c_posicoes, c_tipos, n)
    while True:
        recarga = np.empty(por_vez, np.uint16)
        fala = LIB.tx_gera(C.byref(tx), recarga, por_vez)
        partes.append(recarga[:fala].astype(int) + 1)
        if fala < por_vez:
            return np.concatenate(partes)


# ---------- recepcao ----------

# consertados = simbolos que o Reed-Solomon corrigiu; desvio em posicoes; sinal em volts no PA0; inicio em passos de 8 amostras
Pacote = namedtuple("Pacote", "dados desvio sinal relacao inicio consertados")


class Receptor:
    def __init__(self):
        self.estado = RadioC()
        LIB.radio_inicia(C.byref(self.estado))

    def ouve(self, leituras):
        """Entrega as leituras em blocos, como o DMA; devolve os pacotes com CRC certo."""
        pacotes, p = [], PacoteC()
        leituras = np.ascontiguousarray(leituras[: len(leituras) // 8 * 8])
        for i in range(0, len(leituras), BLOCO_DMA):
            bloco = leituras[i : i + BLOCO_DMA]
            LIB.radio_adc(C.byref(self.estado), bloco, len(bloco))
            while (passo := LIB.radio_processa(C.byref(self.estado), C.byref(p))) != FALTA_SINAL:
                if passo == TEM_PACOTE:
                    dados = bytes(p.dados[: p.n])
                    pacotes.append(
                        Pacote(
                            dados, p.desvio_q16 / 65536, p.sinal_q16 / 65536, p.relacao, p.inicio, p.consertados
                        )
                    )
        return pacotes
