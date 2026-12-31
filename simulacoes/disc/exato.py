import sys; sys.path[:0]=['.','disc']
import io,contextlib,subprocess,numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import min as t, minrx as m
from scipy.optimize import minimize
from min import fh,amp
FC=t.FC
def base(n,cc,ct,lp):
    f=lambda x:-t.P(t.txm(x[0]*1e-6,x[1]*1e-6,cc,ct=ct,lp=lp),x[2]*1e-6)[0]
    r=min((minimize(f,(a,b,c),method="Nelder-Mead",options=dict(maxiter=2500,maxfev=2500)) for a in(.2,.23) for b in(.2,.23) for c in(13.2,)),key=lambda r:r.fun)
    net=t.txm(r.x[0]*1e-6,r.x[1]*1e-6,cc,ct=ct,lp=lp); h=abs(t.P50(net,fh)); e=20*np.log10(h*amp/(h[1]*amp[1]))
    print("BASE",n,"L1 L2 L5",r.x.round(3),"mW %.4f"%-r.fun,"harm 9/45/63/81",e[[0,2,3,4]].round(),flush=True)
base("associados",11e-12,115e-12,(82e-12,164e-12,164e-12))
for cc in(10e-12,12e-12):
    for c in(150e-12,180e-12): base(f"cc{cc*1e12:.0f} ct120 lp82/{c*1e12:.0f}",cc,120e-12,(82e-12,c,c))
o=m.corpo
def novo(cv,Lt,Ct,**k):
    s=o(cv,Lt,Ct,**k)
    for a,b in(("RE2 e2 0 1.1k","RE2 e2 0 1k"),("RE1 e1 0 1.1k","RE1 e1 0 1k"),("RB3 5v b3 20k","RB3 5v b3 22k")):
        s=s.replace(a,b)
    assert "RE2 e2 0 1k" in s and "22k" in s; return s
def ac(cp,cv,L1,L2):
    s="a\n"+cp(cv,1.7e-6,15e-12,osc=False,Cinj="33p").replace("L1 a1 l1 4.4e-07",f"L1 a1 l1 {L1}").replace("L2 a2 l2 4.4e-07",f"L2 a2 l2 {L2}")+".control\nac lin 3 27.0215e6 27.1465e6\nwrdata disc/m.txt vdb(b2)\n.endc\n.end\n"
    open("disc/m.cir","w").write(s); subprocess.run(["ngspice","-b","disc/m.cir"],capture_output=True); return np.loadtxt("disc/m.txt")[1,1]
import v3
for n,cp,cv,Ct,Ls in(("associados",o,np.array([18e-12,5.5e-12,22e-12]),15e-12,(1.62,1.7)),("exatos",novo,np.array([19e-12,5.6e-12,22e-12]),20e-12,(1.55,1.62,1.7))):
    r=min((minimize(lambda x:-ac(cp,cv,x[0]*1e-6,x[1]*1e-6),(a,b),method="Nelder-Mead",options=dict(maxiter=80)) for a in(.43,.48) for b in(.43,.5)),key=lambda r:r.fun)
    print("RX",n,"L1 L2",r.x.round(3),"ganho %.3f"%10**(-r.fun/20),flush=True)
    v3.corpo=lambda *a,cp=cp,x=r.x,**k: cp(*a,**k).replace("L1 a1 l1 4.4e-07",f"L1 a1 l1 {x[0]*1e-6}").replace("L2 a2 l2 4.4e-07",f"L2 a2 l2 {x[1]*1e-6}")
    for L in Ls: print("  L3",L,m.fm(v3.tran(cv,L*1e-6,Ct,Cinj="33p",nome="mm",b=300)),flush=True)
