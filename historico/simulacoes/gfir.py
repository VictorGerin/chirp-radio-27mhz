import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#8a8984"})
A,O,S,C="#2a78d6","#eb6834","#52514e","#b9b8b2"; FS=9e6/14; n=np.arange(-160,161); t=n/FS; L=4/16e3
si=np.sinc(16e3*t); w=.54+.46*np.cos(np.pi*t/L); h=si*w; k=h.sum(); f=np.arange(0,30001,50.); H=lambda q: abs(np.exp(-2j*np.pi*np.outer(f,t))@(q/q.sum())); D=20*np.log10(H(h)+1e-9); D2=20*np.log10(H(si)+1e-9)
for q in(4000,5000,6000,7000,8000,9000,10000,11000,12000,16000): print(q,D[np.argmin(abs(f-q))].round(1))
print("pior acima de 12k",D[f>=12000].max().round(1),"sem janela",D2[f>=12000].max().round(1),"coef soma",k, "atraso us",160/FS*1e6)
fg,x=plt.subplots(3,1,figsize=(11,11.5)); 
x[0].plot(t*1e3,si,color=C,lw=2,label="sinc ideal"); x[0].plot(t*1e3,w,color=O,lw=2,ls="--",label="janela de Hamming"); x[0].set_title("1. Os dois ingredientes",loc="left",weight="bold")
x[1].plot(t*1e3,h/k*1e3,color=A,lw=2.2,label="os 321 coeficientes (sinc × janela)"); x[1].set_title("2. O filtro pronto",loc="left",weight="bold"); x[1].set_ylabel("Milésimos")
for q in x[:2]: q.set(xlim=(-.25,.25),xlabel="Tempo, em milissegundos")
x[2].plot(f/1e3,D2,color=C,lw=1.6,label="sem a janela"); x[2].plot(f/1e3,D,color=A,lw=2.4,label="com a janela"); x[2].axvline(8,color=S,lw=1,ls=":"); x[2].text(8.2,-8,"8 kHz: borda do canal",color=S); x[2].set(xlim=(0,30),ylim=(-80,5),xlabel="Distância do centro do canal, em kHz",ylabel="dB"); x[2].set_title("3. O que ele deixa passar",loc="left",weight="bold")
for q in x: q.legend(frameon=False,loc="upper right"); q.grid(color="#e4e3de",lw=.8)
fg.tight_layout(h_pad=2); fg.savefig("grafico_filtro_fir.png",dpi=95,facecolor="white")
