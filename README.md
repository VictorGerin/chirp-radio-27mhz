# Rádio chirp de 27 MHz com STM32

Rádio digital half duplex, parecido com o LoRa, feito com uma Blue Pill (STM32F103C8), transistores BC546 e uma antena telescópica de 30 cm. Projeto de estudo e hobby, pensado para carrinho ou barco de controle remoto.

> **Situação:** circuito desenhado e simulado; receptor em C testado no PC. **Nada foi montado em bancada ainda.**

![Esquema atual](esquemas/half_duplex_uma_antena.png)

O título da figura ainda mostra 27,084 MHz. O valor atual é 27,080 MHz.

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

| Distância | Pacotes perdidos |
|---|---|
| até 100 m | 0,05% ou menos |
| 150 m | 0,25% |
| 175 m | 1,5% |
| 200 m | 29% |

![Resultados do receptor em C](graficos/grafico_codigo_c.png)

## Pastas

- `codigo/`: receptor em C, gerador das tabelas e amostras de teste.
- `esquemas/`: o atual (`half_duplex_uma_antena.png`) e dois antigos.
- `graficos/`: principais resultados.
- `simulacoes/`: scripts em Python, inclusive antigos. Alguns têm caminhos fixos (`/home/claude/t`) que precisam ser trocados.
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
