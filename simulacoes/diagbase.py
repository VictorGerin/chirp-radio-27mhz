exec(open('diagclas.py').read().split("# ---------------- transmissor")[0])
LA="#d9541e"
def KC(K_,a,b,t,loc="top"): d.add(K_().at(a).to(b).label(t,loc=loc,color=LA).color(LA))
novo(); T(0,4.6,"BASE: só transmite",17,"left",AZ); box(0,-1.2,3,2.4); T(1.6,.3,"STM32F1 nº 1",12); T(1.6,-.5,"gera o chirp",10,c=SEC); K(R,(3,0),(5.4,0),"10 Ω"); K(C,(5.4,0),(7.8,0),"18 pF")
for x in(7.8,15.2): L((x,0),(x+5,0)); sh(x,0,"0,47 µH",I); sh(x+2.7,0,"33 pF"); sh(x+5,0,"5 a 30 pF",CV)
K(C,(12.8,0),(15.2,0),"3,3 pF"); K(C,(20.2,0),(22.6,0),"18 pF"); T(14,1.6,"Filtro passa-faixa",12,c=AZ); L((22.6,0),(23.4,0),(23.4,-4.6),(0,-4.6),(0,-6.8),(1,-6.8)); y=-6.8
sh(1,y,"130 Ω",R); K(R,(1,y),(4.4,y),"47 Ω"); sh(4.4,y,"130 Ω",R); T(2.7,y+1.3,"Atenuador",12,c=AZ); L((4.4,y),(7,y)); sh(7,y,"100 pF"); K(I,(7,y),(10,y),"0,33 µH"); sh(10,y,"180 pF"); K(I,(10,y),(13,y),"0,33 µH"); sh(13,y,"100 pF"); T(10,y+1.3,"Filtro passa-baixa",12,c=AZ); L((13,y),(16,y)); D((16,y)); d.add(C().at((16,y)).to((16,y-2.4)).label("150 pF",loc="bottom",color=LA).color(LA)); G((16,y-2.4))
KC(I,(16,y),(19.6,y),"BOBINA EXTRA  13 µH"); T(17.8,y+1.6,"Cancela a antena curta",12,c=LA)
L((19.6,y),(25.6,y),(25.6,y+1)); d.add(e.Line().at((25.6,y+1)).to((25.6,y+3.6)).linewidth(3.5)); d.add(e.Line().at((25.6,y-1)).to((25.6,y-3.6)).linewidth(3.5)); L((25.6,y-1),(24,y-1),(24,y-1.3)); G((24,y-1.3)); T(26,y+3,"braço de 0,5 m",11,"left"); T(26,y-2.6,"braço de 0,5 m",11,"left")
z0=-16; T(0,z0+4.6,"CARRINHO: só recebe",17,"left",AZ); d.add(e.Line().at((.6,z0)).to((.6,z0+3.2)).linewidth(3.5).color(LA)); T(1,z0+2.4,"vareta de 20 a 30 cm",11.5,"left",LA); y=z0; L((.6,y),(5.6,y)); sh(.6,y,"100 kΩ",R)
D((3.2,y)); d.add(I().at((3.2,y)).to((3.2,y-2.4)).label("0,47 µH",loc="bottom",color=LA).color(LA)); G((3.2,y-2.4)); sh(5.6,y,"47 pF"); L((5.6,y),(7.6,y)); sh(7.6,y,"5 a 30 pF",CV); K(C,(7.6,y),(10.4,y),"3,3 pF"); L((10.4,y),(15,y)); sh(10.4,y,"0,47 µH",I); sh(12.8,y,"47 pF"); sh(15,y,"5 a 30 pF",CV); T(9,y+1.3,"Filtro de entrada",12,c=AZ)
T(1.2,y-4.1,"Sem bobina extra: a vareta usa a do próprio filtro",12,"left",LA)
K(C,(15,y),(17.4,y),"10 nF"); box(17.4,y-1.2,3.2,2.4); T(19.1,y+.3,"SA612",12); T(19.1,y-.5,"+ 16,384 MHz",10,c=SEC); L((20.6,y),(21.6,y)); box(21.6,y-1.2,3.2,2.4); T(23.3,y+.3,"SFE10.7",12); T(23.3,y-.5,"filtro cerâmico",10,c=SEC); L((24.8,y),(25.6,y),(25.6,y-5.4),(8,y-5.4),(8,y-7.4),(9,y-7.4)); w=y-7.4
for x,a,b in((9,"FST3253","I e Q"),(13.6,"2 × NE5532","amplificadores"),(18.2,"STM32F1 nº 2","decodifica"),(22.8,"Motores","comandos")): box(x,w-1.2,3.6,2.4); T(x+1.95,w+.3,a,12); T(x+1.95,w-.5,b,10,c=SEC)
for x in(12.6,17.2,21.8): L((x,w),(x+1,w))
T(0,w-2.6,"O terra do carrinho é o metal do chassi. Do SA612 em diante, o circuito é o mesmo de classico_receptor.png.",11,"left",SEC); fim("base_e_carrinho.png")
