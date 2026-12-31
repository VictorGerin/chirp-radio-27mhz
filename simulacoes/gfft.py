import sys; sys.path.insert(0,'disc'); import numpy as np
from antri import adc,fft128,FS
from tri import fase,TS,emf
# 1) de onde vem o chao de ~1,5 mV das simulacoes?
for n,t0 in(("col_quarto",.6),("a",9.6),("a",17.6),("c",17.6)):
    a=np.load(f"disc/tri_{n}.npy"); 
    for r in(False,True): t,y=adc(a,r); print(n,t0,"ruido somado" if r else "so simulador","mediana %.2f mV"%np.median(fft128(t,y,t0*1e-3)))
# 2) Monte Carlo com o ruido estimado, ganho do circuito 300
rng=np.random.default_rng(3); N=int(TS*FS); t=np.arange(N)/FS; ref=np.exp(-2j*np.pi*fase(0,t)); G=300
D=[]; k=np.arange(128)
M=np.exp(-2j*np.pi*np.outer(k*125.,t))   # 128 posicoes
M2=np.exp(-2j*np.pi*np.outer((k-128)*125.,t))
def sinal(d,g=1,s=40,bits=12,rng=rng,extra=1):
    E=emf(d)*G*g; nc=18e-9*np.sqrt(FS/2)*G*g*extra; y=2.21+E*np.cos(2*np.pi*(fase(s,t)+rng.random()))+nc*rng.standard_normal(N)+1.2e-3*rng.standard_normal(N)
    L=2**bits-1; return np.round(np.clip(y,0,3.3)/3.3*L)/L*3.3
def barras(y): z=(y-y.mean())*ref; return 2e3/N*(abs(M@z)+abs(M2@z))
if __name__=="__main__":
    for g in(1,10):
        for d in(5,15,30,45,60,80,100):
            er=0; R=[]
            for q in range(150):
                s=int(rng.integers(128)); b=barras(sinal(d,g,s)); er+=b.argmax()!=s; R.append(b[s]/np.delete(b,s).max())
            print("ganho x%d d %d m: sinal %.2f mV = %.2f degraus | erros %d/150 | pico/maior outro mediana %.1f"%(g,d,emf(d)*G*g*1e3,emf(d)*G*g/(3.3/4095),er,np.median(R)),flush=True)
