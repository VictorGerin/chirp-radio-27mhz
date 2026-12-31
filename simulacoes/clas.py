"""Enlace simplex classico: STM32 -> filtros -> [ar] -> LC -> SA612 (LO 16,384) -> ceramico 10,7 -> chave 3,6 MHz (3a harm. 10,8) -> NE5532 -> ADC."""
import numpy as np, cadeia27 as c
from cadeia27 import *
from scipy.optimize import minimize
c.DF=84e3; c.AT=[("R",5,0,82.),("R",5,6,120.),("R",6,0,82.)]
LO=16.384e6; FSW=3.6e6; FC=27.084e6; IFC=100e3-0.0
# filtro de entrada: 50 ohm -> tanque -> tanque -> SA612 (1,5k // 3 pF)
CIe,CCe=18e-12,3.3e-12
def rent(t,ci=CIe,cc=CCe): return [("C",1,2,ci),("L",2,0,.47e-6),("C",2,0,t[0]),("C",2,3,cc),("L",3,0,.47e-6),("C",3,0,t[1]+3e-12)]
def Hent(f,t,ci=CIe,cc=CCe): return rede(f,rent(t,ci,cc),3,50.,1500.)     # V no SA612 / V em aberto da antena
def ajent(ci=CIe,cc=CCe):
    g=lambda x:-abs(Hent([FC],np.array(x)*1e-12,ci,cc)[0]); r=min((minimize(g,(a,b),method="Nelder-Mead") for a in(48,55) for b in(60,68)),key=lambda r:r.fun); return r.x*1e-12,-r.fun
GMX=9.4e-3; RCF=330.      # SA612: 17 dB em 1,5k -> transcondutancia de conversao; saida com 430 ohm em paralelo = 334 ohm
def Hcer(f,f0=10.7e6,bw=180e3,perda=4.5):
    p=(np.asarray(f)-f0)/(bw/2); h=1/(1+1.4142j*p-p*p); return 10**(-perda/20)*(h+10**(-40/20)*0+0j)
R1a,RFa,CFa=2.2e3,47e3,10e-12; G1=RFa/R1a; NG1=1+G1
CHs=1e-9; RSW=165.+5
POL=(1/(2*np.pi*RFa*CFa),10e6/NG1)
en=np.sqrt((5e-9)**2+2*4*1.38e-23*290*2.1e3+(0.7e-12*2.1e3)**2*2)*NG1
def recebec(z,PdBm,t,FadB=37.,ppm_lo=0.,ppm_st=0.,rng=None,f0c=10.7e6,cw=None,cru=False,dlo=0.,iq=True):
    pw=(abs(z)**2)[abs(z)>.3*abs(z).max()].mean()/100; z=z*np.sqrt(1e-3*10**(PdBm/10)/pw); n=len(z); f=np.fft.fftfreq(n,1/FB)
    if rng is not None: z=z+np.sqrt(KT*10**(FadB/10)*FB*50)*(rng.normal(size=n)+1j*rng.normal(size=n))
    if cw: z=z+np.sqrt(100*1e-3*10**(cw[0]/10))*np.exp(2j*np.pi*(cw[1]-F0)*np.arange(n)/FB)
    lo=LO*(1+ppm_lo*1e-6)+dlo
    v=np.fft.fft(2*z)*np.interp(f,GF,HE.real)+0j; v=np.fft.fft(2*z)*(np.interp(f,GF,HE.real)+1j*np.interp(f,GF,HE.imag))
    if rng is not None: v=v+np.fft.fft((4*1.38e-23*290*1500/4*10**.5*FB*2)**.5/2**.5*(rng.normal(size=n)+1j*rng.normal(size=n)))      # SA612, NF 5 dB
    v=np.fft.ifft(v*GMX*(334*RCF/(334+RCF))*Hcer(F0+f-lo,f0c))                # fasor em F0-lo
    fs=FSW*(1+ppm_st*1e-6); T=1/fs; nc=int((n-2)/FB*fs); tc=np.arange(nc)*T; ix=tc*FB; i=ix.astype(int); a=ix-i; fi=F0-lo
    zz=(v[i]*(1-a)+v[i+1]*a)*np.exp(2j*np.pi*(fi-3*fs)*tc); w=2*np.pi*3*fs; tau=RSW*CHs; al=np.exp(-T/4/tau-T/(R1a*CHs)); V=[]
    for q in range(4):
        t0=q*T/4; wq=(np.exp(1j*w*(t0+T/4))-np.exp(1j*w*t0-T/4/tau))/tau/(1j*w+1/tau); V.append(lfilter([1],[1,-al],(zz*wq).real))
    if cru: return zz,V[0]-V[2],V[1]-V[3]
    sai=[]
    for s in((V[0]-V[2],V[1]-V[3]) if iq else (V[0]-V[2],)):
        sai.append(_amp(s,rng,nc,fs,T,ppm_st))
    return sai[0]+1j*sai[1] if iq else sai[0]
def _amp(s,rng,nc,fs,T,ppm_st):
    s=G1*s+(rng.normal(size=nc)*en*np.sqrt(fs/2) if rng is not None else 0)
    s=np.clip(s,-3.2,3.2)
    for p in POL: b=1-np.exp(-2*np.pi*p*T); s=lfilter([b],[1,b-1],s)
    s=np.clip(s*G1,-3.2,3.2)
    for p in POL: b=1-np.exp(-2*np.pi*p*T); s=lfilter([b],[1,b-1],s)
    fa=FAD*(1+ppm_st*1e-6); ta=np.arange(int(nc*T*fa)-3)/fa; ja=(ta/T).astype(int); lsb=VREF/4096; s=s[ja]
    x=np.clip(np.round((s+VREF/2)/lsb+(rng.normal(size=len(s)) if rng is not None else 0)),0,4095)*lsb-VREF/2
    return x
def bb(x):
    k=np.arange(len(x)); return x*np.exp(2j*np.pi*IFC*k/FAD)*(1 if np.iscomplexobj(x) else 2)
if True:
    TE,GE=ajent(); GF=np.arange(-1.13e6,1.13e6,5e3); HE=Hent(F0+GF,TE)
if __name__=="__main__":
    rng=np.random.default_rng(4); S=rng.integers(0,N,20); v=transmite(pino(S)); z=fasor(v)
    x=recebec(z,-60,TE,rng=rng); print("iq certo?",(decodifica(bb(x),20)==S).sum(),(decodifica(bb(x.conj()),20)==S).sum())
    for p in(-89,-90,-91,-92,-93,-94,-95):
        r=[]
        for iq,fc0 in((False,10.7e6),(True,10.7e6),(True,10.67e6),(True,10.73e6)): r.append(np.mean([(decodifica(bb(recebec(z,p,TE,ppm_lo=rng.uniform(-30,30),ppm_st=rng.uniform(-30,30),rng=rng,f0c=fc0,iq=iq)),20)!=S).mean() for _ in range(60)]))
        print(p,"1 canal %.4f | IQ 10,70 %.4f | 10,67 %.4f | 10,73 %.4f"%tuple(r))
