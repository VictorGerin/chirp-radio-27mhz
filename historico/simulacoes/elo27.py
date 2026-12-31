from nec27 import *
from cadeia27 import RO,CI,CC,CT,bpf,lpf
from par27 import rede
L=2.70; mid=NS//2+1
o=roda([dip(1,0,4,L),"GE -1",SOLO,"LD 5 0 0 0 5.8E7",f"FR 0 1 0 0 {F0} 0",f"EX 0 1 {mid} 0 1 0","XQ"]); Z,P,_=entrada(o)[0]; print("Z",Z); print([l.strip() for l in o.splitlines() if "EFFIC" in l.upper() or "LOSS" in l.upper()])
fs=np.arange(25.5,28.6,.5); zs=[entrada(roda([dip(1,0,4,L),"GE -1",SOLO,"LD 5 0 0 0 5.8E7",f"FR 0 1 0 0 {f} 0",f"EX 0 1 {mid} 0 1 0","XQ"]))[0][0] for f in fs]; print("f,Z",[(float(f),np.round(q,1)) for f,q in zip(fs,zs)])
X1=[zs[2].imag,zs[4].imag]; sl=(zs[4].imag-zs[2].imag)/(1e6*2*np.pi); X0=Z.imag; w=2*np.pi*F0*1e6; La=(sl+X0/w)/2; Ca=1/(w*(w*La-X0)); print("RLC serie: R %.1f L %.3f uH C %.2f pF"%(Z.real,La*1e6,Ca*1e12))
# ---- ngspice
def spice(R3,carga):
    c=CT*1e12; d=f"""* transmissor 27 MHz
Vp p 0 PULSE(0 3.3 0 6n 6n {1e9/9.01e6/2-6:.4f}n {1e9/9.01e6:.5f}n)
Ro p a {RO}
R1 a b 10
C1 b t1 18p
.subckt bob x y l=1u r=1
L1 x m {{l}}
R1 m y {{r}}
.ends
Xl1 t1 0 bob l=0.47u r=1.6
C2 t1 0 {c[0]}p
C4 t1 t2 3.3p
Xl2 t2 0 bob l=0.47u r=1.6
C3 t2 0 {c[1]}p
C5 t2 q 18p
R2 q 0 82
R3 q s {R3}
R4 s 0 82
C6 s 0 100p
Xl3 s u bob l=0.33u r=1.12
C7 u 0 180p
Xl4 u o bob l=0.33u r=1.12
C8 o 0 100p
{carga}
.tran 0.5n 14u 6u 0.5n
.control
run
linearize v(o) v(r)
wrdata sp.txt v(o) v(r)
meas tran ipin max @ro[i]
quit
.endc
.save all @ro[i]
.end"""
    open("tx.cir","w").write(d); r=subprocess.run(["ngspice","-b","tx.cir"],capture_output=True,text=True); D=np.loadtxt("sp.txt"); return D[:,0],D[:,1],D[:,3],r.stdout
ant=f"La o n1 {La}\nCa n1 r {Ca}\nRa r 0 {Z.real}"
def tom(t,v,f): W=np.hanning(len(t)); return 2*abs((v*W*np.exp(-2j*np.pi*f*t)).sum())/W.sum()
import sys
res={}
for nome,R3,c,Rr in(("50 ohm, R3=100",100,"Ra o 0 50\nRz o r 1m",50.),("50 ohm, R3=120",120,"Ra o 0 50\nRz o r 1m",50.),("dipolo NEC, R3=120",120,ant,Z.real)):
    t,vo,vr,out=spice(R3,c); p={k:tom(t,vr,k*9.01e6)**2/2/Rr for k in(1,2,3,4,5,7,9)}; res[nome]=p[3]; print(nome,"P 27 MHz mW %.4f"%(p[3]*1e3),"harm dB",{k*9:round(10*np.log10(p[k]/p[3])) for k in p}, [l for l in out.splitlines() if "ipin" in l][:1])
PT=res["dipolo NEC, R3=120"]
# ---- campo a 3 m
o=roda([dip(1,0,4,L),"GE -1",SOLO,"LD 5 0 0 0 5.8E7",f"FR 0 1 0 0 {F0} 0",f"EX 0 1 {mid} 0 1 0","NE 0 1 1 13 3 0 1 0 0 0.5","XQ"]); s=o[o.index("NEAR ELECTRIC FIELDS"):]; E=[]
for l in s.splitlines():
    v=[float(q) for q in re.findall(r"[-+]?\d+\.\d+(?:E[-+]\d+)?",l)]
    if len(v)==9: E.append((v[2],np.sqrt(v[3]**2+v[5]**2+v[7]**2)/2**.5*np.sqrt(PT/P)))
print("campo a 3 m (mV/m rms) por altura",[(a,round(b*1e3,1)) for a,b in E])
# ---- enlace: dois dipolos no mesmo modelo
for solo,h2 in((SOLO,4),(None,4)):
    for D in(50,100,200,400,700,1000):
        o=roda([dip(1,0,4,L),dip(2,D,h2,L),"GE -1" if solo else "GE 0",solo or "GN -1","LD 5 0 0 0 5.8E7",f"LD 4 2 {mid} {mid} 50 0",f"FR 0 1 0 0 {F0} 0",f"EX 0 1 {mid} 0 1 0","XQ"]); _,p,_=entrada(o)[0]
        cur=o[o.index("CURRENTS AND LOCATION"):]; I=None
        for l in cur.splitlines():
            m=l.split()
            if len(m)>=9 and m[0]==str(NS+mid) and m[1]=="2": I=float(m[8])
        pr=.5*I*I*50*PT/p; print("solo" if solo else "livre",D,"m: recebido %.1f dBm"%(10*np.log10(pr*1e3)),end=" | ")
    print()
