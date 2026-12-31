"""Relogios da chave vindos do STM32: chave a f/2 e a f/3 (9 MHz = 72 MHz/8)."""
import numpy as np, cadeia27 as c
from cadeia27 import *
for d in(1,2,3,5):   # tensao media de cada posicao, sinal de fase p
    f=lambda p:[np.cos(2*np.pi*np.linspace(q/4,(q+1)/4,20001)*d+p).mean() for q in range(4)]
    m=[f(p) for p in np.radians([0,45,90,135])]; I=[x[0]-x[2] for x in m]; Q=[x[1]-x[3] for x in m]
    print(f"chave em f/{d}: posicoes (fase 0)",np.round(m[0],2),"| (0-2),(1-3) para 4 fases",np.round(I,2),np.round(Q,2),"tamanho",np.round(np.hypot(I,Q),2))
def rx3(z,PdBm,ppm,rng,Ch=3.3e-9,fc=180e3,g2=30.,op=15e-9,df=30e3):
    p=(abs(z)**2)[abs(z)>.3*abs(z).max()].mean()/100; z=z*np.sqrt(1e-3*10**(PdBm/10)/p); n=len(z); f=np.fft.fftfreq(n,1/FB)
    s=np.sqrt(KT*10**3.7*FB*50); z=z+s*(rng.normal(size=n)+1j*rng.normal(size=n)); z=np.fft.ifft(np.fft.fft(z)*Hrx(F0+f))*2
    fl=9e6*(1+ppm*1e-6); T=1/fl; nc=int((n-2)/FB*fl); tc=np.arange(nc)*T; ix=tc*FB; i=ix.astype(int); a=ix-i
    zz=(z[i]*(1-a)+z[i+1]*a)*np.exp(2j*np.pi*(F0-3*fl)*tc); w=2*np.pi*3*fl; tau=RT*Ch; al=np.exp(-T/4/tau-T/(R1*Ch)); V=[]
    for q in range(4):
        t0=q*T/4; wq=(np.exp(1j*w*(t0+T/4))-np.exp(1j*w*t0-T/4/tau))/tau/(1j*w+1/tau); V.append(lfilter([1],[1,-al],(zz*wq).real))
    b=1-np.exp(-2*np.pi*fc*T); y=[]; ta=np.arange(int(nc*T*FAD)-3)/FAD; ja=(ta/T).astype(int); lsb=VREF/4096
    for u in(V[0]-V[2],V[1]-V[3]):
        u=u+rng.normal(size=nc)*op*np.sqrt(fl/2); u=lfilter([b],[1,b-1],lfilter([b],[1,b-1],G1*u))*g2; y.append(np.clip(np.round((u[ja]+VREF/2)/lsb),0,4095)*lsb-VREF/2)
    return (y[0]+1j*y[1])*np.exp(-2j*np.pi*df*ta)
rng=np.random.default_rng(2); S=rng.integers(0,N,20)
c.DF=120e3; za=fasor(transmite(pino(S))); c.DF=30e3; zb=fasor(transmite(pino(S)))
P=abs(np.fft.fft(zb))**2; f=27.12e6+np.fft.fftfreq(len(zb),1/FB); print("energia do novo canal dentro de 26,96-27,28: %.1f%%"%(100*P[(f>26.96e6)&(f<27.28e6)].sum()/P.sum()))
for p in(-85,-88,-90,-91,-92,-93,-94):
    e=[[],[],[]]
    for _ in range(60):
        q=rng.uniform(-50,50); e[0].append((decodifica(recebe(za,p,ppm=q,rng=rng),20)!=S).mean()); e[1].append((decodifica(rx3(zb,p,q,rng),20)!=S).mean()); e[2].append((decodifica(rx3(zb,p,q,rng,op=7e-9),20)!=S).mean())
    print(p,"dBm  Si5351 %.4f | STM32 9 MHz %.4f | idem, amp op com metade do ruido %.4f"%tuple(np.mean(x) for x in e))
