/* Escuta: PA0 -> ADC1 -> DMA1 canal 1 -> radio_adc() a cada 640 amostras.
 * 9 MHz / 14 ciclos = 642.857 amostras por segundo, sem parar. */
#include "escuta.h"
#include "placa.h"

radio_t radio;
volatile uint16_t adc_mem[ADC_LEITURAS];
volatile uint32_t escuta_max_ciclos;

static void calibra(void)
{
    ADC1->CR2 = ADC_CR2_ADON;
    for (uint32_t comeco = agora_ms; agora_ms - comeco < 2; ) ; /* o ADC acorda */
    ADC1->CR2 |= ADC_CR2_RSTCAL;
    while (ADC1->CR2 & ADC_CR2_RSTCAL) ;
    ADC1->CR2 |= ADC_CR2_CAL;
    while (ADC1->CR2 & ADC_CR2_CAL) ;
}

void escuta_inicia(void)
{
    radio_inicia(&radio);

    ADC1->SMPR2 = 0;                                     /* 1,5 + 12,5 = 14 ciclos de 9 MHz */
    ADC1->SQR1 = 0;                                      /* um canal so: */
    ADC1->SQR3 = 0;                                      /* o 0 */
    calibra();

    DMA1_Channel1->CPAR = (uint32_t)&ADC1->DR;
    DMA1_Channel1->CMAR = (uint32_t)adc_mem;
    DMA1_Channel1->CNDTR = ADC_LEITURAS;
    DMA1_Channel1->CCR = DMA_CCR_PL_1 | DMA_CCR_MSIZE_0 | DMA_CCR_PSIZE_0 | DMA_CCR_MINC | DMA_CCR_CIRC
                       | DMA_CCR_HTIE | DMA_CCR_TCIE | DMA_CCR_EN;
    NVIC_SetPriority(DMA1_Channel1_IRQn, 1);
    NVIC_EnableIRQ(DMA1_Channel1_IRQn);

    ADC1->CR2 = ADC_CR2_ADON | ADC_CR2_CONT | ADC_CR2_DMA;
    ADC1->CR2 = ADC_CR2_ADON | ADC_CR2_CONT | ADC_CR2_DMA;   /* a segunda escrita e que dispara */
}

void DMA1_Channel1_IRQHandler(void)
{
    uint32_t inicio = ciclos(), aviso = DMA1->ISR & (DMA_ISR_HTIF1 | DMA_ISR_TCIF1);
    DMA1->IFCR = aviso;
    if (aviso & DMA_ISR_HTIF1) radio_adc(&radio, adc_mem, ADC_LEITURAS / 2);
    if (aviso & DMA_ISR_TCIF1) radio_adc(&radio, adc_mem + ADC_LEITURAS / 2, ADC_LEITURAS / 2);
    cronometra(&escuta_max_ciclos, inicio);
}
