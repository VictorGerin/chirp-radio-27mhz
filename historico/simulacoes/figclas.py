from clas import *; import vcxo, sis8
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
AZ,LA,INK,SEC,CZ="#257de0","#f47230","#0b0b0b","#52514e","#b9b8b0"
plt.rcParams.update({"font.size":10.5,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#c3c2b7","xtick.color":SEC,"ytick.color":SEC,"axes.labelcolor":SEC,"axes.titlelocation":"left","axes.grid":True,"grid.color":"#e1e0d9","grid.linewidth":.7,"axes.axisbelow":True})
pc=FuncFormatter(lambda v,_:f"{100*v:g}%".replace(".",","))
c.DF=84e3; rng=np.random.default_rng(8); S=rng.integers(0,N,20); vt=transmite(pino(S)); z=fasor(vt)
fig,ax=plt.subplots(3,3,figsize=(17.5,14),layout="constrained"); ax=ax.ravel()
def esp(y,fs,n): W=np.hanning(n); m=len(y)//n; Y=np.fft.fftshift((abs(np.fft.fft(y[:m*n].reshape(m,n)*W,axis=1))**2).mean(0)/W.sum()**2); return np.fft.fftshift(np.fft.fftfreq(n,1/fs)),Y
y=vt[int(3e-4*FS):int(8e-3*FS)]; y=y[:len(y)//4608*4608].reshape(-1,4608); W=np.hanning(4608); D=10*np.log10((abs(np.fft.rfft(y*W,axis=1))**2).mean(0)*2/W.sum()**2/50*1e3+1e-16); f=np.fft.rfftfreq(4608,1/FS)/1e6; k=f<150
ax[0].vlines(f[k],-140,D[k],color=AZ,lw=1); pk=D[abs(f-27.1)<.4].max(); ax[0].plot(27.08,pk,"o",color=LA,ms=7); ax[0].text(31,pk-1,"27,08 MHz",color=INK); ax[0].set(title="1. Transmissor: o que vai para a antena",xlabel="Frequência (MHz)",ylabel="dBm",xlim=(0,150),ylim=(-140,0))
print("harm TX",{h:round(D[abs(f-h)<.6].max()-pk) for h in(9,45,63,81)})
# plano de frequencias com um PX a -60 dBm em 27,385
Ps,PX=-80,-60; pw=(abs(z)**2)[abs(z)>.3*abs(z).max()].mean()/100; q=z*np.sqrt(1e-3*10**(Ps/10)/pw); n=len(q); fz=np.fft.fftfreq(n,1/FB); q=q+np.sqrt(KT*10**3.7*FB*50)*(rng.normal(size=n)+1j*rng.normal(size=n))+np.sqrt(.1*10**(PX/10))*np.exp(2j*np.pi*(27.385e6-F0)*np.arange(n)/FB)
v=np.fft.ifft(np.fft.fft(2*q)*(np.interp(fz,GF,HE.real)+1j*np.interp(fz,GF,HE.imag))*GMX*167); w=np.fft.ifft(np.fft.fft(v)*Hcer(F0+fz-LO))
fa,A=esp(q,FB,1500); ref=A.max(); ax[1].plot((fa+F0)/1e6,10*np.log10(A/ref),color=AZ,lw=1.4); ax[1].text(27.084,-9,"nosso\nchirp",ha="center",color=INK); ax[1].text(27.40,-6,"rádio PX",color=INK); ax[1].set(title="2. Na antena, com um PX por perto",xlabel="Frequência (MHz)",ylabel="dB",xlim=(26.6,27.6),ylim=(-60,5))
fb_,B=esp(v,FB,1500); _,Cc=esp(w,FB,1500); r=B.max(); xf=(fb_+F0-LO)/1e6; ax[2].plot(xf,10*np.log10(B/r),color=CZ,lw=1.4,label="saída do SA612"); ax[2].plot(xf,10*np.log10(Cc/r),color=AZ,lw=1.6,label="depois do filtro cerâmico"); ax[2].legend(frameon=False,loc="upper left"); ax[2].set(title="3. Depois do mixer: tudo desceu 16,384 MHz",xlabel="Frequência (MHz)",ylabel="dB",xlim=(10.2,11.2),ylim=(-70,14))
x=recebec(z,Ps,TE,rng=rng,cw=(PX,27.385e6)); fx,E=esp(x,FAD,1000); ax[3].plot(fx/1e3,10*np.log10(E/E.max()),color=AZ,lw=1.5); ax[3].text(-100,4,"nosso chirp",ha="center",color=INK); ax[3].annotate("resto do PX\n(dobrado)",(-301+500,10*np.log10(E[np.argmin(abs(fx-199e3))]/E.max())),(120,-14),color=INK,ha="center"); ax[3].set(title="4. No ADC: chirp em 100 kHz",xlabel="Frequência de I + jQ (kHz)",ylabel="dB",ylim=(-60,10),xlim=(-250,250))
x=recebec(z,-88,TE,rng=rng,ppm_lo=20); s,a,cf,Em=decodifica(bb(x),20,True); print("exemplo -88",(s==S).sum(),"/20 cfo",cf); e=Em[1]/Em[1].max(); kk=int(e.argmax()); ax[4].bar(range(N),e,color=CZ,width=.9); ax[4].bar(kk,1,color=LA,width=1.8); ax[4].text(kk+(3 if kk<70 else -3),1.03,f"pico em {kk}: "+("símbolo certo" if kk==S[1] else "errado"),ha="left" if kk<70 else "right",color=INK); ax[4].set(title="5. Um símbolo decodificado (−88 dBm)",xlabel="Símbolo",ylabel="Nível relativo",ylim=(0,1.13))
ff=np.arange(26.2e6,28e6,4e3); H=np.interp(ff-F0,GF,abs(HE))*abs(Hcer(ff-LO)); fi=abs(ff-LO-3*FSW); H=H*abs(np.prod([1/(1+1j*fi/p)**2 for p in POL],0)); H=20*np.log10(H/H.max()); Hl=20*np.log10(np.interp(ff-F0,GF,abs(HE))/GE); ax[5].plot(ff/1e6,Hl,color=CZ,lw=2,label="só o filtro LC"); ax[5].plot(ff/1e6,H,color=AZ,lw=2,label="receptor completo"); ax[5].axvspan(27.0215,27.1465,color=LA,alpha=.2,lw=0); ax[5].legend(frameon=False,loc="lower right"); ax[5].set(title="6. Seletividade (faixa laranja = nosso canal)",xlabel="Frequência na antena (MHz)",ylabel="dB",ylim=(-60,4),xlim=(26.2,28)); g=lambda q:round(float(np.interp(q,ff/1e6,H)),1); print("atenuacao em 26.785,27.265,27.385,27.6:",g(26.785),g(27.265),g(27.385),g(27.6))
# erro x potencia
r4=sis8.usa(4); s4=sis8.seq4(); p4,_=sis8.afina(r4,*s4); c.DF=30e3; zd=fasor(transmite(pino(S))); c.DF=84e3
ps=np.arange(-97,-86.9,1.); ec=[];ed=[]
for p in ps:
    ec.append(np.mean([(decodifica(bb(recebec(z,p,TE,ppm_lo=rng.uniform(-30,30),ppm_st=rng.uniform(-30,30),rng=rng)),20)!=S).mean() for _ in range(120)])); ed.append(np.mean([(decodifica(sis8.recebe8(zd,p,r4,p4,*s4,ppm=rng.uniform(-50,50),rng=rng),20)!=S).mean() for _ in range(60)]))
print(np.c_[ps,ec,ed].round(4))
for e,cr,l in((ed,CZ,"receptor direto (4 posições)"),(ec,AZ,"clássico (SA612 + cerâmico)")): e=np.array(e); m=e>0; ax[6].semilogy(ps[m],e[m],"o-",color=cr,lw=2,ms=6,label=l)
ax[6].legend(frameon=False); ax[6].yaxis.set_major_formatter(pc); ax[6].set(title="7. Erro contra potência recebida",xlabel="Potência recebida (dBm)",ylabel="Símbolos errados",ylim=(3e-4,1.6))
# PX vizinho
px=np.arange(-75,-19,5.); e1=[];e2=[]
for P in px:
    e1.append(np.mean([(decodifica(bb(recebec(z,-85,TE,ppm_lo=10,rng=rng,cw=(P,27.385e6))),20)!=S).mean() for _ in range(8)]))
    tot=10*np.log10(10**-8.5+10**(P/10)); am=np.sqrt((abs(zd)**2)[abs(zd)>.3*abs(zd).max()].mean()); zc=zd+am*10**((P+85)/20)*np.exp(2j*np.pi*(27.385e6-F0)*np.arange(len(zd))/FB); e2.append(np.mean([(decodifica(sis8.recebe8(zc,tot,r4,p4,*s4,ppm=10,rng=rng),20)!=S).mean() for _ in range(8)]))
print("PX",np.c_[px,e1,e2].round(3)); ax[7].plot(px,e2,"o-",color=CZ,lw=2,ms=6,label="receptor direto"); ax[7].plot(px,e1,"o-",color=AZ,lw=2,ms=6,label="clássico"); ax[7].legend(frameon=False,loc="upper left"); ax[7].yaxis.set_major_formatter(pc); ax[7].set(title="8. PX em 27,385 MHz, nosso sinal em −85 dBm",xlabel="Potência do PX na antena (dBm)",ylabel="Símbolos errados",ylim=(-.04,1.1))
# malha do varicap
Ls=3.3e-6; print("varicap 3,3uH: ",[round(vcxo.freq(q,Ls)-LO) for q in(.3,1.0,1.5,2.0,3.0)])
for (t,l,s_),cr in zip(((25,-25,-20),(-25,20,20)),(AZ,LA)):
    V=1.5; er=[]
    for i in range(9):
        zz=z*np.exp(2j*np.pi*27.084*t*np.arange(len(z))/FB); x=recebec(zz,-85,TE,ppm_lo=l,ppm_st=s_,rng=rng,dlo=vcxo.freq(V,Ls)-LO); cf=decodifica(bb(x),20,True)[2]; er.append(cf); sl=(vcxo.freq(V+.1,Ls)-vcxo.freq(V-.1,Ls))/.2; V=float(np.clip(V+.6*cf/sl,.3,3.0))
    print("AFC",np.round(er),"V final",round(V,2)); ax[8].plot(range(1,10),np.array(er)/1e3,"o-",color=cr,lw=2,ms=6)
ax[8].axhline(0,color=SEC,lw=1); ax[8].set(title="9. Varicap corrigindo o cristal, pacote a pacote",xlabel="Pacote recebido",ylabel="Erro de frequência (kHz)"); fig.savefig("classico_resultados.png",dpi=100,facecolor="white")
