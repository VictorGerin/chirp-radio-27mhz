import sys,io,contextlib; sys.path.insert(0,'.')
import numpy as np, clas
from clas import *
rng=np.random.default_rng(4); S=rng.integers(0,N,20); z=fasor(transmite(pino(S)))
clas.CHs=100e-12; clas.POL=(435e3,339e3)
G0=clas.GMX
import re,inspect
src=inspect.getsource(clas.recebec)
def faz(nf): 
    d=dict(vars(clas)); exec(src.replace("1500/4*10**.5","1500/4*10**%g"%(nf/10)),d); return d
def erro(cfg,p):
    fat,nf,rsw=cfg; d=faz(nf); d["GMX"]=G0*fat; d["RSW"]=rsw
    return np.mean([(decodifica(bb(d["recebec"](z,p,TE,ppm_lo=rng.uniform(-30,30),rng=rng)),20)!=S).mean() for _ in range(40)])
for nome,cfg in {"SA612+FST3253":(1,5,170.),"2N3904+HC4052 tipico":(.256*.8,12,165+80.),"pior caso":(.256*.5,15,165+150.)}.items():
    print(nome,[(p,round(erro(cfg,p),3)) for p in(-70,-74,-78,-80,-82,-84,-86,-88,-90)])
