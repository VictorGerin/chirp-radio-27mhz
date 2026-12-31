import sys; sys.path.insert(0,'disc'); from v3 import mod; import subprocess,os,re,numpy as np
def net(b=300,E=1e-3,f=27.084e6,Re=150,Cin="56p",Ct="13p",L=.47e-6,RB=("10k","2.7k"),C1="1n",Rf="220k",Cb="10n",C2="330p",C3="330p",two=True,Rc1="2.2k",inj="",vcc=5,ac=False):
    w=2*np.pi*27.084e6
    s=f"""rx
{mod(b)}
V5 5v 0 {vcc}
VRF rf 0 dc 0 ac 1 sin(0 {E} {f})
RAN rf r0 11.9
CAN r0 a {1/(w*4012)}
L1 a l1 {L}
RL1 l1 bb {w*L/100}
C1 a 0 {Cin}
CV a 0 {Ct}
RB1 5v bb {RB[0]}
RB2 bb 0 {RB[1]}
CBB bb 0 10n
Q1 c1 a e1 Q
RE e1 lo {Re}
RC1 5v c1 {Rc1}
CC1 c1 0 {C1}
CK1 c1 b2 {Cb}
RF2 o2 b2 {Rf}
Q2 o2 b2 0 Q
RC2 5v o2 2.2k
CC2 o2 0 {C2}
"""
    s+=(f"VLO lx 0 dc 0 pulse(0 3.3 0 5n 5n {.5/9e6-5e-9} {1/9e6})\nRLO lx lo 25\n") if not ac else "VLO lo 0 0\n"
    if two: s+=f"""CK2 o2 b3 {Cb}
RF3 o3 b3 {Rf}
Q3 o3 b3 0 Q
RC3 5v o3 2.2k
CC3 o3 0 {C3}
"""
    return s
def tr(n="rm",T=(500,600),**k):
    p=f"disc/{n}.txt"; os.path.exists(p) and os.remove(p); o="o3" if k.get("two",True) else "o2"
    s=net(**k)+f""".option reltol=1e-3 method=gear
.tran 2n {T[1]}u {T[0]}u 2n
.control
run
linearize v(a) v(c1) v(o2) v({o}) v(e1)
wrdata {p} v(a) v(c1) v(o2) v({o}) v(e1)
.endc
.end
"""
    open(f"disc/{n}.cir","w").write(s); q=subprocess.run(["ngspice","-b",f"disc/{n}.cir"],capture_output=True,text=True)
    a=np.loadtxt(p); t=a[:,0]; x=a[:,1::2]; f=k.get("f",27.084e6); fi=abs(f-27e6); N=int(round((t[-1]-t[0])*fi))/fi; m=t-t[0]<N
    t=t[m];x=x[m]; g=lambda y,fr:abs(2*np.mean((y-y.mean())*np.hanning(len(y))*2*np.exp(-2j*np.pi*fr*t)))
    E=k.get("E",1e-3)
    return dict(ganhos=[round(g(x[:,0],f)/E,3)]+[round(g(x[:,i],fi)/E,2) for i in(1,2,3)],DC=x.mean(0).round(2).tolist(),lo9=[round(1e3*g(x[:,i],9e6),2) for i in(0,1,2,3)],ant27=round(1e3*g(x[:,0],27e6),2),pp=round(np.ptp(x[:,3]),3))
if __name__=="__main__":
    print(tr(E=1e-4)); print("Re 330",tr(E=1e-4,Re=330,RB=("10k","4.7k")))
