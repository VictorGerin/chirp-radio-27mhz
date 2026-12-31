from clas import *; import clas
R,La,Ca=74.9,4.077e-6,8.53e-12
Za=lambda f:R+1j*(2*np.pi*np.abs(f)*La-1/(2*np.pi*np.abs(f)*Ca))
f=np.array([27.0215e6,27.084e6,27.1465e6]); print("Z antena no canal",Za(f).round(1))
def Ptx(carga): # potencia na resistencia da antena por V^2 de fonte
    h=rede(f,rtx(CT),8,RO,carga,1,8); return abs(h/carga)**2*np.real(carga)
p50=Ptx(50.+0*f); pa=Ptx(Za(f)); print("TX com antena / 50 ohm, dB (inicio, centro, fim do canal):",(10*np.log10(pa/p50)).round(2))
def H(F,t): return rede(F,rent(t),3,Za(F),1500.)*np.sqrt(R/50)
h50=Hent(f,TE); ha=H(f,TE); print("RX sem reajuste, dB:",(20*np.log10(abs(ha/h50))).round(2))
r=min((minimize(lambda x:-abs(H(np.array([FC]),np.array(x)*1e-12)[0]),(a,b),method="Nelder-Mead") for a in(48,55) for b in(60,68)),key=lambda r:r.fun).x*1e-12; print("RX reajustado, dB:",(20*np.log10(abs(H(f,r)/h50))).round(2),"trimmers",(TE*1e12).round(1),"->",(r*1e12).round(1))
g=np.arange(22e6,33e6,1e4); a=20*np.log10(abs(H(g,r))); k=g[a>a.max()-3]; print("banda RX com antena",k[0]/1e6,k[-1]/1e6)
# cadeia inteira: aplica a resposta relativa do TX com antena ao fasor e usa o RX com antena
rng=np.random.default_rng(4); S=rng.integers(0,N,20); z=fasor(transmite(pino(S))); fz=np.fft.fftfreq(len(z),1/FB)+F0
G=np.arange(F0-1.13e6,F0+1.13e6,5e3); rel=(rede(G,rtx(CT),8,RO,Za(G),1,8)/Za(G)*np.sqrt(R))/(rede(G,rtx(CT),8,RO,50.,1,8)/50*np.sqrt(50)); za=np.fft.ifft(np.fft.fft(z)*(np.interp(fz,G,rel.real)+1j*np.interp(fz,G,rel.imag)))
h0=clas.HE.copy(); hA=H(F0+GF,r)
for p in(-90,-91,-92,-93):
    o=[]
    for zz,hh in((z,h0),(za,hA)): clas.HE=hh; o.append(np.mean([(decodifica(bb(recebec(zz,p,TE,ppm_lo=rng.uniform(-30,30),ppm_st=rng.uniform(-30,30),rng=rng)),20)!=S).mean() for _ in range(150)]))
    print(p,"erro 50 ohm %.4f | antena RLC nas duas pontas %.4f"%tuple(o))
