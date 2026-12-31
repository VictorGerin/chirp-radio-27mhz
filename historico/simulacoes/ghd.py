import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#8a8984"})
A,O,S="#2a78d6","#eb6834","#52514e"
a=np.load("disc/hd_L1.npy").astype(float); t=a[:,0]*1e3-.9
z=a[:,2]*np.exp(-2j*np.pi*84e3*a[:,0]); w=np.hanning(4760);w/=w.sum(); e=2e3*abs(np.convolve(z,w,"same"))
f,x=plt.subplots(3,1,figsize=(11,10.5),gridspec_kw=dict(height_ratios=[1,1.2,1.2]))
x[0].set_title("Combinado de quem fala: a base chama, o carrinho responde",loc="left",weight="bold")
for y,seg,c in((1,[(0,9)],A),(0,[(10,9)],O)):
    x[0].broken_barh(seg,(y-.28,.56),color=c)
x[0].text(4.5,1,"base fala (9 chirps)",color="white",ha="center",va="center"); x[0].text(14.5,0,"carrinho fala (9 chirps)",color="white",ha="center",va="center")
x[0].text(14.5,1,"base ouve",ha="center",va="center",color=S); x[0].text(4.5,0,"carrinho ouve",ha="center",va="center",color=S)
for g in(9,19): x[0].axvspan(g,g+1,color="#e4e3de",lw=0)
x[0].text(9.5,.5,"silêncio de 1 chirp",rotation=90,ha="center",va="center",fontsize=10,color=S); x[0].set(xlim=(0,20),ylim=(-.5,1.5),yticks=[0,1],yticklabels=["Carrinho","Base"],xlabel="Tempo, em chirps",xticks=range(0,21,2))
m=(t>-.8)&(t<4); d=slice(None,None,7)
x[1].plot(t[m][d],a[m,2][d],color=A,lw=.5); x[1].set_title("Saída do receptor (PA0) quando o próprio módulo para de falar",loc="left",weight="bold"); x[1].set(ylabel="Volts",ylim=(0,3.5))
x[2].plot(t[m],e[m],color=A,lw=2); x[2].set_title("Só o sinal útil, em 84 kHz: volta em 1,1 ms e fica estável em 1,6 ms",loc="left",weight="bold"); x[2].set(ylabel="Milivolts",ylim=(0,60),xlabel="Tempo desde que ele parou de falar, em milissegundos"); 
for q in x[1:]:
    q.axvspan(-.5,0,color=O,alpha=.18,lw=0); q.set_xlim(-.5,4); q.grid(axis="y",color="#e4e3de",lw=.8); q.set_axisbelow(True)
x[1].text(-.25,3.42,"falando",ha="center",va="top",color=S); x[2].text(-.25,57,"falando",ha="center",va="top",color=S)
i=(t>-.03)&(t<3); print(t[i][e[i]>9.5].min(), [ (q,round(e[np.argmin(abs(t-q))],1)) for q in np.arange(.9,2,.1)])
f.tight_layout(h_pad=2.2); f.savefig("grafico_half_duplex.png",dpi=110,facecolor="white")
