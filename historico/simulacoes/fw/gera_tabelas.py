"""Gera tabelas.h: seno/cosseno e o FIR da etapa 2, com a conversao para volts embutida."""
import numpy as np
from scipy.signal import remez,freqz
FS2=9e6/14/8; N=45; DESL=12
h=remez(N,[0,6700,9700,FS2/2],[1,0],weight=[1,3],fs=FS2); h/=h.sum()
# etapa 1 entrega amplitude x 4 (soma de 8 meias-ondas) x 2 (um bit a mais) -> dividir por 8
k=h*(3.3/4096)/8*65536*2**DESL
c=np.round(k).astype(int); assert abs(c).max()<32768 and (c==c[::-1]).all()
pior=9890*2*abs(c).sum(); print("soma |c|",abs(c).sum(),"pior acumulado / 2^31: %.2f"%(pior/2**31))
assert 2048*4*2*1.3*abs(c).sum()<2**31
t=np.round(32767*np.cos(2*np.pi*np.arange(256)/256)).astype(int)
f=lambda v,n: ",\n    ".join(",".join("%6d"%x for x in v[i:i+n]) for i in range(0,len(v),n))
open("tabelas.h","w").write(f"""/* gerado por gera_tabelas.py - nao editar */
#define FIR_DESL {DESL}
/* metade do FIR simetrico de {N} pontos (Remez: passa ate 6,7 kHz, corta em 9,7 kHz).
 * Ja inclui 3,3/4096 e a escala da etapa 1: a saida sai em VOLTS, formato Q16. */
static const int16_t fir_meio[{N//2+1}] = {{\n    {f(c[:N//2+1],8)}\n}};
/* cosseno de uma volta em 256 pontos, Q15 */
static const int16_t cos256[256] = {{\n    {f(t,8)}\n}};
""")
if __name__=="__main__":
    w,H=freqz(c/c.sum(),worN=4096,fs=FS2); D=20*np.log10(abs(H)+1e-9)
    for q in(4000,6000,6700,7500,8036,9000,9700,12000,20000): print(q,D[np.argmin(abs(w-q))].round(1))
