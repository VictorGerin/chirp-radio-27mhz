/* Transmissao: transforma os chirps de pacote_monta() em intervalos entre trocas de fase.
 * C99 puro, so inteiros. O mesmo arquivo roda no PC e no STM32.
 *
 *   O PA6 sai do TIM3: ciclos de 8 tiques de 72 MHz = 9 MHz. A 3a harmonica e a portadora.
 *   Reiniciar o TIM3 depois de so 5 tiques adianta a fase em 45 graus na 3a harmonica.
 *   Por isso todo intervalo entre reinicios vale 8*N + 5 tiques. Um intervalo multiplo de 8
 *   nao muda nada: e o repouso, com os 9 MHz parados (o oscilador do receptor).
 *
 *   frequencia acima de 27 MHz = 72 MHz / intervalo / 8. No centro do canal, 112 tiques.
 */
#ifndef TX_H
#define TX_H
#include <stdint.h>

#define TX_REPOUSO 112             /* tiques; multiplo de 8                        */
#define TX_MENOR   101             /* intervalos de fala: 101, 109, 117, 125, 133  */
#define TX_MAIOR   133
#define TX_CICLO   8               /* de um para o seguinte: um ciclo do TIM3      */
#define TX_AMOSTRA 4480            /* tiques por amostra do chirp, que tem NPOS     */

typedef struct {
    const uint8_t *simb;           /* de pacote_monta; precisam existir ate o fim  */
    const int8_t  *tipo;
    int32_t passo;                 /* avanco de fase por tique                     */
    int32_t resta;                 /* fase que falta para a proxima troca          */
    int32_t tiques;                /* tiques que faltam nesta amostra do chirp     */
    uint16_t n;                    /* quantos chirps                               */
    uint16_t chirp, amostra;       /* onde esta                                    */
} tx_t;

void tx_inicia(tx_t *t, const uint8_t *simb, const int8_t *tipo, int n);
/* escreve k valores de recarga do TIM2 (intervalo - 1); devolve quantos sao de fala.
 * Depois do fim completa com o repouso. */
int  tx_gera(tx_t *t, uint16_t *recarga, int k);
#endif
