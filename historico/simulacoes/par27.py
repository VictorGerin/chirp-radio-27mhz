"""Rede de RF do par de 27,12 MHz: analise nodal (linear) dos filtros."""
import numpy as np
from scipy.optimize import minimize
F=27.12e6; QL=50.; QC=500.
def rede(f,ramos,nn,Rs,Rl,ent=1,sai=None):
    """ramos: (tipo,a,b,valor); no 0 = terra. Devolve V(saida)/V(fonte)"""
    f=np.atleast_1d(np.maximum(np.abs(np.asarray(f,float)),1.)); w=2*np.pi*f; Y=np.zeros((len(f),nn,nn),complex); sai=sai or nn
    def add(a,b,y):
        for p in(a,b):
            if p: Y[:,p-1,p-1]+=y
        if a and b: Y[:,a-1,b-1]-=y; Y[:,b-1,a-1]-=y
    for t,a,b,v in ramos:
        if t=="R": y=1/v+0*w
        if t=="C": y=1j*w*v*(1-1j/QC)
        if t=="L": y=1/(1j*w*v+2*np.pi*F*v/QL*np.sqrt(f/F))      # perda da bobina
        add(a,b,y)
    add(ent,0,1/Rs+0*w); add(sai,0,1/Rl+0*w); I=np.zeros((len(f),nn,1),complex); I[:,ent-1,0]=1/Rs
    return np.linalg.solve(Y,I)[:,sai-1,0]
LT=.47e-6
def bpf(a,b,p,q,ci,cc,t1,t2): return [("C",a,p,ci),("L",p,0,LT),("C",p,0,t1),("C",p,q,cc),("L",q,0,LT),("C",q,0,t2),("C",q,b,ci)]
def lpf(a,m,b): return [("C",a,0,100e-12),("L",a,m,.33e-6),("C",m,0,180e-12),("L",m,b,.33e-6),("C",b,0,100e-12)]
def ajusta(ci,cc,Rs,Rl):
    g=lambda x:-abs(rede([F],bpf(1,4,2,3,ci,cc,x[0]*1e-12,x[1]*1e-12),4,Rs,Rl)[0])
    r=min((minimize(g,(a,a),method="Nelder-Mead") for a in(45,52,60)),key=lambda r:r.fun); return r.x
if __name__=="__main__":
    for ci,cc in((12e-12,2.2e-12),(15e-12,2.2e-12),(15e-12,3.3e-12),(18e-12,3.3e-12),(18e-12,4.7e-12)):
        t=ajusta(ci,cc,50,50); R=bpf(1,4,2,3,ci,cc,*t*1e-12); ff=np.arange(20e6,35e6,1e4); H=20*np.log10(abs(rede(ff,R,4,50,50))*2); k=ff[H>H.max()-3]
        print(ci*1e12,cc*1e12,"trimmers",t.round(1),"perda %.1f dB"%-H.max(),"banda %.2f a %.2f"%(k[0]/1e6,k[-1]/1e6),"rejeicao rel. 9,18,36,45,63,81:",(20*np.log10(abs(rede(np.array([9,18,36,45,63,81])*1e6,R,4,50,50))*2)-H.max()).round(0))
    print("LPF 27,45,54,63,81:",(20*np.log10(abs(rede(np.array([27.12,45,54,63,81,99])*1e6,lpf(1,2,3),3,50,50))*2)).round(1))
