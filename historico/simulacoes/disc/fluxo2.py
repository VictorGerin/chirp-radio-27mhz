import sys; sys.path.insert(0,'disc'); from fluxo import *; from multiprocessing import Pool
SN={10:22.6,20:10.6,30:3.6,40:-1.4,50:-5.3,60:-8.5}
def a(x):
    d,sd=x; o=roda(SN[d],20,1000+sd); return d,o["acq"],o["ok"].mean(),o["t"],o["ppm"]
def b(x):
    n,d,np_,ra,ppm=x; o=roda(SN[d],np_,7,ra,ppm); return n,d,o["acq"],o["ok"],o.get("k"),ppm
if __name__=="__main__":
    with Pool(2) as p:
        J=[("rastreia",d,10000,True,40.) for d in(20,30,40,50)]+[("sem",20,300,False,q) for q in(40.,10.)]+[("rastreia",20,300,True,40.)]
        R=p.map(b,J,chunksize=1)
        for n,d,q,ok,k,ppm in R: print(n,d,"m ppm",ppm,"acq",q,"perdidos",int((~ok).sum()),"de",len(ok),"1a falha",int((~ok).argmax()) if (~ok).any() else None,"k",None if k is None else (k[0],k[-1]),flush=True)
        r=p.map(a,[(d,s) for d in SN for s in range(200)])
        for d in SN:
            q=[x for x in r if x[0]==d]; print(d,"m: achou",sum(x[1] for x in q),"/200  t mediano %.2f p95 %.2f"%(np.median([x[3] for x in q if x[1]] or [0]),np.percentile([x[3] for x in q if x[1]] or [0],95)),"pacotes ok apos achar %.3f"%np.mean([x[2] for x in q if x[1]] or [0]),"pior",min([x[2] for x in q if x[1]] or [0]),flush=True)
    import pickle; pickle.dump((R,r),open("disc/fluxo.pkl","wb"))
