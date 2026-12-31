"""Chirp de 500 kHz em 921 MHz tirado de um serializador de 1 bit do FPGA (8 bits por ciclo de logica = 8 rotacoes = 8 fases)."""
import numpy as np
rng=np.random.default_rng(1)
FC=921e6; BW=500e3; N=128
def fase(S,fs):
    n=int(round(N/BW*fs)); t=(np.arange(n)+.5)/fs; o=[]
    for s in S:
        f0=-BW/2+s*BW/N; tw=(N-s)/BW; p=f0*t+BW*BW/N*t*t/2; p=np.where(t>tw,p-BW*(t-tw),p); o.append(p)
    return np.concatenate(o)
def analisa(k,conf,S,VPP=.35):
    f0=FC/k; fb=8*f0; ph=fase(S,f0)
    if conf=="direto": m=np.round(ph*8)
    else:                                  # modelagem de ruido de 1a ordem no fasor de fase
        x=ph*8; e=0; m=np.empty(len(x)); 
        for i,v in enumerate(x): y=v-e; m[i]=np.round(y); e=m[i]-y
    m=m.astype(int); inv={(k*j)%8:j for j in range(8)}; j=np.array([inv[q] for q in m%8])   # rotacao que da a fase pedida
    # bit n do ciclo: 1 se (n+j)%8<4; componente em torno de FC: soma dos 8 bits com fase exp(-j2pi k n/8)
    B=((np.arange(8)[None,:]+j[:,None])%8<4)*2.-1
    z=(B*np.exp(-2j*np.pi*k*np.arange(8)/8)).sum(1)/8*np.sinc(k/8)*2          # amplitude de pico (logica +-1) ; retencao de 1 bit
    z=z*np.sinc(FC*.4e-9)                 # bordas de 0,4 ns
    zi=np.exp(2j*np.pi*ph); g=np.vdot(zi,z)/len(z); M=len(z); P=abs(np.fft.fft(z))**2/M**2; f=np.fft.fftfreq(M,1/f0)
    tot=P[abs(f)<13e6].sum(); c=P[abs(f)<.55*BW].sum(); viz=max(P[(abs(f)>a)&(abs(f)<a+3e4)].sum()+1e-30 for a in np.arange(.4e6,13e6,3e4))
    # erro no canal
    Z=np.fft.fft(z/g); Zi=np.fft.fft(zi); w=abs(f)<.6*BW; evm=np.sqrt((abs(Z[w]-Zi[w])**2).sum()/(abs(Zi[w])**2).sum())
    V=VPP*abs(g); PdBm=10*np.log10(V*V/2/100*1e3)
    # decodificacao
    n=len(z)//len(S); ds=n/N; er=[]
    zf=np.fft.ifft(np.where(abs(f)<.75*BW,np.fft.fft(z/g),0)); ix=np.round(np.arange(N*len(S))*ds).astype(int); y=zf[ix]; tt=np.arange(N)/BW; r=np.exp(-2j*np.pi*(-BW/2*tt+BW*BW/N*tt*tt/2))
    for snr in(None,-6,-7.5):
        e=[]
        for _ in range(1 if snr is None else 60):
            q=y+(0 if snr is None else (rng.normal(size=len(y))+1j*rng.normal(size=len(y)))/2**.5*10**(-snr/20)); e.append(np.mean([abs(np.fft.fft(q[i*N:(i+1)*N]*r)).argmax()!=s for i,s in enumerate(S)]))
        er.append(np.mean(e))
    print(f"harm {k:2d} {conf:9s}: fund {f0/1e6:6.1f} MHz, serial {fb/1e6:6.0f} Mb/s, fase por bit {(k*45)%360} | saida {PdBm:5.1f} dBm | no canal {100*c/tot:5.1f}% do que passa no SAW | erro no canal {100*evm:.1f}% | pior faixa 30 kHz fora do canal {10*np.log10(viz/c):.0f} dB | simbolos errados s/ ruido {er[0]:.3f}, -6 dB {er[1]:.3f}, -7,5 dB {er[2]:.3f}")
S=rng.integers(0,N,20)
for k in(7,9,11,13): 
    for c in("direto","moldado"): analisa(k,c,S)
