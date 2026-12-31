import sys; sys.path.insert(0,'disc'); from v3 import mod; import subprocess,re,numpy as np
for b in(110,300):
  for RG in("47k","68k","100k"):
    s=f"""q4
{mod(b)}
V3 3v 0 3.3
VD x 0 dc 2.8 ac 1
RC x c3 2.2k
C1 c3 0 300p
RD c3 d 2.2k
CD d 0 300p
RE4 d s 2.2k
CS s b4 100n
RF4 out b4 100k
RG4 b4 0 {RG}
Q4 out b4 0 Q
RC4 3v out 2.2k
CO out 0 100p
.control
op
print v(out)
ac lin 4 37.5k 162.5k
print vm(out) vm(d)
ac lin 1 3.6meg 3.6meg
print vm(out)
noise v(out) VD lin 1 100k 100k
.endc
.end
"""
    open("disc/q4.cir","w").write(s); o=subprocess.run(["ngspice","-b","disc/q4.cir"],capture_output=True,text=True).stdout
    print("beta",b,"RG",RG,"DC",re.search(r"v\(out\) = (\S+)",o).group(1)," ".join(l.split(None,1)[1].replace("\t"," ") for l in o.splitlines() if re.match(r"^\d+\s",l)), re.findall(r"vm\(out\) = (\S+)",o))
