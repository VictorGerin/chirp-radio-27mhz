import schemdraw, schemdraw.elements as e, matplotlib; matplotlib.use("Agg")
from PIL import Image
schemdraw.use("matplotlib"); d=schemdraw.Drawing(show=False); d.config(fontsize=11,lw=1.4,bgcolor="white",font="DejaVu Sans"); AZ="#257de0"; SEC="#52514e"
def L(*p):
    for a,b in zip(p,p[1:]): d.add(e.Line().at(a).to(b))
def T(x,y,t,s=11,al="center",c="black"): d.add(e.Label().at((x,y)).label(t,fontsize=s,halign=al,color=c))
def K(k,a,b,t,loc="top"): d.add(k().at(a).to(b).label(t,loc=loc))
def G(p): d.add(e.Ground().at(p))
def D(p): d.add(e.Dot().at(p))
def box(x,y,w,h): L((x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y))
def sh(x,y,t,k=e.Capacitor): d.add(k().at((x,y)).to((x,y-2.4)).label(t,loc="bottom")); G((x,y-2.4)); D((x,y))
T(0,3.4,"Receptor de 27 MHz com 8 posições: FST3253 + MCP6024 + STM32F1",16,"left")
d.add(e.Antenna().at((.6,0))); T(1.6,.9,"antena (50 Ω)",11,"left"); L((.6,0),(4,0)); K(e.Capacitor,(4,0),(6.2,0),"C1  18 pF")
for x,n,c in((6.2,1,1),(13.4,2,2)):
    L((x,0),(x+4.6,0)); sh(x,0,f"L{n}\n0,47 µH",e.Inductor2); sh(x+2.6,0,f"C{n+1}\n33 pF"); sh(x+4.6,0,f"CV{n}\n5 a 30 pF",e.CapacitorVar)
K(e.Capacitor,(10.8,0),(13.4,0),"C4  3,3 pF"); K(e.Capacitor,(18,0),(20.4,0),"C5  18 pF"); L((20.4,0),(21.4,0),(21.4,-5),(0,-5),(0,-9.5),(2.8,-9.5))
d.add(e.Resistor().at((1.2,-9.5)).to((1.2,-11.9)).label("R1\n10 kΩ",loc="bottom")); D((1.2,-9.5)); T(1.2,-12.5,"1,65 V",10)
# mux
top=-6.6; H=1.95; box(2.8,top-8*H-.2,3.6,8*H+.4); T(4.7,top+.65,"FST3253 (5 V)",12); T(3,-9.5,"1A e\n2A",10,"left")
nm=["1B1","1B2","1B4","1B3","2B3","2B4","2B2","2B1"]; I=["+3,3k","−4,7k","","+4,7k","−3,3k","+4,7k","","−4,7k"]; Q=["","+4,7k","−3,3k","+4,7k","","−4,7k","+3,3k","−4,7k"]
XI={"+":13.2,"−":14.6}; XQ={"+":16,"−":17.4}; ys=[]
import itertools
for k in range(8):
    y=top-.75-k*H; T(6.25,y-.12,nm[k],10,"right"); L((6.4,y),(9.8,y)); T(6.55,y+.28,str(k+1),10,"left",AZ); D((8,y)); d.add(e.Capacitor().at((8,y)).to((8,y-1.05))); G((8,y-1.05)); T(8.45,y-.62,f"C{k+6}",9,"left"); ys.append(y)
    T(10.2,y-.12,f"I: {I[k] or '—'}",11,"left"); T(13,y-.12,f"Q: {Q[k] or '—'}",11,"left")
T(12.6,top+.5,"Resistor e sinal em cada somador",11,c=AZ); box(9.8,top-8*H-.2,5.6,8*H+.4); T(8.1,top+.1,"1,5 nF cada",10,"center",SEC)
def canal(y,n,ad):
    L((15.4,y+1),(17,y+1)); L((15.4,y-1),(17,y-1)); T(16.1,y+1.25,f"{n} (−)",10); T(16.1,y-.75,f"{n} (+)",10)
    box(17,y-1.8,3.6,3.6); T(18.9,y+.5,f"MCP6024",11); T(18.9,y-.25,"soma e subtrai",10,c=SEC); T(18.9,y-1,"47 kΩ // 18 pF",10,c=SEC); L((20.6,y),(21.6,y)); box(21.6,y-1.8,3.6,3.6); T(23.5,y+.5,"MCP6024",11); T(23.5,y-.25,"× 21",10,c=SEC); T(23.5,y-1,"100 kΩ // 8,2 pF",10,c=SEC); L((25.2,y),(26.8,y)); T(26,y+.3,n,11); T(26.95,y-.1,ad,10,"left")
canal(top-3.4,"I","PA0"); canal(top-12.2,"Q","PA1"); box(26.8,-25.4,4,20.4); T(28.9,-14,"STM32F1",13); T(28.9,-15,"72 MHz",10,c=SEC); T(28.9,-16.4,"ADC1 e ADC2:\n500 mil/s",10,c=SEC)
for i,(x,l,p) in enumerate(((3.2,"S0","PA10"),(4.1,"S1","PA8"),(5.0,"OE1","PA9"),(5.9,"OE2","PB14"))):
    y=-24.8+i*.62-0; b=top-8*H-.2; L((x,b),(x,y-0),(26.8,y)); T(26.95,y-.1,p,10,"left"); T(12+i*0,y+.12,l,10)
T(0,-26.6,"TIM1 gera os quatro sinais: PA10 a 18 MHz; PA8, PA9 e PB14 a 9 MHz (PB14 é o PA9 invertido). Os números em azul são a ordem no tempo.",11,"left")
T(0,-27.5,"Resistores: + vai à entrada positiva do somador, − vai à negativa, — não liga. No somador, a entrada + também tem 47 kΩ // 18 pF para 1,65 V.",11,"left")
T(0,-28.4,"Falta no desenho: 100 nF em cada chip e o divisor que gera 1,65 V.",11,"left")
d.save("rx8_diagrama.png",dpi=90); im=Image.open("rx8_diagrama.png").convert("RGBA"); o=Image.new("RGB",(im.width+80,im.height+80),"white"); o.paste(im,(40,40),im); o.save("rx8_diagrama.png")
