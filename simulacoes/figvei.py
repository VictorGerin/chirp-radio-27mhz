import json,matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, schemdraw, schemdraw.elements as e
INK,SEC="#0b0b0b","#52514e"; plt.rcParams.update({"font.size":11.5,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#c3c2b7","xtick.color":SEC,"ytick.color":SEC,"axes.labelcolor":SEC,"axes.titlelocation":"left","axes.grid":True,"grid.color":"#e1e0d9","grid.linewidth":.7,"axes.axisbelow":True})
r=json.load(open("vei.json")); D=[3,5,10,20,30]; fig,ax=plt.subplots(1,2,figsize=(17,7),gridspec_kw={"width_ratios":[1,1.15]},layout="constrained",facecolor="white"); a=ax[0]
for k,c,s,l in(("carrinho 30 cm","#257de0","-","carrinho, 30 cm"),("carrinho 20 cm","#6fa9ea","-","carrinho, 20 cm"),("carrinho 10 cm","#b9b8b0","-","carrinho, 10 cm"),("drone 30 cm","#f47230","--","drone, 30 cm"),("drone 15 cm","#f8b18c","--","drone, 15 cm")): a.plot(D,r[k]["m"],s,marker="o",color=c,lw=2.2,ms=6,label=l)
a.axhline(0,color=INK,lw=1.2); a.text(30,-1.8,"abaixo de zero: começa a falhar",ha="right",color=INK); a.legend(frameon=False); a.set(title="1. Folga do sinal em ambiente fechado (já com 10 dB de reserva)",xlabel="Distância até a base (m)",ylabel="Folga (dB)",ylim=(-8,36),xlim=(0,31))
a=ax[1]; d=schemdraw.Drawing(canvas=a,show=False); d.config(fontsize=11.5,lw=1.4,font="Inter")
def L(*p):
    for q,s in zip(p,p[1:]): d.add(e.Line().at(q).to(s))
def T(x,y,t,h="left",s=11.5,c=INK): d.add(e.Label().at((x,y)).label(t,halign=h,fontsize=s,color=c))
def sh(x,t,k): d.add(k().at((x,0)).to((x,-2.4)).label(t,loc="bottom")); d.add(e.Ground().at((x,-2.4))); d.add(e.Dot().at((x,0)))
T(0,5.6,"2. A vareta entra no lugar do C1, direto na primeira bobina","left",13.5)
L((0,0),(0,3.6)); T(.35,2.6,"vareta de 10 a 30 cm"); L((0,0),(4.6,0)); sh(0,"100 kΩ",e.Resistor); sh(2.3,"0,47 µH",e.Inductor2); sh(4.6,"47 pF",e.Capacitor); L((4.6,0),(6.6,0)); sh(6.6,"5 a 30 pF",e.CapacitorVar)
d.add(e.Capacitor().at((6.6,0)).to((9.4,0)).label("3,3 pF",loc="top")); L((9.4,0),(14,0)); sh(9.4,"0,47 µH",e.Inductor2); sh(11.7,"47 pF",e.Capacitor); sh(14,"5 a 30 pF",e.CapacitorVar); d.add(e.Capacitor().at((14,0)).to((16.8,0)).label("10 nF",loc="top")); T(17,-.1,"SA612\n(pino 1)"); T(0,-4.6,"O terra do circuito precisa estar ligado à parte metálica do chassi, ou a um fio esticado no corpo do drone.","left",11,SEC)
d.draw(show=False); a.set_aspect("equal"); a.axis("off"); a.autoscale(); fig.savefig("antena_veiculo.png",dpi=100,facecolor="white")
