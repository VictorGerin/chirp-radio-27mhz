import sys; sys.path.insert(0,'disc'); import numpy as np; from tri import lofile,TS
lofile("disc/lo_sp.txt",[(1e-4,40)],0.,2.2e-3); a=np.loadtxt("disc/lo_sp.txt"); fs=720e6; t=np.arange(int(2e-3*fs))/fs+1e-4; v=np.interp(t,a[:,0],a[:,1])
w=np.hanning(len(t)); V=np.fft.rfft((v-v.mean())*w)/w.sum()*2; f=np.fft.rfftfreq(len(t),1/fs)[1:]; V=V[1:]; W=2*np.pi*f
W0=2*np.pi*27.084e6; Xa=2898; Xc=1/(W0*.5e-12); L2=Xa/(1+Xa/Xc)/W0; Ca=1/(W0*Xa); ZL=1/(1/(1j*W*L2+Xa/200)+1j*W*.5e-12); Za=17+1/(1j*W*Ca)+ZL
Yn=1/(1j*W*.22e-6+W0*.22e-6/100+1/(1j*W*10e-9))+1j*W*150e-12+1/Za; Zs=125+1/(1j*W*10e-9); I=V/(Zs*Yn+1)/Za
Rr=.133*(f/27.084e6)**2; E=np.sqrt(30*abs(I)**2/2*Rr)/3*1e6  # uV/m por raia
def ban(a,b,RBW=1e4):
    df=f[1]-f[0]; m=(f>=a)&(f<b); e2=E[m]**2/1.5; n=int(RBW/df); c=np.convolve(e2,np.ones(n),"same"); i=c.argmax(); return round(float(np.sqrt(c[i])),1),round(float(f[m][i]/1e6),3)
for a,b in((26.96,27.28),(27.05,27.12),(26.0,26.96),(27.28,28.5),(20,26),(28.5,40),(8,10),(40,50),(60,66),(75,85)): print((a,b),"max uV/m em 10 kHz:",*ban(a*1e6,b*1e6))
