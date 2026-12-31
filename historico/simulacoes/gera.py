import random
random.seed(1)

CLK, TR, T0 = 62.5e-9, 5e-9, 1e-6
PPM, JITTER, DERIVA = 50, 100e-12, 10e-12
atrasos = [0, 2, 4, 6]
PERIODOS = 20

pontos = ["0 0"]
tick, anterior, acumulado = 0, 0, 0.0
for d in atrasos:
    for _ in range(PERIODOS * 8):
        v = 5 if (tick - d) % 8 < 4 else 0
        if v != anterior:
            t = (T0 + tick * CLK * (1 + PPM * 1e-6)
                 + acumulado + random.gauss(0, JITTER))
            pontos.append(f"{t:.15e} {anterior} {t + TR:.15e} {v}")
            anterior = v
        acumulado += random.gauss(0, DERIVA)
        tick += 1

pwl = "\n+ ".join(pontos)
medidas = "\n".join(
    f"meas tran {c}{k + 1} avg v(o{c.lower()}) from={10 * k + 8}u to={10 * k + 10}u"
    for k in range(4) for c in "IQ")

print(f"""* QPSK em 2 MHz: pino + filtro LC + 2N2222
VPIN pino_i 0 PWL(
+ {pwl} )
RPINO pino_i pino 25

* Filtro LC com derivacao capacitiva
RS pino tanque 820
L1 tanque l1 6.8u
RL1 l1 0 1.7
CA tanque meio 1.5n
CB meio 0 2.24n
RDC meio 0 1Meg

* Seguidor de emissor, classe A
VCC vcc 0 9
RB1 vcc base 2.2k
RB2 base 0 2.7k
CIN meio base 10n
Q1 vcc base emissor Q2N2222
RE emissor 0 100
COUT emissor saida 100n
RL saida 0 50
.model Q2N2222 NPN(IS=14.34f BF=200 VAF=74 IKF=0.28 ISE=14.34f NE=1.3
+ BR=6 RC=1 RB=10 CJE=22p CJC=7.3p TF=411p TR=46.9n)

* Receptor ideal
BMI mi 0 V=V(saida)*cos(2*pi*2e6*time)
BMQ mq 0 V=V(saida)*sin(2*pi*2e6*time)
R1 mi oi 1k
C1 oi 0 1n
R2 mq oq 1k
C2 oq 0 1n

.tran 5n 40.9u 0 2n
.control
run
{medidas}
meas tran VEdc avg v(emissor) from=38u to=40u
meas tran Vmax max v(saida) from=38u to=40u
meas tran Vmin min v(saida) from=38u to=40u
fourier 2e6 v(pino_i) v(saida)
.endc
.end""")
