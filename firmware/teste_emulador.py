"""Dois modulos emulados (Cortex-M3) rodando o firmware compilado e conversando por um canal com ruido.

Uso: python teste_emulador.py radio27.elf [distancia_m] [segundos] [comandos]
comandos: letras digitadas na serial do modulo A aos 40 ms; ms = mede e estado, g = pacote grande
Precisa: pip install unicorn numpy scipy, e o arm-none-eabi-gcc no PATH.

O Unicorn executa so as instrucoes. Os perifericos sao um modelo simples escrito a partir do manual RM0008.
Confere a logica e os registradores; nao substitui a bancada. Tempo de CPU: supoe 1,5 ciclo por instrucao.
"""

import os
import struct
import subprocess
import sys
import tempfile

import numpy as np
from scipy.signal import lfilter
from unicorn import (
    UC_ARCH_ARM,
    UC_HOOK_MEM_READ,
    UC_HOOK_MEM_WRITE,
    UC_MODE_MCLASS,
    UC_MODE_THUMB,
    Uc,
    UcError,
)
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_XPSR

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "simulacoes"))
from sinal import (
    CLOCK,
    COMPENSA_RC,
    FILTRO_RC,
    GANHO,
    OSCILADOR,
    TIQUES_AMOSTRA,
    le_adc,
    nivel_pa6,
    sinal_na_antena,
)

AMOSTRAS = 640  # meia memoria do ADC
BLOCO = AMOSTRAS * TIQUES_AMOSTRA  # em tiques, cerca de 1 ms
TIQUES_MS = 72000
CICLOS_POR_INSTRUCAO = 1.5
METADE_TX = 256  # bytes: 128 intervalos

# ---------- memoria e registradores usados ----------
FLASH, RAM, SISTEMA, PERIFERICOS, NUCLEO = 0x08000000, 0x20000000, 0x1FFFF000, 0x40000000, 0xE0000000
UID = 0x1FFFF7E8  # numero de serie
FIM = 0x08800000  # endereco falso: chegar aqui = a interrupcao terminou
REGIOES = (
    (FLASH, 0x10000),
    (FIM, 0x1000),
    (RAM, 0x5000),
    (SISTEMA, 0x1000),
    (PERIFERICOS, 0x30000),
    (NUCLEO, 0x100000),
)

TIM2, TIM3 = 0x40000000, 0x40000400
TIM_CR1, TIM_CR2, TIM_SMCR, TIM_DIER, TIM_CCMR1, TIM_CCER, TIM_ARR, TIM_CCR1 = (
    0,
    4,
    8,
    0x0C,
    0x18,
    0x20,
    0x2C,
    0x34,
)
GPIOA_CRL, GPIOA_CRH, GPIOC_CRH = 0x40010800, 0x40010804, 0x40011004
ADC_CR2, ADC_SMPR2, ADC_DR = 0x40012408, 0x40012410, 0x4001244C
USART_SR, USART_DR, USART_BRR, USART_CR1 = 0x40013800, 0x40013804, 0x40013808, 0x4001380C
DMA_ISR, DMA_IFCR = 0x40020000, 0x40020004
DMA_CCR1, DMA_CPAR1, DMA_CMAR1, DMA_CPAR2, DMA_CMAR2 = (
    0x40020008,
    0x40020010,
    0x40020014,
    0x40020024,
    0x40020028,
)
RCC_CR, RCC_CFGR, FLASH_ACR = 0x40021000, 0x40021004, 0x40022000

SERIAL_LIVRE, SERIAL_CHEGOU = 0xC0, 0xE0  # USART_SR: pode mandar; e tambem ha letra para ler
AVISO_ADC = 0x4, 0x2  # DMA_ISR do canal 1: primeira e segunda metade prontas
AVISO_TX = 0x40, 0x20  # idem, canal 2


class Modulo:
    """Uma Blue Pill com o firmware dentro."""

    def __init__(self, elf, serie):
        self.simbolos = le_simbolos(elf)
        self.cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        for endereco, tamanho in REGIOES:
            self.cpu.mem_map(endereco, tamanho)
        programa = le_programa(elf)
        self.cpu.mem_write(FLASH, programa)
        self.cpu.mem_write(FIM, b"\xfe\xe7" * 8)  # instrucao que salta para si mesma
        self.cpu.mem_write(UID, struct.pack("<III", serie, serie * 77777 & 0xFFFFFFFF, 0x12345678))
        self.grava(USART_SR, SERIAL_LIVRE)

        # serial
        self.agora = 0.0  # segundos, para carimbar o texto
        self.texto = ""
        self.digitado = []  # letras que o usuario mandou
        # fala
        self.falando = False
        self.falas = 0
        self.metade = 0  # qual metade de tx_mem o DMA esta lendo
        self.foto = b""  # o que havia nela quando comecou
        self.dura = self.gasto = 0  # tiques desta metade: total e ja passados
        self.intervalos = []  # do TIM2, os que comecaram neste bloco
        self.antes = 0  # tiques de silencio antes da fala, neste bloco
        # escuta e tempo
        self.adc_ligado = False
        self.blocos_adc = 0
        self.resto_ms = 0

        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.escreveu, begin=PERIFERICOS, end=0x4002FFFF)
        # sem observar o USART_DR: leitura condicional observada confunde o unicorn (estado IT velho)
        self.cpu.hook_add(UC_HOOK_MEM_READ, self.vai_ler, begin=PERIFERICOS, end=USART_SR)
        self.cpu.hook_add(UC_HOOK_MEM_READ, self.vai_ler, begin=DMA_ISR, end=0x4002FFFF)

        pilha, partida = struct.unpack("<II", programa[:8])
        self.cpu.reg_write(UC_ARM_REG_SP, pilha)
        self.pc = partida | 1

    def le(self, endereco):
        return struct.unpack("<I", self.cpu.mem_read(endereco, 4))[0]

    def grava(self, endereco, valor):
        self.cpu.mem_write(endereco, struct.pack("<I", valor & 0xFFFFFFFF))

    # ---------- perifericos ----------

    def vai_ler(self, cpu, acesso, endereco, tamanho, valor, _):
        """O programa vai ler um registrador: poe nele o que o hardware poria."""
        if endereco == RCC_CR:  # cristal e PLL ficam prontos na hora
            self.grava(RCC_CR, self.le(RCC_CR) | (self.le(RCC_CR) & 0x01010000) << 1)
        elif endereco == RCC_CFGR:  # o relogio pedido ja esta em uso
            v = self.le(RCC_CFGR)
            self.grava(RCC_CFGR, v & ~0xC | (v & 3) << 2)
        elif endereco == ADC_CR2:  # calibracao pronta
            self.grava(ADC_CR2, self.le(ADC_CR2) & ~0xC)
        elif endereco == USART_SR:  # cada leitura do estado entrega uma letra
            self.grava(USART_SR, SERIAL_CHEGOU if self.digitado else SERIAL_LIVRE)
            if self.digitado:
                self.grava(USART_DR, ord(self.digitado.pop(0)))

    def escreveu(self, cpu, acesso, endereco, tamanho, valor, _):
        """O programa escreveu em um registrador: faz o que o hardware faria."""
        if endereco == USART_DR:
            if self.texto[-1:] in ("", "\n") and valor > 13:
                self.texto += f"{self.agora:6.3f} s  "
            self.texto += chr(valor & 255)
        elif endereco == ADC_CR2 and valor & 0x103 == 0x103:  # ligado, continuo, com DMA
            self.adc_ligado = True
        elif endereco == TIM2 + TIM_DIER and valor == 0x100:  # o TIM2 passa a pedir intervalos ao DMA
            self.falando = True
            self.falas += 1
            self.metade = 0
            self.comeca_metade()
        elif endereco == TIM2 + TIM_DIER and valor == 0:
            self.falando = False
        elif endereco == DMA_IFCR:  # escrever 1 apaga o aviso
            self.grava(DMA_ISR, self.le(DMA_ISR) & ~valor)

    def le_metade(self):
        return bytes(self.cpu.mem_read(self.simbolos["tx_mem"] + METADE_TX * self.metade, METADE_TX))

    def comeca_metade(self):
        """O DMA comeca a ler esta metade: guarda o conteudo e quanto tempo ele dura."""
        self.foto = self.le_metade()
        self.intervalos.append(np.frombuffer(self.foto, np.uint16).astype(int) + 1)
        self.dura = int(self.intervalos[-1].sum())
        self.gasto = 0

    def termina_metade(self):
        assert self.le_metade() == self.foto, "a memoria da fala mudou enquanto era lida"
        self.grava(DMA_ISR, self.le(DMA_ISR) | AVISO_TX[self.metade])
        self.metade ^= 1
        self.comeca_metade()
        self.interrompe("DMA1_Channel2_IRQHandler")
        if not self.falando:  # a interrupcao calou: esta metade nao foi ao ar
            self.intervalos.pop()

    # ---------- processador ----------

    def executa(self, tiques):
        n = max(1, int(tiques / CICLOS_POR_INSTRUCAO))
        try:
            while True:
                self.cpu.emu_start(self.pc, FIM + 0x800, count=n)
                self.pc = self.cpu.reg_read(UC_ARM_REG_PC) | 1
                if not self.cpu.reg_read(UC_ARM_REG_XPSR) & 0x0600FC00:
                    break
                n = 1  # nao para no meio de um bloco IT
        except UcError as erro:
            regs = {"PC": UC_ARM_REG_PC, "LR": UC_ARM_REG_LR, "XPSR": UC_ARM_REG_XPSR}
            sys.exit(f"{erro} " + " ".join(f"{nome} {self.cpu.reg_read(r):#x}" for nome, r in regs.items()))

    def interrompe(self, rotina):
        """Roda uma interrupcao inteira, sem gastar tempo do programa."""
        contexto = self.cpu.context_save()
        self.cpu.reg_write(UC_ARM_REG_LR, FIM | 1)
        self.cpu.emu_start(self.simbolos[rotina] | 1, FIM)
        self.cpu.context_restore(contexto)

    # ---------- tempo ----------

    def avanca(self):
        """Roda um bloco de 640 amostras; o que foi ao ar fica em self.antes e self.intervalos."""
        t, self.intervalos, self.antes = 0, [], 0
        while t < BLOCO:
            if self.falando:
                d = min(self.dura - self.gasto, BLOCO - t)
                self.executa(d)
                self.gasto += d
                if self.gasto >= self.dura:
                    self.termina_metade()
                t += d
            else:
                d = min(2000, BLOCO - t)
                self.executa(d)
                t += d
                if self.falando:  # comecou a falar agora
                    self.antes = t & ~7
        self.resto_ms += BLOCO
        while self.resto_ms >= TIQUES_MS:
            self.resto_ms -= TIQUES_MS
            self.interrompe("SysTick_Handler")
        for _ in range(11):  # letras que cabem em 1 ms a 115200
            if self.le(USART_CR1) & 0x80:
                self.interrompe("USART1_IRQHandler")

    def recebe(self, leituras):
        """O ADC encheu meia memoria com estas leituras."""
        if not self.adc_ligado:
            return
        metade = self.blocos_adc & 1
        self.blocos_adc += 1
        self.cpu.mem_write(self.simbolos["adc_mem"] + 2 * AMOSTRAS * metade, leituras.astype("<u2").tobytes())
        self.grava(DMA_ISR, self.le(DMA_ISR) | AVISO_ADC[metade])
        self.interrompe("DMA1_Channel1_IRQHandler")


def le_simbolos(elf):
    """{nome: endereco} das funcoes e variaveis do programa."""
    saida = subprocess.run(["arm-none-eabi-nm", elf], capture_output=True, text=True, check=True).stdout
    colunas = [linha.split() for linha in saida.splitlines()]
    return {c[2]: int(c[0], 16) for c in colunas if len(c) == 3}


def le_programa(elf):
    with tempfile.TemporaryDirectory() as pasta:
        binario = os.path.join(pasta, "fw.bin")
        subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", elf, binario], check=True)
        with open(binario, "rb") as arquivo:
            return arquivo.read()


class Ar:
    """O caminho do PA6 de um modulo ate as leituras do ADC do outro."""

    def __init__(self, amplitude, sorteio):
        nove_megas = (np.arange(8) < 4) * OSCILADOR
        self.ganho = amplitude / abs(nove_megas.mean()) * COMPENSA_RC
        self.filtros = [np.zeros(1, complex)] * 2
        self.fila = np.zeros(0, np.float32)  # nivel do PA6, tique a tique, ainda nao usado
        self.sorteio = sorteio

    def passa(self, intervalos, antes, surdo):
        """surdo: quem ouve esta falando, entao so recebe ruido."""
        if intervalos:
            silencio = [np.full(antes // 8, 8)]
            self.fila = np.concatenate([self.fila, nivel_pa6(np.concatenate(silencio + intervalos))])
        falta = BLOCO - len(self.fila)
        if falta > 0:  # sem fala, 9 MHz parados
            parado = np.tile(np.float32([1, 1, 1, 1, 0, 0, 0, 0]), -(-falta // 8))
            self.fila = np.concatenate([self.fila, parado])
        nivel, self.fila = self.fila[:BLOCO], self.fila[BLOCO:]
        y = nivel * np.tile(OSCILADOR, BLOCO // 8)
        for i in range(2):
            y, self.filtros[i] = lfilter(*FILTRO_RC, y, zi=self.filtros[i])
        v = y[::TIQUES_AMOSTRA].real * (0 if surdo else self.ganho)
        return le_adc(v, self.sorteio)


def confere_registradores(m):
    """O que o programa configurou, contra os valores tirados a mao do manual RM0008."""
    esperado = {
        "HSE x9, APB1/2, ADC/8, PLL em uso": (RCC_CFGR, 0x001DC40A),
        "2 esperas na flash": (FLASH_ACR, 0x12),
        "TIM3 recarga": (TIM3 + TIM_ARR, 7),
        "TIM3 metade alta": (TIM3 + TIM_CCR1, 4),
        "TIM3 PWM1": (TIM3 + TIM_CCMR1, 0x60),
        "TIM3 saida": (TIM3 + TIM_CCER, 1),
        "TIM3 zerado pelo TIM2": (TIM3 + TIM_SMCR, 0x14),
        "TIM3 ligado": (TIM3 + TIM_CR1, 1),
        "TIM2 repouso 112": (TIM2 + TIM_ARR, 111),
        "TIM2 avisa no estouro": (TIM2 + TIM_CR2, 0x20),
        "TIM2 ligado, recarga em espera": (TIM2 + TIM_CR1, 0x85),
        "PA0 analogico, PA6 timer": (GPIOA_CRL, 0x0B000000),
        "PA9 e PA10 serial": (GPIOA_CRH, 0x000008B0),
        "PC13 saida": (GPIOC_CRH, 0x00200000),
        "ADC 1,5 ciclo": (ADC_SMPR2, 0),
        "ADC continuo com DMA": (ADC_CR2, 0x103),
        "DMA1 canal 1": (DMA_CCR1, 0x25A7),
        "canal 1 le o ADC": (DMA_CPAR1, ADC_DR),
        "canal 1 grava em adc_mem": (DMA_CMAR1, m.simbolos["adc_mem"]),
        "canal 2 escreve no TIM2": (DMA_CPAR2, TIM2 + TIM_ARR),
        "canal 2 le tx_mem": (DMA_CMAR2, m.simbolos["tx_mem"]),
        "serial 115200": (USART_BRR, 625),
    }
    errados = [f"{nome}: {m.le(r):#x}, esperado {v:#x}" for nome, (r, v) in esperado.items() if m.le(r) != v]
    assert not errados, errados
    print("registradores:", len(esperado), "conferidos")


def conversa(elf, distancia, segundos, comandos):
    amplitude = sinal_na_antena(distancia) * GANHO
    print(f"{distancia} m, sinal de {amplitude * 1e3:.2f} mV no PA0, {segundos} s")
    a, b = Modulo(elf, 1111), Modulo(elf, 2222)
    sorteio = np.random.default_rng(1)
    a_para_b, b_para_a = Ar(amplitude, sorteio), Ar(amplitude, sorteio)
    for k in range(int(segundos * CLOCK / BLOCO)):
        a.agora = b.agora = k * BLOCO / CLOCK
        a.avanca()
        b.avanca()
        para_b = a_para_b.passa(a.intervalos, a.antes, surdo=b.falando)
        para_a = b_para_a.passa(b.intervalos, b.antes, surdo=a.falando)
        a.recebe(para_a)
        b.recebe(para_b)
        if k == 40:
            confere_registradores(a)
            a.digitado = list(comandos)
    a.digitado, b.digitado = ["s"], ["s"]  # estado no fim
    for _ in range(40):
        for m in (a, b):
            m.avanca()
            m.recebe(le_adc(np.zeros(AMOSTRAS), sorteio))
    for nome, m in (("A", a), ("B", b)):
        print(f"--- {nome}: falou {m.falas} vezes\n" + m.texto.replace("\r", ""))


if __name__ == "__main__":
    conversa(
        sys.argv[1],
        distancia=int(sys.argv[2]) if len(sys.argv) > 2 else 80,
        segundos=float(sys.argv[3]) if len(sys.argv) > 3 else 4,
        comandos=sys.argv[4] if len(sys.argv) > 4 else "ms",
    )
