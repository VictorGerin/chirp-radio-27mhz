import schemdraw, schemdraw.elements as e, matplotlib; matplotlib.use("Agg")
from PIL import Image
schemdraw.use("matplotlib"); AZ="#257de0"; SEC="#52514e"
def novo():
    global d; d=schemdraw.Drawing(show=False); d.config(fontsize=11,lw=1.4,bgcolor="white",font="DejaVu Sans")
def fim(n):
    d.save(n,dpi=90); im=Image.open(n).convert("RGBA"); o=Image.new("RGB",(im.width+80,im.height+80),"white"); o.paste(im,(40,40),im); o.save(n); print(n,o.size)
def L(*p):
    for a,b in zip(p,p[1:]): d.add(e.Line().at(a).to(b))
def T(x,y,t,s=11,al="center",c="black"): d.add(e.Label().at((x,y)).label(t,fontsize=s,halign=al,color=c))
def K(k,a,b,t,loc="top"): d.add(k().at(a).to(b).label(t,loc=loc))
def G(p): d.add(e.Ground().at(p))
def D(p): d.add(e.Dot().at(p))
def box(x,y,w,h): L((x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y))
def sh(x,y,t,k=e.Capacitor): d.add(k().at((x,y)).to((x,y-2.4)).label(t,loc="bottom")); G((x,y-2.4)); D((x,y))
C,R,I,CV=e.Capacitor,e.Resistor,e.Inductor2,e.CapacitorVar
# ---------------- transmissor
novo(); T(0,3.6,"Transmissor de 27,084 MHz",16,"left"); box(0,-1.2,3.2,2.4); T(1.7,.3,"STM32F1 nº 1",12); T(1.7,-.5,"TIM1 + DMA",10,c=SEC); L((3.2,0),(4,0)); T(3.6,.25,"PA8",10)
K(R,(4,0),(6.4,0),"R1  10 Ω"); K(C,(6.4,0),(8.8,0),"C1  18 pF")
for x,n in((8.8,1),(16.2,2)): L((x,0),(x+5,0)); sh(x,0,f"L{n}\n0,47 µH",I); sh(x+2.7,0,f"C{n+1}\n33 pF"); sh(x+5,0,f"CV{n}\n5 a 30 pF",CV)
K(C,(13.8,0),(16.2,0),"C4  3,3 pF"); K(C,(21.2,0),(23.6,0),"C5  18 pF"); T(14.5,1.7,"Passa-faixa",12,c=AZ)
L((23.6,0),(24.4,0),(24.4,-4.8),(1,-4.8),(1,-7),(2,-7)); y=-7
sh(2,y,"R2\n82 Ω",R); K(R,(2,y),(5.6,y),"R3  120 Ω"); sh(5.6,y,"R4\n82 Ω",R); T(3.8,y+1.4,"Atenuador",12,c=AZ); L((5.6,y),(8.6,y))
sh(8.6,y,"C6\n100 pF"); K(I,(8.6,y),(12,y),"L3  0,33 µH"); sh(12,y,"C7\n180 pF"); K(I,(12,y),(15.4,y),"L4  0,33 µH"); sh(15.4,y,"C8\n100 pF"); T(12,y+1.4,"Passa-baixa",12,c=AZ)
L((15.4,y),(18.4,y)); sh(18.4,y,"R5\n100 kΩ",R); L((18.4,y),(20.6,y)); d.add(e.Antenna().at((20.6,y))); T(21.5,y+1,"Dipolo: 2 braços de 2,70 m\num aqui, o outro no terra",11,"left"); T(0,-11,"R5 descarrega a eletricidade estática do fio.",11,"left",SEC); fim("classico_transmissor.png")
# ---------------- receptor
novo(); T(0,3.6,"Receptor clássico de 27,084 MHz",16,"left"); d.add(e.Antenna().at((.6,0))); T(1.5,1,"dipolo",11,"left"); L((.6,0),(2.6,0)); sh(1.6,0,"R1\n100 kΩ",R); K(C,(2.6,0),(5.6,0),"C1  18 pF")
for x,n,cp in((5.6,1,"33 pF"),(13,2,"47 pF")): L((x,0),(x+5,0)); sh(x,0,f"L{n}\n0,47 µH",I); sh(x+2.7,0,f"C{n+1}\n{cp}"); sh(x+5,0,f"CV{n}\n5 a 30 pF",CV)
K(C,(10.6,0),(13,0),"C4  3,3 pF"); T(11.5,1.7,"1. Filtro LC: tira a imagem e o que está longe",12,c=AZ); K(C,(18,0),(21,0),"C5  10 nF")
# SA612
box(21,-3.4,4.6,5); T(23.3,.55,"SA612",13); T(23.3,-.3,"mixer +",10,c=SEC); T(23.3,-.85,"oscilador",10,c=SEC); T(23.3,2.0,"2. Mixer",12,c=AZ); T(21.15,-.1,"1",10,"left"); T(25.45,-.1,"4",10,"right"); T(21.75,-3.2,"2",10); T(22.75,-3.2,"3",10); T(23.75,-3.2,"6",10); T(24.75,-3.2,"7",10)
d.add(C().at((21.7,-3.4)).to((21.7,-5.6)).label("10 nF",loc="top")); G((21.7,-5.6)); L((22.7,-3.4),(22.7,-4)); G((22.7,-4)); 
L((23.7,-3.4),(23.7,-6.4)); D((23.7,-5)); L((24.7,-3.4),(24.7,-5),(26.6,-5)); K(C,(23.7,-6.4),(26.6,-6.4),"",); T(25.1,-7.25,"C6  47 pF",11); L((26.6,-6.4),(26.6,-5)); D((26.6,-5)); L((26.6,-5),(28.2,-5)); d.add(C().at((28.2,-5)).to((28.2,-7.4)).label("C7\n47 pF",loc="bottom")); G((28.2,-7.4)); L((23.7,-6.4),(23.7,-8.4)); D((23.7,-6.4))
d.add(e.Crystal().at((23.7,-8.4)).to((23.7,-10.6)).label("16,384 MHz",loc="top")); K(I,(23.7,-10.6),(23.7,-13),"3,3 µH","top"); D((23.7,-13)); d.add(e.Varactor().at((23.7,-15.4)).to((23.7,-13)).label("BB910",loc="bottom")); G((23.7,-15.4)); K(R,(23.7,-13),(27,-13),"100 kΩ"); d.add(C().at((27,-13)).to((27,-15.4)).label("100 nF",loc="bottom")); D((27,-13)); G((27,-15.4)); K(R,(27,-13),(30.2,-13),"10 kΩ"); T(30.4,-13.1,"PWM do STM32 (PA6)",11,"left"); T(23.1,-16.6,"Ajuste fino por varicap (opcional)",12,"left",AZ)
# ceramico
L((25.6,0),(29,0)); d.add(R().at((27,0)).to((27,2.6)).label("430 Ω",loc="bottom")); D((27,0)); T(27,2.85,"+5 V",11); K(C,(29,0),(31,0),"10 nF"); box(31,-1.2,3.6,2.4); T(32.8,.2,"SFE10.7",12); T(32.8,-.55,"180 kHz",10,c=SEC); T(32.8,1.6,"3. Filtro cerâmico",12,c=AZ); L((32.8,-1.2),(32.8,-1.6)); G((32.8,-1.6)); L((34.6,0),(36,0)); sh(36,0,"330 Ω",R)
L((36,0),(37.4,0),(37.4,-17.4),(-.4,-17.4),(-.4,-21),(0,-21)); Y=-21
K(C,(0,Y),(2.6,Y),"10 nF"); D((3.4,Y)); L((2.6,Y),(4.8,Y)); d.add(R().at((3.4,Y)).to((3.4,Y-2.6)).label("10 kΩ",loc="bottom")); T(3.4,Y-3.1,"2,5 V",11)
yI,yQ=Y,Y-7.6; box(4.8,yQ-2.6,3.4,yI+2.6-yQ+2.6); T(6.6,yI+3,"FST3253 (5 V)",12); T(5,Y-.1,"1A",10,"left"); T(6.5,Y-3.6,"4. Chave\n(I e Q)",12,c=AZ)
for q,m,p in((5.7,"S0","PA8"),(7.3,"S1","PA9")): L((q,yQ-2.6),(q,yQ-4)); T(q+.12,yQ-3.3,m,10,"left"); T(q,yQ-4.5,p,11)
T(6.5,yQ-5.3,"STM32: 3,6 MHz, 90° entre eles",10,c=SEC)
def canal(yy,n,g1,p1,g2,p2,ad,u):
    h=1.7
    for q,g,p in((yy+h,g1,p1),(yy-h,g2,p2)): L((8.2,q),(10.8,q)); T(8.3,q+.3,f"{p}  {g}",10,"left"); D((10.2,q)); d.add(C().at((10.2,q)).to((10.2,q-1.9))); G((10.2,q-1.9)); T(10.55,q-1.1,"1 nF",10,"left"); K(C,(10.8,q),(13.4,q),"10 nF"); K(R,(13.4,q),(16.6,q),"2,2 kΩ")
    box(16.6,yy-2.2,4,4.4); T(18.6,yy+.6,f"NE5532 {u}1",11); T(18.6,yy-.2,"diferença × 21",10,c=SEC); T(18.6,yy-1,"47 kΩ // 10 pF",10,c=SEC); K(C,(20.6,yy),(23,yy),"10 nF"); box(23,yy-2.2,4,4.4); T(25,yy+.6,f"NE5532 {u}2",11); T(25,yy-.2,"× 21",10,c=SEC); T(25,yy-1,"2,2 k, 47 kΩ // 10 pF",10,c=SEC)
    K(C,(27,yy),(29.4,yy),"10 nF"); K(R,(29.4,yy),(32,yy),"1 kΩ"); D((32.6,yy)); L((32,yy),(34.4,yy)); T(30.7,yy-1,"1,65 V por 10 kΩ e\n2 diodos de proteção",10,c=SEC); T(33.6,yy+.3,n,11); T(34.55,yy-.1,ad,10,"left")
canal(yI,"I","0°","1B1","180°","1B4","PA0","A"); canal(yQ,"Q","90°","1B2","270°","1B3","PA1","B"); T(21.8,yI+2.9,"5. Amplificadores (fonte de 9 V, repouso em 4,5 V)",12,c=AZ); box(34.4,yQ-2.2,3.8,yI-yQ+4.4); T(36.5,(yI+yQ)/2+.6,"STM32F1 nº 2",12); T(36.5,(yI+yQ)/2-.7,"chirp inverso\ne FFT",10,c=SEC)
T(0,yQ-6.6,"FST3253: 1OE no terra e a segunda metade sem uso. SA612: pino 8 em +5 V. Falta no desenho: 100 nF em cada chip e os divisores de 4,5, 2,5 e 1,65 V.",11,"left",SEC); fim("classico_receptor.png")
