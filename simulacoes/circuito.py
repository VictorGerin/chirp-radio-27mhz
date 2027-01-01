"""O circuito do radio no ngspice: ideal e montado na placa de ilhas (parasitas.py).

Uso: python circuito.py PASTA_TEMP [caso ...]        os casos estao em CASOS, no fim do arquivo
Alimentacao unica de 3,3 V. Cada caso gera PASTA_TEMP/caso.npy, com as colunas T, PA0, TERRA...
"""

import os
import subprocess
import sys
import time

os.environ["OMP_NUM_THREADS"] = "1"  # senao os casos disputam os nucleos
import numpy as np

import parasitas
from ngspice import MODELO_BC546, Spice
from parasitas import mapa

W0 = 2 * np.pi * 27.080357e6  # centro do canal
TONS = (70e3, 80e3, 90e3)  # tres sinais juntos, dentro e nas bordas do canal
TENSAO_TOM = 1e-4
PASSO_MAX = 1.5e-9

# colunas do resultado de simula()
T, PA0, TERRA, COL1, COMUM, L1B, BASE2, I_ANTENA = range(8)

VALORES = {
    "R1": 100, "R2": 100e3, "R3": 2200, "R4": 220e3, "R5": 2200, "R6": 100,
    "C1": 10e-9, "C2": 150e-12, "C3": 10e-9, "C4": 330e-12, "C5": 10e-9, "C6": 330e-12,
    "C7": 100e-9, "C8": 100e-9, "C9": 100e-6, "L1": 0.22e-6,
}  # fmt: skip
TENSOES_INICIAIS = {"C1": 1, "C3": 0.37, "C4": 1.35, "C5": 0.7, "C6": 1.6, "C7": 3.3, "C8": 3.21, "C9": 3.21}
NH_PERNA = {"Q": 4, "C": 6, "R": 8, "L": 4}
# furo onde se liga a capacitancia de cada rede
CENTRO = {
    "COMUM": "F18", "N1": "H18", "PA6": "M18", "L1B": "I22", "COL1": "G13", "BASE2": "G9", "PA0": "G5",
    "3V3F": "A13", "3V3": "K4", "GND": "J10",
}  # fmt: skip
FITA_MM = {"PA6": 0, "GND_1": 1.27, "3V3": 2.54, "GND_2": 3.81, "PA0": 5.08}  # os 5 fios juntos

# antena de 30 cm, do NEC2 do projeto
X_ANTENA, R_ANTENA = 2898, 17


class Netlist:
    """escala: 0 = circuito ideal, com um no por rede; 1 = parasitas estimados; 2 = o dobro deles."""

    def __init__(self, escala, hfe):
        self.escala = escala
        self.linhas = ["placa", MODELO_BC546.format(hfe=hfe)]
        self.indutores = 0

    def poe(self, *linhas):
        self.linhas += linhas

    def no(self, furo):
        """Nome do no em um furo, dado como "F7" ou (7, 6)."""
        if isinstance(furo, str):
            furo = mapa.furo(furo)
        rede = parasitas.DONO[furo]
        if self.escala:
            return f"{rede}_{mapa.nome(furo)}".lower()
        return "0" if rede == "GND" else rede.lower()

    def indutor(self, a, b, nh):
        self.indutores += 1
        i = self.indutores
        self.poe(f"LP{i} {a} {b} {nh * 1e-9:.4g}", f"RP{i} {a} {b} 100")  # R em paralelo so amortece GHz


def poe_trilhas(net):
    for a, b, nh in parasitas.trechos():
        net.indutor(net.no(a), net.no(b), nh * net.escala)
    net.poe(f"VREF {net.no('K21')} 0 0")  # terra da antena no K21
    for i, ((a, b), pf) in enumerate(parasitas.capacitancias().items()):
        if pf * net.escala > 0.005:
            net.poe(f"CX{i} {net.no(CENTRO[a])} {net.no(CENTRO[b])} {pf * net.escala:.4g}p")


def poe_pernas(net, peca, nos):
    """Indutancia das pernas; devolve os nos do lado de dentro da peca."""
    nos = dict(nos)
    # com 2 terminais, as duas pernas vao somadas de um lado
    for terminal in list(nos) if peca[0] == "Q" else list(nos)[:1]:
        dentro = f"{peca}{ord(terminal)}".lower()
        net.indutor(nos[terminal], dentro, NH_PERNA[peca[0]] * net.escala)
        nos[terminal] = dentro
    if peca[0] in "RL":
        pf = 0.5 if peca == "L1" else 0.2
        net.poe(f"CW{peca} {nos['1']} {nos['2']} {pf * net.escala}p")
    return nos


def poe_peca(net, peca, nos, iniciais):
    if peca[0] == "Q":
        net.poe(f"{peca} {nos['C']} {nos['B']} {nos['E']} Q")
        return
    a, b = nos.values()
    valor = VALORES[peca]
    inicial = f" ic={iniciais[peca]:.6g}" if peca in iniciais else ""
    if peca == "L1":  # Q = 100
        net.poe(f"L1 {a} l1x {valor}", f"RL1 l1x {b} {W0 * valor / 100:.4g}")
    elif peca == "C9":  # eletrolitico: 0,5 ohm em serie
        net.poe(f"C9 {a} c9x {valor}{inicial}", f"RC9 c9x {b} .5")
    else:
        net.poe(f"{peca} {a} {b} {valor:.4g}{inicial}")


def poe_fios_da_blue_pill(net, fita, filtro_pa0):
    """Fios de 8 cm ate a Blue Pill, na distancia dos pinos da barra ou juntos como fita."""
    m = net.escala
    fios = [f for f in mapa.FIOS if f != "L2"]
    ind, cap = parasitas.fios_paralelos(
        [FITA_MM[f] if fita else mapa.furo(mapa.FIOS[f])[0] * mapa.PASSO for f in fios]
    )
    for i, fio in enumerate(fios):
        terra = fio.startswith("GND")
        no, fora = net.no(mapa.FIOS[fio]), "mg" if terra else f"m{fio}".lower()
        net.poe(f"LT{i} {fora} {no} {ind[i, i] * m:.5g}n", f"RT{i} {fora} {no} 1k")
        for j in range(i):
            net.poe(f"KT{i}{j} LT{i} LT{j} {ind[i, j] / ind[i, i]:.4f}")
            if not (terra and fios[j].startswith("GND")):
                net.poe(f"CT{i}{j} {no} {net.no(mapa.FIOS[fios[j]])} {-cap[i, j] * m:.4g}p")
        if not terra:  # o que iria ao infinito vai ao terra
            net.poe(f"CTG{i} {no} {net.no(mapa.FIOS['GND_1'])} {cap[i].sum() * m:.4g}p")
    if filtro_pa0:
        net.poe("RF mpa0 mpin 1k", "CF mpin mg 150p")
    net.poe(f"CPIN {'mpin' if filtro_pa0 else 'mpa0'} mg {5 * m}p")


def poe_antena(net, no_l2, fonte_rf, junta_pf, compensado_pf):
    """Fonte de RF, antena curta (R e C em serie) e a bobina L2, que o montador ajusta para ressoar."""
    ca = 1 / (W0 * X_ANTENA) + compensado_pf * 1e-12
    xa = 1 / (W0 * ca)
    l2 = xa / (1 + xa * W0 * 0.5e-12) / W0  # L2 tem .5 pF proprios
    net.poe(
        f"BRF rf 0 V={fonte_rf}",
        "VI rf rf1 0",
        f"RAN rf1 r0 {R_ANTENA}",
        f"CAN r0 r1 {1 / (W0 * X_ANTENA):.6g}",
        f"CJ r1 0 {junta_pf + 1e-6}p",
        f"L2 r1 r2 {l2:.6g}",
        f"RL2 r2 {no_l2} {X_ANTENA / 200:.4g}",
        f"CL2 r1 {no_l2} .5p",
    )


def onda_pa6(terra, ligada):
    if not ligada:
        return f"VLO lx {terra} 0"
    periodo, subida = 1 / 9e6, 5e-9
    alto = 0.5 / 9e6 - subida
    return f"VLO lx {terra} dc 0 pulse(0 3.3 0 5n 5n {alto:.6g} {periodo:.12g})"


def circuito(
    escala=0.0,
    hfe=300,
    oscilador=True,
    sinal=True,
    junta_pf=0.0,
    compensado_pf=0.0,
    iniciais=None,
    fonte_pa6=None,
    fonte_rf=None,
    fita=False,
    filtro_pa0=False,
):
    """Monta o netlist; devolve (linhas, nos na ordem PA0, TERRA, COL1, COMUM, L1B, BASE2).

    escala: dos parasitas (0 = ideal)     oscilador, sinal: liga o PA6 e os tres tons de teste
    junta_pf: capacitancia a mais entre a juncao L2-antena e o terra
    compensado_pf: quanto disso ja foi descontado no ajuste de L2
    iniciais: tensoes de repouso          fonte_pa6, fonte_rf: trocam as fontes por outras
    fita, filtro_pa0: variantes dos fios ate a Blue Pill, so com parasitas
    """
    net = Netlist(escala, hfe)
    iniciais = {**TENSOES_INICIAIS, **(iniciais or {})}
    iniciais["C1"] = (1.65 if oscilador else 0) - iniciais["C3"]

    if escala:
        poe_trilhas(net)
    for peca, (_, terminais) in mapa.PECAS.items():
        nos = {t: net.no(f) for t, f in terminais.items()}
        if escala:
            nos = poe_pernas(net, peca, nos)
        poe_peca(net, peca, nos, iniciais)
    if escala:
        poe_fios_da_blue_pill(net, fita, filtro_pa0)
        terra = "mg"
    else:
        net.poe("RZ mpa0 pa0 1m", "RZ2 mpa6 pa6 1m", "RZ3 m3v3 3v3 1m")
        terra = "0"

    net.poe(f"V3 v3 {terra} 3.3", "RV3 v3 m3v3 1")
    net.poe(fonte_pa6 or onda_pa6(terra, oscilador), "RPA6 lx mpa6 25")
    if fonte_rf is None:
        tons = [f"{TENSAO_TOM}*sin({2 * np.pi * (27e6 + f):.10g}*time)" for f in TONS]
        fonte_rf = "+".join(tons) if sinal else "0"
    poe_antena(net, net.no(mapa.FIOS["L2"]), fonte_rf, junta_pf, compensado_pf)

    pa0 = "mpin" if escala and filtro_pa0 else "mpa0"
    return net.linhas, [pa0, terra] + [net.no(CENTRO[r]) for r in ("COL1", "COMUM")] + [
        net.no("I21"),
        net.no("G9"),
    ]


# ---------- simular ----------


def simula(spice, opcoes, t0, t1, passo=2 * PASSO_MAX, so_pa0=False):
    """opcoes: argumentos de circuito(). Colunas do resultado: T, PA0, TERRA... I_ANTENA (so T e PA0 com so_pa0)."""
    linhas, nos = circuito(**opcoes)
    linhas += [".option reltol=1e-4 method=trap", f".tran {passo} {t1} {t0} {PASSO_MAX} uic", ".end"]
    vetores = [f"v({n})" for n in nos if n != "0"] + ["i(vi)"]
    a = spice.simula(linhas, vetores[:1] if so_pa0 else vetores)
    assert a[-1, 0] > t1 * 0.999, ("parou antes do fim", a[-1, 0], spice.log[-5:])
    if so_pa0 or "0" not in nos:
        return a
    return np.insert(a, TERRA, 0, axis=1)  # o no 0 nao se grava


def repouso(spice, opcoes):
    """Tensoes ja estabilizadas: 0,8 ms do circuito sem parasitas, duas vezes para acertar a fonte filtrada."""
    iniciais = {}
    for _ in range(2):
        a = simula(spice, {**opcoes, "escala": 0, "sinal": False, "iniciais": iniciais}, 795e-6, 800e-6)
        a = a[a[:, T] >= 796e-6]
        l1b, col1, base2 = (a[:, i] - a[:, TERRA] for i in (L1B, COL1, BASE2))
        # 3,3 V atras de 1 ohm (fonte) + 100 ohm (R6): I = (filtrada - col1) / 2200
        filtrada = ((3.3 - 0.001) / 101 + col1.mean() / 2200) / (1 / 101 + 1 / 2200)
        iniciais = {
            "C3": l1b.mean(), "C5": (col1 - base2).mean(), "C4": col1.mean(), "C6": a[:, PA0].mean(),
            "C8": filtrada, "C9": filtrada,
        }  # fmt: skip
    return iniciais


def roda(caso, opcoes):
    """Simula 100 us depois de estabilizar e grava caso.npy na pasta atual."""
    inicio = time.time()
    spice = Spice()
    iniciais = repouso(spice, opcoes)
    espera = 600e-6
    if opcoes.get("junta_pf"):
        espera = 1000e-6  # L2 fora do ponto muda a polarizacao, que leva 0,9 ms
    elif opcoes.get("escala"):
        espera = 400e-6
    a = simula(spice, {**opcoes, "iniciais": iniciais}, espera, espera + 100e-6)
    np.save(caso + ".npy", a[(a[:, T] >= espera) & (a[:, T] < espera + 100e-6)])
    print(f"{caso}: {time.time() - inicio:.0f} s", flush=True)


# ---------- medir ----------


def ajusta(t, y):
    """Minimos quadrados: deriva (cubica) + tons. A janela de 100 us nao separa tons a 10 kHz por FFT."""
    u = (t - t.mean()) / np.ptp(t) * 2
    todos = list(TONS) + [60e3, 100e3]  # os dois ultimos: intermodulacao vizinha
    colunas = [u**k for k in range(4)]
    colunas += [onda(2 * np.pi * f * t) for f in todos for onda in (np.cos, np.sin)]
    c = np.linalg.lstsq(np.column_stack(colunas), y, rcond=None)[0]
    return c[:4], c[4:]


def tons(t, y):
    """Amplitude complexa de cada um dos TONS."""
    _, c = ajusta(t, y)
    return np.array([c[2 * i] - 1j * c[2 * i + 1] for i in range(len(TONS))])


def deriva(t, y):
    """Quanto a media andou do comeco ao fim da janela."""
    c, _ = ajusta(t, y)
    return 2 * (c[1] + c[3])


def amplitude(t, y, f):
    janela = np.hanning(len(t)) * 2
    return abs(2 * np.mean((y - y.mean()) * janela * np.exp(-2j * np.pi * f * t)))


def mede(caso):
    """Resumo de caso.npy: ganhos complexos, correntes em mA, tensoes DC em V, o resto em mV."""
    a = np.load(caso + ".npy")
    t, pa0 = a[:, T], a[:, PA0] - a[:, TERRA]
    return dict(
        ganho=tons(t, pa0) / TENSAO_TOM,
        antena=[amplitude(t, a[:, I_ANTENA], f) * 1e3 for f in (9e6, 27e6, 45e6)],
        comum_27m=amplitude(t, a[:, COMUM], 27e6) * 1e3,
        dc_pa0=pa0.mean(),
        dc_q1=a[:, COL1].mean(),
        pico_a_pico=np.ptp(pa0) * 1e3,
        pa0_9m=amplitude(t, pa0, 9e6) * 1e3,
        deriva=deriva(t, pa0) * 1e3,
    )


def mostra(caso):
    r = mede(caso)
    print(
        f"{caso:13s} ganho", " ".join("%6.1f" % abs(z) for z in r["ganho"]),
        "| antena mA 9/27/45", " ".join("%.3f" % z for z in r["antena"]),
        "| comum 27M %.0f mV" % r["comum_27m"],
        "| DC PA0 %.2f Q1 %.2f" % (r["dc_pa0"], r["dc_q1"]),
        "| PA0 pp %.1f mV, 9M %.2f mV, deriva %.0f mV" % (r["pico_a_pico"], r["pa0_9m"], r["deriva"]),
    )  # fmt: skip


CASOS = {
    "ideal": {},
    "ideal_hfe200": dict(hfe=200),
    "placa": dict(escala=1),
    "placa_metade": dict(escala=0.5),
    "placa_dobro": dict(escala=2),
    "placa_hfe200": dict(escala=1, hfe=200),
    "cj05": dict(escala=1, junta_pf=0.5),
    "cj1": dict(escala=1, junta_pf=1),
    "cj2": dict(escala=1, junta_pf=2),
    "cj2_ajustada": dict(escala=1, junta_pf=2, compensado_pf=2),
    "sem_lo": dict(escala=1, oscilador=False, sinal=False),
    "sem_lo_dobro": dict(escala=2, oscilador=False, sinal=False),
}


def roda_todos(casos, pasta):
    """Um processo por caso, ate 6 de cada vez."""
    fila, vivos = list(casos), {}
    limite = max(1, min(6, (os.cpu_count() or 4) // 2))
    while fila or vivos:
        while fila and len(vivos) < limite:
            caso = fila.pop(0)
            vivos[caso] = subprocess.Popen([sys.executable, os.path.abspath(__file__), pasta, "--um", caso])
        for caso in [c for c, p in vivos.items() if p.poll() is not None]:
            if vivos.pop(caso).returncode:
                print("FALHOU", caso)
        time.sleep(0.2)


if __name__ == "__main__":
    pasta, pedidos = sys.argv[1], sys.argv[2:]
    os.makedirs(pasta, exist_ok=True)
    if pedidos[:1] == ["--um"]:
        os.chdir(pasta)
        roda(pedidos[1], CASOS[pedidos[1]])
        sys.exit()
    pedidos = pedidos or list(CASOS)
    roda_todos(pedidos, pasta)
    os.chdir(pasta)
    parasitas.mostra()
    for caso in pedidos:
        mostra(caso)
