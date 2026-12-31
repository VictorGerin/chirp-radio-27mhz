import schemdraw, schemdraw.elements as e, matplotlib; matplotlib.use("Agg")
from PIL import Image
schemdraw.use("matplotlib"); d=schemdraw.Drawing(show=False); d.config(fontsize=11,lw=1.4,bgcolor="white",font="DejaVu Sans"); AZ="#257de0"; SEC="#52514e"
def L(*p):
    for a,b in zip(p,p[1:]): d.add(e.Line().at(a).to(b))
def T(x,y,t,s=11,al="center",c="black"): d.add(e.Label().at((x,y)).label(t,fontsize=s,halign=al,color=c))
def K(k,a,b,t,loc="top"): d.add(k().at(a).to(b).label(t,loc=loc))
def D(p): d.add(e.Dot().at(p))
def G(p): d.add(e.Ground().at(p))
def amp(x,y,n):  # entradas em (x,y+.8) menos e (x,y-.8) mais; saida (x+3,y)
    L((x,y-1.6),(x,y+1.6),(x+3,y),(x,y-1.6)); T(x+.35,y+.7,"−",13); T(x+.35,y-.9,"+",13); T(x+1.35,y-.12,n,11)
def fb(x0,x1,y,yt,r,c):
    L((x0,y),(x0,yt+1.5)); L((x1,yt+1.5),(x1,y-.8)); K(e.Resistor,(x0,yt),(x1,yt),r); K(e.Capacitor,(x0,yt+1.5),(x1,yt+1.5),c); D((x0,yt)); D((x1,yt))
T(0,7.6,"Um canal do receptor (I). O canal Q é idêntico, ligado em 90° e 270°",15,"left")
for x,t in((2.2,"1. Guarda e\nfaz a média"),(9.8,"2. Subtrai e amplifica × 45"),(18.2,"3. Amplifica × 30"),(23.6,"4. ADC")): T(x,6.2,t,12,c=AZ)
yn,yp=.8,-.8
# 180 em cima (entrada -), 0 embaixo (entrada +)
L((0,yn),(3.6,yn)); T(0,yn+.3,"180°",11,"left"); D((1.2,yn)); L((0,-3.2),(3.6,-3.2)); T(0,-2.9,"0°",11,"left"); D((1.2,-3.2))
for y,c in((yn,"C15"),(-3.2,"C14")): d.add(e.Capacitor().at((1.2,y)).to((1.2,y-2.2)).label(f"{c}\n3,3 nF",loc="bottom")); G((1.2,y-2.2))
K(e.Resistor,(3.6,yn),(6.6,yn),"R7  2,2 kΩ"); K(e.Resistor,(3.6,-3.2),(6.6,-3.2),"R6  2,2 kΩ"); L((6.6,yn),(8.6,yn)); L((6.6,-3.2),(7.6,-3.2),(7.6,yp),(8.6,yp)); D((7.6,yn)); D((7.6,-3.2))
fb(7.6,12.4,yn,3,"100 kΩ","8,2 pF"); amp(8.6,0,"A1"); L((11.6,0),(13.8,0)); D((12.4,0))
d.add(e.Resistor().at((7.6,-3.2)).to((7.6,-5.6)).label("100 kΩ",loc="top")); L((7.6,-3.2),(9.2,-3.2)); d.add(e.Capacitor().at((9.2,-3.2)).to((9.2,-5.6)).label("8,2 pF",loc="bottom")); L((7.6,-5.6),(9.2,-5.6)); T(8.4,-6.3,"1,65 V",11)
K(e.Resistor,(13.8,0),(16.4,0),"3,3 kΩ"); L((16.4,0),(17.4,0)); D((16.4,0)); fb(16.4,21.2,0,3,"100 kΩ","8,2 pF"); amp(17.4,-.8,"A2"); L((20.4,-.8),(22.6,-.8)); D((21.2,-.8)); L((17.4,-1.6),(16.6,-1.6),(16.6,-3)); T(16.6,-3.7,"1,65 V",11)
L((22.6,-1.8),(25,-1.8),(25,.2),(22.6,.2),(22.6,-1.8)); T(24,-.7,"PA0\nSTM32",11)
T(0,-7.6,"A1 e A2 são as duas metades de um único chip MCP6022, alimentado em 3,3 V.",11,"left",SEC)
d.save("canal_receptor.png",dpi=95)
im=Image.open("canal_receptor.png").convert("RGBA"); o=Image.new("RGB",(im.width+80,im.height+80),"white"); o.paste(im,(40,40),im); o.save("canal_receptor.png")
