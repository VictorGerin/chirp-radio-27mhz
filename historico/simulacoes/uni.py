"""Projeto unificado: capacitores de 100 pF (em serie/paralelo), trimmers 5-30 pF, indutores de 0,22 uH."""
from clas import *; import clas
LX=.22e-6; W=2*np.pi*FC; Lc0=13.25e-6
def tx(t,ci=100e-12/3,cs=100e-12,at=(120.,47.),lp=(100e-12,200e-12,100e-12),nl=1):
    r=[("R",1,2,10.),("C",2,3,ci),("L",3,0,LX),("C",3,0,cs+t[0]),("C",3,4,t[2]),("L",4,0,LX),("C",4,0,cs+t[1]),("C",4,5,ci),("R",5,0,at[0]),("R",5,6,at[1]),("R",6,0,at[0]),("C",6,0,lp[0]),("L",6,7,nl*LX),("C",7,0,lp[1]),("L",7,8,nl*LX),("C",8,0,lp[2])]; return r
def Hu(f,t,Z=50.,CS=0,**k): return rede(f,tx(t,**k)+([("C",8,0,CS)] if CS else []),8,RO,Z,1,8)
f0=np.array([FC]); K=.01736/(abs(rede(f0,[("R",1,2,10.)]+bpf(2,5,3,4,CI,CC,*CT)+[("R",5,0,82.),("R",5,6,120.),("R",6,0,82.)]+[(a,b+5 if b else 0,c_+5 if c_ else 0,v) for a,b,c_,v in lpf(1,2,3)],8,RO,50.,1,8)[0])**2/50)
fh=np.array([9.028,FC/1e6,45.14,63.2,81.25])*1e6; amp=np.array([1/1,1/3,1/5,1/7,1/9])
def otm(**k):
    b=None
    for a in(8,15,22):
        r=minimize(lambda x:-abs(Hu(f0,np.clip(x,5,30)*1e-12,**k)[0]),(a,a,8),method="Nelder-Mead",options=dict(maxiter=600)); b=r if b is None or r.fun<b.fun else b
    return np.clip(b.x,5,30)*1e-12
for nome,k in {"LPF 0,22":{}, "LPF 2x0,22":dict(nl=2),"LPF 2x0,22 C 100/100/100":dict(nl=2,lp=(1e-10,1e-10,1e-10)),"ci 25p":dict(ci=25e-12),"ci 50p":dict(ci=50e-12)}.items():
    t=otm(**k); h=abs(Hu(fh,t,**k)); g=np.arange(20e6,35e6,2e4); q=20*np.log10(abs(Hu(g,t,**k))); z_=g[q>q.max()-3]; e=20*np.log10(h*amp/(h[1]*amp[1])); print(nome,"trim",(t*1e12).round(1),"P50 mW %.4f"%(h[1]**2/50*K),"banda",z_[0]/1e6,z_[-1]/1e6,"harm 9,45,63,81 dB",e[[0,2,3,4]].round(0))
# base com antena curta
Rc=W*Lc0/200
def base(t,CS,L,f=np.array([FC-62.5e3,FC,FC+62.5e3]),**k):
    Z=Rc+1j*2*np.pi*f*L+3.74-1j*2231.7*FC/f; return abs(Hu(f,t,Z,CS,**k)/Z)**2*3.74*K
for k in({},dict(nl=2)):
    t=otm(**k)
    for CS in(0,100e-12,200e-12):
        b=max((base(t,CS,L,**k)[1],L) for L in np.arange(12.5e-6,14e-6,.01e-6)); print("base",k,"Cp",CS*1e12,"mW %.4f L %.2f"%(b[0],b[1]*1e6),base(t,CS,b[1],**k).round(4))
# receptor: tanques de 0,44 uH, 50 pF + trimmer, acoplamento por trimmer (5 pF)
def rx(x,Z,f,sh=50e-12): return rede(f,[("L",1,0,2*LX),("C",1,0,sh+x[0]),("C",1,2,x[2]),("L",2,0,2*LX),("C",2,0,sh+x[1]+3e-12)],2,Z,1500.)
for nome,Z,ant in(("carrinho 20 cm",11.9-4012j,.24),("carrinho 30 cm",17-3302j,.30)):
    r=min((minimize(lambda x:-abs(rx(np.clip(x,5,30)*1e-12,Z,f0)[0]),(a,a,6),method="Nelder-Mead") for a in(12,18,24)),key=lambda r:r.fun); x=np.clip(r.x,5,30); print("RX",nome,"trim",x.round(1),"H %.2f (antes %.2f)"%(-r.fun,ant),"canal dB",(20*np.log10(abs(rx(x*1e-12,Z,np.array([FC-62.5e3,FC+62.5e3])))/-r.fun)).round(1),"imagem 5,68 e 10,7 dB",(20*np.log10(abs(rx(x*1e-12,Z.real+1j*Z.imag*FC/np.array([5.684e6,10.7e6]),np.array([5.684e6,10.7e6])))/-r.fun)).round(0))
# capacitor de retencao e ganho: erro a -91 dBm
rng=np.random.default_rng(4); c.AT=[("R",5,0,82.),("R",5,6,120.),("R",6,0,82.)]; S=rng.integers(0,N,20); z=fasor(transmite(pino(S)))
for CH_,pol in((1e-9,(338e3,447e3)),(1e-9,(435e3,339e3)),(300e-12,(435e3,339e3)),(200e-12,(435e3,339e3)),(100e-12,(435e3,339e3))):
    clas.CHs=CH_; clas.POL=pol if pol[0]<400e3 else (pol[0],)
    e=[np.mean([(decodifica(bb(recebec(z,p,TE,ppm_lo=rng.uniform(-30,30),rng=rng)),20)!=S).mean() for _ in range(80)]) for p in(-90,-92)]; print("retencao",CH_*1e12,"pF polos",clas.POL,"erro -90/-92:",np.round(e,4))
