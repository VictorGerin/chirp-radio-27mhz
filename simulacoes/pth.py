"""Efeito dos terminais PTH em 434 MHz: cada R/C ganha uma indutancia em serie; o transistor tambem."""
import re, sys, subprocess, numpy as np
from saw434 import circuito, ganho
FX=re.compile(r"^((?:CI|CO|CR|CE|CL|CS|CP|RB|RE|RF|RP|RLP|RLS)\w*|CP) (\S+) (\S+) (\S+)$")
def pth(net, lt, lq, le=None):
    out=[];k=0
    for l in net.split("\n"):
        m=FX.match(l); q=re.match(r"^(Q\w+) (\S+) (\S+) (\S+) (.*)$",l)
        if m and lt>0 and not l.startswith(("RPINO","RLS","RLP")):
            k+=1; out+= [f"{m[1]} {m[2]} zz{k} {m[4]}", f"LZZ{k} zz{k} {m[3]} {lt}n"]
        elif q and lq>0:
            n=q[1].lower(); out+=[f"{q[1]} {n}c {n}b {n}e {q[5]}"]+[f"LT{n}{a} {n}{a} {q[i]} {lq}n" for a,i in (("c",2),("b",3),("e",4))]
        else: out.append(l)
    return "\n".join(out)
if __name__=="__main__":
    print("SMD ideal: %.1f dB"%ganho()[0])
    for lt,lq in ((1,1),(2,1),(3,1.5),(5,2),(10,4)):
        g=ganho(lambda n:pth(n,lt,lq),f=(434e6,))[0]
        print(f"terminais {lt} nH, transistor {lq} nH: {g:.1f} dB")
