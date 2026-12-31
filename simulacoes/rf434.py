import subprocess, os, tempfile, math
F=434e6; W=2*math.pi*F
def antena(tipo, q=100):
    """Cargas possiveis. 'ent' = fim do cabo; 'rad' = resistor que representa a potencia irradiada."""
    if tipo == "50 ohms": return ["RRAD ent 0 50"], "ent"
    # monopolos sobre plano de terra, equivalente serie R-L-C aproximado
    R, LA, CA = {"17cm": (36, 80.5, 1.848), "12cm": (13, 42.7, 1.430)}[tipo.split("+")[0]]
    s, e = [], "ent"
    if "+casador" in tipo:                                  # rede L: C em paralelo, L em serie
        s = ["CM ent 0 11.42p", "LM ent am 59.7n", f"RM am ax {W*59.7e-9/q:.4g}"]; e = "ax"
    return s + [f"LA {e} aa {LA}n", f"CA aa rad {CA}p", f"RRAD rad 0 {R}"], "rad"
def circuito(p, fonte, controle):
    Q=p["Q"]; L=10e-9; RL=W*L/Q
    s=[f"* Transmissor discreto em 434 MHz", fonte, "RPINO pino_i pino 25", "VCC vcc 0 9",
     ".model NRF NPN(IS=0.4f BF=100 VAF=60 IKF=0.15 CJE=1.2p CJC=0.45p TF=22p RB=8 RC=2 RE=0.3)",
     "* Filtro passivo: dois LC acoplados", f"CP pino t1 {p['cp']}p",
     "L1 t1 a1 10n", f"RL1 a1 0 {RL:.5g}", f"C1 t1 0 {p['c1']:.5g}p", f"C12 t1 t2 {p['c12']}p",
     "L2 t2 a2 10n", f"RL2 a2 0 {RL:.5g}", f"C2 t2 0 {p['c2']:.5g}p"]
    ent="t2"
    for k in (1,2,3):
        s+= [f"* Estagio {k}: cascode com carga LC",
         f"CI{k} {ent} b{k} {p['ci']}p", f"RA{k} vcc c{k}b 3.9k", f"RB{k} c{k}b b{k}x 1.8k", f"RC{k} b{k}x 0 1.5k",
         f"RD{k} b{k}x b{k} 2.2k", f"CD{k} c{k}b 0 1n", f"CX{k} b{k}x 0 1n",
         f"QA{k} m{k} b{k} e{k} NRF", f"QB{k} o{k} c{k}b m{k} NRF",
         f"RE{k} e{k} f{k} {p['re']}", f"RF{k} f{k} 0 270", f"CF{k} f{k} 0 1n",
         f"LC{k} o{k} g{k} 10n", f"RG{k} g{k} vcc {RL:.5g}", f"CT{k} o{k} 0 {p['ct%d'%k]:.5g}p"]
        ent=f"o{k}"
    s+= ["* Saida: classe A + passa-baixa pi (50 ohms)", f"CI4 o3 b4 {p['ci4']}p",
     "RA4 vcc b4x 2.2k","RB4 b4x 0 680","RD4 b4x b4 330","CX4 b4x 0 1n",
     "Q4 o4 b4 e4 NRF 4","RE4 e4 f4 4.7","RF4 f4 0 33","CF4 f4 0 1n",
     "LCH o4 vcc 220n","CO o4 p1 100p","CL1 p1 0 5.6p","LL p1 pb 15n","CL2 pb 0 5.6p","RDC pb 0 100k"]
    s+= ["* Passa-faixa final: LC serie + LC paralelo", "LS pb x1 100n", f"RLS x1 x2 {W*100e-9/Q:.4g}", "CS x2 saida 1.3448p",
     "LP saida x3 2n", f"RLP x3 0 {W*2e-9/Q:.4g}", "CP2 saida 0 67.24p"]
    s+= ["* Cabo coaxial de 50 ohms (1 m) e antena", "RCAB saida cab1 1m", "TCABO cab1 0 cab2 0 Z0=50 TD=5.003n", "VE cab2 ent 0"] + antena(p.get("antena","50 ohms"), Q)[0]
    return "\n".join(s+[".options method=trap reltol=1e-4", ".control", controle, ".endc", ".end"])
def roda(net,n):
    with tempfile.TemporaryDirectory() as d:
        a=d+"/w"; r=subprocess.run(["ngspice","-b"],input=net.replace("@@",a),text=True,capture_output=True)
        import numpy as np
        if not os.path.exists(a): print(r.stdout[-1500:],r.stderr[-1500:]); raise SystemExit
        return np.loadtxt(a), r
def ac(p,vs,f0=434e6,f1=434e6,n=1):
    import numpy as np
    m,_=roda(circuito(p,"VPIN pino_i 0 DC 2.5 AC 1",f"op\nac lin {n} {f0} {f1}\nwrdata @@ "+" ".join(f"vm({v})" for v in vs)),0)
    return np.atleast_2d(m)
def sintoniza(p, passadas=4):
    from scipy.optimize import minimize_scalar
    for _ in range(passadas):
        for k in ("c1","c2","ct1","ct2","ct3"):
            r=minimize_scalar(lambda x: -20*math.log10(ac({**p,k:x},["saida"])[0,1]),bounds=(max(2,p[k]-3),p[k]+3),method="bounded",options={"xatol":2e-3})
            p[k]=float(r.x)
    return p
P=dict(Q=100,cp=0.5,c12=0.25,ci=1.5,ci4=3,re=22,c1=12.6,c2=11.5,ct1=11,ct2=11,ct3=10)
if __name__=="__main__":
    p=sintoniza(dict(P)); print(p)
    m=ac(p,["t1","t2","o1","o2","o3","saida"],2e6,1200e6,600)
    for f in (2,6,50,100,270,418,422,426,430,434,438,442,450,868):
        r=m[abs(m[:,0]-f*1e6).argmin()]; print(f,[round(20*math.log10(x+1e-30),1) for x in r[1::2]])
    _,r=roda(circuito(p,"VPIN pino_i 0 DC 2.5","op\nprint i(vcc) v(e1) v(b1) v(m1) v(o1) v(c1b) v(e4) v(b4)\nwrdata @@ v(e4)"),0); print(r.stdout[-700:])
