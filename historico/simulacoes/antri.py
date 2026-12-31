import sys; sys.path.insert(0,'disc'); import numpy as np; from tri import fase,TS
from scipy.signal import resample_poly
rng=np.random.default_rng(1); FS=9e6/14
def adc(a,ruido=True):   # amostra a 643 kS/s com ruido do ADC e da antena/circuito
    t=np.arange(0,a[-1,0],1/FS); y=np.interp(t,a[:,0],a[:,1])   # 2f de 9 MHz ja quase nula
    if ruido: y=y+1.2e-3*rng.standard_normal(len(t))+300*18e-9*np.sqrt(FS)*rng.standard_normal(len(t))*1
    return t,np.round(np.clip(y,0,3.3)/3.3*4095)/4095*3.3
def fft128(t,y,t0,N=128,ov=4):   # chirp base invertido, janela em t0
    m=(t>=t0)&(t<t0+TS); x=t[m]-t0; v=y[m]-np.median(y[m]); u0=0; b=v*np.exp(-2j*np.pi*fase(0,x)); 
    M=len(b); F=np.fft.fft(b,M*ov)/M*2; f=np.fft.fftfreq(M*ov,1/FS); q=[]
    for k in np.arange(0,N,.25):
        s=0
        for al in(0,-128): i=int(np.argmin(abs(f-(k+al)*125))) if False else int(round((k+al)*125/(FS/(M*ov))))%(M*ov); s=s+abs(F[i])
        q.append(s)
    return np.array(q)*1e3
if __name__=="__main__":
    for n,sy in(("perto_5",40),("perto_20",40),("perto_80",40),("col_igual",40),("col_metade",40),("col_quarto",40)):
        t,y=adc(np.load(f"disc/tri_{n}.npy")); q=fft128(t,y,.6e-3); k=q.argmax()/4; r=q.copy(); i=q.argmax(); d=np.minimum((np.arange(512)-i)%512,(i-np.arange(512))%512); print(n,"pico",k,q.max().round(1),"2o",(q*(d>12)).argmax()/4,(q*(d>12)).max().round(1),"mediana",np.median(q).round(2),"pp",np.ptp(y[t>1e-3]).round(2))
    ev=dict(a=[("Clara 1",9.6),("Clara 2",17.6),("Bob",26.6)],b=[("Alice",.6),("Clara 1",9.6),("Clara 2",17.6)],c=[("Alice",.6),("Bob",26.6)])
    for n in "abc":
        t,y=adc(np.load(f"disc/tri_{n}.npy"))
        for nome,t0 in ev[n]:
            q=fft128(t,y,t0*1e-3); i=q.argmax(); d=np.minimum((np.arange(512)-i)%512,(i-np.arange(512))%512); print(n,"ouve",nome,"pico em",i/4,"%.1f mV"%q.max(),"maior outro %.1f"%(q*(d>12)).max(),"mediana %.2f"%np.median(q),flush=True)
