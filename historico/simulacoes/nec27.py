import subprocess,re,numpy as np
F0=27.03; NS=41; A=.0009
def roda(cartoes,nome="x"):
    open(nome+".nec","w").write("CM par 27\nCE\n"+"\n".join(cartoes)+"\nEN\n"); subprocess.run(["nec2c","-i",nome+".nec","-o",nome+".out"],check=True,capture_output=True); return open(nome+".out").read()
def dip(tag,x,h,L): return f"GW {tag} {NS} {x} 0 {h-L:.4f} {x} 0 {h+L:.4f} {A}"
SOLO="GN 2 0 0 0 13 0.005"
num=r"([-+]?\d+\.\d+E[-+]\d+)"
def entrada(o):
    r=[]
    for b in o.split("ANTENNA INPUT PARAMETERS")[1:]:
        l=[x for x in b.splitlines() if re.match(r"\s*\d+\s+\d+\s+[-+]?\d",x)][0]; v=[float(q) for q in re.findall(num,l)]; r.append((complex(v[4],v[5]),v[-1],complex(v[2],v[3])))
    return r
def z(L,h=4.,f0=F0,n=1,df=0,solo=SOLO): return entrada(roda([dip(1,0,h,L),"GE -1" if solo else "GE 0",solo or "GN -1","LD 5 0 0 0 5.8E7",f"FR 0 {n} 0 0 {f0} {df}",f"EX 0 1 {NS//2+1} 0 1 0","XQ"]))
if __name__=="__main__":
    print("espaco livre 1/2 onda",z(2.63,solo=None)[0][0]); print("espaco livre 2.75",z(2.75,solo=None)[0][0])
    for L in(2.55,2.6,2.65,2.7,2.75): print("braco",L,"Z",np.round(z(L)[0][0],1))
