import sys; sys.path.insert(0,'disc'); import subprocess,numpy as np
from multiprocessing import Pool
s0=open('disc/y_E0.cir').read()
def job(a):
    n,st,rt,me=a; s=s0.replace("reltol=1e-4 method=gear",f"reltol={rt} method={me}")
    import re; s=re.sub(r"\.tran 2n (\S+)u (\S+)u 2n uic",f".tran 2n 700u 550u {st} uic",s).replace("disc/y_E0.txt",f"disc/num_{n}.txt"); open(f"disc/num_{n}.cir","w").write(s)
    subprocess.run(["ngspice","-b",f"disc/num_{n}.cir"],capture_output=True); a=np.loadtxt(f"disc/num_{n}.txt"); t=a[:,0]; r=[]
    for j in(1,3,5,7):
        y=a[:,j]; p=np.polyfit(t-t[0],y,3); y=y-np.polyval(p,t-t[0]); Y=abs(np.fft.rfft(y*np.hanning(len(y))))**2/len(y)**2*4*2/1.5; f=np.fft.rfftfreq(len(y),t[1]-t[0]); r.append(round(1e3*np.sqrt(Y[(f>2e4)&(f<3e5)].sum()/1),2))
    return n,"rms 20k-300k mV (a,c1,o2,e4)",r,"LED mA",round(a[:,7].mean()/.12,2)
if __name__=="__main__":
    with Pool(2) as p:
        for r in p.imap(job,[("g2","2n","1e-4","gear"),("g07","0.7n","1e-5","gear"),("t1","1n","1e-5","trap"),("t05","0.4n","1e-5","trap")]): print(*r,flush=True)
