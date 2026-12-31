"""Token sem chefe com marcas de quem falou, contador e reflexao. Tempo em chirps (8 ms)."""
import numpy as np,sys
from multiprocessing import Pool
LD,LR,LJ,GAP,WIN=9,5,6,2,8
class No:
    def __init__(s,i,on,g): s.i=i; s.g=g; s.on=on; s.zera(on)
    def zera(s,t): s.dentro=False; s.ou={}; s.mem={s.i}; s.vis=set(); s.c=0; s.pai=None; s.token=None; s.espera=None; s.pend=[]; s.ult=t; s.lim=t+60+int(s.g.integers(60)); s.join=None; s.pula=0; s.jt=None; s.nm=0; s.jan=t; s.fal={}; s.falta={}; s.evita=set(); s.dei=(-999,None)
    def viz(s,t): return {j for j,(q,_) in s.ou.items() if t-q<30*(len(s.mem)+3)}
    def escolhe(s,t):
        if s.pend:
            j=s.pend.pop(0); s.mem.add(j); s.vis.discard(j); return j
        if s.vis>=s.mem: s.vis={s.i}; s.pai=None; s.evita=set()
        for j in s.vis: s.falta[j]=0
        v=[j for j in s.viz(t) if j in s.mem and j not in s.vis and j not in s.evita]
        if v: return min(v,key=lambda j:s.ou[j][1])
        if s.pai is not None and s.pai in s.viz(t) and s.pai not in s.evita: return s.pai
        for j in s.mem-s.vis: s.falta[j]=s.falta.get(j,0)+1
        s.mem={j for j in s.mem if s.falta.get(j,0)<4}; s.vis={s.i}; s.pai=None; s.evita=set()
        v=[j for j in s.viz(t) if j in s.mem and j!=s.i]
        return min(v,key=lambda j:s.ou[j][1]) if v else None
    def age(s,t):   # devolve pacote ou None (canal livre ja verificado para quem precisa)
        if s.join and t>=s.join[0]:
            x=s.join[1]; s.join=None; s.jt=t; return dict(k="J",de=s.i,para=x,L=LJ)
        if s.token is not None and t>=s.token:
            s.token=None; novo=s.i not in s.vis; s.vis.add(s.i); return s.fala(t,LD if novo else LR,novo)
        if s.espera and t>=s.espera[0]:
            _,j,n=s.espera; s.espera=None
            if n==0: s.c+=2; return s.pac(t,j,LR,False,1)
            s.fal[j]=s.fal.get(j,0)+1; s.evita.add(j)
            if s.fal[j]>=3: s.ou.pop(j,None); s.fal[j]=0
            return s.fala(t,LR,False)     # reflexao / proximo
        if s.dentro and s.token is None and not s.espera and t>=s.lim:
            s.c+=1; s.vis={s.i}; s.pai=None; return s.fala(t,LD,True)
        if not s.dentro and s.join is None and t>=s.lim and t-s.ult>60: s.dentro=True; s.mem={s.i}; s.vis={s.i}; return s.fala(t,LD,True)
    def fala(s,t,L,dado):
        j=s.escolhe(t); s.c+=1; return s.pac(t,j,L,dado,0)
    def pac(s,t,j,L,dado,n):
        w=s.g.random()<.12 or j is None
        if w: s.jan=t
        fim=t+L+(WIN if w else 0); s.espera=None if j is None else (fim+GAP+(4 if s.mem<=s.viz(t)|{s.i} else 36),j,n); s.lim=t+L+(20+int(s.g.integers(30)) if j is None else 30*(len(s.mem)+2)+int(s.g.integers(40)))
        s.dei=(t+L,j)
        return dict(k="D",rep=n==1,de=s.i,para=j,L=L,vis=set(s.vis),mem=set(s.mem),c=s.c,w=w,dado=dado)
    def ouve(s,t,p):
        d=p["de"]
        if p["k"]=="J":
            if p["para"]==s.i and s.dentro and d not in s.pend: s.pend.append(d); s.ou[d]=(t,-1); 
            if s.dentro and len(s.mem)==1 and s.pend: s.token=t+GAP; s.vis={s.i}
            return
        s.jan=t if p["w"] else s.jan
        s.fal[d]=0; s.ult=t; s.ou[d]=(t,t if p["dado"] else s.ou.get(d,(0,-1))[1])
        if s.espera and p["c"]>s.c: s.espera=None
        meu=p["para"]==s.i
        if not s.dentro:
            if meu and p["c"]>s.c: s.dentro=True; s.jt=None
            else:
                s.c=p["c"]
                if s.jt is not None:
                    if d==s.jp: s.nm+=1
                    if s.nm>=2 or t-s.jt>150: s.jt=None; s.pula=int(s.g.integers(0,4))
                elif p["w"]:
                    if s.pula: s.pula-=1
                    else: s.join=(t+1,d); s.jp=d; s.nm=0
                return
        elif s.i not in p["mem"]:     # outra rede, ou me tiraram
            if (len(p["mem"]),d)>=(len(s.mem-{s.i}) if len(s.mem)>1 else 0,-1): s.zera(t); s.ult=t; s.c=p["c"]; s.ou[d]=(t,t)
            return
        if p["rep"] and meu and s.dei[1] not in(None,d) and t-s.dei[0]<60: return   # ja passei para outro
        if p["c"]<=s.c: return
        s.c=p["c"]; s.mem=set(p["mem"]); s.vis=set(p["vis"]); s.lim=t+30*(len(s.mem)+2)+int(s.g.integers(40)); s.token=None; s.evita-={d}
        if meu:
            if s.i not in s.vis: s.pai=d; s.evita=set()
            s.token=t+GAP+(WIN if p["w"] else 0)
def sim(H,seed,T=9000,perda=.02,ev=None,sem=False):
    g=np.random.default_rng(seed); N=len(H); n=[No(i,int(g.integers(0,120)),np.random.default_rng([seed,i])) for i in range(N)]; ar=[]; log=[]; ate=[-9]*N; morto={}
    for t in range(T):
        if ev:
            for q,i,a in ev:
                if t==q:
                    if a=="off": morto[i]=1
                    else: morto.pop(i,None); n[i].on=t; n[i].zera(t)
        for p in [p for p in ar if p["t"]+p["L"]==t]:
            ar.remove(p); rec=[]
            for k in n:
                i=k.i
                if i==p["de"] or i in morto or t<k.on or not H[i][p["de"]] or ate[i]>p["t"]: continue
                if any(H[i][q] for q in p["choca"] if q!=i): p["col"]=True; continue
                if g.random()>perda: k.ouve(t,p); rec.append(i)
            p["rec"]=rec
        for k in n:
            i=k.i
            if i in morto or t<k.on or ate[i]>t: continue
            ocup=[p for p in ar if H[i][p["de"]] and p["t"]<t]
            if ocup:
                if k.token is not None or k.espera or k.join or True:
                    if k.token is not None and k.token<=t+1: k.token=t+2
                    if k.espera and k.espera[0]<=t+1: k.espera=(t+3,)+k.espera[1:]
                    if k.join and k.join[0]<=t: k.join=None
                    if k.lim<=t: k.lim=t+10
                continue
            p=k.age(t)
            if p: p.update(t=t,choca=set(),col=False); [ (p["choca"].add(q["de"]),q["choca"].add(i)) for q in ar]; ar.append(p); log.append(p); ate[i]=t+p["L"]
    return log
def med(a):
    H,seed,ev,t0,vivos,T=a; log=sim(H,seed,T,ev=ev); D=[p for p in log if p["k"]=="D" and p["dado"]]
    # estavel: primeiro instante em que todos vivos falaram dentro de uma janela de 10 pacotes por no
    f=None; jan=100*len(vivos)
    ts={i:[p["t"] for p in D if p["de"]==i] for i in vivos}
    for t in range(t0,T-600,10):
        if all(any(t<=x<t+jan for x in ts[i]) for i in vivos): f=min(t for t in [max(min(x for x in ts[i] if x>=t) for i in vivos)]); break
    if f is None: return [np.nan]*4
    volta=[b-a_ for i in vivos for a_,b in zip(ts[i],ts[i][1:]) if a_>f]; dep=[p for p in log if p["t"]>f and p["k"]=="D"]
    return [(f-t0)*8e-3,np.median(volta)*8,max(volta)*8e-3,np.mean([p["col"] for p in dep])*100]
if __name__=="__main__":
    F=[[1]*3]*3; S=[[1,1,1],[1,1,0],[1,0,1]]; L=[[1,1,0,0],[1,1,1,0],[0,1,1,1],[0,0,1,1]]; F4=[[1]*4]*4; F2=[[1]*2]*2
    with Pool(1) as P:
        for nome,H,ev,t0,v in (("2 todos",F2,None,0,[0,1]),("3 todos",F,None,0,[0,1,2]),("Alice no meio",S,None,0,[0,1,2]),("4 todos",F4,None,0,[0,1,2,3]),("4 em fila",L,None,0,[0,1,2,3]),("3, Clara desliga",F,[(3000,2,"off")],3000,[0,1]),("3, Clara volta",F,[(3000,2,"off"),(3400,2,"on")],3400,[0,1,2])):
            r=np.array(P.map(med,[(H,s,ev,t0,v,9000) for s in range(200)])); ok=np.isfinite(r[:,0]); q=lambda k,p:np.nanpercentile(r[:,k],p)
            print(f"{nome}: formou {ok.sum()}/200, tempo mediana {q(0,50):.1f} p95 {q(0,95):.1f} max {q(0,100):.1f} s | volta {q(1,50):.0f} ms | maior buraco mediana {q(2,50):.2f} max {q(2,100):.2f} s | colisoes {np.nanmean(r[:,3]):.2f}%",flush=True)
