"""Chirp com o timer do STM32F1 de forma mais realista: o DMA so ajusta o periodo (ARR) a cada U tiques de 72 MHz.
Recepcao: I/Q ja em banda base, ADC de 12 bits, FFT."""
import numpy as np
from lora27 import fase,filtra,BW,F0,DF
OS=4; FCK=72e6; rng=np.random.default_rng(7); SF=7; N=128
def tx(simb,U):
    n=int(round(N/BW*FCK/U)); fu=FCK/U
    ph=np.concatenate([fase(s,SF,fu) for s in simb]); ph=ph+DF*(np.arange(len(ph))+.5)/fu
    k=np.round(ph*8).astype(int); T=len(k)*U; b=np.zeros(T+64); t=0; ka=k[0]; curto=99
    while t<T:
        kk=k[min(t//U,len(k)-1)]; d=(5*(kk-ka))%8; d=d-8 if d>4 else d; per=8+d; curto=min(curto,per)
        b[t:t+4]=1; t+=per; ka=kk
    x=np.repeat(b[:T],OS)-.5; fs=FCK*OS; D=128; m=len(x)//D*D; tt=np.arange(m)/fs
    z=(x[:m]*np.exp(-2j*np.pi*(F0+DF)*tt)).reshape(-1,D).mean(1); return z,fs/D,curto
def rx(z,fs,ns,snr=None,lsb=None):
    zf=filtra(z,fs,1.3*BW); zf=zf/np.sqrt((abs(zf)**2).mean()); d=fs/BW; idx=np.round(np.arange(ns*N)*d).astype(int); y=zf[np.minimum(idx,len(zf)-1)]
    if snr is not None: y=y+(rng.normal(size=len(y))+1j*rng.normal(size=len(y)))/np.sqrt(2)*10**(-snr/20)
    if lsb: g=lsb/np.sqrt((abs(y)**2).mean()/2); y=np.clip(np.round(y.real*g),-2048,2047)+1j*np.clip(np.round(y.imag*g),-2048,2047)
    c=np.exp(-2j*np.pi*fase(0,SF,BW)); return np.array([np.argmax(abs(np.fft.fft(y[i*N:(i+1)*N]*c))) for i in range(ns)])
S=rng.integers(0,N,40)
for U in (8,24,36,72,144,288):
    z,fs,c=tx(S,U); f=np.fft.fftfreq(len(z),1/fs); P=abs(np.fft.fft(z))**2; d=100*P[abs(f)<.55*BW].sum()/P.sum(); r=rx(z,fs,len(S))
    e=[np.mean([np.mean(rx(z,fs,len(S),q)!=S) for _ in range(25)]) for q in (-6,-7.5,-9)]
    print(f"ajuste a cada {U} tiques ({72/U:.2f} milhoes/s): energia na banda {d:.0f}% | sem ruido {np.sum(r==S)}/{len(S)} certos | erro a -6/-7,5/-9 dB: {e[0]:.3f}/{e[1]:.3f}/{e[2]:.3f} | menor periodo {c} tiques")
z,fs,_=tx(S,72)
for l in (.5,1,3,30,300): print("ADC com sinal+ruido de",l,"LSB rms: erro a -7,5 dB =",round(np.mean([np.mean(rx(z,fs,len(S),-7.5,l)!=S) for _ in range(25)]),4))
