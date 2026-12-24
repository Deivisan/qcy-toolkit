# Roadmap / TODO — QCY H3S (repo único)

Última atualização: **24/12/2026** (pós-unificação, auditoria de RE, pesquisa do
chip JL7018F6, nível USB e branch `android-test`).

**Pendências abertas estão rastreadas nas issues do GitHub** (#1–#27; lista no
fim deste arquivo). O checklist abaixo é o mapa técnico; abra/fecha issues ao
validar.

Legenda: [x] feito/verificado · [ ] aberto · [~] parcial · 🔴 bloqueante ·
🟠 alta · 🟡 média · 🔵 pesquisa

## Fase 0 — Segurança do firmware (implementada no núcleo em 24/12)

- [x] 🔴 Cooldown entre TODAS as escritas — `qcy_h3s/safety.py` (`WriteGuard`,
      `min_write_interval=1.5 s`, env `QCY_WRITE_INTERVAL`)
- [x] 🔴 Quarentena pós-destrutivos (`set_ldac` 12 s, `set_multipoint` 12 s,
      `factory_reset` 15 s, `clear_pair` 12 s, `reset_default` 8 s,
      `set_spatial_audio` 8 s)
- [x] 🔴 Modo read-only — `QCY_READ_ONLY=1` ou `--read-only` na CLI
- [x] 🔴 `set_multipoint` e `set_spatial_audio` reclassificados destrutivos
      (confirm token `SET_MULTIPOINT` / `SET_SPATIAL_AUDIO`)
- [x] 🔴 Confirmação explícita para destrutivos (MCP + CLI)
- [x] 🟠 Read-back verificado: ANC, EQ, game mode, tone volume (MCP/CLI)
- [x] 🟠 Rate limit: `send()` serializado + intervalo entre escritas
- [x] 🟠 `_connect` MCP recria cliente morto; nunca repete escrita sozinho
- [x] 🟠 Correlação de resposta RCSP: exige `type=response`, mesmo `opCode` e
      `sn`; timeout/erro limpa pendência
- [x] 🟠 Parser RCSP valida corpo mínimo; `parse_tlv` não devolve parcial
- [x] 🟠 `factory_reset` via BLE documentado como não confiável (fallback:
      VOL+ + VOL- por 10 s)
- [ ] 🟠 Medir em hardware real o intervalo seguro (o 1,5 s é conservador, não
      magic number) e testar 10 escritas espaçadas sem travar (issue #13)
- [ ] 🟠 Reconectar BLE automaticamente após `set_ldac` (aguardar fone voltar
      ~8–12 s e reler `0x23`) — fluxo da GUI, não implementado na CLI (issue #14)

## Fase 1 — Núcleo/CLI/MCP (novo, validado só em simulação até agora)

- [x] Repo único com pacote `qcy_h3s/` (Linux/Windows, bleak)
- [x] CLI `bin/qcy` (state, battery, anc, game, eq, volume, music, ldac,
      multipoint, custom, scan, doctor)
- [x] MCP `mcp_server.py` usando o núcleo, com as travas da Fase 0
- [ ] 🔴 **Primeiro teste Linux ao vivo** (BlueZ/bleak → serviço BLE
      `0000a002`) — NÃO feito em 24/12 (pedido: não mexer no fone). Requer
      `bleak` instalado no Python do host (issue #1)
- [ ] 🟠 Confirmar endereço BLE e mapa GATT do H3S no Linux (A002/AE00/FD00) —
      ver `tools/linux/qcy-gatt-enum.py` (issue #2)
- [ ] 🟠 Corrigir semântica do `0x17` com teste auditivo (ver docs/CHIP §6) (issue #12)
- [x] 🟡 Testes unitários para `safety`, `rcsp`, `device` — 19 passando em 24/12
      (`python3 -m unittest discover -s tests`)
- [~] 🟡 `pyproject.toml` com console script `qcy` configurado; falta validar
      instalação em venv limpo (issue #16)

## Fase 2 — Erros de RE já corrigidos/documentados (auditoria 24/12)

- [x] **SPP antigo**: fonte ausente, binário sem RX, MAC hardcoded, framing
      QCY legado 0xFF (não RCSP) — decompilado via REA, arquivado em
      `legacy/bun-spp/` (ver `analysis/RE-QCY-SPP-RAW.md`)
- [x] Aliases quebrados do `qcy-ctl` (colisões `1`/`3`, next/prev invertidos)
- [x] `h3s_device.set_anc_mode` (payload inválido) → agora índice 0..7 via
      `ANCMode.ALL`
- [x] `get_eq` não inventa bandas ausentes com 0; mapa de botões valida
      múltiplo de 3
- [x] Docs antigos corrigidos: chip JL7018F6 = família JL701N/AC701N, flash
      16 Mbit (2 MB), SRAM 640 KB, USB OTG; Bluetooth: datasheet JL7018F V1.6
      (2024) diz 5.4 QDID 222830, datasheets irmãos JL7012F/JL7014F (2025)
      dizem 6.0 DN Q332415 — ver `CHIP-JL7018F.md` §1.1
- [x] `force_scofix=1` e P1 do btusb documentados como erros (barrot8 atual)
- [x] `dmesg` vazio / `btmon` truncado / `absmax` sem voz / `absmax` como pass
      falso — lições no `TENTATIVAS-SEM-SUCESSO.md`
- [ ] 🟡 Unificar indireta: docs antigos ainda citam caminhos `scripts/...`,
      `bin/qcy-ctl` (agora `tools/linux/...`, `legacy/bun-spp/...`) — revisar
      links quando tocar cada doc (issue #24)
- [ ] 🟡 `docs/POST-REBOOT.md` e `docs/KERNEL-BTUSB-BARROT.md` têm texto
      histórico barrot6/alt3 antes do banner; reescrever corpo se sobrar tempo
      (issue #24)

## Fase 3 — Firmware real (pesquisa) — chip JieLi JL7018F6

- [x] 🔵 Plataforma JieLi AC701N/BR28 estudada a partir de clones (24/12/2026,
      somente leitura): `jielie`, `jl-uboot-tool` (BR28/AC701N "seems to
      work"; loader `br28loader.bin` RAM 0x120000 MengLi), `jl-misctools`,
      `ghidra-jieli` (pi32v2), `Android-JL_OTA`, `fw-Bootloader` (br28),
      `Quicky`, `web-bluetooth-e87` e o blueprint completo de firmware custom
      BLE do `ElectronicCats/jieli-ble-badge-research` (AC707N/BR35) —
      consolidação em `docs/FIRMWARE-JIELI-PLATAFORMA.md`
- [x] 🔵 SDKs oficiais JL701N/AC701N (BR28) públicos no GitLab da JieLi e
      clonáveis sem login: `soundbox/novisualization/ac701n_soundbox_sdk`,
      `JL-Studio/SoundBox/701N/JL701N_SoundBox_1.0.0`,
      `JL-Studio/Leaudio/701N/jl701n_le_audio_2.0.0` (traz `cpu/br28/`, fonte
      RCSP/update, board demo, tools de download earphone/ANC, toolchain
      pi32v2 para Linux); não há SDK de headphone público
- [x] 🔵 Script read-only de enumeração GATT (`tools/linux/qcy-gatt-enum.py`)
      para detectar serviços AE00/FD00/A002 — não escreve nem faz handshake
- [x] 🔵 Nível USB estudado (24/12/2026): USB-C = USB nativo do SoC
      (`3654:4a55`, UAC1+HID, sem MSD/CDC em stock); sem acesso a firmware no
      modo normal; UBOOT 1.00 do Boot ROM acessível via USB_KEY 0x16EF em
      D+/D- (dongle/Pico + breakout USB-C, sem abrir o fone — não testado) ou
      soft-key SCSI (só se houver MSD; indisponível no stock); flash 2 MB
      dumpável/gravável via `jl-uboot-tool --chip br28` (BR28 "seems to work");
      firmware é RTOS JieLi com libs fechadas (`.a`), sem kernel aberto;
      debug/log só via UBOOT ou firmware custom — ver `docs/USB-DEBUG-FIRMWARE.md`
- [x] 🔵 Script read-only `tools/linux/qcy-usb-inspect.sh` (sysfs do USB do
      H3S: interfaces/drivers; confirma ausência de MSD/CDC)
- [ ] 🔵 Com o fone fora de chamada: plugar USB-C e rodar
      `tools/linux/qcy-usb-inspect.sh` para registrar as interfaces reais
      (UAC1+HID; checar se há MSD/CDC oculto) — plugar desliga o rádio BT (issue #7)
- [ ] 🔵 Caminho UBOOT sem abrir o fone: montar breakout USB-C + Pico W
      (USB_KEY 0x16EF) portando o `br35-transporter` do badge para BR28
      (`br28loader.bin` RAM 0x120000, MengLi) — primeiro testar só leitura
      (`read` 0x100, depois dump 2 MB 2× e comparar sha256); nunca write nem
      WRITE_KEY antes de validar dumps (issue #8)
- [ ] 🔵 Se o dump sair: mapear chipkey/isd_config/partições/dual-bank/flag
      de OTA no dump SFC e validar `fwunpack_newfw.py`/`recrypt.py` (issue #9)
- [ ] 🔵 Rodar `tools/linux/qcy-gatt-enum.py` com o fone **fora de chamada** e
      mapear endereço BLE/GATT do H3S (em 24/12, em chamada HFP ativa, o scan
      BLE de 8 s não anunciou o H3S; nada foi conectado) (issue #2)
- [ ] 🔵 **Android (Poco X7 Pro):** capturar HCI snoop + nRF Connect + screenshots
      do app QCY na branch `android-test` (`docs/ANDROID-LAB.md`); atualizar
      achados e voltar para o PC (issue #3)
- [ ] 🔵 Validar `fwunpack_newfw.py`/`repack_ufw.py`/`recrypt.py` num `.ufw` de
      referência da família BR28 (watch DaFit JL701N ou build soundbox) sem
      tocar no H3S (issue #5)
- [ ] 🔵 Estudar o SDK público `jl701n_le_audio_2.0.0` (fonte RCSP/update,
      `earphone/download.bat`, `anc_coeff.bin`) e testar build Linux com a
      toolchain pi32v2 (`/opt/jieli`) (issue #6)
- [ ] 🔵 Dump da flash (2 MB) via **UBOOT USB** (jl-uboot-tool `--chip br28` /
      dongle USB_KEY 0x16EF / pads USBDM/USBDP no USB-C) — ver docs/CHIP §5
      e `docs/USB-DEBUG-FIRMWARE.md` (issue #8)
- [ ] 🔵 Sniffar OTA do app oficial QCY (auth E1 hardcoded; Quarkslab) e obter
      `.ufw` de referência BR28 (issue #4)
- [ ] 🔵 Analisar UFW (uboot/app/VM/flash DB) e mapear campos de NVRAM
      (ANC, EQ, volume, sleep, LED, energia) (issue #9)
- [ ] 🔵 Implementar handshake RcspAuth (6 mensagens raw na AE01/AE02) se for
      pré-requisito de OTA/dump — nunca testar sem firmware de segurança (issue #10)
- [ ] 🔵 Varredura completa de Cmd IDs com read-back (13/99 já lidos) (issue #11)
- [ ] 🔵 Procurar changelog/atualizações oficiais do H3S no app QCY (v1.2.2 é
      a última documentada em review de nov/2025) (issues #3/#4)
- [ ] 🔵 Confirmar o "Bluetooth 6.0" do H3S por homologação/datasheet novo (issue #25)
- [ ] 🔵 Investigar causa do lockup de energia (LED vermelho) com dados
      limpos: cadência do LED, bateria, botões sem PC, versões; ver
      `docs/FALHA-TRAVAMENTO.md` e `docs/CHIP-JL7018F.md` §3 (issue #15)

## Fase 4 — Linux (áudio/mic/kernel)

- [x] `btusb 0.8-barrot8` persistente (script + hook pacman + timer) trazido
      para `linux/btusb/`; `force_scofix=0`; P2+P3(alt2)+P4
- [x] `qcy-volume-sync` trazido para `linux/systemd-user/qcy-volume-sync/`
      (volume A2DP↔HFP + keeper em ligação; drop-in `TimeoutStopSec=5s`)
- [x] WirePlumber `enable-msbc=false` (mSBC impossível no Barrot sem alt 6)
- [x] Scripts de mic/diagnóstico em `tools/linux/` (transcrição por Whisper como
      veredito, teste acústico diferencial)
- [ ] 🟠 Revalidar áudio do mic com o barrot8/alt2 (tom 1500 Hz + voz) numa
      sessão controlada; confirmar que `corrupted SCO` é cosmético (issue #17)
- [x] 🟡 Testar `qcy doctor` no host — rodado em 24/12 (read-only; ok)
- [ ] 🟡 Verificar se `codec`/perfil ativo no PipeWire está em AAC 44.1k e se
      vale trocar para 48k (Windows docs QUALIDADE-MAXIMA) (issue #18)
- [ ] 🔵 A2DP WB / LDAC no Linux com Barrot: limite do dongle <200 kbps;
      alternativa é dongle Realtek/UB500 ou cabo (issue #19)

## Fase 5 — App Windows (apps/windows)

- [x] Unificado no repo; imports apontam para `qcy_h3s`
- [x] 🟠 Guardar chamadas Windows-only de asyncio atrás de `sys.platform == "win32"`
      (feito em 24/12: `apps/windows/app.py` e `ble_worker.py`)
- [ ] 🟠 Adotar `WriteGuard` + confirmação na UI para writes persistentes +
      read-back pós-ação (issue #20)
- [ ] 🟠 UI de LDAC/multipoint com estado "reiniciando" + reconexão (issue #21)
- [ ] 🟡 Rebuild PyInstaller + teste em Windows (issue #22)
- [ ] 🟢 Reclassificar docs/compatibilidade (H3 padrão nunca validado) (issue #23)

## Fase 6 — Higiene do repo

- [x] `.gitignore` deixou de ignorar docs/analysis (todos os .md versionados)
- [ ] 🔴 **Repo é PÚBLICO**: MAC clássico/serial aparecem em ~70 trechos de
      ~30 arquivos versionados — sanitizar para placeholders/env e revisar
      histórico; não commitar capturas cruas (issue #26)
- [x] 🟡 `legacy/` tem README curto explicando o que é legado (bun-spp e
      btusb-barrot6, adicionados em 24/12)
- [ ] 🟢 CI simples (rodar `python3 -m unittest` com bleak/deps) (issue #27)

## Issues do GitHub (rastreamento)

Abertas em 24/12/2026 — fontes da verdade para o andamento:
- [#1](https://github.com/Deivisan/qcy-toolkit/issues/1) — [BLE/Linux] Primeiro teste ao vivo no Linux (bleak/BlueZ → serviço 0000a002)
- [#2](https://github.com/Deivisan/qcy-toolkit/issues/2) — [BLE] Confirmar endereço BLE e mapa GATT do H3S (A002 / AE00 / FD00)
- [#3](https://github.com/Deivisan/qcy-toolkit/issues/3) — [Android] Capturar HCI snoop + nRF Connect do H3S no Poco X7 Pro
- [#4](https://github.com/Deivisan/qcy-toolkit/issues/4) — [Firmware] Sniffar OTA oficial QCY (E1–E8/auth) e obter .ufw de referência
- [#5](https://github.com/Deivisan/qcy-toolkit/issues/5) — [Firmware] Validar fwunpack_newfw / recrypt / repack em .ufw de referência BR28
- [#6](https://github.com/Deivisan/qcy-toolkit/issues/6) — [Firmware] Compilar o SDK público JL701N LeAudio 2.0.0 (BR28) no Linux
- [#7](https://github.com/Deivisan/qcy-toolkit/issues/7) — [USB] Inspecionar o USB-C do H3S fora de chamada (qcy-usb-inspect.sh)
- [#8](https://github.com/Deivisan/qcy-toolkit/issues/8) — [USB/Firmware] Dump da flash (2 MB) via UBOOT sem abrir o fone (USB_KEY 0x16EF / BR28)
- [#9](https://github.com/Deivisan/qcy-toolkit/issues/9) — [Firmware] Analisar o dump: chipkey, isd_config, partições, dual-bank, OTA/NVRAM
- [#10](https://github.com/Deivisan/qcy-toolkit/issues/10) — [Firmware] Implementar handshake RcspAuth (6 mensagens) — só se necessário para OTA
- [#11](https://github.com/Deivisan/qcy-toolkit/issues/11) — [BLE] Varredura completa de Cmd IDs com read-back (13/99 respondem)
- [#12](https://github.com/Deivisan/qcy-toolkit/issues/12) — [BLE] Validar semântica do ANC (0x17) com teste auditivo
- [#13](https://github.com/Deivisan/qcy-toolkit/issues/13) — [BLE] Medir intervalo seguro entre escritas (1,5 s é conservador) e 10 escritas espaçadas
- [#14](https://github.com/Deivisan/qcy-toolkit/issues/14) — [BLE/CLI] Reconexão automática após set_ldac/multipoint (8–12 s) e re-read do estado
- [#15](https://github.com/Deivisan/qcy-toolkit/issues/15) — [Firmware/Research] Investigar lockup de energia (LED vermelho) com dados limpos
- [#16](https://github.com/Deivisan/qcy-toolkit/issues/16) — [CLI] Empacotar/validar instalação instalável (pyproject + console script qcy)
- [#17](https://github.com/Deivisan/qcy-toolkit/issues/17) — [Linux áudio] Revalidar o microfone com btusb 0.8-barrot8 / alt2 (tom 1500 Hz + voz/Whisper)
- [#18](https://github.com/Deivisan/qcy-toolkit/issues/18) — [Linux áudio] Verificar codec/perfil ativo no PipeWire e testar 48 kHz × AAC 44,1
- [#19](https://github.com/Deivisan/qcy-toolkit/issues/19) — [Linux áudio] A2DP HD (LDAC/AAC 256k+) com Barrot: limite do dongle e alternativas
- [#20](https://github.com/Deivisan/qcy-toolkit/issues/20) — [Windows] App: WriteGuard + confirmação na UI para writes persistentes + read-back pós-ação
- [#21](https://github.com/Deivisan/qcy-toolkit/issues/21) — [Windows] UI LDAC/multipoint: estado 'reiniciando' + reconexão automática
- [#22](https://github.com/Deivisan/qcy-toolkit/issues/22) — [Windows] Rebuild PyInstaller e teste do app em Windows
- [#23](https://github.com/Deivisan/qcy-toolkit/issues/23) — [Docs] Reclassificar compatibilidade H3 × H3S (H3 padrão nunca validado)
- [#24](https://github.com/Deivisan/qcy-toolkit/issues/24) — [Docs] Limpar referências antigas (scripts/..., bin/qcy-ctl) e reescrever textos históricos barrot6/alt3
- [#25](https://github.com/Deivisan/qcy-toolkit/issues/25) — [Research] Confirmar o 'Bluetooth 6.0' do H3S (homologação/recursos)
- [#26](https://github.com/Deivisan/qcy-toolkit/issues/26) — [Privacidade] Sanitizar MAC/serial/segredos no repo público e revisar histórico
- [#27](https://github.com/Deivisan/qcy-toolkit/issues/27) — [Repo/CI] CI simples: rodar unittest em push/PR
