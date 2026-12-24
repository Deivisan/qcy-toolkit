# QCY H3S — núcleo de controle e diagnóstico (Linux + Windows)

Repo único (fusão de `qcy-toolkit` + `qcy-h3s-windows`, 24/12/2026) com tudo o
que sabemos e usamos no **QCY H3S** (e compatíveis JieLi RCSP):

- **Controle do fone** via **BLE RCSP/JieLi** (ANC 8 modos, EQ 10 bandas com
  read-back, game mode, bateria, mapa de botões, LDAC/multipoint com trava):
  `qcy_h3s/` (Python + bleak, Linux e Windows), CLI `bin/qcy`, servidor MCP
  `mcp_server.py`, app desktop PySide6 em `apps/windows/`.
- **Linux/Arch**: áudio/mic do H3S com dongle Barrot `33fa:0012` —
  `btusb 0.8-barrot8` persistente, WirePlumber (`enable-msbc=false`),
  `qcy-volume-sync`, scripts de diagnóstico (`linux/`, `tools/linux/`).
- **Engenharia reversa e documentação**: protocolo RCSP, limites do firmware,
  comandos destrutivos, firmware/UFW, chip JL7018F6, histórico de erros e
  lições (`docs/`, `analysis/`).

> **Aviso de segurança:** o H3S pode travar (LED vermelho/estado de carga,
> botões mortos, comandos ignorados) depois de rajadas de escritas BLE ou
> comandos durante reinício. Toda escrita passa pelo `WriteGuard`: ≥1,5 s entre
> escritas, quarentena 8–15 s após destrutivo, bloqueio com `QCY_READ_ONLY=1`.
> Leia `docs/COMANDOS-DESTRUTIVOS.md` e `docs/FALHA-TRAVAMENTO.md` antes de usar
> `ldac`, `multipoint` ou reset.

## Início rápido (Linux/Windows, sem instalar)

```bash
python3 -m pip install --user bleak      # (Arch: --break-system-packages se pedir)
./bin/qcy doctor                         # diagnóstico do host Linux; NÃO conecta no fone
export QCY_H3_BLE_ADDRESS="AA:BB:CC:DD:EE:FF"   # endereço BLE/GATT
./bin/qcy state                          # leitura completa
./bin/qcy anc adaptive
./bin/qcy game on
./bin/qcy eq get
./bin/qcy music next
```

Destrutivos precisam de confirmação explícita:

```bash
./bin/qcy --confirm SET_LDAC ldac off         # o fone reinicia ~8-12 s
./bin/qcy --confirm SET_MULTIPOINT multipoint on
```

Modo somente-leitura e testes:

```bash
QCY_READ_ONLY=1 ./bin/qcy --read-only state
python3 -m unittest discover -s tests -v      # 19 testes, sem hardware
```

No Windows, o app desktop (PySide6) está em `apps/windows/` e o MCP é o mesmo
`mcp_server.py`. Instalação completa e Linux áudio/kernel: **`docs/INSTALL.md`**.

## O que funciona (validado)

| Recurso | Estado |
|---|---|
| Controle BLE RCSP (serviço `0000a002`, framing `FE DC BA...EF`) | Validado no Windows; **primeiro teste no Linux ainda pendente** (24/12: decisão de não mexer no fone) |
| ANC 8 modos / transparência / adaptativo | Comandos validados; semântica fina do `0x17` precisa de teste auditivo (`docs/CHIP-JL7018F.md` §6) |
| EQ 10 bandas | SET + read-back confirmados (fragmentação por MTU) |
| Game mode, bateria, versão, mapa de botões | Validados |
| Mic Linux (HFP CVSD 8 kHz) | `btusb 0.8-barrot8` + WirePlumber; contador `corrupted SCO` é cosmético |
| Volume A2DP↔HFP | `qcy-volume-sync` (systemd user) |
| SPP/RFCOMM | **legado/arquivado** (`legacy/bun-spp/`), nunca validado |

Estado detalhado da máquina: `docs/ESTADO-ATUAL.md`. Roadmap/TODO:
`docs/ROADMAP.md`. Índice de toda a documentação: `docs/README.md`. Regras para
agentes: `AGENTS.md`.

## Estrutura

```
qcy_h3s/        núcleo Python (rcsp, device, safety, cli)
bin/qcy         CLI
mcp_server.py   MCP (stdio) com confirm/cooldown/read-only/read-back
apps/windows/   app PySide6 (v0.1.1-beta) + assets
tools/windows/  ferramentas de áudio do Windows
tools/linux/    scripts de mic/áudio/diagnóstico
linux/          btusb barrot8, wireplumber, modprobe, systemd, udev
docs/           documentação (índice em docs/README.md)
analysis/       engenharia reversa e capturas
legacy/         SPP/Bun antigo e btusb barrot6 histórico
tests/          testes Python sem hardware
```

## Chip

O H3S usa um **JieLi JL7018F6** (família **JL701N/AC701N**, 2 MB flash, 640 KB
SRAM, BT 5.4 no datasheet, USB OTG, PMU de carga) — chip **genérico** usado em
muitos fones; o RCSP é da JieLi, os subcomandos são do firmware QCY. Detalhes,
fontes e implicações para dump/OTA/autenticação: `docs/CHIP-JL7018F.md`.

## Licença

MIT (ver `LICENSE`; incluindo o código original do app Windows). QCY, H3 e H3S
são marcas dos respectivos titulares; projeto pessoal, sem afiliação oficial.