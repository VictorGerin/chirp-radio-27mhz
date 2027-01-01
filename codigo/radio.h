/* Receptor do radio de 27 MHz com chirp (SF7 ou SF8, escolhido em pacote.h).
 * C99 puro: so inteiros, sem malloc, sem biblioteca. O mesmo arquivo roda no PC e no STM32.
 *
 *   ADC        9 MHz / 14 = 642.857 amostras/s, 12 bits
 *   FI         ADC / 8    =  80.357 Hz  (seno e cosseno viram so 0, 1 e 0,7071)
 *   canal      ADC / 40   =  16.071 amostras complexas/s = largura do chirp
 *   simbolo    SF8: 256 amostras complexas = 10240 do ADC = 15,93 ms = 8 bits
 *              SF7: 128 amostras complexas =  5120 do ADC =  7,96 ms = 7 bits
 *
 * Unidade de tempo do receptor: o "passo" = 8 amostras do ADC. 5 passos = 1 amostra do canal.
 */
#ifndef RADIO_H
#define RADIO_H
#include <stdint.h>
#include "pacote.h"

#define ADC_BLOCO   8              /* etapa 1: 8 amostras do ADC viram 1 complexa */
#define DECIM2      5              /* etapa 2: 5 viram 1                          */
#define PASSOS_SIMB (NPOS * DECIM2)/* 1280 passos por simbolo no SF8, 640 no SF7  */
#define ANEL        2048           /* memoria da etapa 1: 1,6 simbolo no SF8      */
#define FIR_N       45

typedef struct {
    uint8_t  n;                    /* quantos simbolos de dados                   */
    uint8_t  dados[MAX_DADOS];     /* SF bits cada                                */
    int32_t  desvio_q16;           /* diferenca dos cristais, em posicoes (Q16)   */
    int32_t  sinal_q16;            /* tensao de pico do sinal no PA0: volts em Q16*/
    int32_t  relacao;              /* energia do pico / media das outras barras   */
    uint32_t inicio;               /* passo em que comeca o ultimo simbolo        */
    uint8_t  consertados;          /* simbolos que chegaram errados               */
} pacote_t;

typedef struct {
    /* memoria circular da etapa 1; o fim repete o comeco para o FIR ler sem dar a volta */
    int16_t  re[ANEL + FIR_N], im[ANEL + FIR_N];
    volatile uint32_t escrito;     /* passos ja gravados pela interrupcao         */

    /* onde procurar */
    uint32_t t;                    /* proximo instante a examinar                 */
    uint32_t t_volta;              /* de onde recomecar se o alarme for falso     */
    uint64_t inicio_q8;            /* inicio do proximo simbolo, Q8: passa de 32 bits em 3,5 min */
    int32_t  passo_q8;             /* duracao do simbolo ja corrigida, Q8         */
    int32_t  desvio_q16, corr_q16; /* diferenca dos cristais: medida e rastreada  */

    /* pacote em andamento */
    uint8_t  estado;
    uint8_t  fracos;               /* simbolos seguidos sem sinal de verdade      */
    uint16_t conta, total;         /* simbolos ja lidos e quantos sao             */
    uint8_t  quadro[MAX_QUADRO];   /* os simbolos lidos, na ordem de pacote.h     */
    int32_t  relacao;              /* a pior ate agora                            */
    int64_t  soma_pico;
    uint64_t e_ref;                /* energia esperada, medida no preambulo       */

    uint32_t cont_alarme, cont_crc_ruim, cont_ok, cont_atraso, cont_consertados;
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
void radio_fft(int32_t *x, int32_t *y);
#endif
