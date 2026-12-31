# Rádio chirp de 27 MHz com STM32

Rádio digital half duplex, parecido com o LoRa, feito com uma Blue Pill (STM32F103C8), transistores BC546 e uma antena telescópica de 30 cm. Projeto de estudo e hobby, pensado para carrinho ou barco de controle remoto.

> **Situação:** circuito desenhado e simulado; receptor em C testado no PC. **Nada foi montado em bancada ainda.**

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

## Testar o receptor no PC

```sh
cd codigo
gcc -std=c99 -O2 -o receptor exemplo_pc.c radio.c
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

Placa furada de ilhas separadas, com a Blue Pill fora dela. O projeto do KiCad 6 está em `placa/kicad/radio27.kicad_pro`.

![Lado das peças](placa/lado_pecas.png)

![Lado da solda](placa/lado_solda.png)

## Pastas

- `codigo/`: receptor em C, gerador das tabelas e amostras de teste.
- `esquemas/`: esquema atual e o script que o desenha.
- `placa/`: mapa da placa e arquivos do KiCad.
- `simulacoes/`: simulações do circuito atual, em Python e ngspice.
- `graficos/`: resultados do circuito atual.
- `historico/`: versões antigas, só para consulta. Não usar para montar.
- `CONTEXTO.md`: todos os detalhes e decisões do projeto.

## O que falta

- [ ] Parte da Blue Pill: relógio a 72 MHz, ADC com DMA no PA0 e TIM3 no PA6
- [ ] Transmissor em C
- [ ] Descartar os picos das faíscas do motor
- [ ] Parar o motor quando o sinal sumir (failsafe)
- [ ] Protocolo do token em C
- [ ] Montar e medir em bancada

## Aviso

Confira as regras da Anatel, ou do seu país, antes de transmitir.

## Licença

[MIT](LICENSE)
