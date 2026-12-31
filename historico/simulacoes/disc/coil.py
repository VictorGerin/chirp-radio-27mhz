# bobinas com fio do cabo de rede: cobre 0,51 mm, com capa ~0,9 mm; voltas encostadas
import math
def L(N,dm,pas=.95): 
    r=dm/2/25.4; l=N*pas/25.4; return r*r*N*N/(9*r+10*l)
for alvo,form in((.22,8),(.44,8),(1.7,8),(.22,10),(.44,10),(1.7,10),(13.3,25)):
    dm=form+.9; N=1.
    while L(N,dm)<alvo: N+=.1
    comp=N*.95; cp=.047*dm/10*10/ .1*.1; Cd=dm/10*(0.1126*comp/dm+.08+.27*math.sqrt(dm/comp)); f=27.084e6 if alvo!=1.7 else 10.7e6
    La=1/(1/(alvo)+0) ; w=2*math.pi*f; Lt=1/(1/(alvo*1e-6)+w*w*Cd*1e-12)*1e6; M=1.
    while L(M,dm)<Lt: M+=.1
    print(f"{alvo} uH tubo {form} mm: {N:.1f} voltas, {comp:.0f} mm, C propria {Cd:.2f} pF; com ela: {M:.1f} voltas; fio {math.pi*dm*N/1000:.2f} m")
