import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
A="#2a78d6"; O="#eb6834"; G="#52514e"
plt.rcParams.update({"font.size":11,"axes.titlesize":12.5,"axes.titleweight":"bold","axes.titlelocation":"left","figure.facecolor":"white"})
f=plt.figure(figsize=(11,15.5),layout="constrained"); g=f.add_gridspec(5,2,height_ratios=[1,.8,1.75,1,1.25]); f.suptitle("O que a multiplicação por 84 kHz faz no espectro (desenho ilustrativo)",x=.01,ha="left",fontsize=15,weight="bold")
def eixo(p,t,lim=(-200,200),tk=(-168,-84,0,84,168),top=1.45):
    a=f.add_subplot(p); a.set_title(t); a.set(xlim=lim,ylim=(0,top),yticks=[],xticks=tk); a.spines[["top","right","left"]].set_visible(False); a.set_xlabel("frequência (kHz)"); a.axvline(0,color="#c9c8c2",lw=.8,zorder=0); return a
def bl(a,c,cor,h=1.,esp=False,y0=0,al=.75):   # rampa: alta no lado de cima da banda; esp = espelhada
    x=[c-8,c+8]; y=[.35*h,h] if not esp else [h,.35*h]; a.fill_between(x,[y0]*2,[y0+v for v in y],color=cor,alpha=al,lw=0); a.plot([x[0],x[0],x[1],x[1]],[y0,y0+y[0],y0+y[1],y0],color=cor,lw=1.5)
def imp(a,x,h,cor=G): a.annotate("",(x,h),(x,0),arrowprops=dict(arrowstyle="-|>",color=cor,lw=2.2))
def seta(a,x0,x1,y,cor,t): a.annotate("",(x1,y),(x0,y),arrowprops=dict(arrowstyle="-|>",color=cor,lw=1.8)); a.text((x0+x1)/2,y+.05,t,ha="center",color=G,fontsize=10.5)
a=eixo(g[0,:],"1. Sinal que o ADC lê: o chirp em +84 e o espelho dele em −84"); bl(a,84,A); bl(a,-84,O,esp=True); a.text(84,1.08,"76 a 92",ha="center",color=G); a.text(-84,1.08,"−92 a −76 (espelho)",ha="center",color=G)
a=eixo(g[1,:],"2. Cosseno de 84 kHz: só dois impulsos, sem harmônicas"); imp(a,84,.9); imp(a,-84,.9); a.text(92,.6,"empurra tudo 84 para CIMA",color=G); a.text(-92,.6,"empurra tudo 84 para BAIXO",color=G,ha="right")
a=eixo(g[2,:],"3. Convolução: cada impulso faz uma cópia deslocada de tudo",top=3.3); a.axhline(1.65,color="#c9c8c2",lw=.8)
for y0,s,t in((1.75,84,"cópia do impulso +84"),(.05,-84,"cópia do impulso −84")):
    for c,cor,e in((84,A,False),(-84,O,True)):
        bl(a,c,cor,.75,e,y0,.12); bl(a,c+s,cor,.75,e,y0); seta(a,c+(10 if s>0 else -10),c+s-(10 if s>0 else -10),y0+.95,cor,"+84" if s>0 else "−84")
    a.text(-198,y0+1.3,t,color=G,fontsize=11,weight="bold")
a=eixo(g[3,:],"4. Somando: as duas se encontram no zero, e nada fica em ±84"); bl(a,168,A,.75); bl(a,-168,O,.75,True); bl(a,0,A,.75,al=.55); bl(a,0,O,.75,True,al=.55); a.plot([-16,-16,16,16],[0,1.05,1.05,0],color=G,ls="--",lw=1.4); a.text(20,.9,"passa-baixa: guarda só isto",color=G); a.text(168,.85,"descartado",ha="center",color=G); a.text(-168,.85,"descartado",ha="center",color=G)
z=(-14,14); tk=(-8,-6,0,6,8)
a=eixo(g[4,0],"5. Só cosseno (I): um em cima do outro",z,tk); bl(a,0,A,1.,al=.45); bl(a,0,O,1.,True,al=.45); imp(a,6,1.2,"#0b0b0b"); imp(a,-6,1.2,"#0b0b0b"); a.text(0,1.32,"90 kHz vira +6 e −6: não dá para separar",ha="center",color=G)
a=eixo(g[4,1],"6. Cosseno e seno (I e Q): só o azul",z,tk); bl(a,0,A,1.); imp(a,6,1.2,"#0b0b0b"); a.text(0,1.32,"90 kHz vira só +6",ha="center",color=G)
f.savefig("grafico_espectro.png",dpi=100)
