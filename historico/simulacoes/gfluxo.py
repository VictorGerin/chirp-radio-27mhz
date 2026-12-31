import sys; sys.path.insert(0,'disc'); from fluxo import *; import pickle, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
A="#2a78d6"; O="#eb6834"; G="#52514e"
plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.color":"#e6e5e1","grid.linewidth":.7,"axes.edgecolor":"#b9b8b2","axes.titlesize":12.5,"axes.titleweight":"bold","axes.titlelocation":"left","axes.axisbelow":True,"figure.facecolor":"white"})
R,r=pickle.load(open("disc/fluxo.pkl","rb"))
F=Fluxo(10.6,np.random.default_rng(7),40.,t0=1000.); T0,f0,(c,a)=aquisita(F,0.)
f=plt.figure(figsize=(10.5,17.5),layout="constrained"); g=f.add_gridspec(5,2); f.suptitle("Fluxo contínuo, sem preâmbulo (simulação, 20 m, com ruído)",x=.01,ha="left",fontsize=15,weight="bold")
x=f.add_subplot(g[0,:]); x.bar(c,a/a.max()*100,width=6,color=[O if q!=a.argmax() else A for q in range(len(c))]); x.set(title="1. Achando a janela: qual início dá o pico mais forte?",xlabel="onde a janela começa (amostras)",ylabel="força do pico (%)")
Q=max(range(25,60),key=lambda q:(lambda P:np.sort(np.where(abs(n-P.argmax())>25,P,0))[-1])(abs(esp(F.jan(T0+64+q*N),f0)))); Tb=T0+64+Q*N; Ta=T0+Q*N
for j,(T,t_,cor) in enumerate(((Tb,"2. Janela fora do lugar: dois símbolos misturados",O),(Ta,"3. Janela no lugar: um pico só",A))):
    P=abs(esp(F.jan(T),f0))/N; x=f.add_subplot(g[1,j]); x.bar(n,P,width=.9,color=cor); x.set(title=t_,xlabel="posição (0 a 127)",ylabel="altura",ylim=(0,1.1)); x.title.set_fontsize(11.5)
k=40; z=F.jan(Ta); m=int(abs(esp(z,f0)).argmax()); y=z*DC*np.exp(-2j*np.pi*(f0+m)*n/N)
for j,(w,t_) in enumerate(((F.jan(Ta),"4. I e Q antes do chirp inverso"),(y,"5. I e Q depois de tirar chirp e tom: parados"))):
    x=f.add_subplot(g[2,j]); x.plot(n,w.real,color=A,lw=1.6,label="I"); x.plot(n,w.imag,color=O,lw=1.6,label="Q"); x.set(title=t_,xlabel="amostra do símbolo",ylabel="amplitude",ylim=(-2,2.6)); x.legend(frameon=False,ncol=2,loc="upper right")
x=f.add_subplot(g[3,:]); 
for i,cor,t_ in((6,A,"com ajuste fino"),(4,O,"sem ajuste fino")):
    q=R[i]; ts=np.arange(len(q[3]))*NP*N/BW; x.plot(ts,q[4]-q[4][0],color=cor,lw=2,label=f"{t_}: {int((~q[3]).sum())} de {len(q[3])} pacotes perdidos")
x.set(title="6. Quanto o deslocamento anda (cristais 40 ppm diferentes)",xlabel="tempo (s)",ylabel="posições"); x.legend(frameon=False)
x=f.add_subplot(g[4,:]); D=(10,20,30,40,50,60); L=[100*(1-np.mean([q[2] for q in r if q[0]==d and q[1]])) for d in D]; print(L); x.bar([str(d) for d in D],L,width=.55,color=A)
for i,l in enumerate(L): x.annotate(("%.2g%%"%l).replace(".",","),(i,l),ha="center",va="bottom",xytext=(0,3),textcoords="offset points",color=G)
x.set(title="7. Pacotes perdidos depois de sincronizar",xlabel="distância dentro de casa (m)",ylabel="%",ylim=(0,50)); f.savefig("grafico_fluxo.png",dpi=100)
