"""Entrega ao codigo C o PA0 simulado no ngspice (pacote.py), com ruido estimado somado, 50 vezes por distancia.
Uso: python confere_pacote.py PASTA_TEMP [arquivo_bin]     arquivo_bin: grava as amostras de 80 m no formato do exemplo_pc.c"""
import os, sys
import numpy as np
from alcance import FS, G, adc, novo, passa


def amostras(arq):
    a = np.load(arq); t = a[:, 0]
    v = np.convolve(a[:, 1], np.ones(10) / 10, "same")            # media de 1 us: tira o resto de 9 MHz, que o passo de 0,1 us mostraria torto
    n = np.arange(int((t[-1] - t[0] - 4e-6) * FS))
    return np.interp(t[0] + 2e-6 + n / FS, t, v)


if __name__ == "__main__":
    for d in (30, 80):
        v = amostras(os.path.join(sys.argv[1], f"pacote_{d}m.npy")); certos = falsos = 0
        v = np.r_[v, np.full(int(.03 * FS), v[-200:].mean())]     # silencio depois do pacote
        for k in range(50):
            x = adc(v, np.random.default_rng([d, k]), G, rep=0)
            o = passa(novo(), x)
            certos += any(p[1] == bytes([40]) for p in o); falsos += sum(p[1] != bytes([40]) for p in o)
            if d == 80 and k == 0 and len(sys.argv) > 2:
                x[:len(x) // 640 * 640].astype("<u2").tofile(sys.argv[2])
        print(f"{d} m: {certos} de 50 pacotes certos, {falsos} falsos")
