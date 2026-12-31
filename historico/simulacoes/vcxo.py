"""Puxada do cristal de 16,384 MHz no Colpitts do SA612 com varicap (BB910) e bobina em serie."""
import numpy as np
from scipy.optimize import brentq
f0=16.384e6; C1=18e-15; C0=5e-12; Rs=15
# BB910 (aprox.): 38 pF a 0,5 V e 2,5 pF a 28 V
n=np.log(38/2.5)/np.log((28+.7)/(.5+.7)); Cv=lambda V:38e-12*((V+.7)/1.2)**-n
def freq(V,Ls,Ca=47e-12,Cb=47e-12):
    Cs=Ca*Cb/(Ca+Cb)+3e-12; L1=1/((2*np.pi*fs0)**2*C1)
    def X(f): w=2*np.pi*f; xm=w*L1-1/(w*C1); xp=-1/(w*C0); xc=xm*xp/(xm+xp); return xc-1/(w*Cs)-1/(w*Cv(V))+w*Ls
    return brentq(X,fs0*(1+1e-7),fs0*(1+.95*C1/2/C0))
fs0=f0
# calibra fs do cristal para dar 16,384 com 20 pF de carga
fs0=f0/(1+C1/2/(C0+20e-12))
if __name__=="__main__":
    print("Cv 0,3/1,65/3,3/9 V (pF)",[round(Cv(v)*1e12,1) for v in(.3,1.65,3.3,9)])
    for Ls in(0,2.2e-6,4.7e-6):
        F=[freq(v,Ls)-f0 for v in(.3,1.65,3.0,8.5)]; print("Ls uH",Ls*1e6,"desvio Hz em 0,3/1,65/3,0/8,5 V:",np.round(F),"faixa 0,3-3,0 V:",round(F[2]-F[0]),"| ate 8,5 V:",round(F[3]-F[0]))
