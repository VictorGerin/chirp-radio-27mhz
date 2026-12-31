import sys; sys.path[:0]=['.','disc']
import io,contextlib,subprocess,numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import minrx as m
from scipy.optimize import minimize
import v3
s0=m.corpo2(m.cv,1.7e-6,15e-12,osc=False,Cinj="33p"); print(s0)
def ac(x,R,node):
    s="a\n"+m.corpo(m.cv,1.7e-6,15e-12,osc=False,Cinj="33p").replace("L1 a1 l1 4.4e-07",f"L1 a1 l1 {x[0]*1e-6}").replace("L2 a2 l2 4.4e-07",f"L2 a2 l2 {x[1]*1e-6}")
    if R: s+=f"\nRdamp {node} 0 {R}\n"
    s+=".control\nac lin 3 27.0215e6 27.1465e6\nwrdata disc/m.txt vdb(b2)\n.endc\n.end\n"
    open("disc/m.cir","w").write(s); subprocess.run(["ngspice","-b","disc/m.cir"],capture_output=True); return np.loadtxt("disc/m.txt")[1,1]
base=None
for R in(None,10e3,4.7e3,2.2e3,1.1e3):
    r=min((minimize(lambda x:-ac(x,R,"a1"),(a,.49),method="Nelder-Mead",options=dict(maxiter=60)) for a in(.44,.48)),key=lambda r:r.fun)
    if base is None: base=-r.fun
    print("R",R,"ganho rel %.1f"%(-r.fun-base),"L",r.x.round(3),[round(ac((r.x[0]*(1+d),r.x[1]),R,"a1")-base,1) for d in(-.1,-.05,-.03,.03,.05,.1)],flush=True)
for L in(1.53,1.615,1.7,1.785,1.87): print("Lfi",L,m.fm(m.tran(m.cv,L*1e-6,15e-12,Cinj="33p",nome="mm",b=300)),flush=True)
