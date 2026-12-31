"""Receptor de 27 MHz com chave de 8 posicoes: circuito completo, variante no tempo, resolvido por exponencial de matriz.
Estados: vin, vp, vq, vcom, iL1, iL2, V0..V7 (capacitores) + cos/sen da fonte."""
import numpy as np
from scipy.linalg import expm
from scipy.optimize import minimize
from par27 import QL
FL=9e6; TK=1/72e6
RA,RB=3.3e3,4.7e3; RF1,CF1=47e3,18e-12; RI2,RF2,CF2=4.7e3,100e3,8.2e-12; GBW=10e6
WI=np.cos(np.pi*3*np.arange(8)/4); WQ=np.sin(np.pi*3*np.arange(8)/4)
GI=np.where(abs(WI)>.9,1/RA,np.where(abs(WI)>.1,1/RB,0)); GQ=np.where(abs(WQ)>.9,1/RA,np.where(abs(WQ)>.1,1/RB,0))
def cont(on,f,p):
    """matriz continua com o conjunto 'on' de posicoes ligadas"""
    ct1,ct2,ci,cc,co,Ch,Ron=p; L=.47e-6; r=2*np.pi*27e6*L/QL; Cp=15e-12; n=14
    C=np.zeros((n,n)); G=np.zeros((n,n))
    def cap(a,b,v):
        C[a,a]+=v
        if b is not None: C[b,b]+=v; C[a,b]-=v; C[b,a]-=v
    def g(a,b,v):
        G[a,a]+=v
        if b is not None: G[b,b]+=v; G[a,b]-=v; G[b,a]-=v
    cap(0,None,2e-12); cap(0,1,ci); cap(1,None,ct1); cap(1,2,cc); cap(2,None,ct2); cap(2,3,co); cap(3,None,Cp)
    g(0,None,1/50); g(3,None,1/10e3)
    for k,(v,i) in enumerate(((1,4),(2,5))): C[i,i]=L; G[i,i]+=r; G[i,v]-=1; G[v,i]+=1
    for q in range(8):
        cap(6+q,None,Ch)
        if q in on: g(3,6+q,1/Ron)
    for gg,W in((GI,WI),(GQ,WQ)):            # carga dos somadores: entrada - segue a entrada +
        mais=[q for q in range(8) if gg[q] and W[q]>0]; S=sum(gg[q] for q in mais)+1/RF1
        for q in range(8):
            if gg[q]:
                G[6+q,6+q]+=gg[q]
                for m in mais: G[6+q,6+m]-=gg[q]*gg[m]/S
    A=-np.linalg.solve(C,G); b=np.zeros(n); b[0]=1/50; b=np.linalg.solve(C,b); w=2*np.pi*f
    M=np.zeros((n+2,n+2)); M[:n,:n]=A; M[:n,n]=b; M[n,n+1]=-w; M[n+1,n]=w; return M
def seq(modo,ds1=0.,ton=0.,toff=0.):
    """lista (duracao, posicoes ligadas) em uma volta. modo: 'gray','binario','ideal'. atrasos (s): S1 em relacao a S0; OE liga; OE desliga"""
    if modo=="ideal": return [(TK,(q,)) for q in range(8)],list(range(8))
    T8=8*TK
    if modo=="gray": b=[(q^(q>>1)) for q in range(8)]
    else: b=list(range(8))
    ordem=[(x&3)+4*(x>>2) for x in b]                      # posicao fisica em cada tique
    nivel=lambda t,k,d:(b[int(np.floor(((t-d)%T8)/TK+1e-9))%8]>>k)&1
    def ativo(t):
        s=nivel(t,0,0)+2*nivel(t,1,ds1); o=[]
        for m in(0,1):                                     # mux m ligado quando S2==m
            on=nivel(t,2,ton)==m and nivel(t,2,toff)==m if ton>=toff else (nivel(t,2,ton)==m or nivel(t,2,toff)==m)
            if on: o.append(s+4*m)
        return tuple(o)
    ev=sorted(set([0.]+[round((q*TK+d)%T8,13) for q in range(8) for d in(0,ds1,ton,toff)])); L=[]
    for a,e in zip(ev,ev[1:]+[T8]):
        if e-a>1e-13: L.append((e-a,ativo((a+e)/2)))
    return L,ordem
def volta(p,sq,ordem,f=27.03e6):
    """mapa de uma volta: x' = A x + Re(B z); colunas dos capacitores ja na ordem eletrica (tique 0..7)"""
    M=np.eye(16); inv={f:i for i,f in enumerate(ordem)}; cache={}
    for d,on in sq:
        on=tuple(sorted(inv[o] for o in on)); k=(round(d,14),on)
        if k not in cache: cache[k]=expm(cont(on,f,p)*d)
        M=cache[k]@M
    return M[:14,:14],M[:14,14]-1j*M[:14,15]
# saida dos somadores (I,Q) a partir dos capacitores, ganho em DC
def soma():
    out=[]
    for gg,W in((GI,WI),(GQ,WQ)):
        S=gg[W>0].sum()+1/RF1; NG=1+RF1*gg[W<0].sum(); w=np.where(W>0,gg/S*NG,-gg*RF1); out.append(np.where(gg>0,w,0))
    return np.array(out)
SM=soma()
def ganho(p,sq,ordem,df=30e3,f0=27e6):
    """conversao: amplitude de I (saida ideal do somador A1) por volt de pico em aberto da fonte, em f0+df; direto e imagem"""
    f=f0+df; A,B=volta(p,sq,ordem,f); lam=np.exp(2j*np.pi*f/FL)          # z gira por volta
    X=np.linalg.solve(lam*np.eye(14)-A,B)                                # x=Re(X e^{jwt})/… parte positiva
    s=SM@X[6:]; return (s[0]+1j*s[1])/2,(s[0]-1j*s[1])/2,X
if __name__=="__main__":
    sq,o=seq("ideal"); print("pesos A1 I",SM[0].round(1),"Q",SM[1].round(1))
    for Ch in(1.5e-9,):
      for ci,cc,co in((18,3.3,18),(18,3.3,27),(18,3.3,33),(18,3.3,47)):
        g=lambda x:-max(abs(ganho((x[0]*1e-12,x[1]*1e-12,ci*1e-12,cc*1e-12,co*1e-12,Ch,6.),sq,o)[k]) for k in(0,1))
        r=min((minimize(g,(a,b),method="Nelder-Mead",options=dict(maxiter=120)) for a in(48,54) for b in(35,48)),key=lambda r:r.fun)
        P=(r.x[0]*1e-12,r.x[1]*1e-12,ci*1e-12,cc*1e-12,co*1e-12,Ch,6.); h=[20*np.log10(max(abs(ganho(P,sq,o,d)[k]) for k in(0,1))/-r.fun) for d in(-100e3,-62e3,-32e3,92e3,130e3)]
        d,im,X=ganho(P,sq,o); print(ci,cc,co,"trim",r.x.round(1),"dir %.2f im %.2f"%(abs(d),abs(im)),"queda dB em -100,-62,-32,92,130 kHz",np.round(h,1),"Vcap",abs(X[6:]).round(3))
