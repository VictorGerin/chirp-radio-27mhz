/* Le amostras de 12 bits de um arquivo e entrega ao receptor, como o DMA do STM32 faria.
 *   gcc -std=c99 -O2 -o receptor exemplo_pc.c radio.c pacote.c reed_solomon.c
 *   ./receptor amostras_80m.bin */
#include <stdio.h>
#include "radio.h"

#define LEITURAS_POR_VEZ 640       /* cerca de 1 ms, como no STM32 */

static radio_t radio;              /* toda a memoria do receptor   */

static void mostra(const pacote_t *pacote)
{
    printf("pacote com %d simbolo(s):", pacote->n_dados);
    for (int i = 0; i < pacote->n_dados; i++) printf(" %d", pacote->dados[i]);
    printf("  | sinal %.2f mV, desvio %.2f posicoes, destaque %ld, %d consertado(s)\n",
           pacote->sinal_volts_q16 * 1000.0 / 65536, pacote->desvio_cristais_q16 / 65536.0,
           (long)pacote->pior_destaque, pacote->consertados);
}

int main(int argc, char **argv)
{
    uint16_t leituras[LEITURAS_POR_VEZ];
    size_t n_leituras;
    pacote_t pacote;
    FILE *arquivo = argc > 1 ? fopen(argv[1], "rb") : NULL;
    if (!arquivo) {
        puts("uso: receptor arquivo.bin");
        return 1;
    }
    radio_inicia(&radio);
    while ((n_leituras = fread(leituras, sizeof leituras[0], LEITURAS_POR_VEZ, arquivo)) >= LEITURAS_POR_PASSO) {
        radio_adc(&radio, leituras, (int)n_leituras);    /* guarda o sinal */
        radio_resposta_t resposta;                       /* e examina todas as janelas que ja chegaram */
        while ((resposta = radio_processa(&radio, &pacote)) != RADIO_FALTA_SINAL)
            if (resposta == RADIO_TEM_PACOTE) mostra(&pacote);
    }
    fclose(arquivo);
    return 0;
}
