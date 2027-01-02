# Rádio chirp de 27 MHz com STM32

Rádio digital parecido com o LoRa, feito com uma Blue Pill (STM32F103C8), dois transistores BC546 e uma antena telescópica de 30 cm. O mesmo módulo fala e ouve, um de cada vez (half duplex). É um projeto de estudo e hobby, pensado para carrinho ou barco de controle remoto.

> **Situação:** circuito desenhado e simulado; programa pronto, testado só no PC e em emulador. **Nada foi montado em bancada ainda.**

**Neste arquivo:** [Como funciona](#como-funciona) · [Circuito](#circuito) · [Peças](#peças-por-módulo) · [Placa](#placa) · [Gravar a Blue Pill](#gravar-a-blue-pill) · [Testar no PC](#testar-no-pc) · [Alcance simulado](#alcance-simulado) · [Pastas](#pastas) · [O que falta](#o-que-falta)

## Como funciona

Um **chirp** é um apito que sobe de frequência. Todos os chirps varrem a mesma faixa de 16 kHz em 15,93 ms; o que muda é a altura em que cada um começa. São 256 alturas possíveis, e por isso cada chirp leva 8 bits. Como o receptor soma o apito inteiro, ele encontra o sinal mesmo no meio do ruído.

Uma mensagem completa, com 4 palavras de 8 bits (simulação):

![Espectrograma de um pacote: preâmbulo, tamanho, 4 palavras, CRC e correção](graficos/espectrograma_pacote.png)

1. **Enviado:** dois chirps que sobem e um que desce (preâmbulo), o tamanho três vezes, as palavras, dois chirps de CRC e quatro de correção. Ao chegar ao topo da faixa, o chirp volta para baixo e continua.
2. **Recebido a 80 m:** o mesmo pacote no meio do ruído.
3. **I e Q:** o sinal já filtrado, como o programa o usa.
4. **Lido:** multiplicado pelo chirp inverso, cada chirp vira um tom parado, e a FFT mostra em que posição ele começou. Essa posição já é o valor. Só as cópias do tamanho vão deslocadas (aqui 4, 89 e 174): assim, dois chirps iguais seguidos são sempre um preâmbulo.

| Item | Valor |
|---|---|
| Centro do canal | 27,080357 MHz |
| Largura do chirp | 16,07 kHz |
| Modulação | SF8: 8 bits por chirp de 15,93 ms, ou 502 bits/s durante os dados |
| Pacote | até 255 palavras de 8 bits; com 7 palavras dura 0,3 s, com 255 dura 4,3 s |
| Erros | Reed-Solomon, como no QR Code: conserta até 2 chirps por bloco (o pacote grande vai em 2 blocos). Depois, um CRC de 16 bits confere tudo |
| Leitura | ADC de 12 bits, 642.857 leituras por segundo |

Também dá para compilar em **SF7**, com `-DSF=7` ou mudando `SF` em `codigo/pacote.h`: fica mais rápido (879 bits/s) e alcança menos, com palavras de 7 bits e até 127 por pacote. Os dois módulos precisam usar o mesmo SF.

## Circuito

O circuito inteiro trabalha com **3,3 V**, tirados da própria Blue Pill.

![Esquema](esquemas/esquema.png)

- O pino **PA6** gera 9 MHz, e o circuito usa a 3ª harmônica, em 27 MHz.
- **Falando**, a fase do PA6 muda e forma o chirp.
- **Ouvindo**, o PA6 fica parado em 9 MHz e serve de oscilador. O Q1 mistura esses 27 MHz com o sinal da antena, e o resultado chega em 80 kHz ao pino **PA0**, lido pelo ADC.
- O **LED de sinal** (parte 2 do esquema) é opcional. Sem ele o rádio funciona igual.

## Peças por módulo

Monte dois módulos iguais. Todas as peças são de furo passante.

| Peça | Quantidade |
|---|---|
| Blue Pill (STM32F103C8) | 1 |
| Transistor BC546, com hFE de 200 ou mais | 2 |
| Resistores | 100 Ω ×2, 2,2 kΩ ×2, 100 kΩ ×1, 220 kΩ ×1 |
| Capacitores | 150 pF ×1 (NP0/C0G), 330 pF ×2, 10 nF ×3, 100 nF ×2, 100 µF ×1 |
| L1, 0,22 µH | 5 voltas de fio rígido em 8 mm |
| L2, cerca de 15 µH | começar com 36 voltas em tubo de 25 mm e ir tirando |
| Antena telescópica | 1, de 30 cm |
| Terra da antena | 4 fios de 10 cm, ou o cabo USB na base |

Só para o LED opcional, some: BC546 ×2, 47 Ω, 2,2 kΩ, 100 kΩ, 330 pF, 10 nF ×2, 1N4148 e um LED vermelho.

**Cuidados na montagem**

- Meça o resistor de 100 Ω do PA6 antes de ligar. Em curto, o pino pode queimar.
- O ponto entre a L2 e a antena é o mais sensível do circuito: na simulação, só 0,5 pF a mais ao terra derruba o ganho de 293 para 36 vezes. Monte a L2 no ar, longe da placa e do terra, e ajuste-a já no lugar final.
- Trave as bobinas com epóxi. O ajuste fino se faz no comprimento da antena.

## Placa

Placa furada de ilhas separadas, com a Blue Pill fora dela. A borda de baixo tem uma barra de 20 pinos na mesma ordem da fileira da Blue Pill que tem o PA0; só PA0, PA6, 3.3 e os dois G são usados. Leve os 5 fios juntos, como fita, na ordem PA6, G, 3.3, G, PA0: isso reduz a ondulação que o PA6 põe no PA0. O projeto do KiCad 6 está em `placa/kicad/radio27.kicad_pro`.

![Lado das peças](placa/lado_pecas.png)

![Lado da solda](placa/lado_solda.png)

## Gravar a Blue Pill

O projeto do STM32CubeIDE está em `firmware/`. Baixe o repositório inteiro, porque ele usa os arquivos de `codigo/`.

1. No CubeIDE: **File > Import > General > Existing Projects into Workspace**, escolha a pasta `firmware` e deixe **Copy projects into workspace** desmarcado.
2. **Project > Build Project**.
3. Ligue o ST-Link (SWDIO, SWCLK, GND e 3.3) e use **Run > Run As > STM32 C/C++ Application**. O arquivo gravado é `Debug/radio27.elf`.
4. Grave o **mesmo** programa nas duas Blue Pills.

Cada módulo responde meio segundo depois de ouvir o outro. Sem ouvir ninguém, fala a cada 1 a 1,5 s. O LED da Blue Pill pisca a cada pacote recebido. Se piscar rápido sem parar, o cristal de 8 MHz não funcionou.

Para ver os detalhes, ligue um adaptador USB-serial de **3,3 V** a 115200: PA9 no RX dele, PA10 no TX e GND no GND. Comandos: `a` liga ou desliga a fala automática, `e` fala um pacote, `g` fala um pacote de 255 palavras, `m` mede a tensão no PA0, `s` mostra o estado, `h` mostra a ajuda.

Um clone da Blue Pill que testamos só tinha um ADC, em vez de dois. Não há problema: o programa usa só um.

## Testar no PC

O receptor do PC é o mesmo código da Blue Pill. Só precisa do gcc:

```sh
cd codigo
gcc -std=c99 -O2 -o receptor exemplo_pc.c radio.c pacote.c reed_solomon.c
./receptor amostras_80m.bin
```

Deve aparecer um pacote com o dado 40.

Para refazer o espectrograma com outras palavras, de 0 a 255, é preciso Python com numpy, scipy e matplotlib, além do gcc:

```sh
cd simulacoes
python espectrograma.py 20 80 170 240
```

As outras simulações estão explicadas no [CONTEXTO.md](CONTEXTO.md). As do circuito usam o ngspice que vem com o KiCad 6.

## Alcance simulado

Campo aberto, com ruído de nível estimado. **São resultados de simulação, não medidas.** Dentro de casa o alcance será menor.

Pacotes perdidos no SF8. Entre parênteses, quantos se perderiam sem consertar nenhum chirp (conta também os erros nos próprios chirps de correção, então exagera um pouco o ganho no pacote pequeno):

| Distância, campo aberto | 7 palavras (2.000 pacotes por ponto) | 255 palavras (300 por ponto) |
|---|---|---|
| até 150 m | 0% (0%) | 0% (0,7%) |
| 175 m | 0,05% (0,05%) | 1% (3,7%) |
| 200 m | 1% (1,4%) | 2,7% (9,3%) |
| 215 m | 4,7% (7,2%) | 14% (43%) |
| 230 m | 19% (32%) | 60% (97%) |
| 250 m | 53% (83%) | 100% (100%) |

No SF7, com 7 palavras e correção, a perda é de 2% a 175 m e 27% a 200 m.

![Pacotes perdidos por distância](graficos/alcance.png)

## Pastas

| Pasta | O que tem |
|---|---|
| `codigo/` | O rádio em C, igual no PC e na Blue Pill: pacote (`pacote.c`), correção de erros (`reed_solomon.c`), receptor (`radio.c`) e transmissor (`tx.c`) |
| `firmware/` | Projeto do STM32CubeIDE e o teste em emulador |
| `esquemas/` | Esquema atual e o script que o desenha |
| `placa/` | Mapa da placa (`mapa.py`), desenhos e arquivos do KiCad |
| `simulacoes/` | Simulações em Python e ngspice |
| `graficos/` | Resultados das simulações |
| `ideias/` | Ideias estudadas que ainda não estão no código, como o [modo de fase](ideias/modo_de_fase.md) |
| `historico/` | Versões antigas, de 5 V. Não usar para montar |

Para entender o código, comece por `codigo/pacote.c`, siga para `firmware/Src/main.c` e depois `codigo/radio.c`. Todos os detalhes e decisões do projeto estão no [CONTEXTO.md](CONTEXTO.md).

## O que falta

- [x] Parte da Blue Pill: relógio a 72 MHz, ADC com DMA no PA0 e TIM3 no PA6 (testada em emulador)
- [x] Transmissor em C (testado em simulação)
- [ ] Descartar os picos das faíscas do motor
- [ ] Parar o motor quando o sinal sumir (failsafe)
- [ ] Protocolo em C para vários módulos se revezarem (token, descrito no `CONTEXTO.md`)
- [ ] Montar e medir em bancada

## Aviso

Confira as regras da Anatel, ou do seu país, antes de transmitir.

## Licença

[MIT](LICENSE). Os arquivos de `firmware/CMSIS/` são da ARM e da ST, sob a licença Apache 2.0.
