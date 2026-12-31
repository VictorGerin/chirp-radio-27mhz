import contextlib,io,numpy as np,json
with contextlib.redirect_stdout(io.StringIO()): exec(open("uma.py").read().split("Zc=zz(")[0])
DS=[1,2,3,5,7,10,15,20,30,45,60,80,100,150,200,300]
R={}
Zc=zz(v2(1,.3,.05,0),1); Zm=zz(v2(1,.3,.8,0),1); I=dict(mesa=4.379e-3*.974,carro=3.922e-3*.974)
R["mc"]=[emf(v2(11,.3,.8,d),11,1,v2(1,.3,.05,0),1,Zc)*I["mesa"] for d in DS]
R["cm"]=[emf(v2(1,.3,.05,0),1,1,v2(11,.3,.8,d),11,Zm)*I["carro"] for d in DS]
R["mm"]=[emf(v2(11,.3,.8,d),11,1,v2(1,.3,.8,0),1,Zm)*I["mesa"] for d in DS]
P0=PISO; PISO="GN -1"; import re
_z=emf.__code__
def livre(d):
    g=v2(11,.3,.8,d)+v2(1,.3,.8,0); Z=entrada(roda(v2(1,.3,.8,0)+["GE 0","GN -1","LD 5 0 0 0 5.8E7",f"FR 0 1 0 0 {F} 0","EX 0 1 1 0 1 0","XQ"],"u"))[0][0]
    o=roda(g+["GE 0","GN -1","LD 5 0 0 0 5.8E7","LD 4 1 1 1 50 0",f"FR 0 1 0 0 {F} 0","EX 0 11 1 0 1 0","XQ"],"u"); I1=entrada(o)[0][2]
    c=[l.split() for l in o[o.index("CURRENTS AND LOCATION"):].splitlines()]; k=[q for q in c if len(q)>=9 and q[1]=="1"][0]; return float(k[8])/abs(I1)*abs(Z+50)
R["livre"]=[livre(d)*I["mesa"] for d in DS]; R["d"]=DS; json.dump({k:[float(x) for x in v] for k,v in R.items()},open("nec_dist.json","w"))
print("d     mesa>carro carro>mesa mesa>mesa livre  regra antiga (uV)")
for i,d in enumerate(DS): print(d,*[round(R[k][i]*1e6,2) for k in("mc","cm","mm","livre")],round(560*(3/d)**2,2))
for k in("mc","mm","livre"): v=np.array(R[k]); print(k,"expoente local",np.round(-np.diff(np.log(v))/np.diff(np.log(DS)),2))
for n in("q_100_0.22_150","mesa"):
    a=np.loadtxt(f"disc/{n}.txt"); t=a[:,0]; y=a[:,5]; h=np.hanning(len(t))*2; print(n,"G",abs(2*np.mean((y-y.mean())*h*np.exp(-2j*np.pi*84e3*t)))/3e-4)
