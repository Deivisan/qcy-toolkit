# Roadmap / TODO — QCY H3S (repo único)

Última atualização: **24/12/2026** (pós-unificação dos repos `qcy-toolkit` +
`qcy-h3s-windows`, auditoria de RE e pesquisa do chip JL7018F6).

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
      magic number) e testar 10 escritas espaçadas sem travar
- [ ] 🟠 Reconectar BLE automaticamente após `set_ldac` (aguardar fone voltar
      ~8–12 s e reler `0x23`) — fluxo da GUI, não implementado na CLI

## Fase 1 — Núcleo/CLI/MCP (novo, validado só em simulação até agora)

- [x] Repo único com pacote `qcy_h3s/` (Linux/Windows, bleak)
- [x] CLI `bin/qcy` (state, battery, anc, game, eq, volume, music, ldac,
      multipoint, custom, scan, doctor)
- [x] MCP `mcp_server.py` usando o núcleo, com as travas da Fase 0
- [ ] 🔴 **Primeiro teste Linux ao vivo** (BlueZ/bleak → serviço BLE
      `0000a002`) — NÃO feito em 24/12 (pedido: não mexer no fone). Requer
      `bleak` instalado no Python do host.
- [ ] 🟠 Confirmar endereço BLE no Linux (no Windows o endereço GATT difere do
      MAC clássico `84:AC:60:05:55:2C`; no Linux o BlueZ pode usar o mesmo ou
      random — ver `bluetoothctl`/scan)
- [ ] 🟠 Corrigir semântica do `0x17` com teste auditivo (ver docs/CHIP §6)
- [ ] 🟡 Testes unitários para `safety`, `rcsp`, `device` (feito na unificação:
      ver `tests/`; rodar com `python3 -m unittest discover -s tests`)
- [ ] 🟡 Empacotar com `pyproject.toml` instalável (console script `qcy`)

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
      16 Mbit (2 MB), SRAM 640 KB, BT 5.4 (não 6.0), USB OTG
- [x] `force_scofix=1` e P1 do btusb documentados como erros (barrot8 atual)
- [x] `dmesg` vazio / `btmon` truncado / `absmax` sem voz / `absmax` como pass
      falso — lições no `TENTATIVAS-SEM-SUCESSO.md`
- [ ] 🟡 Unificar indireta: docs antigos ainda citam caminhos `scripts/...`,
      `bin/qcy-ctl` (agora `tools/linux/...`, `legacy/bun-spp/...`) — revisar
      links quando tocar cada doc
- [ ] 🟡 `docs/POST-REBOOT.md` e `docs/KERNEL-BTUSB-BARROT.md` têm texto
      histórico barrot6/alt3 antes do banner; reescrever corpo se sobrar tempo

## Fase 3 — Firmware real (pesquisa) — chip JieLi JL7018F6

- [ ] 🔵 Dump da flash (2 MB) via **UBOOT USB** (jl-uboot-tool / dongle
      USB_KEY 0x16EF / test points USBDM/USBDP no USB-C) — ver docs/CHIP §5
- [ ] 🔵 Sniffar OTA do app oficial QCY (auth E1 hardcoded; Quarkslab)
- [ ] 🔵 Analisar UFW (uboot/app/VM/flash DB) e mapear campos de NVRAM
      (ANC, EQ, volume, sleep, LED, energia)
- [ ] 🔵 Implementar handshake RcspAuth (6 mensagens raw na AE01/AE02) se for
      pré-requisito de OTA/dump — nunca testar sem firmware de segurança
- [ ] 🔵 Varredura completa de Cmd IDs com read-back (13/99 já lidos)
- [ ] 🔵 Procurar changelog/atualizações oficiais do H3S no app QCY (v1.2.2 é
      a última documentada em review de nov/2025)
- [ ] 🔵 Investigar causa do lockup de energia (LED vermelho) com dados
      limpos: cadência do LED, bateria, botões sem PC, versões; ver
      `docs/FALHA-TRAVAMENTO.md` e `docs/CHIP-JL7018F.md` §3

## Fase 4 — Linux (áudio/mic/kernel)

- [x] `btusb 0.8-barrot8` persistente (script + hook pacman + timer) trazido
      para `linux/btusb/`; `force_scofix=0`; P2+P3(alt2)+P4
- [x] `qcy-volume-sync` trazido para `linux/systemd-user/qcy-volume-sync/`
      (volume A2DP↔HFP + keeper em ligação; drop-in `TimeoutStopSec=5s`)
- [x] WirePlumber `enable-msbc=false` (mSBC impossível no Barrot sem alt 6)
- [x] Scripts de mic/diagnóstico em `tools/linux/` (transcrição por Whisper como
      veredito, teste acústico diferencial)
- [ ] 🟠 Revalidar áudio do mic com o barrot8/alt2 (tom 1500 Hz + voz) numa
      sessão controlada; confirmar que `corrupted SCO` é cosmético
- [ ] 🟡 Testar `qcy doctor` no host e documentar saída esperada
- [ ] 🟡 Verificar se `codec`/perfil ativo no PipeWire está em AAC 44.1k e se
      vale trocar para 48k (Windows docs QUALIDADE-MAXIMA)
- [ ] 🔵 A2DP WB / LDAC no Linux com Barrot: limite do dongle <200 kbps;
      alternativa é dongle Realtek/UB500 ou cabo

## Fase 5 — App Windows (apps/windows)

- [x] Unificado no repo; imports apontam para `qcy_h3s`
- [ ] 🟠 Guardar chamadas Windows-only de asyncio atrás de `sys.platform == "win32"`
      (hoje `app.py`/`ble_worker.py` chamam `WindowsSelectorEventLoopPolicy`
      sem guarda — quebra se rodar no Linux)
- [ ] 🟠 Adotar `WriteGuard` (o device já usa por padrão; conferir UI)
- [ ] 🟠 UI de LDAC/multipoint com estado "reiniciando" + reconexão (PROXIMA-SESSAO)
- [ ] 🟡 Aviso/confirm na UI antes de writes persistentes
- [ ] 🟡 `get_state`/read-back na GUI pós-ação
- [ ] 🟡 Rebuild PyInstaller + teste em Windows
- [ ] 🟢 Reclassificar docs/compatibilidade (H3 padrão nunca validado)

## Fase 6 — Higiene do repo

- [x] `.gitignore` deixou de ignorar docs/analysis (todos os .md versionados)
- [ ] 🟡 Remover MAC pessoal de exemplos/código onde der (env
      `QCY_H3_BLE_ADDRESS`); o MAC clássico ainda aparece em scripts/AGENTS
      como referência da máquina do Deivi — aceitável em repo privado, mas
      documentar
- [ ] 🟡 `legacy/` tem README curto explicando o que é legado
- [ ] 🟢 CI simples (rodar `python3 -m unittest` com bleak/deps)