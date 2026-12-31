"""Alice, Bob e Clara: cada um com o circuito completo e o sinal do timer real. RF dos outros entra pela antena."""
import sys; sys.path.insert(0,'disc'); from pix import net; import subprocess,os,numpy as np
from multiprocessing import Pool
P="6.283185307179586"; TS=8e-3; B=16e3; MU=2e6
PPM=dict(A=0.,B=12.,C=-10.)
def emf(d): return .56e-3*(3/d)**2          # V de pico na antena (modelo de casa)
DIST={"AB":5,"AC":15,"BC":12}
AG=dict(A=[(.6e-3,40)],C=[(9.6e-3,0),(17.6e-3,0)],B=[(26.6e-3,20)])  # inicio, simbolo
def dist(a,b): return DIST["".join(sorted(a+b))]
def fase(s,t): u0=s*125; tw=(B-u0)/MU; return 84e3*t+u0*t+MU/2*t*t-B/2*t-B*np.maximum(t-tw,0)
def lofile(fn,ag,ppm,T):
    tk=1/72e6/(1+ppm*1e-6); t=0.; L=[]; k=0; q=0; base=0.
    ag=sorted(ag)
    while t<T:
        n=8
        while k<len(ag) and t>=ag[k][0]+TS: k+=1; q=0
        if k<len(ag) and t>=ag[k][0] and 8*fase(ag[k][1],t-ag[k][0])>=q+.5: n=5; q+=1
        h=(4 if n==8 else 2.5)*tk; L+=[(t,0),(t+5e-9,3.3),(t+h,3.3),(t+h+5e-9,0)]; t+=n*tk
    np.savetxt(fn,np.array(L),fmt="%.11e")
def rf(lst):  # lst: (E, ppm, t0, simbolo)
    o=[]
    for E,ppm,t0,s in lst:
        u0=s*125; tw=(B-u0)/MU; x=f"(time-{t0:.9g})"; f=27e6*(1+ppm*1e-6)
        o.append(f"{E:.4g}*(u({x})-u({x}-{TS}))*sin({P}*({f:.3f}*time+{84e3+u0-B/2:.9g}*{x}+{MU/2:.9g}*{x}*{x}-{B:.9g}*max({x}-{tw:.9g},0)))")
    return "+".join(o) or "0"
def run(k):
    n,ag,ppm,lst,T=k; lo=f"disc/lo_{n}.txt"; lofile(lo,ag,ppm,T+1e-4); s=net(C=150e-12); i=s.index("VLO"); j=s.index("\n",i)
    s=s[:i]+f'ALO %v([lx]) fsrc\n.model fsrc filesource(file="{lo}" amploffset=[0] amplscale=[1] timeoffset=0 timescale=1 timerelative=false amplstep=false)'+s[j:]
    s=s.replace("VRF rf 0 dc 0 ac 1 sin(0 0.0003 27084000.0)","BRF rf 0 V="+rf(lst)); assert "BRF" in s
    p=f"disc/tri_{n}"; os.path.exists(p+".txt") and os.remove(p+".txt")
    open(p+".cir","w").write(s+f".save v(o2)\n.option reltol=1e-4 method=trap\n.tran 100n {T} 0 1.5n uic\n.control\nrun\nlinearize v(o2)\nwrdata {p}.txt v(o2)\n.endc\n.end\n")
    r=subprocess.run(["ngspice","-b",p+".cir"],capture_output=True,text=True)
    try: a=np.loadtxt(p+".txt")
    except Exception as x: return n,(r.stdout+r.stderr)[-400:]
    np.save(p+".npy",a[:,:2]); os.remove(p+".txt"); os.remove(lo); return n,a.shape
def casos():
    J=[]
    for a,e1,e2 in(("igual",1e-4,1e-4),("metade",1e-4,.5e-4),("quarto",1e-4,.25e-4)): J.append(("col_"+a,[],0.,[(e1,12.,.6e-3,40),(e2,-10.,.6e-3-3e-3,90),(e2,-10.,.6e-3+5e-3,90)],9e-3))
    J+=[(f"perto_{e}",[],0.,[(e*1e-3,12.,.6e-3,40)],9e-3) for e in(5,20,80)]
    for a in "ABC": J.append((a,AG[a],PPM[a],[(emf(dist(a,b)),PPM[b],t,s) for b in "ABC" if b!=a for t,s in AG[b]],35e-3))
    return J
if __name__=="__main__":
    with Pool(2) as p:
        for r in p.imap_unordered(run,casos(),chunksize=1): print(*r,flush=True)
    print("FIM",flush=True)
