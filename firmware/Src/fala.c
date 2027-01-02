/* Fala, toda por hardware depois de preenchida a memoria:
 *   memoria -> DMA1 canal 2 -> recarga do TIM2 -> cada estouro do TIM2 zera o TIM3 -> PA6
 *   Zerar o TIM3 fora do multiplo de 8 tiques e o que adianta a fase (veja codigo/tx.h). */
#include "fala.h"
#include "placa.h"
#include "pacote.h"
#include "tx.h"

#define METADE 128                 /* intervalos, cerca de 0,2 ms */

volatile uint32_t fala_max_ciclos, fala_atrasos;

static uint16_t tx_mem[2 * METADE];
static int      tx_de_fala[2];     /* quantos intervalos de fala ha em cada metade */
static tx_t     tx;
static uint8_t  tx_posicoes[MAX_CHIRPS];
static int8_t   tx_sentidos[MAX_CHIRPS];
static volatile int tx_ligado;

static void enche(int metade) { tx_de_fala[metade] = tx_gera(&tx, tx_mem + metade * METADE, METADE); }

void fala_inicia(void)
{
    /* TIM3: a onda de 9 MHz */
    TIM3->PSC = 0;
    TIM3->ARR = 7;
    TIM3->CCR1 = 4;                                      /* 4 tiques alto, 4 baixo */
    TIM3->CCMR1 = TIM_CCMR1_OC1M_2 | TIM_CCMR1_OC1M_1;   /* PWM 1 */
    TIM3->CCER = TIM_CCER_CC1E;
    TIM3->SMCR = TIM_SMCR_TS_0;                          /* gatilho: TIM2 */
    TIM3->SMCR = TIM_SMCR_TS_0 | TIM_SMCR_SMS_2;         /* gatilho zera a contagem */
    TIM3->CR1 = TIM_CR1_CEN;

    /* TIM2: os intervalos entre trocas de fase */
    TIM2->PSC = 0;
    TIM2->ARR = TX_REPOUSO - 1;
    TIM2->CR2 = TIM_CR2_MMS_1;                           /* avisa o TIM3 a cada estouro */
    TIM2->CR1 = TIM_CR1_ARPE | TIM_CR1_URS;
    TIM2->EGR = TIM_EGR_UG;                              /* carrega a recarga */
    TIM2->CR1 |= TIM_CR1_CEN;

    DMA1_Channel2->CPAR = (uint32_t)&TIM2->ARR;
    DMA1_Channel2->CMAR = (uint32_t)tx_mem;
    NVIC_SetPriority(DMA1_Channel2_IRQn, 0);             /* a mais urgente: 0,2 ms de folga */
    NVIC_EnableIRQ(DMA1_Channel2_IRQn);
}

void fala(const uint8_t *dados, int n_dados)
{
    if (tx_ligado || n_dados > MAX_DADOS) return;
    tx_inicia(&tx, tx_posicoes, tx_sentidos, pacote_monta(dados, n_dados, tx_posicoes, tx_sentidos));
    enche(0);
    enche(1);
    tx_ligado = 1;
    DMA1->IFCR = DMA_IFCR_CGIF2;
    DMA1_Channel2->CNDTR = 2 * METADE;
    DMA1_Channel2->CCR = DMA_CCR_PL | DMA_CCR_MSIZE_0 | DMA_CCR_PSIZE_0 | DMA_CCR_MINC | DMA_CCR_CIRC
                       | DMA_CCR_DIR | DMA_CCR_HTIE | DMA_CCR_TCIE | DMA_CCR_EN;
    TIM2->DIER = TIM_DIER_UDE;
}

int falando(void) { return tx_ligado; }

static void cala(void)
{
    TIM2->DIER = 0;
    DMA1_Channel2->CCR = 0;
    TIM2->ARR = TX_REPOUSO - 1;
    tx_ligado = 0;
}

void DMA1_Channel2_IRQHandler(void)
{
    const uint32_t as_duas = DMA_ISR_HTIF2 | DMA_ISR_TCIF2;
    uint32_t inicio = ciclos(), aviso = DMA1->ISR & as_duas;
    int que_saiu = aviso == DMA_ISR_TCIF2;               /* metade que acabou de sair */
    DMA1->IFCR = aviso;
    if (aviso == as_duas) fala_atrasos++;
    if (!tx_ligado) return;
    if (tx_de_fala[!que_saiu] == 0) {                    /* a outra metade ja e so repouso */
        cala();
        return;
    }
    enche(que_saiu);
    cronometra(&fala_max_ciclos, inicio);
}
