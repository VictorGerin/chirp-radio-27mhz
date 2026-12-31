"""Chave de 8 posicoes com pesos de cosseno; comparacao com 4 posicoes."""
import numpy as np, cadeia27 as c
from cadeia27 import *
for N8,h in((4,1),(8,1),(16,1),(8,3)):
    n=np.arange(N8); th=2*np.pi*n/N8; w=np.cos(h*th); H={}
    for k in range(1,18):   # amplitude do cosseno k contido nos degraus
        x=np.linspace(0,1,48000,endpoint=False); p=w[np.round(x*N8).astype(int)%N8]; H[k]=2*(p*np.cos(2*np.pi*k*x)).mean()
    print(N8,"posicoes, pesos p/ harmonica",h,"pesos",w.round(2),"| contidos:",{k:round(v,2) for k,v in H.items() if abs(v)>.01})
def rx(z,PdBm,ppm,rng,NP,Ch,op,g,fc=180e3,df=30e3):
    p=(abs(z)**2)[abs(z)>.3*abs(z).max()].mean()/100; z=z*np.sqrt(1e-3*10**(PdBm/10)/p); n=len(z); f=np.fft.fftfreq(n,1/FB)
    s=np.sqrt(KT*10**3.7*FB*50); z=z+s*(rng.normal(size=n)+1j*rng.normal(size=n)); z=np.fft.ifft(np.fft.fft(z)*Hrx(F0+f))*2
    fl=9e6*(1+ppm*1e-6); T=1/fl; nc=int((n-2)/FB*fl); tc=np.arange(nc)*T; ix=tc*FB; i=ix.astype(int); a=ix-i
    zz=(z[i]*(1-a)+z[i+1]*a)*np.exp(2j*np.pi*(F0-3*fl)*tc); w=2*np.pi*3*fl; tau=RT*Ch; d=T/NP; al=np.exp(-d/tau-T/(R1*Ch)); S=0
    for q in range(NP):
        t0=q*d; wq=(np.exp(1j*w*(t0+d))-np.exp(1j*w*t0-d/tau))/tau/(1j*w+1/tau); S=S+np.exp(-2j*np.pi*3*q/NP)*lfilter([1],[1,-al],(zz*wq).real)
    b=1-np.exp(-2*np.pi*fc*T); y=[]; ta=np.arange(int(nc*T*FAD)-3)/FAD; ja=(ta/T).astype(int); lsb=VREF/4096
    for u in(S.real,S.imag):
        u=u+rng.normal(size=nc)*op*np.sqrt(fl/2); u=lfilter([b],[1,b-1],lfilter([b],[1,b-1],u))*g; y.append(np.clip(np.round((u[ja]+VREF/2)/lsb),0,4095)*lsb-VREF/2)
    return (y[0]+1j*y[1])*np.exp(-2j*np.pi*df*ta)
rng=np.random.default_rng(2); S=rng.integers(0,N,20); c.DF=30e3; zb=fasor(transmite(pino(S)))
for p in(-88,-90,-91,-92,-93,-94):
    e=[[],[]]
    for _ in range(80):
        q=rng.uniform(-50,50); e[0].append((decodifica(rx(zb,p,q,rng,4,3.3e-9,15e-9,1350),20)!=S).mean()); e[1].append((decodifica(rx(zb,p,q,rng,8,1.5e-9,2.4*15e-9,300),20)!=S).mean())
    print(p,"4 posicoes %.4f | 8 posicoes %.4f"%tuple(np.mean(x) for x in e))
