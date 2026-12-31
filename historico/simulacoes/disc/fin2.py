import sys; sys.path.insert(0,'disc'); sys.path.insert(0,'.')
import final, subprocess, re, numpy as np
from rx3 import tom,pico
orig=subprocess.run
P={}
def patch(txt,ic,CV,Cj,RF):
    txt=re.sub(r"CK c2 b3 100n ic=\S+",f"CK c2 b3 100n ic={ic[0]}",txt); txt=re.sub(r"CS s b4 100n ic=\S+",f"CS s b4 100n ic={ic[1]}",txt)
    txt=re.sub(r"CI r1 b2 100n ic=\S+",f"CI r1 b2 100n ic={ic[2]}",txt); txt=re.sub(r"CD1 5v 0 100n ic=\S+",f"CD1 5v 0 100n ic={ic[3]}",txt)
    txt=re.sub(r"CV xg 0 \S+",f"CV xg 0 {CV}",txt); txt=re.sub(r"CJ e1 e2 \S+",f"CJ e1 e2 {Cj}",txt); txt=re.sub(r"RF1 5x 5v \S+",f"RF1 5x 5v {RF}",txt)
    return txt.replace("v(c3) v(b2)","v(c3) v(b2) v(b3) v(5v) v(b4)")
def sim(v=1e-4,CV="100p",Cj="100p",RF="10",nome="g",sub=(),**k):
    ic=[3.35,1.67,-2.4,4.9]
    for it in range(4):
        def run(cmd,**kw):
            fn=cmd[2]; s=patch(open(fn).read(),ic,CV,Cj,RF)
            for a,b in sub: assert a in s,a; s=s.replace(a,b)
            open(fn,"w").write(s); return orig(cmd,**kw)
        final.subprocess.run=run
        t,x=final.ckt(vrf=v,nome=nome,**k); h=len(t)//2; m=x[h:].mean(0)
        nv=[m[1]-m[6],m[2]-.655,-m[5],m[7]]; d=max(abs(a-b) for a,b in zip(nv,ic)); ic=nv
        if d<.01: break
    fo=pico(t,x[:,0],15e6,18e6); fr=k.get("frf",27.084e6); fi=fr-fo; fb=abs(10.8e6-fi)
    return dict(fosc=fo/1e6,Vosc=tom(t,x[:,0],fo),GFI=tom(t,x[:,1],fi)/v,GOUT=tom(t,x[:,3],fb)/v,fb=fb/1e3,DC=m[3],pp=np.ptp(x[h:,3]),min=x[h:,3].min(),lo36mV=1e3*tom(t,x[:,3],3.6e6),d=d,V5=m[7],Vc3=m[4])
f=lambda d:" ".join(f"{a}={b:.4g}" for a,b in d.items())
if __name__=="__main__":
    for CV in("15p","100p"):
        for Cj in("100p","33p"):
            for LX in((193.3e-6,190.5e-6) if CV=="15p" else (190e-6,186.5e-6)): print("CV",CV,"Cj",Cj,"LX",LX,f(sim(CV=CV,Cj=Cj,LX=LX)),flush=True)
