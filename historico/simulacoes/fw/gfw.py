from sim import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#8a8984"})
A,O,S,CZ="#2a78d6","#eb6834","#52514e","#b9b8b2"; L.radio_janela.argtypes=[C.c_void_p,C.c_uint32,C.c_int,C.c_int32]
def circ(nome,seed=1):
    a=np.load(f"/home/claude/t/disc/circ_{nome}.npy"); t=np.arange(0,a[-1,0],1/FS); y=np.interp(t,a[:,0],a[:,1]); r=np.random.default_rng(seed); q=y+np.sqrt(NC**2+NA**2)*r.standard_normal(len(y)); return t,np.round(np.clip(q,0,3.3)/3.3*4095).astype(np.uint16)
for n in("30m","80m"):
    ok=0
    for sd in range(50):
        t,x=circ(n,sd); x=np.r_[x,np.full(1280,x[-2000:].mean().astype(np.uint16))]; o=passa(novo(),x); ok+=any(z[1]==bytes([40]) for z in o)
        if sd==0: print(n,o,"esperado desvio",15*27/ (BW/128))
    print(n,"certos",ok,"/50")
t,x=circ("80m",0); o=passa(novo(),np.r_[x,np.full(1280,2700,np.uint16)]); ini=o[0][5]; R=novo()
# 'inicio' e o ultimo simbolo; o simbolo do dado (48 no ar = 40) esta 2 antes
w=ini-2*640; L.radio_adc(C.byref(R),x[:(w+700)*8].copy(),(w+700)*8); corr=int(o[0][2]*65536); L.radio_janela(C.byref(R),w,1,corr)
# I e Q antes do chirp inverso: refaz a etapa 1+2 sobre a memoria do C
re=np.array(R.re,float); im=np.array(R.im,float); import re as rx
fm=[int(v) for v in rx.search(r"fir_meio\[\d+\] = \{(.*?)\}",open("tabelas.h").read(),rx.S)[1].split(",")]; h=np.array(fm+fm[-2::-1])/4096/65536*1e3
I=np.array([re[(w+5*i-22)%2048:][:45]@h for i in range(128)]); Q=np.array([im[(w+5*i-22)%2048:][:45]@h for i in range(128)])
L.fft128(R.x,R.y); b=np.hypot(np.array(R.x),np.array(R.y))/65536/128*1e3; print("pico",b.argmax(),b.max())
f=plt.figure(figsize=(13,15)); g=f.add_gridspec(4,2,hspace=.55,wspace=.2,height_ratios=[1,1,1,1.05])
a=f.add_subplot(g[0,:]); tt=t*1e3; a.plot(tt[::2],x[::2]*3.3/4096,color=A,lw=.35); a.set(xlim=(0,tt[-1]),ylabel="Volts",xlabel="Tempo, em milissegundos"); a.set_title("1. O que o ADC lê: saída do circuito simulado a 80 m, com ruído (não dá para ver o sinal a olho)",loc="left",weight="bold"); m=np.median(x)*3.3/4096; a.set_ylim(m-.12,m+.17)
T1=TS*1e3
for q,n in enumerate(("sobe","sobe","desce","tamanho","dado: 40","CRC","CRC")): a.axvline(1.2+q*T1,color=S,lw=.8,ls=":"); a.text(1.2+(q+.5)*T1,m+.13,n,ha="center",color=S)
a=f.add_subplot(g[1,:]); tn=np.arange(128)/BW*1e3; a.plot(tn,I,color=A,lw=1.6,label="I"); a.plot(tn,Q,color=O,lw=1.6,label="Q"); a.set(xlim=(0,7.96),ylabel="Milivolts",xlabel="Tempo, em milissegundos"); a.set_ylim(-1.15*abs(np.r_[I,Q]).max(),1.5*abs(np.r_[I,Q]).max()); a.set_title("2. I e Q do símbolo de dado, depois dos dois filtros, já em volts",loc="left",weight="bold"); a.legend(frameon=False,ncol=2,loc="upper right"); a.grid(axis="y",color="#e4e3de",lw=.8)
a=f.add_subplot(g[2,:]); a.bar(range(128),b,width=.8,color=[A if k==48 else CZ for k in range(128)]); a.set(xlim=(-1,128),ylim=(0,b.max()*1.2),xticks=range(0,128,16),ylabel="Milivolts",xlabel="Posição na FFT feita pelo código C"); a.text(50,b.max()*.95,"posição 48, que no código Gray vale 40",color=S); a.set_title("3. A FFT em ponto fixo",loc="left",weight="bold"); a.grid(axis="y",color="#e4e3de",lw=.8); a.set_axisbelow(True)
a=f.add_subplot(g[3,0]); d=json.load(open("perda.json")); a.plot([int(k) for k in d],list(d.values()),color=A,lw=2.4,marker="o"); a.set(xlim=(20,255),ylim=(-2,102),xlabel="Distância em campo aberto, em metros",ylabel="Pacotes perdidos, em %"); a.set_title("4. Pacotes perdidos por distância",loc="left",weight="bold"); a.grid(color="#e4e3de",lw=.8)
a=f.add_subplot(g[3,1]); nm=["Procurando","Confirmando","Recebendo"]; v=[47,47,26]; a.barh(nm[::-1],v[::-1],color=A,height=.55); [a.text(q+1.5,2-i,f"{q}%",va="center",color=S) for i,q in enumerate(v)]; a.set(xlim=(0,100),xlabel="Uso estimado do STM32F1 a 72 MHz, em %"); a.set_title("5. Quanto do processador ele usa",loc="left",weight="bold")
f.savefig("/home/claude/t/grafico_codigo_c.png",dpi=95,facecolor="white",bbox_inches="tight",pad_inches=.3)
x=circ("80m",0)[1]; np.r_[x,np.full(1280,2700,np.uint16)].astype("<u2").tofile("amostras_80m.bin")
