# Cortes de áudio no A2DP: o que foi medido

Medições feitas em **30/10/2026**, no QCY H3S real (firmware `30 03 00 01 08`),
com o Windows 11 e o dongle **BARROT Bluetooth 6.0** (`VID_33FA&PID_0012`),
usando o driver **Alternative A2DP Driver 1.8.3.1**.

Complementa [BLUETOOTH-WINDOWS.md](BLUETOOTH-WINDOWS.md) e
[FALHA-TRAVAMENTO.md](FALHA-TRAVAMENTO.md).

## Sintoma relatado

Mudez de 1 a 2 segundos, intermitente, que volta sozinha. O usuário percebia o
mesmo com LDAC ligado e atribuía a "excesso de bitrate".

## Como foi medido

Duas ferramentas do próprio repositório, rodando juntas:

| Ferramenta | O que mede |
|---|---|
| `tools/monitor_a2dp.ps1` | estado do driver a cada 500 ms: `Codec`, `Bitrate`, `Opened`, `Error`, `ScoActive`, estado do endpoint e eventos `BTHUSB`/`BTHPORT` |
| `tools/monitor_audio_gaps.py` | pico real (`IAudioMeterInformation`) a cada 50 ms, do endpoint A2DP **e** da sessão de origem (`chrome.exe`) |

O segundo é o que importa: comparar o pico do **endpoint** com o pico da
**sessão** separa "o player parou" de "o Windows entregou e morreu depois".

## O que o driver reportou: nada

Em 10 minutos contínuos (`21:36:49` → `21:46:49`), 20 heartbeats:

```
codec=2  bitrate=158625/159000  opened=1  err=0  sco=0  endpoint=ACTIVE
anomalias detectadas: 0
eventos BTH/BTHUSB/A2DP no periodo: nenhum
```

O usuário ouviu mudez nesse intervalo. **O stream A2DP nunca caiu, o codec nunca
mudou, o bitrate nunca desabou e o rádio não registrou erro.** Conclusão
inequívoca: o driver não enxerga a perda.

## O que o medidor de pico pegou

Três rodadas. O campo `origem` é o pico da sessão do Chrome durante o buraco —
acima de ~0,15 significa que havia música tocando.

### Rodada 1 — 10 min, sem comparação de origem

12 buracos, todos numa rajada de 80 s (`21:44:55` → `21:46:15`), 98,5% com áudio.
Total de 6,07 s de silêncio em 80 s = 7,6% de perda naquela janela.

### Rodada 3 — 10 min, com comparação de origem

| Hora | Duração | Pico da origem |
|---|---|---|
| 21:49:44 | 3088 ms | 0,11 |
| 21:49:49 | 406 ms | 0,04 |
| 21:49:58 | 152 ms | 0,22 |
| 21:53:27 | 3200 ms | 0,02 |
| 21:53:53 | 860 ms | 0,03 |
| **21:56:18** | **1063 ms** | **1,00** |
| 21:56:43 | 2289 ms | 0,07 |

### Rodada 4 — 27,5 min (interrompida a pedido), com comparação de origem

Perdas com origem audível (`>= 0,15`), ou seja, **defeito de verdade**:

| Hora | Duração | Pico da origem |
|---|---|---|
| 22:00:02 | 5144 ms | 0,20 |
| 22:02:34 | 1925 ms | 0,44 |
| 22:05:48 | 558 ms | 0,24 |
| 22:17:06 | 152 ms | 0,37 |
| 22:21:41 | 1367 ms | 0,59 |
| 22:21:43 | 1369 ms | 0,83 |
| 22:21:45 | 355 ms | 0,86 |
| 22:22:20 | 152 ms | 0,22 |
| 22:22:22 | 253 ms | 0,25 |

Total: **11,3 s de perda real em 27,5 min**, com uma rajada forte em
`22:21:39`–`22:22:22` (5 eventos em 43 s).

## O que está descartado

| Hipótese | Situação | Evidência |
|---|---|---|
| Stream A2DP caindo | **descartado** | `opened=1` e `err=0` em todas as amostras |
| Bitrate alto demais | **descartado** | 159 kbps é baixo e nunca variou além de ±375 bps |
| Troca de codec | **descartado** | `codec=2` (AAC) fixo |
| HFP/SCO roubando o áudio | **descartado nas medições** | `sco=0` e endpoint HFP sem transição |
| Fone travado (LED vermelho) | **evento diferente** | ver `FALHA-TRAVAMENTO.md` |
| Player parando | **parcial** | vários buracos coincidem com origem muda; esses não contam |

## O que sobrou como causa

A perda acontece **depois** do Windows: entre o driver e o fone. Nessa faixa só
existem três candidatos, e nenhum foi isolado ainda:

1. **Link de rádio do dongle BARROT** — o fabricante do driver declara limite de
   <200 kbps e problemas conhecidos nesses adaptadores. Já houve um evento
   `BTHUSB id 3` ("comando enviado ao adaptador expirou").
2. **Reconfiguração de DSP por ANC** — o fone estava em **ANC ultra** durante
   todos os testes. ANC adaptativo/ultra mexe no caminho de áudio em tempo real.
   Hipótese do usuário, ainda não testada.
3. **Multiponto** — `0x24 = 1` (ligado). Se o celular também está pareado, o fone
   arbitra entre fontes.

O usuário relata que **no cabo não há degradação nem cortes**, o que reforça que
o problema está no link sem fio e não no DAC ou no driver de áudio do Windows.

## Artefatos conhecidos das ferramentas

- Pausar o player no meio de um buraco gera "buracos" falsos de `FONTE` na
  transição (visto em `22:22:29` com 6131 ms e `22:23:05` com 860 ms). Silêncios
  maiores que 8 s são ignorados, mas as bordas não.
- O veredito `ENDPOINT`/`FONTE` depende de `--session <processo>`. Monitorar o
  processo errado inverte o resultado.
- O medidor de pico é do **lado do Windows**. Uma perda puramente de rádio só é
  detectada porque o endpoint zera; não há contador de retransmissão disponível.

## Próximo passo

Ver [PROXIMA-SESSAO.md](PROXIMA-SESSAO.md): A/B de ANC e multiponto, e as
funções de LDAC/multiponto dentro do app com tratamento de reinício.
