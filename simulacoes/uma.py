import contextlib,io
with contextlib.redirect_stdout(io.StringIO()):
    src=open("veiculo.py").read().split("def RADF")[0]; exec(src)
def v2(t,l,h,x): # vareta com 4 fios de terra de 10 cm, deslocada em x
    return [f"GW {t} 21 {x} 0 {h} {x} 0 {h+l:.4f} .0015",f"GW {t+1} 5 {x} 0 {h} {x+.1} 0 {h} .002",f"GW {t+2} 5 {x} 0 {h} {x-.1} 0 {h} .002",f"GW {t+3} 3 {x} 0 {h} {x} .05 {h} .002",f"GW {t+4} 3 {x} 0 {h} {x} -.05 {h} .002"]
def zz(g,t,s=1,f=F,ch=None): return entrada(roda(g+["GE -1",PISO,"LD 5 0 0 0 5.8E7",f"FR 0 1 0 0 {f} 0",f"EX 0 {t} {s} 0 1 0","XQ"],"u"))[0][0]
def emf(gT,tT,sT,gR,tR,Zr):  # V aberto no receptor por ampere no transmissor
    o=roda(gT+gR+["GE -1",PISO,"LD 5 0 0 0 5.8E7",f"LD 4 {tR} 1 1 50 0",f"FR 0 1 0 0 {F} 0",f"EX 0 {tT} {sT} 0 1 0","XQ"],"u"); I1=entrada(o)[0][2]
    I2=[float(l.split()[8]) for l in o[o.index("CURRENTS AND LOCATION"):].splitlines() if len(l.split())>=9 and l.split()[0]=="1" or 0] if 0 else None
    c=[l.split() for l in o[o.index("CURRENTS AND LOCATION"):].splitlines()]; k=[q for q in c if len(q)>=9 and q[1]==str(tR)][0]; return float(k[8])/abs(I1)*abs(Zr+50)
Zc=zz(v2(1,.3,.05,0),1); 
for h in(.05,.3,.8,1.2): print("vareta 30 cm h",h,"Z",np.round(zz(v2(1,.3,h,0),1),2))
for l in(.27,.28,.29,.30,.31): print("comprimento",l,"X carrinho",round(zz(v2(1,l,.05,0),1).imag),"mesa",round(zz(v2(1,l,.8,0),1).imag))
Zm=zz(v2(1,.3,.8,0),1); Zcv=zz(v2(1,.2,.05,0),1); print("20cm",Zcv)
for D_ in(5,10,20,30):
    a=emf([base(9,D_)],9,NB//2+1,v2(1,.2,.05,0),1,Zcv); b=emf(v2(11,.3,.8,D_),11,1,v2(1,.3,.05,0),1,Zc); c=emf(v2(1,.3,.05,0),1,1,v2(11,.3,.8,D_),11,Zm)
    print("D",D_,"antigo V/A %.3f novo base>carro %.3f carro>base %.3f"%(a,b,c))
# resistencia de radiacao livre
print("Rrad livre", entrada(roda(v2(1,.3,2,0)+["GE 0","GN -1",f"FR 0 1 0 0 {F} 0","EX 0 1 1 0 1 0","XQ"],"u"))[0][0], "dipolo antigo Z",Zb)
