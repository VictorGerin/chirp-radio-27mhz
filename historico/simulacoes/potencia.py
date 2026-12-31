"""Potencia, corrente e tensao em cada componente (saw434.py, tx434.py e rf434.py na mesma pasta)."""
import re, subprocess, tempfile
import numpy as np
from saw434 import circuito
from tx434 import pino
pts = [(t, v) for t, v in pino(0, 0, 0) if t < 6e-6]
pwl = "\n+ ".join(f"{t:.15e} {v}" for t, v in pts)
def roda(carga):
    base = circuito(f"VPIN pino_i 0 PWL(\n+ {pwl} )", "@CTRL@", carga)
    el = [m for m in re.findall(r"^([RCLQ]\w*) (\S+) (\S+) (\S+)(.*)$", base, re.M) if not re.match(r"[RCL]W\d|CK|CF\d|RCAB|RDC|RDX|RL|RM|LA|CA", m[0])]
    nos = sorted({n for m in el for n in m[1:(4 if m[0][0] == "Q" else 3)]} - {"0"})
    i = [f"@{m[0].lower()}[i]" for m in el if m[0][0] in "CL"] + [f"@{m[0].lower()}[{k}]" for m in el if m[0][0] == "Q" for k in ("ic", "ib")] + ["i(vcc)"]
    vs = [f"v({n})" for n in nos] + i; todos = " ".join(vs)
    for td in ("5.003n", "5.0071n", "4.9937n", "5.0113n"):
        with tempfile.TemporaryDirectory() as d:
            net = base.replace("@CTRL@", f"save {todos}\ntran 20p 5.6u 5.0u 20p\nwrite {d}/r {todos}").replace("TD=5.003n", "TD=" + td)
            r = subprocess.run(["ngspice", "-b"], input=net, text=True, capture_output=True)
            m = np.frombuffer(open(d + "/r", "rb").read().split(b"Binary:\n", 1)[1], float).reshape(-1, len(vs) + 1)
        if m[-1, 0] > 5.59e-6: break
    else: raise SystemExit("abortou")
    t = np.linspace(5.05e-6, 5.55e-6, 50001)[:-1]                 # 1 periodo de 2 MHz
    S = {n: np.interp(t, m[:, 0], m[:, k + 1]) for k, n in enumerate(vs)}; V = lambda n: S[f"v({n})"] if n != "0" else 0 * t
    rms = lambda x: np.sqrt(np.mean(x**2)); D = {}; print(f"\n=== {carga} | fonte: {-5e3*S['i(vcc)'].mean():.0f} mW, {-1e3*S['i(vcc)'].mean():.0f} mA")
    ESR, Q, DCR = .2, 100, 2.0                 # hipoteses: capacitor 0,2 ohm; indutor Q=100; choque de 220 nH com 2 ohms em CC
    for e in el:
        n = e[0]; v = V(e[1]) - V(e[2])
        if n[0] == "R": D[n] = (1e3*np.mean(v**2)/float(re.sub('k','e3',e[3])), rms(v)*1e3/float(re.sub('k','e3',e[3])), abs(v).max())
        elif n[0] in "CL":
            c = S[f"@{n.lower()}[i]"]; dc = c.mean(); ac2 = max(rms(c)**2 - dc**2, 0)
            r = ESR if n[0] == "C" else 2*np.pi*434e6*float(e[3][:-1])*1e-9/Q
            D[n] = (1e3*(ac2*r + (dc**2*DCR if e[3] == "220n" else 0)), 1e3*rms(c), abs(v).max())
        else: q = n.lower(); D[n] = (1e3*np.mean((V(e[1])-V(e[3]))*S[f'@{q}[ic]'] + (V(e[2])-V(e[3]))*S[f'@{q}[ib]']), 1e3*S[f'@{q}[ic]'].mean(), (V(e[1])-V(e[3])).max())
    return D
if __name__ == "__main__":
    import json; D = roda("12cm+ajustavel"); json.dump(D, open("potencias.json", "w"), indent=0)
    for k, v in D.items(): print(f"{k:6} {v[0]:8.3f} mW {v[1]:8.2f} mA {v[2]:6.2f} V")
