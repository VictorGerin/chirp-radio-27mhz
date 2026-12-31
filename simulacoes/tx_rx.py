"""Transmissor em C (tx.c) -> onda do PA6 tique a tique -> canal com ruido -> receptor em C (radio.c).
Uso: python tx_rx.py PASTA_TEMP      cerca de 1 minuto; grava ../graficos/tx_rx.png
O circuito entra so como ganho (267) e dois filtros RC (2,2 k e 330 pF); o ruido e estimado."""
import ctypes as C, os, sys
import numpy as np
from multiprocessing import Pool
from scipy.signal import lfilter, welch
import alcance as al
CK = 72e6


class Tx(C.Structure):
    _fields_ = [("simb", C.c_void_p), ("tipo", C.c_void_p), ("passo", C.c_int32), ("resta", C.c_int32),
                ("tiques", C.c_int32), ("n", C.c_uint8), ("q", C.c_uint8), ("a", C.c_uint8)]


al.L.tx_gera.argtypes = [C.c_void_p, np.ctypeslib.ndpointer(np.uint16), C.c_int]


def intervalos(simb, tipo, k=128):
    """O que o DMA entrega ao TIM2, em pedacos de k, como na interrupcao."""
    s = (C.c_uint8 * len(simb))(*simb); t = (C.c_int8 * len(tipo))(*tipo); x = Tx(); o = []
    al.L.tx_inicia(C.byref(x), s, t, len(simb))
    while True:
        b = np.empty(k, np.uint16); n = al.L.tx_gera(C.byref(x), b, k); o.append(b[:n].astype(int) + 1)
        if n < k:
            return np.concatenate(o)


def pino(p):
    """Nivel do PA6 a cada tique: TIM3 conta de 0 a 7, fica alto de 0 a 3 e zera a cada intervalo."""
    ini = np.cumsum(p) - p
    return (((np.arange(p.sum()) - np.repeat(ini, p)) & 7) < 4).astype(np.float32)


def recebido(simb, tipo, ppm=0., t0=.004, sobra=.02):
    """I e Q (amplitude 1) no PA0 do outro modulo, nos instantes do ADC dele. ppm = diferenca dos cristais."""
    folga = lambda s: np.full(int(s * CK) // 112, 112)
    p = np.concatenate([folga(t0), intervalos(simb, tipo), folga(sobra)])
    w = pino(p); n = np.arange(len(w)); osc = np.exp(-2j * np.pi * .375 * np.arange(8)).astype(np.complex64)
    b = w * osc[n & 7]; b /= abs(b[:800].mean())
    a = np.exp(-1 / (2200 * 330e-12 * CK))
    for _ in range(2):
        b = lfilter([1 - a], [1, -a], b).astype(np.complex64)
    b *= abs(1 - a * np.exp(-2j * np.pi * al.FI / CK)) ** 2 / (1 - a) ** 2     # o ganho 267 ja inclui os RC
    t = np.arange(0, len(w) - 1, 112 * (1 + ppm * 1e-6)); i = t.astype(int); f = t - i
    return (b[i] * (1 - f) + b[i + 1] * f) * np.exp(2j * np.pi * 27e6 * ppm * 1e-6 * t / CK), int(t0 * al.FS)


def lote(a):
    d, seed = a; r = np.random.default_rng([seed, d]); ok = [0, 0]; A = al.Ed(d) * al.G; n = 10
    dd = bytes(r.integers(0, 128, 6, dtype=np.uint8)); s, t = al.monta(dd); ppm = r.uniform(-40, 40)
    z, _ = recebido(s, t, ppm, r.uniform(.003, .012)); m = len(z)
    ph, on = al.onda(s, t, ppm, 0, .005, m)
    for _ in range(n):
        g = np.exp(2j * np.pi * r.random()); q = r.integers(1 << 30)
        for k, y in enumerate((A * (z * g).real, A * on * np.cos(2 * np.pi * ph + np.angle(g)))):
            o = al.passa(al.novo(), al.adc(y, np.random.default_rng(q))); ok[k] += any(x[1] == dd for x in o)
    return d, n, *ok


def grafico(arq):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    s, t = al.monta(bytes([40])); z, k0 = recebido(s, t); ph, on = al.onda(s, t, 0, 0, 0, len(s) * 5120)
    base = np.exp(-2j * np.pi * np.arange(len(z)) / 8)          # leva o centro do canal para 0
    y = z * base; fig, ax = plt.subplots(2, 2, figsize=(14, 9), facecolor="white")
    fir = np.hanning(81); fir /= fir.sum(); v = np.convolve(y, fir, "same"); ms = (np.arange(len(v)) - k0) / al.FS * 1e3
    m = (ms > 20) & (ms < 23)
    ax[0, 0].plot(ms[m], v.real[m], label="I"); ax[0, 0].plot(ms[m], v.imag[m], label="Q"); ax[0, 0].legend()
    ax[0, 0].set(title="I e Q no receptor, trecho do chirp que desce", xlabel="ms", ylabel="amplitude relativa")
    ax[0, 1].specgram(y, NFFT=512, Fs=al.FS / 1e3, noverlap=448, cmap="viridis", vmin=-90)
    ax[0, 1].set(ylim=(-15, 15), title="Pacote com o dado 40: sobe, sobe, desce, tamanho, dado, CRC", xlabel="ms", ylabel="kHz em volta de 27,0804 MHz")
    p = np.concatenate([intervalos(s, t)] * 1); w = pino(p); b = w * np.exp(-2j * np.pi * .375 * (np.arange(len(w)) & 7))
    f, P = welch(b, CK, nperseg=1 << 17, return_onesided=False); o = np.argsort(f); f, P = f[o] / 1e3, 10 * np.log10(P[o] / P.max())
    m = abs(f) < 2500; ax[1, 0].plot(f[m] / 1e3 + 27, P[m], lw=.7)
    ax[1, 0].set(title="Espectro no PA6, antes do filtro da antena", xlabel="MHz", ylabel="dB", ylim=(-90, 3))
    e = np.unwrap(np.angle(z[k0:k0 + len(ph)])) / 2 / np.pi - ph; e -= np.median(e)
    ax[1, 1].plot(np.arange(len(e)) / al.FS * 1e3, e * 360, lw=.5)
    ax[1, 1].set(title="Erro de fase contra o chirp ideal (com o atraso dos filtros RC)", xlabel="ms", ylabel="graus", ylim=(-90, 90))
    for x in (ax[0, 0], ax[1, 0], ax[1, 1]): x.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(arq, dpi=90); print("erro de fase, desvio padrao: %.1f graus" % (e[2000:-2000].std() * 360))


if __name__ == "__main__":
    p = intervalos(*al.monta(bytes(range(24))))
    print("intervalos usados:", sorted(set(p.tolist())), "| tempo por chirp: %.4f ms" % (p.sum() / 30 / CK * 1e3))
    grafico(os.path.join(al.AQUI, "..", "graficos", "tx_rx.png"))
    with Pool(max(1, (os.cpu_count() or 4) // 3)) as pool:
        for d in (30, 80, 150, 175, 185):
            r = np.array(pool.map(lote, [(d, 50 + k) for k in range(40)]))[:, 1:].sum(0)
            print(f"{d} m: {r[0]} pacotes, certos: tx.c {r[1]}, chirp ideal {r[2]}", flush=True)
