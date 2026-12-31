import sys; sys.path.insert(0,'disc'); from pix import net; import subprocess,numpy as np
from multiprocessing import Pool
B=dict(C=150e-12)
def f(n):
    s=net(**B)
    if n=="sem antena": s=s.replace("L2 r1 r2","L2 r1x r2").replace("CL2 r1 a","CL2 r1x a")+"RQ r1x 0 1g\n"
    if n=="L1 solta": s=s.replace("L1 a l1","L1 ax l1")+"RQ ax 0 1g\n"
    if n=="antena no terra": s=s.replace("RAN rf r0","RAN rf r0x").replace("CAN r0 r1","CAN r0x r1x")+"RQ r1 0 .1\nRQ2 r1x 0 1g\n"
    if n=="10 nF em curto": s=s.replace("CDC lo a 10n ic=1","RDC lo a .1")
    if n=="100 ohm em curto": s=s.replace("RLO lx lo 125","RLO lx lo 25")
    s=s.replace("Q1 c1 a 0 Q","VB a ab 0\nQ1 c1 ab 0 Q"); k=n.replace(" ","_"); v="v(a) i(VB) v(c1) v(o2) i(VLO)"
    open(f"disc/s_{k}.cir","w").write(s+f".save {v}\n.option reltol=1e-4 method=trap\n.tran 2n 600u 0 1n uic\n.control\nrun\nlinearize {v}\nwrdata disc/s_{k}.txt {v}\n.endc\n.end\n"); subprocess.run(["ngspice","-b",f"disc/s_{k}.cir"],capture_output=True)
    a=np.loadtxt(f"disc/s_{k}.txt"); t=a[:,0]; x=a[:,1::2]; np.save(f"disc/s_{k}.npy",np.c_[t,x][-3000:]); m=t>500e-6; q=x[m]
    P=(q[:,2]*np.clip((5-q[:,2])/2200,0,None)).mean()*1e3
    return f"{n}: base {x[:,0].min():.2f}..{x[:,0].max():.2f} V | Ib pico {x[:,1].max()*1e3:.1f} min {x[:,1].min()*1e3:.1f} media {q[:,1].mean()*1e3:.3f} mA | col {x[:,2].min():.2f}..{x[:,2].max():.2f} V | PA0 {x[:,3].min():.2f}..{x[:,3].max():.2f} | PA6 pico {abs(x[:,4]).max()*1e3:.0f} rms {np.sqrt((q[:,4]**2).mean())*1e3:.1f} mA | Q1 ~{P:.1f} mW"
if __name__=="__main__":
    with Pool(2) as p:
        for r in p.imap(f,["normal","sem antena","L1 solta","antena no terra","10 nF em curto","100 ohm em curto"]): print(r,flush=True)
