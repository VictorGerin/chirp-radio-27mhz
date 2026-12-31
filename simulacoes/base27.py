from clas import *
W=2*np.pi*FC; Zb=lambda f:3.74+1j*(-2231.7+(f-FC)*2*np.pi*.76e-6*1); Lc=13.25e-6; Rc=W*Lc/200
def P(at,CS,L=Lc,f=np.array([FC-62.5e3,FC,FC+62.5e3]),liga=True):
    c.AT=[("R",5,0,at[0]),("R",5,6,at[1]),("R",6,0,at[0])]; w=2*np.pi*f
    Z=(Rc if L else 0)+1j*w*L+3.74+1j*(-2231.7*FC/f)
    h=rede(f,rtx(CT)+([("C",8,0,CS)] if CS else []),8,RO,Z,1,8); return abs(h/Z)**2*3.74
c.AT=[("R",5,0,82.),("R",5,6,120.),("R",6,0,82.)]; f0=np.array([FC]); ref=abs(rede(f0,rtx(CT),8,RO,50.,1,8)/50)**2*50; k=.01736/ref[0]
print("Rc",Rc)
for at in((82.,120.),(130.,47.),(220.,24.)):
    o=[(P(at,CS,L)[1]*k,L*1e6,CS*1e12) for CS in(150e-12,180e-12,220e-12) for L in np.arange(12.8e-6,13.7e-6,.01e-6)]; b=max(o); print(at,"melhor mW irradiado %.4f com L %.2f uH, Cp %.0f pF"%b,"no canal",(P(at,b[2]*1e-12,b[1]*1e-6)*k).round(4))
print("sem bobina:",P((130.,47.),0,0)*k,"| erro de 1% e 2% na bobina:",P((130.,47.),180e-12,b[1]*1.01e-6)[1]*k,P((130.,47.),180e-12,b[1]*1.02e-6)[1]*k)
