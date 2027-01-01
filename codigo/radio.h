/* Receptor do radio de 27 MHz com chirp (SF7).
 * C99 puro: so inteiros, sem malloc, sem biblioteca. O mesmo arquivo roda no PC e no STM32.
 *
 *   ADC        9 MHz / 14 = 642.857 amostras/s, 12 bits
 *   FI         ADC / 8    =  80.357 Hz  (seno e cosseno viram so 0, 1 e 0,7071)
 *   canal      ADC / 40   =  16.071 amostras complexas/s = largura do chirp
 *   simbolo    128 amostras complexas = 5120 do ADC = 7,96 ms = 7 bits
 *
 * Unidade de tempo do receptor: o "passo" = 8 amostras do ADC. 5 passos = 1 amostra do canal.
 */
#ifndef RADIO_H
#define RADIO_H
#include <stdint.h>
#include "pacote.h"

#define ADC_BLOCO   8              /* etapa 1: 8 amostras do ADC viram 1 complexa */
#define DECIM2      5              /* etapa 2: 5 viram 1                          */
#define PASSOS_SIMB (NPOS * DECIM2)/* 640 passos por simbolo                      */
#define ANEL        2048           /* memoria da etapa 1 (3,2 simbolos)           */
#define FIR_N       45

typedef struct {
    uint8_t  n;                    /* quantos simbolos de dados                   */
    uint8_t  dados[MAX_DADOS];     /* 7 bits cada                                 */
    int32_t  desvio_q16;           /* diferenca dos cristais, em posicoes (Q16)   */
    int32_t  sinal_q16;            /* tensao de pico do sinal no PA0: volts em Q16*/
    int32_t  relacao;              /* energia do pico / media das outras barras   */
    uint32_t inicio;               /* passo em que comeca o ultimo simbolo        */
} pacote_t;

typedef struct {
    /* memoria circular da etapa 1; o fim repete o comeco para o FIR ler sem dar a volta */
    int16_t  re[ANEL + FIR_N], im[ANEL + FIR_N];
    volatile uint32_t escrito;     /* passos ja gravados pela interrupcao         */

    /* onde procurar */
    uint32_t t;                    /* proximo instante a examinar                 */
    uint32_t t_volta;              /* de onde recomecar se o alarme for falso     */
    uint32_t inicio_q8;            /* inicio do proximo simbolo, Q8               */
    int32_t  passo_q8;             /* duracao do simbolo ja corrigida, Q8         */
    int32_t  desvio_q16, corr_q16; /* diferenca dos cristais: medida e rastreada  */

    /* pacote em andamento */
    uint8_t  estado;
    uint8_t  conta, total;         /* simbolos ja lidos e quantos sao             */
    uint8_t  fracos;               /* simbolos seguidos com forca errada          */
    uint8_t  simb[MAX_QUADRO];
    int32_t  relacao;              /* a pior ate agora                            */
    int64_t  soma_pico;
    uint64_t e_ref;                /* energia esperada, medida no preambulo       */

    uint32_t cont_alarme, cont_crc_ruim, cont_ok, cont_atraso;
    int32_t  x[NPOS], y[NPOS];     /* I e Q da janela, em volts Q16               */
} radio_t;

/* o que radio_processa fez nesta chamada */
typedef enum {
    RADIO_FALTA_SINAL,             /* nada: a proxima janela ainda nao chegou     */
    RADIO_FEZ_PASSO,               /* examinou uma janela; pode haver outra pronta*/
    RADIO_TEM_PACOTE               /* idem, e *p tem um pacote com CRC certo      */
} radio_passo_t;

void radio_inicia(radio_t *r);
/* chamada pela interrupcao do DMA; n multiplo de 8 */
void radio_adc(radio_t *r, const volatile uint16_t *adc, int n);
/* chamada no laco principal; examina no maximo uma janela por vez */
radio_passo_t radio_processa(radio_t *r, pacote_t *p);
/* depois de falar: esquece o que ouviu de si mesmo e volta a procurar dali a 1 ms */
void radio_recomeca(radio_t *r);
/* 1 = ha um pacote chegando, nao e hora de falar */
int  radio_ocupado(const radio_t *r);

/* pecas soltas, para teste */
void radio_janela(radio_t *r, uint32_t t0, int sobe, int32_t corr_q16);
void fft128(int32_t *x, int32_t *y);
#endif
