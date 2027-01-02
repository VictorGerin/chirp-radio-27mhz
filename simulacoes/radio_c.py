"""O codigo C do radio (../codigo) chamado do Python. Precisa do gcc no PATH.

    posicoes, sentidos = monta(b"abc")            pacote_monta()
    tiques = intervalos(posicoes, sentidos)       tx_gera()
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
FALTA_SINAL, EXAMINOU_JANELA, TEM_PACOTE = range(3)  # radio_resposta_t, em radio.h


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


class PacoteC(C.Structure):  # pacote_t
    _fields_ = [
        ("n_dados", C.c_uint8),
        ("dados", C.c_uint8 * MAX_DADOS),
        ("desvio_cristais_q16", C.c_int32),
        ("sinal_volts_q16", C.c_int32),
        ("pior_destaque", C.c_int32),
        ("inicio_ultimo_chirp", C.c_uint32),
        ("consertados", C.c_uint8),
    ]


class RadioC(C.Structure):  # radio_t
    _fields_ = [
        ("anel_i", C.c_int16 * (2048 + 45)),
        ("anel_q", C.c_int16 * (2048 + 45)),
        ("passos_gravados", C.c_uint32),
        ("proxima_janela", C.c_uint32),
        ("volta_se_falso", C.c_uint32),
        ("proximo_chirp_q8", C.c_uint64),
        ("duracao_chirp_q8", C.c_int32),
        ("correcao_q16", C.c_int32),
        ("estado", C.c_uint8),
        ("esperas", C.c_uint8),
        ("fracos_seguidos", C.c_uint8),
        ("simbolos_lidos", C.c_uint16),
        ("simbolos_no_quadro", C.c_uint16),
        ("quadro", C.c_uint8 * MAX_QUADRO),
        ("pior_destaque", C.c_int32),
        ("soma_energia", C.c_int64),
        ("energia_preambulo", C.c_uint64),
        ("cont_alarmes", C.c_uint32),
        ("cont_crc_errado", C.c_uint32),
        ("cont_certos", C.c_uint32),
        ("cont_atrasos", C.c_uint32),
        ("cont_consertados", C.c_uint32),
        ("janela_i", C.c_int32 * NPOS),
        ("janela_q", C.c_int32 * NPOS),
    ]


class TxC(C.Structure):  # tx_t
    _fields_ = [
        ("posicoes", C.c_void_p),
        ("sentidos", C.c_void_p),
        ("fase_por_tique", C.c_int32),
        ("fase_ate_troca", C.c_int32),
        ("tiques_na_amostra", C.c_int32),
        ("n_chirps", C.c_uint16),
        ("chirp", C.c_uint16),
        ("amostra", C.c_uint16),
    ]


LIB = C.CDLL(compila())
VETOR_U16 = np.ctypeslib.ndpointer(np.uint16)
LIB.radio_adc.argtypes = [C.c_void_p, VETOR_U16, C.c_int]
LIB.radio_processa.argtypes = [C.c_void_p, C.POINTER(PacoteC)]
LIB.tx_gera.argtypes = [C.c_void_p, VETOR_U16, C.c_int]
assert C.sizeof(RadioC) == {7: 9616, 8: 10768}[SF], "radio_t mudou em radio.h: atualize RadioC"

# ---------- transmissao ----------


def monta(dados):
    """Dados de SF bits -> (posicao, sentido) de cada chirp; sentido +1 sobe, -1 desce."""
    posicoes, sentidos = (C.c_uint8 * MAX_CHIRPS)(), (C.c_int8 * MAX_CHIRPS)()
    n = LIB.pacote_monta(bytes(dados), len(dados), posicoes, sentidos)
    return list(posicoes[:n]), list(sentidos[:n])


def intervalos(posicoes, sentidos, por_vez=128):
    """O que o DMA entrega ao TIM2, em tiques, gerado em pedacos como na interrupcao."""
    n = len(posicoes)
    c_posicoes, c_sentidos = (C.c_uint8 * n)(*posicoes), (C.c_int8 * n)(*sentidos)
    tx, partes = TxC(), []
    LIB.tx_inicia(C.byref(tx), c_posicoes, c_sentidos, n)
    while True:
        recarga = np.empty(por_vez, np.uint16)
        fala = LIB.tx_gera(C.byref(tx), recarga, por_vez)
        partes.append(recarga[:fala].astype(int) + 1)
        if fala < por_vez:
            return np.concatenate(partes)


# ---------- recepcao ----------

# desvio em posicoes; sinal em volts no PA0; destaque = o menor do pacote; inicio do ultimo chirp, em passos
# de 8 leituras; consertados = simbolos que o Reed-Solomon corrigiu
Pacote = namedtuple("Pacote", "dados desvio sinal destaque inicio consertados")


class Receptor:
    def __init__(self):
        self.estado = RadioC()
        LIB.radio_inicia(C.byref(self.estado))

    def ouve(self, leituras):
        """Entrega as leituras em blocos, como o DMA; devolve os pacotes com CRC certo."""
        pacotes, pacote = [], PacoteC()
        leituras = np.ascontiguousarray(leituras[: len(leituras) // 8 * 8])
        for i in range(0, len(leituras), BLOCO_DMA):
            bloco = leituras[i : i + BLOCO_DMA]
            LIB.radio_adc(C.byref(self.estado), bloco, len(bloco))
            while (resposta := LIB.radio_processa(C.byref(self.estado), C.byref(pacote))) != FALTA_SINAL:
                if resposta == TEM_PACOTE:
                    pacotes.append(
                        Pacote(
                            dados=bytes(pacote.dados[: pacote.n_dados]),
                            desvio=pacote.desvio_cristais_q16 / 65536,
                            sinal=pacote.sinal_volts_q16 / 65536,
                            destaque=pacote.pior_destaque,
                            inicio=pacote.inicio_ultimo_chirp,
                            consertados=pacote.consertados,
                        )
                    )
        return pacotes
