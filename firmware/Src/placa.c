/* Pinos: PA0 entrada do ADC | PA6 saida de 9 MHz | PA9 serial TX | PA10 serial RX | PC13 LED */
#include "placa.h"
#include "escuta.h"
#include "fala.h"
#include "serial.h"

volatile uint32_t agora_ms;

/* chamada pelo codigo de partida, antes de main */
void SystemInit(void) { SCB->VTOR = FLASH_BASE; }

void SysTick_Handler(void) { agora_ms++; }

/* cristal de 8 MHz x 9 = 72 MHz */
static int relogio(void)
{
    uint32_t espera = 0;
    RCC->CR |= RCC_CR_HSEON;
    while (!(RCC->CR & RCC_CR_HSERDY))
        if (++espera > 500000) return 0;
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
    (void)RCC->AHBENR;                                   /* da tempo de o relogio chegar */
    /* PA0 analogico (0), PA6 saida do timer a 50 MHz (B) */
    GPIOA->CRL = (GPIOA->CRL & ~0x0F00000Fu) | 0x0B000000u;
    /* PA9 saida da serial (B), PA10 entrada com resistor para cima (8) */
    GPIOA->BSRR = 1u << 10;
    GPIOA->CRH = (GPIOA->CRH & ~0x00000FF0u) | 0x000008B0u;
    /* PC13 saida lenta (2); o LED da Blue Pill acende em nivel baixo */
    GPIOC->BSRR = 1u << 13;
    GPIOC->CRH = (GPIOC->CRH & ~0x00F00000u) | 0x00200000u;
}

static void contador_de_ciclos(void)
{
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CYCCNT = 0;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
}

void led(int aceso) { GPIOC->BSRR = aceso ? 1u << (13 + 16) : 1u << 13; }

uint32_t placa_serie(void)
{
    const uint32_t *numero = (const uint32_t *)UID_BASE;
    uint32_t mistura = 2166136261u;                      /* FNV-1a, byte a byte */
    for (int i = 0; i < 3; i++)
        for (int bit = 0; bit < 32; bit += 8) mistura = (mistura ^ ((numero[i] >> bit) & 255)) * 16777619u;
    return mistura ^ (mistura >> 15);
}

int placa_inicia(void)
{
    int cristal = relogio();
    pinos();
    SysTick_Config(cristal ? 72000 : 8000);              /* 1 ms */
    if (!cristal) return 0;
    contador_de_ciclos();
    serial_inicia();
    fala_inicia();
    escuta_inicia();
    return 1;
}
