import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#8a8984"})
A,O,S,C="#2a78d6","#eb6834","#52514e","#b9b8b2"
R=np.load("disc/colc_R.npy",allow_pickle=True).item(); f=plt.figure(figsize=(12,11)); g=f.add_gridspec(3,2,height_ratios=[1,1,.9],hspace=.5,wspace=.16)
for i,(n,t) in enumerate((("nada","Falo sozinho"),("ouve","O outro está ouvindo, a uns 7 m"),("fala","Colisão: o outro fala junto, a uns 7 m"),("ouve_fraco","O outro está ouvindo, a uns 2 m"))):
    x=f.add_subplot(g[i//2,i%2]); q=R[n]["q"]*1e3; c=[C]*128
    if n=="ouve_fraco": c[38]=A
    x.bar(range(128),q,width=.8,color=c); x.set_title(t,loc="left",weight="bold"); x.set(ylim=(0,95),xlim=(-1,128),xticks=range(0,128,16)); x.grid(axis="y",color="#e4e3de",lw=.8); x.set_axisbelow(True)
    if i%2==0: x.set_ylabel("Milivolts")
    if i>1: x.set_xlabel("Posição na FFT")
    if n=="ouve_fraco": x.annotate("eco da minha\nprópria mensagem",(39.5,74),(50,72),va="center",arrowprops=dict(arrowstyle="-",color=S))
    else: x.text(2,85,"só ruído da minha própria fala",color=S)
x=f.add_subplot(g[2,:]); r=R["fala"]; t=r["t"]*1e3; m=(t>2)&(t<4); z=r["z"][m]*1e3
x.plot(t[m],z.real,color=A,lw=1.6,label="I"); x.plot(t[m],z.imag,color=O,lw=1.6,label="Q"); x.set_title("I e Q na colisão: o sinal do outro some no meio da minha fala",loc="left",weight="bold"); x.set(xlabel="Tempo, em milissegundos",ylabel="Milivolts",xlim=(2,4)); l=abs(np.r_[z.real,z.imag]).max(); x.set_ylim(-1.1*l,1.35*l); x.legend(frameon=False,ncol=2,loc="upper right"); x.grid(axis="y",color="#e4e3de",lw=.8)
f.savefig("grafico_colisao.png",dpi=105,facecolor="white",bbox_inches="tight",pad_inches=.3)
