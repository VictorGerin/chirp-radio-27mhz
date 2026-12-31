import sys; sys.path.insert(0,'disc'); from pix import net; import subprocess,os,numpy as np
from multiprocessing import Pool
from colb import ph,P,T0
def cph(s,t): u0=s*125; tw=(16e3-u0)/2e6; return u0*t+1e6*t*t-8e3*t-16e3*np.maximum(t-tw,0)
def arq(fn):   # PWM do timer: ciclo de 8 tiques; para girar +45 graus em 27 MHz encurta 3 ciclos... aqui: 1 ciclo de 5 tiques (adianta 3)
    tk=1/72e6; t=0.; q=0; L=[]
    while t<8.7e-3:
        n=8
        if t>T0 and 8*(84e3*(t-T0)+cph(40,t-T0))>=q+.5: n=5; q+=1
        L+=[(t,0),(t+5e-9,3.3),(t+(4 if n==8 else 2.5)*tk,3.3),(t+(4 if n==8 else 2.5)*tk+5e-9,0)]; t+=n*tk
    np.savetxt(fn,np.array(L),fmt="%.11e")
def run(k):
    n,rf,E=k; s=net(C=150e-12); i=s.index("VLO"); j=s.index("\n",i)
    s=s[:i]+'ALO %v([lx]) fsrc\n.model fsrc filesource(file="disc/lo.txt" amploffset=[0] amplscale=[1] timeoffset=0 timescale=1 timerelative=false amplstep=false)'+s[j:]
    R={"nada":"V=0","ouve":f"V={E}*sin({P}*27.00027e6*time)","fala":f"V={E}*sin({P}*(27.00027e6*time+{ph(90,'time')}))"}[rf]
    s=s.replace("VRF rf 0 dc 0 ac 1 sin(0 0.0003 27084000.0)","BRF rf 0 "+R)
    p=f"disc/colc_{n}"; os.path.exists(p+".txt") and os.remove(p+".txt"); open(p+".cir","w").write(s+f".save v(o2)\n.option reltol=1e-4 method=trap\n.tran 50n 8.6m 0 1.5n uic\n.control\nrun\nlinearize v(o2)\nwrdata {p}.txt v(o2)\n.endc\n.end\n")
    r=subprocess.run(["ngspice","-b",p+".cir"],capture_output=True,text=True)
    try: a=np.loadtxt(p+".txt")
    except Exception as x: return n,(r.stdout+r.stderr)[-600:]
    np.save(p+".npy",a[:,:2]); return n,a.shape
if __name__=="__main__":
    arq("disc/lo.txt")
    J=[("nada","nada",0),("ouve","ouve",1e-4),("fala","fala",1e-4),("ouve_fraco","ouve",1e-3)]
    with Pool(2) as p:
        for r in p.imap(run,J): print(*r,flush=True)
