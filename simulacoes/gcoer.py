import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from coer import *
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#8a8984"})
A,O,S,C="#2a78d6","#eb6834","#52514e","#b9b8b2"; f=plt.figure(figsize=(13,17)); g=f.add_gridspec(4,2,height_ratios=[1,1.15,1.15,.9],hspace=.5,wspace=.18)
from gfft import barras as velha,sinal
import gfft; y=2.21+Ed(60)*G*np.cos(2*np.pi*fase(40,gfft.t)); b0=velha(y); L=np.arange(-PAD,TS+PAD,1/FS)
r=np.random.default_rng(1); a=nc; 
import coer; coer.nc=0.; z=lote(Ed(60),np.array([40]),r); b1=barras(z)[0]; coer.nc=a
for i,(b,tt,cc) in enumerate(((b0,"1a. Conta antiga: vaza para 39 e 41",C),(b1,"1b. Conta nova: um pico limpo no 40",C))):
    x=f.add_subplot(g[0,i]); k=np.arange(32,49); q=b[32:49]; x.bar(k,q,width=.8,color=[A if v==40 else cc for v in k]); x.set(xticks=range(32,49,2),ylim=(0,5),xlabel="Posição na FFT (60 m, sem ruído)"); x.set_title(tt,loc="left",weight="bold"); x.grid(axis="y",color="#e4e3de",lw=.8); x.set_axisbelow(True)
    if i==0: x.set_ylabel("Milivolts")
    print("viz",q[7]/q[8],q[9]/q[8])
bn=np.arange(0,1.3,.02)
for i,d in enumerate((150,200)):
    B,_=roda(d,4000,77+i,s=40); s=B[:,40]; mx=np.delete(B,40,1).max(1); x=f.add_subplot(g[1+i,:]); x.hist(np.delete(B,40,1).ravel(),bn,density=True,color=C,label="uma barra de ruído qualquer"); x.hist(mx,bn,density=True,histtype="step",color=S,lw=2,label="a maior barra de ruído de cada chirp"); x.hist(s,bn,density=True,color=O,alpha=.75,label="a barra da palavra 40")
    x.set(xlim=(0,1.2),yticks=[],xlabel="Altura da barra, em milivolts",ylabel="Quantas vezes apareceu"); x.spines["left"].set_visible(False); x.legend(frameon=False,loc="upper right"); x.set_title(("2. A 150 m: os grupos não se tocam, nenhum erro" if d==150 else "3. A 200 m: os grupos começam a se misturar, menos de 1% de erro"),loc="left",weight="bold"); print(d,"erros",(mx>s).sum(),"medias",np.delete(B,40,1).mean(),mx.mean(),s.mean(),"min s",s.min(),"max mx",mx.max())
x=f.add_subplot(g[3,0]); o=json.load(open("coer.json")); d=np.array([int(q) for q in o]); e=np.array([o[str(q)][0] for q in d]); e2=np.array([o[str(q)][1+2] for q in d]); od=[100,150,200,250,300]; oe=[json.load(open("nec_err.json"))[str(q)][1] for q in od]
x.plot(d,e,color=A,lw=2.4,marker="o",label="conta nova"); x.plot(od,oe,color=O,lw=2,ls="--",marker="o",label="conta antiga"); x.set(xlim=(95,305),ylim=(-2,100),xlabel="Distância, em metros",ylabel="Chirps errados, em %"); x.set_title("4. Erro por distância",loc="left",weight="bold"); x.legend(frameon=False,loc="upper left"); x.grid(color="#e4e3de",lw=.8)
x=f.add_subplot(g[3,1]); z=lote(Ed(200),np.array([40]),np.random.default_rng(4))[0]*1e3; x.plot(tn*1e3,z.real,color=A,lw=1.4,label="I"); x.plot(tn*1e3,z.imag,color=O,lw=1.4,label="Q"); m=abs(np.r_[z.real,z.imag]).max(); x.set(xlim=(0,8),ylim=(-1.1*m,1.5*m),xlabel="Tempo, em milissegundos",ylabel="Milivolts"); x.set_title("5. I e Q de um chirp a 200 m",loc="left",weight="bold"); x.legend(frameon=False,ncol=2,loc="upper right"); x.grid(axis="y",color="#e4e3de",lw=.8)
f.savefig("grafico_alcance_corrigido.png",dpi=90,facecolor="white",bbox_inches="tight",pad_inches=.3)
