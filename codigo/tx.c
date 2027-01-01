#include "tx.h"
#include "pacote.h"

/* Uma troca de fase (1/8 de volta) vale NPOS/4 * TX_AMOSTRA unidades. Assim a frequencia de
 * cada amostra do chirp e um numero inteiro por tique, e a fase do chirp inteiro sai exata:
 * centro = 40 trocas por amostra; de ponta a ponta, NPOS degraus de 2. */
#define TROCA  (NPOS / 4 * TX_AMOSTRA)
#define CENTRO (NPOS / 4 * 40)

/* avanco de fase por tique na amostra atual, isto e, a frequencia */
static int32_t passo(const tx_t *t)
{
    if (t->chirp >= t->n) return CENTRO;
    if (t->tipo[t->chirp] > 0)
        return CENTRO + 2 * ((t->amostra + t->simb[t->chirp]) & (NPOS - 1)) - (NPOS - 1);
    return CENTRO - 2 * t->amostra + (NPOS - 1);
}

/* o intervalo de fala que chega mais perto da proxima troca de fase */
static int32_t intervalo(const tx_t *t)
{
    int32_t p = TX_MENOR;
    while (p < TX_MAIOR && t->passo * (p + TX_CICLO / 2) < t->resta) p += TX_CICLO;
    return p;
}

static void proxima_amostra(tx_t *t)
{
    int32_t velho = t->passo;
    if (++t->amostra == NPOS) {
        t->amostra = 0;
        t->chirp++;
    }
    t->passo = passo(t);
    t->resta += (t->passo - velho) * t->tiques;          /* tiques <= 0: o que passou */
    t->tiques += TX_AMOSTRA;
}

void tx_inicia(tx_t *t, const uint8_t *simb, const int8_t *tipo, int n)
{
    t->simb = simb;
    t->tipo = tipo;
    t->n = (uint16_t)n;
    t->chirp = t->amostra = 0;
    t->tiques = TX_AMOSTRA;
    t->resta = TROCA;
    t->passo = passo(t);
}

int tx_gera(tx_t *t, uint16_t *recarga, int k)
{
    int fala = 0;
    while (fala < k && t->chirp < t->n) {
        int32_t p = intervalo(t);
        recarga[fala++] = (uint16_t)(p - 1);
        /* o erro do arredondamento passa para o intervalo seguinte, sem sorteio */
        t->resta += TROCA - t->passo * p;
        t->tiques -= p;
        if (t->tiques <= 0) proxima_amostra(t);
    }
    for (int i = fala; i < k; i++) recarga[i] = TX_REPOUSO - 1;
    return fala;
}
