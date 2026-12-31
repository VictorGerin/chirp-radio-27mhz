"""Versao PTH: terminais modelados, 2SC3355 (TO-92), SAW TO-39, STM32F1 (3,3 V)."""
import numpy as np, sys, random
from concurrent.futures import ThreadPoolExecutor
from rf434 import roda, W
from saw434 import saw
def rc(n,a,b,v,l): return [f"{n} {a} {n}z {v}", f"L{n} {n}z {b} {l:.4g}n"]
def amp(n,e,s,p,saida=False):
    l,q=p["lt"],p["lq"]; C=p["c"]; r1,r2,re2=((680,390,27) if saida else ("2.2k","1.2k",100))
    return (rc(f"CI{n}",e,f"b{n}",C,l)+rc(f"RB{n}1","vcc",f"b{n}",r1,l)+rc(f"RB{n}2",f"b{n}","0",r2,l)
     +[f"Q{n} c{n}i b{n}i e{n}i NRF",f"LQ{n}c c{n}i c{n} {q}n",f"LQ{n}b b{n}i b{n} {q}n",f"LQ{n}e e{n}i e{n} {q}n"]
     +rc(f"RE{n}2",f"e{n}","0",re2,l)+rc(f"CE{n}",f"e{n}","0",p["ce"],l)
     +[f"LC{n} c{n} vc{n} {p['lch']}n",f"RCH{n} vc{n} vcc 0.5",f"CPAR{n} c{n} vc{n} 0.3p"]
     +rc(f"RF{n}",f"c{n}",f"g{n}",p["rf"],l)+rc(f"CR{n}",f"g{n}",f"b{n}",C,l)+(rc(f"CO{n}",f"c{n}",s,C,l) if s else []))
def circuito(fonte,ctl,p):
    s=["* PTH",fonte,"RPINO pino_i pino 25",f"VCC vcc 0 {p.get('vcc',5)}",
     ".model NRF NPN(IS=0.4f BF=120 VAF=60 IKF=0.15 CJE=1.5p CJC=0.8p TF=22p RB=8 RC=2 RE=0.3)"]+rc("CP","pino","n1","10p",p["lt"])
    B=dict(bw=.73e6,perda=2.0); N=p["n"]
    s+=saw(1,"n1","n2",**B)+amp(1,"n2",None,p)+amp(2,"c1","n4",p)+saw(2,"n4","n5",**B)
    ent="n5"
    for k in range(3,N): s+=amp(k,ent,None,p); ent=f"c{k}"
    s+=amp(N,ent,"p1",p,True)
    # passa-baixa de 5 polos: bobinas de ar; C com terminais
    l=p["lt"]
    s+=rc("CL1","p1","0",p["c1"],l)+[f"LL1 p1 pm {p['l']}n"]+rc("CL2","pm","0",p["c2"],l)+[f"LL2 pm saida {p['l']}n"]+rc("CL3","saida","0",p["c1"],l)
    s+=["RL saida 0 50"]
    return "\n".join(s+[".options method=trap reltol=1e-4 rshunt=1e9",".control",ctl,".endc",".end"])
P=dict(lt=4,lq=2,c="33p",ce="33p",rf=470,lch=100,n=5,c1="4.7p",c2="8.2p",l=15)
def G(p,f0=434e6,f1=434e6,n=1,pts=None):
    m,_=roda(circuito("VPIN pino_i 0 DC 1.65 AC 1",f"op\nac lin {n} {f0} {f1}\nwrdata @@ vm(saida)",p),0); return np.atleast_2d(m)
g=lambda p:20*np.log10(G(p)[0,1]+1e-30)
if __name__=="__main__":
    for c in ("1n","100p","47p","39p","33p","27p","22p"): print("C",c,"%.1f"%g({**P,"c":c,"ce":c}))
    for rf in (470,680,1000,1500): print("RF",rf,"n5 %.1f n6 %.1f"%(g({**P,"rf":rf}),g({**P,"rf":rf,"n":6})))
    for l,c1,c2 in ((15,"4.7p","8.2p"),(18,"4.7p","10p"),(12,"4.7p","8.2p"),(15,"3.9p","6.8p"),(22,"5.6p","10p")):
        q={**P,"l":l,"c1":c1,"c2":c2}; print(l,c1,c2,"%.1f"%g(q), "868/434 sem SAW nao medido")
    for lt in (2,3,4,5,6,8): print("lt",lt,"%.1f"%g({**P,"lt":lt}))
