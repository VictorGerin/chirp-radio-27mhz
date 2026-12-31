#include "radio.h"
#include "tabelas.h"

enum { BUSCA, CONFIRMA, DADOS };
#ifndef LIM_SOBE
#define LIM_SOBE   9               /* pico do preambulo / media das outras barras */
#endif
#ifndef LIM_DESCE
#define LIM_DESCE  8
#endif
#define MAX_DESVIO 12              /* cristais: ate 12 posicoes = 55 ppm de diferenca */
#define MEIO       (FIR_N / 2)
#define MASC       (ANEL - 1)

/* ---------- etapa 1: ADC -> I e Q -> soma de 8 ---------- */
/* Multiplicar por cos e sen de ADC/8 so usa 0, 1 e 0,7071 (23170/32768).
 * Somar 8 amostras e uma volta inteira: o nivel DC de repouso do PA0 se cancela. */
void radio_adc(radio_t *r, const volatile uint16_t *a, int n)
{
    uint32_t e = r->escrito;
    for (; n >= ADC_BLOCO; n -= ADC_BLOCO, a += ADC_BLOCO) {
        int32_t d04 = (int32_t)a[0] - a[4], d26 = (int32_t)a[2] - a[6];
        int32_t d15 = (int32_t)a[1] - a[5], d37 = (int32_t)a[3] - a[7];
        int16_t i = (int16_t)( 2 * d04 + ((23170 * (d15 - d37) + 8192) >> 14));
        int16_t q = (int16_t)(-2 * d26 - ((23170 * (d15 + d37) + 8192) >> 14));
        uint32_t k = e & MASC;
        r->re[k] = i; r->im[k] = q;
        if (k < FIR_N) { r->re[k + ANEL] = i; r->im[k + ANEL] = q; }
        e++;
    }
    r->escrito = e;
}

/* ---------- etapa 2: FIR + chirp inverso, 128 saidas a partir do passo t0 ---------- */
static inline int32_t fir(const int16_t *x)
{
    int32_t s = fir_meio[MEIO] * x[MEIO];
    for (int k = 0; k < MEIO; k++) s += fir_meio[k] * (x[k] + x[FIR_N - 1 - k]);
    return (s + (1 << (FIR_DESL - 1))) >> FIR_DESL;      /* volts em Q16 */
}
static inline int32_t mulq15(int32_t a, int32_t c) { return (int32_t)(((int64_t)a * c) >> 15); }

void radio_janela(radio_t *r, uint32_t t0, int sobe, int32_t corr_q16)
{
    uint32_t giro = 0, dgiro = (uint32_t)corr_q16 << 9;  /* posicoes Q16 -> voltas por amostra Q32 */
    for (int n = 0; n < NPOS; n++) {
        uint32_t k = (t0 + (uint32_t)(n * DECIM2) - MEIO) & MASC;
        int32_t i = fir(&r->re[k]), q = fir(&r->im[k]);
        /* fase do chirp base = (n*n - 128n)/256 de volta: cai exata na tabela */
        uint32_t ch = (uint32_t)(n * n - NPOS * n) << 24;
        uint32_t f = ((sobe ? ch : 0u - ch) + giro + (1u << 23)) >> 24;
        int32_t c = cos256[f & 255], s = cos256[(f - 64) & 255];
        r->x[n] = mulq15(i, c) + mulq15(q, s);           /* vezes exp(-j fase) */
        r->y[n] = mulq15(q, c) - mulq15(i, s);
        giro += dgiro;
    }
}

/* ---------- FFT de 128 pontos, 32 bits, sem divisao: cresce no maximo 7 bits ---------- */
void fft128(int32_t *x, int32_t *y)
{
    for (int i = 1, j = 0; i < NPOS; i++) {              /* inverte a ordem dos bits */
        int b = NPOS >> 1;
        for (; j & b; b >>= 1) j ^= b;
        j ^= b;
        if (i < j) { int32_t t = x[i]; x[i] = x[j]; x[j] = t; t = y[i]; y[i] = y[j]; y[j] = t; }
    }
    for (int m = 1, passo = 128; m < NPOS; m <<= 1, passo >>= 1)
        for (int k = 0; k < m; k++) {
            int f = k * passo;
            int32_t c = cos256[f & 255], s = cos256[(f - 64) & 255];
            for (int a = k; a < NPOS; a += 2 * m) {
                int b = a + m;
                int32_t u, v;
                if (k == 0) { u = x[b]; v = y[b]; }
                else { u = mulq15(x[b], c) + mulq15(y[b], s); v = mulq15(y[b], c) - mulq15(x[b], s); }
                x[b] = x[a] - u; y[b] = y[a] - v;
                x[a] += u;       y[a] += v;
            }
        }
}

/* maior barra, entre -faixa e +faixa; *rel = energia dela / media das outras; devolve a energia */
static uint64_t pico(const radio_t *r, int faixa, int *pos, int32_t *rel)
{
    uint64_t m = 0, soma = 0;
    for (int k = 0; k < NPOS; k++) {
        uint64_t e = (uint64_t)((int64_t)r->x[k] * r->x[k]) + (uint64_t)((int64_t)r->y[k] * r->y[k]);
        soma += e;
        if (e > m && (k <= faixa || k >= NPOS - faixa)) { m = e; *pos = k; }
    }
    soma = (soma - m) / (NPOS - 1);
    uint64_t q = m / (soma + 1);
    *rel = q > 1000000 ? 1000000 : (int32_t)q;
    return m;
}

/* parte fracionaria do pico, Q16, entre -0,5 e +0,5: usa as duas barras vizinhas (Jacobsen) */
static int32_t fracao(const radio_t *r, int k)
{
    int a = (k - 1) & (NPOS - 1), b = (k + 1) & (NPOS - 1);
    int32_t nr = (r->x[a] - r->x[b]) >> 4, ni = (r->y[a] - r->y[b]) >> 4;
    int32_t dr = (2 * r->x[k] - r->x[a] - r->x[b]) >> 4, di = (2 * r->y[k] - r->y[a] - r->y[b]) >> 4;
    int64_t den = ((int64_t)dr * dr + (int64_t)di * di) >> 16;
    if (den <= 0) return 0;
    int64_t v = ((int64_t)nr * dr + (int64_t)ni * di) / den;
    return v > 32768 ? 32768 : v < -32768 ? -32768 : (int32_t)v;
}

/* ---------- pacote ---------- */
/* codigo Gray: errar para a posicao vizinha estraga 1 bit so */
static uint8_t gray(uint8_t s)  { return (uint8_t)(s ^ (s >> 1)); }
static uint8_t desgray(uint8_t v) { v ^= v >> 1; v ^= v >> 2; v ^= v >> 4; return v & (NPOS - 1); }

static uint16_t crc14(const uint8_t *d, int n)
{
    uint16_t c = 0x3FFF;
    while (n--) {
        c ^= (uint16_t)(*d++ << 7);
        for (int b = 0; b < 7; b++) c = (uint16_t)((c & 0x2000) ? ((c << 1) ^ 0x0805) : (c << 1)) & 0x3FFF;
    }
    return c;
}

int pacote_monta(const uint8_t *dados, int n, uint8_t *simb, int8_t *tipo)
{
    uint8_t v[1 + MAX_DADOS + 2];
    if (n > MAX_DADOS) return 0;
    v[0] = (uint8_t)n;
    for (int i = 0; i < n; i++) v[1 + i] = dados[i] & (NPOS - 1);
    uint16_t c = crc14(v, n + 1);
    v[n + 1] = (uint8_t)(c >> 7); v[n + 2] = c & 127;
    for (int i = 0; i < N_PREAMBULO; i++) { simb[i] = 0; tipo[i] = 1; }
    tipo[N_PREAMBULO - 1] = -1;
    for (int i = 0; i < n + 3; i++) { simb[N_PREAMBULO + i] = desgray(v[i]); tipo[N_PREAMBULO + i] = 1; }
    return n + EXTRA;
}

/* ---------- maquina de estados ---------- */
void radio_inicia(radio_t *r)
{
    uint8_t *p = (uint8_t *)r;
    for (unsigned i = 0; i < sizeof *r; i++) p[i] = 0;
    r->t = MEIO;
}

static int tem(const radio_t *r, uint32_t t0)            /* a janela inteira ja chegou? */
{
    return (int32_t)(r->escrito - (t0 + PASSOS_SIMB + MEIO)) >= 0;
}

static void rebusca(radio_t *r, uint32_t t) { r->estado = BUSCA; r->t = t; }

void radio_recomeca(radio_t *r) { rebusca(r, r->escrito + 80 + MEIO); }
int  radio_ocupado(const radio_t *r) { return r->estado != BUSCA; }

/* alarme falso: volta para logo depois dele, ate onde a memoria alcanca */
static void desiste(radio_t *r)
{
    uint32_t velho = r->escrito - (ANEL - 128);
    rebusca(r, (int32_t)(r->t_volta - velho) > 0 ? r->t_volta : velho);
}
static int parecido(uint64_t a, uint64_t b) { return a < 6 * b && b < 6 * a; }

/* Q16 de amostras -> Q8 de passos (1 amostra = 5 passos) */
static int32_t q16_passos(int32_t v) { return (v * DECIM2) >> 8; }

int radio_processa(radio_t *r, pacote_t *p)
{
    int k = 0, kd = 0;
    int32_t rel, reld;
    uint64_t e0;

    /* ficou para tras: a memoria ja foi sobrescrita */
    uint32_t t0 = r->estado == BUSCA ? r->t : (r->inicio_q8 + 128) >> 8;
    if ((int32_t)(r->escrito - (t0 - MEIO)) > ANEL - 16) {
        if (r->estado != BUSCA) r->cont_atraso++;
        rebusca(r, r->escrito - (ANEL - 128));
        t0 = r->t;
    }
    if (!tem(r, t0)) return 0;

    switch (r->estado) {
    case BUSCA:                                          /* procura um chirp que sobe */
        radio_janela(r, t0, 1, 0);
        fft128(r->x, r->y);
        e0 = pico(r, NPOS, &k, &rel);
        if (rel < LIM_SOBE) { r->t = t0 + PASSOS_SIMB / 2; return 0; }
        {   /* supondo cristais iguais, o chirp comecou k amostras antes desta janela */
            int32_t u = (k << 16) + fracao(r, k);
            r->inicio_q8 = (t0 << 8) - (uint32_t)q16_passos(u) + (PASSOS_SIMB << 8);
        }
        r->t_volta = t0 + PASSOS_SIMB / 2;
        r->e_ref = e0;
        r->conta = 0;
        r->estado = CONFIRMA;
        r->cont_alarme++;
        return 0;

    case CONFIRMA: {                                     /* espera o chirp que desce */
        uint64_t es, ed;
        int32_t fs;
        radio_janela(r, t0, 1, 0);
        fft128(r->x, r->y);
        es = pico(r, NPOS, &k, &rel);
        fs = fracao(r, k);
        radio_janela(r, t0, 0, 0);
        fft128(r->x, r->y);
        ed = pico(r, 2 * MAX_DESVIO, &kd, &reld);
        if (reld >= LIM_DESCE && ed > es && parecido(ed, r->e_ref)) {
            int32_t d = ((kd > NPOS / 2 ? kd - NPOS : kd) * 65536) + fracao(r, kd);
            int32_t arred = (int32_t)(t0 << 8) - (int32_t)r->inicio_q8;     /* Q8 de passo */
            /* alinhado pelo que sobe:  atraso + desvio = 0.  O que desce mede desvio - atraso = d */
            d += (int32_t)(((int64_t)arred * 256) / DECIM2);
            int32_t desvio = d / 2, atraso = -desvio;
            r->desvio_q16 = desvio;
            r->corr_q16 = desvio;
            r->relacao = reld;
            /* quem tem cristal mais rapido manda chirp mais curto: 1 posicao = 4,6 partes por milhao */
            r->passo_q8 = (PASSOS_SIMB << 8) - desvio / 86400;
            r->inicio_q8 += (uint32_t)((PASSOS_SIMB << 8) - q16_passos(atraso));
            r->conta = 0; r->total = 1; r->soma_pico = 0; r->fracos = 0;
            r->e_ref = (ed + r->e_ref) / 2;
            r->estado = DADOS;
            return 0;
        }
        if (rel >= LIM_SOBE && es > ed) {
            /* outro que sobe, visto inteiro: realinha por ele. O primeiro alarme pode ter
             * pegado so a pontinha do chirp, que mede mal a posicao. */
            int32_t arred = (int32_t)(t0 << 8) - (int32_t)r->inicio_q8;
            int32_t u = ((k > NPOS / 2 ? k - NPOS : k) * 65536) + fs;
            r->inicio_q8 += (uint32_t)(arred - q16_passos(u));
            r->e_ref = es;
        }
        r->inicio_q8 += PASSOS_SIMB << 8;
        if (++r->conta >= 4) {
            desiste(r);
        }
        return 0;
    }

    default: {                                           /* DADOS */
        /* o que sobra do arredondamento do tempo e corrigido na frequencia */
        int32_t arred = (int32_t)(t0 << 8) - (int32_t)r->inicio_q8;
        radio_janela(r, t0, 1, r->corr_q16 + (int32_t)(((int64_t)arred * 256) / DECIM2));
        fft128(r->x, r->y);
        uint64_t e = pico(r, NPOS, &k, &rel);
        /* forca muito diferente da do preambulo: travou em ruido ou o sinal sumiu */
        if (parecido(e, r->e_ref)) r->fracos = 0; else r->fracos++;
        if (r->fracos && (r->conta == 0 || r->fracos > 2)) { desiste(r); return 0; }
        r->corr_q16 += fracao(r, k) / 4;                 /* rastreio: 1/4 do erro por simbolo */
        r->soma_pico += (int64_t)(e >> 14);              /* divide por 128*128 */
        if (rel < r->relacao) r->relacao = rel;
        r->simb[r->conta++] = gray((uint8_t)k);
        r->inicio_q8 += (uint32_t)r->passo_q8;
        if (r->conta == 1) {
            if (r->simb[0] > MAX_DADOS) { desiste(r); return 0; }
            r->total = (uint8_t)(r->simb[0] + 3);
        }
        if (r->conta < r->total) return 0;
        rebusca(r, r->inicio_q8 >> 8);
        {
            int n = r->simb[0];
            uint16_t c = crc14(r->simb, n + 1);
            if (r->simb[n + 1] != (c >> 7) || r->simb[n + 2] != (c & 127)) { r->cont_crc_ruim++; return 0; }
            p->n = (uint8_t)n;
            for (int i = 0; i < n; i++) p->dados[i] = r->simb[1 + i];
            p->desvio_q16 = r->corr_q16;
            p->relacao = r->relacao;
            p->inicio = t0;
            {   /* raiz quadrada inteira da energia media */
                uint64_t v = (uint64_t)r->soma_pico / r->total, b = (uint64_t)1 << 40, q = 0;
                while (b > v) b >>= 2;
                while (b) { if (v >= q + b) { v -= q + b; q = (q >> 1) + b; } else q >>= 1; b >>= 2; }
                p->sinal_q16 = (int32_t)q;
            }
        }
        r->cont_ok++;
        return 1; }
    }
}
