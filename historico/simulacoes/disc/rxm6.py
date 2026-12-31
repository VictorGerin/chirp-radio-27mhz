import sys; sys.path.insert(0,'disc'); from v3 import mod; import subprocess,os,re,numpy as np
from multiprocessing import Pool
W0=2*np.pi*27.084e6
def net(b=300,E=1e-4,f=27.084e6,C=69e-12,L=.47e-6,Ri="2.7p",Rc1="2.2k",Rf1="220k",C1="330p",C2="330p",Rf2="220k",Rc2="2.2k",Cbb="10n",led=False,ext="",lo=True,Rs5=.3):
    return f"""rx
{mod(b)}
.model LEDR D(Is=1e-19 N=1.9 Rs=4 Cjo=30p)
V5 5r 0 5
RS5 5r 5x {Rs5}
RF5 5x 5v 100
CF5 5v fe 100u ic=4.85
RFE fe 0 .5
CF6 5v 0 100n ic=4.85
V3 3r 0 3.3
RF3 3r 3v 1
CF3 3v 0 100n ic=3.3
VRF rf 0 dc 0 ac 1 sin(0 {E} {f})
RAN rf r0 11.9
CAN r0 a {1/(W0*4012)}
L1 a l1 {L}
RL1 l1 bb {W0*L/100}
C1 a 0 {C}
CBB bb 0 {Cbb} ic=.65
Q1 c1 a 0 Q
RC1 5v c1 {Rc1}
RF1 c1 bb {Rf1}
CC1 c1 0 {C1} ic=2.5
CK1 c1 b2 10n ic=1.85
RF2 o2 b2 {Rf2}
Q2 o2 b2 0 Q
RC2 3v o2 {Rc2}
CC2 o2 0 {C2} ic=1.6
{"VLO lx 0 dc 0 pulse(0 3.3 0 5n 5n %g %g)"%(.5/9e6-5e-9,1/9e6) if lo else "VLO lx 0 0"}
RLO lx lo 25
CINJ lo a {Ri}
{ext}
"""
def tr(k):
    k=dict(k); n=k.pop("n"); T=k.pop("T",(500,600)); nos=k.pop("nos",["a","c1","o2"]); p=f"disc/{n}.txt"; os.path.exists(p) and os.remove(p)
    v=" ".join(f"v({x})" for x in nos)
    s=net(**k)+f".option reltol=1e-4 method=gear\n.tran 2n {T[1]}u {T[0]}u 2n uic\n.control\nrun\nlinearize {v}\nwrdata {p} {v}\n.endc\n.end\n"
    open(f"disc/{n}.cir","w").write(s); subprocess.run(["ngspice","-b",f"disc/{n}.cir"],capture_output=True,text=True)
    a=np.loadtxt(p); t=a[:,0]; x=a[:,1::2]; f=k.get("f",27.084e6); fi=abs(f-27e6); h=np.hanning(len(t))*2; g=lambda y,fr:abs(2*np.mean((y-y.mean())*h*np.exp(-2j*np.pi*fr*t))); E=k.get("E",1e-4) or 1
    return n,dict(ga=round(g(x[:,0],f)/E,3),g=[round(float(g(x[:,i],fi)/E),2) for i in range(1,len(nos))],DC=x.mean(0).round(2).tolist(),lo=round(float(1e3*g(x[:,0],27e6)),1),lo9=[round(float(1e3*g(x[:,i],9e6)),1) for i in range(len(nos))],pp=np.ptp(x,axis=0).round(3).tolist())
if __name__=="__main__":
    LED="""CD o2 b3 10n ic=1.71
Q3 o3 b3 0 Q
RFB3 o3 b3 220k
RC3 5x o3 2.2k
CC3 o3 0 330p ic=1.76
CK3 o3 k 10n ic=1.76
Q5 0 0 k Q
Q4 c4 k e4 Q
R10 e4 0 120
D1 5x c4 LEDR"""
    def J1(n,**k): return dict(n="y_"+n,ext=LED,nos=["a","c1","o2","e4"],T=(900,1050),**k)
    J=[J1(f"E{e}",C=45e-12,E=max(e,1e-6)*1e-3) for e in(0,.1,.2,.4,.8,2,8)]+[J1(f"C{c}",C=c*1e-12,E=.4e-3) for c in(38,41,48,52,58)]+[J1(f"b180E{e}",b=180,C=45e-12,E=e*1e-3) for e in(1e-6,.4,.8)]
    with Pool(2) as p:
        for r in p.imap(tr,J): print(r[0],"LED mA %.2f"%(r[1]["DC"][3]/.12),"ganho",r[1]["g"][:2],"ampl o2 mV",r[1]["pp"][2]*1e3,"DC",r[1]["DC"][:3],"lo",r[1]["lo"],flush=True)
