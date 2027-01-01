/* Reed-Solomon, o mesmo tipo de correcao do QR Code: 4 simbolos extras por bloco
 * consertam ate 2 simbolos errados, em qualquer lugar do bloco.
 *
 * bloco = n simbolos (os 4 ultimos sao os extras), um a cada `salto` bytes; n < NPOS. */
#ifndef REED_SOLOMON_H
#define REED_SOLOMON_H
#include <stdint.h>

void rs_completa(uint8_t *bloco, int n, int salto);      /* calcula os 4 extras */
/* devolve quantos simbolos consertou (0, 1 ou 2), ou -1 se ha erros demais: ai nao mexe */
int  rs_conserta(uint8_t *bloco, int n, int salto);
#endif
