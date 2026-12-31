import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
A="#2a78d6"; O="#eb6834"; G="#52514e"
plt.rcParams.update({"font.size":11,"axes.titlesize":12.5,"axes.titleweight":"bold","axes.titlelocation":"left","figure.facecolor":"white"})
f=plt.figure(figsize=(11,17.5),layout="constrained"); g=f.add_gridspec(5,3,height_ratios=[.85,1,2.3,1.35,1.5]); f.suptitle("Agora com o SENO de 84 kHz: o que muda no espectro (desenho ilustrativo)",x=.01,ha="left",fontsize=15,weight="bold")
def eixo(p,t,lim=(-200,200),tk=(-168,-84,0,84,168),top=1.45,bot=0):
    a=f.add_subplot(p); a.set_title(t); a.set(xlim=lim,ylim=(bot,top),yticks=[],xticks=tk); a.spines[["top","right","left"]].set_visible(False); a.set_xlabel("frequência (kHz)"); a.axvline(0,color="#c9c8c2",lw=.8,zorder=0); return a
def bl(a,c,cor,h=1.,esp=False,y0=0,al=.75):   # rampa: alta no lado de cima da banda; esp = espelhada
    x=[c-8,c+8]; y=[.35*h,h] if not esp else [h,.35*h]; a.fill_between(x,[y0]*2,[y0+v for v in y],color=cor,alpha=al,lw=0); a.plot([x[0],x[0],x[1],x[1]],[y0,y0+y[0],y0+y[1],y0],color=cor,lw=1.5)
def imp(a,x,h,cor=G): a.annotate("",(x,h),(x,0),arrowprops=dict(arrowstyle="-|>",color=cor,lw=2.2))
def seta(a,x0,x1,y,cor,t): a.annotate("",(x1,y),(x0,y),arrowprops=dict(arrowstyle="-|>",color=cor,lw=1.8)); a.text((x0+x1)/2,y+.05,t,ha="center",color=G,fontsize=10.5)

def ax2(a): a.axhline(0,color="#8a8983",lw=1)
a=eixo(g[0,:],"1. Sinal que o ADC lê: o mesmo de antes"); bl(a,84,A); bl(a,-84,O,esp=True); a.text(84,1.08,"original",ha="center",color=G); a.text(-84,1.08,"espelho",ha="center",color=G)
a=eixo(g[1,:],"2. Seno de 84 kHz: dois impulsos com sinais OPOSTOS",top=1.2,bot=-1.2); ax2(a); imp(a,84,-1.); imp(a,-84,1.); a.text(92,-.6,"−j/2: empurra para CIMA e INVERTE",color=G); a.text(-76,.6,"+j/2: empurra para BAIXO, sem inverter",color=G)
a=eixo(g[2,:],"3. Convolução: as mesmas cópias do cosseno, mas uma delas sai invertida",top=3.5,bot=-1.1)
for y0,s_,t,sg in((2.0,84,"cópia do impulso +84: invertida",-1),(-.75,-84,"cópia do impulso −84: normal",1)):
    a.plot([-200,200],[y0]*2,color="#c9c8c2",lw=.9,zorder=0)
    for c,cor,e in((84,A,False),(-84,O,True)):
        bl(a,c,cor,.75,e,y0,.12); bl(a,c+s_,cor,.75*sg,e,y0); d=10 if s_>0 else -10; seta(a,c+d,c+s_-d,y0+.9,cor,"+84" if s_>0 else "−84")
    a.text(-198,y0+1.25,t,color=G,fontsize=11,weight="bold")
a=eixo(g[3,:],"4. Somando: no zero, o original fica para cima e o espelho para baixo",top=1.2,bot=-1.1); ax2(a); bl(a,168,A,-.75); bl(a,-168,O,.75,True); bl(a,0,A,.75); bl(a,0,O,-.75,True); a.plot([-16,-16,16,16,-16],[-.95,.95,.95,-.95,-.95],color=G,ls="--",lw=1.4); a.text(20,.75,"passa-baixa: guarda só isto",color=G); a.text(168,.15,"descartado",ha="center",color=G); a.text(-168,-.25,"descartado",ha="center",color=G)
z=(-13,13); tk=(-8,0,8); K=dict(top=2.3,bot=-1.2)
a=eixo(g[4,0],"5. Cosseno (I)",z,tk,**K); ax2(a); bl(a,0,A,1.,al=.45); bl(a,0,O,1.,True,al=.45); a.text(0,1.6,"original + espelho",ha="center",color=G); a.text(12.9,.45,"+",fontsize=24,color=G,ha="center",weight="bold")
a=eixo(g[4,1],"6. Seno (Q)",z,tk,**K); ax2(a); bl(a,0,A,1.); bl(a,0,O,-1.,True); a.text(0,1.6,"original − espelho",ha="center",color=G); a.text(12.9,.45,"=",fontsize=24,color=G,ha="center",weight="bold")
a=eixo(g[4,2],"7. I e Q juntos",z,tk,**K); ax2(a); bl(a,0,A,2.); a.text(0,-.45,"o espelho se cancelou",ha="center",color=G)
f.savefig("grafico_espectro_seno.png",dpi=100)
