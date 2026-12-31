"""Alcance: gera o que o ADC leria e entrega ao codigo C, em blocos, como o DMA faria.
Uso: python alcance.py PASTA_TEMP       precisa do gcc no PATH
G e o ganho simulado do circuito em 3,3 V (circuito.py). O ruido e estimado, nao medido."""
import ctypes as C, json, os, shutil, subprocess, sys
import numpy as np
from multiprocessing import Pool
AQUI = os.path.dirname(os.path.abspath(__file__))
FS = 9e6 / 14; FI = FS / 8; BW = FS / 40; TS = 5120 / FS
G = 267


def compila():
    pasta = os.path.join(AQUI, "saida"); os.makedirs(pasta, exist_ok=True)
    lib, fonte = os.path.join(pasta, "libradio.dll" if os.name == "nt" else "libradio.so"), os.path.join(AQUI, "..", "codigo", "radio.c")
    fontes = [fonte, fonte.replace("radio.c", "tx.c")]
    if not os.path.exists(lib) or os.path.getmtime(lib) < max(map(os.path.getmtime, fontes)):
        amb = {k: v for k, v in os.environ.items() if k != "C_INCLUDE_PATH"}
        gcc = shutil.which("gcc"); amb["PATH"] = os.path.dirname(gcc) + os.pathsep + amb["PATH"]   # as DLLs do proprio gcc primeiro
        subprocess.run([gcc, "-std=c99", "-O2", "-shared", "-static-libgcc", "-o", lib, *fontes], check=True, env=amb)
    return lib


class Pac(C.Structure): _fields_=[("n",C.c_uint8),("dados",C.c_uint8*24),("desvio",C.c_int32),("sinal",C.c_int32),("rel",C.c_int32),("inicio",C.c_uint32)]
class Rad(C.Structure): _fields_=[("re",C.c_int16*2093),("im",C.c_int16*2093),("escrito",C.c_uint32),("t",C.c_uint32),("tv",C.c_uint32),("ini",C.c_uint32),("passo",C.c_int32),("desvio",C.c_int32),("corr",C.c_int32),("estado",C.c_uint8),("conta",C.c_uint8),("total",C.c_uint8),("pos",C.c_uint8),("simb",C.c_uint8*27),("rel",C.c_int32),("soma",C.c_int64),("eref",C.c_uint64),("alarme",C.c_uint32),("ruim",C.c_uint32),("ok",C.c_uint32),("atraso",C.c_uint32),("x",C.c_int32*128),("y",C.c_int32*128)]
L=C.CDLL(compila()); assert C.sizeof(Rad)==9496,C.sizeof(Rad)
U16=np.ctypeslib.ndpointer(np.uint16)
L.radio_adc.argtypes=[C.c_void_p,U16,C.c_int]; L.radio_processa.argtypes=[C.c_void_p,C.POINTER(Pac)]
def monta(d):
    s=(C.c_uint8*30)(); t=(C.c_int8*30)(); n=L.pacote_monta(bytes(d),len(d),s,t); return list(s[:n]),list(t[:n])
def fase(s,sobe,t):              # voltas, em relacao a FI
    if not sobe: return BW/2*t-BW/TS/2*t*t
    f0=s*BW/128-BW/2; tw=(128-s)/128*TS; return f0*t+BW/TS/2*t*t-BW*np.maximum(t-tw,0)
def onda(simb,tipo,ppm_tx,ppm_rx,t0,n): # fase do sinal na FI, amostrado pelo relogio do receptor; devolve (fase,ligado)
    t=(np.arange(n)/(FS*(1+ppm_rx*1e-6))-t0)*(1+ppm_tx*1e-6); ph=np.zeros(n); k=np.floor(t/TS).astype(int); on=(k>=0)&(k<len(simb))
    i0,i1=np.searchsorted(t,0),np.searchsorted(t,len(simb)*TS)
    for q in range(len(simb)):
        a,b=np.searchsorted(t,[q*TS,(q+1)*TS]); u=t[a:b]-q*TS; ph[a:b]=fase(simb[q],tipo[q]>0,u)
    df=27e6*(ppm_tx-ppm_rx)*1e-6; return ph+FI*t+df*t,on
NC=np.hypot(18e-9,6.5e-9)*np.sqrt(FS/2);   # ruido da antena e do receptor, estimados
NA=1.2e-3
def adc(v,r,G=G,rep=2.25): return np.round(np.clip(v+rep+np.sqrt((NC*G)**2+NA**2)*r.standard_normal(len(v)),0,3.3)/3.3*4095).astype(np.uint16)
def novo(): R=Rad(); L.radio_inicia(C.byref(R)); return R
def passa(R,x,bloco=640):
    out=[]; p=Pac(); x=np.ascontiguousarray(x[:len(x)//8*8])
    for i in range(0,len(x),bloco):
        b=x[i:i+bloco]; L.radio_adc(C.byref(R),b,len(b))
        for _ in range(6): 
            if L.radio_processa(C.byref(R),C.byref(p)): out.append((p.n,bytes(p.dados[:p.n]),p.desvio/65536,p.sinal/65536,p.rel,p.inicio))
    return out
def Ed(d):
    R=json.load(open(os.path.join(AQUI,"antena_distancia.json"))); return float(np.exp(np.interp(np.log(d),np.log(R["d"]),np.log(R["cm"]))))
def lote(a):
    d,seed,n,nd,ppm=a[:5]; G=a[5] if len(a)>5 else globals()['G']; r=np.random.default_rng([seed,int(d)]); R=novo(); A=Ed(d)*G; ok=falso=0; al=0
    for q in range(n):
        dd=bytes(r.integers(0,128,nd,dtype=np.uint8)); s,t=monta(dd); pt,pr=r.uniform(-ppm,ppm,2); t0=r.uniform(.003,.02); N=int((t0+len(s)*TS+.024)*FS)//640*640
        ph,on=onda(s,t,pt,pr,t0,N); y=A*on*np.cos(2*np.pi*(ph+r.random())); o=passa(R,adc(y,r,G)); ok+=any(z[1]==dd for z in o); falso+=sum(z[1]!=dd for z in o)
    return d,n,ok,falso,R.alarme,R.ruim,R.atraso
if __name__=="__main__":
    o={}
    with Pool(max(1, (os.cpu_count() or 4) // 2)) as p:
        for nome,g in (("ganho 267 (normal)",267),("ganho 134 (metade)",134)):
            o[nome]={}
            for d in (60,100,150,175,185,200,215,225,250):
                z=np.array(p.map(lote,[(d,900+k,250,3,20,g) for k in range(8)])); n=z[:,1].sum(); o[nome][d]=100*(1-z[:,2].sum()/n)
                print(nome,d,"m:",n,"pacotes, perda %.2f%%"%o[nome][d],"falsos",z[:,3].sum(),flush=True)
    json.dump(o,open(os.path.join(sys.argv[1],"alcance.json"),"w"))
