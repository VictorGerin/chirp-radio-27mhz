"""Figuras e diagrama do par de 27,12 MHz (cadeia27.py, par27.py, lora27.py na mesma pasta)."""
from cadeia27 import *; from lora27 import erro
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
AZ,LA,INK,SEC="#257de0","#f47230","#0b0b0b","#52514e"
plt.rcParams.update({"font.size":10.5,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#c3c2b7","xtick.color":SEC,"ytick.color":SEC,"axes.labelcolor":SEC,"axes.titlelocation":"left","axes.grid":True,"grid.color":"#e1e0d9","grid.linewidth":.7,"axes.axisbelow":True})
br=lambda v,c=1:f"{v:.{c}f}".replace(".",",").replace("-","−")
from matplotlib.ticker import FuncFormatter
rng=np.random.default_rng(11); S=rng.integers(0,N,20); b=pino(S)
vs=[transmite(b,sai=q) for q in(0,5,8)]; z=fasor(vs[2]); on=slice(int(3e-4*FS),int(15e-3*FS)); P=(vs[2][on]**2).mean()/50*1e3
# instante de uma correcao de fase no trecho descendo/subindo
up=np.flatnonzero(np.diff(b)>0)+1; d=np.diff(up); j=up[np.flatnonzero((d!=8)&(up[:-1]>FCK*1.05e-3))[0]+1]; tr=j/FCK
fig,ax=plt.subplots(3,3,figsize=(17,10.8),gridspec_kw={"width_ratios":[1.1,.8,1.3]},layout="constrained")
for (a,q,c),v,t0,k,u in zip(ax,vs,("1. Pino do STM32F1 (9 MHz)","2. Depois do filtro de 27 MHz","3. Saída em 50 Ω, depois do atenuador e do passa-baixa"),(1,1e3,1e3),("V","mV","mV")):
    i=np.arange(int((tr-1.2e-6)*FS),int((tr+1.8e-6)*FS)); x=v[i]*k; h,l=x.max(),x.min(); a.plot((i/FS-tr)*1e6,x,color=AZ,lw=.8); a.axvline(0,color=SEC,ls="--",lw=1); a.set_ylim(l-.08*(h-l),h+.25*(h-l)); a.text(.03,h+.11*(h-l),"correção de fase",color=SEC); a.set(title=t0,ylabel=f"Tensão ({u})",xlim=(-1.2,1.8))
    i0=int((tr-.6e-6)*FS); w=.25e-6 if k==1 else .12e-6; m=int(w*FS); f8=np.fft.irfft(np.fft.rfft(v[i0-256:i0+m+256]*np.hanning(m+512)**.0),(m+512)*8)*8; xs=f8[256*8:(256+m)*8] if k>1 else np.interp(np.arange(m*8)/8,np.arange(m),v[i0:i0+m]); q.plot(np.arange(len(xs))/FS/8*1e9,xs*k,color=AZ,lw=1.8); q.set(title=f"Zoom de {w*1e9:.0f} ns",xlim=(0,w*1e9))
    n=int(8e-3*FS)//4608*4608; y=v[int(3e-4*FS):][:n].reshape(-1,4608); W=np.hanning(4608); D=(abs(np.fft.rfft(y*W,axis=1))**2).mean(0)*2/(W.sum()**2); f=np.fft.rfftfreq(4608,1/FS)/1e6; D=10*np.log10(D/50*1e3+1e-16); s=f<=150
    c.vlines(f[s],-140,D[s],color=AZ,lw=1); g=abs(f-27.12)<.4; p=(10**(D[g]/10)).sum()/1.5; pk=D[g].max(); c.plot(27.12,pk,"o",color=LA,ms=7); c.annotate(f"27,12 MHz: {br(10*np.log10(p))} dBm no total",(27.12,pk),(34,min(pk+13,14)),color=INK); c.set(title="FFT",ylabel="dBm em 50 Ω",xlim=(0,150),ylim=(-140,25))
    hh=[(h0,round(10*np.log10((10**(D[abs(f-h0)<.6]/10)).sum()/1.5),0)) for h0 in(9,18,27,36,45,63,81)]; print(t0,hh)
for q,l in zip(ax[-1],("Tempo (µs)","Tempo (ns)","Frequência (MHz)")): q.set_xlabel(l)
fig.savefig("chirp27_transmissor.png",dpi=105,facecolor="white"); print("P saida mW",P)
# ---------- recepcao
PR,PP=-90,40; r=recebe(z,PR,ppm=PP,rng=np.random.default_rng(5)); s,a0,cf,E=decodifica(r,20,True); print("exemplo",PR,"dBm certos",(s==S).sum(),"cfo",cf,"real",-PP*27.12)
fig,ax=plt.subplots(2,3,figsize=(17,10),layout="constrained"); ax=ax.ravel()
zs=z/abs(z).max(); L=240; w=np.hanning(L); G=np.array([abs(np.fft.fftshift(np.fft.fft(zs[i:i+L]*w,512))) for i in range(0,len(zs)-L,24)]).T
ax[0].grid(False); ax[0].imshow(20*np.log10(G/G.max()+1e-6),aspect="auto",origin="lower",extent=(0,len(zs)/FB*1e3,27120-FB/2e3,27120+FB/2e3),vmin=-30,vmax=0,cmap="Blues"); ax[0].set(ylim=(27020,27245),xlim=(0,16),xlabel="Tempo (ms)",ylabel="Frequência (kHz)",title="4. Quadro transmitido")
for x,t in((4.2,"8 subindo"),(9.35,"2 descendo"),(13.3,"dados")): ax[0].text(x,27215,t,ha="center",color=INK)
for x in(.13+8.192,.13+10.24): ax[0].axvline(x,ymax=.8,color=SEC,ls="--",lw=1)
i=np.arange(int((a0+2*N)*M),int((a0+3*N)*M)); t=(i-i[0])/FAD*1e3; rl=recebe(z,PR,FadB=-200,ppm=PP); 
ax[1].plot(t,r.real[i]*1e3,color="#b9b8b0",lw=1,label="I recebido, com ruído"); ax[1].plot(t,rl.real[i]*1e3,color=AZ,lw=1.5,label="I sem o ruído"); ax[1].legend(frameon=False,loc="upper right",ncols=2); mm=abs(r.real[i]).max()*1e3; ax[1].set(title="5. Na entrada do ADC: um símbolo",xlabel="Tempo (ms)",ylabel="Tensão em torno de 1,65 V (mV)",ylim=(-1.1*mm,1.35*mm))
u=E[2]/E[2].max(); k=int(u.argmax()); ax[2].bar(range(N),u,color=AZ,width=.9); ax[2].bar(k,1,color=LA,width=1.6); ax[2].text(k+(3 if k<70 else -3),1.03,f"pico em {k}: símbolo certo" if k==S[2] else "erro",ha="left" if k<70 else "right",color=INK); ax[2].set(title="6. O mesmo símbolo depois do chirp inverso + FFT",xlabel="Símbolo",ylabel="Nível relativo",ylim=(0,1.13))
# sincronismo
g=np.arange(-6,6.01,.05); kk=np.arange(N*M)/(N*M); f0=np.exp(-2j*np.pi*np.outer(g,kk)); al=a0-NDN*N-1.0
Au=sum(abs(f0@dech(r,al-m*N,1)) for m in range(2,NUP)); Ad=sum(abs(f0@dech(r,al+m*N,-1)) for m in range(2)); cu=g[Au.argmax()]; cd=g[Ad.argmax()]; print("picos",cu,cd,"media Hz",(cu+cd)/2*BW/N)
ax[3].plot(g*BW/N/1e3,Au/Au.max(),color=AZ,lw=2); ax[3].plot(g*BW/N/1e3,Ad/Ad.max(),color=LA,lw=2); mv=(cu+cd)/2*BW/N/1e3; ax[3].axvline(mv,ymax=.92,color=SEC,ls="--",lw=1); ax[3].text(mv,1.13,f"média = erro do cristal: {br(mv,2)} kHz",ha="center",color=INK); ax[3].legend(["chirps subindo","chirps descendo"],frameon=False,loc="upper right",bbox_to_anchor=(1,.95)); ax[3].set(title=f"7. Preâmbulo: cristais com {PP} ppm de diferença",xlabel="Posição do pico (kHz)",ylabel="Nível relativo",ylim=(0,1.2))
# erro x potencia
NF=60; ps=np.arange(-97,-85.9,1.); nb=10*np.log10(KT*1e3*BW)+37; ec=[]; perd=[]
for p in ps:
    e=[(decodifica(recebe(z,p,ppm=rng.uniform(-50,50),rng=rng),20)!=S).mean() for _ in range(NF)]; ec.append(np.mean(e))
ei=[erro(SF,p-nb,0,3000) for p in ps]; ec=np.array(ec); ei=np.array(ei); print("ruido dBm",nb); print(np.c_[ps,ps-nb,ei,ec].round(4))
for e,c in((ei,LA),(ec,AZ)): m=e>0; ax[4].semilogy(ps[m],e[m],"o-",color=c,lw=2,ms=6)
ax[4].legend(["receptor ideal","cadeia completa"],frameon=False); ax[4].set(title="8. Erro contra potência recebida",xlabel="Potência recebida (dBm)",ylabel="Símbolos errados",ylim=(5e-4,1.3)); ax[4].yaxis.set_major_formatter(FuncFormatter(lambda v,_:f"{100*v:g}%".replace(".",",")))
# erro de cristal
at=decodifica(recebe(z,-60),20,True)[1]; pp=np.arange(0,101,10); r1=[];r2=[]
for p in pp:
    x=[];y=[]
    for sg in(1,-1)*8:
        rr=recebe(z,-88,ppm=sg*p,rng=rng); y.append((decodifica(rr,20)!=S).mean()); x.append(np.mean([espectro(rr,at+m*N,1).argmax()!=S[m] for m in range(20)]))
    r1.append(np.mean(x)); r2.append(np.mean(y))
print("ppm",pp,"sem",np.round(r1,3),"com",np.round(r2,3))
ax[5].plot(pp,100*np.array(r1),"o-",color=LA,lw=2,ms=6); ax[5].plot(pp,100*np.array(r2),"o-",color=AZ,lw=2,ms=6); ax[5].legend(["sem corrigir","corrigindo pelo preâmbulo"],frameon=False,loc="center right",bbox_to_anchor=(1,.5)); ax[5].set(title="9. Por que o preâmbulo é necessário (−88 dBm)",xlabel="Diferença entre os cristais (ppm)",ylabel="Símbolos errados (%)",ylim=(-4,108))
fig.savefig("chirp27_receptor.png",dpi=105,facecolor="white")
