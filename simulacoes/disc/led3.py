import sys; sys.path.insert(0,'disc'); from v3 import mod; import subprocess,re,numpy as np
LED=".model LEDR D(Is=1e-19 N=1.9 Rs=4 Cjo=30p)"
def run(E,b=300,leak=30e-3,ind=True,L=1.4,rin="10k",f=100e3,rb='47k',r9='10k'):
    # E = EMF de pico na antena (V); d = 1.4*E
    import os; os.path.exists("disc/led.txt") and os.remove("disc/led.txt")
    s=f"""led
{mod(b)}
{LED}
V5 5x 0 5
V3 3v 0 3.3
VS y 0 sin(1.7 {L*E} {f})
VK d y sin(0 {leak/2.2} 3.6meg)
RE4 d s 2.2k
CS s b4 100n
RF4 out b4 100k
RG4 b4 0 100k
Q4 out b4 0 Q
RC4 3v out 2.2k
CO out 0 82p
"""
    if ind: s+=f"""C1 out p1 100n
R1 p1 b5 {rin}
R2 c5 b5 100k
C2 c5 b5 22p
R3 b5 0 100k
R4 5x c5 2.2k
Q5 c5 b5 0 Q
C3 c5 p2 100n
R5 p2 b6 2.2k
R6 c6 b6 100k
C4 c6 b6 22p
R7 b6 0 100k
R8 5x c6 2.2k
Q6 c6 b6 0 Q
C5 c6 k 100n
Q7 k 0 0 Q
R11 5x vb {rb}
Q7b vb vb 0 Q
C6 vb 0 100n
R9 vb k {r9}
Q8 c8 k e8 Q
R10 e8 0 120
D1 5x c8 LEDR
R12 5x c8 10k
""".replace("Q7 k 0 0 Q\n","")
    s+=f""".option method=gear reltol=1e-4
.control
op
print v(out)
{"print v(c5) v(c6)" if ind else ""}
tran 20n 6m 5.5m 20n
{"let il=v(e8)/120-(5-v(c8))/10000" if ind else "let il=0*v(out)"}
linearize v(out) il
wrdata disc/led.txt v(out) il
.endc
.end
"""
    open("disc/led.cir","w").write(s); o=subprocess.run(["ngspice","-b","disc/led.cir"],capture_output=True,text=True); a=np.loadtxt("disc/led.txt"); t=a[:,0];w=np.exp(-2j*np.pi*f*t)
    return [float(x) for x in re.findall(r"v\(\w+\) = (\S+)",o.stdout)],1e3*abs(2*np.mean((a[:,1]-a[:,1].mean())*w)),1e3*a[:,3].mean(),1e3*a[:,3].max()
if __name__=="__main__":
  for rin in("10k",):
    for b in(110,300):
      print(rin,"beta",b,"DC",end=" ")
      for E in(0,.03e-3,.1e-3,.2e-3,.3e-3,.5e-3,1e-3,2e-3,5e-3,20e-3):
        dc,o,m,p=run(E,b,rin=rin); print("| %.2f: %.0fmV %.2fmA"%(E*1e3,o,m),end=" ",flush=True)
      print()
