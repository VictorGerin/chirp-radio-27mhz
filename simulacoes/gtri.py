import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from antri import adc,fft128,FS
from scipy.signal import firwin,fftconvolve
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#8a8984"})
A,O,G,S,C="#2a78d6","#eb6834","#1baf7a","#52514e","#b9b8b2"; cor=dict(Alice=A,Bob=O,Clara=G)
fala=[("Alice",.6,8.6),("Clara",9.6,25.6),("Bob",26.6,34.6)]; Y={n:adc(np.load(f"disc/tri_{n[0].lower()}.npy")) for n in cor}
f=plt.figure(figsize=(13,15.5)); g=f.add_gridspec(6,3,height_ratios=[.35,1,1,1,1.05,1.15],hspace=.75,wspace=.22)
x=f.add_subplot(g[0,:]); x.set_title("Quem está falando",loc="left",weight="bold"); x.set(xlim=(0,35),ylim=(0,1),yticks=[]); x.spines["left"].set_visible(False)
for n,a,b in fala: x.axvspan(a,b,color=cor[n],lw=0); x.text((a+b)/2,.48,{"Alice":"Alice","Clara":"Clara pede para entrar","Bob":"Bob"}[n],ha="center",va="center",color="white",weight="bold")
for i,(n,d) in enumerate((("Alice","Bob a 5 m, Clara a 15 m"),("Bob","Alice a 5 m, Clara a 12 m"),("Clara","Alice a 15 m, Bob a 12 m"))):
    x=f.add_subplot(g[i+1,:]); t,y=Y[n]; x.plot(t*1e3,y,color=cor[n],lw=.35); x.set(xlim=(0,35),ylim=(0,3.5),ylabel="Volts"); x.set_title(f"PA0 de {n} ({d})",loc="left",weight="bold"); x.grid(axis="y",color="#e4e3de",lw=.8); x.set_axisbelow(True)
    for q,a,b in fala:
        if q==n: x.axvspan(a,b,color=cor[n],alpha=.13,lw=0); x.text((a+b)/2,.12,"falando: ignora o que ouve",ha="center",color=S,bbox=dict(fc="white",ec="none",alpha=.8,pad=1.5))
    if i==2: x.set_xlabel("Tempo, em milissegundos")
x=f.add_subplot(g[4,:]); t,y=Y["Alice"]; m=(t>8.6e-3)&(t<14.6e-3); m2=(t>8.0e-3)&(t<15e-3); h=firwin(1501,10e3,fs=FS); z=2e3*fftconvolve((y[m2]-np.median(y[m2]))*np.exp(-2j*np.pi*84e3*t[m2]),h,"same"); tt=t[m2]*1e3
x.plot(tt,z.real,color=A,lw=1.5,label="I"); x.plot(tt,z.imag,color=O,lw=1.5,label="Q"); x.set(xlim=(8.6,14.6),ylim=(-28,28),ylabel="Milivolts",xlabel="Tempo, em milissegundos"); x.set_title("I e Q em Alice: ela para de falar em 8,6 ms e já pega o chirp da Clara",loc="left",weight="bold"); x.legend(frameon=False,ncol=2,loc="upper right"); x.grid(axis="y",color="#e4e3de",lw=.8)
x.axvline(9.6,color=S,lw=1,ls=":"); x.text(9.65,-26,"Clara começa",color=S)
def bar(ax,tq,yq,t0,tit,des):
    q=fft128(tq,yq,t0*1e-3).reshape(-1,4).max(1); c=[C]*128
    for j,co in des: c[j]=co
    ax.bar(range(128),q,width=.85,color=c); ax.set_title(tit,loc="left",weight="bold",fontsize=10.5); ax.set(xlim=(-1,128),xticks=range(0,128,32),xlabel="Posição na FFT",ylim=(0,q.max()*1.2)); ax.grid(axis="y",color="#e4e3de",lw=.8); ax.set_axisbelow(True)
q=f.add_subplot(g[5,0]); q.set_ylabel("Milivolts"); bar(q,*Y["Alice"],9.6,"Alice ouve Clara, a 15 m",[(125,G)])
bar(f.add_subplot(g[5,1]),*Y["Clara"],26.6,"Clara ouve Bob, a 12 m",[(24,O)])
bar(f.add_subplot(g[5,2]),*adc(np.load("disc/tri_col_metade.npy")),.6,"Colisão: aparecem dois picos",[(42,O),(7,G)])
f.savefig("grafico_tres_modulos.png",dpi=100,facecolor="white",bbox_inches="tight",pad_inches=.3)
