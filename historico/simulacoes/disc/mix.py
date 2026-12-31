# Mixer discreto: oscilador Colpitts 16,384 MHz (2N3904) + mixer 2N3904 (RF na base, LO no emissor)
import subprocess,numpy as np,re
M=".model Q3904 NPN(Is=6.734f Xti=3 Eg=1.11 Vaf=74.03 Bf=416.4 Ne=1.259 Ise=6.734f Ikf=66.78m Xtb=1.5 Br=.7371 Nc=2 Isc=0 Ikr=0 Rc=1 Cjc=3.638p Mjc=.3085 Vjc=.75 Fc=.5 Cje=4.493p Mje=.2593 Vje=.75 Tr=239.5n Tf=301.2p Itf=.4 Vtf=4 Xtf=2 Rb=10)\n"
BCM=".model QBC NPN(Is=7.05f Vaf=62.8 Bf=375 Ne=1.36 Ise=68f Ikf=81.6m Br=1.6 Nc=2 Isc=12f Rc=.6 Cjc=3.4p Mjc=.32 Vjc=.54 Cje=11.5p Mje=.336 Vje=.75 Tr=10n Tf=410p Itf=1.3 Vtf=4 Xtf=40 Rb=60)\n"
TR="QBC"
def net(vrf,RE,Cinj,Rl,osc=True,RB1="10k",RB2="10k",frf=27.084e6,tstop="60u",tst="40u",Rs=1500,REo="2.2k",Rserie=0):
    lo=f"""* osc com cristal modelado (Q reduzido p/ partida rapida nao altera amplitude final)
Q1 5v b1 e1 Q3904
RA 5v b1 47k
RB b1 0 47k
C5 b1 e1 100p
C6 e1 0 100p
RE1 e1 0 {REo}
LX b1 x1 188.7u ic=2m
CX x1 x2 .5p
RX x2 xg 20
CP b1 xg 4p
CV xg 0 15p
""" if osc else "V1 e1 0 sin(2.5 .4 16.384meg)\n"
    s=f"""mix
.option reltol=1e-4 method=gear
{M}{BCM}V5 5v 0 5
VRF rf 0 sin(0 {vrf} {frf})
RS rf r1 {Rs}
CI r1 b2 100n
RB1 5v b2 {RB1}
RB2 b2 0 {RB2}
Q2 c2 b2 e2 Q3904
RE e2 ex {RE}
REB ex 0 0.001
CJ e1 e2 {Cinj}
RL 5v c2 {Rl}
CO c2 o 100n
RF o 0 330
{lo}.tran 1n {tstop} {tst} 1n uic
.control
run
linearize v(o) v(e2) v(b2) v(e1) v(c2)
wrdata disc/out.txt v(o) v(e2) v(b2) v(e1) v(c2)
.endc
.end
"""
    s=re.sub(r"^(Q[12] .*) Q3904$",r"\1 "+TR,s,flags=re.M)
    open("disc/m.cir","w").write(s); r=subprocess.run(["ngspice","-b","disc/m.cir"],capture_output=True,text=True); 
    a=np.loadtxt("disc/out.txt"); return a[:,0],a[:,1::2]
def tom(t,x,f):
    w=np.hanning(len(t)); return 2*abs(np.sum(w*(x-x.mean())*np.exp(-2j*np.pi*f*t))/w.sum())
if __name__=="__main__":
    import sys
    TRS=("Q3904","QBC")
    for TR in TRS:
        for REo in("1k","2.2k"):
            for RE,Cj in(("470","100p"),("1k","100p"),("470","50p"),("2.2k","100p")):
                t,v=net(1e-3,RE,Cj,"470",REo=REo,tst="60u",tstop="80u")
                e=v[:,3]-v[:,3].mean(); f=np.fft.rfftfreq(len(t)*16,1e-9); E=abs(np.fft.rfft(e*np.hanning(len(t)),len(t)*16)); fo=f[E.argmax()]
                fi=27.084e6-fo
                print(TR,"REosc",REo,"RE",RE,"Cinj",Cj,"| fosc %.5f MHz Vosc %.2f V  Ve2 %.2f  ganho IF/Vaberto %.2f  LO na saida %.0f mV"%(fo/1e6,tom(t,v[:,3],fo),tom(t,v[:,1],fo),tom(t,v[:,0],fi)/1e-3,1e3*tom(t,v[:,0],fo)))
