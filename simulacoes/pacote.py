"""Pacote inteiro (dado 40) atravessando o circuito de 3,3 V no ngspice; a saida do PA0 vai para o codigo C.
Uso: python pacote.py PASTA_TEMP DISTANCIA_EM_METROS        cerca de 10 minutos por distancia"""
import os, sys
import numpy as np
import circuito as c
from alcance import BW, Ed, FI, TS, monta
T0, PPM = 1.2e-3, 15
P = "6.283185307179586"

if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True); os.chdir(sys.argv[1])
    d = int(sys.argv[2]); E = Ed(d)
    s, t = monta(bytes([40]))
    ts, m, o = TS / (1 + PPM * 1e-6), BW / TS / 2, []
    for q in range(len(s)):
        x = f"(time-{T0 + q * ts:.10g})"
        if t[q] > 0:
            ph = f"{s[q] * BW / 128 - BW / 2:.9g}*{x}+{m:.10g}*{x}*{x}-{BW:.10g}*max({x}-{(128 - s[q]) / 128 * TS:.10g},0)"
        else:
            ph = f"{BW / 2:.9g}*{x}-{m:.10g}*{x}*{x}"
        o.append(f"{E:.5g}*(u({x})-u({x}-{ts:.10g}))*sin({P}*({27e6 * (1 + PPM * 1e-6) + FI:.4f}*{x}+{ph}))")
    sp = c.Spice()
    ic = c.repouso(sp, {})
    a = sp.tran({"rf": "+".join(o), "ic0": ic}, 0, T0 + len(s) * TS + 2.5e-3, passo=1e-7, so_pa0=True)
    np.save(f"pacote_{d}m.npy", a)
    print("simbolos", s, "sinal na antena %.2f uV" % (E * 1e6), a.shape)
