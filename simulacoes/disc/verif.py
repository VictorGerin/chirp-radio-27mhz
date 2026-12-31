import sys; sys.path.insert(0,'disc'); from fin2 import *
def dois(dRF=0.,**k):
    r=sim(v=1e-5,**k); fr=r["fosc"]*1e6+10.7e6
    # refina fosc com janela
    return r,sim(frf=fr+dRF,**k)
B=dict(CV="100p",Cj="33p",LX=190e-6)
sg=[("RG4 b4 0 100k","RG4 b4 0 47k")]
def m(nome,**k):
    kk={**B,"sub":sg,**k}; v=kk.pop("v",1e-4); dR=kk.pop("dRF",0.); r=sim(v=1e-5,**kk); r=sim(v=v,frf=r["fosc"]*1e6+10.7e6+dR,**kk); print(nome,f(r),flush=True)
