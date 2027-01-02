# Modo de fase: bits extras na fase do chirp

**Situação: ideia futura. Não está no código principal e não precisa estar.**
Testado só em simulação, em cima do `radio.c` atual (SF7). Nada foi testado na placa.

## 1. O que é

Hoje cada chirp carrega 7 bits, pela **posição** do pico da FFT. O pico também tem uma **fase**, que o receptor calcula e joga fora. O modo de fase usa essa fase para levar mais 1 ou 2 bits por chirp, sem gastar mais tempo no ar.

Seria um parâmetro do rádio, igual ao SF, configurado do mesmo jeito nos dois lados:

| `BITS_DE_FASE` | Fases usadas | Bits por chirp | Velocidade nos dados |
|---|---|---|---|
| 0 (padrão) | nenhuma | 7 | 879 bit/s |
| 1 | 0° e 180° | 8 | 1005 bit/s (+14%) |
| 2 | 0°, 90°, 180° e 270° | 9 | 1130 bit/s (+29%) |

**Vale a pena quando** a distância sobra e falta velocidade. Para ir mais longe, o caminho é aumentar o SF.

## 2. De onde vem a fase

Variáveis:

- `N` = posições do chirp (128 no SF7)
- `n` = número da amostra dentro do chirp, de 0 a N − 1
- `s` = símbolo enviado, de 0 a N − 1
- `θ` = fase que o transmissor somou ao chirp inteiro
- `φ` = diferença de fase entre os dois rádios naquele momento
- `f` = diferença entre os cristais, em posições da FFT
- `A` = amplitude do sinal

O chirp recebido, já alinhado e com `f` corrigido, é:

```
r(n) = A · e^{j(θ + φ)} · e^{j2π(n²/(2N) − n/2)} · e^{j2π·s·n/N}
```

`radio_janela` multiplica pelo conjugado do chirp, e o termo do meio some:

```
x(n) = A · e^{j(θ + φ)} · e^{j2π·s·n/N}
```

A FFT soma as N amostras. Na posição `s`, todas apontam para o mesmo lado:

```
X(s) = N · A · e^{j(θ + φ)}
```

O **tamanho** de `X(s)` é a altura do pico, e o **ângulo** é `θ + φ`. Esse número já existe: depois de `mede_chirp`, ele está em `radio->janela_i[posicao]` e `radio->janela_q[posicao]`. Não precisa de outra FFT.

O ângulo não depende de `s`. O chirp deslocado também fecha um número inteiro de voltas.

## 3. Por que comparar com o chirp anterior

`φ` é desconhecido: cada rádio ligou num instante diferente. Mas ele quase não muda de um chirp para o outro. Chamando de `X₁` o pico anterior e de `X₂` o atual:

```
X₂ · conj(X₁) = |X₂| · |X₁| · e^{j(θ₂ − θ₁ + φ₂ − φ₁)}
```

Se `φ₂ = φ₁`, sobra só `θ₂ − θ₁`. Por isso o bit vai na **mudança** de fase, e não na fase em si. É a modulação diferencial (DPSK). Um chirp lido errado estraga no máximo duas comparações, e depois o receptor volta sozinho.

## 4. O que faz `φ` mudar, e precisa ser descontado

### 4.1 Diferença dos cristais

A frequência é a velocidade da fase. Uma diferença de `f` posições faz a fase andar `f` voltas por chirp:

```
φ₂ − φ₁ = 2π · f · (tempo entre as janelas / tempo de um chirp)
```

`correcao_q16` guarda `f`. Ela tira o giro **dentro** da janela, mas em `radio_janela` a variável `giro` recomeça em zero a cada janela. O giro **entre** janelas continua lá e precisa ser descontado.

É aqui que a fase é mais exigente que a posição:

| Erro em `f` | Efeito na posição | Efeito na fase |
|---|---|---|
| 0,01 posição | nenhum | 3,6° por chirp |
| 0,1 posição | nenhum | 36° por chirp |
| 0,125 posição | nenhum | 45° por chirp: limite com 2 bits |
| 0,25 posição | quase nenhum | 90° por chirp: limite com 1 bit |

### 4.2 Início da janela

A janela começa num passo inteiro, mas o chirp começa num ponto quebrado. `janela_adiante_q8` já calcula essa sobra. No início do chirp, a frequência é de −1/2 volta por amostra. Logo, se a janela começa `d` amostras adiante:

```
fase medida = fase certa − d/2 volta
```

Entre duas janelas, desconta-se a diferença: `−(d₂ − d₁)/2` volta. A posição do símbolo não entra na conta: com a correção feita por `le_dados`, o que resta é muito pequeno.

## 5. Mudança no transmissor

A fase soma: cada chirp de dados começa com a fase do anterior mais o salto do símbolo novo.

| Salto | Símbolo (1 bit) | Símbolo (2 bits) | Oitavos de volta em 27 MHz |
|---|---|---|---|
| 0° | 0 | 0 | 0 |
| 90° | – | 1 | 2 |
| 180° | 1 | 3 | 4 |
| 270° | – | 2 | 6 |

Com 2 bits, a ordem é 0, 1, 3, 2 (código Gray): confundir duas fases vizinhas erra só 1 bit.

O timer já muda a fase de 45 em 45 graus (um ciclo de 5 em vez de 8 = +45° em 27 MHz). Então os saltos de 90° e 180° caem exatos:

```c
/* fase_extra: em oitavos de volta. Zera no comeco do pacote. */
static const uint8_t oitavos[4] = { 0, 2, 6, 4 };      /* 2 bits: simbolos 0, 1, 2, 3 */

fase_extra = (fase_extra + oitavos[simbolo_de_fase]) & 7;
/* somar fase_extra a fase do chirp inteiro, antes de decidir os ciclos curtos */
```

Com 1 bit, use `simbolo ? 4 : 0`.

Duas regras:

- O preâmbulo e os 3 símbolos de tamanho vão **sempre sem salto**. O receptor usa os símbolos de tamanho como treino.
- PA6 não pode parar nem reiniciar entre os chirps do pacote, senão a fase se perde.

## 6. Mudança no receptor

### 6.1 `radio.h`

```c
#ifndef BITS_DE_FASE
#define BITS_DE_FASE 0          /* 0, 1 ou 2; igual nos dois radios */
#endif
```

Campos novos em `radio_t`, dentro de `#if BITS_DE_FASE`:

```c
int32_t  pico_i, pico_q;        /* pico do chirp anterior */
int32_t  adiante_anterior_q8;   /* janela_adiante_q8 do chirp anterior */
uint32_t janela_anterior;       /* passo em que a janela anterior comecou */
uint8_t  fases[/* mesmo tamanho de quadro[] */];
```

### 6.2 Função nova em `radio.c`, antes de `le_dados`

Ela faz três coisas: desconta os giros da seção 4, decide o símbolo e usa a sobra de ângulo para corrigir a frequência.

```c
#if BITS_DE_FASE
/* Fase do pico em relacao ao chirp anterior -> 1 ou 2 bits.
 * Chamar logo depois de mede_chirp, antes de mudar correcao_q16. */
static int le_fase(radio_t *radio, uint32_t inicio_janela, int posicao)
{
    int32_t pico_i = radio->janela_i[posicao] >> 4, pico_q = radio->janela_q[posicao] >> 4;
    int32_t adiante_q8 = janela_adiante_q8(radio, inicio_janela);

    /* quanto a fase andou sozinha desde a janela anterior (uma volta = 2^32):
     *   cristais: cada posicao de desvio da 1 volta por chirp
     *   janela:   o chirp comeca em -NPOS/2, entao cada amostra de atraso da menos meia volta */
    int64_t passos = (int32_t)(inicio_janela - radio->janela_anterior);
    uint32_t dos_cristais = (uint32_t)((int64_t)radio->correcao_q16 * passos * 65536 / PASSOS_POR_CHIRP);
    uint32_t da_janela = (uint32_t)(-(int64_t)(adiante_q8 - radio->adiante_anterior_q8) * (1 << 23) / PASSOS_POR_AMOSTRA);
    uint32_t angulo = dos_cristais + da_janela;

    int32_t i = pico_i, q = pico_q;
    gira_para_tras(&i, &q, cosseno(angulo + MEIA_CASA), seno(angulo + MEIA_CASA));

    /* pico atual vezes o conjugado do anterior: o angulo do resultado e a diferenca das fases */
    int64_t real = (int64_t)i * radio->pico_i + (int64_t)q * radio->pico_q;
    int64_t imag = (int64_t)q * radio->pico_i - (int64_t)i * radio->pico_q;
    radio->pico_i = pico_i;
    radio->pico_q = pico_q;
    radio->janela_anterior = inicio_janela;
    radio->adiante_anterior_q8 = adiante_q8;
    /* decide o simbolo de fase e gira (real, imag) de volta para perto de zero grau.
     * No campo de tamanho a fase transmitida e sempre zero: serve de treino. */
    int simbolo = 0;
    int treino = radio->simbolos_lidos < N_TAMANHO;
    if (!treino) {
#if BITS_DE_FASE == 2
        int64_t tam_real = real < 0 ? -real : real, tam_imag = imag < 0 ? -imag : imag;
        if (tam_imag > tam_real) {                       /* 90 ou 270 graus */
            int64_t antes = real;
            simbolo = imag > 0 ? 1 : 2;                  /* codigo Gray: 0, 1, 3, 2 */
            real = imag > 0 ? imag : -imag;
            imag = simbolo == 1 ? -antes : antes;
        } else
#endif
        if (real < 0) {                                  /* 180 graus */
            simbolo = (1 << BITS_DE_FASE) - 1;
            real = -real;
            imag = -imag;
        }
    }

    /* o que sobrou e erro de frequencia: 1 volta por chirp = 1 posicao; 10430 = 65536 / (2 pi) */
    int32_t erro_q16 = 0;
    if (radio->simbolos_lidos > 0) {
        int64_t limite = 10430;
        int64_t erro = real > 0 ? imag * 10430 / real : (imag > 0 ? limite : -limite);
        erro_q16 = (int32_t)(erro > limite ? limite : erro < -limite ? -limite : erro);
    }
    radio->correcao_q16 += treino ? erro_q16 / 2 : erro_q16 / 4;
    return simbolo;
}
#endif
```

### 6.3 Em `le_dados`

Trocar a linha do rastreio:

```c
#if BITS_DE_FASE
    radio->fases[radio->simbolos_lidos] = (uint8_t)le_fase(radio, inicio_janela, pico.posicao);
#else
    radio->correcao_q16 += fracao_do_pico_q16(radio, pico.posicao) / 4;
#endif
```

`le_fase` precisa vir **depois** de `mede_chirp` e **antes** de `simbolos_lidos` aumentar.

### 6.4 Por que trocar o rastreio

Na primeira tentativa mantive o rastreio atual, por `fracao_do_pico_q16`. Sobrou um giro de até 36° por chirp, mesmo com sinal forte: aceitável com 1 bit, perigoso com 2, cujo limite é 45°. Com a correção feita pela própria fase, a sobra caiu para cerca de 3°.

### 6.5 Pacote

Falta decidir como juntar os bits no `pacote.c`. O importante:

- **O CRC tem que cobrir os bits de fase.** Hoje ele só cobre os 7 bits de posição.
- A correção de erros também só conhece a posição. Um erro de fase quase sempre vem com a posição certa, então ela não o conserta.
- O mais simples é mandar o CRC só nos bits de posição, calculado sobre a mensagem inteira.

## 7. Resultados da simulação

Pacotes de 16 símbolos, cristais com até ±20 ppm cada, transmissor em degraus de 45°, 600 pacotes por caso. "Perfeito" = todas as posições e todas as fases certas, **sem** a correção de erros.

| Distância | Sem fase | 1 bit | 2 bits |
|---|---|---|---|
| 30 m | 100% | 100% | 100% |
| 150 m | 99,8% | 99,8% | 99,5% |
| 175 m | 96,8% | 96,2% | 93,0% |
| 200 m * | 65,8% | 60,2% | 46,5% |

\* A linha de 200 m foi simulada com fase contínua no transmissor, sem os degraus.

- **1 bit** quase não custa alcance. A diferença para "sem fase" está perto da variação do próprio teste.
- **2 bits** começam a perder antes: a 175 m, cerca de 1% das fases saiu errada.
- Com `BITS_DE_FASE = 0`, o resultado foi igual ao do `radio.c` original em 300 de 300 sinais.
- Flash de `radio.c` com `-O2`: 3568 bytes sem fase, 4184 com 1 bit e 4276 com 2 bits.
- Não há FFT a mais. O custo por chirp é de algumas multiplicações e uma divisão de 64 bits. Não medi os ciclos.

## 8. O que a simulação não cobre

- Ruído de fase real dos cristais, do PLL e do PA6.
- Alguém passando perto da antena ou reflexões que mudam durante o pacote: alteram a fase de verdade.
- Faísca de motor: um chirp estragado pode errar duas fases.
- SF8. As contas usam `NPOS` e `PASSOS_POR_CHIRP`, mas só rodei SF7.

## 9. Ordem para implementar

1. Fazer o rádio atual funcionar na placa, sem fase.
2. Ainda sem mudar o transmissor, compilar o receptor com 1 bit e imprimir as fases. Todas devem dar 0. Anotar também `erro_q16`: 1° equivale a cerca de 182. Se a sobra variar mais de 20° com sinal forte, **parar aqui**: o problema é o ruído de fase da placa.
3. Transmitir uma sequência conhecida de saltos e conferir.
4. Colocar os bits no pacote, cobertos pelo CRC.
5. Testar com 2 bits.
6. Repetir os testes com `BITS_DE_FASE = 0` e confirmar que nada mudou.

## 10. Alternativa: fase absoluta

Em vez de comparar com o chirp anterior, o receptor pode aprender a fase no preâmbulo e acompanhá-la até o fim. O ruído de uma referência média é menor que o de um único chirp, então isso ajudaria os 2 bits a irem mais longe. Em troca, um único escorregão de fase estraga o resto do pacote. Não simulei esta opção. Começar pela diferencial é mais seguro.
