import sys; sys.path.insert(0,'disc'); from v3 import mod; import subprocess,os,numpy as np
from multiprocessing import Pool
W0=2*np.pi*27.084e6
def net(Rs=100,L1=.22e-6,C=130e-12,ra=17,Xa=2898,dX=0,b=300,E=3e-4,f=27.084e6,Rf="220k",Rc="2.2k",extra="",C1="330p"):
    Xc=1/(W0*.5e-12); L2=Xa/(1+Xa/Xc)/W0; Rl2=Xa/200
    return f"""pix
{mod(b)}
V5 5r 0 5
RF5 5r 5v 100
CF5 5v fe 100u ic=4.85
RFE fe 0 .5
CF6 5v 0 100n ic=4.85
V3 3r 0 3.3
RF3 3r 3v 1
CF3 3v 0 100n ic=3.3
VRF rf 0 dc 0 ac 1 sin(0 {E} {f})
RAN rf r0 {ra}
CAN r0 r1 {1/(W0*(Xa+dX))}
L2 r1 r2 {L2}
RL2 r2 a {Rl2}
CL2 r1 a .5p
L1 a l1 {L1}
RL1 l1 bb {W0*L1/100}
C1 a 0 {C}
CBB bb 0 10n ic=.65
VLO lx 0 dc 0 pulse(0 3.3 0 5n 5n {.5/9e6-5e-9} {1/9e6})
RLO lx lo {25+Rs}
CDC lo a 10n ic=1
Q1 c1 a 0 Q
RC1 5v c1 {Rc}
RF1 c1 bb {Rf}
CC1 c1 0 {C1} ic=2.5
CK1 c1 b2 10n ic=1.85
RF2 o2 b2 220k
Q2 o2 b2 0 Q
RC2 3v o2 2.2k
CC2 o2 0 330p ic=1.6
{extra}
"""
def tr(k):
    k=dict(k); n=k.pop("n"); T=k.pop("T",(900,1000)); nos=k.pop("nos",["a","c1","o2","bb"]); p=f"disc/{n}.txt"; os.path.exists(p) and os.remove(p); v=" ".join(f"v({x})" for x in nos)+" i(VRF)"
    open(f"disc/{n}.cir","w").write(net(**k)+f".save {v}\n.option reltol=1e-5 method=trap\n.tran 2n {T[1]}u {T[0]}u 0.9n uic\n.control\nrun\nlinearize {v}\nwrdata {p} {v}\n.endc\n.end\n")
    subprocess.run(["ngspice","-b",f"disc/{n}.cir"],capture_output=True); a=np.loadtxt(p); t=a[:,0]; x=a[:,1::2]; h=np.hanning(len(t))*2; g=lambda y,fr:abs(2*np.mean((y-y.mean())*h*np.exp(-2j*np.pi*fr*t))); E=k.get("E",3e-4); f=k.get("f",27.084e6)
    return n,dict(G=round(g(x[:,2],abs(f-27e6))/E,1),G1=round(g(x[:,1],abs(f-27e6))/E,1),DC=x[:,:4].mean(0).round(2).tolist(),n9=round(g(x[:,0],9e6)*1e3),n27=round(g(x[:,0],27e6)*1e3),Ia=round(g(x[:,-1],27e6)*1e3,2),o9=round(g(x[:,2],9e6)*1e3,1),vmax=x[:,0].max().round(2))
if __name__=="__main__":
    J=[dict(n=f"q_{r}_{l}_{c}",Rs=r,L1=l*1e-6,C=c*1e-12) for r,l,c in((68,.22,150),(100,.22,150),(180,.22,150),(180,.22,120),(180,.22,100),(330,.22,150),(330,.22,120),(180,.47,56),(330,.47,56),(470,.22,120))]
    with Pool(2) as p:
        for r in p.imap(tr,J): print(*r,flush=True)
