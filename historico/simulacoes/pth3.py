"""Transiente: sinal do STM32F1 (HSE 8 MHz, passo de 125 ns = 90 graus) e teste de oscilacao."""
import numpy as np, subprocess, tempfile, random, sys
from concurrent.futures import ThreadPoolExecutor
from pth2 import circuito,P,g
CK=125e-9; T0=.5e-6; NS=40; AT=[0,1,2,3]; SY=NS*4//4
def pwl(jit=0,tr=5e-9,sinal=True):
    random.seed(1); pts=[(0,0)]; ant=0; tick=0
    if not sinal: return "0 0 0.2u 0 0.205u 3.3"
    for d in AT:
        for _ in range(60):                  # 7,5 us por simbolo
            v=3.3 if (tick-d)%4<2 else 0
            if v!=ant:
                t=T0+tick*CK+random.gauss(0,jit); pts+=[(t,ant),(t+tr,v)]; ant=v
            tick+=1
    return "\n+ ".join(f"{t:.15e} {v}" for t,v in pts)
FIM=T0+4*60*CK
def tran(p,fim,**k):
    with tempfile.TemporaryDirectory() as d:
        net=circuito(f"VPIN pino_i 0 PWL(\n+ {pwl(**k)} )",f"save v(saida) i(vcc)\ntran 50p {fim} 0 50p\nwrite {d}/r v(saida) i(vcc)",p)
        r=subprocess.run(["ngspice","-b"],input=net,text=True,capture_output=True)
        try: b=open(d+"/r","rb").read()
        except FileNotFoundError: return None
    return np.frombuffer(b.split(b"Binary:\n",1)[1],float).reshape(-1,3)
def quieto(p):
    m=tran(p,3e-6,sinal=False)
    if m is None: return np.nan,0
    t=np.arange(2.5e-6,2.95e-6,1e-10); x=np.interp(t,m[:,0],m[:,1]); x=x-x.mean(); A=abs(np.fft.rfft(x))*2/len(x); f=np.fft.rfftfreq(len(x),1e-10)
    return A.max()*1e3,f[A.argmax()]/1e6
if __name__=="__main__":
    casos=[{**P,"c":c,"ce":ce,"rf":rf,"lt":lt} for c,ce in (("33p","33p"),("47p","47p"),("39p","39p")) for rf in (470,) for lt in (2,3,4,5,6)]
    with ThreadPoolExecutor(4) as ex: r=list(ex.map(quieto,casos)); 
    for c,(a,f) in zip(casos,r): print(c["c"],"lt",c["lt"],"ganho %.1f dB | sem sinal: %.3f mV em %.0f MHz"%(g(c),a,f))
