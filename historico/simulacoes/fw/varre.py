from sim import *
if __name__=="__main__":
    o={}
    with Pool(2) as p:
        for d in(30,60,100,125,150,175,185,200,215,225,250):
            z=np.array(p.map(lote,[(d,900+k,500,3,20) for k in range(8)])); n=z[:,1].sum(); o[d]=100*(1-z[:,2].sum()/n); print(d,n,"certos",z[:,2].sum(),"perda %.2f%%"%o[d],"falsos aceitos",z[:,3].sum(),"CRC ruim",z[:,5].sum(),"atrasos",z[:,6].sum(),flush=True)
    json.dump(o,open("perda.json","w"))
