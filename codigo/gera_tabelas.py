"""Gera tabelas.h: o FIR da etapa 2 (com a conversao para volts embutida) e o cosseno.

Uso: python gera_tabelas.py [arquivo_de_saida]
"""

import os
import sys

import numpy as np
from scipy.signal import freqz, remez

FS = 9e6 / 14 / 8  # amostras por segundo na entrada do FIR
PONTOS = 45
DESLOCAMENTO = 12
PASSA, CORTA = 6700, 9700  # Hz

MODELO = """/* gerado por gera_tabelas.py - nao editar */
#define FIR_DESL {desl}
/* metade do FIR simetrico de {pontos} pontos (Remez: passa ate 6,7 kHz, corta em 9,7 kHz).
 * Ja inclui 3,3/4096 e a escala da etapa 1: a saida sai em VOLTS, formato Q16. */
static const int16_t fir_meio[{n_fir}] = {{
    {fir}
}};
/* cosseno de uma volta em 512 pontos, Q15: exata para o chirp do SF8 e a do SF7 */
#define COS_BITS 9
static const int16_t tab_cos[1 << COS_BITS] = {{
    {cos}
}};
"""


def calcula_fir():
    h = remez(PONTOS, [0, PASSA, CORTA, FS / 2], [1, 0], weight=[1, 3], fs=FS)
    h /= h.sum()
    # a etapa 1 entrega amplitude x 4 (soma de 8 meias-ondas) x 2 (um bit a mais): dividir por 8
    c = np.round(h * (3.3 / 4096) / 8 * 65536 * 2**DESLOCAMENTO).astype(int)
    assert abs(c).max() < 32768 and (c == c[::-1]).all()
    # maior soma possivel: 2048 do ADC x 8 da etapa 1, com 30% de folga
    assert 2048 * 8 * 1.3 * abs(c).sum() < 2**31, "o FIR estoura 32 bits"
    return c


def em_linhas(valores, por_linha=8):
    linhas = (valores[i : i + por_linha] for i in range(0, len(valores), por_linha))
    return ",\n    ".join(",".join("%6d" % v for v in linha) for linha in linhas)


def mostra_resposta(c):
    w, h = freqz(c / c.sum(), worN=4096, fs=FS)
    db = 20 * np.log10(abs(h) + 1e-9)
    for f in (4000, 6000, 6700, 7500, 8036, 9000, 9700, 12000, 20000):
        print(f"{f:6d} Hz  {db[np.argmin(abs(w - f))]:6.1f} dB")


if __name__ == "__main__":
    padrao = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tabelas.h")
    fir = calcula_fir()
    meio = fir[: PONTOS // 2 + 1]
    cosseno = np.round(32767 * np.cos(2 * np.pi * np.arange(512) / 512)).astype(int)
    texto = MODELO.format(
        desl=DESLOCAMENTO, pontos=PONTOS, n_fir=len(meio), fir=em_linhas(meio), cos=em_linhas(cosseno)
    )
    with open(sys.argv[1] if len(sys.argv) > 1 else padrao, "w") as arquivo:
        arquivo.write(texto)
    mostra_resposta(fir)
