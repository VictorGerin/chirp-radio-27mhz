"""'LoRa' caseiro em 27,12 MHz: chirp gerado por um pino do STM32F1 (72 MHz, pino em 9 MHz, 3a harmonica, 8 fases)."""
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
BW=125e3; F0=27e6; DF=120e3; OS=4; FCK=72e6
rng=np.random.default_rng(4)
def fase(s,SF,fs):
    """fase (em voltas) do chirp do simbolo s, com desvio DF para centrar em 27,12 MHz"""
    N=2**SF; T=N/BW; n=int(round(T*fs)); t=(np.arange(n)+.5)/fs; f=-BW/2+s*BW/N+BW*t/T; f=np.where(f>=BW/2,f-BW,f); return (np.cumsum(f)-f)/fs
def pino(simb,SF):
    """sequencia de atrasos (0 a 7 tiques) e forma de onda do pino amostrada a OS*72 MHz; devolve banda base em torno de 27,12 MHz"""
    fp=9e6; ph=np.concatenate([fase(s,SF,fp) for s in simb]); ph=ph+DF*np.arange(len(ph))/fp
    k=np.round(ph*8).astype(int)%8                       # fase desejada em passos de 45 graus
    at=(k*5)%8                                           # 1 tique = -135 graus em 27 MHz -> 5 tiques = +45
    tick=np.arange(len(ph)*8); v=((tick-np.repeat(at,8))%8<4).astype(float); x=np.repeat(v,OS)-.5
    fs=FCK*OS; D=int(fs/2.25e6); n=len(x)//D*D; t=np.arange(n)/fs; z=(x[:n]*np.exp(-2j*np.pi*(F0+DF)*t)).reshape(-1,D).mean(1); return z,2.25e6
def filtra(z,fs,b):
    Z=np.fft.fft(z); f=np.fft.fftfreq(len(z),1/fs); Z[abs(f)>b/2]=0; return np.fft.ifft(Z)
def demod(z,fs,SF):
    N=2**SF; d=int(fs/BW); y=z[::d][:N]; c=np.exp(-2j*np.pi*fase(0,SF,BW)); return abs(np.fft.fft(y*c))
def erro(SF,snr,quant,NT):
    N=2**SF; e=0; c=np.exp(-2j*np.pi*fase(0,SF,BW)); s=rng.integers(0,N,NT)
    for q in s:
        p=fase(q,SF,BW); u=np.exp(2j*np.pi*(np.round(p*8)/8 if quant else p)); r=u*10**(snr/20)+(rng.normal(size=N)+1j*rng.normal(size=N))/np.sqrt(2); e+=np.argmax(abs(np.fft.fft(r*c)))!=q
    return e/NT
if __name__=="__main__":
    SF=7; S=[0,40,100,64]; z,fs=pino(S,SF); n=int(2**SF/BW*fs)
    f=np.fft.fftfreq(len(z),1/fs); P=abs(np.fft.fft(z))**2; dentro=P[abs(f)<BW/2*1.1].sum()/P.sum(); print("energia em 125 kHz (de 2,25 MHz): %.0f%%"%(100*dentro))
    zf=filtra(z,fs,1.6*BW); print("simbolos do pino:",[int(np.argmax(demod(zf[i*n:(i+1)*n],fs,SF))) for i in range(4)],"esperado",S)
    for SF_,sn in ((7,(-6,-7.5,-9)),(9,(-11,-12.5,-14)),(12,(-19,-20,-22))):
        print("SF",SF_,[(q,"ideal %.3f  8 fases %.3f"%(erro(SF_,q,0,600),erro(SF_,q,1,600))) for q in sn],"taxa bruta %.0f bit/s"%(SF_*BW/2**SF_))
    AZ,LA,INK,SEC="#257de0","#f47230","#0b0b0b","#52514e"
    plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#c3c2b7","xtick.color":SEC,"ytick.color":SEC,"axes.labelcolor":SEC,"axes.titlelocation":"left"})
    fig,ax=plt.subplots(1,3,figsize=(17,5),layout="constrained")
    L=240; h=12; w=np.hanning(L); G=np.array([abs(np.fft.fftshift(np.fft.fft(zf[i:i+L]*w,512))) for i in range(0,len(zf)-L,h)]).T
    ax[0].imshow(20*np.log10(G/G.max()+1e-6),aspect="auto",origin="lower",extent=(0,len(zf)/fs*1e3,27120-1125,27120+1125),vmin=-30,vmax=0,cmap="Blues"); ax[0].set(ylim=(27020,27235),xlabel="Tempo (ms)",ylabel="Frequência (kHz)",title="Sinal do pino: 4 símbolos")
    for i,s in enumerate(S): ax[0].text((i+.5)*n/fs*1e3,27215,f"símbolo {s}",ha="center",color=INK)
    r=zf[n:2*n]; r=r/np.sqrt((abs(r)**2).mean()); q=r[::int(fs/BW)]; ns=(rng.normal(size=len(q))+1j*rng.normal(size=len(q)))/np.sqrt(2)*10**(7.5/20); t=np.arange(len(q))/BW*1e3
    ax[1].plot(t,(q+ns).real,color="#b9b8b0",lw=1.2,label="recebido"); ax[1].plot(t,q.real,color=AZ,lw=1.4,label="sinal original"); ax[1].legend(frameon=False,loc="upper right"); ax[1].set(title="No tempo: ruído com 5,6 vezes mais potência",xlabel="Tempo (ms)",ylabel="Amplitude",ylim=(-7,8.5))
    M=abs(np.fft.fft((q+ns)*np.exp(-2j*np.pi*fase(0,SF,BW)))); ax[2].bar(range(128),M/M.max(),color=AZ,width=.9); a=int(M.argmax()); ax[2].bar(a,1,color=LA,width=1.6); ax[2].text(a+3,.97,f"pico em {a}: símbolo achado",color=INK); ax[2].set(title="Depois de multiplicar pelo chirp inverso + FFT",xlabel="Símbolo",ylabel="Nível relativo",ylim=(0,1.1)); print("pico com ruido",a)
    fig.savefig("lora_27MHz.png",dpi=105,facecolor="white")
