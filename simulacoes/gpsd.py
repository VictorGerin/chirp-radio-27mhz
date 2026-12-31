import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from gdist import *
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#8a8984"})
A,O,GR,S,C="#2a78d6","#eb6834","#1baf7a","#52514e","#b9b8b2"; NR=600
E={d:R["cm"][R["d"].index(d)] for d in(60,150)}; E[0]=0.; r=np.random.default_rng(8)
f0=np.fft.fftfreq(N,1/FS); fr=np.fft.rfftfreq(N,1/FS); P={};Q={};H={};um={}
for d,e in E.items():
    p=0;q=0;h=[]
    for i in range(NR):
        y=sin2(e,40,r); y=y-y.mean(); a=2*abs(np.fft.rfft(y))**2/(FS*N); z=2*y*ref; b=abs(np.fft.fft(z))**2/(FS*N)
        if i==0: um[d]=a
        p=p+a; q=q+b; h.append(barras(y))
    P[d]=p/NR; Q[d]=q/NR; H[d]=np.array(h)
sm=lambda x,n=5: np.convolve(x,np.ones(n)/n,"same"); dB=lambda x:10*np.log10(x)
b=(fr>78e3)&(fr<90e3); c=(fr>100e3)&(fr<130e3)
for d in(60,150): 
    print(d,"faixa do chirp %.1f dB ruido %.1f dB"%(dB(P[d][b].mean()),dB(P[d][c].mean())),"sinal puro sobre ruido %.1f dB"%dB(P[d][b].mean()/P[0][b].mean()-1))
    o=np.argsort(f0); k5=np.argmin(abs(f0-5000)); k11=np.argmin(abs(f0+11000)); nz=np.median(Q[0][abs(f0)<16e3]); print("  depois: +5k %.1f, -11k %.1f dB acima do ruido"%(dB(Q[d][k5]/nz),dB(Q[d][k11]/nz)), "f",f0[k5],f0[k11],"erro",(H[d].argmax(1)!=40).mean())
f=plt.figure(figsize=(13,15)); g=f.add_gridspec(4,1,hspace=.5)
x=f.add_subplot(g[0]); m=(fr>50e3)&(fr<118e3)
x.plot(fr[m]/1e3,dB(um[150][m]),color=C,lw=.8,label="150 m, um chirp só"); x.plot(fr[m]/1e3,dB(sm(P[60]))[m],color=A,lw=2.2,label="60 m, média de 600"); x.plot(fr[m]/1e3,dB(sm(P[150]))[m],color=O,lw=2.2,label="150 m, média de 600"); x.plot(fr[m]/1e3,dB(sm(P[0]))[m],color=S,lw=1.4,ls="--",label="só ruído, média de 600")
x.set(ylim=(-125,-72),xlim=(50,118),ylabel="dB (V²/Hz)",xlabel="Frequência no PA0, em kHz"); x.set_title("Antes do chirp inverso: a palavra se espalha de 76 a 92 kHz",loc="left",weight="bold")
for i,(d,cor) in enumerate(((60,A),(150,O))):
    q=f.add_subplot(g[1+i]); o=np.argsort(f0); F=f0[o]/1e3; w=abs(F)<17; q.plot(F[w],dB(Q[0][o][w]),color=S,lw=1.2,ls="--",label="só ruído"); q.plot(F[w],dB(Q[d][o][w]),color=cor,lw=1.8,label=f"{d} m"); q.set_title(f"Depois do chirp inverso, a {d} m: a mesma palavra vira duas linhas finas",loc="left",weight="bold")
    q.set(xlim=(-17,17),ylim=(-105,-60 if d==60 else -77),ylabel="dB (V²/Hz)",xlabel="Frequência, em kHz"); top=q.get_ylim()[1]; pk=dB(Q[d][np.argmin(abs(f0-5000))]); p2=dB(Q[d][np.argmin(abs(f0+11000))]); q.annotate("40 × 125 Hz = 5 kHz",(5,pk),(6.2,pk-.5),color=S); q.annotate("a mesma palavra,\ndepois que o chirp dá a volta",(-11,p2),(-10.2,p2-(3 if d==60 else 1.2)),color=S,va="center")
    q.legend(frameon=False,loc="upper right",ncol=2); q.grid(color="#e4e3de",lw=.8)
x.legend(frameon=False,loc="upper right",ncol=2); x.grid(color="#e4e3de",lw=.8)
q=f.add_subplot(g[3]); h=H[150]; s=h[:,40]; im=h.argmax(1); print("errados:",im[im!=40]); o=np.delete(h,np.r_[36:45],1); mx=o.max(1); bn=np.arange(0,1.4,.025); q.hist(o.ravel(),bn,density=True,color=C,label="uma barra de ruído qualquer"); q.hist(mx,bn,density=True,histtype="step",color=S,lw=1.8,label="a maior barra de ruído de cada chirp"); q.hist(s,bn,density=True,color=O,alpha=.75,label="a barra da palavra 40"); q.set(xlim=(0,1.4),yticks=[],xlabel="Altura da barra, em milivolts",ylabel="Frequência relativa"); q.spines["left"].set_visible(False); q.legend(frameon=False,loc="upper right"); q.set_title("A 150 m: a barra da palavra quase sempre fica acima da maior barra de ruído",loc="left",weight="bold")
f.savefig("grafico_densidade_espectral.png",dpi=95,facecolor="white",bbox_inches="tight",pad_inches=.3)
