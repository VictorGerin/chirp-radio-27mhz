exec(open('diagclas.py').read().split("# ---------------- transmissor")[0])
def np_(x,y): return d.add(e.BjtNpn(circle=True).theta(0).anchor("base").at((x,y)))
novo(); T(0,8.6,"Módulo half duplex com uma antena só, 27,084 MHz (monte dois iguais)",20,"left"); Y=0
T(0,6.4,"1. Falar e ouvir, no mesmo ponto",17,"left",AZ)
box(0,-1.2,3.4,2.4); T(1.7,.3,"STM32F1",12); T(1.7,-.5,"PA6 fala, PA0 ouve",10,c=SEC); T(3.55,.25,"PA6",11,"left",AZ); L((3.4,0),(4.6,0)); K(R,(4.6,0),(7.4,0),"100 Ω"); K(C,(7.4,0),(10,0),"10 nF"); L((10,0),(21,0))
D((14,0)); K(I,(14,0),(14,3.4),""); T(14.7,2.2,"L2, ajustável\ncerca de 15 µH\n32 a 36 voltas",11,"left"); d.add(e.Line().at((14,3.4)).to((14,7)).linewidth(4)); T(14.5,5.4,"Antena telescópica\nde rádio, 30 cm",12,"left")
D((12,0)); d.add(I().at((12,0)).to((12,-3)).label("L1  0,22 µH\n5 voltas",loc="bottom")); D((12,-3)); d.add(C().at((12,-3)).to((12,-5.2)).label("10 nF",loc="bottom")); G((12,-5.2)); sh(16.4,0,"150 pF")
B=-3
def est(q,xb,ypos,vcc,cc,fb=None):
    n=np_(xb,Y); X=n.absanchors["collector"][0]; L((X,n.absanchors["emitter"][1]),(X,Y-1.4)); G((X,Y-1.4)); T(X+.45,Y-.15,q,12,"left"); L((X,n.absanchors["collector"][1]),(X,Y+1.7)); D((X,Y+1.7)); d.add(R().at((X,Y+1.7)).to((X,Y+4.1)).label("2,2 kΩ",loc="bottom")); T(X,Y+4.35,vcc,11); L((X,Y+1.7),(X+2.4,Y+1.7)); D((X+2.4,Y+1.7)); d.add(C().at((X+2.4,Y+1.7)).to((X+2.4,Y-.7)).label("330 pF",loc="bottom")); G((X+2.4,Y-.7)); return X
x1=est("Q1",21,0,"+5 V (F)",0)

L((12,B),(13.6,B),(13.6,B-3.4),(17,B-3.4)); K(R,(17,B-3.4),(20.4,B-3.4),"220 kΩ"); xx=x1+4.6; L((20.4,B-3.4),(xx,B-3.4),(xx,Y+1.7)); D((xx,Y+1.7)); L((x1+2.4,Y+1.7),(xx,Y+1.7))
def liga(xa,xb):
    L((xa,Y+1.7),(xa+.6,Y+1.7),(xa+.6,Y)); K(C,(xa+.6,Y),(xa+3.2,Y),"10 nF"); L((xa+3.2,Y),(xb,Y))
def fbk(xb,X): 
    D((xb-1,Y)); L((xb-1,Y),(xb-1,Y+1.7)); K(R,(xb-1,Y+1.7),(X,Y+1.7),"220 kΩ")
b2=xx+6.2; liga(xx,b2); x2=est("Q2",b2,0,"+3,3 V",0); fbk(b2,x2); x2e=x2+4.6; L((x2+2.4,Y+1.7),(x2e+1.4,Y+1.7)); T(x2e+1.6,Y+1.6,"PA0 (ADC)",11,"left",AZ)
# LED
Z=Y-13; T(0,Z+5,"2. LED de sinal, opcional (continua do pino PA0)",17,"left",AZ); Y0=Y; Y=Z
T(0,Y+.3,"PA0",11,"left",AZ); L((0,Y),(1,Y)); K(C,(1,Y),(3.6,Y),"10 nF"); L((3.6,Y),(6.6,Y)); x3=est("Q3",6.6,0,"+5 V",0); fbk(6.6,x3)
xa=x3+4.4; L((x3+2.4,Y+1.7),(xa,Y+1.7)); L((xa,Y+1.7),(xa,Y)); K(C,(xa,Y),(xa+2.8,Y),"10 nF"); L((xa+2.8,Y),(xa+7,Y)); D((xa+3.8,Y)); d.add(e.Diode().at((xa+3.8,Y-2.4)).to((xa+3.8,Y)).label("1N4148",loc="top")); G((xa+3.8,Y-2.4))
n=np_(xa+7,Y); X=n.absanchors["collector"][0]; T(X+.75,Y-.15,"Q4",12,"left"); d.add(R().at((X,n.absanchors["emitter"][1])).to((X,Y-3)).label("120 Ω",loc="bottom")); G((X,Y-3)); L((X,n.absanchors["collector"][1]),(X,Y+1.4)); d.add(e.LED().at((X,Y+3.8)).to((X,Y+1.4)).label("LED",loc="top")); T(X,Y+4.05,"+5 V",11)
# alimentacao
xf=X+4; T(xf,Y+2.3,"5 V da fonte",11,"left"); L((xf,Y+1.7),(xf+1,Y+1.7)); K(R,(xf+1,Y+1.7),(xf+4,Y+1.7),"","top"); T(xf+2.5,Y+1,"100 Ω",11); L((xf+4,Y+1.7),(xf+8,Y+1.7)); D((xf+4.4,Y+1.7)); d.add(C().at((xf+4.4,Y+1.7)).to((xf+4.4,Y-.7)).label("100 nF",loc="bottom")); G((xf+4.4,Y-.7)); D((xf+7,Y+1.7)); d.add(e.Capacitor(polar=True).at((xf+7,Y+1.7)).to((xf+7,Y-.7)).label("100 µF",loc="bottom")); G((xf+7,Y-.7)); T(xf+8.2,Y+1.6,"+5 V (F)",11,"left")
T(0,Y-5,"O PA6 fica sempre ligado. Falando: 9 MHz com a fase mudando (o chirp). Ouvindo: 9 MHz parado, que serve de oscilador do receptor.",11,"left"); T(0,Y-5.7,"O terra é a outra metade da antena: quatro fios de 10 cm no terra, ou o cabo USB na base.",11,"left"); T(0,Y-6.4,"Q1 a Q4: BC546 com hFE de 200 ou mais. Mais 100 nF entre +3,3 V e o terra. O diodo pode ser um BC546: base e coletor no terra, emissor no fio.",11,"left",SEC)
fim("half_duplex_uma_antena.png")
