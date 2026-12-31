import sys; sys.path.insert(0,'disc'); import v3; from v3 import *
o=v3.corpo
def corpo(cv,Lt,Ct,**k):
    s=o(cv,Lt,Ct,**k)
    for a,b in(("C5 b1 e1 100p","C5 b1 e1 82p"),("C6 e1 0 100p","C6 e1 0 82p"),("CV xg 0 100p","CV xg 0 82p"),("300p","330p"),("CO out 0 100p","CO out 0 82p")): s=s.replace(a,b)
    return s
v3.corpo=corpo
def ac1(cv,L1,L2):
    s="a\n"+corpo(cv,1.7e-6,15e-12,osc=False,Cinj="33p").replace("L1 a1 l1 4.4e-07",f"L1 a1 l1 {L1}").replace("L2 a2 l2 4.4e-07",f"L2 a2 l2 {L2}")+".control\nac lin 3 27.0215e6 27.1465e6\nwrdata disc/m.txt vdb(b2)\n.endc\n.end\n"
    open("disc/m.cir","w").write(s); subprocess.run(["ngspice","-b","disc/m.cir"],capture_output=True); return np.loadtxt("disc/m.txt")[:,1]
cv=np.array([18e-12,5.5e-12,22e-12])
r=min((minimize(lambda x:-ac1(cv,x[0]*1e-6,x[1]*1e-6)[1],(a,b),method="Nelder-Mead",options=dict(maxiter=90)) for a in(.42,.48) for b in(.42,.48)),key=lambda r:r.fun)
print("L1 L2",r.x.round(3),"V base/ant %.3f (antes .17)"%10**(-r.fun/20),"canal",ac1(cv,*r.x*1e-6)+r.fun)
def corpo2(*a,**k): return corpo(*a,**k).replace("L1 a1 l1 4.4e-07",f"L1 a1 l1 {r.x[0]*1e-6}").replace("L2 a2 l2 4.4e-07",f"L2 a2 l2 {r.x[1]*1e-6}")
v3.corpo=corpo2
for L in(1.6,1.7,1.8): print("Lfi",L,fm(tran(cv,L*1e-6,15e-12,Cinj="33p",nome="mm",b=300)),flush=True)
