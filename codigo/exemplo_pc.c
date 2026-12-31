/* Le amostras de 12 bits de um arquivo e entrega ao receptor, como o DMA do STM32 faria.
 *   gcc -std=c99 -O2 -o receptor exemplo_pc.c radio.c
 *   ./receptor amostras_80m.bin                                                      */
#include <stdio.h>
#include "radio.h"

static radio_t r;
int main(int argc, char **argv)
{
    uint16_t bloco[640];
    pacote_t p;
    size_t n;
    FILE *f = argc > 1 ? fopen(argv[1], "rb") : NULL;
    if (!f) { puts("uso: receptor arquivo.bin"); return 1; }
    radio_inicia(&r);
    while ((n = fread(bloco, 2, 640, f)) >= 8) {
        radio_adc(&r, bloco, (int)n);
        for (int i = 0; i < 6; i++)
            if (radio_processa(&r, &p)) {
                printf("pacote com %d simbolo(s):", p.n);
                for (int k = 0; k < p.n; k++) printf(" %d", p.dados[k]);
                printf("  | sinal %.2f mV, desvio %.2f posicoes, relacao %ld\n",
                       p.sinal_q16 * 1000.0 / 65536, p.desvio_q16 / 65536.0, (long)p.relacao);
            }
    }
    fclose(f);
    return 0;
}
