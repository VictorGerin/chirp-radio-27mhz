from sis8 import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
AZ,LA,VD,INK,SEC,CZ="#257de0","#f47230","#1a9c6b","#0b0b0b","#52514e","#b9b8b0"
plt.rcParams.update({"font.size":10.5,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#c3c2b7","xtick.color":SEC,"ytick.color":SEC,"axes.labelcolor":SEC,"axes.titlelocation":"left","axes.grid":True,"grid.color":"#e1e0d9","grid.linewidth":.7,"axes.axisbelow":True})
br=lambda v,k=1:f"{v:.{k}f}".replace(".",",").replace("-","−")
rng=np.random.default_rng(5); S=rng.integers(0,N,20); vtx=transmite(pino(S)); z=fasor(vtx)
r4=usa(4); s4=seq4(); p4,g4=afina(r4,*s4); D4={}
harm=(9,18,27,36,45,63,81,99)
for k in harm: a,b,_=conv(r4,p4,*s4,k*1e6+3e4); D4[k]=20*np.log10(max(abs(a),abs(b))+1e-30)
r8=usa(8); s8i=seq("ideal"); p8,g8=afina(r8,*s8i); q8=seq("gray",.5e-9,.5e-9,1e-9); D8={}
for k in harm: a,b,_=conv(r8,p8,*q8,k*1e6+3e4); D8[k]=20*np.log10(max(abs(a),abs(b))+1e-30)
print("resposta rel. a 27 | 4:",{k:round(v-D4[27]) for k,v in D4.items()},"| 8:",{k:round(v-D8[27]) for k,v in D8.items()})
# ---- niveis a -90 dBm
VA=np.sqrt(1e-12*8*50)   # pico em aberto
d,_,V=conv(r8,p8,*q8,27.03e6); W=np.exp(1j*np.pi*3*np.arange(8)/4); vc=max(abs((V*W).mean()),abs((V*W.conj()).mean())); a1=abs(d)*abs(pol(dict(polos=r8["polos"][:2]),30e3)); a2=abs(d)*r8["G2"]*abs(pol(r8,30e3))
niv=[("Antena\n(50 Ω)",VA/2*1e6),("Capacitores\n(3,4: média)".replace("(3,4: média)",""),vc*VA*1e6),("Saída A1",a1*VA*1e6),("Entrada\ndo ADC",a2*VA*1e6)]; print("niveis uV pico",niv,"passos dB",[round(20*np.log10(b[1]/a[1]),1) for a,b in zip(niv,niv[1:])],"clip dBm",round(10*np.log10((1.65/(a2))**2/400*1e3),1))
# ============ figura 1: sinais
fig,ax=plt.subplots(2,3,figsize=(17,9.6),layout="constrained"); ax=ax.ravel()
b=[(q^(q>>1)) for q in range(8)]; t=np.linspace(0,16*TK,4000,endpoint=False); ix=(t/TK).astype(int)%8
for j,(nm,fn) in enumerate((("S0 (PA10)",lambda x:x&1),("S1 (PA8)",lambda x:x>>1&1),("OE1 (PA9)",lambda x:x>>2),("OE2 (PB14)",lambda x:1-(x>>2)))):
    y=np.array([fn(b[i]) for i in ix]); ax[0].plot(t*1e9,y*.7+(3-j)*1.1,color=AZ,lw=1.8); ax[0].text(-4,(3-j)*1.1+.3,nm,ha="right",va="center",color=INK)
for i in range(17): ax[0].axvline(i*TK*1e9,color="#e1e0d9",lw=.7,zorder=0)
for i in range(16): ax[0].text((i+.5)*TK*1e9,4.3,str(i%8+1),ha="center",color=SEC,fontsize=10)
ax[0].grid(False); ax[0].spines["left"].set_visible(False); ax[0].set(yticks=[],title="1. Seletores do STM32: só um muda por vez",xlabel="Tempo (ns)",xlim=(0,16*TK*1e9),ylim=(-.2,4.7))
# forma de onda no no comum e capacitores, sinal de -40 dBm
A40=np.sqrt(1e-7*400); lam=np.exp(2j*np.pi*27.03e6/FL); (A,B),_=mapa(r8,p8,*q8,27.03e6); X=np.linalg.solve(lam*np.eye(14)-A,B)*A40; x=np.concatenate([X.real,[A40,0]]); inv={o:i for i,o in enumerate(q8[1])}; tt=[];vv=[];t0=0
for _ in range(2):
    for dd,on in q8[0]:
        m=max(int(dd/.1e-9),1); E=expm(cont(tuple(inv[o] for o in on),27.03e6,p8)*dd/m)
        for _i in range(m): tt.append(t0); vv.append(x[[0,3]].copy()); x=E@x; t0+=dd/m
vv=np.array(vv)*1e3; tt=np.array(tt)*1e9; ax[1].plot(tt,vv[:,0],color=CZ,lw=1.8,label="na antena"); ax[1].plot(tt,vv[:,1],color=AZ,lw=1.6,label="na entrada da chave"); m=abs(vv).max(); ax[1].legend(frameon=False,ncols=2,loc="upper center"); ax[1].set(title="2. Antes da chave (sinal forte, −40 dBm)",xlabel="Tempo (ns)",ylabel="Tensão (mV)",xlim=(0,222),ylim=(-1.1*m,1.4*m))
bar=[20*np.log10(v[1]) for v in niv]
ax[2].bar(range(4),[v[1] for v in niv],color=AZ,width=.55); ax[2].set_yscale("log"); ax[2].set(title="3. Nível do sinal em cada etapa (−90 dBm)",ylabel="Pico (µV)",ylim=(.5,1e5)); ax[2].set_xticks(range(4),[v[0].strip() for v in niv]); ax[2].axhline(806,color=LA,ls="--",lw=1.3); ax[2].text(-.4,1050,"1 degrau do ADC",color=INK)
for i,v in enumerate(niv): ax[2].text(i,v[1]*(1.25 if i!=2 else .6),(br(v[1],1)+" µV") if v[1]<1000 else br(v[1]/1e3,1)+" mV",ha="center",color="white" if i==2 else INK)
ax[2].yaxis.set_major_formatter(FuncFormatter(lambda v,_:f"{v:g}"))
rr=recebe8(z,-90,r8,p8,*q8,ppm=40,rng=np.random.default_rng(3)); rl=recebe8(z,-90,r8,p8,*q8,ppm=40)
s,a0,cf,Em=decodifica(rr,20,True); print("exemplo certos",(s==S).sum(),"cfo",cf); M=4; i=np.arange(int((a0+2*N)*M),int((a0+3*N)*M)); tms=(i-i[0])/FAD*1e3
ax[3].plot(tms,rr.real[i]*1e3,color=CZ,lw=1,label="com ruído"); ax[3].plot(tms,rl.real[i]*1e3,color=AZ,lw=1.5,label="sem ruído"); m=abs(rr.real[i]).max()*1e3; ax[3].legend(frameon=False,ncols=2,loc="upper right"); ax[3].set(title="4. Canal I de um símbolo, já no STM32 (−90 dBm)",xlabel="Tempo (ms)",ylabel="Tensão (mV)",ylim=(-1.1*m,1.35*m))
f=np.fft.fftshift(np.fft.fftfreq(1024,1/FAD))/1e3; w=np.hanning(1024); sp=lambda r:np.fft.fftshift(np.mean([abs(np.fft.fft(r[k:k+1024]*w))**2 for k in range(100,len(r)-1100,512)],0)); Pn,Pl=sp(rr),sp(rl); ref=Pn.max()
ax[4].plot(f,10*np.log10(Pn/ref),color=CZ,lw=1.5,label="recebido"); ax[4].plot(f,10*np.log10(Pl/ref+1e-9),color=AZ,lw=1.6,label="só o sinal"); ax[4].legend(frameon=False,loc="upper right"); ax[4].set(title="5. Espectro no STM32: sinal abaixo do ruído",xlabel="Frequência (kHz)",ylabel="dB",ylim=(-45,6),xlim=(-250,250))
e=Em[2]/Em[2].max(); k=int(e.argmax()); ax[5].bar(range(N),e,color=CZ,width=.9); ax[5].bar(k,1,color=LA,width=1.8); ax[5].text(k+(3 if k<70 else -3),1.03,f"pico em {k}: "+("símbolo certo" if k==S[2] else "errado"),ha="left" if k<70 else "right",color=INK); ax[5].set(title="6. Depois do chirp inverso + FFT",xlabel="Símbolo",ylabel="Nível relativo",ylim=(0,1.13))
fig.savefig("rx8_sinais.png",dpi=105,facecolor="white")
# ============ figura 2: atenuacoes e desempenho
fig,ax=plt.subplots(2,2,figsize=(15,10),layout="constrained"); ax=ax.ravel()
ff=27.03e6+np.concatenate([np.linspace(-1.5e6,1.5e6,241)])
R=[]
for q in ff: a,_,_=conv(r8,p8,*q8,q); R.append(abs(a)*abs(pol(r8,q-27e6)))
R=20*np.log10(np.array(R)); r0=R.max(); R-=r0; ax[0].plot(ff/1e6,R,color=AZ,lw=2); ax[0].axvspan(26.9675,27.0925,color=LA,alpha=.18,lw=0); ax[0].text(27.14,-3,"nosso canal\n(125 kHz)",color=INK); g=lambda x:np.interp(x,ff/1e6,R); print("bordas canal",g(26.9675),g(27.0925),"±500k",g(26.5),g(27.5),"±1M",g(26),g(28)); ax[0].set(title="7. Seletividade: antena até o ADC",xlabel="Frequência na antena (MHz)",ylabel="Atenuação relativa (dB)",ylim=(-75,4),xlim=(25.5,28.5))
xs=np.arange(len(harm)); y4=np.array([D4[k]-D4[27] for k in harm]); y8=np.array([D8[k]-D8[27] for k in harm]); fl=-160
ax[1].bar(xs-.2,np.maximum(y4,fl)-fl,bottom=fl,width=.36,color=CZ,label="4 posições"); ax[1].bar(xs+.2,np.maximum(y8,fl)-fl,bottom=fl,width=.36,color=AZ,label="8 posições"); ax[1].set_xticks(xs,[str(k) for k in harm]); ax[1].legend(frameon=False,ncols=2,loc="upper right")
for xx,yy in((xs-.2,y4),(xs+.2,y8)):
    for a,b_ in zip(xx,yy): ax[1].text(a,max(b_,fl)+2,br(b_,0) if b_>fl else "",ha="center",fontsize=9,color=INK)
ax[1].set(title="8. Recepção indesejada em outras frequências",xlabel="Frequência na antena (MHz)",ylabel="Relativo a 27 MHz (dB)",ylim=(fl,22))
from cadeia27 import Htx
fg=np.linspace(1e6,150e6,3000); H=20*np.log10(abs(Htx(fg))*2+1e-12); ax[2].plot(fg/1e6,H,color=AZ,lw=2); h0=20*np.log10(abs(Htx([27.03e6]))[0]*2); 
for k in(9,27.03,45,63,81): v=20*np.log10(abs(Htx([k*1e6]))[0]*2); ax[2].plot(k,v,"o",color=LA,ms=6); ax[2].text(k+2,v+3,f"{br(k,0)} MHz: {br(v,0)} dB",color=INK,fontsize=10); print("TX",k,round(v,1))
ax[2].set(title="9. Transmissor: atenuação do pino até a antena",xlabel="Frequência (MHz)",ylabel="Ganho (dB)",xlim=(0,150),ylim=(-150,5))
ps=np.arange(-96,-87.9,1.); r=[]
for cc,pp,qq in((r4,p4,s4),(r8,p8,q8),):
    usa(cc["NP"]); r.append([np.mean([(decodifica(recebe8(z,p,cc,pp,*qq,ppm=rng.uniform(-50,50),rng=rng),20)!=S).mean() for _ in range(110)]) for p in ps])
print(np.c_[ps,np.array(r).T].round(4))
for e,cr,lb in zip(r,(CZ,AZ),("4 posições","8 posições")): e=np.array(e); m=e>0; ax[3].semilogy(ps[m],e[m],"o-",color=cr,lw=2,ms=6,label=lb)
ax[3].legend(frameon=False); ax[3].set(title="10. Erro contra potência recebida",xlabel="Potência recebida (dBm)",ylabel="Símbolos errados",ylim=(3e-4,1.2)); ax[3].yaxis.set_major_formatter(FuncFormatter(lambda v,_:f"{100*v:g}%".replace(".",",")))
fig.savefig("rx8_atenuacoes.png",dpi=105,facecolor="white")
print("P tx mW",(vtx[int(3e-4*c.FS):int(15e-3*c.FS)]**2).mean()/50*1e3)
