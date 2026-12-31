"""Mesmas amostras no codigo C (inteiros) e em ponto flutuante de 64 bits."""
import sys; from sim import *
import re
tb=open("tabelas.h").read(); fm=[int(x) for x in re.search(r"fir_meio\[\d+\] = \{(.*?)\}",tb,re.S)[1].split(",")]; hf=np.array(fm+fm[-2::-1],float); hf/=hf.sum()
L.radio_janela.argtypes=[C.c_void_p,C.c_uint32,C.c_int,C.c_int32]
n=np.arange(128); base=np.exp(-2j*np.pi*(n*n/256-n/2))
def lt(a):
    d,seed=a; r=np.random.default_rng([seed,int(d),9]); A=Ed(d)*G; ec=ef=dif=0; er=[]; M=1500
    for q in range(M):
        sy=[int(x) for x in r.integers(0,128,3)]; NN=5120*3; ph,_=onda(sy,[1]*3,0,0,0.,NN); x=adc(A*np.cos(2*np.pi*(ph+r.random())),r)
        R=novo(); L.radio_adc(C.byref(R),x,NN); L.radio_janela(C.byref(R),640,1,0); L.fft128(R.x,R.y); X=np.array(R.x)+1j*np.array(R.y); kc=abs(X).argmax()
        v=x*(3.3/4096)*np.exp(-2j*np.pi*np.arange(NN)/8); b=v.reshape(-1,8).sum(1)/4
        z=np.array([b[640+5*i-22:640+5*i+23]@hf for i in n]); F=np.fft.fft(z*base); kf=abs(F).argmax()
        ec+=kc!=sy[1]; ef+=kf!=sy[1]; dif+=kc!=kf; er.append(np.sqrt((abs(X/65536-F)**2).mean()/(abs(F)**2).mean()))
    return d,M,ec,ef,dif,np.median(er)
if __name__=="__main__":
    with Pool(1) as p:
        for d in(150,200,225,250):
            z=np.array(p.map(lt,[(d,k) for k in range(2)])); print(d,"m simbolos",int(z[:,1].sum()),"erro C %.2f%%"%(z[:,2].sum()/z[:,1].sum()*100),"flutuante %.2f%%"%(z[:,3].sum()/z[:,1].sum()*100),"decisoes diferentes",int(z[:,4].sum()),"erro numerico %.1f dB"%(20*np.log10(z[:,5].mean())),flush=True)
