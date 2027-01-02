#include "serial.h"
#include "placa.h"

#define TAM_FILA 512               /* potencia de 2 */

static char fila[TAM_FILA];
static volatile uint32_t colocadas, retiradas;           /* contam sem parar */

void serial_inicia(void)
{
    USART1->BRR = 625;                                   /* 72 MHz / 115200 */
    USART1->CR1 = USART_CR1_UE | USART_CR1_TE | USART_CR1_RE;
    NVIC_SetPriority(USART1_IRQn, 3);
    NVIC_EnableIRQ(USART1_IRQn);
}

void USART1_IRQHandler(void)
{
    if (retiradas != colocadas) {
        USART1->DR = (uint8_t)fila[retiradas % TAM_FILA];
        retiradas++;
    }
    if (retiradas == colocadas) USART1->CR1 &= ~USART_CR1_TXEIE;
}

void serial_txt(const char *texto)
{
    for (; *texto && colocadas - retiradas < TAM_FILA; texto++) {
        fila[colocadas % TAM_FILA] = *texto;
        colocadas++;
    }
    __disable_irq();
    if (retiradas != colocadas) USART1->CR1 |= USART_CR1_TXEIE;
    __enable_irq();
}

void serial_num(int32_t valor, int casas)
{
    char texto[14];
    int comeco = sizeof texto;
    uint32_t resto = valor < 0 ? 0u - (uint32_t)valor : (uint32_t)valor;
    texto[--comeco] = 0;
    for (int k = 0; resto || k <= casas; k++) {          /* do ultimo algarismo para o primeiro */
        if (k == casas && casas) texto[--comeco] = '.';
        texto[--comeco] = (char)('0' + resto % 10);
        resto /= 10;
    }
    if (valor < 0) texto[--comeco] = '-';
    serial_txt(texto + comeco);
}

void serial_item(const char *rotulo, int32_t valor, int casas)
{
    serial_txt(rotulo);
    serial_num(valor, casas);
}

int serial_le(void)
{
    if (!(USART1->SR & (USART_SR_RXNE | USART_SR_ORE))) return -1;
    return (int)(USART1->DR & 0xFF);
}
