import sys; sys.path.insert(0,'disc'); from rxm7 import net; import subprocess,numpy as np
from multiprocessing import Pool
LED="""CD o2 b3 10n ic=1.71
Q3 o3 b3 0 Q
RFB3 o3 b3 220k
RC3 5x o3 2.2k
CC3 o3 0 330p ic=1.76
CK3 o3 k 10n ic=1.76
Q5 0 0 k Q
Q4 c4 k e4 Q
R10 e4 0 120
D1 5x c4 LEDR
"""
DI=".model DS D(Is=2.5n N=1.75 Rs=.6 Cjo=2p Tt=4n BV=100)\nDP 0 a DS\n"
def run(k):
    n,E,d,C=k; s=net(C=C*1e-12,led=True,ext=LED+(DI if d else ""))
    s=s.replace("VRF rf 0 dc 0 ac 1 sin(0 0.0001 27084000.0)",f"BRF rf 0 V=(3e-4+({E}-3e-4)*(u(time-400u)-u(time-900u)))*sin(6.283185307*27.084e6*time)")
    assert "BRF" in s,s[:600]
    p=f"disc/hd_{n}.txt"; v="v(a) v(bb) v(c1) v(o2) v(e4)"
    s+=f".option reltol=1e-4 method=trap\n.tran 10n 2600u 0 1n uic\n.control\nrun\nlinearize {v}\nwrdata {p} {v}\n.endc\n.end\n"
    open(f"disc/hd_{n}.cir","w").write(s); r=subprocess.run(["ngspice","-b",f"disc/hd_{n}.cir"],capture_output=True,text=True)
    a=np.loadtxt(p); np.save(f"disc/hd_{n}.npy",np.c_[a[:,0],a[:,1::2]].astype("f4")); return n,r.stderr[-200:]
if __name__=="__main__":
    J=[("sem1",1,0,45),("com1",1,1,42.5),("sem03",.3,0,45),("com03",.3,1,42.5)]
    with Pool(4) as p:
        for r in p.imap_unordered(run,J): print(r,flush=True)
