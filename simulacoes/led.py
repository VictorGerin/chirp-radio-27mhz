"""LED de sinal em 3,3 V: corrente media do LED conforme a amplitude do sinal no PA0. Uso: python led.py PASTA_TEMP"""
import json, os, sys
import numpy as np
import circuito as c


def led(A, rfb=100e3, re=47, rc=2200, cc=330, vcc=3.3, hfe=300, ripple=.04):
    """A: amplitude do sinal de 80 kHz no PA0 (V); ripple: resto de 9 MHz no PA0. Devolve mA medio."""
    n = f"""led
{c.MOD.replace('Bf=300', f'Bf={hfe}')}
.model D4148 D(Is=2.52n Rs=.568 N=1.752 Cjo=4p M=.4 Tt=20n)
.model LEDR D(Is=1e-19 N=1.9 Rs=4 Cjo=30p)
VCC v 0 {vcc}
BPA0 pa 0 V=2.25+{A}*sin({2 * np.pi * 80e3}*time)+{ripple}*sin({2 * np.pi * 9e6}*time)
RPA pa pa0 2.2k
C10 pa0 b3 10n ic=1.6
R7 c3 b3 {rfb}
R8 v c3 {rc}
Q3 c3 b3 0 Q
C11 c3 0 {cc}p ic=1.5
C12 c3 b4 10n ic=1.5
D1 0 b4 D4148
Q4 k b4 e4 Q
R9 e4 0 {re}
D2 v k LEDR""".split("\n")
    n += [".tran 50n 1.5m 1.25m 6n uic", ".end"]
    sp = led.sp
    cmd = lambda x: sp.ng.ngSpice_Command(x.encode())
    if sp.usado:
        cmd("destroy all"); cmd("remcirc"); cmd("delete all")
    sp.usado = True
    cmd("save v(e4) v(c3)")
    assert sp.ng.ngSpice_Circ((c.C.c_char_p * (len(n) + 1))(*[x.encode() for x in n], None)) == 0, sp.log[-9:]
    cmd("run"); cmd("linearize v(e4) v(c3)")
    arq = f"led{os.getpid()}.txt"
    cmd(f"wrdata {arq} v(e4) v(c3)")
    a = np.loadtxt(arq); os.remove(arq)
    return a[:, 1].mean() / re * 1e3


def um(k):
    if not hasattr(led, "sp"):
        led.sp = c.Spice()
    return led(k[0], **k[1])


AMP = (0, .01, .03, .06, .1, .3)
if __name__ == "__main__":
    from multiprocessing import Pool
    os.makedirs(sys.argv[1], exist_ok=True); os.chdir(sys.argv[1])
    casos = {"hFE 300": {}, "hFE 200": dict(hfe=200)}
    with Pool(6) as p:
        r = np.array(p.map(um, [(A, k) for k in casos.values() for A in AMP], chunksize=1)).reshape(len(casos), -1)
    print("corrente media do LED (mA); amplitude no PA0 em mV:", [round(A * 1e3) for A in AMP])
    for n, l in zip(casos, r):
        print(f"{n:24s}", " ".join("%6.2f" % x for x in l))
    json.dump(dict(mV=[round(A * 1e3) for A in AMP], mA={n: list(l) for n, l in zip(casos, r)}), open("led.json", "w"))
