/* Pinos: PA0 entrada do ADC | PA6 saida de 9 MHz | PA9 serial TX | PA10 serial RX | PC13 LED
 *
 * Fala, toda por hardware depois de preenchida a memoria:
 *   memoria -> DMA1 canal 2 -> recarga do TIM2 -> cada estouro do TIM2 zera o TIM3 -> PA6
 *   Zerar o TIM3 fora do multiplo de 8 tiques e o que adianta a fase (veja codigo/tx.h).
 * Escuta: PA0 -> ADC1 -> DMA1 canal 1 -> radio_adc() a cada 640 amostras. */
#include "placa.h"
#include "tx.h"

radio_t radio;
volatile uint16_t adc_mem[ADC_N];
volatile uint32_t ms, cic_adc, cic_tx, tx_atrasos;

static uint16_t tx_mem[TX_N];
static int      tx_cheio[2];       /* quantos intervalos de fala ha em cada metade */
static tx_t     tx;
static uint8_t  tx_simb[MAX_DADOS + EXTRA];
static int8_t   tx_tipo[MAX_DADOS + EXTRA];
static volatile int tx_ligado;

#define SER_N 512
static char ser[SER_N];
static volatile uint32_t ser_e, ser_l;

/* chamada pelo codigo de partida, antes de main */
void SystemInit(void) { SCB->VTOR = FLASH_BASE; }

/* ---------- relogio: cristal de 8 MHz x 9 = 72 MHz ---------- */
static int relogio(void)
{
    uint32_t t = 0;
    RCC->CR |= RCC_CR_HSEON;
    while (!(RCC->CR & RCC_CR_HSERDY)) if (++t > 500000) return 0;
    FLASH->ACR = FLASH_ACR_PRFTBE | FLASH_ACR_LATENCY_1;                 /* 2 esperas */
    RCC->CFGR = RCC_CFGR_PLLSRC | RCC_CFGR_PLLMULL9 | RCC_CFGR_PPRE1_DIV2 | RCC_CFGR_ADCPRE_DIV8;
    RCC->CR |= RCC_CR_PLLON;
    while (!(RCC->CR & RCC_CR_PLLRDY)) ;
    RCC->CFGR |= RCC_CFGR_SW_PLL;
    while ((RCC->CFGR & RCC_CFGR_SWS) != RCC_CFGR_SWS_PLL) ;
    return 1;
}

static void pinos(void)
{
    RCC->APB2ENR |= RCC_APB2ENR_IOPAEN | RCC_APB2ENR_IOPCEN | RCC_APB2ENR_ADC1EN | RCC_APB2ENR_USART1EN;
    RCC->APB1ENR |= RCC_APB1ENR_TIM2EN | RCC_APB1ENR_TIM3EN;
    RCC->AHBENR  |= RCC_AHBENR_DMA1EN;
    (void)RCC->AHBENR;
    /* PA0 analogico (0), PA6 saida do timer a 50 MHz (B) */
    GPIOA->CRL = (GPIOA->CRL & ~0x0F00000Fu) | 0x0B000000u;
    /* PA9 saida da serial (B), PA10 entrada com resistor para cima (8) */
    GPIOA->BSRR = 1u << 10;
    GPIOA->CRH = (GPIOA->CRH & ~0x00000FF0u) | 0x000008B0u;
    /* PC13 saida lenta (2); o LED da Blue Pill acende em nivel baixo */
    GPIOC->BSRR = 1u << 13;
    GPIOC->CRH = (GPIOC->CRH & ~0x00F00000u) | 0x00200000u;
}

/* ---------- PA6: 9 MHz sempre ligados ---------- */
static void onda(void)
{
    TIM3->PSC = 0; TIM3->ARR = 7; TIM3->CCR1 = 4;        /* 4 tiques alto, 4 baixo */
    TIM3->CCMR1 = TIM_CCMR1_OC1M_2 | TIM_CCMR1_OC1M_1;   /* PWM 1 */
    TIM3->CCER = TIM_CCER_CC1E;
    TIM3->SMCR = TIM_SMCR_TS_0;                          /* gatilho: TIM2 */
    TIM3->SMCR = TIM_SMCR_TS_0 | TIM_SMCR_SMS_2;         /* gatilho zera a contagem */
    TIM3->CR1 = TIM_CR1_CEN;

    TIM2->PSC = 0; TIM2->ARR = TX_REPOUSO - 1;
    TIM2->CR2 = TIM_CR2_MMS_1;                           /* avisa o TIM3 a cada estouro */
    TIM2->CR1 = TIM_CR1_ARPE | TIM_CR1_URS;
    TIM2->EGR = TIM_EGR_UG;                              /* carrega a recarga */
    TIM2->CR1 |= TIM_CR1_CEN;

    DMA1_Channel2->CPAR = (uint32_t)&TIM2->ARR;
    DMA1_Channel2->CMAR = (uint32_t)tx_mem;
    NVIC_SetPriority(DMA1_Channel2_IRQn, 0);             /* a mais urgente: 0,2 ms de folga */
    NVIC_EnableIRQ(DMA1_Channel2_IRQn);
}

void fala(const uint8_t *dados, int n)
{
    if (tx_ligado || n > MAX_DADOS) return;
    n = pacote_monta(dados, n, tx_simb, tx_tipo);
    tx_inicia(&tx, tx_simb, tx_tipo, n);
    for (int m = 0; m < 2; m++) tx_cheio[m] = tx_gera(&tx, tx_mem + m * TX_N / 2, TX_N / 2);
    tx_ligado = 1;
    DMA1->IFCR = DMA_IFCR_CGIF2;
    DMA1_Channel2->CNDTR = TX_N;
    DMA1_Channel2->CCR = DMA_CCR_PL | DMA_CCR_MSIZE_0 | DMA_CCR_PSIZE_0 | DMA_CCR_MINC | DMA_CCR_CIRC
                       | DMA_CCR_DIR | DMA_CCR_HTIE | DMA_CCR_TCIE | DMA_CCR_EN;
    TIM2->DIER = TIM_DIER_UDE;
}

int falando(void) { return tx_ligado; }

void DMA1_Channel2_IRQHandler(void)
{
    uint32_t c = DWT->CYCCNT, f = DMA1->ISR & (DMA_ISR_HTIF2 | DMA_ISR_TCIF2);
    int m = f == DMA_ISR_TCIF2;                          /* metade que acabou de sair */
    DMA1->IFCR = f;
    if (f == (DMA_ISR_HTIF2 | DMA_ISR_TCIF2)) tx_atrasos++;
    if (!tx_ligado) return;
    if (tx_cheio[!m] == 0) {                             /* a outra metade ja e so repouso */
        TIM2->DIER = 0;
        DMA1_Channel2->CCR = 0;
        TIM2->ARR = TX_REPOUSO - 1;
        tx_ligado = 0;
        return;
    }
    tx_cheio[m] = tx_gera(&tx, tx_mem + m * TX_N / 2, TX_N / 2);
    c = DWT->CYCCNT - c;
    if (c > cic_tx) cic_tx = c;
}

/* ---------- PA0: 642.857 amostras por segundo, sem parar ---------- */
static void adc(void)
{
    ADC1->SMPR2 = 0;                                     /* 1,5 + 12,5 = 14 ciclos de 9 MHz */
    ADC1->SQR1 = 0; ADC1->SQR3 = 0;                      /* so o canal 0 */
    ADC1->CR2 = ADC_CR2_ADON;
    for (uint32_t t = ms; ms - t < 2; ) ;
    ADC1->CR2 |= ADC_CR2_RSTCAL; while (ADC1->CR2 & ADC_CR2_RSTCAL) ;
    ADC1->CR2 |= ADC_CR2_CAL;    while (ADC1->CR2 & ADC_CR2_CAL) ;

    DMA1_Channel1->CPAR = (uint32_t)&ADC1->DR;
    DMA1_Channel1->CMAR = (uint32_t)adc_mem;
    DMA1_Channel1->CNDTR = ADC_N;
    DMA1_Channel1->CCR = DMA_CCR_PL_1 | DMA_CCR_MSIZE_0 | DMA_CCR_PSIZE_0 | DMA_CCR_MINC | DMA_CCR_CIRC
                       | DMA_CCR_HTIE | DMA_CCR_TCIE | DMA_CCR_EN;
    NVIC_SetPriority(DMA1_Channel1_IRQn, 1);
    NVIC_EnableIRQ(DMA1_Channel1_IRQn);
    ADC1->CR2 = ADC_CR2_ADON | ADC_CR2_CONT | ADC_CR2_DMA;
    ADC1->CR2 = ADC_CR2_ADON | ADC_CR2_CONT | ADC_CR2_DMA;   /* a segunda escrita e que dispara */
}

void DMA1_Channel1_IRQHandler(void)
{
    uint32_t c = DWT->CYCCNT, f = DMA1->ISR & (DMA_ISR_HTIF1 | DMA_ISR_TCIF1);
    DMA1->IFCR = f;
    if (f & DMA_ISR_HTIF1) radio_adc(&radio, adc_mem, ADC_N / 2);
    if (f & DMA_ISR_TCIF1) radio_adc(&radio, adc_mem + ADC_N / 2, ADC_N / 2);
    c = DWT->CYCCNT - c;
    if (c > cic_adc) cic_adc = c;
}

/* ---------- serial: 115200, 8 bits, sem paridade ---------- */
void USART1_IRQHandler(void)
{
    if (ser_l != ser_e) { USART1->DR = (uint8_t)ser[ser_l % SER_N]; ser_l++; }
    if (ser_l == ser_e) USART1->CR1 &= ~USART_CR1_TXEIE;
}

void serial_txt(const char *s)
{
    for (; *s && ser_e - ser_l < SER_N; s++) { ser[ser_e % SER_N] = *s; ser_e++; }   /* cheia: descarta */
    __disable_irq();
    if (ser_l != ser_e) USART1->CR1 |= USART_CR1_TXEIE;
    __enable_irq();
}

void serial_num(int32_t v, int casas)
{
    char b[14]; int i = sizeof b; uint32_t u = v < 0 ? 0u - (uint32_t)v : (uint32_t)v;
    b[--i] = 0;
    for (int k = 0; u || k <= casas; k++) {
        if (k == casas && casas) b[--i] = '.';
        b[--i] = (char)('0' + u % 10); u /= 10;
    }
    if (v < 0) b[--i] = '-';
    serial_txt(b + i);
}

int serial_le(void) { return USART1->SR & (USART_SR_RXNE | USART_SR_ORE) ? (int)(USART1->DR & 0xFF) : -1; }

/* ---------- resto ---------- */
void SysTick_Handler(void) { ms++; }
void led(int aceso) { GPIOC->BSRR = aceso ? 1u << 29 : 1u << 13; }

uint32_t placa_serie(void)
{
    const uint32_t *u = (const uint32_t *)UID_BASE;
    uint32_t h = 2166136261u;
    for (int i = 0; i < 3; i++) for (int b = 0; b < 32; b += 8) h = (h ^ ((u[i] >> b) & 255)) * 16777619u;
    return h ^ (h >> 15);
}

int placa_inicia(void)
{
    int ok = relogio();
    pinos();
    SysTick_Config(ok ? 72000 : 8000);
    if (!ok) return 0;
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;      /* contador de ciclos */
    DWT->CYCCNT = 0; DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
    USART1->BRR = 625;                                   /* 72 MHz / 115200 */
    USART1->CR1 = USART_CR1_UE | USART_CR1_TE | USART_CR1_RE;
    NVIC_SetPriority(USART1_IRQn, 3);
    NVIC_EnableIRQ(USART1_IRQn);
    radio_inicia(&radio);
    onda();
    adc();
    return 1;
}
