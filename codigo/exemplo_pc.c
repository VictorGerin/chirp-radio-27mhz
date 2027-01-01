/* Le amostras de 12 bits de um arquivo e entrega ao receptor, como o DMA do STM32 faria.
 *   gcc -std=c99 -O2 -o receptor exemplo_pc.c radio.c pacote.c reed_solomon.c
 *   ./receptor amostras_80m.bin */
#include <stdio.h>
#include "radio.h"

#define BLOCO 640

static radio_t radio;

static void mostra(const pacote_t *p)
{
    printf("pacote com %d simbolo(s):", p->n);
    for (int k = 0; k < p->n; k++) printf(" %d", p->dados[k]);
    printf("  | sinal %.2f mV, desvio %.2f posicoes, relacao %ld, %d consertado(s)\n",
           p->sinal_q16 * 1000.0 / 65536, p->desvio_q16 / 65536.0, (long)p->relacao, p->consertados);
}

int main(int argc, char **argv)
{
    uint16_t bloco[BLOCO];
    pacote_t p;
    size_t n;
    FILE *f = argc > 1 ? fopen(argv[1], "rb") : NULL;
    if (!f) {
        puts("uso: receptor arquivo.bin");
        return 1;
    }
    radio_inicia(&radio);
    while ((n = fread(bloco, sizeof bloco[0], BLOCO, f)) >= ADC_BLOCO) {
        radio_adc(&radio, bloco, (int)n);
        radio_passo_t passo;
        while ((passo = radio_processa(&radio, &p)) != RADIO_FALTA_SINAL)
            if (passo == RADIO_TEM_PACOTE) mostra(&p);
    }
    fclose(f);
    return 0;
}
