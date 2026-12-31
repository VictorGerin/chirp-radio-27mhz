"""Alcance com visada: direto + refletido + onda de superficie (Norton), polarizacao vertical, terra plana."""
import numpy as np
from scipy.special import wofz
f=27.03e6; lam=3e8/f; k=2*np.pi/lam; er=13-1j*.005/(2*np.pi*f*8.854e-12)
def perda(d,h1,h2):
    r1=np.hypot(d,h1-h2); r2=np.hypot(d,h1+h2); s=(h1+h2)/r2; c2=1-s*s; q=np.sqrt(er-c2); R=(er*s-q)/(er*s+q); D=q/er
    p=-1j*k*r2/2*(s+D)**2; F=1-1j*np.sqrt(np.pi*-p*-1+0j)*0 if False else None
    w=np.sqrt(p+0j); w=np.where(w.imag>0,-w,w); F=1-1j*np.sqrt(np.pi)*w*wofz(-w)   # exp(-w^2)erfc(jw)
    v=np.exp(-1j*k*r1)/r1*(d/r1)**2+(R+(1-R)*F)*np.exp(-1j*k*r2)/r2*(d/r2)**2; return -20*np.log10(abs(v)*lam/4/np.pi)
d=np.geomspace(20,60000,6000); L=perda(d,4,4)
print("verif.: assintota surperficie, perda em 100,400,1000,3000 m",[round(float(perda(np.array([x]),4,4)[0]),1) for x in(100.,400.,1000.,3000.)],"espaco livre",[round(20*np.log10(4*np.pi*x/lam),1) for x in(100,400,1000,3000)])
EIRP=10*np.log10(.030); 
for amb,Fa in(("cidade",76.8),("residencial",72.5),("rural",67.2)):
    F=10*np.log10(10**((Fa-27.7*np.log10(27.03))/10)+10**1.7); S7=-174+51+F-6
    for nome,S in(("SF7",S7),("SF12",S7-12.5)):
        o=[]
        for h in((4,4),(4,15),(30,30)):
            Pr=EIRP+2.15-perda(d,*h)
            for m in(0,10): i=np.flatnonzero(Pr-m>S); o.append(int(d[i[-1]]) if len(i) else 0)
        print(f"{amb:12s}{nome:5s} sens {S:6.1f} dBm | 4/4 m: {o[0]} (com margem 10 dB {o[1]}) | 4/15: {o[2]} ({o[3]}) | 30/30: {o[4]} ({o[5]})")
