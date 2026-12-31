import sys; sys.path[:0]=['.','disc']
import io,contextlib,subprocess,numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import minrx as m
def ac(L1,C1,ant=None):
    s="a\n"+m.corpo2(m.cv,1.7e-6,15e-12,osc=False,Cinj="33p")
    s=s.replace(f"L1 a1 l1 {m.r.x[0]*1e-6}",f"L1 a1 l1 {L1}").replace("C1 a1 0 6.8e-11",f"C1 a1 0 {C1}")
    assert f"C1 a1 0 {C1}" in s and f"L1 a1 l1 {L1}" in s
    s+=".control\nac lin 3 27.0215e6 27.1465e6\nwrdata disc/m.txt vdb(b2)\n.endc\n.end\n"
    open("disc/m.cir","w").write(s); subprocess.run(["ngspice","-b","disc/m.cir"],capture_output=True); return np.loadtxt("disc/m.txt")[1,1]
L0=m.r.x[0]*1e-6; b=ac(L0,68e-12)
T=np.arange(4,31,.5)
for d in(-.15,-.1,-.05,0,.05,.1,.15):
    g=[ac(L0*(1+d),(55+t)*1e-12)-b for t in T]; i=int(np.argmax(g)); print("L %+.0f%% trimmer %.1f pF ganho %.1f dB"%(d*100,T[i],g[i]))
print("sens",[(t,round(ac(L0,(55+t)*1e-12)-b,1)) for t in(5,8,10,12,13,14,16,18,22,30)])
