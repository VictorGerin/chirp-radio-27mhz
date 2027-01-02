/* Receptor, na ordem em que o sinal passa:
 *   1. radio_adc     ADC -> I e Q -> soma de 8            (na interrupcao)
 *   2. radio_janela  FIR + chirp inverso, NPOS amostras   (daqui em diante, no laco principal)
 *   3. radio_fft, acha_pico, fracao_do_pico_q16           onde esta o simbolo
 *   4. busca -> confirma -> le_dados                      uma funcao por estado
 * As palavras passo, amostra, janela, posicao e destaque estao explicadas em radio.h. */
#include "radio.h"
#include "tabelas.h"

enum { BUSCA, CONFIRMA, DADOS };

#define DESTAQUE_MIN_SOBE  9         /* para aceitar um chirp do preambulo            */
#define DESTAQUE_MIN_DESCE 8
#define DESTAQUE_MIN_DADOS 8         /* abaixo disso o simbolo conta como fraco       */
#define MAX_DESVIO   (12 << (SF - 7))/* posicoes: cristais com ate 55 ppm de diferenca */
#define MAX_ESPERAS  4               /* janelas a esperar pelo chirp que desce        */
#define MAX_FRACOS   4               /* simbolos seguidos sem sinal antes de desistir */
#define MEIO_FIR     (PONTOS_DO_FIR / 2)
#define MASCARA_ANEL (PASSOS_NO_ANEL - 1)
#define CHIRP_Q8     (PASSOS_POR_CHIRP << 8)             /* duracao do chirp, em passos */

static inline int32_t vezes_q15(int32_t a, int32_t b_q15) { return (int32_t)(((int64_t)a * b_q15) >> 15); }
/* Antes de um for: o compilador escreve as n voltas uma atras da outra, sem laco. O -O2 sozinho
 * nao faz isso. Sao 2 macros para que n vire numero antes de virar texto. */
#define TEXTO(x)     #x
#define DESENROLA(n) _Pragma(TEXTO(GCC unroll n))

/* angulos: uma volta inteira = 2^32 */
#define MEIA_CASA  (1u << (31 - COS_BITS))               /* para arredondar o angulo ate a tabela */
static inline int32_t cosseno(uint32_t angulo) { return tab_cos[angulo >> (32 - COS_BITS)]; }
static inline int32_t seno(uint32_t angulo)    { return cosseno(angulo - (1u << 30)); }

/* gira o vetor (i, q) de um angulo para tras:
 *   | i' |   |  cos  sen | | i |
 *   | q' | = | -sen  cos | | q |   */
static inline void gira_para_tras(int32_t *i, int32_t *q, int32_t cos_q15, int32_t sen_q15)
{
    int32_t i_novo = vezes_q15(*i, cos_q15) + vezes_q15(*q, sen_q15);
    int32_t q_novo = vezes_q15(*q, cos_q15) - vezes_q15(*i, sen_q15);
    *i = i_novo;
    *q = q_novo;
}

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

#if LEITURAS_POR_PASSO != 8
#error "leituras_para_iq so funciona com 8 leituras por volta (45 graus cada)"
#endif
#define MEIA_VOLTA (LEITURAS_POR_PASSO / 2)              /* 4 leituras = 180 graus */

/* meia volta de cosseno e de seno, de 45 em 45 graus, em Q14 (16384 = 1) */
static const int32_t cosseno_q14[MEIA_VOLTA] = { 16384, 11585, 0, -11585 };
static const int32_t seno_q14[MEIA_VOLTA]    = { 0, 11585, 16384, 11585 };

/* 8 leituras do ADC -> 1 par I/Q, com ganho 2 para aproveitar melhor os 16 bits */
static inline void leituras_para_iq(const volatile uint16_t leituras[LEITURAS_POR_PASSO], int16_t *i, int16_t *q)
{
    int32_t soma_i = 0, soma_q = 0;
    DESENROLA(MEIA_VOLTA)
    for (int k = 0; k < MEIA_VOLTA; k++) {
        /* meia volta depois, o cosseno e o seno trocam de sinal: por isso a subtracao */
        int32_t diferenca = (int32_t)leituras[k] - leituras[k + MEIA_VOLTA];
        soma_i += diferenca * cosseno_q14[k];
        soma_q -= diferenca * seno_q14[k];
    }
    /* volta da escala Q14, ja com o ganho 2: desloca 13 em vez de 14; o 1 << 12 arredonda */
    *i = (int16_t)((soma_i + (1 << 12)) >> 13);
    *q = (int16_t)((soma_q + (1 << 12)) >> 13);
}

/* Grava um par na memoria circular. Os primeiros PONTOS_DO_FIR sao repetidos depois do fim:
 * assim o FIR le sempre em linha reta, sem dar a volta no meio da conta. */
static inline void guarda_iq(radio_t *radio, uint32_t passo, int16_t i, int16_t q)
{
    uint32_t lugar = passo & MASCARA_ANEL;               /* resto da divisao por PASSOS_NO_ANEL */
    radio->anel_i[lugar] = i;
    radio->anel_q[lugar] = q;
    if (lugar < PONTOS_DO_FIR) {
        radio->anel_i[lugar + PASSOS_NO_ANEL] = i;
        radio->anel_q[lugar + PASSOS_NO_ANEL] = q;
    }
}

void radio_adc(radio_t *radio, const volatile uint16_t *leituras, int n_leituras)
{
    uint32_t passo = radio->passos_gravados;
    for (int lidas = 0; lidas + LEITURAS_POR_PASSO <= n_leituras; lidas += LEITURAS_POR_PASSO) {
        int16_t i, q;
        leituras_para_iq(&leituras[lidas], &i, &q);
        guarda_iq(radio, passo, i, q);
        passo++;
    }
    radio->passos_gravados = passo;                      /* so agora o laco principal ve os novos */
}

/* ---------- 2. FIR + chirp inverso: NPOS amostras a partir de inicio_janela ---------- */

/* media ponderada de 45 pontos seguidos; os pesos sao simetricos, e cada um serve para dois */
static inline int32_t filtra(const int16_t *pontos)
{
    int32_t soma = fir_meio[MEIO_FIR] * pontos[MEIO_FIR];
    for (int k = 0; k < MEIO_FIR; k++) soma += fir_meio[k] * (pontos[k] + pontos[PONTOS_DO_FIR - 1 - k]);
    return (soma + (1 << (FIR_DESL - 1))) >> FIR_DESL;   /* volts em Q16 */
}

void radio_janela(radio_t *radio, uint32_t inicio_janela, int sobe, int32_t correcao_q16)
{
    /* cristais diferentes fazem o sinal girar: cada posicao de diferenca da 1/NPOS de volta por amostra */
    uint32_t giro = 0, giro_por_amostra = (uint32_t)correcao_q16 << (16 - SF);
    for (int n = 0; n < NPOS; n++) {
        uint32_t lugar = (inicio_janela + (uint32_t)(n * PASSOS_POR_AMOSTRA) - MEIO_FIR) & MASCARA_ANEL;
        int32_t i = filtra(&radio->anel_i[lugar]), q = filtra(&radio->anel_q[lugar]);
        /* angulo do chirp de posicao 0 = (n*n - NPOS*n) / (2*NPOS) de volta: cai exato na tabela */
        uint32_t angulo_chirp = (uint32_t)(n * n - NPOS * n) << (31 - SF);
        uint32_t angulo = (sobe ? angulo_chirp : 0u - angulo_chirp) + giro + MEIA_CASA;
        gira_para_tras(&i, &q, cosseno(angulo), seno(angulo));   /* o chirp vira um tom parado */
        radio->janela_i[n] = i;
        radio->janela_q[n] = q;
        giro += giro_por_amostra;
    }
}

/* ---------- 3. FFT e medida do pico ---------- */

static inline void troca(int32_t *a, int32_t *b) { int32_t guardado = *a; *a = *b; *b = guardado; }

/* NPOS pontos, 32 bits, sem divisao: cresce no maximo SF bits */
void radio_fft(int32_t *re, int32_t *im)
{
    /* poe cada ponto no lugar que tem os mesmos bits em ordem inversa: 00000001 troca com 10000000 */
    for (int i = 1, invertido = 0; i < NPOS; i++) {
        int bit = NPOS >> 1;                             /* soma 1 a "invertido", da esquerda para a direita */
        for (; invertido & bit; bit >>= 1) invertido ^= bit;
        invertido ^= bit;
        if (i < invertido) {
            troca(&re[i], &re[invertido]);
            troca(&im[i], &im[invertido]);
        }
    }
    /* junta FFTs pequenas, duas a duas, em FFTs com o dobro do tamanho: 2, 4, 8... ate NPOS */
    uint32_t angulo_base = 1u << 31;                     /* meia volta dividida por "metade" */
    for (int metade = 1; metade < NPOS; metade <<= 1, angulo_base >>= 1)
        for (int k = 0; k < metade; k++) {
            int32_t cos_q15 = cosseno((uint32_t)k * angulo_base), sen_q15 = seno((uint32_t)k * angulo_base);
            for (int a = k; a < NPOS; a += 2 * metade) { /* a na primeira metade, b na segunda */
                int b = a + metade;
                int32_t girado_re = re[b], girado_im = im[b];
                if (k) gira_para_tras(&girado_re, &girado_im, cos_q15, sen_q15);   /* k = 0: girar zero */
                re[b] = re[a] - girado_re;
                im[b] = im[a] - girado_im;
                re[a] += girado_re;
                im[a] += girado_im;
            }
        }
}

/* a maior barra da FFT */
typedef struct {
    int      posicao;              /* 0 a NPOS-1                                  */
    int32_t  destaque;             /* energia / media das outras barras           */
    uint64_t energia;
} pico_t;

/* maior barra entre -faixa e +faixa */
static pico_t acha_pico(const radio_t *radio, int faixa)
{
    pico_t pico = { 0, 0, 0 };
    uint64_t soma = 0;
    for (int k = 0; k < NPOS; k++) {
        int32_t i = radio->janela_i[k], q = radio->janela_q[k];
        uint64_t energia = (uint64_t)((int64_t)i * i) + (uint64_t)((int64_t)q * q);
        soma += energia;
        if (energia > pico.energia && (k <= faixa || k >= NPOS - faixa)) {
            pico.energia = energia;
            pico.posicao = k;
        }
    }
    uint64_t media_das_outras = (soma - pico.energia) / (NPOS - 1);
    uint64_t destaque = pico.energia / (media_das_outras + 1);
    pico.destaque = destaque > 1000000 ? 1000000 : (int32_t)destaque;
    return pico;
}

/* janela + FFT + pico: que chirp comeca em inicio_janela? */
static pico_t mede_chirp(radio_t *radio, uint32_t inicio_janela, int sobe, int32_t correcao_q16, int faixa)
{
    radio_janela(radio, inicio_janela, sobe, correcao_q16);
    radio_fft(radio->janela_i, radio->janela_q);
    return acha_pico(radio, faixa);
}

/* O pico verdadeiro pode cair entre duas barras. Devolve quanto somar a posicao, entre -0,5 e
 * +0,5, usando as duas barras vizinhas (formula de Jacobsen, com numeros complexos):
 *   fracao = parte real de (antes - depois) / (2 * pico - antes - depois) */
static int32_t fracao_do_pico_q16(const radio_t *radio, int posicao)
{
    const int32_t *re = radio->janela_i, *im = radio->janela_q;
    int antes = (posicao - 1) & (NPOS - 1), depois = (posicao + 1) & (NPOS - 1);
    int32_t cima_re  = (re[antes] - re[depois]) >> 4;
    int32_t cima_im  = (im[antes] - im[depois]) >> 4;
    int32_t baixo_re = (2 * re[posicao] - re[antes] - re[depois]) >> 4;
    int32_t baixo_im = (2 * im[posicao] - im[antes] - im[depois]) >> 4;
    int64_t divisor = ((int64_t)baixo_re * baixo_re + (int64_t)baixo_im * baixo_im) >> 16;
    if (divisor <= 0) return 0;
    int64_t fracao = ((int64_t)cima_re * baixo_re + (int64_t)cima_im * baixo_im) / divisor;
    return fracao > 32768 ? 32768 : fracao < -32768 ? -32768 : (int32_t)fracao;
}

/* ---------- contas de tempo e de energia ---------- */

/* as posicoes dao a volta: no SF8, a 255 e a vizinha de baixo da 0, ou seja, -1 */
static int32_t com_sinal_q16(int posicao) { return (posicao > NPOS / 2 ? posicao - NPOS : posicao) * 65536; }

static int32_t amostras_para_passos_q8(int32_t amostras_q16) { return (amostras_q16 * PASSOS_POR_AMOSTRA) >> 8; }
static int32_t passos_para_amostras_q16(int32_t passos_q8)
{
    return (int32_t)(((int64_t)passos_q8 * 256) / PASSOS_POR_AMOSTRA);
}

/* A janela so comeca em passo inteiro, mas o chirp pode comecar no meio de um.
 * Devolve quantos passos a janela ficou adiante do comeco calculado do chirp. */
static int32_t janela_adiante_q8(const radio_t *radio, uint32_t inicio_janela)
{
    return (int32_t)((inicio_janela << 8) - (uint32_t)radio->proximo_chirp_q8);
}

/* empurra o comeco do proximo chirp para a frente (para tras, se for negativo) */
static void adia_proximo_chirp(radio_t *radio, int32_t passos_q8)
{
    radio->proximo_chirp_q8 += (uint64_t)(int64_t)passos_q8;
}

static int energia_parecida(uint64_t a, uint64_t b) { return a < 6 * b && b < 6 * a; }

static uint32_t raiz_quadrada(uint64_t valor)            /* ate 2^42; acha um bit da raiz por volta */
{
    uint64_t bit = (uint64_t)1 << 40, raiz = 0;
    while (bit > valor) bit >>= 2;
    for (; bit; bit >>= 2) {
        if (valor >= raiz + bit) {
            valor -= raiz + bit;
            raiz = (raiz >> 1) + bit;
        } else {
            raiz >>= 1;
        }
    }
    return (uint32_t)raiz;
}

/* ---------- 4. maquina de estados ---------- */

static void volta_a_buscar(radio_t *radio, uint32_t a_partir_de)
{
    radio->estado = BUSCA;
    radio->proxima_janela = a_partir_de;
}

/* o passo mais antigo que ainda se pode ler com folga */
static uint32_t passo_mais_antigo(const radio_t *radio) { return radio->passos_gravados - (PASSOS_NO_ANEL - 128); }

/* alarme falso: volta para logo depois dele, ate onde a memoria alcanca */
static void desiste(radio_t *radio)
{
    uint32_t mais_antigo = passo_mais_antigo(radio);
    int ainda_guardado = (int32_t)(radio->volta_se_falso - mais_antigo) > 0;
    volta_a_buscar(radio, ainda_guardado ? radio->volta_se_falso : mais_antigo);
}

/* procura um chirp que sobe, de meio em meio chirp */
static void busca(radio_t *radio, uint32_t inicio_janela)
{
    pico_t sobe = mede_chirp(radio, inicio_janela, 1, 0, NPOS);
    if (sobe.destaque < DESTAQUE_MIN_SOBE) {
        radio->proxima_janela = inicio_janela + PASSOS_POR_CHIRP / 2;
        return;
    }
    /* O preambulo e transmitido na posicao 0. Se foi medido em outra, e porque o chirp comecou
     * antes desta janela: uma amostra por posicao, supondo cristais iguais. */
    int32_t comecou_antes_q16 = (sobe.posicao << 16) + fracao_do_pico_q16(radio, sobe.posicao);
    radio->proximo_chirp_q8 = (uint64_t)inicio_janela << 8;
    adia_proximo_chirp(radio, CHIRP_Q8 - amostras_para_passos_q8(comecou_antes_q16));
    radio->volta_se_falso = inicio_janela + PASSOS_POR_CHIRP / 2;
    radio->energia_preambulo = sobe.energia;
    radio->esperas = 0;
    radio->estado = CONFIRMA;
    radio->cont_alarmes++;
}

/* achou o chirp que desce: separa a diferenca dos cristais do atraso e acerta o relogio */
static void sincroniza(radio_t *radio, uint32_t inicio_janela, const pico_t *desce)
{
    /* alinhado pelo que sobe: atraso + desvio = 0. O que desce mede desvio - atraso */
    int32_t medido_q16 = com_sinal_q16(desce->posicao) + fracao_do_pico_q16(radio, desce->posicao)
                       + passos_para_amostras_q16(janela_adiante_q8(radio, inicio_janela));
    int32_t desvio_q16 = medido_q16 / 2, atraso_q16 = -desvio_q16;

    radio->correcao_q16 = desvio_q16;
    radio->pior_destaque = desce->destaque;
    /* Quem tem cristal mais rapido manda chirp mais curto. A conta e a mesma no SF7 e no SF8:
     * 1 posicao vale metade dos ppm (2,3 em vez de 4,6), mas o chirp dura o dobro. */
    radio->duracao_chirp_q8 = CHIRP_Q8 - desvio_q16 / 86400;
    adia_proximo_chirp(radio, CHIRP_Q8 - amostras_para_passos_q8(atraso_q16));
    radio->energia_preambulo = (desce->energia + radio->energia_preambulo) / 2;
    radio->simbolos_lidos = 0;
    radio->simbolos_no_quadro = N_TAMANHO;               /* por enquanto, ler so o tamanho */
    radio->fracos_seguidos = 0;
    radio->soma_energia = 0;
    radio->estado = DADOS;
}

/* espera o chirp que desce, o ultimo do preambulo */
static void confirma(radio_t *radio, uint32_t inicio_janela)
{
    pico_t sobe = mede_chirp(radio, inicio_janela, 1, 0, NPOS);
    int32_t fracao_sobe_q16 = fracao_do_pico_q16(radio, sobe.posicao);   /* a proxima medida apaga a janela */
    pico_t desce = mede_chirp(radio, inicio_janela, 0, 0, 2 * MAX_DESVIO);

    if (desce.destaque >= DESTAQUE_MIN_DESCE && desce.energia > sobe.energia
        && energia_parecida(desce.energia, radio->energia_preambulo)) {
        sincroniza(radio, inicio_janela, &desce);
        return;
    }
    if (sobe.destaque >= DESTAQUE_MIN_SOBE && sobe.energia > desce.energia) {
        /* outro que sobe, visto inteiro: realinha por ele. O primeiro alarme pode ter
         * pegado so a pontinha do chirp, que mede mal a posicao. */
        int32_t comecou_antes_q16 = com_sinal_q16(sobe.posicao) + fracao_sobe_q16;
        adia_proximo_chirp(radio, janela_adiante_q8(radio, inicio_janela)
                                  - amostras_para_passos_q8(comecou_antes_q16));
        radio->energia_preambulo = sobe.energia;
        radio->esperas = 0;                              /* a espera pelo que desce recomeca */
    }
    adia_proximo_chirp(radio, CHIRP_Q8);
    if (++radio->esperas >= MAX_ESPERAS) desiste(radio);
}

static void entrega(const radio_t *radio, uint32_t inicio_janela, int n_dados, int consertados, pacote_t *pacote)
{
    pacote->n_dados = (uint8_t)n_dados;
    for (int i = 0; i < n_dados; i++) pacote->dados[i] = radio->quadro[N_TAMANHO + i];
    pacote->consertados = (uint8_t)consertados;
    pacote->desvio_cristais_q16 = radio->correcao_q16;
    pacote->sinal_volts_q16 = (int32_t)raiz_quadrada((uint64_t)radio->soma_energia / radio->simbolos_no_quadro);
    pacote->pior_destaque = radio->pior_destaque;
    pacote->inicio_ultimo_chirp = inicio_janela;
}

/* 2 chirps iguais seguidos: no tamanho nunca acontece, no preambulo sempre */
static int repetiu(const radio_t *radio)
{
    if (radio->simbolos_lidos < 2) return 0;
    int ultimo = radio->quadro[radio->simbolos_lidos - 1], penultimo = radio->quadro[radio->simbolos_lidos - 2];
    return ((ultimo - penultimo + 1) & (NPOS - 1)) <= 2; /* diferenca de -1, 0 ou +1 posicao */
}

/* le um simbolo do quadro; devolve 1 se ele completou um pacote com CRC certo */
static int le_dados(radio_t *radio, uint32_t inicio_janela, pacote_t *pacote)
{
    /* o que sobra do arredondamento do tempo e corrigido na frequencia */
    int32_t correcao_q16 = radio->correcao_q16 + passos_para_amostras_q16(janela_adiante_q8(radio, inicio_janela));
    pico_t pico = mede_chirp(radio, inicio_janela, 1, correcao_q16, NPOS);

    /* forca muito diferente da do preambulo, ou pico que mal sai do ruido: um ou outro passa,
     * porque a correcao conserta; varios seguidos sao alarme falso ou sinal que sumiu */
    int forca_certa = energia_parecida(pico.energia, radio->energia_preambulo);
    int simbolo_bom = forca_certa && pico.destaque >= DESTAQUE_MIN_DADOS;
    radio->fracos_seguidos = simbolo_bom ? 0 : (uint8_t)(radio->fracos_seguidos + 1);
    if ((radio->simbolos_lidos == 0 && !forca_certa) || radio->fracos_seguidos > MAX_FRACOS) {
        desiste(radio);
        return 0;
    }

    radio->correcao_q16 += fracao_do_pico_q16(radio, pico.posicao) / 4;  /* rastreio: 1/4 do erro por simbolo */
    radio->soma_energia += (int64_t)(pico.energia >> (2 * SF));          /* divide por NPOS*NPOS */
    if (pico.destaque < radio->pior_destaque) radio->pior_destaque = pico.destaque;
    adia_proximo_chirp(radio, radio->duracao_chirp_q8);
    radio->quadro[radio->simbolos_lidos++] = (uint8_t)pico.posicao;      /* a posicao e o simbolo */

    if (radio->simbolos_lidos <= N_TAMANHO && repetiu(radio)) {          /* alarme falso, e um pacote comecando */
        desiste(radio);
        return 0;
    }
    if (radio->simbolos_lidos == N_TAMANHO) {            /* ja da para saber o tamanho */
        int n_dados = pacote_tamanho(radio->quadro);
        if (n_dados < 0) {                               /* os 3 diferentes: alarme falso */
            desiste(radio);
            return 0;
        }
        radio->simbolos_no_quadro = (uint16_t)pacote_quadro(n_dados);
    }
    if (radio->simbolos_lidos < radio->simbolos_no_quadro) return 0;

    /* quadro completo */
    volta_a_buscar(radio, (uint32_t)(radio->proximo_chirp_q8 >> 8));
    int n_dados = pacote_tamanho(radio->quadro), consertados = pacote_confere(radio->quadro, n_dados);
    if (consertados < 0) {
        radio->cont_crc_errado++;
        return 0;
    }
    entrega(radio, inicio_janela, n_dados, consertados, pacote);
    radio->cont_certos++;
    radio->cont_consertados += (uint32_t)consertados;
    return 1;
}

/* ---------- o que o programa chama ---------- */

void radio_inicia(radio_t *radio)
{
    uint8_t *bytes = (uint8_t *)radio;
    for (unsigned i = 0; i < sizeof *radio; i++) bytes[i] = 0;
    radio->proxima_janela = MEIO_FIR;                    /* o FIR le 22 passos antes da janela */
}

void radio_recomeca(radio_t *radio) { volta_a_buscar(radio, radio->passos_gravados + 80 + MEIO_FIR); }

int radio_ocupado(const radio_t *radio) { return radio->estado != BUSCA; }

radio_resposta_t radio_processa(radio_t *radio, pacote_t *pacote)
{
    /* procurando: a janela seguinte. Depois de achar: o comeco do proximo chirp, arredondado */
    uint32_t inicio_janela = radio->estado == BUSCA ? radio->proxima_janela
                                                    : (uint32_t)((radio->proximo_chirp_q8 + 128) >> 8);

    /* ficou para tras: o comeco da janela ja foi ou esta para ser sobrescrito */
    if ((int32_t)(radio->passos_gravados - (inicio_janela - MEIO_FIR)) > PASSOS_NO_ANEL - 16) {
        if (radio->estado != BUSCA) radio->cont_atrasos++;
        volta_a_buscar(radio, passo_mais_antigo(radio));
        inicio_janela = radio->proxima_janela;
    }
    /* a janela inteira ainda nao chegou */
    uint32_t fim_janela = inicio_janela + PASSOS_POR_CHIRP + MEIO_FIR;
    if ((int32_t)(radio->passos_gravados - fim_janela) < 0) return RADIO_FALTA_SINAL;

    switch (radio->estado) {
    case BUSCA:    busca(radio, inicio_janela);    return RADIO_EXAMINOU_JANELA;
    case CONFIRMA: confirma(radio, inicio_janela); return RADIO_EXAMINOU_JANELA;
    default:       return le_dados(radio, inicio_janela, pacote) ? RADIO_TEM_PACOTE : RADIO_EXAMINOU_JANELA;
    }
}
