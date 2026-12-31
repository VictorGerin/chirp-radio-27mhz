import json,numpy as np,matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, schemdraw, schemdraw.elements as e
from matplotlib.ticker import FuncFormatter
AZ,LA,INK,SEC,CZ="#257de0","#f47230","#0b0b0b","#52514e","#b9b8b0"
plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#c3c2b7","xtick.color":SEC,"ytick.color":SEC,"axes.labelcolor":SEC,"axes.titlelocation":"left","axes.grid":True,"grid.color":"#e1e0d9","grid.linewidth":.7,"axes.axisbelow":True})
o=json.load(open("ant.json")); k=list(o); b=np.load("bl.npz"); br=lambda v,n=1:f"{v:.{n}f}".replace(".",",")
fig,ax=plt.subplots(2,2,figsize=(16,11),layout="constrained"); ax=ax.ravel(); x=np.arange(5); lb=["0,25 m","0,5 m","1 m","1,5 m","2,7 m"]
a=ax[0]; p1=[o[q]["d_igual"] for q in k]; p2=[o[q]["d_comp"] for q in k]; a.bar(x-.2,p1,.36,color=CZ,label="mesma potência (0,017 mW)"); a.bar(x+.2,p2,.36,color=AZ,label="atenuador reduzido para compensar")
for i in x: a.text(i-.2,p1[i]+5,f"{p1[i]:.0f}",ha="center",color=INK); a.text(i+.2,p2[i]+5,f"{p2[i]:.0f}",ha="center",color=INK)
a.set_xticks(x,lb); a.legend(frameon=False,loc="upper left"); a.set(title="1. Alcance na cidade, com bobina e 10 dB de folga",xlabel="Comprimento de cada braço (nas duas pontas)",ylabel="Distância (m)",ylim=(0,440))
a=ax[1]; a.bar(x,[100*o[q]["eta"] for q in k],.5,color=AZ); [a.text(i,100*o[q]["eta"]+2,br(100*o[q]["eta"],0)+"%",ha="center",color=INK) for i,q in enumerate(k)]; a.set_xticks(x,lb); a.set(title="2. Eficiência: quanto vira onda (o resto aquece a bobina)",xlabel="Comprimento de cada braço",ylabel="%",ylim=(0,112))
a=ax[2]
for z,c,l,w in((b["Zn"],CZ,"NEC2 (referência)",5),(b["Zser"],LA,"série, 3 componentes",2),(b["Zf"],AZ,"5 componentes",2)): a.semilogy(b["f"],abs(z),color=c,lw=w,label=l)
a.axvline(27.08,color=SEC,ls="--",lw=1); a.text(27.8,45,"27 MHz",color=INK); a.legend(frameon=False,loc="lower right"); a.yaxis.set_major_formatter(FuncFormatter(lambda v,_:f"{v:g}")); a.set(title="3. Impedância do dipolo de 2,7 m: modelo contra simulador",xlabel="Frequência (MHz)",ylabel="|Z| (Ω)",xlim=(5,72))
a=ax[3]; a.axis("off"); d=schemdraw.Drawing(canvas=a,show=False); d.config(fontsize=11,lw=1.4,font="Inter")
def K(K_,p,q,t,loc="top"): d.add(K_().at(p).to(q).label(t,loc=loc))
def T(p,t): d.add(e.Label().at(p).label(t,halign="left",fontsize=11.5))
def L(*p):
    for q,r in zip(p,p[1:]): d.add(e.Line().at(q).to(r))
d.add(e.Label().at((0,7.6)).label("4. Os dois modelos do dipolo de 2,7 m",halign="left",fontsize=13)); T((0,6.4),"Série: vale só perto de 27 MHz"); d.add(e.Dot(open=True).at((0,5))); K(e.Inductor2,(0,5),(3,5),"4,1 µH"); K(e.Capacitor,(3,5),(6,5),"8,5 pF"); K(e.Resistor,(6,5),(9,5),"75 Ω"); L((9,5),(10,5)); d.add(e.Ground().at((10,5)))
T((0,2.8),"5 componentes: acompanha de 5 a 70 MHz"); d.add(e.Dot(open=True).at((0,0))); K(e.Capacitor,(0,0),(3,0),"10,5 pF"); K(e.Inductor2,(3,0),(6,0),"1,0 µH"); L((6,0),(7,0)); L((7,1.6),(7,-1.6)); L((10,1.6),(10,-1.6)); K(e.Inductor2,(7,1.6),(10,1.6),"1,7 µH"); K(e.Resistor,(7,0),(10,0),"3,4 kΩ"); K(e.Capacitor,(7,-1.6),(10,-1.6),"5,4 pF"); L((10,0),(11,0)); d.add(e.Ground().at((11,0))); d.draw(show=False); a.set_aspect("equal"); a.axis("off"); a.autoscale()
fig.savefig("antenas_comparacao.png",dpi=105,facecolor="white")
