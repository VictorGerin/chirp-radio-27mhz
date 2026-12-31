import sys; sys.path.insert(0,'disc'); import numpy as np
from multiprocessing import Pool
fs=9e6/14; BW=16e3; SF=7; N=2**SF; T=N/BW; n=int(round(T*fs)); t=np.arange(n)/fs; IFc=84e3; G=60; kB=1.38e-23
def chirp(s,f0=0.): fi=(s/N*BW+BW/T*t)%BW-BW/2; return np.exp(2j*np.pi*(np.cumsum(fi)/fs+f0*t))
base=np.conj(chirp(0))
nEXT=.1*10**((37.2+20*np.log10(27.)-95.5)/20)*1e-6      # ruido urbano (ITU P.372, cidade), vareta 20 cm, V/rtHz na antena
nCIR=18e-9; nADC=1.2e-3/np.sqrt(fs/2)/G
def emf(d,p=1.): return 8.286e-3*.1*(3/np.maximum(d,1e-9))**p*np.where(d<1.,1,1)   # rms
def rx(s,d,p,rng,motor=0.,f0=0.):
    z=np.real(chirp(s)*np.exp(2j*np.pi*(IFc+f0)*t))*emf(d,p)*np.sqrt(2)
    nn=np.sqrt(2*(nEXT**2+nCIR**2))*np.sqrt(fs/2)*rng.standard_normal(n); v=(z+nn)*G
    if motor:   # faiscas: 'motor' pulsos/s, cada um satura o amplificador por ~10 us
        for i in rng.integers(0,n,rng.poisson(motor*T)): v[i:i+int(10e-6*fs)+1]+=rng.choice([-3,3])
    v=np.clip(2.36+v,0.1,3.3); return np.round((v+1.2e-3*rng.standard_normal(n))/3.3*4095)/4095*3.3
def dec(v,f0=0.,lim=True):
    v=v-np.median(v)
    if lim: v=np.where(abs(v)>4*1.4826*np.median(abs(v)),0,v)
    x=v*np.exp(-2j*np.pi*(IFc+f0)*t)*base; M=n; F=abs(np.fft.fft(x))/n; f=np.fft.fftfreq(n,1/fs); k=np.round(f/(1/T)).astype(int); m=np.abs(k)<=N; P=np.zeros(N); np.maximum.at(P,k[m]%N,F[m]); return P
def ser(a):
    d,p,mot,nt=a; rng=np.random.default_rng(int(d*1000)+int(mot)); e=0
    for _ in range(nt):
        s=rng.integers(N); e+=dec(rx(s,d,p,rng,mot)).argmax()!=s
    return e/nt
if __name__=="__main__":
    print("nV/rtHz ext %.1f circ %.1f adc %.1f; em 16 kHz total uV %.1f"%(nEXT*1e9,nCIR*1e9,nADC*1e9,1e6*np.sqrt((2*nEXT**2+2*nCIR**2+nADC**2)*BW)))
    D=[5,10,20,30,40,50,60,70,80,100,120]
    out={}
    with Pool(2) as p:
        for n_,pe,mot in(("casa",2.,0),("casa+motor",2.,5000),("m20k",2.,20000)):
            out[n_]=p.map(ser,[(d*(1),pe,mot,400) for d in D]); print(n_,dict(zip([d*(1) for d in D],out[n_])),flush=True)
    np.savez("disc/ser.npz",D=D,casa=out["casa"],motor=out["casa+motor"],m20k=out["m20k"])
