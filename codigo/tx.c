#include "tx.h"
#include "radio.h"

/* Uma troca de fase (1/8 de volta) vale 32 * TX_AMOSTRA unidades. Assim a frequencia de
 * cada amostra do chirp e um numero inteiro por tique, e a fase do chirp inteiro sai exata:
 * centro = 40 trocas por amostra = 1280; de ponta a ponta, 128 degraus de 2. */
#define TROCA  (32 * TX_AMOSTRA)
#define CENTRO (32 * 40)

static int32_t passo(const tx_t *t)
{
    if (t->q >= t->n) return CENTRO;
    if (t->tipo[t->q] > 0)
        return CENTRO + 2 * ((t->a + t->simb[t->q]) & (NPOS - 1)) - (NPOS - 1);
    return CENTRO - 2 * t->a + (NPOS - 1);
}

void tx_inicia(tx_t *t, const uint8_t *simb, const int8_t *tipo, int n)
{
    t->simb = simb; t->tipo = tipo; t->n = (uint8_t)n;
    t->q = t->a = 0;
    t->tiques = TX_AMOSTRA;
    t->resta = TROCA;
    t->passo = passo(t);
}

int tx_gera(tx_t *t, uint16_t *arr, int k)
{
    int i = 0;
    for (; i < k && t->q < t->n; i++) {
        int32_t p = 101;                                 /* 101, 109, 117, 125 ou 133 */
        while (p < 133 && t->passo * (p + 4) < t->resta) p += 8;
        arr[i] = (uint16_t)(p - 1);
        /* o erro do arredondamento passa para o intervalo seguinte, sem sorteio */
        t->resta += TROCA - t->passo * p;
        t->tiques -= p;
        if (t->tiques <= 0) {                            /* entrou na amostra seguinte */
            int32_t velho = t->passo;
            if (++t->a == NPOS) { t->a = 0; t->q++; }
            t->passo = passo(t);
            t->resta += (t->passo - velho) * t->tiques;  /* tiques <= 0: o que passou */
            t->tiques += TX_AMOSTRA;
        }
    }
    for (int j = i; j < k; j++) arr[j] = TX_REPOUSO - 1;
    return i;
}
