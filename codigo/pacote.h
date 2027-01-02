/* Formato do pacote: o que vai em cada chirp. Usado por quem fala e por quem ouve.
 *
 *   sobe | sobe | desce | tamanho x3 | dados | CRC x2 | correcao x4 (ou x8)
 *   \___ preambulo ___/   \__________________ quadro _____________________/
 *
 * Cada chirp do quadro leva um simbolo de SF bits: o valor e a propria posicao do chirp.
 *   tamanho    repetido 3 vezes: vale a maioria. Cada copia vai SALTO posicoes adiante da
 *              anterior: assim 2 chirps iguais seguidos sao sempre um preambulo
 *   CRC        confere tudo no fim, depois da correcao
 *   correcao   Reed-Solomon sobre dados + CRC: conserta 2 simbolos errados por bloco
 * Pacote grande vai em 2 blocos intercalados, com 4 simbolos de correcao cada um.
 */
#ifndef PACOTE_H
#define PACOTE_H
#include <stdint.h>

#ifndef SF
#define SF          8              /* bits por simbolo: 7 ou 8                    */
#endif
#if SF != 7 && SF != 8
#error "SF precisa ser 7 ou 8"
#endif
#define NPOS        (1 << SF)      /* posicoes por simbolo: 128 ou 256            */
#define MAX_DADOS   (NPOS - 1)     /* o maior numero que cabe no tamanho          */
#define N_PREAMBULO 3              /* sobe, sobe, desce                           */
#define N_TAMANHO   3
#define SALTO       (NPOS / 3)     /* entre uma copia do tamanho e a proxima      */
#define N_CRC       2
#define N_CORRECAO  4              /* por bloco                                   */
#define MAX_QUADRO  (N_TAMANHO + MAX_DADOS + N_CRC + 2 * N_CORRECAO)
#define MAX_CHIRPS  (N_PREAMBULO + MAX_QUADRO)

/* Transmissao: devolve quantos chirps mandar, ou 0 se n_dados > MAX_DADOS.
 * Para cada chirp i: posicoes[i] = onde ele comeca na faixa, de 0 a NPOS-1, que e o valor
 * transmitido; sentidos[i] = +1 sobe, -1 desce. */
int pacote_monta(const uint8_t *dados, int n_dados, uint8_t *posicoes, int8_t *sentidos);

/* Recepcao. Os dados estao em quadro[N_TAMANHO] em diante. */
int pacote_tamanho(const uint8_t *quadro);   /* dos 3 primeiros simbolos; -1 = os 3 diferentes */
int pacote_quadro(int n_dados);              /* simbolos do quadro que leva n_dados */
/* conserta o que der; devolve quantos simbolos estavam errados, ou -1 se o CRC nao confere */
int pacote_confere(uint8_t *quadro, int n_dados);
#endif
