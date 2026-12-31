import sys,io,contextlib,numpy as np; sys.path.insert(0,'disc')
with contextlib.redirect_stdout(io.StringIO()): import basemin as B
rng=np.random.default_rng(1); FS=72e6; L5=12.87e-6; F0=27e6; IFc=84e3
def H(f):   # campo a 3 m (uV/m rms) por volt de pico na harmonica
    f=np.maximum(np.asarray(f,float),1e6); return B.campo(f,1.,180,.22e-6,150e-12,L5)[1]
def fase(BW,SF,s,rate,n):   # fase do chirp (ciclos) em instantes de atualizacao
    N=2**SF; T=N/BW; t=np.arange(n)/rate; fi=(s/N*BW+BW/T*(t%T))%BW-BW/2+IFc; return np.cumsum(fi)/rate
def pa8(BW,SF,rate,dith,nsym):
    d=int(FS/rate); T=2**SF/BW; n=int(T*rate); k=[]
    ph=0
    for _ in range(nsym):
        p=fase(BW,SF,rng.integers(2**SF),rate,n)+ph; ph=p[-1]%1; k.append(np.floor(p*8+(rng.random(n) if dith else .5)).astype(int))
    k=(3*np.concatenate(k))%8; k=np.repeat(k,d); m=np.arange(len(k)); return np.where((m+k)%8<4,3.3,0.)
def espectro(x,rbw=9e3):
    n=int(FS/rbw*1.5); w=np.hanning(n); S=0; c=0
    for i in range(0,len(x)-n,n//2): S=S+abs(np.fft.rfft((x[i:i+n]-1.65)*w))**2; c+=1
    f=np.fft.rfftfreq(n,1/FS); a=2*np.sqrt(S/c)/w.sum(); return f,a*H(f)      # equivale a leitura em ~9 kHz
if __name__=="__main__":
    R={}
    for n,a in dict(largo=(125e3,7,1.125e6,False,12),estreito=(16e3,7,1.125e6,False,3),final=(16e3,7,1.5e6,True,3)).items():
        x=pa8(*a); f,e=espectro(x); R[n]=(f,e); fc=F0+IFc; q=(f>26e6)&(f<28.3e6); fora=abs(f-fc)>12e3
        i=np.argmax(np.where(q&fora,e,0)); g=np.argmax(np.where(~q&(f>2e6)&(f<36e6),e,0)); print(n,"pico util %.0f"%e[q].max(),"| maior a >12 kHz: %.0f uV/m em %.3f MHz"%(e[i],f[i]/1e6),"| resto %.0f em %.2f"%(e[g],f[g]/1e6))
    np.savez("disc/tx.npz",f=R["final"][0],fin=R["final"][1],lar=R["largo"][1],est=R["estreito"][1])
