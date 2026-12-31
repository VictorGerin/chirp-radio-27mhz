"""Varias antenas de 27,084 MHz no NEC2: impedancia, modelo RLC, bobina de carga, enlace e modelo de banda larga."""
from nec27 import *; import json
from scipy.optimize import least_squares, brentq
F=27.084; mid=NS//2+1; W0=2*np.pi*F*1e6
def zz(L,f): return entrada(roda([dip(1,0,4,L),"GE -1",SOLO,"LD 5 0 0 0 5.8E7",f"FR 0 1 0 0 {f} 0",f"EX 0 1 {mid} 0 1 0","XQ"],"a"))[0][0]
def z21(L1,L2,D):
    o=roda([dip(1,0,4,L1),dip(2,D,4,L2),"GE -1",SOLO,"LD 5 0 0 0 5.8E7",f"LD 4 2 {mid} {mid} 50 0",f"FR 0 1 0 0 {F} 0",f"EX 0 1 {mid} 0 1 0","XQ"],"b"); Z,P,I1=entrada(o)[0]
    I2=[float(l.split()[8]) for l in o[o.index("CURRENTS AND LOCATION"):].splitlines() if len(l.split())>=9 and l.split()[:2]==[str(NS+mid),"2"]][0]; return I2/abs(I1)*abs(Zs[L2]+50)
Ls=[.25,.5,1.,1.5,2.7]; Zs={L:zz(L,F) for L in Ls}; Ds=np.array([30,60,100,200,300,450,700,1000]); out={}
Q=200.; PMAX=.0174; NRX=10**1.85; NEXT=10**3.7; T0=-174+51
for L in Ls:
    Z=Zs[L]; dX=(zz(L,F+.3).imag-zz(L,F-.3).imag)/(2*np.pi*.6e6); La=(dX+Z.imag/W0)/2; Ca=1/(W0*(W0*La-Z.imag)); Rc=max(-Z.imag,0)/Q if L<2.6 else 0; Lc=max(-Z.imag,0)/W0 if L<2.6 else 0
    eta=Z.real/(Z.real+Rc); g=np.array([20*np.log10(z21(L,L,D)/2/(Z.real+Rc)) for D in Ds]); gt=np.array([20*np.log10(z21(L,2.7,D)/2/np.sqrt((Z.real+Rc)*Zs[2.7].real)) for D in Ds]) if L<2.6 else g
    # SNR: ruido externo passa pela mesma antena (eta), ruido do receptor nao
    def alc(G,p,er,folga=10): 
        n=T0+10*np.log10(NEXT*er+NRX); m=10*np.log10(p)+G-n+4.5-folga; 
        if m[0]<0: return 0
        return float(np.exp(np.interp(0,-m,np.log(Ds)))) 
    nec50=(4*50*Z.real/abs(Z+50)**2)
    ptx=min(PMAX/eta,.37)                 # sobe a potencia ate irradiar o mesmo, no maximo sem atenuador
    bw=F*1e3*2*(Z.real+Rc)/(abs(Z.imag)+1e-9) if L<2.6 else 0
    out[L]=dict(R=Z.real,X=Z.imag,L=La*1e6,C=Ca*1e12,Lc=Lc*1e6,Rc=Rc,eta=eta,direto=nec50,bw=bw,ptx=ptx,d_igual=alc(g,PMAX,eta),d_comp=alc(g,ptx,eta))
    print(L,{k:round(v,4) for k,v in out[L].items()})
json.dump(out,open("ant.json","w"))
# --- banda larga, dipolo 2,70
f=np.concatenate([np.arange(5,30,1.),np.arange(30,75,1.5)]); Zn=np.array([zz(2.7,q) for q in f]); w=2*np.pi*f*1e6
def Zfoster(x,w): C0,Li,R1,f1,q1=np.exp(x); w1=2*np.pi*f1*1e6; return 1/(1j*w*C0*1e-12)+1j*w*Li*1e-6+R1/(1+1j*q1*(w/w1-w1/w))
r=min((least_squares(lambda x:np.concatenate([((Zfoster(x,w)-Zn)/(abs(Zn)+30)).real,((Zfoster(x,w)-Zn)/(abs(Zn)+30)).imag]),np.log([10,a,1000,50,b])) for a in(.5,1.5) for b in(3,6)),key=lambda r:r.cost); C0,Li,R1,f1,q1=np.exp(r.x); w1=2*np.pi*f1*1e6
print("5 elementos: C0 %.2f pF, Ls %.3f uH, em serie com R1 %.0f // L1 %.3f uH // C1 %.2f pF"%(C0,Li,R1,R1/q1/w1*1e6,q1/R1/w1*1e12))
o=out[2.7]; Zser=o["R"]+1j*w*o["L"]*1e-6+1/(1j*w*o["C"]*1e-12); Zf=Zfoster(r.x,w)
for q in(10,20,27,35,45,54,63): i=np.argmin(abs(f-q)); print(f[i],"NEC",Zn[i].round(0),"serie",Zser[i].round(0),"5 el.",Zf[i].round(0))
np.savez("bl.npz",f=f,Zn=Zn,Zser=Zser,Zf=Zf)
