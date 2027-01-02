# Canais configuráveis

**Situação: ideia testada só no PC e no emulador. Não está no código principal, e nada foi medido na placa.**

O código completo está em `canais.patch`, feito sobre o commit `8af23b2`. Ele muda os arquivos citados aqui. Para aplicar, na raiz do projeto:

```sh
git checkout -b canais
git apply canais.patch
```

No Windows, se o `git apply` reclamar do fim das linhas, use `git apply --ignore-whitespace canais.patch`.

**Neste arquivo:** 1. Resumo · 2. O que é um canal · 3. A tabela do chirp · 4. Gravar na flash · 5. Transmissor · 6. Receptor · 7. Combinar o canal · 8. Resultados · 9. Oscilador variável no receptor · 10. Passos e testes na placa · 11. O que falta

## 1. Resumo

O rádio passa a ter 6 canais, todos acima de 27 MHz. Nenhuma peça do circuito muda.

| Canal | Centro | Acima de 27 MHz | Trocas por amostra | Tabela no SF8 |
|---|---|---|---|---|
| 1 | 27,060 MHz | 60,3 kHz | 30 | 7.680 bytes |
| **2 (o de hoje)** | 27,080 MHz | 80,4 kHz | 40 | 10.240 bytes |
| 3 | 27,100 MHz | 100,4 kHz | 50 | 12.800 bytes |
| 4 | 27,141 MHz | 140,6 kHz | 70 | 17.920 bytes |
| 5 | 27,161 MHz | 160,7 kHz | 80 | 20.480 bytes |
| 6 | 27,181 MHz | 180,8 kHz | 90 | 23.040 bytes |

No SF7, as tabelas têm metade do tamanho.

São três mudanças:

1. **Transmissor:** em vez de calcular cada troca de fase, lê uma tabela pronta.
2. **Flash:** guarda só a tabela do canal em uso. Ao trocar de canal, o programa calcula e grava a nova.
3. **Receptor:** leva o canal escolhido para o centro antes do FIR, com um filtro de entrada melhor.

## 2. O que é um canal

Cada reinício do TIM3 fora de hora adianta a fase de 27 MHz em 1/8 de volta (uma **troca de fase**). A frequência depende só de quantas trocas cabem em uma amostra do chirp:

```
deslocamento = trocas × (72.000.000 / 4480) / 8 = trocas × 2.008,9 Hz
```

- `trocas` = trocas de fase por amostra, no centro do canal
- 4480 = tiques de 72 MHz em uma amostra (`TX_AMOSTRA`)
- 8 = trocas em uma volta inteira

O chirp ocupa 16,07 kHz, e os canais vizinhos ficam a 20,09 kHz. Não há canal em 120 kHz: ele ficaria na divisa entre as duas faixas que o receptor sabe ler (seção 6).

## 3. A tabela do chirp

### 3.1 Por que uma tabela só basta

Todo chirp que sobe é o mesmo chirp, começando em outro ponto e dando a volta. Então basta guardar o da posição 0. Para mandar o símbolo `p`, lê-se a partir de:

```
lugar = (trocas − 4) × p + 4 × p² / NPOS
```

Ao chegar ao fim da tabela, volta ao começo. Isso só funciona se a tabela fechar em círculo, e ela fecha:

- soma de todos os intervalos = `NPOS × 4480` tiques, exata;
- número de trocas = `trocas × NPOS`, sempre múltiplo de 8, ou seja, voltas inteiras.

Por isso todo chirp dura exatamente o mesmo tempo, seja qual for o símbolo.

O chirp que **desce** usa a mesma tabela, lida do fim para o começo.

### 3.2 Como calcular

Cada troca é calculada direto do seu instante ideal, sem depender da anterior. A troca número `k`, contada a partir de 0, precisa cair em um tique que deixe resto `5 × (k + 1)` na divisão por 8, para valer 45°. Entre esses tiques, escolhe-se o mais perto do ideal. O erro máximo é de 4 tiques.

Cada recarga (intervalo − 1) cabe em 1 byte: o maior intervalo é de 173 tiques.

De `codigo/canal.c`:

```c
/* Cada troca e calculada direto do instante ideal, sem depender da anterior: por isso a tabela
 * fecha em circulo. A troca numero k precisa cair num tique que de resto 5 * (k + 1) na divisao
 * por 8; entre esses, escolhe o mais perto do ideal. Erro maximo: 4 tiques. */
void canal_gera(int canal, void (*recebe)(uint16_t dois_bytes))
{
    const uint32_t uma_troca = NPOS / 4 * TX_AMOSTRA;    /* 1/8 de volta, na unidade de tx.c */
    const uint32_t centro = (uint32_t)(NPOS / 4 * canal_trocas(canal));
    /* a ultima troca do chirp, contada a partir do fim: e a anterior a primeira */
    uint32_t f = centro + NPOS - 1;
    int32_t anterior = -(int32_t)((uma_troca / 2 + 4 * f) / (8 * f) * 8);
    uint32_t falta = uma_troca / 2, resto = 0;           /* fase ate a proxima troca, a partir desta amostra */
    uint32_t guardado = 0, quantas = 0;

    for (int amostra = 0; amostra < NPOS; amostra++) {
        f = centro + 2 * (uint32_t)amostra - (NPOS - 1); /* fase por tique nesta amostra */
        for (; falta < f * TX_AMOSTRA; falta += uma_troca) {
            resto = (resto + 5) & 7;
            int32_t tique = (int32_t)((falta + (12 - resto) * f) / (8 * f)) * 8 - 8 + (int32_t)resto;
            uint32_t recarga = (uint32_t)(tique - anterior - 1);
            anterior = tique;
            if (quantas++ & 1) recebe((uint16_t)(guardado | recarga << 8));
            else guardado = recarga;
        }
        falta -= f * TX_AMOSTRA;
        anterior -= TX_AMOSTRA;                          /* os tiques contam do comeco da amostra */
    }
}
```

O resultado é igual, byte a byte, ao da conta em ponto flutuante, nos 6 canais, em SF7 e SF8.

## 4. Gravar na flash

### 4.1 Onde

O programa ocupa cerca de 14 KB. Os últimos 24 KB dos 64 ficam reservados no `STM32F103C8.ld`:

| Endereço | Tamanho | Uso |
|---|---|---|
| `0x08000000` | 40 KB | programa |
| `0x0800A000` | 1 KB | ficha: marca, canal, SF e soma de conferência |
| `0x0800A400` | 23 KB | tabela do canal em uso |

### 4.2 Ordem da gravação

1. Ligar o oscilador interno (HSI). O manual de programação da flash exige isso.
2. Destrancar a flash com as duas chaves.
3. Apagar a ficha **primeiro**, depois as páginas da tabela.
4. Gravar a tabela, de 2 em 2 bytes.
5. Gravar a ficha **por último**, e trancar.
6. Calcular tudo de novo e comparar com o que ficou gravado.

Se faltar energia no meio, a ficha não existe. Ao ligar, o programa percebe e grava de novo a do canal padrão, o 2. **O canal escolhido se perde nesse caso.**

Ao ligar com a ficha certa, nada é gravado.

De `firmware/Src/tabela.c`:

```c
int tabela_grava(int canal)
{
    const uint32_t comeco = (uint32_t)_canal_flash;
    const uint32_t fim = comeco + PAGINA + (uint32_t)(canal_trocas(canal) * NPOS);

    RCC->CR |= RCC_CR_HSION;                             /* a flash grava com o relogio interno */
    while (!(RCC->CR & RCC_CR_HSIRDY)) ;
    if (FLASH->CR & FLASH_CR_LOCK) {
        FLASH->KEYR = 0x45670123u;
        FLASH->KEYR = 0xCDEF89ABu;
    }
    espera();
    for (uint32_t pagina = comeco; pagina < fim; pagina += PAGINA) apaga_pagina(pagina);

    FLASH->CR |= FLASH_CR_PG;
    proximo = comeco + PAGINA;
    canal_gera(canal, grava_par);
    uint32_t soma = soma_da_tabela(canal);
    proximo = comeco;
    grava_palavra(MARCA);
    grava_palavra((uint32_t)canal);
    grava_palavra(SF);
    grava_palavra(soma);
    FLASH->CR &= ~FLASH_CR_PG;
    FLASH->CR |= FLASH_CR_LOCK;

    /* calcula tudo de novo e compara com o que ficou gravado */
    proximo = comeco + PAGINA;
    diferentes = 0;
    canal_gera(canal, confere_par);
    return diferentes == 0 && tabela_canal() == canal;
}
```

### 4.3 Quanto demora

O datasheet dá 40 a 70 µs para cada 2 bytes e 20 a 40 ms para apagar cada página de 1 KB.

| Canal | Páginas apagadas | Tempo |
|---|---|---|
| 1 | 9 | 0,3 a 0,6 s |
| 2 | 11 | 0,4 a 0,8 s |
| 3 | 14 | 0,5 a 1,0 s |
| 4 | 19 | 0,7 a 1,4 s |
| 5 | 21 | 0,8 a 1,6 s |
| 6 | 24 | 0,9 a 1,8 s |

Calcular a tabela soma só alguns milissegundos.

### 4.4 Cuidados

- **O processador para** enquanto apaga e grava, porque o programa roda da mesma flash. As interrupções também esperam.
- Por isso, só trocar de canal com o rádio calado. `fala_se_for_hora` já garante isso. Um pacote que estiver chegando se perde.
- Depois de gravar, chamar `radio_recomeca`: o sinal guardado ficou com buracos.
- `agora_ms` atrasa durante a gravação.
- A flash aguenta 10 mil regravações. Serve para trocar de vez em quando, **não para saltar de canal a cada pacote**.
- Um depurador que apague a flash inteira apaga também a tabela. Ela é refeita ao ligar.

## 5. Transmissor

`tx.c` deixa de fazer contas: copia pedaços da tabela para a memória que o DMA lê.

```c
static void comeca_chirp(tx_t *tx)
{
    int32_t posicao = tx->posicoes[tx->chirp];
    tx->faltam = tx->trocas * NPOS;
    /* Sobe: comeca a ler onde a tabela chega nesta posicao. Sao (trocas - 4) * p + 4 * p*p / NPOS
     * trocas antes dela. Desce: a mesma tabela, do fim para o comeco. */
    tx->lugar = tx->sentidos[tx->chirp] > 0
              ? (tx->trocas - 4) * posicao + (4 * posicao * posicao + NPOS / 2) / NPOS
              : tx->faltam - 1;
}
```

Em `fala.c`:

- `tx_mem` passa de 16 para 8 bits. No DMA, sai `DMA_CCR_MSIZE_0` e fica `DMA_CCR_PSIZE_0`: ele lê 1 byte e escreve 16 bits no ARR, com zeros em cima.
- `METADE` passa de 128 para 256 intervalos. A memória usada é a mesma, e sobra mais tempo entre interrupções nos canais altos.

O DMA não pode ler direto da flash. Cada símbolo começa em um lugar diferente, e seria preciso trocar o endereço dentro de um intervalo, menos de 2 µs.

No comando `s`, o texto "de 199" do tempo de fala deixa de valer. O limite passa a ser de uns 400 µs no canal 2 e 180 no canal 6.

## 6. Receptor

O oscilador continua parado em 27,000 MHz. Cada canal chega ao PA0 na sua própria frequência, de 60 a 181 kHz, e tudo depois do FIR fica igual.

### 6.1 Levar o canal para o centro

Duas operações, escolhidas por `radio_canal()`:

| Canais | Multiplicação nas leituras | Giro por passo |
|---|---|---|
| 1, 2, 3 | 80 kHz: 45° por leitura, como hoje | −1/4, 0 ou +1/4 de volta |
| 4, 5, 6 | 160 kHz: 90° por leitura, só somas | −1/4, 0 ou +1/4 de volta |

O giro de 1/4 de volta não tem multiplicação: troca I com Q e inverte sinais.

### 6.2 Filtro de entrada

Hoje cada par I/Q vem da soma de 8 leituras. Essa soma separa mal os canais: o de 60 vaza no de 100, por exemplo. O filtro novo usa 32 leituras.

- Passa até 28 kHz de cada lado e corta pelo menos 36 dB a partir de 52 kHz.
- Os pesos de cada uma das 8 fases somam 4096. Assim o nível DC do PA0 continua se cancelando exato.
- `radio_t` ganha `emenda[]`, com as últimas 24 leituras do bloco anterior.

```c
/* Filtro de entrada: 32 pesos simetricos, em Q12. Passa ate 28 kHz de cada lado e corta 36 dB a
 * partir de 52 kHz, para um canal nao cair em cima do outro. Os pesos de cada uma das 8 fases
 * somam 4096: por isso o nivel DC do PA0 continua se cancelando exato. */
#define PESOS 32
static const int16_t pesos_q12[PESOS] = {
       -368,  -307,  -391,  -411,  -390,  -279,  -103,   220,
        651,  1103,  1645,  2197,  2700,  3121,  3403,  3593,
       3593,  3403,  3121,  2700,  2197,  1645,  1103,   651,
        220,  -103,  -279,  -390,  -411,  -391,  -307,  -368
};

/* junta as leituras que estao na mesma fase: 4 de cada, 8 fases; saida em Q12 */
static inline void soma_por_fase(const volatile uint16_t *leituras, int32_t fase[LEITURAS_POR_PASSO])
{
    DESENROLA(LEITURAS_POR_PASSO)
    for (int k = 0; k < LEITURAS_POR_PASSO; k++)
        fase[k] = pesos_q12[k]      * leituras[k]      + pesos_q12[k + 8]  * leituras[k + 8]
                + pesos_q12[k + 16] * leituras[k + 16] + pesos_q12[k + 24] * leituras[k + 24];
}

/* 32 leituras do ADC -> 1 par I/Q, com ganho 2 para aproveitar melhor os 16 bits */
static inline void leituras_para_iq(const volatile uint16_t *leituras, int faixa_160, int16_t *i, int16_t *q)
{
    int32_t fase[LEITURAS_POR_PASSO], soma_i = 0, soma_q = 0;
    soma_por_fase(leituras, fase);
    if (faixa_160) {                                     /* 160 kHz: 90 graus por leitura */
        soma_i = fase[0] - fase[2] + fase[4] - fase[6];
        soma_q = fase[3] - fase[1] + fase[7] - fase[5];
        *i = (int16_t)((soma_i + (1 << 10)) >> 11);
        *q = (int16_t)((soma_q + (1 << 10)) >> 11);
        return;
    }
    DESENROLA(MEIA_VOLTA)
    for (int k = 0; k < MEIA_VOLTA; k++) {
        /* meia volta depois, o cosseno e o seno trocam de sinal: por isso a subtracao */
        int32_t diferenca = (fase[k] - fase[k + MEIA_VOLTA]) >> 9;       /* Q12 -> Q3, para caber */
        soma_i += diferenca * cosseno_q14[k];
        soma_q -= diferenca * seno_q14[k];
    }
    *i = (int16_t)((soma_i + (1 << 15)) >> 16);          /* Q3 + Q14, menos 1 do ganho 2 */
    *q = (int16_t)((soma_q + (1 << 15)) >> 16);
}

/* leva o canal vizinho, 20 kHz ao lado, para o centro: 1/4 de volta por passo, so troca e sinal */
static inline void gira_quartos(uint32_t quartos, int16_t *i, int16_t *q)
{
    int16_t i_antes = *i, q_antes = *q;
    switch (quartos & 3) {
    case 1: *i = q_antes;           *q = (int16_t)-i_antes; break;
    case 2: *i = (int16_t)-i_antes; *q = (int16_t)-q_antes; break;
    case 3: *i = (int16_t)-q_antes; *q = i_antes;           break;
    default: break;
    }
}
```

**O filtro custa processador.** `radio_adc` passa de 7% a 9% para 27% a 37% (estimativa). Procurando sinal em SF8, o total vai a uns 57% a 79%. Cabe, mas é o primeiro número a conferir na placa.

**Ele pode ficar para depois.** Os canais funcionam sem ele, com o outro módulo mais longe (seção 8.2). Sem o filtro, use dois canais de um destes pares, que se separam bem: 1 e 2, 2 e 3, 2 e 4, 2 e 6, 1 e 5, 3 e 5, 4 e 5. Não há trio bom sem o filtro.

## 7. Combinar o canal

- Os dois lados precisam estar no **mesmo canal e no mesmo SF**. Um módulo em outro canal simplesmente não é ouvido.
- No patch, a troca é pela serial, com as teclas `1` a `6`, em cada módulo. O canal fica guardado ao desligar.
- O rádio ainda não avisa o outro lado. Se um dia isso for feito por pacote, é preciso prever o aviso perdido: por exemplo, voltar ao canal padrão depois de um tempo sem ouvir ninguém.

De `firmware/Src/main.c`:

```c
/* grava a tabela se ela nao for a deste canal, e leva o receptor junto */
static void usa_canal(int canal)
{
    if (tabela_canal() != canal && !tabela_grava(canal)) {
        serial_txt("erro ao gravar a tabela do canal\r\n");
        return;
    }
    radio_canal(&radio, canal);
    radio_recomeca(&radio);                              /* o processador ficou parado: o sinal guardado tem buracos */
    serial_item("canal ", canal, 0);
    serial_item(": ", canal_trocas(canal) * 2009, 3);
    serial_txt(" kHz acima de 27 MHz\r\n");
}
```

## 8. Resultados da simulação

SF8, 7 palavras por pacote, campo aberto, com o ruído **estimado** do projeto.

### 8.1 Pacotes perdidos, com a tabela e o filtro novo

300 pacotes por ponto:

| Distância | Canal 1 | Canal 2 | Canal 3 | Canal 4 | Canal 5 | Canal 6 |
|---|---|---|---|---|---|---|
| até 150 m | 0% | 0% | 0% | 0% | 0% | 0% |
| 175 m | 0% | 0% | 0% | 0% | 0% | 0,3% |
| 200 m | 0,3% | 0,7% | 0,3% | 1,0% | 1,7% | 2,3% |
| 215 m | 5,3% | 3,3% | 3,3% | 6,0% | 11,3% | 14,0% |
| 230 m | 19% | 19% | 19% | 21% | 26% | 34% |

O filtro também ajuda no alcance: sem ele, o canal 3 perdia 40% a 230 m. Nos canais altos o circuito amplifica um pouco menos: ganho de 265 em 80 kHz e de 214 em 160 kHz.

### 8.2 Um canal atrapalhando o outro

Quem eu quero ouvir está a 80 m. Até que distância o módulo do **outro** canal pode chegar? É o menor valor com pelo menos 19 de 20 pacotes certos.

| Quero ouvir | Outro | Sem o filtro | Com o filtro |
|---|---|---|---|
| 1 | 2 | 2 m | 2 m |
| 1 | 3 | 22 m | 2 m |
| 2 | 1 ou 3 | 2 m | 2 m |
| 3 | 1 | 35 m | 4 m |
| 3 | 2 | 4 m | 4 m |
| pior par dos 6 canais | | 80 m | 4 m |

Não foi simulado um módulo muito perto saturando o Q1 e o Q2. Isso pode piorar os casos de 2 a 4 m.

### 8.3 Processador

Estimado por contagem de instruções:

| | Antes | Depois |
|---|---|---|
| Falar, canal 2 | 37% a 52% | 2% a 4% (11% a 22% só no chirp que desce) |
| Falar, canal 6 | não cabia | 5% a 9% (25% a 50% só no chirp que desce) |
| `radio_adc` | 7% a 9% | 27% a 37% |

### 8.4 No emulador

Dois módulos com o firmware compilado, a 80 m:

- trocaram pacotes nos canais 1, 3 e 6, sem perder nenhum;
- escolher o canal que já está gravado não grava de novo;
- religar mantém o canal, sem gravar;
- com um byte da tabela estragado, ou sem a ficha, o programa grava de novo a do canal 2.

O emulador não mede o tempo real da gravação nem o do processador.

## 9. Possibilidade: oscilador variável no receptor

**Situação: só simulado. Não está no `canais.patch`.**

**Ideia.** Hoje o PA6 do receptor fica parado em 27,000 MHz. Um sinal 80 kHz **acima** e outro 80 kHz **abaixo** chegam ao PA0 na mesma frequência, e o receptor não os separa. Por isso não há canais abaixo de 27 MHz. Se o receptor deslocar o próprio PA6, pode escolher de que lado ouvir. Como os dois lados já combinam o canal, o deslocamento vai junto nessa configuração.

### 9.1 Pulo fixo

Com um intervalo só, sem misturar dois, não é preciso DMA nem conta: basta deixar outra recarga no TIM2.

```
intervalo L = 8N + 5:  oscilador = 27 MHz + 9.000.000 / L
intervalo L = 8N + 3:  oscilador = 27 MHz − 9.000.000 / L
```

Outros restos dão pulos de 90° ou 135°, com raias bem mais fortes. L = 119, por exemplo, é pulo de 135°: o receptor satura e o ganho cai para 2.

O pulo fixo **não elimina as raias**: ele as deixa paradas, a cada 72 MHz ÷ L. Dentro do Q1 elas se misturam com o oscilador e viram uma ondulação forte no PA0. Foram simulados 38 intervalos no ngspice, sem os parasitas da placa:

| L | Oscilador | Ganho perto de 160 kHz | PA0, de mínimo a máximo |
|---|---|---|---|
| parado | 27,000 MHz | 205 | 2,11 a 2,35 V |
| 53 | 27,170 MHz | 90 | 1,06 a 2,40 V |
| **61** | **27,148 MHz** | **155** | 0,88 a 2,45 V |
| 69 | 27,130 MHz | 86 | 0,73 a 2,50 V |
| 91 | 26,901 MHz | 103 | 0,51 a 2,68 V |
| 109 | 27,083 MHz | 54 | 0,05 a 2,73 V |
| 117 | 27,077 MHz | 26 | 0,04 a 2,79 V |
| 119 | 27,227 MHz | 2 | 0,04 a 2,80 V |

Intervalo curto é melhor: a ondulação fica mais rápida, e os RC do receptor a cortam mais.

### 9.2 O oscilador também vai ao ar

A antena é a mesma, e o PA6 fica ligado enquanto se ouve, com uns 1.800 µV/m a 3 m. Ele precisa ficar **dentro da faixa do PX**, que começa em 26,960 MHz. Isso elimina todos os L = 8N + 3 menores que 225, como o 91.

A saída é pôr o oscilador **acima** do canal e ouvir o lado de baixo:

```
canal = oscilador − FI        L = 61:  27,1475 − 0,1607 = 26,987 MHz
```

Nesse lado, o chirp chega invertido. Basta trocar o sinal do Q antes do giro.

### 9.3 Subtrair a ondulação

Sem mais nada, L = 61 recebe a 80 m e perde 97% a 150 m. O ADC dobra a ondulação para dentro do canal.

Mas o ADC e o TIM2 usam o mesmo relógio. Com L ímpar e sem fator 7, a ondulação se repete **exata a cada L leituras**. Então dá para guardar a média de cada um dos L lugares e subtrair:

```c
/* media[] em Q12, um valor para cada um dos L lugares; lugar vai de 0 a L-1 e recomeca */
int32_t limpa = leitura - ((media[lugar] + 2048) >> 12);
media[lugar] += ((leitura << 12) - media[lugar]) >> 10;
if (++lugar == L) lugar = 0;
```

| Oscilador | Canal | 150 m | 175 m | 200 m | 215 m |
|---|---|---|---|---|---|
| parado (canal de hoje) | 27,080 MHz | 0% | 0% | 0% | 1,5% |
| L = 61 | 26,987 MHz | 0% | 0% | 6,5% | 22,5% |
| L = 69 | 26,990 MHz | 0% | 1,5% | 25,5% | 68,5% |
| L = 69 | 26,970 MHz | 0% | 2,0% | 28,5% | 70,5% |
| L = 53 | 26,989 MHz | 0,5% | 17,5% | 81% | 99% |

Pacotes perdidos, 200 por ponto.

![Pulo fixo no oscilador do receptor](grafico_oscilador_deslocado.png)

### 9.4 Mudar o clock do processador

Uma portadora limpa, sem pulos, precisa ser uma harmônica de clock ÷ inteiro. Com o cristal de 8 MHz e clock de até 72 MHz, até a 7ª harmônica, as que caem na faixa são:

| Portadora | Como |
|---|---|
| 27,000 MHz | 3ª de 72 ÷ 8 (a de hoje) |
| 27,273 MHz | 5ª de 60 ÷ 11 |
| 27,429 MHz | 3ª de 64 ÷ 7 |
| 27,500 MHz | 5ª de 44 ÷ 8 |
| 27,692 MHz | 5ª de 72 ÷ 13 |

- **Para baixo não ajuda.** 27,000 MHz já é a mais baixa da faixa. As seguintes caem fora dela.
- **Para cima ajuda.** Com 64 MHz, o circuito de hoje, sem retocar as bobinas, teve ganho de 140 a 212 em volta de 27,429 MHz, com o PA0 limpo. A corrente na antena cai de 4,0 para 2,6 mA. Isso abriria canais entre 27,25 e 27,61 MHz.
- **O preço:** o clock muda tudo junto: ADC, largura do chirp, serial e tamanho dos pulos (1/7 de volta). Os dois módulos precisam usar o mesmo. Só o circuito foi simulado, sem passar pacotes.
- Um cristal de outro valor deslocaria tudo, mas teria de ser encomendado.

### 9.5 O que falta para usar os canais de baixo

- **Transmitir perto de 27,000 suja mais.** As raias ficam a 8 vezes o deslocamento. A 13 kHz, caem a 105 kHz, uns 17 dB abaixo, e podem atrapalhar os canais de cima.
- A tabela do transmissor precisa de 16 bits, porque os intervalos passam de 256 tiques.
- A média precisa ser reaprendida depois de cada fala. O teste começou com ela já assentada.
- A subtração deve custar uns 10% do processador. É palpite, não foi medido.
- Simular com os parasitas da placa. Eles já põem mais ondulação no PA0, e a soma pode saturar.

**Conclusão:** dá para ter um canal bom abaixo de 27 MHz (26,987), ou dois com menos alcance. Os 6 canais de cima continuam sendo o melhor começo.

## 10. Passos e testes na placa

Fazer nesta ordem, conferindo cada passo antes do próximo:

1. Montar e testar o rádio como está hoje.
2. Aplicar o patch e ficar no canal 2. Deve funcionar igual.
3. Comando `s`: ver o tempo do ADC (limite de 995 µs) e se há atrasos.
4. Apertar `2`: não deve gravar. Apertar `1`: deve demorar menos de 1 s e mostrar "canal 1".
5. Desligar e ligar: o canal deve continuar.
6. Trocar os dois módulos para o mesmo canal e conferir a recepção, do 1 ao 6.
7. Com dois pares em canais diferentes, aproximar um do outro e anotar a distância em que começa a perder.

## 11. O que falta

- Medir tudo na placa.
- Aviso de troca de canal pelo próprio rádio.
- Deixar o filtro de entrada mais leve.
- Simular a saturação com um módulo muito perto.
- Juntar com o modo de fase. Com a tabela, cada símbolo começa até meio intervalo fora do ponto ideal. É um desvio de fase fixo para cada símbolo, que o receptor teria de descontar.
- Conferir as regras da Anatel. Na Resolução 444/2006 a faixa do Rádio do Cidadão ia de 26,960 a 27,860 MHz, mas ela aparece como revogada. Vale a norma atual.
