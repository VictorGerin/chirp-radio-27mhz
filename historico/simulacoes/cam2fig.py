"""Graficos e diagrama do caminho 2 (cam2.py na mesma pasta)."""
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from concurrent.futures import ThreadPoolExecutor
from cam2 import *
A={"tr":1.5e-9,"tf":2.5e-9,"k":.013,"c01":.95e-12}
cs=[("base",A),("Q80",{**A,"Q":80}),("2%",{**A,"det":(.02,-.02,.02,-.02)}),("5%",{**A,"det":(.05,-.05,.05,-.05)}),("jit100",{**A,"jit":1e-10}),("jit30",{**A,"jit":3e-11}),("G22",{**A,"G":22}),("tr2",{**A,"tr":2e-9,"tf":2e-9})]
with ThreadPoolExecutor(4) as ex: R=list(ex.map(tran,cs))
for n,S,P,h,_ in R: print(n,"%.3g mW"%P,np.round(np.degrees(np.angle(S[1:]/S[:-1])),1),h)
print("ct pF",(1/(W*W*15e-9)/1-.95e-12/(1+(W*.95e-12*50)**2))*1e12)
m=R[0][4]; TR=T0+PER*CK
AZ,LA,INK,SEC="#257de0","#f47230","#0b0b0b","#52514e"
plt.rcParams.update({"font.size":10.5,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#c3c2b7","xtick.color":SEC,"ytick.color":SEC,"axes.labelcolor":SEC,"axes.titlelocation":"left","axes.grid":True,"grid.color":"#e1e0d9","grid.linewidth":.7,"axes.axisbelow":True})
E=[("1. Saída do 74ACT04 (14 MHz)",1,1,"V"),("2. Depois do 1º filtro LC",2,1e3,"mV"),("3. Depois do 1º módulo e do 2º filtro LC",3,1e3,"mV"),("4. Saída em 50 Ω, depois do 2º módulo",4,1e3,"mV")]
fig,ax=plt.subplots(4,3,figsize=(17,14),gridspec_kw={"width_ratios":[1.1,.8,1.3]},layout="constrained")
for (a,b,c),(t0,col,k,u) in zip(ax,E):
    t=np.arange(TR-.35e-6,TR+.75e-6,2.5e-11); x=np.interp(t,m[:,0],m[:,col])*k; x0=x-(2.5 if False else 0)
    a.plot((t-TR)*1e6,x,color=AZ,lw=.6); a.axvline(0,color=SEC,ls="--",lw=1); hi,lo=x.max(),x.min(); a.set_ylim(lo-.08*(hi-lo),hi+.25*(hi-lo)); a.text(.02,hi+.12*(hi-lo),"troca de fase",color=SEC); a.set(title=t0,ylabel=f"Tensão ({u})",xlim=(-.35,.75))
    z=80e-9 if col==1 else 10e-9; ti=TR-.3e-6; t=np.linspace(ti,ti+z,2000); b.plot((t-ti)*1e9,np.interp(t,m[:,0],m[:,col])*k,color=AZ,lw=1.8); b.set(title=f"Zoom de {z*1e9:.0f} ns",xlim=(0,z*1e9))
    t=np.arange(3e-6,5e-6,1e-10); f=np.fft.rfftfreq(len(t),1e-10)/1e6; Y=abs(np.fft.rfft(np.interp(t,m[:,0],m[:,col])))*2/len(t); D=20*np.log10(Y+1e-9); s=(f>1)&(f<=900)&(D>-150)
    c.vlines(f[s],-150,D[s],color=AZ,lw=1.3); v=D[abs(f-434).argmin()]; c.plot(434,v,"o",color=LA,ms=7); c.annotate(f"434 MHz: {v:.0f} dBV",(434,v),(455,min(v+10,12)),color=INK); c.set(title="FFT",ylabel="dBV de pico",xlim=(0,900),ylim=(-150,25))
for q,l in zip(ax[-1],("Tempo (µs)","Tempo (ns)","Frequência (MHz)")): q.set_xlabel(l)
fig.savefig("caminho2_sinais.png",dpi=105,facecolor="white")

import schemdraw, schemdraw.elements as e
schemdraw.use("matplotlib"); d=schemdraw.Drawing(show=False); d.config(fontsize=11,lw=1.4,bgcolor="white",font="DejaVu Sans")
def L(*p):
    for a,b in zip(p,p[1:]): d.add(e.Line().at(a).to(b))
def T(x,y,t,s=11,al="center",c="black"): d.add(e.Label().at((x,y)).label(t,fontsize=s,halign=al,color=c))
def K(k,a,b,t,loc="top"): d.add(k().at(a).to(b).label(t,loc=loc))
def G(p): d.add(e.Ground().at(p))
def box(x,y,w,h): L((x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y))
def D(p): d.add(e.Dot().at(p))
def filt(x,y,n):
    i=2*(n-1)
    K(e.Capacitor,(x,y),(x+2.4,y),f"C{i+1}  1 pF"); a,b=x+2.4,x+7.6
    L((a,y),(a+1.7,y)); L((b,y),(b-1.7,y))
    for q,s,j in ((a,1,1),(b,-1,2)):
        d.add(e.CapacitorVar().at((q,y)).to((q,y-2.4)).label(f"CV{2*(n-1)+j}\n3 a 10 pF",loc="top" if s==1 else "bottom")); G((q,y-2.4)); D((q,y))
        d.add(e.Inductor2().at((q+1.7*s,y)).to((q+1.7*s,y-2.4))); G((q+1.7*s,y-2.4))
    T(x+5,y+.75,f"L{2*n-1}, L{2*n}: 15 nH cada",11); T(x+5,y-3.9,"lado a lado, ~9 mm entre centros",10,c=AZ); L
    K(e.Capacitor,(b,y),(b+2.4,y),f"C{i+2}  1 pF"); return b+2.4
def modu(x,y,n):
    d.add(e.Line().at((x,y)).to((x+.6,y))); L((x+.6,y-1.3),(x+.6,y+1.3),(x+3,y),(x+.6,y-1.3)); L((x+3,y),(x+3.6,y)); T(x+1.8,y+1.6,f"Módulo {n}: SPF5189Z",11); T(x+1.8,y-1.95,"5 V, 90 mA",10,c=SEC); return x+3.6
T(0,3.6,"Transmissor QPSK de 434 MHz: STM32F1 + filtros LC + módulos amplificadores",15,"left")
box(0,-1.2,3.4,2.4); T(1.7,.35,"STM32F1",13); T(1.7,-.45,"timer a 56 MHz",10); L((3.4,0),(4.6,0)); T(4,.25,"PA8",10)
L((4.6,-1),(4.6,1),(6.4,0),(4.6,-1)); d.add(e.Dot(open=True).at((6.52,0))); T(5.4,1.5,"74ACT04 (5 V)",11); L((6.65,0),(7.2,0))
K(e.Resistor,(7.2,0),(9.6,0),"R1  33 Ω"); x=filt(9.6,0,1); x=modu(x,0,1); fim=x
L((x,0),(x+.8,0),(x+.8,-6),(0,-6),(0,-9),(.8,-9)); y=-9
x=filt(.8,y,2); x=modu(x,y,2); L((x,y),(x+.8,y)); x+=.8
def sh(x,t,k=e.Capacitor): d.add(k().at((x,y)).to((x,y-2.4)).label(t,loc="bottom")); G((x,y-2.4)); D((x,y))
sh(x,"C5\n5,6 pF"); K(e.Inductor2,(x,y),(x+2.8,y),"L5  15 nH"); sh(x+2.8,"C6\n10 pF"); K(e.Inductor2,(x+2.8,y),(x+5.6,y),"L6  15 nH"); sh(x+5.6,"C7\n5,6 pF"); L((x+5.6,y),(x+8,y)); d.add(e.Resistor().at((x+8,y)).to((x+8,y-2.4)).label("Carga\n50 Ω",loc="bottom")); G((x+8,y-2.4)); T(x+2.8,y+1.6,"Passa-baixa",11,c=AZ); T(x+8,y+.5,"saída",11)
T(0,-14,"Bobinas de 15 nH: 2 voltas de fio de 0,8 mm, 5 mm de diâmetro interno e 4 mm de comprimento (ponto de partida; o ajuste fino é nos trimmers).",11,"left")
d.save("caminho2_diagrama.png",dpi=110)
