import numpy as np
from scipy.signal import firwin,fftconvolve
P=2*np.pi;T0=.6e-3
def cph(s,t): u0=s*125; tw=(16e3-u0)/2e6; return u0*t+1e6*t*t-8e3*t-16e3*np.maximum(t-tw,0)
R={}
for n in("nada","ouve","fala","ouve_fraco","fala_forte"):
    a=np.load(f"disc/colb_{n}.npy"); t=a[:,0]-T0; y=a[:,1]; print(n,"DC",y[t>1e-3].mean().round(2),"pp",np.ptp(y[t>1e-3]).round(3))
    m=(t>=.0e-3)&(t<8e-3); t=t[m]; y=y[m]; mm=t>.6e-3; fs=1/(t[1]-t[0])
    h=firwin(6001,12e3,fs=fs); dem=lambda f0:2*fftconvolve((y-y[mm].mean())*np.exp(-1j*P*f0*t),h,"same")
    z=dem(84e3); w=(t>.7e-3)
    N=int(8e-3*fs); 
    def pos(sg,f): # potencia em cada uma das 128 posicoes (chirp base)
        b=np.where(w,z if sg>0 else np.conj(z),0)*np.exp(-1j*P*(cph(0,t))); F=np.fft.fft(b,N)/w.sum(); k=np.fft.fftfreq(N,1/fs); q=np.zeros(128)
        for i in range(128):
            for al in(0,-128): q[i]+=0
        idx=np.round(k*8e-3).astype(int); A=abs(F); s=(idx>-129)&(idx<129); np.add.at(q,idx[s]%128,A[s]); return q
    # espectro de saida ate 200k
    S=abs(np.fft.rfft(np.where(w,(y-y[mm].mean())*1,0)*1,N*1))/w.sum()*2; f=np.fft.rfftfreq(N,1/fs)
    q1,q2=pos(1,0),pos(-1,0); low=S[(f>300)&(f<20e3)]; ban=S[(f>74e3)&(f<94e3)]
    R[n]=dict(t=t,z=z,q=q1,q2=q2,f=f,S=S,y=y)
    print("  +: pico",q1.argmax(),q1.max()*1e3,"mV resto rms",np.sqrt((np.delete(q1,q1.argmax())**2).mean())*1e3,"-: pico",q2.argmax(),q2.max()*1e3,"resto",np.sqrt((np.delete(q2,q2.argmax())**2).mean())*1e3,"| banda baixa rms mV",np.sqrt((low**2).sum()/2)*1e3,"banda 84k",np.sqrt((ban**2).sum()/2)*1e3)
if __name__=="__main__":
    np.save("disc/colb_R.npy",R,allow_pickle=True)
