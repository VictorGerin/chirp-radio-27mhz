#include "serial.h"
#include "placa.h"

#define FILA_N 512                 /* potencia de 2 */

static char fila[FILA_N];
static volatile uint32_t posto, tirado;                  /* contam sem parar */

void serial_inicia(void)
{
    USART1->BRR = 625;                                   /* 72 MHz / 115200 */
    USART1->CR1 = USART_CR1_UE | USART_CR1_TE | USART_CR1_RE;
    NVIC_SetPriority(USART1_IRQn, 3);
    NVIC_EnableIRQ(USART1_IRQn);
}

void USART1_IRQHandler(void)
{
    if (tirado != posto) {
        USART1->DR = (uint8_t)fila[tirado % FILA_N];
        tirado++;
    }
    if (tirado == posto) USART1->CR1 &= ~USART_CR1_TXEIE;
}

void serial_txt(const char *s)
{
    for (; *s && posto - tirado < FILA_N; s++) {
        fila[posto % FILA_N] = *s;
        posto++;
    }
    __disable_irq();
    if (tirado != posto) USART1->CR1 |= USART_CR1_TXEIE;
    __enable_irq();
}

void serial_num(int32_t v, int casas)
{
    char b[14];
    int i = sizeof b;
    uint32_t u = v < 0 ? 0u - (uint32_t)v : (uint32_t)v;
    b[--i] = 0;
    for (int k = 0; u || k <= casas; k++) {              /* do ultimo algarismo para o primeiro */
        if (k == casas && casas) b[--i] = '.';
        b[--i] = (char)('0' + u % 10);
        u /= 10;
    }
    if (v < 0) b[--i] = '-';
    serial_txt(b + i);
}

void serial_item(const char *rotulo, int32_t v, int casas)
{
    serial_txt(rotulo);
    serial_num(v, casas);
}

int serial_le(void)
{
    if (!(USART1->SR & (USART_SR_RXNE | USART_SR_ORE))) return -1;
    return (int)(USART1->DR & 0xFF);
}
