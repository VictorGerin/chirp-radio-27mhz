exec(open('diagclas.py').read().split("# ---------------- transmissor")[0])
def np_(x,y): return d.add(e.BjtNpn(circle=True).theta(0).anchor("base").at((x,y)))
novo(); T(0,6.2,"Módulo half duplex de 27,084 MHz (monte dois iguais)",20,"left"); T(0,4.4,"1. Falar: transmissor",17,"left",AZ); box(0,-1.2,3.4,2.4); T(1.7,.3,"STM32F1",12); T(1.7,-.5,"um só para tudo",10,c=SEC); T(3.55,.25,"PA6",11,"left",AZ); L((3.4,0),(4.6,0)); K(R,(4.6,0),(8,0),"180 Ω"); L((8,0),(12.6,0)); sh(8.6,0,"L1  0,22 µH\n5 voltas",I); sh(12,0,"150 pF"); K(I,(12.6,0),(17,0),"L2  13 µH, ajustável\n21 a 28 voltas"); L((17,0),(18.6,0),(18.6,.5))
d.add(e.Line().at((18.6,.5)).to((18.6,2.8)).linewidth(3.5)); d.add(e.Line().at((18.6,-1)).to((18.6,-3.3)).linewidth(3.5)); L((18.6,-1),(17.2,-1),(17.2,-1.4)); G((17.2,-1.4)); T(19,1.9,"Antena de falar\nfio de 0,5 m",11,"left"); T(19,-2.3,"fio de 0,5 m",11,"left")
Y=-9.4; T(0,Y+5,"2. Ouvir: receptor",17,"left",AZ); d.add(e.Line().at((.4,Y)).to((.4,Y+3)).linewidth(3.5)); T(.8,Y+2.3,"Antena de ouvir\nvareta de 20 a 30 cm",11,"left")
L((.4,Y),(13,Y)); D((2,Y)); d.add(I().at((2,Y)).to((2,Y-3)).label("L3  0,47 µH\n8 a 9 voltas",loc="bottom")); B=Y-3; D((2,B)); d.add(C().at((2,B)).to((2,B-2.2)).label("10 nF",loc="bottom")); G((2,B-2.2)); sh(5.4,Y,"33 pF"); sh(7.6,Y,"trimmer\n30 pF",CV)
def est(q,xb,ypos,vcc,cc,fb=None):
    n=np_(xb,Y); X=n.absanchors["collector"][0]; L((X,n.absanchors["emitter"][1]),(X,Y-1.4)); G((X,Y-1.4)); T(X+.45,Y-.15,q,12,"left"); L((X,n.absanchors["collector"][1]),(X,Y+1.7)); D((X,Y+1.7)); d.add(R().at((X,Y+1.7)).to((X,Y+4.1)).label("2,2 kΩ",loc="bottom")); T(X,Y+4.35,vcc,11); L((X,Y+1.7),(X+2.4,Y+1.7)); D((X+2.4,Y+1.7)); d.add(C().at((X+2.4,Y+1.7)).to((X+2.4,Y-.7)).label("330 pF",loc="bottom")); G((X+2.4,Y-.7)); return X
x1=est("Q1",13,0,"+5 V (F)",0); D((9.2,Y)) if 0 else None

L((2,B),(3.6,B),(3.6,B-3.4),(8,B-3.4)); K(R,(8,B-3.4),(11.4,B-3.4),"220 kΩ"); xx=x1+4.6; L((11.4,B-3.4),(xx,B-3.4),(xx,Y+1.7)); D((xx,Y+1.7)); L((x1+2.4,Y+1.7),(xx,Y+1.7))
def liga(xa,xb):
    L((xa,Y+1.7),(xa+.6,Y+1.7),(xa+.6,Y)); K(C,(xa+.6,Y),(xa+3.2,Y),"10 nF"); L((xa+3.2,Y),(xb,Y))
def fbk(xb,X): 
    D((xb-1,Y)); L((xb-1,Y),(xb-1,Y+1.7)); K(R,(xb-1,Y+1.7),(X,Y+1.7),"220 kΩ")
b2=xx+6.2; liga(xx,b2); x2=est("Q2",b2,0,"+3,3 V",0); fbk(b2,x2); x2e=x2+4.6; L((x2+2.4,Y+1.7),(x2e+1.4,Y+1.7)); T(x2e+1.6,Y+1.6,"PA0 (ADC)",11,"left",AZ)
# PA8
D((10.9,Y)); d.add(C().at((10.9,Y)).to((10.9,Y-3.8)).label("2,7 pF",loc="bottom")); L((10.9,Y-3.8),(10.9,Y-4.6)); T(10.9,Y-5,"PA8: 9 MHz",11,c=AZ)
# LED
Z=Y-12.4; T(0,Z+5,"3. LED de sinal, opcional (continua do pino PA0)",17,"left",AZ); Y0=Y; Y=Z
T(0,Y+.3,"PA0",11,"left",AZ); L((0,Y),(1,Y)); K(C,(1,Y),(3.6,Y),"10 nF"); L((3.6,Y),(6.6,Y)); x3=est("Q3",6.6,0,"+5 V",0); fbk(6.6,x3)
xa=x3+4.4; L((x3+2.4,Y+1.7),(xa,Y+1.7)); L((xa,Y+1.7),(xa,Y)); K(C,(xa,Y),(xa+2.8,Y),"10 nF"); L((xa+2.8,Y),(xa+7,Y)); D((xa+3.8,Y)); d.add(e.Diode().at((xa+3.8,Y-2.4)).to((xa+3.8,Y)).label("1N4148",loc="top")); G((xa+3.8,Y-2.4))
n=np_(xa+7,Y); X=n.absanchors["collector"][0]; T(X+.75,Y-.15,"Q4",12,"left"); d.add(R().at((X,n.absanchors["emitter"][1])).to((X,Y-3)).label("120 Ω",loc="bottom")); G((X,Y-3)); L((X,n.absanchors["collector"][1]),(X,Y+1.4)); d.add(e.LED().at((X,Y+3.8)).to((X,Y+1.4)).label("LED",loc="top")); T(X,Y+4.05,"+5 V",11)
# alimentacao
xf=X+4; T(xf,Y+2.3,"5 V da fonte",11,"left"); L((xf,Y+1.7),(xf+1,Y+1.7)); K(R,(xf+1,Y+1.7),(xf+4,Y+1.7),"","top"); T(xf+2.5,Y+1,"100 Ω",11); L((xf+4,Y+1.7),(xf+8,Y+1.7)); D((xf+4.4,Y+1.7)); d.add(C().at((xf+4.4,Y+1.7)).to((xf+4.4,Y-.7)).label("100 nF",loc="bottom")); G((xf+4.4,Y-.7)); D((xf+7,Y+1.7)); d.add(e.Capacitor(polar=True).at((xf+7,Y+1.7)).to((xf+7,Y-.7)).label("100 µF",loc="bottom")); G((xf+7,Y-.7)); T(xf+8.2,Y+1.6,"+5 V (F)",11,"left")
T(0,Y-5,"PA6 fica parado em 0 V enquanto ouve. PA8 gera 9 MHz o tempo todo. As duas antenas ficam a 20 cm ou mais uma da outra.",11,"left"); T(0,Y-5.7,"Q1 a Q4: BC546 com hFE de 200 ou mais. Mais 100 nF entre +3,3 V e o terra. O diodo pode ser um BC546: base e coletor no terra, emissor no fio.",11,"left",SEC)
T(0,Y-6.4,"L1 e L3 em molde plástico de 8 mm; L2 em tubo de 25 mm. Travar com epóxi.",11,"left",SEC); fim("half_duplex.png")
