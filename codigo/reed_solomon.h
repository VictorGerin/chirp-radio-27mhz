/* Reed-Solomon, o mesmo tipo de correcao do QR Code: 4 simbolos extras por bloco
 * consertam ate 2 simbolos errados, em qualquer lugar do bloco.
 *
 * O bloco tem n_simbolos, menos que NPOS, e os 4 ultimos sao os extras. Entre um simbolo e
 * o seguinte ha `salto` bytes: 2 quando dois blocos estao intercalados, 1 quando nao. */
#ifndef REED_SOLOMON_H
#define REED_SOLOMON_H
#include <stdint.h>

void rs_completa(uint8_t *bloco, int n_simbolos, int salto); /* calcula os 4 extras */
/* devolve quantos simbolos consertou (0, 1 ou 2), ou -1 se ha erros demais: ai nao mexe */
int  rs_conserta(uint8_t *bloco, int n_simbolos, int salto);
#endif
