/* A Blue Pill (STM32F103C8): relogio, pinos, LED e contadores de tempo.
 * As outras pecas do STM32: fala.h (PA6), escuta.h (PA0) e serial.h (PA9 e PA10). */
#ifndef PLACA_H
#define PLACA_H
#include <stdint.h>
#include "stm32f1xx.h"

extern volatile uint32_t agora_ms; /* milissegundos desde que ligou                */

int      placa_inicia(void);       /* liga tudo; 0 = o cristal de 8 MHz nao funcionou */
void     led(int aceso);
uint32_t placa_serie(void);        /* numero de serie do STM32 embaralhado         */

/* esse instante (em ms) ja chegou? */
static inline int passou(uint32_t instante) { return (int32_t)(agora_ms - instante) >= 0; }

/* cronometro em ciclos de 72 MHz: guarda em *maior a maior duracao vista */
static inline uint32_t ciclos(void) { return DWT->CYCCNT; }
static inline void cronometra(volatile uint32_t *maior, uint32_t inicio)
{
    uint32_t duracao = ciclos() - inicio;
    if (duracao > *maior) *maior = duracao;
}
#endif
