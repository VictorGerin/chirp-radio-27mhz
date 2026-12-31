import subprocess,numpy as np,os,sys
from scipy.optimize import minimize
from multiprocessing import Pool
sys.path.insert(0,'disc'); from rx3 import tom,pico
def mod(b=375,tf=410): return f".model Q NPN(Is=7.05f Vaf=62.8 Bf={b} Ne=1.36 Ise={68*375/b:.3g}f Ikf=81.6m Br=1.6 Nc=2 Isc=12f Rc=.6 Cjc=3.4p Mjc=.32 Vjc=.54 Cje=11.5p Mje=.336 Vje=.75 Tr=10n Tf={tf}p Itf=1.3 Vtf=4 Xtf=40 Rb=60)"
W=2*np.pi
def corpo(cv,Lt,Ct,osc=True,ant=(11.9,4012.),L=.44e-6,Q=100,LX=190e-6,b=375,tf=410,ic=(3.35,1.67,0,4.9),v=1e-3,frf=27.084e6,Re3="470",RL="2.2k",RG="47k",Cinj="33.3p",nbase=1):
    Ca=1/(W*27.084e6*ant[1]); Rl=W*27.084e6*L/Q
    s=f"""{mod(b,tf)}
V5 5x 0 5
V3 3v 0 3.3
RF1 5x 5v 10
CD1 5v 0 100n ic={ic[3]}
VRF rf 0 ac 1 sin(0 {v} {frf})
RAN rf r0 {ant[0]}
CAN r0 a1 {Ca}
L1 a1 l1 {L}
RL1 l1 0 {Rl}
C1 a1 0 {50e-12+cv[0]}
CV2 a1 a2 {cv[1]}
L2 a2 l2 {L}
RL2 l2 0 {Rl}
C2 a2 0 {cv[2]}
CI a2 b2 100n ic={ic[2]}
RB1 5v b2 10k
RB2 b2 0 10k
Q2 c2 b2 e2 Q
RE2 e2 0 1.1k
CE2 e2 0 100n ic=1.78
LT 5v lt {Lt}
RLT lt c2 {W*10.7e6*Lt/80}
CT c2 0 {100e-12+Ct}
CK c2 b3 100n ic={ic[0]}
RB3 5v b3 20k
RB4 b3 0 10k
Q3 c3 b3 e3 Q
RE3 e3 lo {Re3}
RC3 5v c3 {RL}
CC3 c3 0 300p
RD c3 d 2.2k
CD d 0 300p
RE4 d s 2.2k
CS s b4 100n ic={ic[1]}
RF4 out b4 100k
RG4 b4 0 {RG}
Q4 out b4 0 Q
RC4 3v out 2.2k
CO out 0 100p
"""
    if osc: s+=f"""RA 5v b1 47k
RB b1 0 47k
Q1 5v b1 e1 Q
C5 b1 e1 100p
C6 e1 0 100p
RE1 e1 0 1.1k
CJ e1 a2 {Cinj}
LX b1 x1 {LX} ic=2m
CX x1 x2 .5p
RX x2 xg 20
CP b1 xg 4p
CV xg 0 100p
VLO lo 0 pulse(0 3.3 0 6n 6n {.5/3.6e6-6e-9} {1/3.6e6})
"""
    else: s+=f"CJ 0 a2 {Cinj}\nVLO lo 0 0.9\n"
    return s
def ac(cv,Lt=1.5e-6,Ct=16e-12,nome="ac",**k):
    s="ac\n"+corpo(cv,Lt,Ct,osc=False,**k)+f""".control
ac lin 201 26.084e6 28.084e6
wrdata disc/{nome}1.txt vdb(b2)
ac lin 401 8e6 28.2e6
wrdata disc/{nome}2.txt vdb(b2) 
print v(c2)[0]
.endc
.end
"""
    open(f"disc/{nome}.cir","w").write(s); subprocess.run(["ngspice","-b",f"disc/{nome}.cir"],capture_output=True); a=np.loadtxt(f"disc/{nome}1.txt"); b=np.loadtxt(f"disc/{nome}2.txt"); return a,b
def ajusta(**k):
    n=f"ac{os.getpid()}"
    def g(x):
        x=np.clip(x,5,30)*1e-12; a,_=ac(x,nome=n,**k); return -np.interp(27.084e6,a[:,0],a[:,1])
    r=min((minimize(g,(a,b,c),method="Nelder-Mead",options=dict(maxiter=130,xatol=.05,fatol=.02)) for a,b,c in((20,6,8),(20,10,20))),key=lambda r:r.fun); return np.clip(r.x,5,30)*1e-12,-r.fun
def VB4(k):
    b=k.get("b",375); n=f"q4{os.getpid()}"
    open(f"disc/{n}.cir","w").write(f"q\n{mod(b,410)}\nV3 3v 0 3.3\nRF4 out b4 100k\nRG4 b4 0 {k.get('RG','47k')}\nQ4 out b4 0 Q\nRC4 3v out 2.2k\n.control\nop\nprint v(b4) v(out)\n.endc\n.end\n")
    o=subprocess.run(["ngspice","-b",f"disc/{n}.cir"],capture_output=True,text=True).stdout; import re; return float(re.search(r"v\(b4\) = (\S+)",o).group(1))
def tran(cv,Lt,Ct,v=1e-3,nome="t",T=(80,120),pts=4,**k):
    ic=[3.35,1.67,-2.4,4.9]; fr=27.0e6
    for it in range(pts):
        s="tran\n.option reltol=1e-4 method=gear\n"+corpo(cv,Lt,Ct,ic=ic,frf=fr,v=v,**k)+f""".tran 2n {T[1]}u {T[0]}u 2n uic
.control
run
linearize v(e1) v(b2) v(c2) v(c3) v(d) v(out) v(b3) v(5v) v(e2)
wrdata disc/{nome}.txt v(e1) v(b2) v(c2) v(c3) v(d) v(out) v(b3) v(5v) v(e2)
.endc
.end
"""
        open(f"disc/{nome}.cir","w").write(s); subprocess.run(["ngspice","-b",f"disc/{nome}.cir"],capture_output=True); a=np.loadtxt(f"disc/{nome}.txt"); t=a[:,0]; x=a[:,1::2]; m=x[len(t)//2:].mean(0); ic=[m[2]-m[6],m[4]-VB4(k),-m[1],m[7]]; fo=pico(t,x[:,0],15e6,18e6); fr2=fo+10.7e6
        if it==pts-1 or(it>=1 and abs(fr2-fr)<800): break
        fr=fr2
    fb=10.8e6-(fr-fo); h=len(t)//2
    return dict(fosc=fo/1e6,LOb2=tom(t,x[:,1],fo),b2=tom(t,x[:,1],fr)/v,c2=tom(t,x[:,2],fr-fo)/v,d=tom(t,x[:,4],fb)/v,out=tom(t,x[:,5],fb)/v,fb=fb/1e3,DC=m[5],pp=np.ptp(x[h:,5]),Ic2=m[8]/1.1,Vc3=m[3],Vc3min=x[:,3].min(),lo36=1e3*tom(t,x[:,5],3.6e6),c2pp=np.ptp(x[h:,2]))
fm=lambda d:" ".join(f"{a}={b:.4g}" for a,b in d.items())
def job(a):
    n,cv,Lt,Ct,k=a; return n+" "+fm(tran(cv,Lt,Ct,nome="t_"+n.replace(" ","_"),**k))
if __name__=="__main__":
    cv=np.load("disc/cv.npy"); L=1.7e-6; C=16e-12
    J=[("Ct10",cv,L,10e-12,{}),("Ct16",cv,L,16e-12,{}),("Ct22",cv,L,22e-12,{}),("RG100k",cv,L,C,dict(RG="100k")),
       ("beta200",cv,L,C,dict(b=200)),("beta500",cv,L,C,dict(b=500)),("Tf640",cv,L,C,dict(tf=640)),
       ("v10uV",cv,L,C,dict(v=1e-5)),("v10mV",cv,L,C,dict(v=1e-2)),("v100mV",cv,L,C,dict(v=.1))]
    with Pool(2) as p:
        for r in p.imap(job,J): print(r,flush=True)
