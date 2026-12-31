"""Cadeia completa: timer do STM32F1 -> filtros -> canal com ruido -> filtro -> Tayloe -> amp op -> ADC 12 bits -> sincronismo -> simbolos."""
import numpy as np
from scipy.signal import lfilter
from par27 import *
from lora27 import fase
BW=125e3; SF=7; N=128; F0=27.12e6; DF=120e3; FCK=72e6; OS=8; FS=FCK*OS; DEC=256; FB=FS/DEC
RO=40.                                   # resistencia aproximada do pino
CI,CC=18e-12,3.3e-12; CT=ajusta(CI,CC,50,50)*1e-12
NUP,NDN=8,2
# --- transmissor: pino(Ro) - R1 10 - BPF - atenuador pi - passa-baixa - 50 ohm
AT=[("R",5,0,82.),("R",5,6,100.),("R",6,0,82.)]
def rtx(ct=CT): return [("R",1,2,10.)]+bpf(2,5,3,4,CI,CC,*ct)+AT+[(t,a+5 if a else 0,b+5 if b else 0,v) for t,a,b,v in lpf(1,2,3)]
def Htx(f,sai=8,ct=CT): return rede(f,rtx(ct),8,RO,50,1,sai)
def Hrx(f,ct=CT): return 2*rede(f,bpf(1,4,2,3,CI,CC,*ct),4,50,50)   # 1 = maxima transferencia (tensao casada)
def fase_quadro(simb,fs):
    ph=[fase(0,SF,fs)]*NUP+[-fase(0,SF,fs)]*NDN+[fase(s,SF,fs) for s in simb]; ph=np.concatenate(ph); return ph+DF*(np.arange(len(ph))+.5)/fs
def pino(simb,U=72,folga=1.3e-4):
    """nivel logico do pino a 72 MHz; DMA corrige um periodo a cada U tiques"""
    k=np.round(fase_quadro(simb,FCK/U)*8).astype(int); T=len(k)*U; b=np.zeros(T+64); t=0; ka=k[0]
    while t<T:
        kk=k[min(t//U,len(k)-1)]; d=(5*(kk-ka))%8; d=d-8 if d>4 else d; b[t:t+4]=1; t+=8+d; ka=kk
    z=np.zeros(int(folga*FCK)); x=np.concatenate([z,b[:T],z]); from scipy.fft import next_fast_len as q; m=q(len(x)//32+1); return np.concatenate([x,np.zeros(32*m-len(x))])
def transmite(b,ct=CT,sai=8,tr=6e-9):
    """tensao real no no 'sai' (com bordas de tr) a FS"""
    x=3.3*np.repeat(b,OS); X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/FS); X*=np.sinc(f*tr)
    if sai==0: return np.fft.irfft(X,len(x))
    g=np.concatenate([np.arange(0,20e6,1e5),np.arange(20e6,35e6,5e3),np.arange(35e6,FS/2+2e5,1e5)]); h=Htx(g,sai,ct); X*=np.interp(f,g,h.real)+1j*np.interp(f,g,h.imag); return np.fft.irfft(X,len(x))
def fasor(v):
    """fasor (pico) em torno de 27,12 MHz a FB=2,25 MHz, por FFT"""
    V=np.fft.rfft(v); n=len(v); df=FS/n; i0=int(round(F0/df)); m=n//DEC; h=m//2; Z=np.zeros(m,complex); Z[:h]=V[i0:i0+h]; Z[-h:]=V[i0-h:i0]
    z=np.fft.ifft(Z)*m*2/n; return z*np.exp(2j*np.pi*(i0*df-F0)*np.arange(m)/FB)
# --- receptor
RT=50+5.; CH=6.8e-9; R1,RF=2.2e3,100e3; G1=RF/R1; G2=10.; FC2=90e3; VREF=3.3; FAD=500e3; TAD0=2e-6
KT=1.38e-23*290
def recebe(z,PdBm,FadB=37.,ppm=0.,rng=None,cw=None,ideal=False):
    """z: fasor transmitido (tensao em 50 ohm); PdBm: potencia recebida; FadB: ruido externo; devolve I/Q do ADC (volts), a FAD"""
    p=(abs(z)**2)[abs(z)>.3*abs(z).max()].mean()/100; z=z*np.sqrt(1e-3*10**(PdBm/10)/p); n=len(z); f=np.fft.fftfreq(n,1/FB)
    if rng is not None: s=np.sqrt(KT*10**(FadB/10)*FB*50*2/2); z=z+s*(rng.normal(size=n)+1j*rng.normal(size=n))   # fasor de pico: E|z|^2=2*P*50
    if cw: z=z+np.sqrt(100*1e-3*10**(cw[0]/10))*np.exp(2j*np.pi*cw[1]*np.arange(n)/FB)
    z=np.fft.ifft(np.fft.fft(z)*Hrx(F0+f))*2             # tensao em aberto vista pelo Tayloe
    flo=F0*(1+ppm*1e-6); T=1/flo; nc=int((n-2)/FB*flo); tc=np.arange(nc)*T; ix=tc*FB; i=ix.astype(int); a=ix-i
    zz=(z[i]*(1-a)+z[i+1]*a)*np.exp(2j*np.pi*(F0-flo)*tc)  # fasor visto no relogio do receptor
    w=2*np.pi*flo; tau=RT*CH; al=np.exp(-T/4/tau-T/(R1*CH)); V=[]
    for q in range(4):                                    # integra exatamente cada quarto de ciclo (RC)
        t0=q*T/4; p0=(1j*w+1/tau); wq=(np.exp(1j*w*(t0+T/4))-np.exp(1j*w*t0-T/4/tau))/tau/p0; V.append(lfilter([1],[1,-al],(zz*wq).real))
    I=V[0]-V[2]; Q=V[1]-V[3]
    b=1-np.exp(-2*np.pi*FC2*T); y=[]
    for u in(I,Q):
        if rng is not None: u=u+rng.normal(size=nc)*15e-9*np.sqrt(flo/2)
        u=lfilter([b],[1,b-1],lfilter([b],[1,b-1],G1*u))*G2*1.0; y.append(u)
    ta=np.arange(int(nc*T*FAD)-3)/FAD+TAD0*0; ja=(ta/T).astype(int); y=[u[ja] for u in y]
    lsb=VREF/4096; y=[np.clip(np.round((u+VREF/2)/lsb),0,4095)*lsb-VREF/2 for u in y]; r=y[0]-1j*y[1]
    return r
# --- decodificacao
M=int(FAD/BW)                             # 4 amostras por chip
Zp=16
def dech(r,t0,sinal,cfo=0.):
    """FFT de um simbolo que comeca em t0 (em chips, fracionario)"""
    i=np.arange(N*M)+int(round(t0*M)); i=np.clip(i,0,len(r)-1); eps=(i[0]-t0*M)/M; t=(np.arange(N*M)/M+eps)/BW
    c=np.exp(-2j*np.pi*sinal*(-BW/2*t+BW/2/(N/BW)*t*t)-2j*np.pi*cfo*t); return r[i]*c
def pico(x,zp=Zp):
    X=np.fft.fft(x,N*M*zp); A=abs(X); k=int(A.argmax()); a,b,c=A[k-1],A[k],A[(k+1)%len(A)]; d=.5*(a-c)/(a-2*b+c); f=(k+d)/zp; return (f-N*M if f>N*M/2 else f),A
def espectro(r,t0,sinal,cfo=0.):
    A=abs(np.fft.fft(dech(r,t0,sinal,cfo))); return A[:N]+A[-N:]     # soma as duas partes do chirp que da a volta
def sincroniza(r):
    """acha inicio e erro de frequencia com chirps subindo e descendo"""
    ns=len(r)//(N*M); best=None
    P=np.array([espectro(r,j*N,1) for j in range(ns)]); 
    # 1) janela com 6 picos iguais seguidos
    j=int(np.argmax([P[j:j+NUP-2].sum(0).max() for j in range(0,ns-NUP)])); S=P[j:j+NUP-2].sum(0); u=int(S.argmax()); u=u-N if u>N/2 else u
    # 2) para cada alinhamento possivel, procura o par de chirps descendo
    t=j*N-u; cand=[]
    for s in range(0,NUP+3):
        a=t+s*N
        if a<-N or a+2*N>len(r)/M: continue
        E=espectro(r,a,-1)+espectro(r,a+N,-1); cand.append((E.max(),a,int(E.argmax())))
    _,a,v=max(cand); v=v-N if v>N/2 else v; a=a+v/2; cfo=v/2                 # em chips e em raias
    # 3) ajuste fino, media dos dois tipos
    for _ in range(2):
        fu=np.mean([refina(r,a-m*N,1,cfo) for m in range(2,NUP)]); fd=np.mean([refina(r,a+m*N,-1,cfo) for m in range(2)])
        cfo+=(fu+fd)/2; a-=(fu-fd)/2
    return a+NDN*N,cfo*BW/N
def refina(r,t0,s,cfo):
    x=dech(r,t0,s,cfo*BW/N); g=np.arange(-1.5,1.51,.1); k=np.arange(N*M)/(N*M); A=abs(np.exp(-2j*np.pi*np.outer(g,k))@x); i=int(np.clip(A.argmax(),1,len(g)-2)); a,b,c=A[i-1:i+2]; return g[i]+.1*np.clip(.5*(a-c)/(a-2*b+c-1e-30),-1,1)
def decodifica(r,ns,ret=False):
    a,cfo=sincroniza(r); E=np.array([espectro(r,a+m*N,1,cfo) for m in range(ns)]); s=E.argmax(1); return (s,a,cfo,E) if ret else s
if __name__=="__main__":
    print("trimmers totais",CT*1e12); rng=np.random.default_rng(1); S=rng.integers(0,N,20); v=transmite(pino(S)); z=fasor(v)
    on=slice(int(3e-4*FS),int(15e-3*FS)); print("P total saida mW",(v[on]**2).mean()/50*1e3,"fasor mW",(abs(z[int(3e-4*FB):int(15e-3*FB)])**2).mean()/100*1e3)
    ref=transmite(pino(S),sai=0)
    for ppm in(0,50,-50): r=recebe(z,-60,ppm=ppm,rng=rng); s,a,c,_=decodifica(r,20,True); print("ppm",ppm,"certos",(s==S).sum(),"cfo Hz",round(c),"inicio",round(a,2),"rms V",r.std())
    r=recebe(z,-200,rng=rng); print("ruido no ADC rms mV",r.real.std()*1e3)
    print("ganho em banda dB", [round(20*np.log10(abs(recebe(z,-60).real[1000:6000]).std()+1e-12),1)])
