"""De onde vem a largura de banda: mesma portadora de 434 MHz, sem modulacao e com QPSK em duas velocidades."""
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
AZ,LA,INK,SEC="#257de0","#f47230","#0b0b0b","#52514e"
plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#c3c2b7","xtick.color":SEC,"ytick.color":SEC,"axes.labelcolor":SEC,"axes.titlelocation":"left","axes.grid":True,"grid.color":"#e1e0d9","grid.linewidth":.7,"axes.axisbelow":True})
fs=32e6; N=2**20; rng=np.random.default_rng(3); t=np.arange(N)/fs
fig,ax=plt.subplots(3,2,figsize=(14,10),gridspec_kw={"width_ratios":[1,1.15]},layout="constrained")
for (a,b),(tit,Rs) in zip(ax,(("Sem dados: I e Q nunca mudam",0),("QPSK a 200 mil símbolos/s (0,4 Mbit/s)",2e5),("QPSK a 800 mil símbolos/s (1,6 Mbit/s)",8e5))):
    if Rs: n=int(fs/Rs); k=N//n+1; I=np.repeat(rng.choice([-1,1],k),n)[:N]; Q=np.repeat(rng.choice([-1,1],k),n)[:N]
    else: I=np.ones(N); Q=np.ones(N)
    s=t<20e-6; a.plot(t[s]*1e6,I[s]+1.6,color=AZ,lw=2); a.plot(t[s]*1e6,Q[s]-1.6,color=LA,lw=2); a.set_yticks([1.6,-1.6],["I(t)","Q(t)"]); a.set(title=tit,ylim=(-3.2,3.2),xlim=(0,20))
    z=(I+1j*Q)/np.sqrt(2); L=2**13; w=np.hanning(L); P=np.mean([abs(np.fft.fft(z[i:i+L]*w))**2 for i in range(0,N-L,L//2)],0); f=np.fft.fftfreq(L,1/fs); o=np.argsort(f); D=10*np.log10(P[o]/P.max()+1e-12); F=434+f[o]/1e6
    b.set(xlim=(431.5,436.5),ylim=(-50,12),ylabel="Nível (dB)")
    if Rs:
        b.fill_between(F,-50,D,color=AZ,alpha=.25,lw=0); b.plot(F,D,color=AZ,lw=1.3); r=Rs/1e6; b.annotate("",(434-r,5),(434+r,5),arrowprops=dict(arrowstyle="<->",color=LA,lw=1.8)); b.text(434+r+.08,5,f"largura principal: {2*r:.1f} MHz".replace(".",","),va="center",color=INK)
    else: b.vlines(434,-50,0,color=AZ,lw=2.5); b.plot(434,0,"^",color=AZ,ms=9); b.text(434.12,2,"impulso: largura zero",color=INK)
    b.set_title("Espectro em torno de 434 MHz")
ax[-1,0].set_xlabel("Tempo (µs)"); ax[-1,1].set_xlabel("Frequência (MHz)")
fig.savefig("largura_de_banda.png",dpi=105,facecolor="white")
