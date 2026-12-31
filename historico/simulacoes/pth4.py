from pth3 import *
def dec(p):
    m=tran(p,9e-6,sinal=False); o=[]
    for a in (2.5e-6,5e-6,8e-6):
        t=np.arange(a,a+.9e-6,1e-10); x=np.interp(t,m[:,0],m[:,1]); x=x-x.mean(); A=abs(np.fft.rfft(x))*2/len(x); f=np.fft.rfftfreq(len(x),1e-10); o.append((A.max()*1e3,f[A.argmax()]/1e6))
    return o
cs=[{**P,"c":c,"ce":c,"lt":lt} for c in ("33p","47p") for lt in (2,3,4,5)]
with ThreadPoolExecutor(4) as ex: R=list(ex.map(dec,cs))
for c,o in zip(cs,R): print(c["c"],c["lt"],["%.4f mV @%.0f"%x for x in o])
def qpsk(a):
    p,j=a; m=tran(p,FIM,jit=j); t=T0+np.arange(int((FIM-T0)/1e-10))*1e-10; x=np.interp(t,m[:,0],m[:,1]); 
    z=x*np.exp(-2j*np.pi*434e6*t)*2; N=5000; z=np.convolve(z,np.ones(N)/N,"same")
    S=[z[int((7.5e-6*(k+1)-.4e-6)/1e-10)] for k in range(4)]
    t0=int(5e-6/1e-10);y=x[t0:t0+20000]; A=abs(np.fft.rfft(y))*2/len(y); f=np.fft.rfftfreq(len(y),1e-10); q=lambda F:20*np.log10(A[abs(f-F*1e6).argmin()]+1e-12)
    ic=-np.interp(np.linspace(5e-6,7e-6,20000),m[:,0],m[:,2]).mean()*1e3
    return np.round(np.abs(S),3),np.round(np.degrees(np.angle(np.array(S)[1:]/np.array(S)[:-1])),1),[round(q(F),1) for F in (430,432,434,436,438,868,1302)],round(ic,1)
cs=[({**P,"c":"47p","ce":"47p","lt":3},0),({**P,"c":"47p","ce":"47p","lt":3},30e-12),({**P,"c":"47p","ce":"47p","lt":3},100e-12),({**P,"c":"47p","ce":"47p","lt":4},0),({**P,"c":"47p","ce":"47p","lt":5},0),({**P,"lt":4},0)]
with ThreadPoolExecutor(4) as ex: R=list(ex.map(qpsk,cs))
for (c,j),o in zip(cs,R): print(c["c"],"lt",c["lt"],"jit",j,*o)
