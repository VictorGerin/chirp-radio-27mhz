"""O sinal do radio em numeros: constantes, chirp ideal, onda do PA6, ruido e forca com a distancia.

Usado pelas simulacoes e pelo emulador do firmware. O ruido e estimado, nao medido.
"""

import json
import os

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))

CLOCK = 72e6  # tiques por segundo do STM32
PORTADORA = 27e6  # 3a harmonica dos 9 MHz do PA6
FS = 9e6 / 14  # amostras por segundo do ADC
FI = FS / 8  # centro do canal no PA0, 80,357 kHz
BW = FS / 40  # largura do chirp, 16,071 kHz
SF = int(os.environ.get("SF", 8))  # bits por chirp, 7 ou 8; o codigo C e compilado com o mesmo valor
NPOS = 2**SF  # posicoes de um chirp
AMOSTRAS_CHIRP = 40 * NPOS
TS = AMOSTRAS_CHIRP / FS  # duracao do chirp, 15,93 ms no SF8
TIQUES_AMOSTRA = 112  # tiques por amostra do ADC; tambem o intervalo de repouso do TIM2

GANHO = 267  # da antena ao PA0, simulado em circuito.py
REPOUSO = 2.25  # tensao parada do PA0
VCC = 3.3
RUIDO_ANTENA = np.hypot(18e-9, 6.5e-9) * np.sqrt(FS / 2)  # V: ar e receptor
RUIDO_ADC = 1.2e-3  # V


def sinal_na_antena(distancia):
    """Tensao de pico (V) que chega na antena, do modelo NEC2 guardado em antena_distancia.json."""
    with open(os.path.join(AQUI, "antena_distancia.json")) as arquivo:
        tabela = json.load(arquivo)
    return float(np.exp(np.interp(np.log(distancia), np.log(tabela["d"]), np.log(tabela["cm"]))))


# ---------- chirp ideal ----------


def fase_chirp(posicao, sobe, t):
    """Fase, em voltas e em relacao ao centro do canal, t segundos depois do comeco do chirp."""
    if not sobe:
        return BW / 2 * t - BW / TS / 2 * t * t
    f0 = posicao * BW / NPOS - BW / 2
    volta = (NPOS - posicao) / NPOS * TS  # onde a frequencia salta do topo para a base
    return f0 * t + BW / TS / 2 * t * t - BW * np.maximum(t - volta, 0)


def onda(posicoes, sentidos, n, inicio=0.0, ppm_tx=0.0, ppm_rx=0.0):
    """Pacote ideal visto pelo ADC do receptor: (fase em voltas, 1 enquanto ha sinal), n amostras.

    ppm_tx e ppm_rx sao os erros dos dois cristais.
    """
    t = (np.arange(n) / (FS * (1 + ppm_rx * 1e-6)) - inicio) * (1 + ppm_tx * 1e-6)
    fase = np.zeros(n)
    k = np.floor(t / TS).astype(int)
    ligado = (k >= 0) & (k < len(posicoes))
    for q, (posicao, sentido) in enumerate(zip(posicoes, sentidos)):
        a, b = np.searchsorted(t, [q * TS, (q + 1) * TS])
        fase[a:b] = fase_chirp(posicao, sentido > 0, t[a:b] - q * TS)
    desvio = PORTADORA * (ppm_tx - ppm_rx) * 1e-6
    return fase + FI * t + desvio * t, ligado


# ---------- onda real do PA6, tique a tique ----------

# o oscilador do receptor: 27 MHz sao 3/8 de volta por tique
OSCILADOR = np.exp(-2j * np.pi * 0.375 * np.arange(8)).astype(np.complex64)
# os dois filtros RC do receptor (2,2 k e 330 pF), a 72 MHz
POLO_RC = np.exp(-1 / (2200 * 330e-12 * CLOCK))
FILTRO_RC = [1 - POLO_RC], [1, -POLO_RC]
# o GANHO ja inclui a perda dos RC na FI: desfaz para nao contar duas vezes
COMPENSA_RC = abs(1 - POLO_RC * np.exp(-2j * np.pi * FI / CLOCK)) ** 2 / (1 - POLO_RC) ** 2


def nivel_pa6(intervalos):
    """0 ou 1 a cada tique: o TIM3 conta de 0 a 7, fica alto de 0 a 3 e zera a cada intervalo."""
    inicio = np.cumsum(intervalos) - intervalos
    contagem = (np.arange(intervalos.sum()) - np.repeat(inicio, intervalos)) & 7
    return (contagem < 4).astype(np.float32)


# ---------- ADC ----------


def le_adc(v, sorteio, ganho=GANHO, repouso=REPOUSO):
    """Tensao no PA0 -> leituras de 12 bits, com o ruido somado."""
    ruido = np.sqrt((RUIDO_ANTENA * ganho) ** 2 + RUIDO_ADC**2) * sorteio.standard_normal(len(v))
    return np.round(np.clip(v + repouso + ruido, 0, VCC) / VCC * 4095).astype(np.uint16)
