"""Compara o circuito ideal com o montado na placa de ilhas (parasitas estimados do mapa.py).
Uso: python circuito.py PASTA_TEMP [caso ...]      ngspice: a biblioteca que vem com o KiCad 6.

Alimentacao unica de 3,3 V. Parasitas estimados (nao medidos):
 - cada trecho de fio: indutancia parcial de fio reto (0,8 mm; terra 1,2 mm)
 - capacitancia entre todas as redes: metodo dos momentos, uma carga por furo, com as ilhas vazias flutuando
 - pernas das pecas, e os 5 fios paralelos de 8 cm ate a Blue Pill, na distancia real entre os pinos da barra
Fora do modelo: indutancia mutua entre trilhas, perdas do fenolite, campo da antena sobre a placa.
"""
import ast, ctypes as C, json, os, subprocess, sys, time
os.environ["OMP_NUM_THREADS"] = "1"   # senao os casos disputam os nucleos
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
DLL = r"C:\Program Files\KiCad\6.0\bin"
FLO, FC = 27e6, 27.080357e6
W0 = 2 * np.pi * FC
TONS = (70e3, 80e3, 90e3)       # tres sinais juntos, dentro e nas bordas do canal
E = 1e-4
DT = 1.5e-9

dados = {}
for no in ast.parse(open(os.path.join(AQUI, "..", "placa", "mapa.py"), encoding="utf-8").read()).body:
    if isinstance(no, ast.Assign) and getattr(no.targets[0], "id", "") in ("P", "FIOS", "T"):
        dados[no.targets[0].id] = ast.literal_eval(no.value)
P, FIOS, T = dados["P"], dados["FIOS"], dados["T"]
h = lambda s: (int(s[1:]), ord(s[0]) - 64)
nome = lambda p: chr(64 + p[1]).lower() + str(p[0])


def rede():
    dono, viz = {}, {}
    for n, (_, cs) in T.items():
        for c in cs:
            q = [h(x) for x in c.split()]
            for a, b in zip(q, q[1:]):
                while a != b:
                    p = (a[0] + int(np.sign(b[0] - a[0])), a[1] + int(np.sign(b[1] - a[1])))
                    for u, v in ((a, p), (p, a)):
                        viz.setdefault(u, set()).add(v)
                        dono[u] = n
                    a = p
    return dono, viz


DONO, VIZ = rede()
TERM = {h(f) for _, d in P.values() for f in d.values()} | {h(f) for f in FIOS.values()}


def lfio(mm, d):                 # nH; valor por mm de um fio reto de 20 mm, para a soma dos trechos nao depender dos nos
    return .2 * mm * (np.log(4 * 20 / d) - .75)


def trechos():
    fica = {p for p in DONO if p in TERM or len(VIZ[p]) != 2}
    out = []
    for a in fica:
        for b in VIZ[a]:
            ant, p, n = a, b, 1
            while p not in fica:
                ant, p = p, next(x for x in VIZ[p] if x != ant)
                n += 1
            if a < p:
                out.append((a, p, lfio(n * 2.54, 1.2 if DONO[a] == "GND" else .8)))
    return out


def cabo(x, l=80., d=.6):        # fios paralelos: L em nH e C em pF; x: posicao de cada fio em mm
    D = np.abs(np.subtract.outer(x, x))
    np.fill_diagonal(D, 1)
    M = .2 * l * (np.arcsinh(l / D) - np.hypot(1, D / l) + D / l)
    np.fill_diagonal(M, .2 * l * (np.log(4 * l / d) - .75))
    return M, np.linalg.inv(M) * l ** 2 / 89.9 * 1.3        # LC = l2/c2 (nH.pF); 1,3 pela capa do fio


def capacitancias():             # pF entre redes; "inf" vai para o terra
    q = [(x, y) for x in range(1, 25) for y in range(1, 19)]
    xy = np.array(q) * 2.54
    r = np.hypot(*(xy[:, None] - xy[None]).transpose(2, 0, 1))
    np.fill_diagonal(r, [.96 if p in DONO else .6 for p in q])   # raio equivalente: fio+solda, ou ilha vazia
    K = np.linalg.inv(1 / r) * 4 * np.pi * 8.854e-3 * 2.5         # pF, er efetivo 2,5
    g = {n: [i for i, p in enumerate(q) if DONO.get(p) == n] for n in T}
    A = np.zeros((len(q), len(T)))
    for j, n in enumerate(T):
        A[g[n], j] = 1
    c = [i for i, p in enumerate(q) if p in DONO]
    v = [i for i, p in enumerate(q) if p not in DONO]
    S = K[np.ix_(c, c)] - K[np.ix_(c, v)] @ np.linalg.solve(K[np.ix_(v, v)], K[np.ix_(v, c)])  # ilhas vazias soltas
    M = A[c].T @ S @ A[c]
    n = list(T)
    o = {(n[i], n[j]): -M[i, j] for i in range(len(n)) for j in range(i)}
    for i in range(len(n)):
        k = tuple(sorted((n[i], "GND"), key=n.index, reverse=True))
        if n[i] != "GND":
            o[k] = o.get(k, 0) + M[i].sum()
    return o


MOD = (".model Q NPN(Is=7.05f Vaf=62.8 Bf=300 Ne=1.36 Ise=85f Ikf=81.6m Br=1.6 Nc=2 Isc=12f Rc=.6 Cjc=3.4p Mjc=.32 "
       "Vjc=.54 Cje=11.5p Mje=.336 Vje=.75 Tr=10n Tf=410p Itf=1.3 Vtf=4 Xtf=40 Rb=60)")
VAL = {"R1": 100, "R2": 100e3, "R3": 2200, "R4": 220e3, "R5": 2200, "R6": 100, "C1": 10e-9, "C2": 150e-12, "C3": 10e-9,
       "C4": 330e-12, "C5": 10e-9, "C6": 330e-12, "C7": 100e-9, "C8": 100e-9, "C9": 100e-6, "L1": .22e-6}
IC = {"C1": 1, "C3": .37, "C4": 1.35, "C5": .7, "C6": 1.6, "C7": 3.3, "C8": 3.21, "C9": 3.21}


def circuito(m=0., cj=0., ret=0., lo=True, sinal=True, ic0=None, hfe=300, vlo=None, rf=None):
    """m: escala dos parasitas (0 = ideal); cj: pF da juncao L2-antena ao terra; ret: pF compensados no ajuste de L2."""
    s, cont = ["placa", MOD.replace("Bf=300", f"Bf={hfe}")], [0]
    icx = {**IC, **(ic0 or {})}
    icx["C1"] = (1.65 if lo else 0) - icx["C3"]

    def ind(a, b, nH, amort=100):
        cont[0] += 1
        s.append(f"LP{cont[0]} {a} {b} {nH * 1e-9:.4g}\nRP{cont[0]} {a} {b} {amort}")   # R em paralelo so amortece GHz
    def no(f):
        n = DONO[h(f)]
        return (n + "_" + nome(h(f))).lower() if m else ("0" if n == "GND" else n.lower())
    if m:
        for a, b, l in trechos():
            ind(no(nome(a).upper()), no(nome(b).upper()), l * m)
        s.append(f"VREF {no('K21')} 0 0")                          # terra da antena no K21
        centro = {"COMUM": "F18", "N1": "H18", "PA6": "M18", "L1B": "I22", "COL1": "G13", "BASE2": "G9", "PA0": "G5",
                  "3V3F": "A13", "3V3": "K4", "GND": "J10"}
        for i, ((a, b), c) in enumerate(capacitancias().items()):
            if c * m > .005:
                s.append(f"CX{i} {no(centro[a])} {no(centro[b])} {c * m:.4g}p")
    for p, (_, d) in P.items():
        t = {k: no(f) for k, f in d.items()}
        if m:                                                    # pernas: nH por terminal
            for k in (t if p[0] == "Q" else list(t)[:1]):         # 2 terminais: as duas pernas somadas de um lado
                nl = {"Q": 4, "C": 6, "R": 8, "L": 4}[p[0]]
                ind(t[k], f"{p}{ord(k)}".lower(), nl * m)
                t[k] = f"{p}{ord(k)}".lower()
            if p[0] in "RL":
                s.append(f"CW{p} {t['1']} {t['2']} {(.5 if p == 'L1' else .2) * m}p")
        if p[0] == "Q":
            s.append(f"{p} {t['C']} {t['B']} {t['E']} Q")
        elif p == "L1":
            s.append(f"L1 {t['1']} l1x {VAL[p]}\nRL1 l1x {t['2']} {W0 * VAL[p] / 100:.4g}")
        else:
            a, b = t.get("1") or t["+"], t.get("2") or t["-"]
            ic = f" ic={icx[p]:.6g}" if p in icx else ""
            if p == "C9":
                s.append(f"C9 {a} c9x {VAL[p]}{ic}\nRC9 c9x {b} .5")
            else:
                s.append(f"{p} {a} {b} {VAL[p]:.4g}{ic}")
    if m:                                                        # fios de 8 cm ate a Blue Pill
        fs = [f for f in FIOS if f != "L2"]
        Lf, Cf = cabo([h(FIOS[f])[0] * 2.54 for f in fs])
        for i, f in enumerate(fs):
            u, a = no(FIOS[f]), "mg" if f[:3] == "GND" else f"m{f}".lower()
            s.append(f"LT{i} {a} {u} {Lf[i, i] * m:.5g}n\nRT{i} {a} {u} 1k")
            for j in range(i):
                s.append(f"KT{i}{j} LT{i} LT{j} {Lf[i, j] / Lf[i, i]:.4f}")
                if f[:3] != "GND" or fs[j][:3] != "GND":
                    s.append(f"CT{i}{j} {u} {no(FIOS[fs[j]])} {-Cf[i, j] * m:.4g}p")
            if f[:3] != "GND":
                s.append(f"CTG{i} {u} {no(FIOS['GND_1'])} {Cf[i].sum() * m:.4g}p")   # o que iria ao infinito vai ao terra
        s.append(f"CPIN mpa0 mg {5 * m}p")
        g, ant = "mg", no(FIOS["L2"])
    else:
        g, ant = "0", "comum"
        s.append("RZ mpa0 pa0 1m\nRZ2 mpa6 pa6 1m\nRZ3 m3v3 3v3 1m")
    s.append(f"V3 v3 {g} 3.3\nRV3 v3 m3v3 1")
    s.append(vlo or f"VLO lx {g} " + (f"dc 0 pulse(0 3.3 0 5n 5n {.5 / 9e6 - 5e-9:.6g} {1 / 9e6:.12g})" if lo else "0"))
    s.append("RPA6 lx mpa6 25")
    Xa, ra = 2898, 17                                            # antena de 30 cm, do NEC2 do projeto
    # L2 sintonizada pelo montador para ressoar com .5 pF proprios; ret = parasita da juncao ja compensado
    ca = 1 / (W0 * Xa) + ret * 1e-12
    xa = 1 / (W0 * ca)
    l2 = xa / (1 + xa * W0 * .5e-12) / W0
    f = rf if rf is not None else "+".join(f"{E}*sin({2 * np.pi * (FLO + t):.10g}*time)" for t in TONS) if sinal else "0"
    s.append(f"BRF rf 0 V={f}\nVI rf rf1 0\nRAN rf1 r0 {ra}\nCAN r0 r1 {1 / (W0 * Xa):.6g}\nCJ r1 0 {cj + 1e-6}p\n"
             f"L2 r1 r2 {l2:.6g}\nRL2 r2 {ant} {Xa / 200:.4g}\nCL2 r1 {ant} .5p")
    col = no("G13")
    return s, ["mpa0", "mg" if m else "0", col, no("F18"), no("I21"), no("G9")]


class Spice:
    def __init__(self):
        os.add_dll_directory(DLL)
        self.ng, self.log = C.CDLL(os.path.join(DLL, "ngspice.dll")), []
        F1 = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)
        F2 = C.CFUNCTYPE(C.c_int, C.c_int, C.c_bool, C.c_bool, C.c_int, C.c_void_p)
        self.fs = F1(lambda t, i, u: self.log.append(t.decode("latin1")) or 0), F1(lambda t, i, u: 0), F2(lambda *a: 0)
        self.ng.ngSpice_Init(*self.fs, None, None, None, None)
        self.usado = False

    def tran(self, kw, t0, t1, passo=DT * 2, so_pa0=False):  # colunas: t, pa0, terra, col1, comum, l1b, base2, corrente da antena
        linhas, nos = circuito(**kw)
        linhas = [x for l in linhas for x in l.split("\n")]
        linhas += [".option reltol=1e-4 method=trap", f".tran {passo} {t1} {t0} {DT} uic", ".end"]
        cmd = lambda c: self.ng.ngSpice_Command(c.encode())
        if self.usado:
            cmd("destroy all"); cmd("remcirc"); cmd("delete all")
        self.usado = True
        v = [f"v({n})" for n in nos if n != "0"] + ["i(vi)"]
        if so_pa0:                                               # simulacao longa: guarda so o PA0 (circuito sem parasitas)
            v = v[:1]
        cmd("save " + " ".join(v))
        assert self.ng.ngSpice_Circ((C.c_char_p * (len(linhas) + 1))(*[l.encode() for l in linhas], None)) == 0, self.log[-15:]
        cmd("run")
        cmd("linearize " + " ".join(v))
        txt = f"tmp{os.getpid()}.txt"
        cmd(f"wrdata {txt} " + " ".join(v))
        a = np.loadtxt(txt)
        os.remove(txt)
        t, x = a[:, 0], a[:, 1::2]
        assert t[-1] > t1 * .999, ("parou antes do fim", t[-1], self.log[-5:])
        if so_pa0:
            return np.c_[t, x]
        return np.c_[t, np.insert(x, 1, 0, axis=1) if "0" in nos else x]


def repouso(sp, kw):
    """Tensoes iniciais ja estabilizadas: 0,8 ms do circuito sem parasitas, duas vezes para acertar a fonte filtrada."""
    ic = {}
    for _ in range(2):
        a = sp.tran({**kw, "m": 0, "sinal": False, "ic0": ic}, 795e-6, 800e-6)
        a = a[a[:, 0] >= 796e-6]
        l1b, col, b2 = (a[:, i] - a[:, 2] for i in (5, 3, 6))
        # 3,3 V atras de 1 ohm (fonte) + 100 ohm (R6): I = (vf - col)/2200
        vf = ((3.3 - .001) / 101 + col.mean() / 2200) / (1 / 101 + 1 / 2200)
        ic = {"C3": l1b.mean(), "C5": (col - b2).mean(), "C4": col.mean(), "C6": a[:, 1].mean(), "C8": vf, "C9": vf}
    return ic


def roda(caso, kw):
    sp, ini = Spice(), time.time()
    ic = repouso(sp, kw)
    espera = 1000e-6 if kw.get("cj") else 400e-6 if kw.get("m") else 600e-6   # L2 fora do ponto muda a polarizacao, que leva 0,9 ms
    a = sp.tran({**kw, "ic0": ic}, espera, espera + 100e-6)
    np.save(caso + ".npy", a[(a[:, 0] >= espera) & (a[:, 0] < espera + 100e-6)])
    print(f"{caso}: {time.time() - ini:.0f} s", flush=True)


CASOS = {"ideal": {}, "ideal_hfe200": dict(hfe=200), "placa": dict(m=1), "placa_metade": dict(m=.5), "placa_dobro": dict(m=2),
         "cj05": dict(m=1, cj=.5), "cj1": dict(m=1, cj=1), "cj2": dict(m=1, cj=2),
         "cj2_ajustada": dict(m=1, cj=2, ret=2), "placa_hfe200": dict(m=1, hfe=200),
         "sem_lo": dict(m=1, lo=False, sinal=False), "sem_lo_dobro": dict(m=2, lo=False, sinal=False)}


def tons(t, y, fs=TONS, deriva=False):         # minimos quadrados: a janela de 100 us nao separa tons a 10 kHz com janela de Hann
    u = (t - t.mean()) / np.ptp(t) * 2
    todas = list(fs) + [60e3, 100e3]                             # intermodulacao vizinha
    A = np.column_stack([u ** k for k in range(4)] + [z(2 * np.pi * f * t) for f in todas for z in (np.cos, np.sin)])
    c = np.linalg.lstsq(A, y, rcond=None)[0]
    if deriva:                                                   # quanto a media andou do comeco ao fim da janela
        return 2 * (c[1] + c[3])
    c = c[4:]
    return np.array([c[2 * i] - 1j * c[2 * i + 1] for i in range(len(fs))])


def mede(caso):
    a = np.load(caso + ".npy")
    t, pa0, col, com, ia = a[:, 0], a[:, 1] - a[:, 2], a[:, 3], a[:, 4], a[:, 7]
    w = np.hanning(len(t)) * 2
    g = lambda y, f: 2 * np.mean((y - y.mean()) * w * np.exp(-2j * np.pi * f * t))
    return dict(G=tons(t, pa0) / E, ant=[abs(g(ia, f)) * 1e3 for f in (9e6, 27e6, 45e6)],
                n27=abs(g(com, 27e6)) * 1e3, dc=pa0.mean(), dc1=col.mean(), pp=np.ptp(pa0) * 1e3, pa0_9=abs(g(pa0, 9e6)) * 1e3,
                deriva=1e3 * tons(t, pa0, deriva=True))


if __name__ == "__main__":
    pasta = sys.argv[1]
    os.makedirs(pasta, exist_ok=True)
    if len(sys.argv) > 3 and sys.argv[2] == "--um":
        os.chdir(pasta)
        roda(sys.argv[3], CASOS[sys.argv[3]])
        sys.exit()
    casos = sys.argv[2:] or list(CASOS)
    fila, vivos, ini = list(casos), {}, time.time()
    while fila or vivos:
        while fila and len(vivos) < max(1, min(6, (os.cpu_count() or 4) // 2)):
            c = fila.pop(0)
            vivos[c] = subprocess.Popen([sys.executable, os.path.abspath(__file__), pasta, "--um", c])
        for c in [c for c, p in vivos.items() if p.poll() is not None]:
            if vivos.pop(c).returncode:
                print("FALHOU", c)
        time.sleep(.2)
    print("tempo %.0f s" % (time.time() - ini))
    os.chdir(pasta)
    cap = sorted(capacitancias().items(), key=lambda x: -x[1])
    print("capacitancias (pF):", ", ".join(f"{a}-{b} {c:.2f}" for (a, b), c in cap[:14]))
    print("PA0-COMUM %.4f pF, PA0-PA6 %.4f pF" % tuple(next(c for k, c in cap if set(k) == s) for s in ({"PA0", "COMUM"}, {"PA0", "PA6"})))
    print("indutancias (nH):", ", ".join(f"{nome(a)}-{nome(b)} {l:.1f}" for a, b, l in sorted(trechos(), key=lambda x: -x[2])[:10]))
    for c in casos:
        r = mede(c)
        print(f"{c:13s} ganho", " ".join("%6.1f" % abs(z) for z in r["G"]), "| antena mA 9/27/45", " ".join("%.3f" % z for z in r["ant"]),
              "| comum 27M %.0f mV | DC PA0 %.2f Q1 %.2f | PA0 pp %.1f mV, 9M %.2f mV, deriva %.0f mV" % (r["n27"], r["dc"], r["dc1"], r["pp"], r["pa0_9"], r["deriva"]))
