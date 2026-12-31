import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from gdist import *; from scipy.signal import firwin,fftconvolve
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#8a8984"})
A,O,GR,S,C="#2a78d6","#eb6834","#1baf7a","#52514e","#b9b8b2"; f=plt.figure(figsize=(13,14)); g=f.add_gridspec(3,3,height_ratios=[1.7,1,1],hspace=.42,wspace=.24)
x=f.add_subplot(g[0,:]); m=DD>=2
x.loglog(DD[m],np.array(R["livre"])[m]*1e6,color=GR,lw=2,label="NEC2, espaço livre (sem chão)"); x.loglog(DD[m],np.array(R["cm"])[m]*1e6,color=A,lw=2.6,marker="o",ms=6,label="NEC2, com chão (carrinho para mesa)"); x.loglog(DD[m],560*(3/DD[m])**2,color=O,lw=2,ls="--",label="Minha regra antiga, para dentro de casa")
x.axhline(2.4,color=S,lw=1,ls=":"); x.text(2.05,2.6,"abaixo daqui a FFT começa a errar",color=S,va="bottom")
x.set(xlim=(2,300),ylim=(.05,2000),xlabel="Distância, em metros",ylabel="Tensão na antena, em microvolts"); xt=[2,5,10,20,50,100,200,300]; x.set_xticks(xt,[str(q) for q in xt]); x.set_xticks([],minor=True); yt=[.1,1,10,100,1000]; x.set_yticks(yt,["0,1","1","10","100","1.000"]); x.grid(color="#e4e3de",lw=.8); x.legend(frameon=False,loc="upper right"); x.set_title("Quanto sinal chega em cada distância",loc="left",weight="bold")
for c,d in enumerate((60,150,300)):
    x=f.add_subplot(g[1,c]); E=R["cm"][R["d"].index(d)]; b=barras(sin2(E,40,np.random.default_rng(31+c))); col=[C]*128; col[40]=A; x.bar(k,b,width=.85,color=col); x.set(xlim=(-1,128),ylim=(0,b.max()*1.2),xticks=range(0,128,32),xlabel="Posição na FFT"); x.set_title(f"FFT a {d} m, campo aberto",loc="left",weight="bold"); x.grid(axis="y",color="#e4e3de",lw=.8); x.set_axisbelow(True); print(d,b.argmax())
    if c==0: x.set_ylabel("Milivolts")
x=f.add_subplot(g[2,:]); h=firwin(1501,9e3,fs=FS); y=sin2(R["cm"][R["d"].index(60)],40,np.random.default_rng(31)); z=2e3*fftconvolve((y-y.mean())*np.exp(-2j*np.pi*84e3*t),h,"same")
x.plot(t*1e3,z.real,color=A,lw=1.4,label="I"); x.plot(t*1e3,z.imag,color=O,lw=1.4,label="Q"); x.set(xlim=(0,8),ylim=(-7.5,9.5),ylabel="Milivolts",xlabel="Tempo, em milissegundos"); x.set_title("I e Q a 60 m, campo aberto",loc="left",weight="bold"); x.legend(frameon=False,ncol=2,loc="upper right"); x.grid(axis="y",color="#e4e3de",lw=.8)
f.savefig("grafico_distancia_nec2.png",dpi=100,facecolor="white",bbox_inches="tight",pad_inches=.3)
