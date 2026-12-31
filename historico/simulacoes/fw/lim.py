import sys,ctypes; import sim; from sim import *
if __name__=="__main__":
    with Pool(2) as p:
        for d in(30,175,200):
            z=np.array(p.map(lote,[(d,50+k,500,3,20) for k in range(4)])); print(sys.argv[1],d,"certos %.1f%%"%(z[:,2].sum()/20),"falsos",z[:,3].sum(),"alarmes",z[:,4].sum(),"CRC ruim",z[:,5].sum(),"atrasos",z[:,6].sum(),flush=True)
