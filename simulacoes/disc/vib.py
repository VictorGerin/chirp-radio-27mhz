import sys; sys.path[:0]=['.','disc']
import io,contextlib,numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import minrx as m
    import min as t
b0=m.ac1(m.cv,*m.r.x*1e-6)
print("RX L1,L2",m.r.x)
for d in(-.1,-.05,-.03,.03,.05,.1):
    a=m.ac1(m.cv,m.r.x[0]*(1+d)*1e-6,m.r.x[1]*1e-6)-b0; b=m.ac1(m.cv,m.r.x[0]*1e-6,m.r.x[1]*(1+d)*1e-6)-b0; c=m.ac1(m.cv,*(m.r.x*(1+d)*1e-6))-b0
    print("RX %+.0f%%"%(d*100),"so L1 %.1f so L2 %.1f ambas %.1f dB"%(a[1],b[1],c[1]))
from scipy.optimize import minimize
P=t.P;txm=t.txm;FC=t.FC
r=min((minimize(lambda x:-P(txm(x[0]*1e-6,x[1]*1e-6,11e-12),x[2]*1e-6,FC),(a,b,13.2),method="Nelder-Mead",options=dict(maxiter=2500)) for a in(.2,.24) for b in(.2,.24)),key=lambda r:r.fun)
print("TX",r.x)
for d in(-.1,-.05,-.03,-.01,.01,.03,.05,.1):
    o=[]
    for i in range(3):
        x=r.x.copy(); x[i]*=1+d; o.append(10*np.log10(P(txm(x[0]*1e-6,x[1]*1e-6,11e-12),x[2]*1e-6,FC)/-r.fun))
    o.append(10*np.log10(P(txm(r.x[0]*1e-6,r.x[1]*1e-6,11e-12,L=.44e-6*(1+d)),r.x[2]*1e-6,FC)/-r.fun))
    print("TX %+.0f%%"%(d*100),"L1 L2 L5 L3/4",np.round(np.array(o,float).ravel(),1))
