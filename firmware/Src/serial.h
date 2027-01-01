/* Serial no PA9 (sai) e PA10 (entra): 115200, 8 bits, sem paridade. Nunca espera: fila cheia descarta. */
#ifndef SERIAL_H
#define SERIAL_H
#include <stdint.h>

void serial_inicia(void);
void serial_txt(const char *s);
void serial_num(int32_t v, int casas);                        /* 1234 com 2 casas sai 12.34 */
void serial_item(const char *rotulo, int32_t v, int casas);   /* texto e numero juntos      */
int  serial_le(void);                                         /* -1 = nada chegou           */
#endif
