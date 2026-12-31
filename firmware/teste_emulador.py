"""Dois modulos emulados (Cortex-M3) rodando o firmware compilado e conversando por um canal com ruido.
Uso: python teste_emulador.py radio27.elf [distancia_m] [segundos]     precisa: pip install unicorn numpy scipy
Os perifericos sao um modelo simples escrito a partir do manual. Confere a logica e os registradores,
nao substitui a bancada. Tempo de CPU: supoe 1,5 ciclo por instrucao."""
import os, re, struct, subprocess, sys, tempfile
import numpy as np
from scipy.signal import lfilter
from unicorn import Uc, UcError, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ, UC_HOOK_CODE
from unicorn.arm_const import *
CK, BLOCO, CPI = 72e6, 71680, 1.5                     # BLOCO = 640 amostras do ADC em tiques
RCC, FLASHR, TIM2, TIM3, GPIOA, GPIOC, ADC1, DMA, USART = (0x40021000, 0x40022000, 0x40000000, 0x40000400, 0x40010800,
                                                           0x40011000, 0x40012400, 0x40020000, 0x40013800)
TRAP = 0x08800000


class Modulo:
    def __init__(s, elf, serie):
        nm = subprocess.run(["arm-none-eabi-nm", elf], capture_output=True, text=True, check=True).stdout
        s.sim = {l.split()[-1]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
        b = os.path.join(tempfile.mkdtemp(), "fw.bin"); subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", elf, b], check=True)
        u = s.u = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        for a, n in ((0x08000000, 0x10000), (TRAP, 0x1000), (0x20000000, 0x5000), (0x1FFFF000, 0x1000), (0x40000000, 0x30000), (0xE0000000, 0x100000)):
            u.mem_map(a, n)
        img = open(b, "rb").read(); u.mem_write(0x08000000, img); u.mem_write(TRAP, b"\xfe\xe7" * 8)
        u.mem_write(0x1FFFF7E8, struct.pack("<III", serie, serie * 77777 & 0xFFFFFFFF, 0x12345678))
        s.txt = ""; s.chega = []; s.fala = False; s.ivs = []; s.tx_t = 0; s.metade = 0; s.foto = None; s.trocas = 0; s.isr = {}; s.falas = 0; s.agora = 0
        u.hook_add(UC_HOOK_MEM_WRITE, s.escreve, begin=0x40000000, end=0x4002FFFF)
        # sem observar o USART->DR: leitura condicional observada confunde o unicorn (estado IT velho)
        u.hook_add(UC_HOOK_MEM_READ, s.le, begin=0x40000000, end=USART); u.hook_add(UC_HOOK_MEM_READ, s.le, begin=DMA, end=0x4002FFFF)
        sp, pc = struct.unpack("<II", img[:8]); u.reg_write(UC_ARM_REG_SP, sp); s.pc = pc | 1
        s.wr(USART, 0xC0); s.escuta = False; s.t = 0; s.sobra_ms = 0

    def rd(s, a): return struct.unpack("<I", s.u.mem_read(a, 4))[0]
    def wr(s, a, v): s.u.mem_write(a, struct.pack("<I", v & 0xFFFFFFFF))

    def le(s, u, acesso, a, n, v, _):
        if a == RCC: s.wr(RCC, s.rd(RCC) | (s.rd(RCC) & 0x01010000) << 1)          # cristal e PLL prontos
        elif a == RCC + 4: c = s.rd(a); s.wr(a, c & ~0xC | (c & 3) << 2)
        elif a == ADC1 + 8: s.wr(a, s.rd(a) & ~0xC)                                 # calibracao pronta
        elif a == USART:                                                            # cada leitura do estado entrega uma letra
            s.wr(a, 0xE0 if s.chega else 0xC0)
            if s.chega: s.wr(a + 4, ord(s.chega.pop(0)))

    def escreve(s, u, acesso, a, n, v, _):
        if a == USART + 4:
            if s.txt[-1:] in ("", "\n") and v > 13: s.txt += f"{s.agora:6.3f} s  "
            s.txt += chr(v & 255)
        elif a == ADC1 + 8 and v & 0x103 == 0x103: s.escuta = True
        elif a == TIM2 + 0xC and v == 0x100: s.fala = True; s.falas += 1; s.metade = 0; s.tx_t = 0; s.pega()
        elif a == TIM2 + 0xC and v == 0: s.fala = False
        elif a == DMA + 4: s.wr(DMA, s.rd(DMA) & ~v)

    def pega(s):
        """o DMA comeca a ler esta metade: guarda o conteudo e quanto tempo ele dura"""
        s.foto = bytes(s.u.mem_read(s.sim["tx_mem"] + 256 * s.metade, 256))
        s.ivs.append(np.frombuffer(s.foto, np.uint16).astype(int) + 1); s.dura = int(s.ivs[-1].sum())

    def roda(s, tiques):
        n = max(1, int(tiques / CPI))
        try:
            while True:
                s.u.emu_start(s.pc, TRAP + 0x800, count=n); s.pc = s.u.reg_read(UC_ARM_REG_PC) | 1
                if not s.u.reg_read(UC_ARM_REG_XPSR) & 0x0600FC00: break       # nao para no meio de um bloco IT
                n = 1
        except UcError as e: sys.exit(f"{e} XPSR {s.u.reg_read(UC_ARM_REG_XPSR):#x} em {s.u.reg_read(UC_ARM_REG_PC):#x}, LR {s.u.reg_read(UC_ARM_REG_LR):#x}")

    def irq(s, nome):
        c = s.u.context_save(); s.u.reg_write(UC_ARM_REG_LR, TRAP | 1)
        s.u.emu_start(s.sim[nome] | 1, TRAP); s.u.context_restore(c)

    def bloco(s):
        """avanca 640 amostras; devolve os intervalos do TIM2 que comecaram neste bloco"""
        t, s.ivs, s.antes = 0, [], 0
        while t < BLOCO:
            if s.fala:
                d = min(s.dura - s.tx_t, BLOCO - t); s.roda(d); t += d; s.tx_t += d
                if s.tx_t >= s.dura:
                    agora = bytes(s.u.mem_read(s.sim["tx_mem"] + 256 * s.metade, 256))
                    assert agora == s.foto, "a memoria da fala mudou enquanto era lida"
                    s.wr(DMA, s.rd(DMA) | (0x40 if s.metade == 0 else 0x20)); s.metade ^= 1; s.tx_t = 0
                    s.pega(); s.irq("DMA1_Channel2_IRQHandler")
                    if not s.fala: s.ivs.pop()
            else:
                d = min(2000, BLOCO - t); s.roda(d); t += d
                if s.fala: s.antes = t & ~7                                         # silencio antes da fala, neste bloco
        s.sobra_ms += BLOCO
        while s.sobra_ms >= 72000: s.sobra_ms -= 72000; s.irq("SysTick_Handler")
        for _ in range(11):
            if s.rd(USART + 0xC) & 0x80: s.irq("USART1_IRQHandler")
        return s.ivs

    def amostras(s, x):
        if not s.escuta: return
        m = s.t & 1; s.t += 1
        s.u.mem_write(s.sim["adc_mem"] + 1280 * m, x.astype("<u2").tobytes())
        s.wr(DMA, s.rd(DMA) | (2 if m else 4)); s.irq("DMA1_Channel1_IRQHandler")


class Ar:
    """PA6 de um modulo -> amostras do ADC do outro"""
    OSC = np.exp(-2j * np.pi * .375 * np.arange(8)).astype(np.complex64)

    def __init__(s, amp, r):
        s.a = np.exp(-1 / (2200 * 330e-12 * CK)); s.z = [np.zeros(1, complex)] * 2; s.fila = np.zeros(0, np.float32); s.k = 0; s.r = r
        w = ((np.arange(8) < 4) * s.OSC).mean(); s.g = amp / abs(w) * abs(1 - s.a * np.exp(-2j * np.pi / 896)) ** 2 / (1 - s.a) ** 2

    def passa(s, ivs, surdo, antes=0):
        if ivs:
            if antes: ivs = [np.full(antes // 8, 8)] + ivs
            p = np.concatenate(ivs); ini = np.cumsum(p) - p
            s.fila = np.concatenate([s.fila, (((np.arange(p.sum()) - np.repeat(ini, p)) & 7) < 4).astype(np.float32)])
        n = BLOCO - len(s.fila)
        if n > 0: s.fila = np.concatenate([s.fila, np.tile(np.float32([1, 1, 1, 1, 0, 0, 0, 0]), n // 8 + 1)[:n + (-n % 8)]])
        w, s.fila = s.fila[:BLOCO], s.fila[BLOCO:]
        y = w * np.tile(s.OSC, BLOCO // 8)                                          # BLOCO e multiplo de 8
        for i in range(2): y, s.z[i] = lfilter([1 - s.a], [1, -s.a], y, zi=s.z[i])
        v = 2.25 + (0 if surdo else 1) * s.g * y[::112].real + np.hypot(19.1e-9 * np.sqrt(9e6 / 28) * 267, 1.2e-3) * s.r.standard_normal(640)
        return np.round(np.clip(v, 0, 3.3) / 3.3 * 4095).astype(np.uint16)


def confere(m):
    """registradores contra o manual RM0008"""
    esp = {"HSE x9, APB1/2, ADC/8, PLL em uso": (RCC + 4, 0x001DC40A), "2 esperas na flash": (FLASHR, 0x12),
           "TIM3 recarga": (TIM3 + 0x2C, 7), "TIM3 metade alta": (TIM3 + 0x34, 4), "TIM3 PWM1": (TIM3 + 0x18, 0x60), "TIM3 saida": (TIM3 + 0x20, 1),
           "TIM3 zerado pelo TIM2": (TIM3 + 8, 0x14), "TIM3 ligado": (TIM3, 1), "TIM2 repouso 112": (TIM2 + 0x2C, 111),
           "TIM2 avisa no estouro": (TIM2 + 4, 0x20), "TIM2 ligado, recarga em espera": (TIM2, 0x85),
           "PA0 analogico, PA6 timer": (GPIOA, 0x0B000000), "PA9 e PA10 serial": (GPIOA + 4, 0x000008B0), "PC13 saida": (GPIOC + 4, 0x00200000),
           "ADC 1,5 ciclo": (ADC1 + 0x10, 0), "ADC continuo com DMA": (ADC1 + 8, 0x103), "DMA1 canal 1": (DMA + 8, 0x25A7 & ~0x2),
           "canal 1 le o ADC": (DMA + 0x10, ADC1 + 0x4C), "canal 1 grava em adc_mem": (DMA + 0x14, m.sim["adc_mem"]),
           "canal 2 escreve no TIM2": (DMA + 0x24, TIM2 + 0x2C), "canal 2 le tx_mem": (DMA + 0x28, m.sim["tx_mem"]), "serial 115200": (USART + 8, 625)}
    esp["DMA1 canal 1"] = (DMA + 8, 0x25A7)
    ruim = [f"{k}: {m.rd(a):#x}, esperado {v:#x}" for k, (a, v) in esp.items() if m.rd(a) != v]
    assert not ruim, ruim; print("registradores:", len(esp), "conferidos")


if __name__ == "__main__":
    elf = sys.argv[1]; d = int(sys.argv[2]) if len(sys.argv) > 2 else 80; seg = float(sys.argv[3]) if len(sys.argv) > 3 else 4
    import json
    R = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "simulacoes", "antena_distancia.json")))
    amp = float(np.exp(np.interp(np.log(d), np.log(R["d"]), np.log(R["cm"])))) * 267
    A, B = Modulo(elf, 1111), Modulo(elf, 2222); r = np.random.default_rng(1); ab, ba = Ar(amp, r), Ar(amp, r)
    print(f"{d} m, sinal de {amp * 1e3:.2f} mV no PA0, {seg} s")
    for k in range(int(seg * CK / BLOCO)):
        A.agora = B.agora = k * BLOCO / CK
        ia, ib = A.bloco(), B.bloco()
        xb, xa = ab.passa(ia, B.fala, A.antes), ba.passa(ib, A.fala, B.antes)
        A.amostras(xa); B.amostras(xb)
        if k == 40: confere(A); A.chega = list("ms")
    for n, m in (("A", A), ("B", B)): print(f"--- {n}: falou {m.falas} vezes\n" + m.txt.replace("\r", ""))
