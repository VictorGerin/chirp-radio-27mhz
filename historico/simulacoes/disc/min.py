import sys,io,contextlib; sys.path[:0]=['.','disc']
with contextlib.redirect_stdout(io.StringIO()):
    from uni import *
import uni
c.AT=None
def txm(L1,L2,cc,ci=33e-12,ct=115e-12,at=(120.,47.),lp=(82e-12,164e-12,164e-12),L=.44e-6):
    r=[("R",1,2,10.),("C",2,3,ci),("L",3,0,L1),("C",3,0,ct),("C",3,4,cc),("L",4,0,L2),("C",4,0,ct),("C",4,5,ci)]
    r+=([("R",5,0,at[0]),("R",5,6,at[1]),("R",6,0,at[0])] if at else [("R",5,6,.01)])
    return r+[("C",6,0,lp[0]),("L",6,7,L),("C",7,0,lp[1]),("L",7,8,L),("C",8,0,lp[2])]
def P(net,Lc,f=f0): 
    Z=Rc+1j*2*np.pi*f*Lc+3.74-1j*2231.7*FC/f; return abs(rede(f,net,8,RO,Z,1,8)/Z)**2*3.74*K
def P50(net,f): return rede(f,net,8,RO,50.,1,8)
for nome,at in(("com atenuador",(120.,47.)),("sem atenuador",None)):
  for cc in(11e-12,):
    r=min((minimize(lambda x:-P(txm(x[0]*1e-6,x[1]*1e-6,cc,at=at),x[2]*1e-6)[0],(a,b,13.2),method="Nelder-Mead",options=dict(maxiter=2500,maxfev=2500)) for a in(.2,.22,.24) for b in(.2,.22,.24)),key=lambda r:r.fun)
    n=txm(r.x[0]*1e-6,r.x[1]*1e-6,cc,at=at); f=np.array([FC-62.5e3,FC,FC+62.5e3]); h=abs(P50(n,fh)); e=20*np.log10(h*amp/(h[1]*amp[1]))
    print(nome,"L1 L2 L5",r.x.round(3),"mW %.4f"%-r.fun,"canal",P(n,r.x[2]*1e-6,f).round(4),"harm 9/45/63/81",e[[0,2,3,4]].round())
t=otm(nl=2); print("atual mW",max(base(t,100e-12,L,nl=2)[1] for L in np.arange(13e-6,13.6e-6,.02e-6)))
