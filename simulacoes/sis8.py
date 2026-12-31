"""Sistema completo com o receptor rx8 (circuito) e transmissor/decodificador de cadeia27."""
import numpy as np, rx8, cadeia27 as c
from rx8 import *
from cadeia27 import fasor,transmite,pino,decodifica,FB,F0,KT,N,VREF,FAD,BW
from scipy.signal import lfilter
c.DF=30e3
CFG={}
def usa(NP):
    if NP==8: rx8.RF1=47e3; g=(3.3e3,4.7e3); wi=np.cos(np.pi*3*np.arange(8)/4); wq=np.sin(np.pi*3*np.arange(8)/4); Ch=1.5e-9; A2=(4.7e3,100e3,8.2e-12); cf=18e-12
    else:
        rx8.RF1=100e3; g=(2.2e3,2.2e3); wi=np.array([1,0,-1,0,0,0,0,0.]); wq=np.array([0,-1,0,1,0,0,0,0.]); Ch=3.3e-9; A2=(3.3e3,100e3,8.2e-12); cf=8.2e-12
    f=lambda w:np.where(abs(w)>.9,1/g[0],np.where(abs(w)>.1,1/g[1],0))
    rx8.WI,rx8.WQ,rx8.GI,rx8.GQ=wi,wq,f(wi),f(wq); rx8.SM=soma()
    NG=1+rx8.RF1*rx8.GI[wi<0].sum(); Rp=1/(rx8.GI[wi>0].sum()+1/rx8.RF1); en=np.sqrt((8.7e-9)**2+2*4*1.38e-23*290*Rp)*NG
    G2=A2[1]/A2[0]; e2=np.sqrt((8.7e-9*(1+1/G2))**2+4*1.38e-23*290*A2[0])
    return dict(NP=NP,Ch=Ch,SM=rx8.SM.copy(),en=np.hypot(en,e2),G2=G2,polos=(1/(2*np.pi*rx8.RF1*cf),GBW/NG,1/(2*np.pi*A2[1]*A2[2]),GBW/(1+G2)),NG=NG)
def mapa(cfg,p,sq,ordem,f):
    """como volta(), mas tambem devolve a media dos capacitores na volta (o que o amplificador enxerga)"""
    inv={x:i for i,x in enumerate(ordem)}; M=np.eye(16); S=np.zeros((16,16)); ca={}
    for d,on in sq:
        on=tuple(sorted(inv[o] for o in on)); k=(round(d,14),on)
        if k not in ca:
            K=np.zeros((32,32)); K[:16,:16]=cont(on,f,p); K[:16,16:]=np.eye(16); E=expm(K*d); ca[k]=(E[:16,:16],E[:16,16:])
        A,I=ca[k]; S=S+I@M; M=A@M
    S=S/sum(d for d,_ in sq); r=lambda X:(X[:14,:14],X[:14,14]-1j*X[:14,15]); return r(M),r(S)
def conv(cfg,p,sq,o,frf,k=3):
    """ganho ate a saida de A1 para um tom em frf; IF = frf - k*FL. devolve |z=I+jQ| nos dois sinais, por volt em aberto"""
    (A,B),(Am,Bm)=mapa(cfg,p,sq,o,frf); lam=np.exp(2j*np.pi*frf/FL); X=np.linalg.solve(lam*np.eye(14)-A,B); V=(Am@X+Bm)[6:]; s=cfg["SM"]@V; return (s[0]-1j*s[1])/2,(s[0]+1j*s[1])/2,V
def pol(cfg,f): return np.prod([1/(1+1j*f/q) for q in cfg["polos"]],axis=0)
def seq4(): return [(2*TK,(q,)) for q in range(4)],list(range(4))+[4,5,6,7]
def afina(cfg,sq,o,ci=18e-12,cc=3.3e-12,co=18e-12):
    g=lambda x:-abs(conv(cfg,(x[0]*1e-12,x[1]*1e-12,ci,cc,co,cfg["Ch"],6.),sq,o,27.03e6)[0]); r=min((minimize(g,(53,b),method="Nelder-Mead",options=dict(maxiter=90)) for b in(46,55)),key=lambda r:r.fun); return (r.x[0]*1e-12,r.x[1]*1e-12,ci,cc,co,cfg["Ch"],6.),-r.fun
def recebe8(z,PdBm,cfg,p,sq,o,ppm=0.,rng=None,FadB=37.,jit=300e-12,cru=False):
    pw=(abs(z)**2)[abs(z)>.3*abs(z).max()].mean()/100; z=z*np.sqrt(1e-3*10**(PdBm/10)/pw); n=len(z)
    if rng is not None: z=z+np.sqrt(KT*10**(FadB/10)*FB*50)*(rng.normal(size=n)+1j*rng.normal(size=n))
    fl=FL*(1+ppm*1e-6); T=1/fl; nc=int((n-2)/FB*fl); tc=np.arange(nc)*T; ix=tc*FB; i=ix.astype(int); a=ix-i
    u=2*(z[i]*(1-a)+z[i+1]*a)*np.exp(2j*np.pi*(F0*tc))
    if rng is not None: u=u*np.exp(2j*np.pi*27e6*jit*1j*0+1j*2*np.pi*27e6*jit*rng.normal(size=nc))
    (A,B),(Am,Bm)=mapa(cfg,p,sq,o,27.03e6); lam,E=np.linalg.eig(A); Ei=np.linalg.inv(E); br,bi=Ei@B.real,Ei@B.imag; C=cfg["SM"]@Am[6:]@E; D=cfg["SM"]@Bm[6:]; y=[np.real(D[0]*u),np.real(D[1]*u)]
    for k in range(14):
        if abs(C[:,k]).max()*max(abs(br[k]),abs(bi[k]))<1e-9: continue
        m=lfilter([0,1],[1,-lam[k]],br[k]*u.real-bi[k]*u.imag); y=[y[q]+np.real(C[q,k]*m) for q in(0,1)]
    out=[]; ta=np.arange(int(nc*T*FAD)-3)/FAD; ja=(ta/T).astype(int); lsb=VREF/4096
    for s in y:
        if rng is not None: s=s+rng.normal(size=nc)*cfg["en"]*np.sqrt(fl/2)
        for f in cfg["polos"]: b=1-np.exp(-2*np.pi*f*T); s=lfilter([b],[1,b-1],s)
        s=s[ja]*cfg["G2"]
        if not cru: s=np.clip(np.round((s+VREF/2)/lsb+(rng.normal(size=len(s)) if rng is not None else 0)),0,4095)*lsb-VREF/2
        out.append(s)
    return (out[0]-1j*out[1])*np.exp(-2j*np.pi*30e3*ta) if not cru else np.array(out)
if __name__=="__main__":
    rng=np.random.default_rng(2); S=rng.integers(0,N,20); z=fasor(transmite(pino(S)))
    r4=usa(4); s4=seq4(); p4,g4=afina(r4,*s4); print("4 pos: trim",np.round(np.array(p4[:2])*1e12,1),"ganho A1/Voc",round(g4,2),"NG",r4["NG"],"polos k",np.round(np.array(r4["polos"])/1e3),"en nV",r4["en"]*1e9)
    casos={}
    r=recebe8(z,-60,r4,p4,*s4,rng=rng); print(" teste:",(decodifica(r,20)==S).sum(),(decodifica(r.conj(),20)==S).sum())
    res={p:[np.mean([(decodifica(recebe8(z,p,r4,p4,*s4,ppm=rng.uniform(-50,50),rng=rng),20)!=S).mean() for _ in range(60)])] for p in(-88,-90,-91,-92,-93,-94)}
    r8=usa(8); s8=seq("ideal"); p8,g8=afina(r8,*s8); print("8 pos: trim",np.round(np.array(p8[:2])*1e12,1),"ganho",round(g8,2),"NG",r8["NG"],"polos k",np.round(np.array(r8["polos"])/1e3),"en nV",r8["en"]*1e9)
    r=recebe8(z,-60,r8,p8,*s8,rng=rng); print(" teste:",(decodifica(r,20)==S).sum(),(decodifica(r.conj(),20)==S).sum())
    print("caps",abs(conv(r8,p8,*s8,27.03e6)[2]).round(3),"imagem dB",20*np.log10(abs(conv(r8,p8,*s8,27.03e6)[1])/g8))
    for nome,a in(("skew 0,5/1 ns",(.5e-9,.5e-9,1e-9)),("vao morto 1 ns",(.5e-9,1e-9,0.)),("skew 2/2 ns",(2e-9,2e-9,2e-9)),("skew -2/3 ns",(-2e-9,3e-9,1e-9))):
        for m in("gray","binario"): q=seq(m,*[x%(8*TK) for x in a]) if min(a)>=0 else seq(m,a[0],a[1],a[2]); d,im,_=conv(r8,p8,*q,27.03e6); print(f"  {m:8s}{nome:16s} ganho {20*np.log10(abs(d)/g8):6.1f} dB  imagem {20*np.log10(abs(im)/abs(d)):6.1f} dB"); casos[m,nome]=q
    for p in res: 
        for q in(s8,casos["gray","skew 0,5/1 ns"],casos["binario","skew 2/2 ns"]): res[p].append(np.mean([(decodifica(recebe8(z,p,r8,p8,*q,ppm=rng.uniform(-50,50),rng=rng),20)!=S).mean() for _ in range(60)]))
        print(p,"4 pos | 8 ideal | 8 gray 0,5/1 | 8 bin 2 ns:",np.round(res[p],4))
