# Rádio de 27 MHz com chirp: contexto completo do projeto

Atualizado em 31/12/2026: o circuito trabalha só com 3,3 V e o rádio passou para SF8, com correção de erros e pacotes de até 255 palavras. Este arquivo resume o projeto inteiro. Para continuar em outro chat (ou com outra IA), anexe este arquivo e o que mais precisar da pasta.

**Situação:** circuito desenhado e simulado, programa da Blue Pill (fala e ouve) pronto, testado no PC e em emulador. **Nada foi montado em bancada ainda.**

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
- 10 nF → base do Q2: emissor no terra, 220 kΩ coletor-base, 2,2 kΩ a 3,3 V, 330 pF ao terra. O coletor vai direto ao PA0.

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
- A junção de L2 com a antena é o ponto mais sensível: 0,5 pF a mais ao terra derruba o ganho de 293 para 36 vezes; 1 pF, para 23; 2 pF, para 12. Montar L2 no ar, longe da placa e do terra, e ajustar já no lugar final.
- 100 nF nos terminais do motor. O código ainda não descarta os picos das faíscas.

## 3. Sinal

| Item | Valor |
|---|---|
| ADC | 9 MHz ÷ 14 = 642.857 amostras/s, 12 bits, PA0 |
| Oscilador / centro do canal | 27,000 MHz / 27,080357 MHz |
| Centro do sinal no PA0 | 80,357 kHz (ADC ÷ 8). Era 84 kHz antes do código em C |
| Largura do chirp | 16,07 kHz (ADC ÷ 40) |
| SF8 (padrão) | 256 posições de 62,8 Hz, 8 bits por chirp de 15,93 ms: 502 bits/s |
| SF7 (`-DSF=7`) | 128 posições de 125,6 Hz, 7 bits por chirp de 7,96 ms: 879 bits/s |

- SF maior: cerca de 3 dB por degrau, com o dobro do tempo.
- Banda larga (125 kHz) foi cogitada para velocidade, só em bancada, porque passa do limite da Anatel com antena.

**Transmissor (`codigo/tx.c`):** o TIM3 gera ciclos de 8 tiques a 72 MHz. Um ciclo de 5 tiques adianta a fase em 45° em 27 MHz. O TIM2 zera o TIM3 a cada intervalo: 112 tiques = 9 MHz parado; 101, 109, 117, 125 ou 133 = um ciclo de 5 no meio. O DMA entrega os intervalos ao TIM2, e `tx_gera` os calcula em inteiros, sem erro acumulado. A troca de fase deve ser **regular, sem sorteio**: a versão sorteada deixava o receptor surdo durante a própria fala.

## 4. Receptor em C (`codigo/`)

C99, só inteiros, sem biblioteca nem malloc. Os mesmos arquivos compilam no PC e no Cortex-M3: `pacote.c` (formato do pacote), `reed_solomon.c` (correção de erros), `radio.c` (receptor) e `tx.c` (transmissor).

1. `radio_adc` (interrupção do DMA): 8 amostras viram um I e um Q; elimina o nível contínuo. Guarda 2048 pontos em memória circular: 1,6 chirp no SF8, 3,2 no SF7.
2. `radio_janela`: FIR de 45 pontos (Remez), com a conversão para volts embutida, saída em Q16; chirp inverso; correção dos cristais.
3. `radio_fft`: 256 ou 128 pontos, 32 bits, sem estouro.
4. `radio_processa`: estados BUSCA, CONFIRMA e DADOS, uma função para cada, com rastreio da fração pela FFT. Examina no máximo uma janela por chamada e responde `RADIO_FALTA_SINAL`, `RADIO_EXAMINOU_JANELA` ou `RADIO_TEM_PACOTE`.
5. `pacote_monta` (em `pacote.c`): monta os chirps a transmitir.

**Pacote:** sobe | sobe | desce | tamanho ×3 | dados | CRC em 2 símbolos | correção em 4 símbolos por bloco. O valor de cada símbolo é a posição do chirp.

- **Dados:** até 255 símbolos de 8 bits no SF8 e 127 de 7 bits no SF7, o maior número que cabe no símbolo do tamanho. No SF8, 7 palavras são 19 chirps (0,30 s) e 255 são 271 chirps (4,32 s). Durante esse tempo o outro módulo não pode falar.
- **Sem código Gray:** ele só ajuda quando o erro cai na posição vizinha. Com ruído, o erro cai em qualquer posição.
- **Tamanho:** 3 cópias, vale a maioria. Cada cópia vai 85 posições (42 no SF7) adiante da anterior. Assim, dois chirps iguais seguidos são sempre um preâmbulo: se um alarme falso estiver "lendo" um pacote que não existe, ele desiste na hora e pega o pacote de verdade.
- **Correção:** Reed-Solomon sobre dados e CRC, 2 símbolos errados consertados por bloco. Pacotes que não cabem em um bloco (mais de 249 palavras no SF8, 121 no SF7) vão em 2 blocos intercalados.
- **CRC:** 16 bits no SF8, 14 no SF7. Confere tudo depois da correção. Com 3 a 6 símbolos estragados de propósito, passaram errados 0 de 200.000 pacotes no SF8 e 15 de 200.000 no SF7.

**Uso na Blue Pill (estimado por contagem de instruções, sem o atraso da flash):** no SF7, procurando, 46% do processador; recebendo, 26%; falando, 41% para gerar o sinal, mais 6,5% da gravação do ADC. No SF8 a conta não foi refeita: só a FFT cresce, cerca de 14% por segundo. O programa de teste completo em SF8 ocupa 17,6 KB dos 20 KB de RAM (com 2 KB de pilha) e 11,5 KB dos 64 KB de flash.

### Programa da Blue Pill (`firmware/`)

- Projeto do STM32CubeIDE, sem HAL: mexe direto nos registradores. Compila sem erros no CubeIDE.
- Em `Src/`, um arquivo por assunto: `placa.c` (relógio, pinos, LED e tempo), `fala.c` (PA6), `escuta.c` (PA0), `serial.c` e `main.c`.
- TIM2 e TIM3 (fala e oscilador), ADC1 com DMA1 canal 1 (640 amostras por interrupção), DMA1 canal 2 (intervalos do TIM2), USART1 a 115200 em PA9 e PA10, LED no PC13.
- `Src/main.c` é só um teste: cada módulo responde meio segundo depois de ouvir o outro. Não é o protocolo do token.
- O comando `g` fala um pacote do maior tamanho.
- O comando `s` mostra o tempo real gasto pelo processador. É o primeiro número a conferir na placa.

**Testes feitos, todos sem placa:**

| Teste | Resultado |
|---|---|
| `tx.c` → canal com ruído → `radio.c`, 400 pacotes por distância, cristais até ±40 ppm | no SF8, 400 a 30, 80, 150, 175 e 185 m (chirp ideal: 399 a 185 m) |
| Erro de fase da fala | 2,4° (desvio padrão) |
| Dois módulos emulados com o programa compilado em SF8, 3 s cada, a 40, 80 e 150 m | 3 de 3 pacotes em cada distância, nos dois sentidos |
| O mesmo, com um pacote de 255 palavras a 80 m | chegou inteiro, sem atraso do processador |

O emulador usa um modelo dos periféricos escrito a partir do manual. A ligação TIM2 → TIM3 e o tempo real do processador só se confirmam na placa.

Teste no PC:

    gcc -std=c99 -O2 -o receptor exemplo_pc.c radio.c pacote.c reed_solomon.c
    ./receptor amostras_80m.bin      # deve mostrar um pacote com o dado 40

As amostras são o PA0 do circuito simulado (sem os parasitas da placa) em SF8, a 80 m, com o ruído estimado somado depois.

## 5. Resultados das simulações, com 3,3 V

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

Gráfico: `graficos/alcance.png`.

- **Ganho do receptor:** 268 vezes sem a placa e 293 com ela (hFE 300). Com os parasitas estimados pela metade ou em dobro, 305 e 268.
- **hFE 200:** 231 vezes sem a placa e 268 com ela.
- **Junção de L2 com a antena:** 0,5 pF a mais ao terra derruba o ganho de 293 para 36 vezes; 1 pF, para 23; 2 pF, para 12. Ajustando L2 de novo com 2 pF, volta a 170 (`graficos/simulacao_placa.png`).
- **Corrente em 27 MHz na antena:** 4,0 mA sem a placa e 3,7 mA com ela. É a mesma de antes, porque quem alimenta a antena é o PA6. Por isso o campo não foi recalculado: a 3 m, cerca de 1.800 µV/m no canal e até 234 fora dele. Limites usados: 10.000 e 500 (Ato Anatel 14448/2017, lido só em trechos).
- **Fios até a Blue Pill (8 cm):** com a barra de 20 pinos o G fica longe do PA6, e a ondulação rápida no PA0 sobe de 0,26 para 1,08 V pico a pico (PA0 entre 1,70 e 2,79 V; não corta). Com os 5 fios juntos, como fita, na ordem PA6, G, 3.3, G, PA0, cai para 0,52 V e o ganho fica em 271. Com 1 kΩ em série no PA0 e 150 pF ao G, junto da Blue Pill, cai para 0,27 V (ganho 221); com os dois, 0,21 V (ganho 257). Esse filtro **não faz parte do circuito**, por decisão do Victor; fica como recurso se o PA0 vier sujo na bancada. Simulado em `simulacoes/fios_bluepill.py`.
- **Oscilação:** nenhuma com o PA6 parado, nem com os parasitas em dobro.
- **Pacote inteiro atravessando o circuito (ngspice) e lido pelo código C:** 50 de 50 certos a 30 m e 50 de 50 a 80 m, sem os parasitas da placa (`graficos/pacote_80m.png`). Medido no SF8, com uma palavra (13 chirps, 207 ms) e o ruído estimado. O pacote é simulado em pedaços de 18 ms que se sobrepõem; nas emendas a diferença foi de no máximo 15 µV no PA0.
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
- `mapa.py` é a fonte de tudo: posições e redes. `desenha.py` confere o mapa contra o esquema e gera `lado_pecas.png` e `lado_solda.png`; rode-o depois de mexer no mapa.
- **Barra para a Blue Pill:** uma fileira de 20 furos na linha R (R1 a R20), na mesma ordem e no mesmo passo da fileira da Blue Pill que tem o PA0 (VB no R1, último G no R20). Só 5 pinos são usados: PA0 no R5, PA6 no R11, 3.3 no R18 e G no R19 e no R20. Vista pelo lado das peças: VB à esquerda, G à direita. Clones podem ter outra ordem: conferir os nomes. L2 sai do E20.
- `gera_kicad.py` gera `kicad/radio27.kicad_pcb` a partir do mapa e **apaga** o que tiver sido editado à mão no KiCad. `confere_kicad.py` confere as ligações.
- Conferência no KiCad: nenhuma ligação faltando, nenhum curto. Sobram 8 avisos de peças próximas (R5 com R6 e C6 com Q2 são os mais novos), a conferir com as peças na mão, avisos de texto sobreposto e 1 de trilha sem fim: é o GND no furo L2, deixado de propósito para o LED.

## 8. O que falta

1. Gravar a Blue Pill e conferir: 9 MHz no PA6, `m` com média perto de 2,25 V e `s` sem atrasos.
2. Protocolo do token em C.
3. Descartar picos das faíscas do motor.
4. Parar o motor quando o sinal sumir (failsafe).
5. Montar e medir: ruído do próprio PA6 (não simulado, pode reduzir o alcance), ruído real com ninguém falando, sintonia da antena.
6. Opcional: mais chirps no preâmbulo, para achar pacotes fracos.

## 9. Ideias paralelas

- **Modo de fase ([ideias/modo_de_fase.md](ideias/modo_de_fase.md)):** 1 ou 2 bits a mais por chirp, na fase do pico da FFT. Só simulado, em SF7, e **fora do código**. Os números do documento são do SF7; no SF8 seriam 9 ou 10 bits por chirp (565 ou 628 bits/s em vez de 502), ainda sem simulação.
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

- O receptor parava de receber depois de 3,5 minutos ligado, porque o relógio interno (`proximo_chirp_q8`) estourava os 32 bits. Agora tem 64 bits.
- O circuito não precisa de 5 V. Trocando só R2 de 220 kΩ para 100 kΩ, o ganho em 3,3 V fica perto do que era em 5 V (268 contra 299).

## 11. Pastas

- `codigo/`: formato do pacote (`pacote.c`), correção de erros (`reed_solomon.c`), receptor (`radio.c`) e transmissor (`tx.c`) em C, gerador das tabelas e amostras de teste.
- `firmware/`: projeto do STM32CubeIDE e `teste_emulador.py`, com dois módulos emulados conversando.
- `esquemas/`: o esquema atual e o script que o desenha (precisa do schemdraw).
- `placa/`: `mapa.py` (a fonte), `desenha.py`, os desenhos dos dois lados, os scripts do KiCad e, em `kicad/`, o projeto que se abre no KiCad 6.
- `simulacoes/`: simulações do circuito atual. Usam numpy, matplotlib, gcc e o ngspice que vem com o KiCad 6. Quatro arquivos são peças usadas pelos outros: `sinal.py` (constantes, chirp, ruído e distância), `radio_c.py` (chama o código C), `ngspice.py` e `parasitas.py` (fios e capacitâncias da placa).
- `graficos/`: resultados do circuito atual.
- `ideias/`: ideias estudadas que ainda não estão no código.
- `historico/`: esquemas, gráficos e scripts das versões antigas (5 V, 84 kHz, outras faixas). Alguns scripts têm caminhos fixos (`/home/claude/t`). Não usar para montar.

Para refazer as simulações, dentro de `simulacoes/` e com uma pasta temporária `T`:

    python circuito.py T          # ganho e parasitas, uns 10 a 15 minutos
    python fios_bluepill.py feixe T   # fios até a Blue Pill (rc, feixe ou feixe_rc), uns 2 minutos
    python pacote.py T 30         # pacote inteiro; uns 9 minutos e 2 GB de disco por distância
    python pacote.py T 80
    python confere_pacote.py T    # passa os pacotes pelo código C
    python fala_ouve.py T
    python led.py T
    python alcance.py T           # SF8; com a variável de ambiente SF=7, mede o SF7. O gráfico usa os dois
    python tx_rx.py               # fala do tx.c lida pelo radio.c, alguns minutos
    python espectrograma.py 20 80 170 240   # um pacote com 4 palavras em espectrograma, segundos
    python graficos.py T

Dentro de `firmware/`, com o programa já compilado: `python teste_emulador.py Debug/radio27.elf 80 4` (precisa do unicorn).
