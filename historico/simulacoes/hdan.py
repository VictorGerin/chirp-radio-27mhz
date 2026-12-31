import numpy as np
for n in("sem1","com1","sem03","com03"):
    a=np.load(f"disc/hd_{n}.npy").astype(float); t=a[:,0]*1e6; N=1200 # 12us ~1 ciclo de 84k
    z=(a[:,4])*np.exp(-2j*np.pi*84e3*a[:,0]); w=np.hanning(4*1190);w/=w.sum(); e=2*abs(np.convolve(z-0,w,"same")); 
    bb=np.convolve(a[:,2],np.ones(100)/100,"same"); ref=e[(t>2300)&(t<2500)].mean(); pre=e[(t>330)&(t<370)].mean()
    m=(t>925)&(t<2550); bad=t[m][abs(e[m]/ref-1)>.12]; 
    print(n,"antes %.1f mV depois %.1f mV"%(pre*1e3,ref*1e3),"recupera em us:",(bad.max()-900) if len(bad) else 0,"base min/max",a[:,1].min().round(2),a[:,1].max().round(2),"bb no burst",bb[(t>850)&(t<890)].mean().round(2),"o2 max/min",a[:,4].max().round(2),a[:,4].min().round(2))
    print("  ",[(int(x),round(e[np.argmin(abs(t-x))]*1e3,1)) for x in(950,1000,1050,1100,1200,1400,1600,2000,2400)], "LED mA burst",a[(t>850)&(t<890),5].mean()/.12)
