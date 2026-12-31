import numpy as np
# transmissor minimo: PA8 - Rs - tanque(L,C) - L5 - antena curta (dipolo 2x0,5 m)
FC=27.084e6; Vh={1:2*3.3/np.pi,3:2*3.3/np.pi/3,5:2*3.3/np.pi/5,7:2*3.3/np.pi/7,9:2*3.3/np.pi/9}
def campo(f,V,Rs,L,C,L5,QL=100,Q5=200,ro=20,extra=None):
    w=2*np.pi*f; Rr=3.74*(f/FC)**2; Xa=-2231.7*FC/f
    Zb=Rr+1j*Xa+1j*w*L5+w*L5/Q5*(FC/f)**.5
    Yt=(1j*w*C if C else 0)+(1/(1j*w*L+w*L/QL) if L else 0); Z=1/(Yt+1/Zb)
    I=V*Z/(Z+Rs+ro)/Zb; P=abs(I)**2/2*Rr; return P, np.sqrt(30*P)/3*1e6   # W, uV/m a 3 m
for Rs in(100,150,220,270,330):
  for L,C,n in((None,None,"so L5"),(.22e-6,150e-12,"tanque .22/150p"),(.22e-6,330e-12,".22/330p"),(.44e-6,82e-12,".44/82p")):
    LL=np.linspace(12e-6,14.5e-6,2001); e=np.array([campo(FC,Vh[3],Rs,L,C,x)[1] for x in LL]); L5=LL[e.argmax()]
    o=[campo(k*9e6,Vh[k],Rs,L,C,L5)[1] for k in(1,5,7,9)]
    print(Rs,n,"L5 %.2f"%(L5*1e6),"P %.4f mW campo %.0f uV/m"%(campo(FC,Vh[3],Rs,L,C,L5)[0]*1e3,e.max()),"9/45/63/81 MHz uV/m",np.round(o),"L5+-5%% dB %s"%np.round([20*np.log10(campo(FC,Vh[3],Rs,L,C,L5*x)[1]/e.max()) for x in(.95,1.05)],1))
