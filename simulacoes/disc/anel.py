"""Rede sem chefe: M vagas por volta; tique = 1/4 de chirp (2 ms). Cada no so sabe o que ouviu."""
import numpy as np
from multiprocessing import Pool
S=40; TX=36
class No:
    def __init__(s,i,t0,M,rng): s.i=i; s.M=M; s.F=S*M; s.r=rng; s.on=t0; s.liga(t0)
    def liga(s,t): s.off=t%s.F; s.slot=None; s.ou={}; s.ref=None; s.tref=-10**9; s.conf=-10**9; s.t1=None; s.busca(t,primeiro=True)
    def busca(s,t,primeiro=False): s.slot=None; s.ate=t+s.F+int(s.r.integers(0,(2 if primeiro else 2)*s.F)); s.t1=None
    def livre(s,t): oc={v[1] for v in s.ou.values() if t-v[0]<2.2*s.F}; l=[q for q in range(s.M) if q not in oc]; return int(s.r.choice(l)) if l else None
    def quer(s,t):
        if t<s.on: return False
        if s.slot is None:
            if t>=s.ate:
                s.slot=s.livre(t); s.t1=None
                if s.slot is None: s.ate=t+s.F
            return False
        if s.t1 is not None and t-max(s.conf,s.t1)>2.3*s.F: s.busca(t); return False
        if (t-s.off)%s.F==s.slot*S:
            if s.t1 is None: s.t1=t
            return True
        return False
    def lista(s,t): return {k for k,v in s.ou.items() if t-v[0]<1.3*s.F}
    def ouve(s,t0,t,j,slot,lst):
        s.ou[j]=(t,slot)
        if s.i in lst: s.conf=t
        if s.ref is None or t-s.tref>5*s.F: s.ref=s.i if s.slot is not None and s.conf>t-3*s.F else 99
        if j<=s.ref and j<s.i or s.ref==99:
            s.ref=j; s.tref=t; s.off=(t0-slot*S)%s.F
        if s.slot==slot: s.slot=s.livre(t); s.t1=None
def sim(a):
    N,M,seed,perda,T,ev=a; g=np.random.default_rng(seed); ids=list(range(N)); n=[No(i,int(g.integers(0,3*S*M)),M,g) for i in ids]; ar=[]; log=[]; fala=[-99]*N; ok=np.zeros((T,),bool); col=[]
    for t in range(T):
        if ev and t==ev: n[N-1].on=t; n[N-1].liga(t)
        for k in n:
            if t>=fala[k.i]+TX and k.quer(t): ar.append(dict(t=t,i=k.i,s=k.slot,l=k.lista(t),ruim=False)); fala[k.i]=t; log.append(ar[-1])
        viv=[p for p in ar if p["t"]+TX>t]
        if len(viv)>1:
            for p in viv: p["ruim"]=True
        for p in [p for p in ar if p["t"]+TX==t+1]:
            if not p["ruim"]:
                for k in n:
                    if k.i!=p["i"] and t>=k.on and fala[k.i]+TX<p["t"]+1 and g.random()>perda: k.ouve(p["t"],t,p["i"],p["s"],p["l"])
        ar=viv
        ok[t]=all(k.slot is not None and k.conf>t-1.6*k.F for k in n) and len({k.slot for k in n})==N
    return ok,[(p["t"],p["i"],p["ruim"]) for p in log],max(k.on if not ev else ev for k in n)
def med(a):
    ok,log,t0=sim(a); w=np.flatnonzero(ok[t0:]); c=[p for p in log if len(w) and p[0]>t0+w[0]+2*S*a[1]]
    return (w[0]*2e-3 if len(w) else np.nan), sum(p[2] for p in c),len(c)
if __name__=="__main__":
    with Pool(2) as P:
        for N,M in((2,2),(2,3),(2,4),(3,4),(4,4),(4,5),(6,7)):
            for perda in(0,.02):
                r=np.array(P.map(med,[(N,M,s,perda,15000,0) for s in range(300)],chunksize=10)); x=r[:,0]
                print(N,"modulos",M,"vagas perda",perda,"| achou",np.isfinite(x).sum(),"/300 mediana %.1f s p95 %.1f max %.1f"%tuple(np.nanpercentile(x,[50,95,100])),"| colisoes depois %d de %d"%(r[:,1].sum(),r[:,2].sum()),flush=True)
        r=np.array(P.map(med,[(4,5,s,.02,15000,6000) for s in range(300)])); print("religa 1 de 4: mediana %.1f p95 %.1f max %.1f"%tuple(np.nanpercentile(r[:,0],[50,95,100])),"col",r[:,1].sum(),r[:,2].sum())
