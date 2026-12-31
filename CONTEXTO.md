# Rádio de 27 MHz com chirp: contexto completo do projeto

Atualizado em 31/12/2026: o circuito agora trabalha só com 3,3 V. Este arquivo resume o projeto inteiro. Para continuar em outro chat (ou com outra IA), anexe este arquivo e o que mais precisar da pasta.

**Situação:** circuito desenhado e simulado, receptor em C pronto e testado no PC. **Nada foi montado em bancada ainda.**

## 1. Objetivo e preferências

- Projeto de estudo e hobby do Victor: um rádio digital próprio, parecido com o LoRa, em 27 MHz, para carrinho, barco ou avião (não quadricóptero).
- Barato, com o mínimo de peças, componentes de furo passante (PTH), valores exatos em vez de associações.
- Sem sintonia por deformar bobinas: o circuito precisa aguentar vibração.
- Duas ou mais unidades iguais, half duplex, **uma antena telescópica de rádio de 30 cm** em cada uma.
- Processamento em microcontrolador, não em FPGA.
- Explicações em português, simples. Diagramas com fundo branco. Simulações sempre com os gráficos, incluindo I e Q.
- Já tem: Blue Pill (STM32F103C8), centenas de BC546, placa de fenolite, cabo de rede, osciloscópio Hantek 6022 (confiável até uns 500 kHz), FPGA Spartan-6.

## 2. Circuito atual (`esquemas/esquema.png`)

**Alimentação única de 3,3 V**, tirada do pino 3V3 da Blue Pill. As versões antigas, de 5 V, estão em `historico/`.

**Parte de rádio**
- PA6 (onda quadrada de 9 MHz; usa-se a 3ª harmônica, 27 MHz) → 100 Ω → 10 nF → **nó comum**.
- No nó comum: L1 em série com 10 nF ao terra; 150 pF ao terra; L2 em série com a antena; base do Q1.
- Q1: emissor no terra, coletor com 2,2 kΩ a +3,3 V filtrado e 330 pF ao terra. Polarização: 100 kΩ (R2) do coletor ao encontro de L1 com o 10 nF.
- 10 nF → base do Q2: emissor no terra, 220 kΩ coletor-base, 2,2 kΩ a 3,3 V, 330 pF ao terra. O coletor vai ao PA0.

**LED de sinal, opcional e analógico**
- PA0 → 10 nF → Q3 (100 kΩ coletor-base, 2,2 kΩ a 3,3 V, 330 pF) → 10 nF → 1N4148 ao terra (ânodo no terra) e base do Q4. Emissor do Q4 com 47 Ω ao terra, LED vermelho entre 3,3 V e o coletor. Começa a acender com uns 60 mV no PA0, ou seja, só com o outro módulo perto.

**Alimentação:** 3,3 V, com 100 nF → 100 Ω → +3,3 V filtrado, com 100 nF e 100 µF.

**Como funciona:** o PA6 fica sempre ligado. Falando, a fase dos 9 MHz muda e forma o chirp. Ouvindo, os 9 MHz ficam parados e servem de oscilador do receptor. O Q1 é o misturador.

**Bobinas (núcleo de ar, fio rígido do cabo de rede):**
- L1: 0,22 µH, 5 voltas em 8 mm.
- L2: cerca de 15 µH, começar com 36 voltas em tubo de 25 mm e ir tirando.
- Enrolar sobre fôrma plástica e travar com epóxi. O ajuste fino é o comprimento da antena.

**Peças por módulo:** resistores 47 Ω ×1, 100 Ω ×2, 2,2 kΩ ×3, 100 kΩ ×2, 220 kΩ ×1; capacitores 150 pF ×1 (NP0/C0G), 330 pF ×3, 10 nF ×5, 100 nF ×2, 100 µF ×1; 1N4148 ×1 (ou BC546 como diodo); LED ×1; BC546 ×4; antena telescópica ×1. Para dois módulos, dobrar. Sem o LED de sinal saem: 47 Ω, 2,2 kΩ ×1, 100 kΩ ×1, 330 pF ×1, 10 nF ×2, o 1N4148, o LED e 2 BC546.

**Cuidados**
- Q1 e Q2 com hFE de 200 ou mais (com 200 o ganho simulado cai uns 7% a 14%; abaixo disso não foi simulado em 3,3 V).
- Conferir com o multímetro os 100 Ω do PA6 antes de ligar: em curto, o pino pode queimar.
- O terra é a outra metade da antena: quatro fios de 10 cm no carrinho, ou o cabo USB na base.
- Proteção contra estática na antena, sugerida e ainda **fora do desenho**: um BC546 como diodo na base do Q1 (base e coletor no terra, emissor no fio).
- A junção de L2 com a antena é o ponto mais sensível: 0,5 pF a mais ao terra derruba o ganho de 265 para 39 vezes; 1 pF, para 19; 2 pF, para 10. Montar L2 no ar, longe da placa e do terra, e ajustar já no lugar final.
- 100 nF nos terminais do motor. O código ainda não descarta os picos das faíscas.

## 3. Sinal

| Item | Valor |
|---|---|
| ADC | 9 MHz ÷ 14 = 642.857 amostras/s, 12 bits, PA0 |
| Oscilador / centro do canal | 27,000 MHz / 27,080357 MHz |
| Centro do sinal no PA0 | 80,357 kHz (ADC ÷ 8). Era 84 kHz antes do código em C |
| Largura do chirp | 16,07 kHz (ADC ÷ 40) |
| SF7 | 128 posições de 125,6 Hz, 7 bits por chirp |
| Duração do chirp | 7,96 ms |

- SF maior: cerca de 3 dB por degrau, com o dobro do tempo.
- Banda larga (125 kHz) e SF8 foram cogitados para velocidade, só em bancada, porque passam do limite da Anatel com antena.

**Transmissor (como simulado, falta escrever para a placa):** o TIM3 gera ciclos de 8 tiques a 72 MHz. Um ciclo de 5 tiques adianta a fase em 45° em 27 MHz. A troca de fase deve ser **regular, sem sorteio**: a versão sorteada deixava o receptor surdo durante a própria fala.

## 4. Receptor em C (`codigo/`)

C99, só inteiros, sem biblioteca nem malloc. O mesmo arquivo compila no PC e no Cortex-M3.

1. `radio_adc` (interrupção do DMA): 8 amostras viram um I e um Q; elimina o nível contínuo. Guarda 2048 pontos em memória circular.
2. `radio_janela`: FIR de 45 pontos (Remez), com a conversão para volts embutida, saída em Q16; chirp inverso; correção dos cristais.
3. `fft128`: 32 bits, sem estouro.
4. `radio_processa`: estados BUSCA, CONFIRMA e DADOS, com rastreio da fração pela FFT.
5. `pacote_monta`: monta os chirps a transmitir.

**Pacote:** sobe | sobe | desce | tamanho | dados (até 24 símbolos de 7 bits) | CRC de 14 bits em 2 símbolos. Código Gray em tudo depois do preâmbulo.

**Uso na Blue Pill (estimado em emulador, sem o atraso da flash):** 47% do processador procurando, 26% recebendo; 9,5 KB dos 20 KB de RAM; 4,5 KB dos 64 KB de flash.

Teste no PC:

    gcc -std=c99 -O2 -o receptor exemplo_pc.c radio.c
    ./receptor amostras_80m.bin      # deve mostrar um pacote com o dado 40

## 5. Resultados das simulações, com 3,3 V

| Distância, campo aberto | Pacotes perdidos (2.000 por ponto) |
|---|---|
| até 150 m | 0,1% ou menos |
| 175 m | 2% (limite prático) |
| 185 m | 8% |
| 200 m | 36% |
| 225 m | 90% |

Gráfico: `graficos/alcance.png`.

- **Ganho do receptor:** 268 vezes sem a placa e 265 com ela (hFE 300). Com os parasitas estimados pela metade ou em dobro, 340 e 234.
- **hFE 200:** 231 vezes sem a placa e 248 com ela.
- **Junção de L2 com a antena:** 0,5 pF a mais ao terra derruba o ganho de 265 para 39 vezes; 1 pF, para 19; 2 pF, para 10. Ajustando L2 de novo com 2 pF, volta a 158 (`graficos/simulacao_placa.png`).
- **Corrente em 27 MHz na antena:** 4,0 mA sem a placa e 3,7 mA com ela. É a mesma de antes, porque quem alimenta a antena é o PA6. Por isso o campo não foi recalculado: a 3 m, cerca de 1.800 µV/m no canal e até 234 fora dele. Limites usados: 10.000 e 500 (Ato Anatel 14448/2017, lido só em trechos).
- **Oscilação:** nenhuma com o PA6 parado, nem com os parasitas em dobro.
- **Pacote inteiro atravessando o circuito (ngspice) e lido pelo código C:** 50 de 50 certos a 30 m e 50 de 50 a 80 m, sem os parasitas da placa (`graficos/pacote_80m.png`).
- **Tempo para voltar a ouvir depois de falar:** 0,9 ms (`graficos/fala_ouve.png`).

As simulações de placa usam parasitas **estimados**, e a fonte de 3,3 V foi considerada limpa. O ruído que o processador põe nos 3,3 V só aparece na bancada.

**De onde vêm os números:** circuito no ngspice; antenas e chão no NEC2; ruído branco com nível **estimado**. O NEC2 não inclui paredes, móveis nem o ruído do lugar. Dentro de casa o alcance será menor; o palpite cauteloso era de 45 a 60 m.

## 6. Protocolo combinado (token ring sem chefe)

Simulado em Python (`historico/simulacoes/disc/tok.py`), **ainda não escrito em C**.

1. Quem tem o token fala e passa para o próximo. Toda mensagem tem preâmbulo.
2. Silêncio de 2 chirps depois de cada fala.
3. **Entrada:** o novato escuta, entende um pacote inteiro e manda "join" para quem acabou de ouvir, com um id próprio de 16 bits. Na volta seguinte, esse módulo passa o token para ele, o que já é a confirmação. Ele entra logo depois de quem ouviu.
4. Quem fala avisa quando há janela de entrada, e os outros esperam. A janela é **sorteada** a cada fala (12% nas simulações).
5. O id é sorteado misturando o número de série do STM32 e o ruído do ADC. No dia a dia usa-se um apelido de 3 bits.
6. Cada pacote leva a marca de **quem já falou nesta volta**. Passa-se para alguém que se ouve e que ainda não falou; se não houver, devolve-se a quem passou (**reflexão**).
7. Contador crescente para descartar token duplicado.
8. Próximo mudo: se todos se ouvem, espera de uns 4 chirps. Se alguém não ouve outro, uns 300 ms, senão surgem dois tokens.
9. Colisão: aparece como dois picos na antena de quem ouve. Quem ia receber o token avisa. Silêncio também conta como falha. Quem fala não consegue detectar a colisão, a não ser a uns 2 m.
10. Em simplex ou controle, cada pacote leva o estado completo, e comando perdido não é reenviado: manda-se o mais novo.

| Formação | Volta | Maior tempo sem falar |
|---|---|---|
| 2, 3 ou 4 módulos que se ouvem | 176, 264 ou 352 ms | 0,8 a 1,3 s |
| 3, com um no meio | 312 ms | 3,9 s |
| 4 em fila | 352 ms | 21 s, **não resolvido** |

## 7. Placa de ilhas (`placa/`)

- Placa furada de ilhas separadas, 24 × 18 furos de 2,54 mm, com as ligações por fio só no lado da solda. A Blue Pill fica fora da placa, e o canto do LED de sinal está só reservado.
- `mapa.py` é a fonte de tudo: posições, redes e a conferência com o esquema. Ele gera `lado_pecas.png` e `lado_solda.png`.
- Fios até a Blue Pill: PA6 no N7 com terra no N8; 3V3 no A23 com terra no A24; PA0 no G23 com terra no H23. L2 sai do E5.
- `gera_kicad.py` gera `kicad/radio27.kicad_pcb` a partir do mapa e **apaga** o que tiver sido editado à mão no KiCad. `confere_kicad.py` confere as ligações.
- Conferência no KiCad: nenhuma ligação faltando, nenhum curto. Sobram 15 avisos de peças próximas, a conferir com as peças na mão, e avisos de texto sobreposto.

## 8. O que falta

1. Parte da Blue Pill: ADC a 9 MHz com DMA circular no PA0, TIM3 no PA6, relógio a 72 MHz.
2. Transmissor em C comandando a fase do PA6.
3. Protocolo do token em C.
4. Descartar picos das faíscas do motor.
5. Montar e medir: ruído do próprio PA6 (não simulado, pode reduzir o alcance), ruído real com ninguém falando, sintonia da antena.
6. Opcional: mais chirps no preâmbulo, para achar pacotes fracos.

## 9. Ideias paralelas

- **FPV de 5,8 GHz como cano analógico de até 8 MHz:** viável no papel para sinais acima de cerca de 1 kHz. Módulos TX5813/TX5823 e RX5808; um sentido custaria uns R$ 240 a R$ 280 (preços vistos em dezembro de 2026). Nunca ligar sem antena. Serviria para vídeo e telemetria, mantendo o comando em 27 MHz. Com STM32F4 daria para usar centro em 500 kHz e uns 800 kHz de banda.
- **SDR caseiro** com seletor de canais e varicap de TV: parado.
- **Transmissor QPSK de 434 MHz:** foi o começo de tudo, parado. Planilha de peças: https://claude.ai/artifact/B2khMypcuNx7ydM1My7k6i
- **Homologação:** para uso próprio existiria declaração de conformidade sem ensaio em laboratório (Portaria 85/2016 e Resolução 715/2019). Conferir na Anatel antes de usar; não é orientação jurídica.

## 10. Enganos já corrigidos (não repetir)

- O sinal de 125 kHz com antena **não** cabe no limite da Anatel; o de 16 kHz, sim.
- Mais ganho não aumenta o alcance: o ruído cresce junto.
- A tensão na antena cai com a distância, e a potência com o quadrado. A regra antiga (tensão com o quadrado) era pessimista em campo aberto.
- Os erros para as posições vizinhas a 150 m vinham de somar as duas partes do chirp sem a fase, não do rádio.
- Um módulo não consegue ouvir a própria colisão: a fala dele cobre o outro.

- O circuito não precisa de 5 V. Trocando só R2 de 220 kΩ para 100 kΩ, o ganho em 3,3 V fica perto do que era em 5 V (268 contra 299).

## 11. Pastas

- `codigo/`: receptor em C, gerador das tabelas e amostras de teste.
- `esquemas/`: o esquema atual e o script que o desenha (precisa do schemdraw).
- `placa/`: mapa da placa de ilhas e projeto do KiCad 6.
- `simulacoes/`: simulações do circuito atual. Usam numpy, matplotlib, gcc e o ngspice que vem com o KiCad 6.
- `graficos/`: resultados do circuito atual.
- `historico/`: esquemas, gráficos e scripts das versões antigas (5 V, 84 kHz, outras faixas). Alguns scripts têm caminhos fixos (`/home/claude/t`). Não usar para montar.

Para refazer as simulações, dentro de `simulacoes/` e com uma pasta temporária `T`:

    python circuito.py T          # ganho e parasitas, uns 10 a 15 minutos
    python pacote.py T 30         # pacote inteiro, 10 minutos ou mais por distância
    python pacote.py T 80
    python confere_pacote.py T    # passa os pacotes pelo código C
    python fala_ouve.py T
    python led.py T
    python alcance.py T
    python graficos.py T
