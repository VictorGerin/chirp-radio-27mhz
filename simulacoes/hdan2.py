import numpy as np
for n in("L1","L03","L1c3","L003"):
    try:a=np.load(f"disc/hd_{n}.npy").astype(float)
    except Exception as x: print(n,x); continue
    t=a[:,0]*1e6
    z=a[:,2]*np.exp(-2j*np.pi*84e3*a[:,0]); w=np.hanning(4760);w/=w.sum(); e=2*abs(np.convolve(z,w,"same"))
    ref=e[(t>5500)&(t<6400)].mean(); m=(t>930)&(t<6400); b=t[m][abs(e[m]/ref-1)>.12]; g=t[m][e[m]>ref/2]
    print(n,"ref %.1f mV"%(ref*1e3),"metade em",g.min()-900,"±1dB em",(b.max() if len(b) else 900)-900,[(x,round(e[np.argmin(abs(t-x))]*1e3,1)) for x in range(1000,6400,400)],"bb",[round(a[np.argmin(abs(t-x)),1],3) for x in(380,890,1300,1700,2500,4000,6000)])
