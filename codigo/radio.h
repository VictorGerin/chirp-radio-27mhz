/* Receptor do radio de 27 MHz com chirp (SF7 ou SF8, escolhido em pacote.h).
 * C99 puro: so inteiros, sem malloc, sem biblioteca. O mesmo arquivo roda no PC e no STM32.
 *
 *   ADC        9 MHz / 14 = 642.857 leituras/s, 12 bits
 *   FI         ADC / 8    =  80.357 Hz  (seno e cosseno viram so 0, 1 e 0,7071)
 *   canal      ADC / 40   =  16.071 amostras complexas/s = largura do chirp
 *   chirp      SF8: 256 amostras complexas = 10240 leituras do ADC = 15,93 ms = 8 bits
 *              SF7: 128 amostras complexas =  5120 leituras do ADC =  7,96 ms = 7 bits
 *
 * Palavras usadas no codigo:
 *   leitura    um valor do ADC
 *   passo      8 leituras = 1 par I/Q = 12,4 us. E a unidade de tempo do receptor: o passo 0
 *              e quando ele comecou a ouvir, e o passo 1000 vem 12,4 ms depois
 *   amostra    sai do filtro a cada 5 passos
 *   janela     o trecho do sinal examinado de uma vez; dura o mesmo que um chirp
 *   posicao    onde o chirp comeca na faixa, de 0 a NPOS-1: e o valor que ele transmite.
 *              Um erro de 1 amostra no tempo tambem muda a posicao medida em 1
 *   simbolo    o valor levado por um chirp
 *   energia    amplitude ao quadrado
 *   destaque   energia da maior barra da FFT / media das outras: quanto ela sai do ruido
 *
 * O fim do nome diz quantas casas decimais (binarias) estao guardadas no inteiro:
 *   _q8 = valor x 256      _q14 = valor x 16384      _q15 = valor x 32768      _q16 = valor x 65536
 */
#ifndef RADIO_H
#define RADIO_H
#include <stdint.h>
#include "pacote.h"

#define LEITURAS_POR_PASSO 8       /* etapa 1: 8 leituras do ADC viram 1 par I/Q      */
#define PASSOS_POR_AMOSTRA 5       /* etapa 2: o filtro entrega 1 amostra a cada 5    */
#define PASSOS_POR_CHIRP   (NPOS * PASSOS_POR_AMOSTRA)   /* 1280 no SF8, 640 no SF7   */
#define PASSOS_NO_ANEL     2048    /* memoria circular: 1,6 chirp no SF8              */
#define PONTOS_DO_FIR      45

/* um pacote recebido */
typedef struct {
    uint8_t  n_dados;              /* quantos simbolos de dados                       */
    uint8_t  dados[MAX_DADOS];     /* SF bits cada                                    */
    int32_t  desvio_cristais_q16;  /* diferenca entre os cristais, em posicoes        */
    int32_t  sinal_volts_q16;      /* tensao de pico do sinal no PA0                  */
    int32_t  pior_destaque;        /* o menor destaque entre os chirps do pacote      */
    uint32_t inicio_ultimo_chirp;  /* em passos                                       */
    uint8_t  consertados;          /* simbolos que chegaram errados                   */
} pacote_t;

/* tudo o que o receptor lembra entre uma chamada e outra */
typedef struct {
    /* ---- o sinal guardado: memoria circular ---- */
    /* o fim repete o comeco para o FIR ler sem dar a volta */
    int16_t  anel_i[PASSOS_NO_ANEL + PONTOS_DO_FIR];
    int16_t  anel_q[PASSOS_NO_ANEL + PONTOS_DO_FIR];
    volatile uint32_t passos_gravados;   /* desde o comeco: e o "agora" do receptor   */

    /* ---- onde olhar, em passos ---- */
    uint32_t proxima_janela;       /* em BUSCA: onde comeca a proxima janela          */
    uint32_t volta_se_falso;       /* de onde recomecar se o chirp achado for falso   */
    uint64_t proximo_chirp_q8;     /* em CONFIRMA e DADOS: onde comeca o proximo chirp.
                                    * Em Q8 passa de 32 bits em 3,5 min, por isso 64  */
    int32_t  duracao_chirp_q8;     /* de um chirp do outro modulo, pelo nosso cristal */
    int32_t  correcao_q16;         /* diferenca entre os cristais, em posicoes        */

    /* ---- o pacote em andamento ---- */
    uint8_t  estado;               /* BUSCA, CONFIRMA ou DADOS                        */
    uint8_t  esperas;              /* em CONFIRMA: janelas seguidas sem chirp claro   */
    uint8_t  fracos_seguidos;      /* em DADOS: simbolos seguidos sem sinal de verdade */
    uint16_t simbolos_lidos;
    uint16_t simbolos_no_quadro;   /* quantos ler; comeca em 3, ate saber o tamanho   */
    uint8_t  quadro[MAX_QUADRO];   /* os simbolos lidos, na ordem de pacote.h         */
    int32_t  pior_destaque;        /* o menor ate agora                               */
    int64_t  soma_energia;         /* para a tensao media do sinal, no fim            */
    uint64_t energia_preambulo;    /* a que se espera tambem nos dados                */

    /* ---- contadores, so para mostrar ---- */
    uint32_t cont_alarmes;         /* vezes em que a busca achou um chirp             */
    uint32_t cont_crc_errado;
    uint32_t cont_certos;
    uint32_t cont_atrasos;         /* pacotes largados por falta de processador       */
    uint32_t cont_consertados;     /* simbolos                                        */

    /* ---- rascunho da janela em exame ---- */
    /* antes da FFT, as amostras, em volts Q16; depois dela, as NPOS barras */
    int32_t  janela_i[NPOS], janela_q[NPOS];
} radio_t;

/* o que radio_processa fez nesta chamada */
typedef enum {
    RADIO_FALTA_SINAL,             /* nada: a proxima janela ainda nao chegou         */
    RADIO_EXAMINOU_JANELA,         /* examinou uma; pode haver outra pronta           */
    RADIO_TEM_PACOTE               /* idem, e *pacote foi preenchido, com CRC certo   */
} radio_resposta_t;

void radio_inicia(radio_t *radio);
/* guarda o sinal; chamada pela interrupcao do DMA; n_leituras multiplo de 8 */
void radio_adc(radio_t *radio, const volatile uint16_t *leituras, int n_leituras);
/* procura pacotes no sinal guardado; chamada no laco principal; no maximo uma janela por vez */
radio_resposta_t radio_processa(radio_t *radio, pacote_t *pacote);
/* depois de falar: esquece o que ouviu de si mesmo e volta a procurar dali a 1 ms */
void radio_recomeca(radio_t *radio);
/* 1 = ha um pacote chegando, nao e hora de falar */
int  radio_ocupado(const radio_t *radio);

/* pecas soltas, para teste */
void radio_janela(radio_t *radio, uint32_t inicio_janela, int sobe, int32_t correcao_q16);
void radio_fft(int32_t *re, int32_t *im);
#endif
