#include "pacote.h"
#include "reed_solomon.h"

/* CRC de 2 simbolos: 14 bits no SF7, 16 bits no SF8 */
#define CRC_BITS (2 * SF)
#define CRC_TUDO ((1u << CRC_BITS) - 1)
#define CRC_POLI (SF == 8 ? 0x1021u : 0x0805u)

static uint32_t crc_soma(uint32_t crc, uint8_t simbolo)
{
    crc ^= (uint32_t)simbolo << SF;
    for (int bit = 0; bit < SF; bit++) {
        uint32_t bit_que_sai = crc >> (CRC_BITS - 1);
        crc = (crc << 1) & CRC_TUDO;
        if (bit_que_sai) crc ^= CRC_POLI;
    }
    return crc;
}

static uint32_t crc_de(const uint8_t *dados, int n_dados) /* do tamanho e dos dados */
{
    uint32_t crc = crc_soma(CRC_TUDO, (uint8_t)n_dados);
    for (int i = 0; i < n_dados; i++) crc = crc_soma(crc, dados[i]);
    return crc;
}

/* Um bloco de Reed-Solomon tem no maximo NPOS - 1 simbolos, ja com os de correcao.
 * Com 2 blocos, os simbolos se alternam entre eles: um estrago seguido se divide. */
static int quantos_blocos(int n_dados) { return n_dados + N_CRC + N_CORRECAO > NPOS - 1 ? 2 : 1; }

int pacote_quadro(int n_dados) { return N_TAMANHO + n_dados + N_CRC + quantos_blocos(n_dados) * N_CORRECAO; }

static int tamanho_bloco(int n_dados, int bloco)
{
    int blocos = quantos_blocos(n_dados), simbolos = pacote_quadro(n_dados) - N_TAMANHO;
    return (simbolos - bloco + blocos - 1) / blocos;     /* se for impar, o primeiro leva 1 a mais */
}

/* ---------- transmissao ---------- */

int pacote_monta(const uint8_t *dados, int n_dados, uint8_t *posicoes, int8_t *sentidos)
{
    if (n_dados < 0 || n_dados > MAX_DADOS) return 0;
    int n_chirps = N_PREAMBULO + pacote_quadro(n_dados);

    for (int i = 0; i < n_chirps; i++) sentidos[i] = 1;
    sentidos[N_PREAMBULO - 1] = -1;
    for (int i = 0; i < N_PREAMBULO; i++) posicoes[i] = 0;

    uint8_t *tamanho = posicoes + N_PREAMBULO;
    for (int i = 0; i < N_TAMANHO; i++) tamanho[i] = (uint8_t)((n_dados + i * SALTO) & (NPOS - 1));

    uint8_t *corpo = tamanho + N_TAMANHO;                /* dados, CRC e correcao */
    for (int i = 0; i < n_dados; i++) corpo[i] = dados[i] & (NPOS - 1);
    uint32_t crc = crc_de(corpo, n_dados);
    corpo[n_dados] = (uint8_t)(crc >> SF);
    corpo[n_dados + 1] = crc & (NPOS - 1);

    int blocos = quantos_blocos(n_dados);
    for (int bloco = 0; bloco < blocos; bloco++) rs_completa(corpo + bloco, tamanho_bloco(n_dados, bloco), blocos);
    return n_chirps;
}

/* ---------- recepcao ---------- */

int pacote_tamanho(const uint8_t *quadro)
{
    int copia[N_TAMANHO];
    for (int i = 0; i < N_TAMANHO; i++) copia[i] = (quadro[i] - i * SALTO) & (NPOS - 1);
    if (copia[0] == copia[1] || copia[0] == copia[2]) return copia[0];
    return copia[1] == copia[2] ? copia[1] : -1;
}

int pacote_confere(uint8_t *quadro, int n_dados)
{
    uint8_t *corpo = quadro + N_TAMANHO;                 /* dados, CRC e correcao */
    int blocos = quantos_blocos(n_dados), consertados = 0;
    for (int bloco = 0; bloco < blocos; bloco++) {
        int no_bloco = rs_conserta(corpo + bloco, tamanho_bloco(n_dados, bloco), blocos);
        if (no_bloco > 0) consertados += no_bloco;       /* -1 = erros demais: o CRC decide */
    }
    uint32_t crc = crc_de(corpo, n_dados);
    int crc_certo = corpo[n_dados] == (crc >> SF) && corpo[n_dados + 1] == (crc & (NPOS - 1));
    return crc_certo ? consertados : -1;
}
