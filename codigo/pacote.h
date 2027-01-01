/* Formato do pacote: o que vai em cada chirp. Usado por quem fala e por quem ouve.
 *
 *   sobe | sobe | desce | tamanho | dados (0 a 24) | CRC | CRC
 *   \___ preambulo ___/   \_________ quadro: 7 bits por chirp _________/
 */
#ifndef PACOTE_H
#define PACOTE_H
#include <stdint.h>

#define SF          7
#define NPOS        (1 << SF)      /* 128 posicoes por simbolo                    */
#define MAX_DADOS   24             /* simbolos de dados por pacote                */
#define N_PREAMBULO 3              /* sobe, sobe, desce                           */
#define N_CRC       2
#define MAX_QUADRO  (1 + MAX_DADOS + N_CRC)           /* tamanho + dados + CRC    */
#define MAX_CHIRPS  (N_PREAMBULO + MAX_QUADRO)

/* Transmissao: devolve quantos chirps mandar, ou 0 se n > MAX_DADOS.
 * simb[i] = posicao inicial do chirp; tipo[i] = +1 sobe, -1 desce. */
int     pacote_monta(const uint8_t *dados, int n, uint8_t *simb, int8_t *tipo);

/* Recepcao: posicao medida pela FFT -> os 7 bits que ela representa */
uint8_t pacote_valor(int posicao);
/* quadro[0] = quantos simbolos de dados; devolve 1 se o CRC do fim confere */
int     pacote_crc_certo(const uint8_t *quadro);
#endif
