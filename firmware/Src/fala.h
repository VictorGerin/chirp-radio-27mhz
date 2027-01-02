/* PA6: os 9 MHz sempre ligados e, quando fala, a fase mudando no ritmo do chirp. */
#ifndef FALA_H
#define FALA_H
#include <stdint.h>

extern volatile uint32_t fala_max_ciclos; /* maior duracao da interrupcao                  */
extern volatile uint32_t fala_atrasos;    /* vezes em que a memoria nao foi enchida a tempo */

void fala_inicia(void);
void fala(const uint8_t *dados, int n_dados);   /* n_dados <= MAX_DADOS; volta na hora                  */
int  falando(void);
#endif
