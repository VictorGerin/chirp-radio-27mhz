"""Fios ate a Blue Pill com a barra de 20 pinos. Uso: python fios_bluepill.py rc|feixe|feixe_rc PASTA_TEMP
feixe: 5 fios juntos, como fita (PA6, G, 3.3, G, PA0). rc: 1 k em serie no PA0 e 150 pF ao G, junto da Blue Pill."""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, circuito as c
modo=sys.argv[1]; pasta=sys.argv[2]; os.makedirs(pasta,exist_ok=True)
cabo0,circ0=c.cabo,c.circuito
if "feixe" in modo: c.cabo=lambda x,**k: cabo0([5.08,0,2.54,1.27,3.81],**k)   # PA0 PA6 3V3 G G: fita PA6-G-3V3-G-PA0
def circ(**k):
    s,n=circ0(**k)
    if "rc" in modo and k.get("m"):
        s=[l.replace("CPIN mpa0","CPIN mpin") for l in s]+["RF mpa0 mpin 1k","CF mpin mg 150p"]; n=["mpin"]+n[1:]
    return s,n
c.circuito=circ; os.chdir(pasta); c.roda(modo,dict(m=1)); r=c.mede(modo); a=np.load(modo+".npy"); y=a[:,1]-a[:,2]
print(modo,"ganho",abs(r["G"]).round(1),"antena27 %.2f mA pp %.0f mV min %.2f max %.2f"%(r["ant"][1],r["pp"],y.min(),y.max()))
