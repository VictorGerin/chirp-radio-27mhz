# Rádio chirp de 27 MHz com STM32

Rádio digital half duplex, parecido com o LoRa, feito com uma Blue Pill (STM32F103C8), transistores BC546 e uma antena telescópica de 30 cm. Projeto de estudo e hobby, pensado para carrinho ou barco de controle remoto.

> **Situação:** circuito desenhado e simulado; programa da Blue Pill pronto, testado só no PC e em emulador. **Nada foi montado em bancada ainda.**

O circuito inteiro trabalha com **3,3 V**, tirados da própria Blue Pill.

![Esquema](esquemas/esquema.png)

## Como funciona

- O PA6 gera 9 MHz, e o circuito usa a 3ª harmônica, em 27 MHz.
- Falando, a fase do PA6 muda e forma o chirp. Ouvindo, o PA6 fica parado em 9 MHz e serve de oscilador do receptor.
- O ADC lê o PA0 a 642.857 amostras/s. O código em C usa só inteiros, sem malloc nem biblioteca.

| Item | Valor |
|---|---|
| Centro do canal | 27,080357 MHz |
| Largura do chirp | 16,07 kHz |
| Modulação | SF7, 7 bits por chirp de 7,96 ms |
| Pacote | até 24 símbolos de 7 bits, com CRC de 14 bits |

## Gravar a Blue Pill

O projeto do STM32CubeIDE está em `firmware/`. Baixe o repositório inteiro, porque ele usa os arquivos de `codigo/`.

1. No CubeIDE: **File > Import > General > Existing Projects into Workspace**, escolha a pasta `firmware` e deixe **Copy projects into workspace** desmarcado.
2. **Project > Build Project**.
3. Ligue o ST-Link (SWDIO, SWCLK, GND e 3.3) e use **Run > Run As > STM32 C/C++ Application**. O arquivo gravado é `Debug/radio27.elf`.
4. Grave o **mesmo** programa nas duas Blue Pills.

Cada módulo responde meio segundo depois de ouvir o outro. Sem ouvir ninguém, fala a cada 1 a 1,5 s. O LED da Blue Pill pisca a cada pacote recebido. Se piscar rápido sem parar, o cristal de 8 MHz não funcionou.

Para ver os detalhes, ligue um adaptador USB-serial de **3,3 V** a 115200: PA9 no RX dele, PA10 no TX e GND no GND. Comandos: `a` liga ou desliga a fala automática, `e` fala um pacote, `m` mede a tensão no PA0, `s` mostra o estado, `h` mostra a ajuda.

Fala gerada pelo código, vista pelo receptor (simulação):

![Fala gerada pelo código](graficos/tx_rx.png)

## Testar o receptor no PC

```sh
cd codigo
gcc -std=c99 -O2 -o receptor exemplo_pc.c radio.c pacote.c
./receptor amostras_80m.bin
```

Deve aparecer um pacote com o dado 40.

## Alcance simulado

Campo aberto, com ruído branco de nível estimado. São resultados de simulação, não medidas.

| Distância, campo aberto | Pacotes perdidos (2.000 por ponto) |
|---|---|
| até 150 m | 0,1% ou menos |
| 175 m | 2% (limite prático) |
| 185 m | 8% |
| 200 m | 36% |
| 225 m | 90% |

![Pacotes perdidos por distância](graficos/alcance.png)

Um pacote a 80 m, atravessando o circuito simulado:

![Pacote a 80 m](graficos/pacote_80m.png)

## Placa

Placa furada de ilhas separadas, com a Blue Pill fora dela. A borda de baixo tem uma barra de 20 pinos na mesma ordem da fileira da Blue Pill que tem o PA0; só PA0, PA6, 3.3 e os dois G são usados. Leve os 5 fios juntos, como fita, na ordem PA6, G, 3.3, G, PA0: isso reduz a ondulação que o PA6 põe no PA0. O projeto do KiCad 6 está em `placa/kicad/radio27.kicad_pro`.

![Lado das peças](placa/lado_pecas.png)

![Lado da solda](placa/lado_solda.png)

## Pastas

- `codigo/`: formato do pacote (`pacote.c`), receptor (`radio.c`) e transmissor (`tx.c`) em C, gerador das tabelas e amostras de teste.
- `firmware/`: projeto do STM32CubeIDE para a Blue Pill e o teste em emulador.
- `esquemas/`: esquema atual e o script que o desenha.
- `placa/`: mapa da placa (`mapa.py`), os desenhos e os arquivos do KiCad.
- `simulacoes/`: simulações do circuito atual, em Python e ngspice.
- `graficos/`: resultados do circuito atual.
- `historico/`: versões antigas, só para consulta. Não usar para montar.
- `CONTEXTO.md`: todos os detalhes e decisões do projeto.

## O que falta

- [x] Parte da Blue Pill: relógio a 72 MHz, ADC com DMA no PA0 e TIM3 no PA6 (testada em emulador)
- [x] Transmissor em C (testado em simulação)
- [ ] Descartar os picos das faíscas do motor
- [ ] Parar o motor quando o sinal sumir (failsafe)
- [ ] Protocolo do token em C
- [ ] Montar e medir em bancada

## Aviso

Confira as regras da Anatel, ou do seu país, antes de transmitir.

## Licença

[MIT](LICENSE). Os arquivos de `firmware/CMSIS/` são da ARM e da ST, sob a licença Apache 2.0.
