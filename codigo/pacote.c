#include "pacote.h"
#include "reed_solomon.h"

/* CRC de 2 simbolos: 14 bits no SF7, 16 bits no SF8 */
#define CRC_BITS (2 * SF)
#define CRC_TUDO ((1u << CRC_BITS) - 1)
#define CRC_POLI (SF == 8 ? 0x1021u : 0x0805u)

static uint32_t crc_soma(uint32_t crc, uint8_t simbolo)
{
    crc ^= (uint32_t)simbolo << SF;
    for (int b = 0; b < SF; b++) {
        uint32_t sai = crc >> (CRC_BITS - 1);
        crc = (crc << 1) & CRC_TUDO;
        if (sai) crc ^= CRC_POLI;
    }
    return crc;
}

static uint32_t crc_de(const uint8_t *dados, int n)      /* do tamanho e dos dados */
{
    uint32_t crc = crc_soma(CRC_TUDO, (uint8_t)n);
    for (int i = 0; i < n; i++) crc = crc_soma(crc, dados[i]);
    return crc;
}

/* Um bloco de Reed-Solomon tem no maximo NPOS - 1 simbolos, ja com os de correcao.
 * Com 2 blocos, os simbolos se alternam entre eles: um estrago seguido se divide. */
static int quantos_blocos(int n) { return n + N_CRC + N_CORRECAO > NPOS - 1 ? 2 : 1; }

int pacote_quadro(int n) { return N_TAMANHO + n + N_CRC + quantos_blocos(n) * N_CORRECAO; }

static int tamanho_bloco(int n, int bloco)
{
    int blocos = quantos_blocos(n), simbolos = pacote_quadro(n) - N_TAMANHO;
    return (simbolos - bloco + blocos - 1) / blocos;     /* se for impar, o primeiro leva 1 a mais */
}

/* ---------- transmissao ---------- */

int pacote_monta(const uint8_t *dados, int n, uint8_t *simb, int8_t *tipo)
{
    if (n < 0 || n > MAX_DADOS) return 0;
    int chirps = N_PREAMBULO + pacote_quadro(n);

    for (int i = 0; i < chirps; i++) tipo[i] = 1;
    tipo[N_PREAMBULO - 1] = -1;
    for (int i = 0; i < N_PREAMBULO; i++) *simb++ = 0;
    for (int i = 0; i < N_TAMANHO; i++) *simb++ = (uint8_t)((n + i * SALTO) & (NPOS - 1));

    for (int i = 0; i < n; i++) simb[i] = dados[i] & (NPOS - 1);
    uint32_t crc = crc_de(simb, n);
    simb[n] = (uint8_t)(crc >> SF);
    simb[n + 1] = crc & (NPOS - 1);

    int blocos = quantos_blocos(n);
    for (int b = 0; b < blocos; b++) rs_completa(simb + b, tamanho_bloco(n, b), blocos);
    return chirps;
}

/* ---------- recepcao ---------- */

int pacote_tamanho(const uint8_t *quadro)
{
    int n[N_TAMANHO];
    for (int i = 0; i < N_TAMANHO; i++) n[i] = (quadro[i] - i * SALTO) & (NPOS - 1);
    if (n[0] == n[1] || n[0] == n[2]) return n[0];
    return n[1] == n[2] ? n[1] : -1;
}

int pacote_confere(uint8_t *quadro, int n)
{
    uint8_t *dados = quadro + N_TAMANHO;
    int blocos = quantos_blocos(n), consertados = 0;
    for (int b = 0; b < blocos; b++) {
        int c = rs_conserta(dados + b, tamanho_bloco(n, b), blocos);
        if (c > 0) consertados += c;                     /* -1 = erros demais: o CRC decide */
    }
    uint32_t crc = crc_de(dados, n);
    int certo = dados[n] == (crc >> SF) && dados[n + 1] == (crc & (NPOS - 1));
    return certo ? consertados : -1;
}
