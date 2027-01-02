/* As contas sao num conjunto de NPOS numeros em que somar e o XOR e multiplicar nunca
 * passa de SF bits (corpo de Galois). Nele, as potencias de 2 dao todos os numeros menos
 * o zero, sem repetir, e por isso cada lugar do bloco pode ter a sua: o ultimo simbolo
 * tem peso 1, o penultimo 2, o antepenultimo 4, e assim por diante.
 *
 * Os 4 extras sao escolhidos para zerar 4 somas do bloco:
 *   somas[0] = soma dos simbolos           somas[2] = soma de simbolo * peso^2
 *   somas[1] = soma de simbolo * peso      somas[3] = soma de simbolo * peso^3
 * Na recepcao, o que sobra nessas somas vem so dos erros, e revela onde estao e quanto valem. */
#include "reed_solomon.h"
#include "pacote.h"

#define EXTRAS     N_CORRECAO
#define POLI_CORPO (SF == 8 ? 0x11D : 0x89)              /* traz de volta o que passa de SF bits */

static inline uint8_t vezes2(uint8_t a) { return (uint8_t)((a << 1) ^ ((a >> (SF - 1)) * POLI_CORPO)); }

static uint8_t vezes(uint8_t a, uint8_t b)
{
    uint8_t produto = 0;
    for (; b; b >>= 1, a = vezes2(a))
        if (b & 1) produto ^= a;
    return produto;
}

static uint8_t dividido(uint8_t a, uint8_t b)            /* b diferente de 0 */
{
    for (int i = 0; i < NPOS - 2; i++) a = vezes(a, b);  /* b elevado a NPOS-2 = 1/b */
    return a;
}

void rs_completa(uint8_t *bloco, int n_simbolos, int salto)
{
    /* resto da divisao por (x+1)(x+2)(x+4)(x+8) */
    static const uint8_t divisor[EXTRAS] = { 15, 54, 120, 64 };
    uint8_t resto[EXTRAS] = { 0 };
    for (int i = 0; i < n_simbolos - EXTRAS; i++) {
        uint8_t fator = bloco[i * salto] ^ resto[0];
        for (int k = 0; k < EXTRAS; k++)
            resto[k] = (uint8_t)((k + 1 < EXTRAS ? resto[k + 1] : 0) ^ vezes(divisor[k], fator));
    }
    for (int k = 0; k < EXTRAS; k++) bloco[(n_simbolos - EXTRAS + k) * salto] = resto[k];
}

/* com um erro so: somas[0] = erro e somas[1] = erro * peso, entao o peso e a divisao das duas */
static int um_erro(uint8_t *bloco, int n_simbolos, int salto, const uint8_t *somas)
{
    if (!somas[0] || !somas[1]) return -1;
    uint8_t peso_do_erro = dividido(somas[1], somas[0]), peso = 1;
    if (vezes(somas[1], peso_do_erro) != somas[2] || vezes(somas[2], peso_do_erro) != somas[3]) return -1;
    for (int i = n_simbolos - 1; i >= 0; i--, peso = vezes2(peso))
        if (peso == peso_do_erro) {
            bloco[i * salto] ^= somas[0];
            return 1;
        }
    return -1;                                           /* apontou para fora do bloco */
}

static int dois_erros(uint8_t *bloco, int n_simbolos, int salto, const uint8_t *somas, uint8_t determinante)
{
    /* os pesos dos dois lugares resolvem x*x + soma*x + produto = 0 */
    uint8_t soma    = dividido(vezes(somas[0], somas[3]) ^ vezes(somas[1], somas[2]), determinante);
    uint8_t produto = dividido(vezes(somas[1], somas[3]) ^ vezes(somas[2], somas[2]), determinante);
    int lugares[2], achados = 0;
    uint8_t pesos[2], peso = 1;
    for (int i = n_simbolos - 1; i >= 0 && achados < 2; i--, peso = vezes2(peso))
        if (vezes(peso, peso ^ soma) == produto) {
            lugares[achados] = i;
            pesos[achados++] = peso;
        }
    if (achados < 2) return -1;
    /* erro_a + erro_b = somas[0]   e   erro_a * peso_a + erro_b * peso_b = somas[1] */
    uint8_t erro_b = dividido(somas[1] ^ vezes(somas[0], pesos[0]), pesos[0] ^ pesos[1]);
    bloco[lugares[0] * salto] ^= somas[0] ^ erro_b;
    bloco[lugares[1] * salto] ^= erro_b;
    return 2;
}

int rs_conserta(uint8_t *bloco, int n_simbolos, int salto)
{
    uint8_t somas[EXTRAS] = { 0 };
    for (int i = 0; i < n_simbolos; i++)
        for (int k = 0; k < EXTRAS; k++) {
            for (int vez = 0; vez < k; vez++) somas[k] = vezes2(somas[k]);
            somas[k] ^= bloco[i * salto];
        }
    if (!(somas[0] | somas[1] | somas[2] | somas[3])) return 0;

    uint8_t determinante = vezes(somas[0], somas[2]) ^ vezes(somas[1], somas[1]); /* zero quando o erro e um so */
    return determinante ? dois_erros(bloco, n_simbolos, salto, somas, determinante)
                        : um_erro(bloco, n_simbolos, salto, somas);
}
