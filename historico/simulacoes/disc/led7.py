import sys; sys.path.insert(0,'disc'); from v3 import mod; import subprocess,re,numpy as np
LED=".model LEDR D(Is=1e-19 N=1.9 Rs=4 Cjo=30p)"
def run(E,b=300,leak=30e-3,ind=True,L=1.4,rin="10k",f=100e3,rs=.3,cf='CF1 5f 0 200n',cx='',rb='47k',r9='10k'):
    # E = EMF de pico na antena (V); d = 1.4*E
    import os; os.path.exists("disc/led.txt") and os.remove("disc/led.txt")
    s=f"""led
{mod(b)}
{LED}
V5 5r 0 5
RS5 5r 5x {rs}
{cx}
RF1 5x 5f 10
{cf}
IQ 5f 0 6m
BS y 0 V=v(sg)+v(5f)-4.94
V3 3v 0 3.3
VS sg 0 sin(1.7 {L*E} {f})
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
C3 c5 p2 10n
R5 p2 b6 2.2k
R6 c6 b6 100k
C4 c6 b6 22p
R7 b6 0 100k
R8 5x c6 2.2k
Q6 c6 b6 0 Q
C5 c6 k 10n
Q7 k 0 0 Q
R11 5x vb {rb}
Q7b vb vb 0 Q
C6 vb 0 10n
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
  for n,cf,cx in(("so 200n","CF1 5f 0 200n",""),("100u no filtro","CF1 5f 0 200n\nCF2 5f fe 100u\nRFE fe 0 .5",""),("100u nos dois","CF1 5f 0 200n\nCF2 5f fe 100u ic=4.9\nRFE fe 0 .5","CX2 5x xe 100u\nRXE xe 0 .5")):
    for rs in(.1,.5,1.):
      print(n,"Rfonte",rs,end=" ")
      for E in(0,.2e-3,1e-3,3e-3):
        try: dc,o,m,p=run(E,300,rs=rs,cf=cf,cx=cx); print("| %.1f mV: Q4 %.0fmV LED %.2fmA"%(E*1e3,o,m),end=" ",flush=True)
        except Exception as x: print("erro",str(x)[:40],end=" ")
      print()
