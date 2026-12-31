import sys; sys.path.insert(0,'disc'); import pix,os,subprocess,numpy as np; from pix import net,tr
from multiprocessing import Pool
LED="""CD o2 b3 10n ic=2.23
Q3 o3 b3 0 Q
RFB3 o3 b3 220k
RS5 5r 5x .3
RC3 5x o3 2.2k
CC3 o3 0 330p ic=1.76
CK3 o3 k 10n ic=1.76
Q5 0 0 k Q
Q4 c4 k e4 Q
R10 e4 0 120
D1 5x c4 LEDR
.model LEDR D(Is=1e-19 N=1.9 Rs=4 Cjo=30p)"""
def burst(_):
    s=net(C=150e-12); i=s.index("VLO"); j=s.index("\n",i)
    s=s[:i]+"BLO lx 0 V=1.65+1.65*tanh(15*sin(6.283185307*(9e6*time+28e3*min(max(time-700u,0),500u))))"+s[j:]
    s=s.replace("VRF rf 0 dc 0 ac 1 sin(0 0.0003 27084000.0)","BRF rf 0 V=1e-4*sin(6.283185307*27.084e6*time)"); assert "BRF" in s
    open("disc/pb.cir","w").write(s+".save v(a) v(o2) i(BRF)\n.option reltol=1e-4 method=trap\n.tran 10n 2600u 0 1n uic\n.control\nrun\nlinearize v(a) v(o2) i(BRF)\nwrdata disc/pb.txt v(a) v(o2) i(BRF)\n.endc\n.end\n"); subprocess.run(["ngspice","-b","disc/pb.cir"],capture_output=True); a=np.loadtxt("disc/pb.txt"); np.save("disc/pb.npy",np.c_[a[:,0],a[:,1::2]].astype("f4")); return "burst",a.shape
def f(k): return burst(0) if k=="b" else tr(k)
if __name__=="__main__":
    B=dict(C=150e-12); J=["b"]+[dict(n=f"dx{d}",dX=d,**B) for d in(-200,-100,100,200)]+[dict(n="mesa",ra=.4,**B),dict(n="hfe180",b=180,**B),dict(n="C135",C=135e-12),dict(n="C165",C=165e-12),dict(n="L10",L1=.2e-6,**B),dict(n="im",f=26.916e6,**B),dict(n="forte3",E=3e-3,**B),dict(n="forte10",E=1e-2,**B),dict(n="fraco",E=1e-5,**B)]+[dict(n=f"led{e}",E=e*1e-3 or 1e-12,extra=LED,nos=["a","c1","o2","bb","e4"],T=(900,1000),**B) for e in(0,.03,.1,.3,1)]
    with Pool(2) as p:
        for r in p.imap(f,J): print(*r,flush=True)
    for e in(0,.03,.1,.3,1): a=np.loadtxt(f"disc/led{e}.txt"); print("LED",e,"mV ->",round(a[:,9].mean()/.12,2),"mA")
