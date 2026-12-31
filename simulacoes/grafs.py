import sys; sys.path[:0]=['disc']; import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import basemin as B, rxr
A="#2a78d6"; O="#eb6834"; G="#52514e"
plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.color":"#e6e5e1","grid.linewidth":.7,"axes.edgecolor":"#b9b8b2","axes.titlesize":12.5,"axes.titleweight":"bold","axes.titlelocation":"left","axes.axisbelow":True,"figure.facecolor":"white"})
# ---------- transmissor
f,a=plt.subplots(3,1,figsize=(10,11.5),layout="constrained"); f.suptitle("TRANSMISSOR (simulação)",x=.01,ha="left",fontsize=15,weight="bold")
F=9e6; t=np.arange(0,.4e-6,2e-10); v=np.where((t*F)%1<.5,3.3,0); i=0
for k in range(1,16,2):
    w=2*np.pi*k*F; V=3.3*2/np.pi/k; L5=12.87e-6; Zb=3.74*(k/3)**2+1j*(w*L5-2231.7*3/k)+w*L5/200*(3/k)**.5; L=.22e-6; Z=1/(1j*w*150e-12+1/(1j*w*L+w*L/100)+1/Zb); i=i+np.imag(V*Z/(Z+200)/Zb*np.exp(1j*w*t))
a[0].plot(t*1e9,v,color=A,lw=1.8); a[0].set(title="1. Saída do STM32 (PA8): onda quadrada de 9 MHz",ylabel="volts",ylim=(-.3,3.8)); 
a[1].plot(t*1e9,i*1e3,color=A,lw=1.8); a[1].set(title="2. Corrente na antena: senoide de 27 MHz, 3 ciclos para cada ciclo do PA8",xlabel="tempo (ns)",ylabel="mA"); a[0].set_xlabel("tempo (ns)")
z=np.load("disc/tx.npz"); q=(z["f"]>26.5e6)&(z["f"]<27.7e6); x=z["f"][q]/1e6
a[2].semilogy(x,z["lar"][q],color=O,lw=1.6,label="sinal antigo, 125 kHz"); a[2].semilogy(x,z["fin"][q],color=A,lw=2,label="sinal novo, 16 kHz")
fc=27.084; a[2].plot([26.5,fc-.01,fc-.01,fc+.01,fc+.01,27.7],[500,500,1e4,1e4,500,500],color=G,lw=1.4,ls="--",label="limite usado (Ato 14448)"); a[2].set(title="3. O que a base irradia a 3 m, perto do canal",xlabel="frequência (MHz)",ylabel="µV/m (leitura em 9 kHz)",ylim=(5,2e4),xlim=(26.5,27.7)); a[2].legend(frameon=False,loc="upper left"); f.savefig("grafico_transmissor.png",dpi=110)
# ---------- receptor
f,a=plt.subplots(4,1,figsize=(10,15),layout="constrained"); f.suptitle("RECEPTOR (simulação)",x=.01,ha="left",fontsize=15,weight="bold")
d=np.loadtxt("disc/z_E0.4.txt",max_rows=12000); T=(d[:,0]-d[0,0])*1e6; m=T<.4
a[0].plot(T[m]*1e3,(d[m,1]-d[m,1].mean())*1e3,color=A,lw=1.6); a[0].set(title="1. Base do Q1: o oscilador de 27,0 MHz domina; a antena é pequena demais para ver",xlabel="tempo (ns)",ylabel="mV")
rng=np.random.default_rng(3); tt=rxr.t*1e6; m=tt<150
for ax,n_,D_,mot in((a[1],"2. Pino PA0 a 5 m, com ruído do circuito, do ambiente e do ADC",5,0),(a[2],"3. Pino PA0 a 5 m, com o motor ligado (2.000 faíscas por segundo)",5,2000)):
    w=rxr.rx(40,D_,2.,rng,mot); M=m if not mot else tt<3000; ax.plot(tt[M]/(1 if not mot else 1e3),w[M],color=A,lw=1.1 if not mot else .7); ax.set(title=n_,xlabel="tempo (µs)" if not mot else "tempo (ms)",ylabel="volts")
z=np.load("disc/ser.npz"); a[3].plot(z["D"],100*z["casa"],color=A,lw=2,marker="o",ms=6); a[3].plot(z["D"],100*z["m20k"],color=O,lw=2,marker="o",ms=6)
a[3].plot([],[],color=A,lw=2,marker="o",label="motor desligado"); a[3].plot([],[],color=O,lw=2,marker="o",label="motor com 20.000 faíscas por segundo"); a[3].legend(frameon=False,loc="upper left")
a[3].set(title="4. Símbolos errados por distância, dentro de casa",xlabel="distância (m)",ylabel="símbolos errados (%)",ylim=(-3,103)); f.savefig("grafico_receptor.png",dpi=110)
