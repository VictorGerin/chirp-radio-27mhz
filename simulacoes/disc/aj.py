import sys; sys.path.insert(0,'disc'); from verif import B,sg,sim,f
from multiprocessing import Pool
def um(a):
    n,k=a; kk={**B,"sub":sg,"nome":n.replace(" ","_").replace(".","p").replace("/","-"),"T":(80,120),**k}; v=kk.pop("v",2e-3); r=sim(v=1e-5,**kk); r=sim(v=v,frf=r["fosc"]*1e6+10.7e6,**kk); return n+" "+f(r)
J=[(f"Lt{L}",dict(Lt=L*1e-6,Ct=16e-12)) for L in(1.2,1.35,1.5,1.65)]
J+=[(f"Lt{L}Cj100",dict(Lt=L*1e-6,Ct=16e-12,Cj="100p")) for L in(1.35,1.5)]
J+=[(f"Lt{L}ck",dict(Lt=L*1e-6,Ct=16e-12,sub=sg+[("CK c2 b3 100n","CK c2 b3 33p")])) for L in(1.5,1.65,1.8)]
if __name__=="__main__":
    import os; print(os.cpu_count())
    with Pool(os.cpu_count()) as p:
        for r in p.imap(um,J): print(r,flush=True)
