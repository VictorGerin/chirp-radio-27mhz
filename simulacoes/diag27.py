import schemdraw, schemdraw.elements as e, matplotlib; matplotlib.use("Agg")
schemdraw.use("matplotlib"); d=schemdraw.Drawing(show=False); d.config(fontsize=11,lw=1.4,bgcolor="white",font="DejaVu Sans"); AZ="#257de0"; SEC="#52514e"
def L(*p):
    for a,b in zip(p,p[1:]): d.add(e.Line().at(a).to(b))
def T(x,y,t,s=11,al="center",c="black"): d.add(e.Label().at((x,y)).label(t,fontsize=s,halign=al,color=c))
def K(k,a,b,t,loc="top"): d.add(k().at(a).to(b).label(t,loc=loc))
def G(p): d.add(e.Ground().at(p))
def box(x,y,w,h): L((x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y))
def D(p): d.add(e.Dot().at(p))
def sh(x,y,t,k=e.Capacitor): d.add(k().at((x,y)).to((x,y-2.4)).label(t,loc="bottom")); G((x,y-2.4)); D((x,y))
def bpf(x,y,n,l,v):
    K(e.Capacitor,(x,y),(x+2.2,y),f"C{n}  18 pF"); a,b=x+2.2,x+9.4
    for q,i in((a,0),(b,1)):
        L((q,y),(q+1.6,y)); d.add(e.Inductor2().at((q,y)).to((q,y-2.4)).label(f"L{l+i}\n0,47 µH",loc="bottom")); G((q,y-2.4)); D((q,y))
        x1=q+2.6; L((q+1.6,y),(x1,y)); d.add(e.Capacitor().at((x1,y)).to((x1,y-2.4)).label(f"C{n+2+i}\n33 pF",loc="bottom")); G((x1,y-2.4)); D((x1,y))
        x2=x1+2; L((x1,y),(x2,y)); d.add(e.CapacitorVar().at((x2,y)).to((x2,y-2.4)).label(f"CV{v+i}\n5 a 30 pF",loc="bottom")); G((x2,y-2.4)); D((x2,y))
    K(e.Capacitor,(a+4.6,y),(b,y),f"C{n+1}  3,3 pF"); K(e.Capacitor,(b+4.6,y),(b+7,y),f"C{n+4}  18 pF"); return b+7
T(0,4.2,"Par de rádio de 27,12 MHz com chirp (tipo LoRa) e STM32F1",16,"left")
T(0,2.7,"TRANSMISSOR",13,"left",AZ)
box(0,-1.2,3.2,2.4); T(1.6,.35,"STM32F1 nº 1",12); T(1.6,-.45,"TIM1 + DMA, 72 MHz",9); L((3.2,0),(4.2,0)); T(3.7,.25,"PA8",10); K(e.Resistor,(4.2,0),(6.6,0),"R1  10 Ω"); x=bpf(6.6,0,1,1,1)
T(15,1.6,"Filtro de 27,12 MHz",11,c=AZ)
L((x,0),(x+.8,0),(x+.8,-5.2),(2,-5.2),(2,-7.5),(3,-7.5)); y=-7.5
def rs(x,t): sh(x,y,t,e.Resistor)
rs(3,"R2\n82 Ω"); K(e.Resistor,(3,y),(6.4,y),"R3  100 Ω"); rs(6.4,"R4\n82 Ω"); T(4.7,y+1.3,"Atenuador",11,c=AZ); L((6.4,y),(9,y))
sh(9,y,"C6\n100 pF"); K(e.Inductor2,(9,y),(12.4,y),"L3  0,33 µH"); sh(12.4,y,"C7\n180 pF"); K(e.Inductor2,(12.4,y),(15.8,y),"L4  0,33 µH"); sh(15.8,y,"C8\n100 pF"); T(12.4,y+1.3,"Passa-baixa",11,c=AZ); L((15.8,y),(19,y)); d.add(e.Antenna().at((19,y))); T(20,y+.9,"antena (50 Ω)\n0,02 mW",11,"left")
y=-15; T(0,y+2.7,"RECEPTOR",13,"left",AZ); d.add(e.Antenna().at((1,y))); T(1.9,y+.9,"antena (50 Ω)",11,"left"); L((1,y),(6.6,y)); x=bpf(6.6,y,9,5,3); T(15,y+1.6,"Filtro igual ao do transmissor",11,c=AZ)
L((x,y),(x+.8,y),(x+.8,y-5.2),(0,y-5.2),(0,y-9),(3,y-9)); Y=y-9
d.add(e.Resistor().at((1.2,Y)).to((1.2,Y-2.4)).label("R5\n10 kΩ",loc="bottom")); D((1.2,Y)); T(1.2,Y-2.9,"1,65 V",10)
yI,yQ=Y,Y-7.4
box(3,yQ-2.6,3.4,yI+2.6-yQ+2.6); T(4.7,yI+3,"FST3253 (5 V)",12); T(3.2,Y-.1,"A",10,"left"); T(4.7,Y-3.5,"chave de\n4 posições",10,c=SEC)
box(3,yQ-7,3.4,2.6); T(4.7,yQ-5.4,"Si5351\n2 × 27,12 MHz,\n90° entre elas",10)
for q,m in((4,"S0"),(5.4,"S1")): L((q,yQ-4.4),(q,yQ-2.6)); T(q+.1,yQ-3.55,m,10,"left")
def canal(yy,r,c,n,g1,g2,ad,u):
    h=1.7
    for q,ci,rr,g in((yy+h,c,r,g1),(yy-h,c+1,r+1,g2)):
        L((6.4,q),(9,q)); T(6.5,q+.3,g,10,"left"); D((8,q)); d.add(e.Capacitor().at((8,q)).to((8,q-2))); G((8,q-2)); T(8.4,q-1.15,f"C{ci}  6,8 nF",10,"left"); K(e.Resistor,(9,q),(12,q),f"R{rr}  2,2 kΩ")
    box(12,yy-2.2,3.6,4.4); T(13.8,yy+.35,f"MCP6022 {u}1",11); T(13.8,yy-.6,"diferença × 45",10,c=SEC); L((15.6,yy),(16.8,yy)); box(16.8,yy-2.2,3.6,4.4); T(18.6,yy+.35,f"MCP6022 {u}2",11); T(18.6,yy-.6,"ganho × 10",10,c=SEC); L((20.4,yy),(21.8,yy)); T(21,yy+.3,n,11)
    T(21.95,yy-.1,ad,10,"left")
canal(yI,6,14,"I",'0°','180°',"PA0","A"); canal(yQ,8,16,"Q",'90°','270°',"PA1","B")
box(21.8,yQ-2.2,3.4,yI-yQ+4.4); T(23.6,(yI+yQ)/2+.5,"STM32F1 nº 2",12); T(23.6,(yI+yQ)/2-.7,"chirp inverso\ne FFT",10)
T(0,yQ-8.6,"Realimentação dos MCP6022: 100 kΩ em paralelo com 18 pF (corta em 90 kHz). Entradas em repouso em 1,65 V. O STM32 programa o Si5351 por I²C (PB6 e PB7).",11,"left")
T(0,yQ-9.4,"Falta no desenho: 100 nF junto da alimentação de cada chip.",11,"left")
d.save("chirp27_diagrama.png",dpi=95)
