import sys; sys.path[:0]=['disc']; import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, rxr as r
A="#2a78d6"; O="#eb6834"; G="#52514e"
plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.color":"#e6e5e1","grid.linewidth":.7,"axes.edgecolor":"#b9b8b2","axes.titlesize":12.5,"axes.titleweight":"bold","axes.titlelocation":"left","axes.axisbelow":True,"figure.facecolor":"white"})
S=40; rng=np.random.default_rng(5); t=r.t
k=np.arange(-160,161)/r.fs; h=np.sinc(2*11e3*k)*np.hamming(321); h/=h.sum()
def iq(d):
    v=r.rx(S,d,2.,rng); v=v-np.median(v); z=2*np.convolve(v*np.exp(-2j*np.pi*r.IFc*t),h,"same"); return v*1e3,z*1e3
def fft(z,real=False):
    ts=np.arange(r.N)/r.BW; zi=np.interp(ts,t,z.real)+1j*np.interp(ts,t,z.imag); b=np.interp(ts,t,r.base.real); cb=np.exp(-1j*2*np.pi*(-r.BW/2*ts+r.BW/r.T*ts**2/2))
    x=zi.real*cb.real if real else zi*cb; return abs(np.fft.fft(x))/r.N
v,z=iq(10.); ms=t*1e3
f=plt.figure(figsize=(10.5,18.5),layout="constrained"); g=f.add_gridspec(5,2,height_ratios=[1,1.1,1.25,1,1.1]); f.suptitle("RECEPTOR: I e Q sendo decodificados (simulação, 10 m, com ruído)",x=.01,ha="left",fontsize=15,weight="bold")
a=f.add_subplot(g[0,:]); m=ms<.3; a.plot(ms[m]*1e3,v[m],color=G,lw=1.3); a.set(title="1. O que o ADC lê no PA0: um sinal só, em torno de 84 kHz",xlabel="tempo (µs)",ylabel="mV")
a=f.add_subplot(g[1,:]); m=(ms>.3)&(ms<7.7); a.plot(ms[m],z.real[m],color=A,lw=1.6,label="I (vezes cosseno)"); a.plot(ms[m],z.imag[m],color=O,lw=1.6,label="Q (vezes seno)"); a.set(title="2. I e Q calculados no código: o chirp, que freia, para e acelera",xlabel="tempo (ms)",ylabel="mV",ylim=(-10,13)); a.legend(frameon=False,ncol=2,loc="upper right")
a=f.add_subplot(g[2,0]); m=(ms>.5)&(ms<1.3); a.plot(ms[m],z.real[m],color=A,lw=2,label="I"); a.plot(ms[m],z.imag[m],color=O,lw=2,label="Q"); a.set(title="3. De perto: 90° de diferença entre os dois",xlabel="tempo (ms)",ylabel="mV",ylim=(-10,13)); a.legend(frameon=False,ncol=2,loc="upper right")
a=f.add_subplot(g[2,1]); m=(ms>.5)&(ms<7.5); a.plot(z.real[m][::12],z.imag[m][::12],".",color=A,ms=5,alpha=.6); a.set(title="4. I contra Q: um círculo",xlabel="I (mV)",ylabel="Q (mV)",xlim=(-10,10),ylim=(-10,10)); a.set_aspect("equal")
y=z*r.base; a=f.add_subplot(g[3,:]); m=(ms>.3)&(ms<7.7); a.plot(ms[m],y.real[m],color=A,lw=1.6,label="I"); a.plot(ms[m],y.imag[m],color=O,lw=1.6,label="Q"); a.set(title="5. Depois de multiplicar pelo chirp inverso: dois tons fixos, que a FFT junta num pico só",xlabel="tempo (ms)",ylabel="mV",ylim=(-10,13)); a.legend(frameon=False,ncol=2,loc="upper right")
P=fft(z); R=fft(z,True); print("IQ pico",P.argmax(),"so I",np.argsort(R)[-3:][::-1],P.max(),np.sort(R)[-3:])
for j,(X,c,T_) in enumerate(((P,A,"6. FFT com I e Q: um pico, símbolo 40"),(R,O,"7. FFT só com números reais: dois picos"))):
    a=f.add_subplot(g[4,j]); a.bar(np.arange(r.N),X,width=.9,color=c); a.set(title=T_,xlabel="posição (0 a 127)",ylabel="mV",ylim=(0,8.5))
    for q in ([P.argmax()] if j==0 else np.argsort(R)[-2:]): a.annotate(str(q),(q,X[q]),ha="center",va="bottom",xytext=(0,3),textcoords="offset points",color=G)
f.savefig("grafico_iq.png",dpi=100)
print([ (d,int(fft(iq(d)[1]).argmax())) for d in(5,20,30,40)])
