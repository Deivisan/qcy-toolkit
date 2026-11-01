# Início da próxima sessão

> **Atualização de 01/11/2026:** o driver Alternative A2DP 1.8.3.1 foi removido
> (trial expirado ⇒ áudio mudo sem erro visível). O A2DP agora é o stack da
> Microsoft. Tudo neste documento que fala de `AltA2DP`/codec AAC 159k é
> histórico — ver [CODECS-WINDOWS.md](CODECS-WINDOWS.md).

Documento de retomada. Escrito no fim da sessão de **30/10/2026**, depois de
capturar e medir os cortes de áudio. Leia este arquivo primeiro, depois
[AUDIO-CORTES.md](AUDIO-CORTES.md).

## Objetivo da sessão

1. **Colocar LDAC e multiponto dentro do app**, com o app sabendo lidar com o
   reinício do fone (é o pedido principal do usuário).
2. **Fechar a causa dos cortes** de 1-2 s, com teste A/B de ANC e multiponto.
3. **Ajustar o design** para os novos controles e para o estado "fone
   reiniciando".

## Contexto em 10 linhas

- Fone: QCY H3S, firmware `30 03 00 01 08`, bateria 100%.
- Áudio atual: **AAC ~159 kbps** (teto do fone é 160,5k). LDAC **desligado**.
- Windows: driver Alternative A2DP 1.8.3.1, dongle BARROT 6.0 (`VID_33FA&PID_0012`).
- O driver **não registra** os cortes: `opened=1`, `err=0`, bitrate estável.
- Medido com medidor de pico: **9 perdas reais em 27,5 min** (11,3 s no total).
- Perda acontece **depois** do Windows (rádio/buffer), não no stream.
- No cabo não há corte nem queda de qualidade (relato do usuário).
- ANC estava em **ultra** em todos os testes; multiponto **ligado** (`0x24=1`).
- Endereço BLE GATT ≠ MAC clássico. BLE: `84:AC:60:F8:A6:BF` (não commitar).
- Um cliente BLE por vez. Processo órfão derruba tudo e o erro aparece como
  "dispositivo não encontrado".

## Decisões já tomadas pelo usuário

- Aceita conviver com multiponto e com LDAC, **desde que o app saiba lidar**.
- Sabe que ligar/desligar LDAC **reinicia o fone** e quer isso tratado na UI.
- Quer melhorar a experiência de música de forma concreta.
- Suspeita do **ANC ultra** como causa dos cortes (hipótese a testar).

## Tarefa 1 — LDAC no app

Hoje o LDAC **não aparece** na interface (foi removido por ser destrutivo).

O que precisa existir:

- Controle liga/desliga de LDAC, com aviso explícito de que o fone reinicia.
- Leitura de confirmação: `GET 0x23` devolve `23 01 00` (off) ou `23 01 01` (on).
  **Isso já funciona** — não é chute.
- Fluxo obrigatório: enviar `SET 0x23` → assumir desconexão → aguardar o fone
  voltar → reconectar → reler `0x23` → só então afirmar sucesso.
- Enquanto isso, a UI entra em estado `reiniciando` e **bloqueia** os outros
  controles.

Timings medidos a reutilizar:

| Evento | Tempo | Fonte |
|---|---|---|
| `set_ldac` reinicia o fone, A2DP cai | ~8-12 s para voltar | medido 29/10 |
| `COOLDOWN` de `set_ldac` no `mcp_server.py` | 12 s | código |
| `COOLDOWN` de `factory_reset` | 15 s | código |
| `COOLDOWN` de `reset_default` | 8 s | código |

Risco conhecido: depois do `set_ldac`, o A2DP pode voltar com
`Current.Error=1` (o driver preso tentando LDAC num fone que não está mais com
LDAC). Já aconteceu nesta máquina. O app precisa **detectar** isso e oferecer
recuperação (reconectar o áudio), não fingir que deu certo.

## Tarefa 2 — Multiponto no app

Comando: `0x24`, leitura `24 01 01` = ligado, `24 01 00` = desligado.
Leitura **confirmada** nesta unidade.

O que precisa existir:

- Controle liga/desliga com aviso de que **pode reiniciar** o fone.
- Mesmo fluxo de confirmação do LDAC (enviar → esperar → reconectar → reler).
- Aviso de que LDAC e multiponto disputam banda: com multiponto ligado, o fone
  divide o rádio entre dois dispositivos.

Timing: **não medido**. A primeira tarefa técnica é medir quanto tempo o fone
leva para voltar depois de `0x24=0` e depois de `0x24=1`, e registrar aqui.

## Tarefa 3 — Fechar a causa dos cortes (A/B)

Rodar o monitor em blocos de 10 min, mudando **uma** variável por vez:

| Bloco | Configuração | Como |
|---|---|---|
| A (baseline) | ANC ultra, multiponto on | já medido: 9 perdas em 27,5 min |
| B | **ANC desligado**, multiponto on | `set_anc_mode(0)` |
| C | ANC ultra, **multiponto off** | `set_multipoint(False)` |
| D | ANC off + multiponto off | se B e C não resolverem sozinhos |

Comando de medição:

```powershell
python tools\monitor_audio_gaps.py --minutes 10 --endpoint QCY --session chrome.exe --log gaps-B.log
```

Critério: comparar a contagem de buracos com `origem >= 0.15` entre os blocos.
Se B zerar as perdas, o ANC é o culpado. Se C zerar, é o multiponto. Se nenhum,
é o dongle — e aí a resposta honesta é trocar o adaptador.

## Tarefa 4 — Design

- Estado visual para `reiniciando` (o fone some do BLE por ~10 s; a UI não pode
  parecer travada).
- Contagem regressiva ou barra durante a reconexão.
- Controles de LDAC e multiponto com rótulo do custo ("reinicia o fone",
  "divide o rádio").
- Indicação do codec ativo (AAC/LDAC) e do bitrate, para o usuário ver o que
  está ouvindo de verdade.
- Aviso quando `Current.Error != 0` do driver (áudio preso).

## Bugs e dívidas das ferramentas

- `monitor_audio_gaps.py`: pausar o player no meio de um buraco gera buracos
  falsos de `FONTE` na transição. Corrigir exigindo N amostras consecutivas com
  áudio para fechar o buraco.
- `monitor_audio_gaps.py`: depende de `pycaw` e `comtypes`, que **não** estão no
  `requirements.txt` (é ferramenta de dev, decidir se entra num extra).
- `mcp_server.py` não expõe leitura de `0x24` nem `0x23` como tool dedicada
  (só dentro de `get_state`). Vale criar `get_ldac` e `get_multipoint`.

## Estado do repositório

Commits desta sessão (todos em `main`, sincronizado com `origin/main`):

```
14e0b4e  docs: adiciona capturas e guia de compatibilidade H3/H3S
e699ec9  docs: documenta travamento do H3S (LED vermelho fixo) e reset de fabrica
bc60adf  docs(bluetooth): registra codec real (AAC 144k) e estado de LDAC/multiponto
f00b675  docs(bluetooth): mede AAC no teto (159k) e amostra estabilidade de 90s
0ec00ca  feat(tools): monitor de cortes no A2DP com log de transicoes e eventos BTH
978c02f  feat(tools): monitor de buracos de silencio no endpoint A2DP (pico real)
47cfb7f  feat(tools): monitor compara pico do endpoint com a sessao de origem
ab91b16  fix(tools): veredito usa limiar audivel e adiciona INDETERMINADO
```

Build do app: `python -m PyInstaller --noconfirm --clean QCY_H3_Controller.spec`
→ `dist/QCY_H3_Controller.exe`. O `dist/QCY_H3S_Controller.exe` é build antigo e
pode ser apagado.

## Como começar a próxima sessão

1. Ligar o fone e confirmar que ele responde:
   `python -c "import asyncio,h3s_device as h; ..."` ou simplesmente
   `get_state` no MCP.
2. Matar processo órfão antes de qualquer coisa:
   ```powershell
   Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
     Where-Object { $_.CommandLine -like '*mcp_server.py*' } |
     Select-Object ProcessId, CreationDate
   ```
3. Rodar o bloco B (ANC off) e comparar com o baseline já registrado.
4. Só depois mexer no código do app.
