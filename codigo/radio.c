/* Receptor, na ordem em que o sinal passa:
 *   1. radio_adc     ADC -> I e Q -> soma de 8            (na interrupcao)
 *   2. radio_janela  FIR + chirp inverso, NPOS amostras   (daqui em diante, no laco principal)
 *   3. radio_fft, acha_pico, fracao                       onde esta o simbolo
 *   4. busca -> confirma -> le_dados                      uma funcao por estado */
#include "radio.h"
#include "tabelas.h"

enum { BUSCA, CONFIRMA, DADOS };

#define LIM_SOBE   9               /* pico do preambulo / media das outras barras     */
#define LIM_DESCE  8
#define MAX_DESVIO (12 << (SF - 7))/* posicoes: cristais com ate 55 ppm de diferenca  */
#define MAX_ESPERA 4               /* simbolos a esperar pelo chirp que desce         */
#define MAX_FRACOS 4               /* simbolos seguidos sem sinal antes de desistir   */
#define MEIO       (FIR_N / 2)
#define MASC       (ANEL - 1)
#define SIMB_Q8    (PASSOS_SIMB << 8)
#define RAIZ2_Q14  23170           /* 1,4142 em Q14 */

static inline int32_t mulq15(int32_t a, int32_t c) { return (int32_t)(((int64_t)a * c) >> 15); }
/* angulos: uma volta inteira = 2^32 */
#define MEIA_CASA  (1u << (31 - COS_BITS))               /* para arredondar o angulo ate a tabela */
static inline int32_t cosseno(uint32_t angulo) { return tab_cos[angulo >> (32 - COS_BITS)]; }
static inline int32_t seno(uint32_t angulo)    { return cosseno(angulo - (1u << 30)); }

/* ---------- 1. ADC -> I e Q -> soma de 8 ---------- */

/* O sinal chega ao ADC em 80 kHz = 1 volta a cada 8 leituras. Para traze-lo a zero, cada
 * leitura e multiplicada pelo cosseno (da o I) e por menos o seno (da o Q) do seu angulo:
 *
 *   leitura      0      1      2      3      4      5      6      7
 *   angulo       0     45     90    135    180    225    270    315  graus
 *   cosseno      1    0,71     0   -0,71    -1   -0,71     0    0,71
 *   seno         0    0,71     1    0,71     0   -0,71    -1   -0,71
 *
 * As leituras 4 a 7 repetem as 0 a 3 com o sinal trocado. Por isso basta subtrair os pares
 * 0-4, 1-5, 2-6 e 3-7, o que tambem cancela o nivel DC de repouso do PA0. */

/* v * 1,4142 (= 2 * 0,7071), arredondado */
static inline int32_t vezes_raiz2(int32_t v) { return (v * RAIZ2_Q14 + (1 << 13)) >> 14; }

/* 8 leituras do ADC -> 1 par I/Q, com ganho 2 para aproveitar melhor os 16 bits */
static inline void leituras_para_iq(const volatile uint16_t *adc, int16_t *i, int16_t *q)
{
    int32_t em_0   = (int32_t)adc[0] - adc[4];
    int32_t em_45  = (int32_t)adc[1] - adc[5];
    int32_t em_90  = (int32_t)adc[2] - adc[6];
    int32_t em_135 = (int32_t)adc[3] - adc[7];

    *i = (int16_t)( 2 * em_0  + vezes_raiz2(em_45 - em_135));
    *q = (int16_t)(-2 * em_90 - vezes_raiz2(em_45 + em_135));
}

/* Grava um par na memoria circular. Os primeiros FIR_N sao repetidos depois do fim:
 * assim o FIR le sempre em linha reta, sem dar a volta no meio da conta. */
static inline void guarda_iq(radio_t *r, uint32_t passo, int16_t i, int16_t q)
{
    uint32_t lugar = passo & MASC;                       /* resto da divisao por ANEL */
    r->re[lugar] = i;
    r->im[lugar] = q;
    if (lugar < FIR_N) {
        r->re[lugar + ANEL] = i;
        r->im[lugar + ANEL] = q;
    }
}

void radio_adc(radio_t *r, const volatile uint16_t *adc, int n)
{
    uint32_t passo = r->escrito;
    for (int lidas = 0; lidas + ADC_BLOCO <= n; lidas += ADC_BLOCO) {
        int16_t i, q;
        leituras_para_iq(&adc[lidas], &i, &q);
        guarda_iq(r, passo, i, q);
        passo++;
    }
    r->escrito = passo;                                  /* so agora o laco principal ve os novos */
}

/* ---------- 2. FIR + chirp inverso, NPOS saidas a partir do passo t0 ---------- */

static inline int32_t fir(const int16_t *x)
{
    int32_t s = fir_meio[MEIO] * x[MEIO];
    for (int k = 0; k < MEIO; k++) s += fir_meio[k] * (x[k] + x[FIR_N - 1 - k]);
    return (s + (1 << (FIR_DESL - 1))) >> FIR_DESL;      /* volts em Q16 */
}

void radio_janela(radio_t *r, uint32_t t0, int sobe, int32_t corr_q16)
{
    /* 1 posicao de diferenca = 1/NPOS de volta por amostra */
    uint32_t giro = 0, dgiro = (uint32_t)corr_q16 << (16 - SF);
    for (int n = 0; n < NPOS; n++) {
        uint32_t k = (t0 + (uint32_t)(n * DECIM2) - MEIO) & MASC;
        int32_t i = fir(&r->re[k]), q = fir(&r->im[k]);
        /* fase do chirp base = (n*n - NPOS*n) / (2*NPOS) de volta: cai exata na tabela */
        uint32_t chirp = (uint32_t)(n * n - NPOS * n) << (31 - SF);
        uint32_t f = (sobe ? chirp : 0u - chirp) + giro + MEIA_CASA;
        int32_t c = cosseno(f), s = seno(f);
        r->x[n] = mulq15(i, c) + mulq15(q, s);           /* vezes exp(-j fase) */
        r->y[n] = mulq15(q, c) - mulq15(i, s);
        giro += dgiro;
    }
}

/* ---------- 3. FFT e medida do pico ---------- */

static inline void troca(int32_t *a, int32_t *b) { int32_t t = *a; *a = *b; *b = t; }

/* NPOS pontos, 32 bits, sem divisao: cresce no maximo SF bits */
void radio_fft(int32_t *x, int32_t *y)
{
    for (int i = 1, j = 0; i < NPOS; i++) {              /* inverte a ordem dos bits */
        int b = NPOS >> 1;
        for (; j & b; b >>= 1) j ^= b;
        j ^= b;
        if (i < j) {
            troca(&x[i], &x[j]);
            troca(&y[i], &y[j]);
        }
    }
    uint32_t giro = 1u << 31;                            /* meia volta dividida por m */
    for (int m = 1; m < NPOS; m <<= 1, giro >>= 1)
        for (int k = 0; k < m; k++) {
            int32_t c = cosseno((uint32_t)k * giro), s = seno((uint32_t)k * giro);
            for (int a = k; a < NPOS; a += 2 * m) {
                int b = a + m;
                int32_t u = x[b], v = y[b];
                if (k) {                                 /* k = 0: multiplicar por 1 */
                    u = mulq15(x[b], c) + mulq15(y[b], s);
                    v = mulq15(y[b], c) - mulq15(x[b], s);
                }
                x[b] = x[a] - u;
                y[b] = y[a] - v;
                x[a] += u;
                y[a] += v;
            }
        }
}

typedef struct {
    int      pos;                  /* 0 a NPOS-1                                  */
    int32_t  relacao;              /* energia / media das outras barras           */
    uint64_t energia;
} pico_t;

/* maior barra entre -faixa e +faixa */
static pico_t acha_pico(const radio_t *r, int faixa)
{
    pico_t p = { 0, 0, 0 };
    uint64_t soma = 0;
    for (int k = 0; k < NPOS; k++) {
        uint64_t e = (uint64_t)((int64_t)r->x[k] * r->x[k]) + (uint64_t)((int64_t)r->y[k] * r->y[k]);
        soma += e;
        if (e > p.energia && (k <= faixa || k >= NPOS - faixa)) {
            p.energia = e;
            p.pos = k;
        }
    }
    uint64_t media = (soma - p.energia) / (NPOS - 1);
    uint64_t rel = p.energia / (media + 1);
    p.relacao = rel > 1000000 ? 1000000 : (int32_t)rel;
    return p;
}

/* janela + FFT + pico: o chirp que comeca no passo t0 */
static pico_t mede(radio_t *r, uint32_t t0, int sobe, int32_t corr_q16, int faixa)
{
    radio_janela(r, t0, sobe, corr_q16);
    radio_fft(r->x, r->y);
    return acha_pico(r, faixa);
}

/* parte fracionaria do pico, Q16, entre -0,5 e +0,5: usa as duas barras vizinhas (Jacobsen) */
static int32_t fracao(const radio_t *r, int k)
{
    int a = (k - 1) & (NPOS - 1), b = (k + 1) & (NPOS - 1);
    int32_t nr = (r->x[a] - r->x[b]) >> 4;
    int32_t ni = (r->y[a] - r->y[b]) >> 4;
    int32_t dr = (2 * r->x[k] - r->x[a] - r->x[b]) >> 4;
    int32_t di = (2 * r->y[k] - r->y[a] - r->y[b]) >> 4;
    int64_t den = ((int64_t)dr * dr + (int64_t)di * di) >> 16;
    if (den <= 0) return 0;
    int64_t v = ((int64_t)nr * dr + (int64_t)ni * di) / den;
    return v > 32768 ? 32768 : v < -32768 ? -32768 : (int32_t)v;
}

/* ---------- contas de tempo e de energia ---------- */

/* posicao 0 a NPOS-1 -> de menos a mais NPOS/2, em Q16 */
static int32_t com_sinal_q16(int k) { return (k > NPOS / 2 ? k - NPOS : k) * 65536; }

/* 1 amostra do canal (= 1 posicao) sao 5 passos */
static int32_t passos_q8(int32_t amostras_q16) { return (amostras_q16 * DECIM2) >> 8; }
static int32_t amostras_q16(int32_t passos_q8) { return (int32_t)(((int64_t)passos_q8 * 256) / DECIM2); }

/* a janela so comeca em passo inteiro: quanto ela ficou adiante do inicio calculado, Q8 */
static int32_t arredondado_q8(const radio_t *r, uint32_t t0) { return (int32_t)((t0 << 8) - (uint32_t)r->inicio_q8); }

static void adia(radio_t *r, int32_t q8) { r->inicio_q8 += (uint64_t)(int64_t)q8; }

static int parecido(uint64_t a, uint64_t b) { return a < 6 * b && b < 6 * a; }

static uint32_t raiz(uint64_t v)                         /* ate 2^42 */
{
    uint64_t b = (uint64_t)1 << 40, q = 0;
    while (b > v) b >>= 2;
    for (; b; b >>= 2) {
        if (v >= q + b) {
            v -= q + b;
            q = (q >> 1) + b;
        } else {
            q >>= 1;
        }
    }
    return (uint32_t)q;
}

/* ---------- 4. maquina de estados ---------- */

static void volta_a_buscar(radio_t *r, uint32_t t)
{
    r->estado = BUSCA;
    r->t = t;
}

/* o passo mais antigo que ainda se pode ler com folga */
static uint32_t mais_antigo(const radio_t *r) { return r->escrito - (ANEL - 128); }

/* alarme falso: volta para logo depois dele, ate onde a memoria alcanca */
static void desiste(radio_t *r)
{
    uint32_t velho = mais_antigo(r);
    volta_a_buscar(r, (int32_t)(r->t_volta - velho) > 0 ? r->t_volta : velho);
}

/* procura um chirp que sobe, de meio em meio simbolo */
static void busca(radio_t *r, uint32_t t0)
{
    pico_t p = mede(r, t0, 1, 0, NPOS);
    if (p.relacao < LIM_SOBE) {
        r->t = t0 + PASSOS_SIMB / 2;
        return;
    }
    /* supondo cristais iguais, o chirp comecou p.pos amostras antes desta janela */
    int32_t antes = (p.pos << 16) + fracao(r, p.pos);
    r->inicio_q8 = (uint64_t)t0 << 8;
    adia(r, SIMB_Q8 - passos_q8(antes));
    r->t_volta = t0 + PASSOS_SIMB / 2;
    r->e_ref = p.energia;
    r->conta = 0;
    r->estado = CONFIRMA;
    r->cont_alarme++;
}

/* achou o chirp que desce: separa a diferenca dos cristais do atraso e acerta o relogio */
static void sincroniza(radio_t *r, uint32_t t0, const pico_t *desce)
{
    /* alinhado pelo que sobe: atraso + desvio = 0. O que desce mede desvio - atraso */
    int32_t medido = com_sinal_q16(desce->pos) + fracao(r, desce->pos) + amostras_q16(arredondado_q8(r, t0));
    int32_t desvio = medido / 2, atraso = -desvio;

    r->desvio_q16 = r->corr_q16 = desvio;
    r->relacao = desce->relacao;
    /* Quem tem cristal mais rapido manda chirp mais curto. A conta e a mesma no SF7 e no SF8:
     * 1 posicao vale metade dos ppm (2,3 em vez de 4,6), mas o simbolo dura o dobro. */
    r->passo_q8 = SIMB_Q8 - desvio / 86400;
    adia(r, SIMB_Q8 - passos_q8(atraso));
    r->e_ref = (desce->energia + r->e_ref) / 2;
    r->conta = 0;
    r->total = N_TAMANHO;
    r->fracos = 0;
    r->soma_pico = 0;
    r->estado = DADOS;
}

/* espera o chirp que desce, o ultimo do preambulo */
static void confirma(radio_t *r, uint32_t t0)
{
    pico_t sobe = mede(r, t0, 1, 0, NPOS);
    int32_t fracao_sobe = fracao(r, sobe.pos);           /* antes que a proxima medida apague r->x */
    pico_t desce = mede(r, t0, 0, 0, 2 * MAX_DESVIO);

    if (desce.relacao >= LIM_DESCE && desce.energia > sobe.energia && parecido(desce.energia, r->e_ref)) {
        sincroniza(r, t0, &desce);
        return;
    }
    if (sobe.relacao >= LIM_SOBE && sobe.energia > desce.energia) {
        /* outro que sobe, visto inteiro: realinha por ele. O primeiro alarme pode ter
         * pegado so a pontinha do chirp, que mede mal a posicao. */
        int32_t antes = com_sinal_q16(sobe.pos) + fracao_sobe;
        adia(r, arredondado_q8(r, t0) - passos_q8(antes));
        r->e_ref = sobe.energia;
        r->conta = 0;                                    /* a espera pelo que desce recomeca */
    }
    adia(r, SIMB_Q8);
    if (++r->conta >= MAX_ESPERA) desiste(r);
}

static void entrega(const radio_t *r, uint32_t t0, int n, int consertados, pacote_t *p)
{
    p->n = (uint8_t)n;
    for (int i = 0; i < n; i++) p->dados[i] = r->quadro[N_TAMANHO + i];
    p->consertados = (uint8_t)consertados;
    p->desvio_q16 = r->corr_q16;
    p->sinal_q16 = (int32_t)raiz((uint64_t)r->soma_pico / r->total);
    p->relacao = r->relacao;
    p->inicio = t0;
}

/* 2 chirps iguais seguidos: no tamanho nunca acontece, no preambulo sempre */
static int repetiu(const radio_t *r)
{
    if (r->conta < 2) return 0;
    int diferenca = (r->quadro[r->conta - 1] - r->quadro[r->conta - 2] + 1) & (NPOS - 1);
    return diferenca <= 2;                               /* -1, 0 ou +1 posicao */
}

/* le um simbolo do quadro; devolve 1 se ele completou um pacote com CRC certo */
static int le_dados(radio_t *r, uint32_t t0, pacote_t *p)
{
    /* o que sobra do arredondamento do tempo e corrigido na frequencia */
    int32_t corr = r->corr_q16 + amostras_q16(arredondado_q8(r, t0));
    pico_t pico = mede(r, t0, 1, corr, NPOS);

    /* forca muito diferente da do preambulo, ou pico que mal sai do ruido: um ou outro passa,
     * porque a correcao conserta; varios seguidos sao alarme falso ou sinal que sumiu */
    int forca_certa = parecido(pico.energia, r->e_ref);
    r->fracos = forca_certa && pico.relacao >= LIM_DESCE ? 0 : (uint8_t)(r->fracos + 1);
    if ((r->conta == 0 && !forca_certa) || r->fracos > MAX_FRACOS) {
        desiste(r);
        return 0;
    }

    r->corr_q16 += fracao(r, pico.pos) / 4;              /* rastreio: 1/4 do erro por simbolo */
    r->soma_pico += (int64_t)(pico.energia >> (2 * SF)); /* divide por NPOS*NPOS */
    if (pico.relacao < r->relacao) r->relacao = pico.relacao;
    adia(r, r->passo_q8);
    r->quadro[r->conta++] = (uint8_t)pico.pos;

    if (r->conta <= N_TAMANHO && repetiu(r)) {           /* alarme falso, e um pacote comecando */
        desiste(r);
        return 0;
    }
    if (r->conta == N_TAMANHO) {                         /* ja da para saber o tamanho */
        int n = pacote_tamanho(r->quadro);
        if (n < 0) {                                     /* os 3 diferentes: alarme falso */
            desiste(r);
            return 0;
        }
        r->total = (uint16_t)pacote_quadro(n);
    }
    if (r->conta < r->total) return 0;

    volta_a_buscar(r, (uint32_t)(r->inicio_q8 >> 8));
    int n = pacote_tamanho(r->quadro), consertados = pacote_confere(r->quadro, n);
    if (consertados < 0) {
        r->cont_crc_ruim++;
        return 0;
    }
    entrega(r, t0, n, consertados, p);
    r->cont_ok++;
    r->cont_consertados += (uint32_t)consertados;
    return 1;
}

/* ---------- o que o programa chama ---------- */

void radio_inicia(radio_t *r)
{
    uint8_t *p = (uint8_t *)r;
    for (unsigned i = 0; i < sizeof *r; i++) p[i] = 0;
    r->t = MEIO;
}

void radio_recomeca(radio_t *r) { volta_a_buscar(r, r->escrito + 80 + MEIO); }

int radio_ocupado(const radio_t *r) { return r->estado != BUSCA; }

radio_passo_t radio_processa(radio_t *r, pacote_t *p)
{
    uint32_t t0 = r->estado == BUSCA ? r->t : (uint32_t)((r->inicio_q8 + 128) >> 8);

    /* ficou para tras: a memoria ja foi sobrescrita */
    if ((int32_t)(r->escrito - (t0 - MEIO)) > ANEL - 16) {
        if (r->estado != BUSCA) r->cont_atraso++;
        volta_a_buscar(r, mais_antigo(r));
        t0 = r->t;
    }
    /* a janela inteira ainda nao chegou */
    if ((int32_t)(r->escrito - (t0 + PASSOS_SIMB + MEIO)) < 0) return RADIO_FALTA_SINAL;

    switch (r->estado) {
    case BUSCA:    busca(r, t0);    return RADIO_FEZ_PASSO;
    case CONFIRMA: confirma(r, t0); return RADIO_FEZ_PASSO;
    default:       return le_dados(r, t0, p) ? RADIO_TEM_PACOTE : RADIO_FEZ_PASSO;
    }
}
