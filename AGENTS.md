# AGENTS.md — QCY H3S (repo único: controle RCSP + Linux áudio/kernel + app Windows)

> **Este repo é o núcleo de inteligência do QCY H3S.** Em 24/12/2026 os repos
> `Deivisan/qcy-toolkit` (Linux/SPP/kernel/mic/RE) e `Deivisan/qcy-h3s-windows`
> (app PySide6 + protocolo RCSP/BLE validado) foram unificados aqui (história do
> windows importada via merge `22964ee`, base `071102a`). O contexto do fone
> mora aqui e em `docs/`; contextos de outros repos ficam nos AGENTS.md deles.

## 1. Estado atual (verificado 24/12/2026 — somente leitura; fone NÃO foi tocado)

| Item | Valor |
|---|---|
| SO | Arch Linux · kernel **`7.3.9-1-cachyos`** |
| Desktop | **Umbriel** (`XDG_CURRENT_DESKTOP=umbriel`) + Noctalia (Wayland) |
| Áudio | PipeWire **1.6.12**, WirePlumber **1.6.12**, `bluetooth.service` ativo |
| Dongle | UGREEN/Barrot **`33fa:0012`** (`hci0`) |
| btusb | **`0.8-barrot8`** em `/lib/modules/7.3.9-1-cachyos/updates/dkms/btusb.ko`; instalado por `linux/btusb/qcy-btusb-fix` + hook pacman + timer; `force_scofix=0`, `enable_autosuspend=0` |
| WirePlumber | `~/.config/wireplumber/wireplumber.conf.d/51-qcy-h3s-bt.conf`: `bluez5.enable-msbc = false`, autoswitch HFP = true |
| Serviço user | `qcy-volume-sync.service` **active** (volume A2DP↔HFP + keeper `parec` em ligação) |
| H3S clássico | `84:AC:60:05:55:2C` — **conectado/pareado**, bateria **70%** (BlueZ) |
| Default sink/source | `bluez_output.84_AC_60_05_55_2C.1` / `bluez_input.84:AC:60:05:55:2C` |
| Firmware | `30 03 00 01 08` (v1.2.2 em review nov/2025) |
| Python | 3.14.10; `mcp` 1.30; `bleak` instalado em `--user` (24/12) |
| Controle BLE no Linux | **ainda não testado** (Deivi pediu "não mexa nele ainda") |

Detalhe completo em `docs/ESTADO-ATUAL.md`. O PC é o DeiviHome (Ryzen 7 5700G,
32 GiB, Vega 8 + RX 550, ver `~/Projetos/DeiviHome/PC.md`).

## 2. Como o controle real funciona (BLE RCSP/JieLi)

- Transporte validado (Windows, app PySide6): **BLE GATT** serviço
  `0000a002-0000-1000-8000-00805f9b34fb`, escrita
  `00000001-0000-1000-8000-00805f9b34fb`, notify
  `00000002-0000-1000-8000-00805f9b34fb`. Framing **RCSP**:
  `FE DC BA | flag | opCode | len(BE16) | [status se response] | sn | [xmOp se op=1] | params | EF`.
- Handshake obrigatório pós-conexão: `NOTIFY_COMMUNICATION_WAY` opCode `0x0B`,
  params `00 00`.
- OpCodes: `0x03` GET_TARGET_INFO, `0x07` GET_SYS_INFO, `0x0B`
  NOTIFY_COMMUNICATION_WAY, `0xC0` SET_ADV_INFO, `0xC1` GET_ADV_INFO,
  `0xFF` CUSTOM (subcomando no 1º byte: `0x17` ANC, `0x22` EQ, `0x23` LDAC,
  `0x24` multipoint, `0x2D` spatial, `0x2E` music mode, `0x2F` battery,
  `0x30` version, `0x08` volume, `0x04` music, `0xFE 0x01 <id>` leitura...).
- **Validado no H3S**: bateria (ADV tipo 0), ANC 8 modos (`ANCMode.ALL`),
  game mode via SET_ADV_INFO tipo 5, EQ 10 bandas (SET+GET, com fragmentação
  por MTU), mapa de botões (GET_ADV_INFO tipo 2; gravar = SET_ADV_INFO tipo 2
  com a lista COMPLETA; `0x2B` não responde), versão `0x30`, LDAC `0x23`,
  multipoint `0x24`, spatial sound `0x2D`.
- **Limitações medidas**: só **13 de 99** cmd IDs respondem `FE 01 <id>`
  (lista em `docs/PROTOCOLO-LEITURAS.md`); `GET 0x17` **ecoa** o último SET →
  leitura não é prova de aplicação (falta teste auditivo); a semântica do
  `0x17` do H3S difere do doc genérico Quicky (ver `docs/CHIP-JL7018F.md` §6).
- **SPP/RFCOMM antigo é legado e não confiável** (`legacy/bun-spp/`): o
  binário usava framing QCY legado `0xFF` (não RCSP), não lia resposta, tinha
  MAC pessoal hardcoded. Decompilado via REA em `analysis/RE-QCY-SPP-RAW.md`.
  Não ressuscitar sem montar frame RCSP e ler resposta.

## 3. Regras de segurança (não são sugestões)

1. **O fone trava** (LED vermelho/estado de carga, botões mortos, comandos
   ignorados) depois de rajadas de escritas persistentes, de comando durante
   reinício ou de dois clientes BLE. Recupera com ciclo USB-C ou reset de
   hardware (`VOL+` + `VOL-` por 10 s — apaga pareamento). Ver
   `docs/FALHA-TRAVAMENTO.md` e `docs/CHIP-JL7018F.md` §3. A hipótese de
   "NVRAM corrompida" **não é provada**; o sintoma também é relatado na linha
   QCY H3 sem nosso app (resolvido por update de firmware em um relato).
2. **Um cliente BLE por vez.** Processo pendurado segurando o link faz scan
   devolver 0 dispositivos (erro enganoso "não encontrado"). Matar órfãos de
   `mcp_server.py` antes de concluir morte do fone.
3. **Nunca empilhar escritas.** O `WriteGuard` (`qcy_h3s/safety.py`) impõe
   ≥1,5 s entre escritas e quarentena de 8–15 s em destrutivos (`set_ldac`,
   `set_multipoint`, `reset_default`, `clear_pair`, `factory_reset`,
   `set_spatial_audio`). Não contornar/cortar o guard.
4. **Destrutivos exigem confirmação explícita** (`confirm="SET_LDAC"` no MCP,
   `--confirm SET_LDAC` na CLI) **e** ok do Deivi. `set_ldac` reinicia o fone
   (~8–12 s, derruba A2DP). `factory_reset` via BLE **não é confiável** (deu
   OK sem resetar em 02/11/2026) — fallback é VOL+ + VOL- 10 s.
5. **Modo read-only**: `QCY_READ_ONLY=1` ou `--read-only` bloqueia qualquer
   escrita no guard. Usar em exploração.
6. **Read-back**: o firmware responde `status=0` para comandos que ignora.
   Onde há GET, ler de volta (ANC/EQ/game/tone vol). Não afirmar sucesso sem
   leitura (e para ANC, sem teste auditivo).
7. **Durante reinício** (`set_ldac`, `multipoint`): não mandar nada; aguardar
   cooldown, reconectar e reler.
8. **LED vermelho** (manual QCY): pisca a cada 10 s = bateria baixa; fixo =
   carregando; branco fixo = carga completa; vermelho/branco alternando =
   pareamento; 3 piscadas vermelhas = reset de fábrica deliberado. Não
   confundir piscada espontânea com reset.
9. **Cabo USB-C plugado desliga o rádio BT do fone** (usa áudio USB). Para
   controlar por BT, cabo fora.
10. **Linux áudio**: NUNCA religar `force_scofix=1` (sobrescreve `sco_mtu`
    255→64 e quebra o mic). NUNCA religar `bluez5.enable-msbc` (dongle Barrot
    sem alt 6; HFP = CVSD 8 kHz). NÃO forçar perfil HFP permanente nem criar
    daemons/timers segurando captura (o único keeper permitido é o
    `qcy-volume-sync` em ligação, documentado).
11. **`dmesg` retorna vazio** — use `journalctl -k -b`. **`btmon` trunca
    linhas** — não contar eventos com grep simples. **`absmax`/rms não provam
    mic** — validar por tom 1500 Hz (teste acústico diferencial) ou
    transcrição (Whisper, `tools/linux/qcy-mic-transcribe.sh`).
12. **Push** só com ok do Deivi (exceto quando ele pedir/alterar branches
    explicitamente). Chaves/MAC/serial nunca em output/commit novo — **o remote
    `Deivisan/qcy-toolkit` é PÚBLICO** (há MAC antigo em docs/scripts a
    sanitizar, issue #26). Capturas BLE cruas (`btsnoop`, bugreport) contêm
    MAC/segredos e **não** vão para o repo; usar `captures/` ignorado.
12a. **USB-C**: o conector é o USB nativo do JL7018F6 (stock: `3654:4a55`,
    UAC1+HID; plugar desliga o rádio BT; não expõe MSD/CDC). Nível UBOOT USB
    é acesso total a flash/RAM via Boot ROM (USB_KEY 0x16EF), com risco de
    brick se gravar errado. **NUNCA** usar `WRITE_KEY`/`FC12` (OTP
    irreversível); dump só leitura primeiro, sempre 2× e comparar sha256; não
    tentar USB_KEY/UBOOT no fone sem ok e sem adaptador validado — ver
    `docs/USB-DEBUG-FIRMWARE.md`.
13. **Não mexer no fone conectado sem pedido explícito** ("não mexa nele
    ainda"). Leitura de estado do SO (`bluetoothctl info`, `qcy doctor`) é ok.

## 4. Estrutura do repo

```
qcy_h3s/            núcleo Python cross-platform (Linux BlueZ / Windows WinRT, bleak)
  rcsp.py           framing RCSP, Packet, parse_tlv, AdvType/OpCode
  device.py         H3SDevice: connect/scan/commands + guard + read-back helpers
  safety.py         WriteGuard: read-only, pacing, quarentena, confirmação
  cli.py, __main__  CLI (python -m qcy_h3s / bin/qcy)
bin/qcy             wrapper da CLI
mcp_server.py       MCP stdio seguro (tools + confirm + cooldown + read-only)
apps/windows/       app PySide6 v0.1.1-beta (app.py, main_window.py, ble_worker.py, spec, assets)
tools/windows/      audio_doctor/enhancements/format, monitor_audio_gaps, build_icon, screenshots
tools/linux/        scripts de mic/áudio/diagnóstico (transcrição, probe, recover, frida)
linux/              btusb/qcy-btusb-fix (barrot8), wireplumber, modprobe, systemd-user, udev
docs/               documentação unificada — índice em docs/README.md
analysis/           RE: protocolo legado, Quicky, REA do binário SPP, capturas
legacy/             bun-spp (SPP/Bun antigo) e btusb-barrot6 (histórico)
tests/              testes Python sem hardware (19 passando em 24/12)
```

**Stack:** o núcleo validado em hardware é Python + bleak (veio do app Windows);
o CLI Bun/TS antigo não funcionava (imports ausentes, SPP sem validação) e está
arquivado em `legacy/bun-spp/`. Scripts de sistema em bash; app Windows PySide6.
(Portar o núcleo para Bun não é prioridade e arriscaria perder a validação.)

## 5. Comandos úteis

```bash
./bin/qcy doctor                      # diagnóstico host Linux, NÃO conecta no fone
python3 tools/linux/qcy-gatt-enum.py  # GATT discovery read-only (sem writes)
tools/linux/qcy-usb-inspect.sh        # USB sysfs do H3S (read-only; cabo desliga BT)
./bin/qcy scan                        # BLE scan (quando for testar)
export QCY_H3_BLE_ADDRESS="AA:BB:CC:DD:EE:FF"
./bin/qcy state | battery | anc adaptive | game on | eq get | music next
./bin/qcy --confirm SET_LDAC ldac off
QCY_READ_ONLY=1 ./bin/qcy --read-only state
python3 mcp_server.py                 # MCP stdio
python3 -m unittest discover -s tests -v
sudo linux/btusb/qcy-btusb-fix --all  # (re)instala btusb barrot8 nos kernels
tools/linux/qcy-mic-transcribe.sh     # veredito de mic por transcrição
```

## 6. Erros de RE que cometemos (e o que ficou corrigido)

| Erro | Onde/detalhe | Correção/estado |
|---|---|---|
| Achar que SPP/RFCOMM era o controle validado do H3S | README/AGENTS antigos; binário `qcy-spp-raw` mandava QCY legado `0xFF`, sem RX, MAC hardcoded | Arquivado em `legacy/bun-spp/`; REA em `analysis/RE-QCY-SPP-RAW.md`; H3S usa RCSP BLE (`0000a002`) |
| Aliases/mapas errados no `qcy-ctl` | `1`/`3` inalcançáveis (colisão no case) e next/prev trocados | Não usar; CLI nova usa 1=play,2=pause,3=prev,4=next |
| `set_anc_mode(mode)` do `h3s_device` mandava payload inválido | `[17 03 01 01 <índice>]` (índice no lugar errado) | Agora `set_anc_mode(idx)` usa `ANCMode.ALL[idx]`; `set_mode(bytes)` p/ bruto |
| `set_tone_volume` com payload de 1 byte nunca funcionou | H3S exige `[1D 02 vol 00]`, faixa 0..8 | Corrigido (já no Windows) + teste |
| `sync_time` mandava `month+1` | Dezembro virava mês 13 | Corrigido + teste |
| `get_eq` preenchia bandas ausentes com 0 | inventava estado | Agora leitura incompleta → `None` |
| `get_key_settings` aceitava resto incompleto | regra de 15 triplas | Valida múltiplo de 3 |
| `GET 0x17` tratado como prova | firmware ecoa qualquer payload | Documentado; `ANCMode.from_params` rejeita fora da tabela; falta teste auditivo |
| "Escritas na NVRAM corromperam o fone" | POST-MORTEM 02/11 afirmava; revisão 16/12 mostrou falta de nexo; relato de H3 sem nosso app | Rebaixado a hipótese; `WriteGuard` obrigatório; causa detalhada em `docs/FALHA-TRAVAMENTO.md` |
| `force_scofix=1` quebrava o mic | sobrescreve `sco_mtu` 255→64 | `=0` (nunca religar) |
| P1 do btusb (`hci_conn_num` SCO+ESCO) tinha premissa falsa | somava 2× e corrompia índice de altsetting | Removido; barrot8 usa P2+P3 alt2+P4 |
| Altsetting do Barrot: "alt 3 (barrot6)" virou "alt 2 (barrot8)" | H3S negocia CVSD 16-bit (48 B/3 ms); alt 2 (17 B) cabe em 3 frames | Docs atualizados com banner; script barrot8 é o atual; contador `corrupted SCO` é cosmético |
| `dmesg` vazio → "0 erro" falso | buffer restrito | Usar `journalctl -k -b` |
| `btmon | grep -c` truncado → "45% de falha" falso | largura do terminal | Não contar; parse tolerante |
| `absmax`/rms como prova de mic (PASS e FAIL falsos) | ruído sem voz | Teste acústico + Whisper |
| Daemons/timers próprios segurando HFP por dias | item 23 TENTATIVAS | Removidos; só `qcy-volume-sync` (documentado) |
| Docs do chip erradas | "família AC70/JL70", "flash 8/16", "BT 5.3/6.0" | `docs/CHIP-JL7018F.md`: JL701N/AC701N, F6=16 Mbit (2 MB), SRAM 640 KB, BT 5.4 (datasheet), USB OTG |
| Fonte do binário SPP nunca versionada | clean clone não reconstruía | Reconstruída por REA em `legacy/bun-spp/qcy-spp-raw.recovered.c` |

## 7. Chip (resumo; detalhe em `docs/CHIP-JL7018F.md`)

JieLi **JL7018F6** — **genérico** da linha **JL701N/AC701N (BR28)** (teardown
H3S; datasheet V1.6). DSP dual-core 32-bit 160 MHz + FPU, 640 KB SRAM,
**2 MB** flash integrada (sufixo 6 = 16 Mbit), USB OTG full-speed (pinos
USBDM/USBDP 29/30 → USB-C), PMU de carga até 200 mA, ANC 750 kHz, QFN-40 5×5.
Bluetooth: datasheet JL7018F V1.6 (ago/2024) diz **5.4** (QDID 222830); datasheets
irmãos de 2025 (JL7012F V2.2 / JL7014F V1.3) dizem **6.0** (DN Q332415) e a QCY
anuncia 6.0 — sem datasheet JL7018F 6.0 público: tratar "6.0" como qualificação
de stack/SDK, não garantia de recursos 6.0 (`docs/CHIP-JL7018F.md` §1.1).

RCSP, UFW, autenticação E1, UBOOT/USB download são da plataforma JieLi (valem
para outros fones); o firmware da QCY define subcomandos/limites do H3S.
**SDKs oficiais do AC701N/BR28 são públicos no GitLab da JieLi** (clone anônimo:
`JL-Studio/Leaudio/701N/jl701n_le_audio_2.0.0` com `cpu/br28`, fonte RCSP,
`earphone/download.bat`, ANC; `JL-Studio/SoundBox/701N/JL701N_SoundBox_1.0.0`;
`soundbox/novisualization/ac701n_soundbox_sdk`) e o `jl-uboot-tool` lista
**BR28 "seems to work"** (loader `br28loader.bin` RAM 0x120000). O
`ElectronicCats/jieli-ble-badge-research` (AC707N/BR35) é o blueprint validado
de dump USB → repack `.ufw` → OTA BLE custom (outro chip, mesma arquitetura).
Detalhes em `docs/FIRMWARE-JIELI-PLATAFORMA.md`. Dump do H3S via UBOOT USB
(`--chip br28`, USB_KEY 0x16EF) é viável em tese — **não tentado**. Auth RCSP
(Quarkslab/E1, chaves hardcoded) é necessária para OTA, **não** para os
comandos de controle. NUNCA usar `WRITE_KEY`/OTP (irreversível).
**USB-C**: é o USB nativo do JL7018F6 (stock `VID 3654:4A55` UAC1+HID, sem
MSD/CDC; plugar desliga o rádio BT); não dá firmware no modo normal; o Boot ROM
expõe UBOOT 1.00 via USB_KEY 0x16EF em D+/D- (dongle/Pico + breakout USB-C,
sem abrir o fone — não testado). Acesso em UBOOT: flash 2 MB R/W, RAM R/W,
jump/`jlrunner`; BR28 "seems to work". Firmware = RTOS JieLi com libs fechadas
(`cpu.a`, `btctrler.a`, `btstack.a`…), **não há kernel aberto reescrevível**;
dá para recompilar app em cima das libs (em tese). Debug/log só via UBOOT ou
firmware custom — ver `docs/USB-DEBUG-FIRMWARE.md`.

## 8. TODO / pendências

Mapa técnico em `docs/ROADMAP.md` (atualizado 24/12) e **issues #1–#27 no
GitHub** (lista no fim do ROADMAP). Aberto principal: primeiro teste BLE ao
vivo no Linux (#1), endereço/GATT via Android/Linux (#2/#3), dump de firmware
via UBOOT USB (#8), semântica auditiva do ANC (#12), lockup de energia (#15),
UI LDAC/multipoint + reconexão no app Windows (#20–#22), sanitização do repo
público (#26).

### Branch `android-test` — laboratório no Poco X7 Pro (24/12)

- Branch **exclusiva para clonar no celular** (Termux + QCY Audio + nRF
  Connect) e validar capturas; documentação completa em
  `docs/ANDROID-LAB.md` **dessa branch** (link:
  <https://github.com/Deivisan/qcy-toolkit/blob/android-test/docs/ANDROID-LAB.md>).
- O que fazer lá: HCI snoop log (`btsnoop_hci.log`), nRF Connect (scan +
  services, somente leitura), screenshots do app QCY; rodar
  `tools/android/qcy-btsnoop-extract.sh` + `qcy-btsnoop-analyze.py`; commitar
  só achados sanitizados (capturas cruas ficam em `captures/`, ignorado).
- Fluxo: clonar `android-test` no celular → capturar/analisar → push na
  `android-test` (ou copiar achados para o PC) → no PC revisar/mergear na
  `main` depois de validar. Não começar teste em chamada nem com o fone em uso.
- Issues relacionadas: #2, #3, #4, #11, #12, #26.

## 9. Regras de commit

Commits atômicos `feat/fix/docs/chore(scope): resumo`. Mensagem em PT-BR.
Não commitar segredos/MAC pessoal novo; `apk/` e caches no `.gitignore`.
YOLO no local; push só com ok.

## 10. Notas desta sessão (24/12/2026)

- Unificação dos repos + reorganização completa + correções do núcleo.
- 19 testes passam sem hardware; `qcy doctor` ok; nenhum comando BLE enviado
  ao H3S (respeitando "não mexa nele ainda").
- 2ª rodada (24/12): pesquisa profunda da plataforma JieLi com clones
  (jielie, jl-uboot-tool, jl-misctools, ghidra-jieli, badge research,
  Android-JL_OTA, fw-Bootloader, Quicky, web-bluetooth-e87) + SDKs públicos
  JL701N/BR28; verificação do "Bluetooth 6.0" (5.4 no datasheet V1.6 de
  2024; 6.0 nos datasheets 2025 da família; sem datasheet JL7018F 6.0);
  blueprint de firmware custom BLE (AC707N/BR35) documentado em
  `docs/FIRMWARE-JIELI-PLATAFORMA.md`; script read-only
  `tools/linux/qcy-gatt-enum.py`. Durante chamada HFP o scan BLE de 8 s não
  anunciou o H3S — nenhuma conexão/write foi feita; fone não foi tocado.
- 3ª rodada (24/12): nível USB estudado — USB-C é USB nativo do SoC
  (`3654:4a55` UAC1+HID, sem MSD/CDC em stock, confirmado pelo journal de
  24/12 07:39); UBOOT 1.00 no Boot ROM acessível por USB_KEY 0x16EF em
  D+/D- (adaptador USB-C + Pico/dongle, sem abrir); soft-key SCSI existe no
  SDK mas só com MSD (indisponível em stock); flash/UBOOT via `jl-uboot-tool
  --chip br28`; firmware é RTOS proprietário com libs fechadas (sem kernel
  reescrevível); sem BT+USB simultâneo em stock, debug só via UBOOT ou FW
  custom. Ver `docs/USB-DEBUG-FIRMWARE.md` + `tools/linux/qcy-usb-inspect.sh`.
- Web pesquisa do chip (JL7018F datasheet V1.6/V1.1), manual QCY, relato H3
  (Reddit), Quarkslab (auth), jl-uboot-tool, ElectronicCats, Quicky.
- REA/Ghidra decompilou o `qcy-spp-raw` antigo e confirmou o problema.