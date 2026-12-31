import json,numpy as np,contextlib,io
with contextlib.redirect_stdout(io.StringIO()): from gfft import *
R=json.load(open("nec_dist.json")); DD=np.array(R["d"]); rng=np.random.default_rng(5); G=320
def sin2(E,s,r): 
    nc=np.hypot(18e-9,6.5e-9)*np.sqrt(FS/2)*G; y=2.21+E*G*np.cos(2*np.pi*(fase(s,t)+r.random()))+nc*r.standard_normal(N)+1.2e-3*r.standard_normal(N); return np.round(np.clip(y,0,3.3)/3.3*4095)/4095*3.3
if __name__=="__main__":
    out={}
    for d in(30,60,100,150,200,250,300):
        E=np.exp(np.interp(np.log(d),np.log(DD),np.log(R["cm"]))); e=0
        for q in range(300): s=int(rng.integers(128)); e+=barras(sin2(E,s,rng)).argmax()!=s
        out[d]=(E,e/3); print(d,"E %.2f uV PA0 %.2f mV erros %.1f%%"%(E*1e6,E*G*1e3,e/3),flush=True)
    json.dump({str(k):v for k,v in out.items()},open("nec_err.json","w"))
