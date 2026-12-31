/* Tudo que toca nos registradores da Blue Pill (STM32F103C8). */
#ifndef PLACA_H
#define PLACA_H
#include <stdint.h>
#include "stm32f1xx.h"
#include "radio.h"

#define ADC_N 1280                 /* 2 metades de 640 amostras, cerca de 1 ms cada */
#define TX_N  256                  /* 2 metades de 128 intervalos, cerca de 0,2 ms  */

extern radio_t radio;
extern volatile uint16_t adc_mem[ADC_N];
extern volatile uint32_t ms;       /* milissegundos desde que ligou                */
extern volatile uint32_t cic_adc, cic_tx;   /* maior duracao das interrupcoes, em ciclos */
extern volatile uint32_t tx_atrasos;        /* vezes em que a fala nao foi preenchida a tempo */

int  placa_inicia(void);           /* 0 = o cristal de 8 MHz nao funcionou         */
void led(int aceso);
uint32_t placa_serie(void);        /* numero de serie do STM32 embaralhado         */

void fala(const uint8_t *dados, int n);     /* n <= MAX_DADOS; volta na hora       */
int  falando(void);

void serial_txt(const char *s);
void serial_num(int32_t v, int casas);      /* 1234 com 2 casas sai 12.34          */
int  serial_le(void);              /* -1 = nada chegou                             */
#endif
