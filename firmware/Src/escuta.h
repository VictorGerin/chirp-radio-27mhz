/* PA0: o ADC le sem parar e entrega ao receptor (codigo/radio.h). */
#ifndef ESCUTA_H
#define ESCUTA_H
#include <stdint.h>
#include "radio.h"

#define ADC_N 1280                 /* 2 metades de 640 amostras, cerca de 1 ms cada */

extern radio_t radio;
extern volatile uint16_t adc_mem[ADC_N];
extern volatile uint32_t escuta_ciclos;   /* maior duracao da interrupcao            */

void escuta_inicia(void);
#endif
