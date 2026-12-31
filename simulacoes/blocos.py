import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
AZ,LA,INK,SEC,CZ="#257de0","#f47230","#0b0b0b","#52514e","#b9b8b0"
plt.rcParams.update({"font.size":12,"mathtext.fontset":"dejavusans"})
fig=plt.figure(figsize=(18,11.5)); a=fig.add_axes([.01,.40,.98,.59]); a.set(xlim=(0,36),ylim=(0,13.6)); a.axis("off")
T=lambda x,y,t,s=12,c=INK,h="center":a.text(x,y,t,fontsize=s,color=c,ha=h,va="center")
def seta(*p):
    for q,r in zip(p[:-2],p[1:-1]): a.plot([q[0],r[0]],[q[1],r[1]],color=INK,lw=1.5,solid_capstyle="round")
    a.annotate("",p[-1],p[-2],arrowprops=dict(arrowstyle="-|>",color=INK,lw=1.5,shrinkA=0,shrinkB=0))
def bl(x,y,w,t,sub="",h=1.9): a.add_patch(Rectangle((x,y-h/2),w,h,fc="white",ec=INK,lw=1.5)); T(x+w/2,y,t,13); T(x+w/2,y-h/2-.5,sub,10.5,SEC)
def mul(x,y): a.add_patch(Circle((x,y),.6,fc="white",ec=INK,lw=1.5)); T(x,y,"×",20)
def pt(x,y,l): a.plot(x,y,"o",color=LA,ms=7); T(x,y+.55,l,13,LA)
T(.4,13,"Receptor como diagrama de sinais e sistemas",17,h="left")
yi,yq,ym=9.6,4.2,6.9
T(.9,ym+.9,"$x(t)$",14); T(1.2,ym-.75,"antena:\nsinal + ruído",10.5,SEC); seta((.4,ym),(2.8,ym)); pt(2.3,ym,"A"); bl(2.8,ym,3,"$H_{PF}(f)$","passa-faixa\nem 27 MHz")
seta((5.8,ym),(7.6,ym),(7.6,yi),(8.8,yi)); seta((7.6,ym),(7.6,yq),(8.8,yq)); a.plot(7.6,ym,"o",color=INK,ms=6); pt(6.7,ym,"B")
for y,o,s,n in((yi,"$\\cos(2\\pi f_0 t)$",1,"I"),(yq,"$-\\sin(2\\pi f_0 t)$",-1,"Q")):
    mul(9.4,y); seta((9.4,y+s*2),(9.4,y+s*.6)); T(9.4,y+s*2.45,o,13,AZ); seta((10,y),(11.8,y)); pt(10.9,y,"C"); bl(11.8,y,2.6,"$h(t)$","média (passa-baixa)"); seta((14.4,y),(15.4,y))
    a.add_patch(plt.Polygon([(15.4,y-1.1),(15.4,y+1.1),(17.5,y)],fc="white",ec=INK,lw=1.5)); T(16.05,y,"$G$",13); seta((17.5,y),(18.8,y)); bl(18.8,y,2.4,"C/D","$T_s$ = 2 µs"); T(22,y+s*.6,f"${n}[n]$",13)
T(16.3,yi-1.5,"45 × 30",10.5,SEC); T(16.3,yq-1.5,"45 × 30",10.5,SEC)
a.add_patch(Circle((23.4,ym),.6,fc="white",ec=INK,lw=1.5)); T(23.4,ym,"+",18); seta((21.2,yi),(23.4,yi),(23.4,ym+.6)); seta((21.2,yq),(23.4,yq),(23.4,ym-.6)); T(23.75,yq+1.2,"$\\times\\, j$",13,AZ,"left")
seta((24,ym),(26.6,ym)); pt(25,ym,"D"); T(25,ym-.65,"$z[n]$",13); mul(27.2,ym); seta((27.2,ym+2),(27.2,ym+.6)); T(27.2,ym+2.5,"$c^*[n]$",14,AZ); T(27.2,ym+3.2,"chirp inverso",10.5,SEC)
seta((27.8,ym),(29.2,ym)); bl(29.2,ym,1.9,"FFT",""); seta((31.1,ym),(32.5,ym)); pt(31.75,ym,"E"); bl(32.5,ym,2.4,"máx $|\\cdot|$",""); seta((34.9,ym),(35.8,ym)); T(35.8,ym-1.75,"símbolo",11,h="right")
for x0,x1,t in((.3,6.2,"filtro LC"),(6.9,14.6,"chave + capacitores + subtração do A1"),(15.2,18,"A1 e A2"),(18.6,35.8,"STM32: ADC e software")):
    a.plot([x0,x0,x1,x1],[.75,.45,.45,.75],color=CZ,lw=1.3); T((x0+x1)/2,0,t,11.5,SEC)
f=np.linspace(-60,60,4001); g=lambda c,w,h:h*np.exp(-np.abs((f-c)/w)**6)
rng=np.random.default_rng(3); ru=np.convolve(rng.random(4001),np.ones(60)/60,"same")*.35
out=sum(g(s*c,1.2,h) for s in(1,-1) for c,h in((10,.9),(17,.6),(40,.75),(49,.5)))
def eixo(k,t,sub): 
    b=fig.add_axes([.03+k*.195,.075,.165,.215]); b.set_title(t,loc="left",fontsize=12.5); b.set_yticks([]); b.set_ylim(0,1.25); b.set_xlabel(sub,fontsize=10.5,color=SEC); b.tick_params(colors=SEC,labelsize=10)
    for s in("top","right","left"): b.spines[s].set_visible(False)
    b.spines["bottom"].set_color(CZ); return b
def pin(b,c,h=1): b.fill_between(f,0,g(c,1.6,h),color=AZ,lw=0)
b=eixo(0,"A. Antena","Frequência (MHz)"); b.fill_between(f,0,ru,color=CZ,lw=0,alpha=.6); b.fill_between(f,0,out,color=CZ,lw=0); pin(b,27); pin(b,-27); b.text(0,1.12,"outras rádios em cinza",ha="center",color=SEC,fontsize=10)
b=eixo(1,"B. Depois do filtro","Frequência (MHz)"); m=g(27,4,1)+g(-27,4,1); b.fill_between(f,0,ru*m,color=CZ,lw=0,alpha=.8); pin(b,27); pin(b,-27)
b=eixo(2,"C. Após multiplicar (I + jQ)","Frequência (MHz)"); m=g(0,4,1)+g(-54,4,1); b.fill_between(f,0,ru*m,color=CZ,lw=0,alpha=.8); pin(b,0); pin(b,-54); b.plot(f,g(0,9,1.13),color=LA,lw=1.6,ls="--"); b.text(4,1.17,"$h(t)$ deixa passar",color=LA,fontsize=10,ha="left"); b.text(-54,1.06,"soma",ha="center",color=INK,fontsize=10); b.text(12,.6,"diferença",color=INK,fontsize=10)
for q in fig.axes[1:]: q.set_xlim(-60,60); q.set_xticks([-54,-27,0,27,54])
b=eixo(3,"D. Depois da média (zoom)","Frequência (kHz)"); x=np.linspace(-150,150,2000); b.fill_between(x,0,np.interp(x,np.linspace(-150,150,4001),ru)*2.4,color=CZ,lw=0,alpha=.6); b.fill_between(x,0,.24*np.exp(-np.abs(x/62.5)**20),color=AZ,lw=0,alpha=.85); b.set_xlim(-150,150); b.text(0,.95,"chirp espalhado em 125 kHz,\nmais fraco que o ruído",ha="center",color=INK,fontsize=10)
b=eixo(4,"E. Depois do chirp inverso + FFT","Símbolo"); b.bar(range(128),.08+.22*rng.random(128),color=CZ,width=.9); b.bar(102,1,color=AZ,width=2.4); b.text(98,1.02,"energia toda em um ponto",ha="right",color=INK,fontsize=10); b.set_xlim(-1,128)
fig.text(.03,.345,"O que acontece com o espectro em cada ponto (desenho esquemático, fora de escala)",fontsize=14)
fig.savefig("sinais_e_sistemas.png",dpi=100,facecolor="white")
