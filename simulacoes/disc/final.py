# Receptor so com BC547: Q1 oscilador, Q2 mixer, Q3 segundo mixer (pino do STM32), Q4 amplificador em 3,3 V
import subprocess,numpy as np,sys; sys.path.insert(0,'disc'); from rx3 import tom,pico
sys.path.insert(0,'.')
def ckt(vrf=1e-4,frf=27.084e6,front="VRF rf 0 sin(0 {v} {f})\nRS rf r1 1500\n",Ct=16e-12,Lt=1.85e-6,Q=80,C=100e-12,b=375,tf=410,LX=191.35e-6,T=(80,130),nome="f",dc=False,Cx=None):
    w=2*np.pi*10.7e6; m=f".model Q NPN(Is=7.05f Vaf=62.8 Bf={b} Ne=1.36 Ise={68*375/b:.3g}f Ikf=81.6m Br=1.6 Nc=2 Isc=12f Rc=.6 Cjc=3.4p Mjc=.32 Vjc=.54 Cje=11.5p Mje=.336 Vje=.75 Tr=10n Tf={tf}p Itf=1.3 Vtf=4 Xtf=40 Rb=60)"
    s=f"""final
.option reltol=1e-4 method=gear
{m}
V5 5x 0 5
V3 3v 0 3.3
RF1 5x 5v 10
CD1 5v 0 100n
RA 5v b1 47k
RB b1 0 47k
Q1 5v b1 e1 Q
C5 b1 e1 {C}
C6 e1 0 {C}
RE1 e1 0 1.1k
LX b1 x1 {LX} ic=2m
CX x1 x2 .5p
RX x2 xg 20
CP b1 xg 4p
CV xg 0 {C}
{front.format(v=vrf,f=frf)}CI r1 b2 100n
RB1 5v b2 10k
RB2 b2 0 10k
Q2 c2 b2 e2 Q
RE2 e2 0 1.1k
CJ e1 e2 {C}
LT 5v lt {Lt}
RLT lt c2 {w*Lt/Q}
CT c2 0 {C+Ct}
CK c2 b3 100n
RB3 5v b3 20k
RB4 b3 0 10k
Q3 c3 b3 e3 Q
RE3 e3 lo 470
VLO lo 0 pulse(0 3.3 0 6n 6n {.5/3.6e6-6e-9} {1/3.6e6})
RC3 5v c3 2.2k
CC3 c3 0 {3*C}
RD c3 d 2.2k
CD d 0 {3*C}
RE4 d s 2.2k
CS s b4 100n
RF4 out b4 100k
RG4 b4 0 100k
Q4 out b4 0 Q
RC4 3v out 2.2k
CO out 0 {C}
.tran 2n {T[1]}u {T[0]}u 2n uic
.control
run
linearize v(e1) v(c2) v(d) v(out) v(c3) v(b2)
wrdata disc/o_{nome}.txt v(e1) v(c2) v(d) v(out) v(c3) v(b2)
.endc
.end
"""
    # condicao inicial dos acoplamentos para nao esperar a carga dos 100 nF
    s=s.replace("CI r1 b2 100n","CI r1 b2 100n ic=-2.45").replace("CK c2 b3 100n","CK c2 b3 100n ic=3.4").replace("CS s b4 100n","CS s b4 100n ic=1.67").replace("CD1 5v 0 100n","CD1 5v 0 100n ic=4.93")
    open(f"disc/{nome}.cir","w").write(s); subprocess.run(["ngspice","-b",f"disc/{nome}.cir"],capture_output=True); a=np.loadtxt(f"disc/o_{nome}.txt"); return a[:,0],a[:,1::2]
def med(v=1e-4,**k):
    t,x=ckt(vrf=v,**k); fo=pico(t,x[:,0],15e6,18e6); fi=k.get("frf",27.084e6)-fo; fb=abs(10.8e6-fi)
    return "fosc %.4f Vosc %.2f | G FI %.0f G2 %.1f GOUT %.0f | fb %.0f kHz | DC out %.2f pp %.3f | 3,6 MHz out %.1f mV"%(fo/1e6,tom(t,x[:,0],fo),tom(t,x[:,1],fi)/v,tom(t,x[:,2],fb)/v,tom(t,x[:,3],fb)/v,fb/1e3,x[:,3].mean(),np.ptp(x[:,3]),1e3*tom(t,x[:,3],3.6e6))
if __name__=="__main__":
    for LX in(191.35e-6,190e-6): print("LX",LX,med(LX=LX))
    for b in(200,500): print("beta",b,med(b=b))
    for v in(1e-5,1e-3,1e-2,.1): print("Vant",v,med(v=v))
    print("tf lento",med(tf=640))
