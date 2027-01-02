/* Programa de teste: grave o MESMO em dois modulos.
 * Cada um responde 0,5 s depois de ouvir o outro; sem ouvir ninguem, fala a cada 1 a 1,5 s.
 * O que ouviu sai na serial (115200).
 * O LED da Blue Pill pisca a cada pacote recebido, entao um deles pode ficar sem computador. */
#include "escuta.h"
#include "fala.h"
#include "placa.h"
#include "serial.h"

/* pacote de teste, em simbolos: tipo | id (2) | contador (2) | sinal que ouvi (2) */
#define TIPO_TESTE  1
#define N_TESTE     7
#define TIPO_GRANDE 2              /* pacote do maior tamanho, pelo comando g        */
#define MAX_14BITS 0x3FFF
/* 1 posicao de diferenca entre os cristais, em centesimos de ppm: 4,65 no SF7, 2,32 no SF8 */
#define PPM_X100_POR_POSICAO (59520 >> SF)

#define LED_MS      80
#define RESPOSTA_MS 500            /* depois de ouvir; mais um sorteio de ate 100   */
#define SOZINHO_MS  1000           /* sem ouvir ninguem; mais um sorteio de ate 500 */

/* este modulo */
static uint16_t id, contador;      /* quem sou e o numero do ultimo pacote que falei */
static uint32_t sorteado;          /* de onde sai o proximo numero sorteado       */
static uint32_t proxima_fala;      /* quando falar, em ms                         */
static uint32_t apaga_led;         /* quando apagar o LED, em ms                  */
static int automatico = 1;         /* fala sozinho de tempos em tempos            */
static int quer_falar, quer_grande;/* ha um pacote (ou um pacote grande) a mandar */
static int estava_falando;
static uint32_t receptor_max_ciclos; /* maior duracao de radio_processa           */

/* o outro */
static uint16_t id_outro;          /* de quem foi o ultimo pacote                 */
static uint16_t ultimo_numero;     /* e o numero dele                             */
static uint16_t sinal_ouvido;      /* com que tensao chegou, em 10 uV; 0 = nada   */
static uint32_t recebidos, perdidos;

static uint32_t sorteia(uint32_t limite)                      /* 0 a limite-1 (xorshift) */
{
    sorteado ^= sorteado << 13;
    sorteado ^= sorteado >> 17;
    sorteado ^= sorteado << 5;
    return sorteado % limite;
}

/* ---------- pacote de teste ---------- */

/* 14 bits em 2 simbolos, 7 em cada: igual no SF7 e no SF8 */
static void poe14(uint8_t *simbolos, uint16_t valor)
{
    simbolos[0] = (valor >> 7) & 127;
    simbolos[1] = valor & 127;
}
static uint16_t tira14(const uint8_t *simbolos) { return (uint16_t)(simbolos[0] << 7 | simbolos[1]); }

static void manda(void)
{
    uint8_t dados[N_TESTE] = { TIPO_TESTE };
    contador = (contador + 1) & MAX_14BITS;
    poe14(dados + 1, id);
    poe14(dados + 3, contador);
    poe14(dados + 5, sinal_ouvido);
    sinal_ouvido = 0;
    fala(dados, N_TESTE);
    serial_item("falei ", contador, 0);
    serial_txt("\r\n");
}

/* 4,3 s no ar no SF8; enquanto isso o outro so ouve */
static void manda_grande(void)
{
    static uint8_t dados[MAX_DADOS];
    dados[0] = TIPO_GRANDE;
    for (int i = 1; i < MAX_DADOS; i++) dados[i] = (uint8_t)i;
    fala(dados, MAX_DADOS);
    serial_item("falei um pacote de ", MAX_DADOS, 0);
    serial_txt(" simbolos\r\n");
}

static void conta_perdidos(uint16_t de_quem, uint16_t numero)
{
    if (de_quem == id_outro && recebidos) {
        uint32_t pulou = (uint32_t)(numero - ultimo_numero - 1) & MAX_14BITS;
        if (pulou < 1000) perdidos += pulou;             /* mais que isso: o outro reiniciou */
    } else {
        recebidos = perdidos = 0;
    }
    id_outro = de_quem;
    ultimo_numero = numero;
    recebidos++;
}

static void chegou(const pacote_t *pacote)
{
    if (pacote->n_dados == MAX_DADOS && pacote->dados[0] == TIPO_GRANDE) {
        serial_item("ouvi um pacote de ", pacote->n_dados, 0);
        serial_item(" simbolos | consertados ", pacote->consertados, 0);
        serial_item(" | folga ", pacote->pior_destaque, 0);
        serial_txt("\r\n");
        return;
    }
    if (pacote->n_dados != N_TESTE || pacote->dados[0] != TIPO_TESTE) {
        serial_txt("pacote de outro tipo\r\n");
        return;
    }
    uint16_t de_quem     = tira14(pacote->dados + 1);
    uint16_t numero      = tira14(pacote->dados + 3);
    uint16_t ele_me_ouve = tira14(pacote->dados + 5);    /* sinal com que ele me ouviu, em 10 uV */
    int32_t sinal_10uv = (int32_t)(((int64_t)pacote->sinal_volts_q16 * 100000) >> 16);
    int32_t ppm_x100   = (int32_t)(((int64_t)pacote->desvio_cristais_q16 * PPM_X100_POR_POSICAO) >> 16);
    conta_perdidos(de_quem, numero);
    sinal_ouvido = (uint16_t)(sinal_10uv < 1 ? 1 : sinal_10uv > MAX_14BITS ? MAX_14BITS : sinal_10uv);

    serial_item("ouvi ", numero, 0);
    serial_item(" do id ", de_quem, 0);
    serial_item(" | sinal ", sinal_10uv, 2);
    serial_item(" mV | cristais ", ppm_x100, 2);
    serial_item(" ppm | folga ", pacote->pior_destaque, 0);
    serial_item(" | consertados ", pacote->consertados, 0);
    serial_item(" | perdidos ", (int32_t)perdidos, 0);
    serial_item(" de ", (int32_t)(recebidos + perdidos), 0);
    if (ele_me_ouve) {
        serial_item(" | ele me ouve com ", ele_me_ouve, 2);
        serial_txt(" mV");
    }
    serial_txt("\r\n");
}

/* ---------- comandos da serial ---------- */

static void ajuda(void)
{
    serial_item("\r\nRadio chirp 27 MHz, id ", id, 0);
    serial_txt("\r\na: liga/desliga a fala automatica\r\ne: fala um pacote\r\n"
               "g: fala um pacote do maior tamanho\r\n"
               "m: mede a tensao no PA0\r\ns: estado\r\n");
}

static int32_t em_mv(uint32_t leitura) { return (int32_t)(leitura * 3300 / 4095); }

/* tensao no PA0: serve para conferir a montagem sem osciloscopio */
static void mede_pa0(void)
{
    uint32_t menor = 4095, maior = 0, soma = 0;
    for (int i = 0; i < ADC_LEITURAS; i++) {
        uint32_t leitura = adc_mem[i];
        soma += leitura;
        if (leitura < menor) menor = leitura;
        if (leitura > maior) maior = leitura;
    }
    serial_item("PA0: media ", em_mv(soma / ADC_LEITURAS), 3);
    serial_item(" V, menor ", em_mv(menor), 3);
    serial_item(" V, maior ", em_mv(maior), 3);
    serial_txt(" V\r\n");
}

static int32_t em_us(uint32_t n_ciclos) { return (int32_t)(n_ciclos / 72); }

static void estado(void)
{
    serial_item("id ", id, 0);
    serial_item(" | certos ", (int32_t)radio.cont_certos, 0);
    serial_item(" | simbolos consertados ", (int32_t)radio.cont_consertados, 0);
    serial_item(" | CRC errado ", (int32_t)radio.cont_crc_errado, 0);
    serial_item(" | alarmes ", (int32_t)radio.cont_alarmes, 0);
    serial_item(" | atrasos ", (int32_t)radio.cont_atrasos, 0);
    serial_item(" e ", (int32_t)fala_atrasos, 0);
    serial_item("\r\nmaior tempo, em us: ADC ", em_us(escuta_max_ciclos), 0);
    serial_item(" de 995, fala ", em_us(fala_max_ciclos), 0);
    serial_item(" de 199, receptor ", em_us(receptor_max_ciclos), 0);
    serial_txt("\r\n");
}

static void comando(int letra)                           /* -1 = nenhum */
{
    switch (letra) {
    case 'a':
        automatico = !automatico;
        serial_txt(automatico ? "automatico ligado\r\n" : "automatico desligado\r\n");
        break;
    case 'e': quer_falar = 1; break;
    case 'g': quer_grande = 1; break;
    case 'm': mede_pa0(); break;
    case 's': estado(); break;
    case 'h':
    case '?': ajuda(); break;
    default:  break;
    }
}

/* ---------- laco principal ---------- */

static void ouve(void)
{
    static pacote_t pacote;                              /* grande demais para a pilha */
    if (falando()) {
        estava_falando = 1;
        return;
    }
    if (estava_falando) {                                /* acabou de falar: volta a ouvir */
        estava_falando = 0;
        radio_recomeca(&radio);
        proxima_fala = agora_ms + SOZINHO_MS + sorteia(500); /* conta a partir do fim da fala */
        return;
    }
    uint32_t comeco = ciclos();
    int tem_pacote = radio_processa(&radio, &pacote) == RADIO_TEM_PACOTE;
    cronometra(&receptor_max_ciclos, comeco);
    if (tem_pacote) {
        chegou(&pacote);
        led(1);
        apaga_led = agora_ms + LED_MS;
        proxima_fala = agora_ms + RESPOSTA_MS + sorteia(100); /* um de cada vez, sem falar junto */
    }
}

static void fala_se_for_hora(void)
{
    if (passou(proxima_fala)) {
        proxima_fala = agora_ms + SOZINHO_MS + sorteia(500);
        if (automatico) quer_falar = 1;
    }
    /* nao fala por cima de um pacote que esta chegando */
    if ((quer_falar || quer_grande) && !falando() && !estava_falando && !radio_ocupado(&radio)) {
        if (quer_grande) {
            quer_grande = 0;
            manda_grande();
        } else {
            quer_falar = 0;
            manda();
        }
    }
}

int main(void)
{
    if (!placa_inicia())                                 /* sem cristal nao ha radio: pisca rapido */
        for (;;) led((agora_ms / 60) & 1);
    sorteado = placa_serie() | 1;
    id = placa_serie() & MAX_14BITS;
    ajuda();
    proxima_fala = agora_ms + 500 + sorteia(1000);

    for (;;) {
        ouve();
        if (passou(apaga_led)) led(0);
        comando(serial_le());
        fala_se_for_hora();
    }
}
