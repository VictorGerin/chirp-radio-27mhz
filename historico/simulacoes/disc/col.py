import sys; sys.path.insert(0,'disc'); from pix import net; import subprocess,os,numpy as np
from multiprocessing import Pool
P="6.283185307179586"; T0=.6e-3
def ph(s,t):   # fase em voltas: 84 kHz + chirp de 16 kHz, 8 ms
    u0=s*125; tw=(16e3-u0)/2e6; return f"(84e3*{t}+{u0}*{t}+1e6*{t}*{t}-8e3*{t}-16e3*max({t}-{tw},0))"
def run(k):
    n,rf,E=k; t=f"max(time-{T0},0)"; s=net(C=150e-12); i=s.index("VLO"); j=s.index("\n",i)
    B=f"""BTT tt 0 V=1e3*max(time-{T0},0)
BNN nn 0 V=floor(time*1.5e6)
BDD dd 0 V=43758.5453*(1+sin(12.9898*v(nn)))
BQQ qq 0 V=floor(8*{ph(40,'(v(nn)/1.5e6-%g)'%T0)}*u(time-{T0}-1e-6)+v(dd)-floor(v(dd)))
BLO lx 0 V=1.65+1.65*tanh(15*sin({P}*(9e6*time+0.375*v(qq))))"""
    s=s[:i]+B+s[j:]
    R={"nada":f"V=0","ouve":f"V={E}*sin({P}*27.00027e6*time)","fala":f"V={E}*sin({P}*(27.00027e6*time+{ph(90,'time')}))"}[rf]
    s=s.replace("VRF rf 0 dc 0 ac 1 sin(0 0.0003 27084000.0)","BRF rf 0 "+R); assert "BRF" in s
    p=f"disc/col_{n}"; open(p+".cir","w").write(s+f".save v(o2)\n.option reltol=1e-4 method=trap\n.tran 50n 8.6m 0 1.5n uic\n.control\nrun\nlinearize v(o2)\nwrdata {p}.txt v(o2)\n.endc\n.end\n")
    r=subprocess.run(["ngspice","-b",p+".cir"],capture_output=True,text=True)
    a=np.loadtxt(p+".txt"); np.save(p+".npy",a[:,:2]); os.remove(p+".txt"); return n,a.shape,r.stderr[-150:]
if __name__=="__main__":
    J=[("nada","nada",0),("ouve","ouve",1e-4),("fala","fala",1e-4),("ouve_fraco","ouve",1e-5)]
    with Pool(2) as p:
        for r in p.imap(run,J): print(r,flush=True)
