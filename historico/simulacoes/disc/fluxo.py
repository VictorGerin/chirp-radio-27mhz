import numpy as np, zlib, sys, time
from scipy.signal import firwin, oaconvolve
N=128; OS=4; NP=40; ND=35; F0=27e6; BW=16e3
n=np.arange(N); DC=np.exp(-2j*np.pi*(-.5*n+n*n/(2*N))); LP=firwin(97,.6/(OS/2)*1.0,window="hamming")   # +-0,6 BW
def crc5(d): c=zlib.crc32(d.astype(np.uint8).tobytes()); return np.array([(c>>(7*i))&127 for i in range(5)])
def pacote(rng): d=rng.integers(0,128,ND); return np.concatenate([d,crc5(d)])
def crc_ok(s): return np.array_equal(crc5(s[:ND]),s[ND:])
class Fluxo:   # sinal do transmissor visto pelo receptor, tempo em amostras de 16 kHz
    def __init__(s,snr,rng,ppm=None,t0=None,var=.5):
        s.rng=rng; s.ppm=rng.uniform(-50,50) if ppm is None else ppm; s.t0=rng.uniform(0,N*NP) if t0 is None else t0; s.sg=np.sqrt(OS*10**(-snr/10)/2); s.var=var; s.sym=np.zeros(0,int); s.i=0; s.buf=np.zeros(0,complex); s.b0=0; s.ph=0.; s.cauda=np.zeros(len(LP)-1,complex); s.up=s.t0
    def mais(s,M=2**19):
        k=np.arange(s.i,s.i+M); t=k/OS; dp=(s.ppm+s.var*np.sin(2*np.pi*t/BW/60))*1e-6         # deriva lenta de +-0,5 ppm por minuto
        du=(1+dp)/OS; u=s.up+np.cumsum(du); s.up=u[-1]; fo=dp*F0/BW/OS; ph=s.ph+np.cumsum(fo); s.ph=ph[-1]%1
        q=(u//N).astype(int); need=q[-1]//NP+2
        while len(s.sym)//NP<need: s.sym=np.concatenate([s.sym]+[pacote(s.rng) for _ in range(200)])
        w=u-q*N; a=s.sym[q]; x=np.exp(2j*np.pi*((a/N-.5)*w+w*w/(2*N)-np.maximum(w-(N-a),0)+ph))+s.sg*(s.rng.standard_normal(M)+1j*s.rng.standard_normal(M))
        y=np.concatenate([s.cauda,x]); s.cauda=x[-(len(LP)-1):]; s.buf=np.concatenate([s.buf[-40000:],oaconvolve(y,LP,"valid")]); s.i+=M; s.b0=s.i-len(s.buf)
    def jan(s,T):  # janela de 128 amostras comecando em T (interpolacao linear a 4x)
        while (T+N+4)*OS>=s.i-2: s.mais()
        p=(T+n)*OS-s.b0; i=p.astype(int); f=p-i; return s.buf[i]*(1-f)+s.buf[i+1]*f
def esp(z,f): return np.fft.fft(z*DC*np.exp(-2j*np.pi*f*n/N))
def aquisita(F,T0,K=24):
    m=lambda T,f:np.mean([np.max(abs(esp(F.jan(T0+T+k*N),f))**2) for k in range(K)])
    c=np.arange(0,N,8.); a=np.array([m(T,0.) for T in c]); T=c[a.argmax()]
    for passo,vao in((2.,8),(1/4,2)):
        g=np.arange(T-vao,T+vao+.01,passo); b=np.array([max(m(x,f) for f in(0,.5)) for x in g]); T=g[b.argmax()]
    fs=np.arange(-.5,.5,.125); f=fs[np.argmax([m(T,q) for q in fs])]
    return T0+T,f,(c,a)
class Rx:
    def __init__(s,F,T0=0.,rastreia=True): s.F=F; s.ra=rastreia; s.slip=0.; s.T,s.f,s.met=aquisita(F,T0); s.log=[]
    def simb(s):
        z=s.F.jan(s.T); X=esp(z,s.f); P=abs(X); m=int(P.argmax()); d=N
        if s.ra:
            a,b,c=X[m-1],X[m],X[(m+1)%N]; e1=np.clip(((a-c)/(2*b-a-c+1e-9)).real,-.5,.5)
            q=[]
            for h in(-.25,.25): zz=s.F.jan(s.T+h)*DC; q.append(abs(np.vdot(np.exp(2j*np.pi*(m+s.f+h)*n/N),zz))**2)
            e2=(q[1]-q[0])/(q[0]+q[1]); s.f+=.12*e1; s.slip+=.0004*e2; d+=s.slip+.04*e2; s.f+=.0*e2
        s.T+=d; return m
def procura(b):  # acha posicao do pacote e deslocamento so pelo CRC
    for p in range(NP):
        for k in range(N):
            if crc_ok((b[p:p+NP]-k)%N): return p,k
    return None
def roda(snr,npac,seed,rastreia=True,ppm=None,conserta=True):
    rng=np.random.default_rng(seed); F=Fluxo(snr,rng,ppm); r=Rx(F,rastreia=rastreia); b=[]; tent=0
    while True:
        b=np.array([r.simb() for _ in range(2*NP-1)]); g=procura(b); tent+=1
        if g or tent>=6: break
        if tent%2==0: r=Rx(F,r.T,rastreia)
    t_acq=r.T/BW
    if not g: return dict(ok=np.zeros(npac,bool),acq=False,t=t_acq,ppm=F.ppm)
    p,k=g; fila=list(b[p:]); ok=[]; k0=k; ks=[]; Ts=[]; ruim=0
    while len(ok)<npac:
        while len(fila)<NP: fila.append(r.simb())
        s=np.array(fila[:NP]); fila=fila[NP:]; bom=crc_ok((s-k)%N)
        if not bom and conserta:
            for d in(1,-1,2,-2,3,-3):
                if crc_ok((s-k-d)%N): k+=d; bom=True; break
        ok.append(bom); ks.append(k); Ts.append(r.T)
    return dict(ok=np.array(ok),acq=True,t=t_acq,ppm=F.ppm,k=np.array(ks),T=np.array(Ts),F=F,r=r)
if __name__=="__main__":
    for snr in(10.6,3.6,-1.4):
        for ra in(False,True):
            t=time.time(); o=roda(snr,300,1,ra); print(snr,"rastreia",ra,"acq",o["acq"],"t %.2f"%o["t"],"ppm %.1f"%o["ppm"],"ok",o["ok"].mean(),"primeira falha",int((~o["ok"]).argmax()) if (~o["ok"]).any() else None,"desloc finais",o.get("k",[0])[-1],"%.0fs"%(time.time()-t),flush=True)
