"""ngspice: circuito completo do receptor recebendo um pacote inteiro; a saida do PA0 vai para o codigo C."""
import sys,os,subprocess; os.chdir("/home/claude/t"); sys.path[:0]=["disc","fw"]
from pix import net; from sim import *
P="6.283185307179586"; dd=bytes([40]); s,t=monta(dd); T0=1.2e-3; ppm=15; TSx=TS/(1+ppm*1e-6)
def run(k):
    nome,E=k; o=[]
    for q in range(len(s)):
        a=T0+q*TSx; x=f"(time-{a:.10g})"; g=f"(u({x})-u({x}-{TSx:.10g}))"; m=BW/TS/2
        if t[q]>0: f0=s[q]*BW/128-BW/2; ph=f"{f0:.9g}*{x}+{m:.10g}*{x}*{x}-{BW:.10g}*max({x}-{(128-s[q])/128*TS:.10g},0)"
        else: ph=f"{BW/2:.9g}*{x}-{m:.10g}*{x}*{x}"
        o.append(f"{E:.5g}*{g}*sin({P}*({27e6*(1+ppm*1e-6)+FI:.4f}*{x}+{ph}))")
    c=net(C=150e-12).replace("VRF rf 0 dc 0 ac 1 sin(0 0.0003 27084000.0)","BRF rf 0 V="+"+".join(o)); assert "BRF" in c
    p=f"disc/circ_{nome}"; T=T0+len(s)*TS+2.5e-3
    open(p+".cir","w").write(c+f".save v(o2)\n.option reltol=1e-4 method=trap\n.tran 100n {T} 0 1.5n uic\n.control\nrun\nlinearize v(o2)\nwrdata {p}.txt v(o2)\n.endc\n.end\n")
    r=subprocess.run(["ngspice","-b",p+".cir"],capture_output=True,text=True); a=np.loadtxt(p+".txt"); np.save(p+".npy",a[:,:2]); os.remove(p+".txt"); return nome,a.shape,E
if __name__=="__main__":
    print(s,t)
    with Pool(2) as p:
        for r in p.imap(run,[("30m",Ed(30)),("80m",Ed(80))]): print(r,flush=True)
    print("FIM",flush=True)
