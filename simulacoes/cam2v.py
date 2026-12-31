import cam2; from cam2 import *; from saw434 import saw
_n=cam2.net; _f=cam2.filtro
def filtro(n,e,s,p):
    if n==2 and p.get("saw"): return saw(2,e,s,f0=433.92e6*COR,bw=1.8e6,perda=2.5)
    return _f(n,e,s,{**p,"det":(0,)*6} if n==3 else p)
def net(fonte,ctl,p,ac=False):
    t=_n(fonte,ctl,p,ac)
    if p.get("f3"):
        t=t.replace("RL saida 0 50","\n".join(["RL saida 0 50"]+_f(3,"q3","saida",{**p,"det":(0,)*6}))).replace("CP3 saida 0","CP3 q3 0").replace("LP2 q saida","LP2 q q3")
    return t
cam2.filtro=filtro; cam2.net=net
if __name__=="__main__":
    A={"tr":1.5e-9,"tf":2.5e-9}
    cs=[("2 LC k menor .013",{**A,"k":.013,"c01":.95e-12}),("3 LC",{**A,"f3":1}),("LC+SAW",{**A,"saw":1}),("LC+SAW jitter 100",{**A,"saw":1,"jit":1e-10}),("3 LC jitter 100",{**A,"f3":1,"jit":1e-10}),("3 LC, G 22 dB",{**A,"f3":1,"G":22}),("3LC tr 2",{"f3":1})]
    with ThreadPoolExecutor(4) as ex:
        for n,S,P,h,_ in ex.map(tran,cs): print(f"{n}: {P:.3g} mW, passos {np.round(np.degrees(np.angle(S[1:]/S[:-1])),1)}, dBc {h}",flush=True)
