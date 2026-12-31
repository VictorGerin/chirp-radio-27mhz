import subprocess,numpy as np
BC=".model Q NPN(Is=7.05f Vaf=62.8 Bf=375 Ne=1.36 Ise=68f Ikf=81.6m Br=1.6 Nc=2 Isc=12f Rc=.6 Cjc=3.4p Mjc=.32 Vjc=.54 Cje=11.5p Mje=.336 Vje=.75 Tr=10n Tf=410p Itf=1.3 Vtf=4 Xtf=40 Rb=60)"
def rode(vrf=1e-3,frf=27.084e6,Ct=20e-12,Lt=1.85e-6,RE="1.1k",Re3="470",Rb3=("22k","10k"),nome="a",Rs=1500,L1=None,flo=3.6e6,Q=80,T=(60,100),vbq=5,cin="100n",CF=300,beta=375):
    w=2*np.pi*10.7e6
    s=f"""rx3
.option reltol=1e-4 method=gear
{BC.replace('Bf=375','Bf=%g'%beta)}
V5 5v 0 5
RA 5v b1 47k
RB b1 0 47k
Q1 5v b1 e1 Q
C5 b1 e1 100p
C6 e1 0 100p
RE1 e1 0 1.1k
LX b1 x1 193.3u ic=2m
CX x1 x2 .5p
RX x2 xg 20
CP b1 xg 4p
CV xg 0 15p
VRF rf 0 sin(0 {vrf} {frf})
RS rf r1 {Rs}
CI r1 b2 100n
RB1 5v b2 10k
RB2 b2 0 10k
Q2 c2 b2 e2 Q
RE2 e2 0 {RE}
CJ e1 e2 100p
LT 5v lt {Lt}
RLT lt c2 {w*Lt/Q}
CT c2 0 {100e-12+Ct}
CK c2 b3 {cin}
RB3 5v b3 {Rb3[0]}
RB4 b3 0 {Rb3[1]}
Q3 c3 b3 e3 Q
RE3 e3 lo {Re3}
VLO lo 0 pulse(0 3.3 0 6n 6n {.5/flo-6e-9} {1/flo})
RC3 5v c3 2.2k
CC3 c3 0 {CF}p
RD c3 d 2.2k
CD d 0 {CF}p
RE4 d s 2.2k
CE s 0 100n
.tran 2n {T[1]}u {T[0]}u 2n uic
.control
run
linearize v(e1) v(c2) v(b3) v(c3) v(d) v(e2)
wrdata disc/o_{nome}.txt v(e1) v(c2) v(b3) v(c3) v(d) v(e2)
.endc
.end
"""
    open(f"disc/{nome}.cir","w").write(s); subprocess.run(["ngspice","-b",f"disc/{nome}.cir"],capture_output=True); a=np.loadtxt(f"disc/o_{nome}.txt"); return a[:,0],a[:,1::2]
def tom(t,x,f): w=np.hanning(len(t)); return 2*abs(np.sum(w*(x-x.mean())*np.exp(-2j*np.pi*f*t))/w.sum())
def pico(t,x,a,b):
    f=np.fft.rfftfreq(len(t)*16,t[1]-t[0]); E=abs(np.fft.rfft((x-x.mean())*np.hanning(len(t)),len(t)*16)); E[(f<a)|(f>b)]=0; return f[E.argmax()]
def mede(vrf=1e-3,**k):
    t,v=rode(vrf=vrf,**k); fo=pico(t,v[:,0],15e6,18e6); fi=27.084e6-fo; fb=3*3.6e6-fi
    return dict(fosc=fo/1e6,osc=tom(t,v[:,0],fo),G1=tom(t,v[:,1],fi)/vrf,lo16=tom(t,v[:,1],fo),G2=tom(t,v[:,4],abs(fb))/vrf,fb=fb/1e3,lo36=tom(t,v[:,4],3.6e6),Vc3=v[:,3].mean(),Vc3min=v[:,3].min())
if __name__=="__main__":
    f=lambda d:" ".join(f"{a}={b:.4g}" for a,b in d.items())
    for Ct in(5e-12,12e-12,20e-12,28e-12): print("Ct",Ct*1e12,f(mede(Ct=Ct)))
    for Re3 in("220","1.1k"): print("Re3",Re3,f(mede(Re3=Re3)))
    for Rb in(("10k","4.7k"),("47k","22k")): print("Rb3",Rb,f(mede(Rb3=Rb)))
