"""O modulo fala por 1,5 ms e volta a ouvir um sinal fraco (o de 80 m). Uso: python fala_ouve.py PASTA_TEMP"""
import os, sys
import numpy as np
import circuito as c
from alcance import Ed, FI
INI, FALA, OUVE = 100e-6, 1.5e-3, 1.4e-3

if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True); os.chdir(sys.argv[1])
    pi2 = 2 * np.pi
    # falando, a fase dos 9 MHz avanca 3/8 de volta a cada 14 ciclos: 45 graus em 27 MHz, 642.857 vezes por segundo
    vlo = (f"BLO lx 0 V=1.65+1.65*tanh(8*sin({pi2:.12g}*(9e6*time+.375*floor({FI * 8:.6f}*min(max(time-{INI},0),{FALA})))))")
    sp = c.Spice()
    ic = c.repouso(sp, {})
    a = sp.tran({"vlo": vlo, "ic0": ic, "rf": f"{Ed(80):.6g}*sin({pi2 * (27e6 + FI):.12g}*time)"}, 0, INI + FALA + OUVE, passo=2e-8)
    np.save("fala_ouve.npy", a[:, [0, 1, 7]])
    print(a.shape)
