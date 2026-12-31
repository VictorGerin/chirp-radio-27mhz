"""Antenas pequenas em veiculo, 27,084 MHz: vareta sobre chassi (carrinho, drone) e espira. Base: dipolo com bobina, 0,5 m por braco."""
from nec27 import *; import json
from clas import rede,minimize,HE,GF,FC
F=27.084; W0=2*np.pi*F*1e6; PISO="GN 2 0 0 0 6 0.01"; NB=21; kT=4e-21
def base(tag,x,h=1.2,L=.5): return f"GW {tag} {NB} {x} 0 {h-L} {x} 0 {h+L} .0009"
def vareta(t,l,h,baixo=False):
    n=max(int(round(l/.015)),5)|1; s=-1 if baixo else 1; return [f"GW {t} {n} 0 0 {h} 0 0 {h+s*l:.4f} .0007",f"GW {t+1} 5 0 0 {h} .1 0 {h} .002",f"GW {t+2} 5 0 0 {h} -.1 0 {h} .002",f"GW {t+3} 3 0 0 {h} 0 .05 {h} .002",f"GW {t+4} 3 0 0 {h} 0 -.05 {h} .002"],1
def espira(t,h,a=.2,b=.1): return [f"GW {t} 11 {-a/2} 0 {h} {a/2} 0 {h} .0009",f"GW {t+1} 5 {a/2} 0 {h} {a/2} 0 {h+b} .0009",f"GW {t+2} 11 {a/2} 0 {h+b} {-a/2} 0 {h+b} .0009",f"GW {t+3} 5 {-a/2} 0 {h+b} {-a/2} 0 {h} .0009"],6
def nseg(c): return sum(int(q.split()[2]) for q in c)
fim=lambda f:["GE -1",PISO,"LD 5 0 0 0 5.8E7",f"FR 0 1 0 0 {f} 0"]
def Zv(g,s,f=F): return entrada(roda(g+fim(f)+[f"EX 0 {g[0].split()[1]} {s} 0 1 0","XQ"],"v"))[0][0]
Zb=entrada(roda([base(9,0)]+fim(F)+[f"EX 0 9 {NB//2+1} 0 1 0","XQ"],"v"))[0][0]
def Z21(g,s,Zc,D):
    t=g[0].split()[1]; o=roda(g+[base(9,D)]+fim(F)[:3]+[f"LD 4 {t} {s} {s} 50 0",f"FR 0 1 0 0 {F} 0",f"EX 0 9 {NB//2+1} 0 1 0","XQ"],"v"); I1=entrada(o)[0][2]
    I2=[float(l.split()[8]) for l in o[o.index("CURRENTS AND LOCATION"):].splitlines() if len(l.split())>=9 and l.split()[0]==str(s) and l.split()[1]==t][0]; return I2/abs(I1)*abs(Zc+50)
VN=1.69*np.sqrt(400*kT*10**1.85); PB=1.74e-5; EXTRA=10.; NEXT=10**5.2; D=[3,5,10,20,30]
def Hdir(f,Z,t): return rede(f,[("L",1,0,.47e-6),("C",1,0,t[0]),("C",1,2,3.3e-12),("L",2,0,.47e-6),("C",2,0,t[1]+3e-12)],2,Z,1500.)
def RADF(l):
    # resistencia de radiacao em espaco livre, sem perda do cobre
    if l: g=vareta(1,l/100,1.5)[0]; k=1
    else: g,k=espira(1,1.5)
    o=roda(g+["GE 0","GN -1",f"FR 0 1 0 0 {F} 0",f"EX 0 1 {k} 0 1 0","XQ"],"v"); return entrada(o)[0][0].real
print("base",Zb,"Rrad livre 10,15,20,30,espira",[round(RADF(q),4) for q in(10,15,20,30,0)]); res={}
for nome,(g,s) in {"carrinho 10 cm":vareta(1,.10,.05),"carrinho 15 cm":vareta(1,.15,.05),"carrinho 20 cm":vareta(1,.20,.05),"carrinho 30 cm":vareta(1,.30,.05),"drone 15 cm":vareta(1,.15,1.5,True),"drone 30 cm":vareta(1,.30,1.5,True),"espira 20x10 carrinho":espira(1,.05)}.items():
    Z=Zv(g,s); l=float(nome.split()[1]) if nome[0]!='e' else 0; RR=min(Z.real,RADF(l)); L1=(Zv(g,s,F+.5).imag-Zv(g,s,F-.5).imag)/(2*np.pi*1e6); La=(L1+Z.imag/W0)/2; v=[Z21(g,s,Z,q) for q in D]; I=np.sqrt(2*PB/Zb.real); cap=1/(W0*(W0*La-Z.imag)) if Z.imag<0 else 0
    if Z.imag<0:
        r=min((minimize(lambda x:-abs(Hdir(np.array([FC]),Z,np.array(x)*1e-12)[0]),(a,b),method="Nelder-Mead") for a in(60,68) for b in(60,68)),key=lambda r:r.fun); h=-r.fun; tr=r.x
        fv=np.array([FC-62.5e3,FC,FC+62.5e3]); 
        Zf=Z.real+1j*(Z.imag+(fv-FC)*2*np.pi*L1); hb=abs(Hdir(fv,Zf,tr*1e-12)); borda=20*np.log10(hb.min()/hb.max())
        i50=1.69*0  # ligacao errada: direto na entrada de 50 ohm
        e50=4*50*Z.real/abs(Z+50)**2
    else: # espira: sintonizada por capacitor em serie, casada com perda ideal
        h=1.69*np.sqrt(50/Z.real); tr=[0,0]; borda=0; e50=4*50*Z.real/abs(Z+50)**2
    m=[]; m0=[]
    for q in v:
        Vs=q*I*10**(-EXTRA/20); ve2=8*RR*kT*NEXT; snr=(Vs*h)**2/((ve2*h*h+VN**2)*125e3); m.append(10*np.log10(snr)+4.5)
        P50=Vs**2/8/Z.real*e50; m0.append(10*np.log10(P50/(kT*125e3*(NEXT*e50*RR/Z.real+10**1.85)))+4.5)
    # transmitindo do veiculo com bobina (Q=100), sem atenuador
    Rc=abs(Z.imag)/100 if Z.imag<0 else 0; eta=RR/(Z.real+Rc+(.15 if Z.imag>0 else 0))
    res[nome]=dict(R=Z.real,X=Z.imag,C=cap*1e12,Lc=-Z.imag/W0*1e6,m=m,m0=m0,eta=eta,tr=list(map(float,tr)),h=h,borda=borda); print(nome,"Z",np.round(Z,3),"C %.2f pF bobina %.0f uH"%(cap*1e12,-Z.imag/W0*1e6),"| trims",np.round(tr,1),"H %.2f"%h,"borda %.1f"%borda,"| folga direto no tanque",np.round(m),"| folga na entrada de 50",np.round(m0),"| eta tx %.3f"%eta)
json.dump(res,open("vei.json","w"))
