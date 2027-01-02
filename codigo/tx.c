#include "tx.h"
#include "pacote.h"

/* Uma troca de fase (1/8 de volta) vale NPOS/4 * TX_AMOSTRA unidades. Assim a frequencia de
 * cada amostra do chirp e um numero inteiro por tique, e a fase do chirp inteiro sai exata:
 * centro = 40 trocas por amostra; de ponta a ponta, NPOS degraus de 2. */
#define FASE_DA_TROCA (NPOS / 4 * TX_AMOSTRA)
#define FREQ_CENTRO   (NPOS / 4 * 40)                    /* fase por tique no centro do canal */

/* a frequencia na amostra atual */
static int32_t calcula_fase_por_tique(const tx_t *tx)
{
    if (tx->chirp >= tx->n_chirps) return FREQ_CENTRO;
    if (tx->sentidos[tx->chirp] > 0)
        return FREQ_CENTRO + 2 * ((tx->amostra + tx->posicoes[tx->chirp]) & (NPOS - 1)) - (NPOS - 1);
    return FREQ_CENTRO - 2 * tx->amostra + (NPOS - 1);
}

/* o intervalo de fala que chega mais perto da proxima troca de fase */
static int32_t escolhe_intervalo(const tx_t *tx)
{
    int32_t intervalo = TX_MENOR;
    while (intervalo < TX_MAIOR && tx->fase_por_tique * (intervalo + TX_CICLO / 2) < tx->fase_ate_troca)
        intervalo += TX_CICLO;
    return intervalo;
}

static void proxima_amostra(tx_t *tx)
{
    int32_t anterior = tx->fase_por_tique;
    if (++tx->amostra == NPOS) {
        tx->amostra = 0;
        tx->chirp++;
    }
    tx->fase_por_tique = calcula_fase_por_tique(tx);
    /* o ultimo intervalo passou um pouco do fim da amostra (tiques_na_amostra <= 0):
     * refaz a conta desses tiques com a frequencia nova */
    tx->fase_ate_troca += (tx->fase_por_tique - anterior) * tx->tiques_na_amostra;
    tx->tiques_na_amostra += TX_AMOSTRA;
}

void tx_inicia(tx_t *tx, const uint8_t *posicoes, const int8_t *sentidos, int n_chirps)
{
    tx->posicoes = posicoes;
    tx->sentidos = sentidos;
    tx->n_chirps = (uint16_t)n_chirps;
    tx->chirp = tx->amostra = 0;
    tx->tiques_na_amostra = TX_AMOSTRA;
    tx->fase_ate_troca = FASE_DA_TROCA;
    tx->fase_por_tique = calcula_fase_por_tique(tx);
}

int tx_gera(tx_t *tx, uint16_t *recargas, int quantas)
{
    int de_fala = 0;
    while (de_fala < quantas && tx->chirp < tx->n_chirps) {
        int32_t intervalo = escolhe_intervalo(tx);
        recargas[de_fala++] = (uint16_t)(intervalo - 1);
        /* o erro do arredondamento passa para o intervalo seguinte, sem sorteio */
        tx->fase_ate_troca += FASE_DA_TROCA - tx->fase_por_tique * intervalo;
        tx->tiques_na_amostra -= intervalo;
        if (tx->tiques_na_amostra <= 0) proxima_amostra(tx);
    }
    for (int i = de_fala; i < quantas; i++) recargas[i] = TX_REPOUSO - 1;
    return de_fala;
}
