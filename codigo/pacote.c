#include "pacote.h"

/* Codigo Gray: errar para a posicao vizinha estraga 1 bit so. */
uint8_t pacote_valor(int posicao)
{
    return (uint8_t)(posicao ^ (posicao >> 1));
}

static uint8_t posicao_de(uint8_t valor)                 /* o inverso de pacote_valor */
{
    valor ^= valor >> 1;
    valor ^= valor >> 2;
    valor ^= valor >> 4;
    return valor & (NPOS - 1);
}

static uint16_t crc14(const uint8_t *d, int n)
{
    uint16_t c = 0x3FFF;
    while (n--) {
        c ^= (uint16_t)(*d++ << 7);
        for (int b = 0; b < 7; b++) {
            int sai = c & 0x2000;
            c = (uint16_t)(c << 1) & 0x3FFF;
            if (sai) c ^= 0x0805;
        }
    }
    return c;
}

int pacote_crc_certo(const uint8_t *quadro)
{
    int n = 1 + quadro[0];
    uint16_t c = crc14(quadro, n);
    return quadro[n] == (c >> 7) && quadro[n + 1] == (c & 127);
}

int pacote_monta(const uint8_t *dados, int n, uint8_t *simb, int8_t *tipo)
{
    uint8_t quadro[MAX_QUADRO];
    if (n > MAX_DADOS) return 0;

    quadro[0] = (uint8_t)n;
    for (int i = 0; i < n; i++) quadro[1 + i] = dados[i] & (NPOS - 1);
    uint16_t c = crc14(quadro, 1 + n);
    quadro[1 + n] = (uint8_t)(c >> 7);
    quadro[2 + n] = c & 127;

    int k = 0;
    for (; k < N_PREAMBULO; k++) {
        simb[k] = 0;
        tipo[k] = k < N_PREAMBULO - 1 ? 1 : -1;
    }
    for (int i = 0; i < 1 + n + N_CRC; i++, k++) {
        simb[k] = posicao_de(quadro[i]);
        tipo[k] = 1;
    }
    return k;
}
