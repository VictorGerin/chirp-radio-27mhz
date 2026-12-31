import json,numpy as np
import sys; sys.path.insert(0,"disc")
from tri import fase,TS
FS=9e6/14; G=320; R=json.load(open("nec_dist.json")); DD=np.log(R["d"]); EE=np.log(R["cm"]); Ed=lambda d: float(np.exp(np.interp(np.log(d),DD,EE)))
NS=128; PAD=5/16e3; t=np.arange(-PAD,TS+PAD,1/FS); tn=np.arange(NS)/16e3
def h(x): L=4/16e3; w=np.where(abs(x)<L,.54+.46*np.cos(np.pi*x/L),0); return np.sinc(16e3*x)*w     # passa-baixa de 321 pontos
H=h(tn[:,None]-t[None,:]); H/=H.sum(1)[:,None]; W=2*H*np.exp(-2j*np.pi*84e3*t)[None,:]; ref=np.exp(-2j*np.pi*(fase(0,tn)-84e3*tn))
nc=np.hypot(18e-9,6.5e-9)*np.sqrt(FS/2)*G
i0=(t<0); i1=(t>=0)&(t<TS); i2=t>=TS
def lote(E,s,r,df=0.):   # s: simbolos; vizinhos no tempo sorteados
    n=len(s); a=r.integers(128,size=n); b=r.integers(128,size=n); y=np.empty((n,len(t)))
    p=r.random(n)
    for q in range(n):
        f=np.empty(len(t)); f[i0]=fase(a[q],t[i0]+TS); f[i1]=fase(s[q],t[i1]); f[i2]=fase(b[q],t[i2]-TS); y[q]=np.cos(2*np.pi*(f+df*125*t+p[q]))
    y=2.21+E*G*y+nc*r.standard_normal(y.shape)+1.2e-3*r.standard_normal(y.shape); y=np.round(np.clip(y,0,3.3)/3.3*4095)/4095*3.3
    return (y-2.21)@W.T
def barras(z): return abs(np.fft.fft(z*ref,axis=1))/NS*1e3
def roda(d,n,seed,df=0.,s=None):
    r=np.random.default_rng(seed); B=[];S=[]
    for k in range(0,n,250):
        q=r.integers(128,size=250) if s is None else np.full(250,s); B.append(barras(lote(Ed(d),q,r,df))); S.append(q)
    return np.concatenate(B),np.concatenate(S)
if __name__=="__main__":
    z=lote(1e-3,np.array([40]),np.random.default_rng(0)); b=barras(z)[0]; print("limpo: 39,40,41",b[39:42].round(2),"filtro taps",int((abs(t)<4/16e3).sum()))
    o={}
    for d in(100,150,175,200,225,250,275,300):
        v=[]
        for df in(0,.25):
            n=4000; B,S=roda(d,n,d,df); e=B.argmax(1)!=S; dif=(B.argmax(1)-S+64)%128-64; v+=[e.mean()*100,int(e.sum()),int((abs(dif)==1).sum())]
        sn=10*np.log10((B[np.arange(n),S]**2).mean()/np.median(B**2)*np.log(2)); o[d]=v; print(d,"E %.2f uV"%(Ed(d)*1e6),"erro ideal %.2f%% (%d, vizinhos %d) | com 1/4 de posicao fora %.2f%% (%d, viz %d)"%tuple(v),"SNR barra %.1f dB"%sn,flush=True)
    json.dump(o,open("coer.json","w"))
