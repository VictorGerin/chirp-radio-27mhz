/* Programa de teste: grave o MESMO em dois modulos.
 * Cada um responde 0,5 s depois de ouvir o outro; sem ouvir ninguem, fala a cada 1 a 1,5 s.
 * O que ouviu sai na serial (115200).
 * O LED da Blue Pill pisca a cada pacote recebido, entao um deles pode ficar sem computador. */
#include "placa.h"

/* pacote de teste, em simbolos de 7 bits: tipo | id (2) | contador (2) | sinal que ouvi (2) */
#define TIPO_TESTE 1
#define N_TESTE    7
#define LED_MS     80

static uint16_t id, contador;
static uint16_t ouvi;              /* sinal do ultimo pacote ouvido, em 10 uV; 0 = nada */
static uint16_t outro, ultimo;     /* de quem foi o ultimo pacote e o numero dele       */
static uint32_t recebidos, perdidos, sorte;
static uint32_t cic_proc;          /* maior duracao de radio_processa, em ciclos        */

static void poe(uint8_t *d, uint16_t v) { d[0] = (v >> 7) & 127; d[1] = v & 127; }
static uint16_t tira(const uint8_t *d) { return (uint16_t)(d[0] << 7 | d[1]); }

static uint32_t sorteia(uint32_t n)
{
    sorte ^= sorte << 13; sorte ^= sorte >> 17; sorte ^= sorte << 5;
    return sorte % n;
}

static void manda(void)
{
    uint8_t d[N_TESTE] = { TIPO_TESTE };
    contador = (contador + 1) & 0x3FFF;
    poe(d + 1, id); poe(d + 3, contador); poe(d + 5, ouvi);
    ouvi = 0;
    fala(d, N_TESTE);
    serial_txt("falei "); serial_num(contador, 0); serial_txt("\r\n");
}

static void chegou(const pacote_t *p)
{
    int32_t s = (int32_t)(((int64_t)p->sinal_q16 * 100000) >> 16);       /* em 10 uV */
    if (p->n != N_TESTE || p->dados[0] != TIPO_TESTE) { serial_txt("pacote de outro tipo\r\n"); return; }
    uint16_t de = tira(p->dados + 1), num = tira(p->dados + 3), ele = tira(p->dados + 5);
    if (de == outro && recebidos) {
        uint32_t pulou = (uint32_t)(num - ultimo - 1) & 0x3FFF;
        if (pulou < 1000) perdidos += pulou;             /* mais que isso: o outro reiniciou */
    } else recebidos = perdidos = 0;
    outro = de; ultimo = num; recebidos++;
    ouvi = (uint16_t)(s < 1 ? 1 : s > 0x3FFF ? 0x3FFF : s);
    serial_txt("ouvi "); serial_num(num, 0);
    serial_txt(" do id "); serial_num(de, 0);
    serial_txt(" | sinal "); serial_num(s, 2);
    serial_txt(" mV | cristais "); serial_num((int32_t)(((int64_t)p->desvio_q16 * 465) >> 16), 2);
    serial_txt(" ppm | folga "); serial_num(p->relacao, 0);
    serial_txt(" | perdidos "); serial_num((int32_t)perdidos, 0);
    serial_txt(" de "); serial_num((int32_t)(recebidos + perdidos), 0);
    if (ele) { serial_txt(" | ele me ouve com "); serial_num(ele, 2); serial_txt(" mV"); }
    serial_txt("\r\n");
}

/* tensao no PA0: serve para conferir a montagem sem osciloscopio */
static void mede(void)
{
    uint32_t mi = 4095, ma = 0, so = 0;
    for (int i = 0; i < ADC_N; i++) {
        uint32_t v = adc_mem[i];
        so += v; if (v < mi) mi = v; if (v > ma) ma = v;
    }
    serial_txt("PA0: media "); serial_num((int32_t)(so / ADC_N * 3300 / 4095), 3);
    serial_txt(" V, menor "); serial_num((int32_t)(mi * 3300 / 4095), 3);
    serial_txt(" V, maior "); serial_num((int32_t)(ma * 3300 / 4095), 3);
    serial_txt(" V\r\n");
}

static void estado(void)
{
    serial_txt("id "); serial_num(id, 0);
    serial_txt(" | certos "); serial_num((int32_t)radio.cont_ok, 0);
    serial_txt(" | CRC errado "); serial_num((int32_t)radio.cont_crc_ruim, 0);
    serial_txt(" | alarmes "); serial_num((int32_t)radio.cont_alarme, 0);
    serial_txt(" | atrasos "); serial_num((int32_t)radio.cont_atraso, 0);
    serial_txt(" e "); serial_num((int32_t)tx_atrasos, 0);
    serial_txt("\r\nmaior tempo, em us: ADC "); serial_num((int32_t)(cic_adc / 72), 0);
    serial_txt(" de 995, fala "); serial_num((int32_t)(cic_tx / 72), 0);
    serial_txt(" de 199, receptor "); serial_num((int32_t)(cic_proc / 72), 0);
    serial_txt("\r\n");
}

static void ajuda(void)
{
    serial_txt("\r\nRadio chirp 27 MHz, id "); serial_num(id, 0);
    serial_txt("\r\na: liga/desliga a fala automatica\r\ne: fala um pacote\r\nm: mede a tensao no PA0\r\ns: estado\r\n");
}

int main(void)
{
    uint32_t proxima, apaga = 0;
    int automatico = 1, falava = 0, quer = 0;
    pacote_t p;

    if (!placa_inicia())                                 /* sem cristal nao ha radio: pisca rapido */
        for (;;) led((ms / 60) & 1);
    sorte = placa_serie() | 1;
    id = placa_serie() & 0x3FFF;
    ajuda();
    proxima = ms + 500 + sorteia(1000);

    for (;;) {
        if (falando()) falava = 1;
        else if (falava) { falava = 0; radio_recomeca(&radio); }         /* volta a ouvir */
        else {
            uint32_t c = DWT->CYCCNT;
            int tem = radio_processa(&radio, &p);
            c = DWT->CYCCNT - c;
            if (c > cic_proc) cic_proc = c;
            if (tem) {
                chegou(&p); led(1); apaga = ms + LED_MS;
                proxima = ms + 500 + sorteia(100);       /* um de cada vez, sem falar junto */
            }
        }
        if ((int32_t)(ms - apaga) >= 0) led(0);

        switch (serial_le()) {
        case 'a': automatico = !automatico; serial_txt(automatico ? "automatico ligado\r\n" : "automatico desligado\r\n"); break;
        case 'e': quer = 1; break;
        case 'm': mede(); break;
        case 's': estado(); break;
        case 'h': case '?': ajuda(); break;
        default: break;
        }
        if ((int32_t)(ms - proxima) >= 0) {
            proxima = ms + 1000 + sorteia(500);
            if (automatico) quer = 1;
        }
        if (quer && !falando() && !falava && !radio_ocupado(&radio)) { quer = 0; manda(); }  /* nao fala por cima */
    }
}
