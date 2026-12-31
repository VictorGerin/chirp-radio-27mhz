"""Caminho 2: STM32F1 a 56 MHz -> 74ACT04 -> filtro LC -> SPF5189Z -> filtro LC -> SPF5189Z -> passa-baixa -> 50 ohms.
Filtro: dois ressonadores 15 nH acoplados por proximidade das bobinas (k). Uso: python3 cam2.py"""
import numpy as np, subprocess, tempfile, random, math
from concurrent.futures import ThreadPoolExecutor
F=434e6; W=2*math.pi*F; CK=1/56e6; T0=.3e-6; PER=round(5e-6/CK/4)*4
H=20e-12; COR=1+(W*H)**2/12         # compensa o desvio de frequencia do passo da simulacao
def filtro(n,e,s,p):
    L,Q,k,c01=15e-9,p.get("Q",120),p.get("k",.0195),p.get("c01",1.15e-12)
    ct=1/(W*W*L*(1-k*k)**0)/COR**2-c01/(1+(W*c01*50)**2)
    d1,d2=p.get("det",(0,0,0,0))[2*n-2:2*n]
    return [f"C{n}a {e} t{n}1 {c01}",f"C{n}b t{n}1 0 {ct*(1+d1):.6g}",f"L{n}1 t{n}1 r{n}1 {L}",f"R{n}1 r{n}1 0 {W*L/Q:.4g}",
            f"C{n}c t{n}2 0 {ct*(1+d2):.6g}",f"L{n}2 t{n}2 r{n}2 {L}",f"R{n}2 r{n}2 0 {W*L/Q:.4g}",f"K{n} L{n}1 L{n}2 {k}",f"C{n}d t{n}2 {s} {c01}"]
def mod(n,e,s,p,ac):
    g=10**(p.get("G",20)/20); vm=math.sqrt(2*50*10**(p.get("PS",23)/10)*1e-3)
    b=f"V={2*g}*v({e})" if ac else f"V={2*vm}*tanh({g/vm}*v({e}))"
    return [f"RI{n} {e} 0 50",f"BM{n} m{n} 0 {b}",f"RO{n} m{n} {s} 50"]
def net(fonte,ctl,p,ac=False):
    s=["* caminho 2",fonte,f"RS pino a0 {p.get('rs',25)}",f"RX a0 a {50-p.get('rs',25)}"]+filtro(1,"a","b",p)+mod(1,"b","c",p,ac)+filtro(2,"c","d",p)+mod(2,"d","o",p,ac)
    s+=["CP1 o 0 5.6p","LP1 o q 15n","CP2 q 0 10p","LP2 q saida 15n","CP3 saida 0 5.6p","RL saida 0 50"]
    return "\n".join(s+[".options method=trap reltol=1e-4",".control",ctl,".endc",".end"])
def roda(n,k):
    with tempfile.TemporaryDirectory() as d:
        r=subprocess.run(["ngspice","-b"],input=n.replace("@@",d+"/r"),text=True,capture_output=True)
        try:b=open(d+"/r","rb").read()
        except FileNotFoundError: raise SystemExit(r.stdout[-1500:]+r.stderr[-1500:])
    return np.frombuffer(b.split(b"Binary:\n",1)[1],float).reshape(-1,k)
def ganho(p,fs):
    o=[]
    n=net("VP pino 0 DC 0 AC 1","ac lin 1201 %g %g\nwrdata @@ vdb(b) vdb(saida)"%(300e6,900e6),p,True)
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["ngspice","-b"],input=n.replace("@@",d+"/w"),text=True,capture_output=True); m=np.loadtxt(d+"/w")
    return [np.interp(np.array(fs)*COR**0,m[:,0],m[:,c]) for c in (1,3)]
def tran(a):
    nome,p=a; V=p.get("V",5);tr=p.get("tr",2e-9);tf=p.get("tf",tr);j=p.get("jit",0); random.seed(2); pts=[(0,0)];ant=0;tick=0
    for d in range(4):
        for _ in range(PER):
            v=V if (tick-d)%4<2 else 0
            if v!=ant: t=T0+tick*CK+random.gauss(0,j); pts+=[(t,ant),(t+(tr if v else tf),v)]; ant=v
            tick+=1
    fim=T0+4*PER*CK; w="\n+ ".join(f"{t:.15e} {v}" for t,v in pts)
    m=roda(net(f"VP pino 0 PWL(\n+ {w} )",f"save v(pino) v(b) v(d) v(saida)\ntran 20p {fim} 0 20p\nwrite @@ v(pino) v(b) v(d) v(saida)",p),5)
    t=np.arange(0,fim,1e-10); x=np.interp(t,m[:,0],m[:,4]); z=np.convolve(2*x*np.exp(-2j*np.pi*F*t),np.ones(2500)/2500,"same")
    S=np.array([z[int((T0+PER*CK*(k+1)-.3e-6)/1e-10)] for k in range(4)])
    y=x[30000:50000]; A=abs(np.fft.rfft(y))*2/len(y); f=np.fft.rfftfreq(len(y),1e-10); q=lambda u:20*np.log10(A[abs(f-u*1e6).argmin()]/A[abs(f-434e6).argmin()]+1e-9)
    P=abs(S).mean()**2/100*1e3
    return nome,S,P,{u:round(float(q(u))) for u in (406,420,448,462,868)},m
if __name__=="__main__":
    for Q in (80,120,200):
        a,b=ganho({"Q":Q},[400e6,406e6,420e6,434e6,448e6,462e6,868e6]); print("Q",Q,"1 filtro",np.round(a+6,1),"total",np.round(b+6,1))
    cs=[("ACT 2 ns",{}),("ACT 1,5 ns",{"tr":1.5e-9}),("ACT 3 ns",{"tr":3e-9}),("subida 1,5/descida 2,5",{"tr":1.5e-9,"tf":2.5e-9}),("jitter 30 ps",{"jit":30e-12}),("jitter 100 ps",{"jit":1e-10}),
        ("STM32 direto 5 ns",{"V":3.3,"tr":5e-9}),("STM32 direto 4 ns",{"V":3.3,"tr":4e-9}),("Q=80",{"Q":80}),("trimmers +-2%",{"det":(.02,-.02,.02,-.02)}),("trimmers +-5%",{"det":(.05,-.05,.05,-.05)})]
    with ThreadPoolExecutor(4) as ex:
        for n,S,P,h,_ in ex.map(tran,cs): print(f"{n}: {P:.3g} mW, passos {np.round(np.degrees(np.angle(S[1:]/S[:-1])),1)}, dBc {h}",flush=True)
