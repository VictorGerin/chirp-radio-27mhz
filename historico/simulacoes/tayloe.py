import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
SEC,INK="#52514e","#0b0b0b"; C=["#257de0","#f47230","#1a9c6b","#8a5bd1"]; NM=["0°","90°","180°","270°"]
plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#c3c2b7","xtick.color":SEC,"ytick.color":SEC,"axes.labelcolor":SEC,"axes.titlelocation":"left","axes.grid":True,"grid.color":"#e1e0d9","grid.linewidth":.7,"axes.axisbelow":True})
F=27.12e6; T=1/F; tau=55*6.8e-9
def caps(df,nc,M=16):
    dt=T/4/M; a=np.exp(-dt/tau); V=np.zeros(4); out=np.zeros((nc,4))
    ph=2*np.pi*(F+df)*dt; k=0
    for m in range(nc):
        for q in range(4):
            for _ in range(M): V[q]=a*V[q]+(1-a)*np.cos(ph*(k+.5)-np.pi/4); k+=1
        out[m]=V
    return out
v0=caps(0,400)[-1]; print("parado",v0.round(3)); v=caps(10e3,6800); t=np.arange(6800)*T*1e6
fig,ax=plt.subplots(1,3,figsize=(17,5),gridspec_kw={"width_ratios":[1.35,.75,1.2]},layout="constrained")
x=np.linspace(0,3,3000); y=np.cos(2*np.pi*x-np.pi/4); ax[0].plot(x*T*1e9,y,color="#b9b8b0",lw=1)
for n in range(12):
    s=(x>=n/4)&(x<=(n+1)/4); ax[0].fill_between(x[s]*T*1e9,0,y[s],color=C[n%4],alpha=.22,lw=0); ax[0].plot(x[s]*T*1e9,y[s],color=C[n%4],lw=3); ax[0].text((n+.5)/4*T*1e9,1.15,NM[n%4],ha="center",color=INK,fontsize=10)
ax[0].set(title="1. A chave entrega cada pedaço da onda a um capacitor",xlabel="Tempo (ns)",ylabel="Tensão (relativa)",ylim=(-1.2,1.35),xlim=(0,3*T*1e9))
ax[1].bar(NM,v0,color=C,width=.6); ax[1].axhline(0,color=SEC,lw=1)
for i,u in enumerate(v0): ax[1].text(i,u+(.05 if u>-.1 else -.12),f"{u+0:.1f}".replace("-0.0","0,0").replace("-","−").replace(".",","),ha="center",color=INK)
ax[1].set(title="2. Sinal em 27,12 MHz: tensões paradas",xlabel="Capacitor",ylim=(-1.2,1.35))
for i in range(4): ax[2].plot(t,v[:,i],color=C[i],lw=2.2,label=NM[i])
ax[2].legend(frameon=False,ncols=4,loc="upper center"); ax[2].set(title="3. Sinal 10 kHz acima: tensões giram devagar",xlabel="Tempo (µs)",ylim=(-1.2,1.35),xlim=(50,250))
fig.savefig("chave_tayloe.png",dpi=105,facecolor="white")
