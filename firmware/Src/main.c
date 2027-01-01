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
#define PPM100_POSICAO (59520 >> SF)   /* 1 posicao em centesimos de ppm: 4,65 no SF7, 2,32 no SF8 */

#define LED_MS      80
#define RESPOSTA_MS 500            /* depois de ouvir; mais um sorteio de ate 100   */
#define SOZINHO_MS  1000           /* sem ouvir ninguem; mais um sorteio de ate 500 */

/* este modulo */
static uint16_t id, contador;
static uint32_t sorte;
static uint32_t proxima, apaga;    /* em ms: quando falar e quando apagar o LED    */
static int automatico = 1, quer_falar, quer_grande, estava_falando;
static uint32_t receptor_ciclos;   /* maior duracao de radio_processa              */

/* o outro */
static uint16_t outro, ultimo;     /* de quem foi o ultimo pacote e o numero dele  */
static uint16_t ouvi;              /* sinal dele, em 10 uV; 0 = nada               */
static uint32_t recebidos, perdidos;

static uint32_t sorteia(uint32_t n)                      /* 0 a n-1 (xorshift) */
{
    sorte ^= sorte << 13;
    sorte ^= sorte >> 17;
    sorte ^= sorte << 5;
    return sorte % n;
}

/* ---------- pacote de teste ---------- */

/* 14 bits em 2 simbolos, 7 em cada: igual no SF7 e no SF8 */
static void poe14(uint8_t *d, uint16_t v)
{
    d[0] = (v >> 7) & 127;
    d[1] = v & 127;
}
static uint16_t tira14(const uint8_t *d) { return (uint16_t)(d[0] << 7 | d[1]); }

static void manda(void)
{
    uint8_t d[N_TESTE] = { TIPO_TESTE };
    contador = (contador + 1) & MAX_14BITS;
    poe14(d + 1, id);
    poe14(d + 3, contador);
    poe14(d + 5, ouvi);
    ouvi = 0;
    fala(d, N_TESTE);
    serial_item("falei ", contador, 0);
    serial_txt("\r\n");
}

/* 4,3 s no ar no SF8; enquanto isso o outro so ouve */
static void manda_grande(void)
{
    static uint8_t d[MAX_DADOS];
    d[0] = TIPO_GRANDE;
    for (int i = 1; i < MAX_DADOS; i++) d[i] = (uint8_t)i;
    fala(d, MAX_DADOS);
    serial_item("falei um pacote de ", MAX_DADOS, 0);
    serial_txt(" simbolos\r\n");
}

static void conta_perdidos(uint16_t de, uint16_t numero)
{
    if (de == outro && recebidos) {
        uint32_t pulou = (uint32_t)(numero - ultimo - 1) & MAX_14BITS;
        if (pulou < 1000) perdidos += pulou;             /* mais que isso: o outro reiniciou */
    } else {
        recebidos = perdidos = 0;
    }
    outro = de;
    ultimo = numero;
    recebidos++;
}

static void chegou(const pacote_t *p)
{
    if (p->n == MAX_DADOS && p->dados[0] == TIPO_GRANDE) {
        serial_item("ouvi um pacote de ", p->n, 0);
        serial_item(" simbolos | consertados ", p->consertados, 0);
        serial_item(" | folga ", p->relacao, 0);
        serial_txt("\r\n");
        return;
    }
    if (p->n != N_TESTE || p->dados[0] != TIPO_TESTE) {
        serial_txt("pacote de outro tipo\r\n");
        return;
    }
    uint16_t de = tira14(p->dados + 1), numero = tira14(p->dados + 3), me_ouve = tira14(p->dados + 5);
    int32_t sinal = (int32_t)(((int64_t)p->sinal_q16 * 100000) >> 16);       /* em 10 uV   */
    int32_t ppm   = (int32_t)(((int64_t)p->desvio_q16 * PPM100_POSICAO) >> 16); /* centesimos */
    conta_perdidos(de, numero);
    ouvi = (uint16_t)(sinal < 1 ? 1 : sinal > MAX_14BITS ? MAX_14BITS : sinal);

    serial_item("ouvi ", numero, 0);
    serial_item(" do id ", de, 0);
    serial_item(" | sinal ", sinal, 2);
    serial_item(" mV | cristais ", ppm, 2);
    serial_item(" ppm | folga ", p->relacao, 0);
    serial_item(" | consertados ", p->consertados, 0);
    serial_item(" | perdidos ", (int32_t)perdidos, 0);
    serial_item(" de ", (int32_t)(recebidos + perdidos), 0);
    if (me_ouve) {
        serial_item(" | ele me ouve com ", me_ouve, 2);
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
    for (int i = 0; i < ADC_N; i++) {
        uint32_t v = adc_mem[i];
        soma += v;
        if (v < menor) menor = v;
        if (v > maior) maior = v;
    }
    serial_item("PA0: media ", em_mv(soma / ADC_N), 3);
    serial_item(" V, menor ", em_mv(menor), 3);
    serial_item(" V, maior ", em_mv(maior), 3);
    serial_txt(" V\r\n");
}

static int32_t em_us(uint32_t c) { return (int32_t)(c / 72); }

static void estado(void)
{
    serial_item("id ", id, 0);
    serial_item(" | certos ", (int32_t)radio.cont_ok, 0);
    serial_item(" | simbolos consertados ", (int32_t)radio.cont_consertados, 0);
    serial_item(" | CRC errado ", (int32_t)radio.cont_crc_ruim, 0);
    serial_item(" | alarmes ", (int32_t)radio.cont_alarme, 0);
    serial_item(" | atrasos ", (int32_t)radio.cont_atraso, 0);
    serial_item(" e ", (int32_t)fala_atrasos, 0);
    serial_item("\r\nmaior tempo, em us: ADC ", em_us(escuta_ciclos), 0);
    serial_item(" de 995, fala ", em_us(fala_ciclos), 0);
    serial_item(" de 199, receptor ", em_us(receptor_ciclos), 0);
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
    static pacote_t p;                                   /* grande demais para a pilha */
    if (falando()) {
        estava_falando = 1;
        return;
    }
    if (estava_falando) {                                /* acabou de falar: volta a ouvir */
        estava_falando = 0;
        radio_recomeca(&radio);
        proxima = ms + SOZINHO_MS + sorteia(500);        /* conta a partir do fim da fala */
        return;
    }
    uint32_t inicio = ciclos();
    int tem_pacote = radio_processa(&radio, &p) == RADIO_TEM_PACOTE;
    cronometra(&receptor_ciclos, inicio);
    if (tem_pacote) {
        chegou(&p);
        led(1);
        apaga = ms + LED_MS;
        proxima = ms + RESPOSTA_MS + sorteia(100);       /* um de cada vez, sem falar junto */
    }
}

static void fala_se_for_hora(void)
{
    if (passou(proxima)) {
        proxima = ms + SOZINHO_MS + sorteia(500);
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
        for (;;) led((ms / 60) & 1);
    sorte = placa_serie() | 1;
    id = placa_serie() & MAX_14BITS;
    ajuda();
    proxima = ms + 500 + sorteia(1000);

    for (;;) {
        ouve();
        if (passou(apaga)) led(0);
        comando(serial_le());
        fala_se_for_hora();
    }
}
