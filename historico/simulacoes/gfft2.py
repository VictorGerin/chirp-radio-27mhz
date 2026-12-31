import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from gfft import *
from scipy.signal import firwin,fftconvolve
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#8a8984"})
A,O,S,C="#2a78d6","#eb6834","#52514e","#b9b8b2"; f=plt.figure(figsize=(13,11)); g=f.add_gridspec(3,3,hspace=.55,wspace=.22)
for r,G2 in enumerate((1,10)):
    for c,d in enumerate((15,45,80)):
        x=f.add_subplot(g[r,c]); b=barras(sinal(d,G2,40,rng=np.random.default_rng(21+c))); col=[C]*128; col[40]=A; x.bar(k,b,width=.85,color=col)
        x.set_title(f"{d} m, "+("ganho atual" if r==0 else "ganho 10 vezes maior"),loc="left",weight="bold"); x.set(xlim=(-1,128),ylim=(0,b.max()*1.2),xticks=range(0,128,32),xlabel="Posição na FFT"); x.grid(axis="y",color="#e4e3de",lw=.8); x.set_axisbelow(True)
        if c==0: x.set_ylabel("Milivolts")
        if r==0 and c==0: x.text(43,b[40]*.93,"símbolo enviado: 40",color=S,fontsize=10)
        print(G2,d,b.argmax())
x=f.add_subplot(g[2,:]); h=firwin(1501,9e3,fs=FS)
y=sinal(45,1,40,rng=np.random.default_rng(22)); z=2e3*fftconvolve((y-y.mean())*np.exp(-2j*np.pi*84e3*t),h,"same")
x.plot(t*1e3,z.real,color=A,lw=1.3,label="I"); x.plot(t*1e3,z.imag,color=O,lw=1.3,label="Q"); x.set(xlim=(0,8),ylabel="Milivolts",xlabel="Tempo, em milissegundos"); m=abs(np.r_[z.real,z.imag]).max(); x.set_ylim(-1.1*m,1.4*m); x.set_title("I e Q a 45 m, ganho atual: parece só ruído, mas a FFT ainda acha o símbolo",loc="left",weight="bold"); x.legend(frameon=False,ncol=2,loc="upper right"); x.grid(axis="y",color="#e4e3de",lw=.8)
f.savefig("grafico_limite_fft.png",dpi=100,facecolor="white",bbox_inches="tight",pad_inches=.3)
