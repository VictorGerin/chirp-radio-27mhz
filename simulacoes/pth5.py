import pth2, pth3, saw434
from pth3 import *
_s=saw434.saw
pth2.saw=lambda n,e,s,**k:_s(n,e,s,f0=433.92e6*(1+(2*np.pi*434e6*20e-12)**2/12),**k)   # compensa o desvio de frequencia do passo de 20 ps
def run(a):
    p,ck,j,nome=a; random.seed(1); pts=[(0,0)];ant=0;tick=0; per=round(7.5e-6/ck/4)*4
    for d in range(4):
        for _ in range(per):
            v=3.3 if (tick-d)%4<2 else 0
            if v!=ant: t=T0+tick*ck+random.gauss(0,j); pts+=[(t,ant),(t+5e-9,v)]; ant=v
            tick+=1
    fim=T0+4*per*ck
    with tempfile.TemporaryDirectory() as d:
        w="\n+ ".join(f"{t:.15e} {v}" for t,v in pts)
        net=circuito(f"VPIN pino_i 0 PWL(\n+ {w} )",f"save v(saida) i(vcc)\ntran 20p {fim} 0 20p\nwrite {d}/r v(saida) i(vcc)",p)
        r=subprocess.run(["ngspice","-b"],input=net,text=True,capture_output=True); m=np.frombuffer(open(d+"/r","rb").read().split(b"Binary:\n",1)[1],float).reshape(-1,3)
    t=T0+np.arange(int((fim-T0)/1e-10))*1e-10; x=np.interp(t,m[:,0],m[:,1]); z=np.convolve(2*x*np.exp(-2j*np.pi*434e6*t),np.ones(5000)/5000,"same")
    S=np.array([z[int((per*ck*(k+1)-.4e-6)/1e-10)] for k in range(4)])
    y=x[50000:70000]; A=abs(np.fft.rfft(y))*2/len(y); f=np.fft.rfftfreq(len(y),1e-10); q=lambda F:20*np.log10(A[abs(f-F*1e6).argmin()]/A[abs(f-434e6).argmin()]+1e-12)
    return f"{nome}: |S|={np.round(abs(S),2)} V, P={abs(S).mean()**2/100*1e3:.2f} mW, passos={np.round(np.degrees(np.angle(S[1:]/S[:-1])),1)}, dBc 430/438={q(430):.0f}/{q(438):.0f} 406/462={q(406):.0f}/{q(462):.0f} 868={q(868):.0f}, Icc={-m[len(m)//2:,2].mean()*1e3:.0f} mA"
b={**P,"c":"47p","ce":"47p","lt":3}
cs=[(b,125e-9,0,"HSE 8 MHz, 5 est."),(b,125e-9,10e-12,"idem jitter 10 ps"),({**b,"lt":4},125e-9,0,"idem terminais 4 nH"),
 ({**b,"n":4},1/56e6,0,"PLL 56 MHz (14 MHz), 4 est."),({**b,"n":4},1/56e6,30e-12,"idem jitter 30 ps"),({**b,"n":4},1/56e6,100e-12,"idem jitter 100 ps"),({**b,"n":3},1/56e6,0,"PLL 56 MHz, 3 est.")]
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(run,cs): print(r,flush=True)
print("ganho n=3,4,5:",[round(float(g({**b,"n":n})),1) for n in (3,4,5)])
