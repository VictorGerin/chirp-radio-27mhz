/* As contas sao num conjunto de NPOS numeros em que somar e o XOR e multiplicar nunca
 * passa de SF bits (corpo de Galois). Nele, as potencias de 2 dao todos os numeros menos
 * o zero, sem repetir, e por isso cada lugar do bloco pode ter a sua: o ultimo simbolo
 * tem peso 1, o penultimo 2, o antepenultimo 4, e assim por diante.
 *
 * Os 4 extras sao escolhidos para zerar 4 somas do bloco:
 *   s[0] = soma dos simbolos           s[2] = soma de simbolo * peso^2
 *   s[1] = soma de simbolo * peso      s[3] = soma de simbolo * peso^3
 * Na recepcao, o que sobra nessas somas vem so dos erros, e revela onde estao e quanto valem. */
#include "reed_solomon.h"
#include "pacote.h"

#define EXTRAS     N_CORRECAO
#define POLI_CORPO (SF == 8 ? 0x11D : 0x89)              /* traz de volta o que passa de SF bits */

static inline uint8_t vezes2(uint8_t a) { return (uint8_t)((a << 1) ^ ((a >> (SF - 1)) * POLI_CORPO)); }

static uint8_t vezes(uint8_t a, uint8_t b)
{
    uint8_t r = 0;
    for (; b; b >>= 1, a = vezes2(a))
        if (b & 1) r ^= a;
    return r;
}

static uint8_t dividido(uint8_t a, uint8_t b)            /* b diferente de 0 */
{
    for (int i = 0; i < NPOS - 2; i++) a = vezes(a, b);  /* b elevado a NPOS-2 = 1/b */
    return a;
}

void rs_completa(uint8_t *bloco, int n, int salto)
{
    /* resto da divisao por (x+1)(x+2)(x+4)(x+8) */
    static const uint8_t divisor[EXTRAS] = { 15, 54, 120, 64 };
    uint8_t resto[EXTRAS] = { 0 };
    for (int i = 0; i < n - EXTRAS; i++) {
        uint8_t sai = bloco[i * salto] ^ resto[0];
        for (int k = 0; k < EXTRAS; k++)
            resto[k] = (uint8_t)((k + 1 < EXTRAS ? resto[k + 1] : 0) ^ vezes(divisor[k], sai));
    }
    for (int k = 0; k < EXTRAS; k++) bloco[(n - EXTRAS + k) * salto] = resto[k];
}

static int um_erro(uint8_t *bloco, int n, int salto, const uint8_t *s)
{
    if (!s[0] || !s[1]) return -1;
    uint8_t lugar = dividido(s[1], s[0]), peso = 1;
    if (vezes(s[1], lugar) != s[2] || vezes(s[2], lugar) != s[3]) return -1;
    for (int i = n - 1; i >= 0; i--, peso = vezes2(peso))
        if (peso == lugar) {
            bloco[i * salto] ^= s[0];
            return 1;
        }
    return -1;                                           /* apontou para fora do bloco */
}

static int dois_erros(uint8_t *bloco, int n, int salto, const uint8_t *s, uint8_t det)
{
    /* os pesos dos dois lugares resolvem x*x + soma*x + produto = 0 */
    uint8_t soma    = dividido(vezes(s[0], s[3]) ^ vezes(s[1], s[2]), det);
    uint8_t produto = dividido(vezes(s[1], s[3]) ^ vezes(s[2], s[2]), det);
    int onde[2], achados = 0;
    uint8_t pesos[2], peso = 1;
    for (int i = n - 1; i >= 0 && achados < 2; i--, peso = vezes2(peso))
        if (vezes(peso, peso ^ soma) == produto) {
            onde[achados] = i;
            pesos[achados++] = peso;
        }
    if (achados < 2) return -1;
    /* erro_a + erro_b = s[0]   e   erro_a * peso_a + erro_b * peso_b = s[1] */
    uint8_t erro_b = dividido(s[1] ^ vezes(s[0], pesos[0]), pesos[0] ^ pesos[1]);
    bloco[onde[0] * salto] ^= s[0] ^ erro_b;
    bloco[onde[1] * salto] ^= erro_b;
    return 2;
}

int rs_conserta(uint8_t *bloco, int n, int salto)
{
    uint8_t s[EXTRAS] = { 0 };
    for (int i = 0; i < n; i++)
        for (int k = 0; k < EXTRAS; k++) {
            for (int j = 0; j < k; j++) s[k] = vezes2(s[k]);
            s[k] ^= bloco[i * salto];
        }
    if (!(s[0] | s[1] | s[2] | s[3])) return 0;

    uint8_t det = vezes(s[0], s[2]) ^ vezes(s[1], s[1]); /* zero quando o erro e um so */
    return det ? dois_erros(bloco, n, salto, s, det) : um_erro(bloco, n, salto, s);
}
