"""Velocidade maxima: passa QPSK aleatorio pela resposta real dos filtros do caminho 2 e mede o erro (EVM)."""
import numpy as np, subprocess, tempfile, cam2
cam2.COR=1.0
def H(p):
    n=cam2.net("VP pino 0 DC 0 AC 1","ac lin 4001 394e6 474e6\nwrdata @@ v(saida)",p,True)
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["ngspice","-b"],input=n.replace("@@",d+"/w"),text=True,capture_output=True); m=np.loadtxt(d+"/w")
    return m[:,0],m[:,1]+1j*m[:,2]
f,h=H({"k":.013,"c01":.95e-12}); g=20*np.log10(abs(h)/abs(h).max()); ok=f[g>-3]; print("banda de 3 dB: %.2f a %.2f MHz = %.1f MHz"%(ok[0]/1e6,ok[-1]/1e6,(ok[-1]-ok[0])/1e6))
rng=np.random.default_rng(1)
for per in (70,28,14,10,7,5,4,3,2,1):          # periodos de 14 MHz por simbolo
    Rs=14e6/per; os=32 if per<4 else 16; fs=Rs*os
    N=2000; s=np.exp(1j*np.pi/2*rng.integers(0,4,N)); x=np.repeat(s,os); F=np.fft.fftfreq(len(x),1/fs)+434e6
    Hi=np.interp(F,f,h.real,0,0)+1j*np.interp(F,f,h.imag,0,0); y=np.fft.ifft(np.fft.fft(x)*Hi)
    best=(9,0,0)
    for k in range(4*os):
        z=y[k::os][:N-8]; r=s[:len(z)]; a=np.vdot(r,z)/np.vdot(r,r); e=np.sqrt(np.mean(abs(z/a-r)**2)); q=np.max(abs(np.degrees(np.angle(z/a/r))))
        if e<best[0]: best=(e,q,np.mean(abs(np.angle(z/a/r))>np.pi/4))
    print(f"{Rs/1e6:.2f} Msimb/s = {2*Rs/1e6:.1f} Mbit/s: EVM {100*best[0]:.1f}%, pior fase {best[1]:.0f} graus, simbolos errados {100*best[2]:.1f}%")
