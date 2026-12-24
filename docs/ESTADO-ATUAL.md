# Estado atual — QCY H3S no Linux (DeiviHome)

**Verificado em 24/12/2026** (somente leitura; nenhum comando foi enviado ao
fone nessa sessão). Este arquivo substitui o `ESTADO_ATUAL.md` antigo de
28/09/2026 e o `docs/FALHA-TRAVAMENTO.md` cobre os travamentos.

## Ambiente real (medido agora)

| Item | Valor |
|---|---|
| SO | Arch Linux (`/etc/os-release` Arch), kernel **`7.3.9-1-cachyos`** |
| Desktop | **Umbriel** (`XDG_CURRENT_DESKTOP=umbriel`) + Noctalia (Wayland) |
| Áudio | PipeWire **1.6.12**, WirePlumber **1.6.12**, BlueZ (bluetooth.service ativo) |
| PipeWire-extra | `qcy-volume-sync.service` (user) **active** — volume A2DP↔HFP + keeper `parec` em ligação; `qcy-call-keepalive` ativo em chamada (Chromium input) |
| Dongle | UGREEN/Barrot `33fa:0012` (`hci0`), 4 serviços BT |
| Kernel module | `btusb` **`0.8-barrot8`** em `/lib/modules/7.3.9-1-cachyos/updates/dkms/btusb.ko` |
| Script do módulo | `linux/btusb/qcy-btusb-fix` (instalado em `/usr/local/bin`), hook pacman + timer `qcy-btusb-fix.timer` |
| modprobe | `/etc/modprobe.d/btusb-barrot-qcy.conf`: `force_scofix=0`, `enable_autosuspend=0` |
| WirePlumber | `~/.config/wireplumber/wireplumber.conf.d/51-qcy-h3s-bt.conf` (`bluez5.enable-msbc = false`, autoswitch true) + `52-qcy-disable-analog-mic.conf` |
| H3S clássico | MAC `84:AC:60:05:55:2C` — **Paired/Connected yes**; bateria lida 70% (16h) e 60% (17h, em chamada HFP 8 kHz mono) via BlueZ |
| Fonte default | `bluez_input.84:AC:60:05:55:2C` |
| Sink default | `bluez_output.84_AC_60_05_55_2C.1` |
| Firmware | `30 03 00 01 08` (relatado como v1.2.2 em review de nov/2025) |
| Ultimo SCO log | `SCO altsetting: 2 (air_mode=4 sco_num=1 voice_setting=0x0000 flag=1 sco_mtu=255)` + `corrupted SCO packet` (contador cosmético) |
| Python | 3.14.10; `mcp` 1.30 instalado; `bleak` instalado em `--user` em 24/12 (usar no CLI/scripts BLE) |

> O desktop deixou de ser COSMIC (docs de set/2026); é **Umbriel + Noctalia**
> (ver `~/Projetos/DeiviHome/PC.md`). O kernel também mudou (7.3.9-cachyos).

## O que funciona hoje

| Camada | Estado |
|---|---|
| Controle (BLE RCSP/JieLi) | **Validado no Windows** (ANC 8 modos, EQ 10 bandas com read-back, game mode, bateria, mapa de botões). Núcleo `qcy_h3s/` + CLI/MCP prontos; **falta primeiro teste no Linux** (não feito por pedido do Deivi) |
| Áudio Linux (A2DP) | AAC/SBC pelo stack do sistema; H3S conectado em A2DP quando ocioso / HFP quando há captura |
| Microfone Linux (HFP) | CVSD 8 kHz via `btusb 0.8-barrot8` (P2 SCO clássico + P3 alt 2 + P4 log). mSBC desligado de propósito |
| Volume | `qcy-volume-sync` iguala volume A2DP↔HFP e sobe HFP a 100% em chamada |
| App Windows | PySide6, v0.1.1-beta, em `apps/windows/` (usar venv/Windows; não roda no Linux) |
| MCP | `mcp_server.py` (stdio), em `~/.local/lib`? rodar da raiz do repo; `QCY_H3_BLE_ADDRESS` + `QCY_READ_ONLY` |
| SPP/RFCOMM | **Legado/arquivado** (`legacy/bun-spp/`); nunca foi validado por áudio nem lia resposta |

## Problemas conhecidos (e o que fazer)

1. **LED vermelho intermitente / precisa do carregador para voltar** — ver
   `docs/FALHA-TRAVAMENTO.md` (seção 24/12) e `docs/CHIP-JL7018F.md` §3. O
   manual diz vermelho piscando a cada 10 s = bateria baixa; vermelho fixo =
   carregando; 3 piscadas vermelhas = reset de fábrica deliberado. Usuários
   do QCY H3 relatam "luz vermelha constante, carrega e tira = desbloqueia" e
   firmware update resolveu. Nossa contenção: `WriteGuard` (sem rajadas).
2. **`corrupted SCO packet` no journal** — contador cosmético do alt 2/CVSD;
   validar áudio por tom/voz (não por contador).
3. **Cabo USB-C plugado desliga o rádio BT do fone** — preferir BT para
   controle; USB só para áudio/carga.
4. **mSBC** — impossível neste dongle (sem alt 6, alt 5=49 B < 72 B); não
   religar `bluez5.enable-msbc`.
5. **Endereço BLE** — no Windows é diferente do MAC clássico; no Linux ainda
   não mapeado. Em 24/12, durante chamada HFP ativa, um scan BLE de 8 s não
   anunciou o H3S (só apareceu 1 outro dispositivo) — repetir fora de chamada
   com `tools/linux/qcy-gatt-enum.py` (somente leitura, sem writes) para ver
   o endereço, os serviços GATT (A002/AE00/FD00). Nada foi conectado.
6. **`dmesg` vazio** — usar `journalctl -k -b`.

## Serviços / arquivos instalados

- Sistema: `qcy-btusb-fix.service`/`.timer` (system), hook
  `/etc/pacman.d/hooks/50-qcy-btusb.hook`, `/etc/modprobe.d/btusb-barrot-qcy.conf`.
- User: `qcy-volume-sync.service` → `~/.local/bin/qcy-volume-sync` (cópia de
  `linux/systemd-user/qcy-volume-sync/qcy-volume-sync.sh`).
- Não há mais timers `qcy-mic-*` rodando (os antigos estão em
  `linux/systemd-user/legacy-mic/`, não instalados).

## Repo (como está agora)

```
qcy_h3s/        núcleo Python (rcsp, device, safety, cli) — Linux/Windows
bin/qcy         wrapper da CLI
mcp_server.py   servidor MCP seguro (stdio)
apps/windows/   app PySide6 (v0.1.1-beta) + assets + spec
tools/windows/  ferramentas de áudio do Windows
tools/linux/    scripts de mic/áudio/diagnóstico Linux + frida
linux/          btusb barrot8, wireplumber, modprobe, systemd, udev
docs/           documentação unificada (ver docs/README.md)
analysis/       engenharia reversa e capturas
legacy/         SPP/Bun antigo (arquivado) e btusb barrot6 histórico
tests/          testes Python (sem hardware)
```