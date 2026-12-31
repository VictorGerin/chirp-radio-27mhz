from nec27 import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
AZ,LA,INK,SEC,CZ="#257de0","#f47230","#0b0b0b","#52514e","#b9b8b0"
plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#c3c2b7","xtick.color":SEC,"ytick.color":SEC,"axes.labelcolor":SEC,"axes.titlelocation":"left","axes.grid":True,"grid.color":"#e1e0d9","grid.linewidth":.7,"axes.axisbelow":True})
mid=NS//2+1; PT=1.83e-5; L=2.70; nx,nz=119,41
o=roda([dip(1,0,4,L),"GE -1",SOLO,"LD 5 0 0 0 5.8E7",f"FR 0 1 0 0 {F0} 0",f"EX 0 1 {mid} 0 1 0",f"NE 0 {nx} 1 {nz} 1 0 0.2 0.5 0 0.5","XQ"],"c"); P=entrada(o)[0][1]; R=[]
for l in o[o.index("NEAR ELECTRIC FIELDS"):].splitlines():
    v=[float(q) for q in re.findall(r"[-+]?\d+\.\d+(?:E[-+]\d+)?",l)]
    if len(v)==9: R.append((v[0],v[2],v[7],v[8]))
R=np.array(R); xs=np.unique(R[:,0]); zs=np.unique(R[:,1]); E=np.zeros((len(zs),len(xs)))
for x,z_,m,p in R: E[np.searchsorted(zs,z_),np.searchsorted(xs,x)]=m*np.cos(np.radians(p))*np.sqrt(PT/P)*1e3
fig=plt.figure(figsize=(16,10),layout="constrained"); g=fig.add_gridspec(2,2,height_ratios=[1.15,1]); a=fig.add_subplot(g[0,:]); a.grid(False)
im=a.pcolormesh(xs,zs,E,cmap="RdBu_r",vmin=-4,vmax=4,shading="gouraud"); a.plot([0,0],[4-L,4+L],color=INK,lw=4,solid_capstyle="butt"); a.plot(0,4,"o",color="white",mec=INK,ms=7); a.text(-.5,4,"dipolo",rotation=90,va="center",ha="right",color=INK); a.set(xlim=(-1.8,60),ylim=(0,20),title="1. A onda saindo da antena: campo elétrico vertical em um instante",xlabel="Distância (m)",ylabel="Altura (m)"); fig.colorbar(im,ax=a,label="Campo (mV/m)",extend="both",pad=.01)
a=fig.add_subplot(g[1,0]); Ls=np.arange(2.4,3.01,.05); Z=np.array([z(q)[0][0] for q in Ls]); a.plot(Ls,Z.real,color=AZ,lw=2); a.plot(Ls,Z.imag,color=LA,lw=2); a.axhline(0,color=SEC,lw=1); a.axvline(2.7,color=SEC,ls="--",lw=1); a.text(2.71,-135,"2,70 m: reatância zero",color=INK); a.text(2.42,Z.real[0]+8,"resistência",color=INK); a.text(2.45,-95,"reatância",color=INK); a.set(title="2. Impedância do dipolo a 4 m do solo",xlabel="Comprimento de cada braço (m)",ylabel="Ω",ylim=(-160,150))
a=fig.add_subplot(g[1,1]); D=np.array([50,75,100,150,200,300,400,550,700,1000,1400,2000]); pr=[]
for q in D:
    o=roda([dip(1,0,4,L),dip(2,q,4,L),"GE -1",SOLO,"LD 5 0 0 0 5.8E7",f"LD 4 2 {mid} {mid} 50 0",f"FR 0 1 0 0 {F0} 0",f"EX 0 1 {mid} 0 1 0","XQ"]); p=entrada(o)[0][1]
    I=[float(l.split()[8]) for l in o[o.index("CURRENTS AND LOCATION"):].splitlines() if len(l.split())>=9 and l.split()[:2]==[str(NS+mid),"2"]][0]; pr.append(10*np.log10(.5*I*I*50*PT/p*1e3))
a.semilogx(D,pr,"o-",color=AZ,lw=2,ms=6); a.set_xticks([50,100,200,500,1000,2000],["50","100","200","500","1.000","2.000"]); a.minorticks_off()
for y,t in((-92,"mínimo na cidade, SF7"),(-101,"mínimo no campo, SF7")): a.axhline(y,color=LA,ls="--",lw=1.3); a.text(52,y+1.2,t,color=INK)
a.set(title="3. Potência que chega ao segundo dipolo",xlabel="Distância (m)",ylabel="dBm",ylim=(-115,-45)); fig.savefig("antena27_nec.png",dpi=105,facecolor="white"); print(list(zip(D,np.round(pr,1))))
