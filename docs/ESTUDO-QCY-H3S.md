# Estudo: QCY H3S — Firmware, Protocolo e Lições (02/11/2026)

> ⚠️ **24/12/2026:** ver `docs/CHIP-JL7018F.md`. O chip é genérico da linha
> JL701N/AC701N (não exclusivo da QCY). A seção 3.1 ("formato correto" do 0x17
> vindo do Quicky) **não** foi confirmada no H3S: o app Windows funcional usa
> os bytes de `ANCMode.ALL` (layout H3S observado) e o GET 0x17 ecoa o último SET,
> então leitura não serve de prova — falta teste auditivo. Trate a tabela do
> Quicky como referência de outro firmware, não como verdade do H3S.

Documento de estudo profundo. **Não reconstruir ainda.** Primeiro entender, depois agir.

---

## 1. Hardware confirmado

| Item | Valor | Fonte |
|------|-------|-------|
| SoC | Jieli **JL7018F6** (família **JL701N / AC701N**; marcação `JL701Nx`) | Teardown goughlui.com, PCB `H3S_JL7018F_V00`, datasheet V1.6 |
| Modelo interno | BH23H3S | NamuWiki |
| Amplificador | HT97226 | Teardown |
| Driver | 40mm dinâmico + tweeter 13mm | QCY spec |
| Bluetooth | **5.4** no datasheet V1.6 (V1.1 dizia 5.3); "6.0" é marketing/stack | Datasheet JL7018F V1.6 |
| Flash | **16 Mbit = 2 MB** (sufixo `6` = 16 Mbit) | Datasheet, seção IC Marking |
| RAM | **640 KB SRAM** + 32 KB ICache + 16 KB DCache | Datasheet V1.1 |
| USB | 1× USB OTG full-speed (D+/D- nos pinos 29/30; também é o UBOOT) | Datasheet |
| DAC | 24-bit/384 kHz, SNR 113 dB | Datasheet |
| Codecs suportados pelo SoC | SBC, AAC, LC3, LDAC, LHDC | Datasheet |
| ANC | Híbrido FF+FB, engine 750 kHz | Datasheet |
| Firmware atual | v1.2.2 (nov/2025) / BLE raw `30 03 00 01 08` | Review goughlui, BLE read |
| OTA | RCSP over BLE, formato UFW | SDK Jieli |

**Nota crítica:** O chip é BT 5.3, mas o produto anuncia BT 6.0. A diferença é stack/firmware. Isso significa que capacidades de BT 6.0 podem ser parcialmente marketing.

---

## 2. Protocolo RCSP — o que sabemos

### 2.1 GATT Services (H3S usa RCSP/Jieli, não o protocolo QCY padrão)

| Service | UUID | Uso |
|---------|------|-----|
| RCSP main | `0000a002-0000-1000-8000-00805f9b34fb` | Comandos RCSP |
| Write | `00000001-0000-1000-8000-00805f9b34fb` | Envio de comandos |
| Notify | `00000002-0000-1000-8000-00805f9b34fb` | Respostas/notificações |

**Handshake obrigatório:** `NOTIFY_COMMUNICATION_WAY` (op 11), params `00 00` — deve ser enviado após conectar.

### 2.2 Framing RCSP (wire-level)

```
[FE DC BA]  header (3B)
[flag]      1B  bit7 = type (0=response, 1=command)
                    bit6 = hasResponse
[opCode]    1B
[paramLen]  2B  big-endian
[status]    1B  APENAS se type=0 (response)
[sn]        1B  sequence number
[xmOpCode]  1B  APENAS se opCode == 1 (DATA)
[params]    N bytes
[EF]        footer (1B)
```

- Sem checksum/CRC.
- Flags: `C0` = comando com resposta esperada; `00` = resposta; `80` = notificação.

### 2.3 OpCodes RCSP top-level

| Código | Nome | Uso |
|--------|------|-----|
| 0x01 | DATA | encapsula sub-comando (xmOpCode) |
| 0x07 | GET_SYS_INFO | leitura de atributo |
| 0x08 | SET_SYS_INFO | escrita de atributo |
| 0x0B | NOTIFY_COMMUNICATION_WAY | handshake BLE |
| 0xC0 | SET_ADV_INFO | escreve info avançada |
| 0xC1 | GET_ADV_INFO | lê info avançada (TLV) |
| 0xE7 | REBOOT_DEVICE | reiniciar (não desliga) |
| 0xFF | CUSTOM | encapsula sub-protocolos (0x17 ANC, 0x22 EQ, etc.) |

### 2.4 Sub-protocolos (CUSTOM 0xFF) — H3S

O firmware do H3S usa `0xFF` como "custom" e o primeiro byte do params é o sub-opCode:

| Sub-cmd | Nome | Payload | Notas |
|---------|------|---------|-------|
| 0x17 | ANC Setting | `17 03 <mode> <subScene> <noiseValue>` | mode: 0x00=off, 0x02/0x03/0x04=ANC scenes, 0x0A=transparency |
| 0x22 | EQ Params (v2) | `22 <len> <preset> 70 FE <10×7 bytes>` | 10 bandas, offsets 1/100 dB |
| 0x23 | LDAC | `23 01 <state>` | 0x01=on, 0x00=off |
| 0x24 | Multipoint | `24 01 <state>` | |
| 0x2D | Spatial Sound | `2D 01 <state>` | |
| 0x10 | Sleep Mode | `10 01 <state>` | 0x01=on, 0x02=off |
| 0x2C | Wearing Detection | `2C 03 <enable> <musicIndex> <ancIndex>` | |
| 0x08 | Volume | `08 03 <left> <right> 0x00` | |
| 0x04 | Music Control | `04 01 <action>` | 1=play,2=pause,3=prev,4=next |
| 0x3E | Sync Time | `3E 07 <year> <month> <day> <hour> <min> <sec> <dow>` | |
| 0x01 | Reset Default | `01 00` | |
| 0x02 | Clear Pair | `02 00` | |
| 0x03 | Factory Reset | `03 00` | **Não confiável via BLE** |
| 0x1D | Tone Volume | `1D 01 <vol>` | 0-8 |
| 0x1E | Take Photo | `1E 01 01` | |
| 0x1F | Standby | `1F 01 <state>` | |
| 0x2E | Music Mode | `2E 01 <mode>` | 0=music,1=movie,2=game |
| 0x2F | Battery | `2F 03 <unk> <level%> <unk>` | |
| 0x30 | Version | `30 03 00 01 08` → 1.8 | |
| 0x37 | Play Mode | `37 01 <mode>` | |
| 0x3F | Alarm | `3F 07 ...` | |
| 0x4B | Find Earphones | `4B 01 01` | |
| 0x5B | Spatial Audio | `5B 01 <state>` | |
| 0x2A | Wind Noise | `2A 01 <state>` | |
| 0x54 | AI ANC | `54 01 <state>` | |
| 0x58 | Hearing Safety | `58 01 <state>` | |
| 0x5F | Privacy Mode | `5F 01 <state>` | |
| 0x39 | Focus Mode | `39 01 <state>` | |
| 0x31 | Touch Tone | `31 01 <state>` | |
| 0x32 | Env Adaptation | `32 01 <state>` | |
| 0x40 | Adapt Volume | `40 01 <state>` | |
| 0x62 | Wear Status | `62 01 <state>` | |
| 0x2B | Key Function | `2B ...` | |
| 0x35 | LED Switch | `35 01 <state>` | |
| 0x36 | LED Effect | `36 ...` | |
| 0x12 | LED Mode | `12 01 <state>` | |
| 0x05 | Light Flash | `05 01 <state>` | |
| 0x06 | In-Ear Detection | `06 01 <state>` | |
| 0x09 | Game Mode | `09 01 <state>` | |
| 0x0A | Monitoring | `0A 01 <state>` | |
| 0x0C | Noise Cancel Mode | `0C 01 <mode>` | 0=off,1=ANC,2=outdoor,3=transparency |
| 0x0D | Test Mode | `0D 01 <state>` | |
| 0x0E | Function | `0E ...` | |
| 0x14 | Power Manager | `14 04 <lo> <hi> 00 00` | |
| 0x16 | Sound Balance | `16 01 <value>` | 0=left, 0x32=center, 0x64=right |
| 0x18 | Rename Device | `18 <len> <utf8>` | |
| 0x19 | Voice Language | `19 <len> <utf8>` | |
| 0x1A | ... | |
| 0x1B | ... | |
| 0x1C | ... | |
| 0x20 | EQ Params (v1) | `20 <len> <preset> ...` | 6 bytes/band |
| 0x21 | ... | |
| 0x25 | ... | |
| 0x26 | Batch | `26 ...` | |
| 0x27 | Adaptive EQ | `27 01 <state>` | |
| 0x28 | ANC Result | `28 ...` | |
| 0x29 | ANC Wear | `29 01 <value>` | |
| 0x33 | ... | |
| 0x38 | ... | |
| 0x3A | Music Status | `3A 06 ...` | |
| 0x3B | Music Info | `3B ...` | |
| 0x3C | ... | |
| 0x3D | Tone Play | `3D 01 <toneId>` | |
| 0x43 | AI | `43 01 <action>` | |
| 0x44 | Max EQ Count | `44 01 <count>` | |
| 0x45 | Custom EQ Test | `45 01 <state>` | |
| 0x46 | EQ Left | `46 ...` | v2 format, left channel |
| 0x47 | EQ Right | `47 ...` | v2 format, right channel |
| 0x48 | In-Ear Sensitivity | `48 01 <level>` | |
| 0x4A | Game Config | `4A 01 <config>` | |
| 0x4C | ... | |
| 0x4D | ... | |
| 0x4E | ... | |
| 0x4F | ... | |
| 0x50 | Head Action | `50 ...` | |
| 0x51 | ... | |
| 0x52 | ... | |
| 0x53 | ... | |
| 0x55 | ... | |
| 0x56 | ... | |
| 0x57 | ... | |
| 0x59 | ... | |
| 0x5A | ... | |
| 0x5C | ... | |
| 0x5D | ... | |
| 0x5E | ... | |
| 0x60 | ... | |
| 0x61 | ... | |
| 0x63 | ... | |

### 2.5 Autenticação RCSP

- Handshake mútuo (challenge/response) antes de aceitar frames.
- Baseado na função E1 (Bluetooth legacy authentication).
- Chave secreta hardcoded: `06 77 5f 87 91 8d d4 23 00 5d f1 d8 cf 0c 14 2b`
- BD_ADDR hardcoded: `11:22:33:33:22:11`
- **Vulnerável**: autenticação fraca, pode ser bypassada (MITM).
- Referência: Quarkslab "A modern tale of blinkenlights" (dez/2025).

### 2.6 GET_ADV_INFO (0xC1) — canal TLV de estado

Requisição única, resposta em TLV `[L:1B][T:1B][V:L-1 bytes]`.

| Type | Nome | H3S responde? |
|------|------|---------------|
| 0 | BATTERY_QUANTITY | ✅ |
| 1 | DEVICE_NAME | ✅ |
| 2 | KEY_SETTINGS | ✅ |
| 4 | MIC_CHANNEL_SETTINGS | ✅ |
| 5 | WORK_MODE (game mode) | ✅ |
| 6 | PRODUCT_MESSAGE | ✅ |
| 3, 7-12 | — | ❌ |

---

## 3. O que está ERRADO no nosso código

### 3.1 `set_anc_mode` em h3s_device.py — PAYLOAD INCORRETO

**Nosso código:**
```python
async def set_anc_mode(self, mode: int) -> Packet | None:
    return await self.send(
        Packet(op_code=OpCode.CUSTOM, params=bytes([0x17, 0x03, 0x01, 0x01, mode & 0xFF]))
    )
```

**Formato correto (per Quicky protocol doc):**
```
0x17, 0x03, <mode>, <subScene>, <noiseValue>
```
Onde mode é: 0x00=off, 0x02/0x03/0x04=ANC scenes, 0x0A=transparency.

**Nosso código envia `0x01` como mode** (que não é um modo válido — 0x01 não está na tabela de ANC scenes). E envia o `mode` (índice 0-7) como `noiseValue` (último byte). Isso explica por que o ANC não muda quando chamamos `set_anc_mode` diretamente!

**Nota:** O MCP usa `set_mode(ANCMode.ALL[idx])` que envia a constante correta de 5 bytes. Então o MCP funciona, mas o método `set_anc_mode` do device é bugado.

### 3.2 `set_anc_mode` docstring diz "mode=0 (low), 1 (medium), 2 (high)" — ERRADO

A docstring diz que mode é 0/1/2, mas a tabela real tem 8 modos (0=off, 1=transparency, 2-6=ANC levels, 7=adaptive). A docstring está desatualizada e enganosa.

### 3.3 Cooldown ausente para R1

Apenas 4 comandos (set_ldac, factory_reset, clear_pair, reset_default) têm cooldown. Os ~16 comandos de escrita (set_eq, set_volume, set_sleep_mode, etc.) não têm nenhum delay. Isso foi a causa provável do bug no fone.

### 3.4 Sem read-back verification

A maioria dos handlers retorna "OK" sem verificar. O `_DEAD` comment reconhece isso.

### 3.5 `set_ldac` classificado como DESTRUCTIVE mas `set_multipoint` não

`set_multipoint` documenta "Pode reiniciar o fone" mas é WRITE, não DESTRUCTIVE.

### 3.6 `factory_reset` via BLE não funcionou

O comando retornou OK mas o fone não resetou. O reset de hardware (botões) foi o que funcionou.

### 3.7 `_connect` pode reusar cliente morto

Se a conexão cai, `_device` ainda referencia o cliente antigo.

### 3.8 Sem modo read-only

Não existe forma de restringir o MCP a apenas leituras.

### 3.9 Sem rate limiting

O `_lock` serializa mas não limita a frequência.

---

## 4. O que sabemos sobre o formato UFW (firmware)

### 4.1 Container UFW (JieLi Firmware Container)

```
Offset 0x0000: @JMUA (4 bytes) — assinatura do container
Offset 0x0004: JLUFW (5 bytes) — magic Jieli firmware
Offset 0x0009: tag de CPU (ex: "AC791N", "JL7018")
...
Offset 0x0000: UBOOT (bootloader) — 16-64 KB
Offset 0x4000: app.bin (código da aplicação) — offset configurável
Offset final: VM/Flash DB (configurações) — 16-64 KB
```

- **Extensão:** `.ufw`
- **Empacotamento:** `isd_tools` / `fw_pack` / `isd_download`
- **Formato intermediário:** `.bin` (app.bin) que é empacotado em `.ufw`
- **Validações:** assinatura `@JMUA`/`JLUFW`, tag de dispositivo, strings de versão, limites de tamanho, checksums

### 4.2 OTA Flow (RCSP)

1. APP conecta ao dispositivo via BLE
2. Autenticação mútua (challenge/response com chave hardcoded)
3. APP envia firmware em chunks via BLE writes
4. Device valida checksums e aplica
5. Reboot com novo firmware

### 4.3 SDKs oficiais Jieli

- `Jieli-Tech/Android-JL_OTA` — SDK Android para RCSP OTA
- `Jieli-Tech/iOS-JL_OTA` — SDK iOS
- `Jieli-Tech/HarmonyOS-JL_OTA` — SDK HarmonyOS
- `Jieli-Tech/WeChat-Mini-Program-OTA` — inclui `jl_auth` (cipher de autenticação)

### 4.4 Ferramentas de UFW

- `ufw-repack` (repo ElectronicCats): `swap_app.py`, `dump2ufw.py`, `wrap_qix.py`
- `jl-uboot-tool`: dump/flash via USB-ISP
- `qix-ble`: cliente BLE para OTA
- `jltech`: helpers de crypto/CRC em Python puro
- **Ghidra** com plugin `ghidra-jieli` para arquiteturas Pi32/Pi32v2/q32s

### 4.5 Vulnerabilidades da autenticação

- Chave secreta hardcoded (mesma para todos os dispositivos)
- BD_ADDR hardcoded (`11:22:33:33:22:11`)
- `rand()` sem `srand()` (seed previsível)
- Sem proteção contra replay/TOCTOU
- Autenticação pode ser bypassada com MITM

---

## 5. Repos de referência

| Repo | Linguagem | Relevância |
|------|-----------|------------|
| hui1601/Quicky | Go | **Principal referência** — 40+ comandos documentados, protocolo completo |
| HttpKiwi/OpenQCY | Dart/Flutter | Cliente não-oficial, reimplanta protocolo |
| GMarzochi/QCY_H3_WIndowsEdition | Python | App Windows para H3, protocolo RCSP |
| ElectronicCats/jieli-ble-badge-research | Python | Reverse engineering UFW, RCSP OTA |
| aroum/fm1-custom-fw | Python | UFW format, OTA protocol |
| AL-255/FM-1-RE | Python | OTA protocol, flash memory specs |
| lucianothesilva/qcy-menubar | Swift | Port direto do framing e tabelas ANC/EQ (H3/H3 Pro) |
| Karthik-Unni/libboat | Python | boAt (chip Jieli), SysInfo attr mapping |
| Desmond123-arch/spacebuds-ctl | Python | Oraimo, auth + framing clássico |
| Deivisan/qcy-ble-linux | TS/Bun | Nosso projeto Linux |

---

## 6. O que NÃO sabemos (gaps)

1. **Arquivos de firmware H3S** — nenhum público encontrado (.bin, .ufw, .hex)
2. **Endpoints de download** do servidor QCY — não documentados
3. **Firmware dump** do H3S — não disponível
4. **Versões além de v1.2.2** — não encontradas
5. **Comandos não documentados** — ~60 cmd IDs (0x01-0x63) não respondem no H3S, mas SETs existem (fire-and-forget)
6. **O que cada escrita em NVRAM faz internamente** — não sabemos quais campos são críticos
7. **Por que o factory_reset via BLE não funcionou** — pode ser que precise de um estado específico, ou que o comando não seja o correto para este firmware
8. **Quais writes em sequência causam corrupção** — não sabemos quais combinações são perigosas

---

## 7. Lições confirmadas (não deduções)

1. **Escritas em NVRAM em sequência rápida corrompem o firmware.** Confirmado empiricamente: enviamos set_ldac + set_eq + set_anc_mode + set_sleep_mode + set_spatial_sound + set_game_mode em sequência rápida → fone travou.
2. **O H3S responde `status=0` para comandos que ignora.** Confirmado: set_anc_mode retornou "ANC -> 3" mas o modo não mudou.
3. **`factory_reset` via BLE (cmd 0x03) não é confiável.** Confirmado: retornou OK mas o fone não resetou.
4. **Reset de hardware (Volume+ + Volume- por 10s) é o único reset garantido.** Confirmado: funcionou quando tudo mais falhou.
5. **O ANC mode echo não é confirmação.** O Quicky doc diz que o device "ecoa" o que foi enviado. Nosso código assume que echo = sucesso, mas não é.
6. **`set_anc_mode` (device method) tem payload incorreto.** Envia `0x01` como mode (inválido) e o índice como noiseValue. O MCP usa `set_mode` (correto), mas o device method é bugado.
7. **O fone usa RCSP, não o protocolo QCY padrão.** O Quicky doc documenta ambos: QCY padrão (service 00001001) e RCSP/Jieli (service 0000a002). O H3S usa RCSP.

---

## 8. O que precisamos estudar antes de reconstruir

### 8.1 Firmware real do H3S
- Obter o arquivo .ufw do H3S (via sniffing de OTA do app QCY, ou dump via JTAG/USB-ISP)
- Analisar a estrutura do UFW (uboot, app.bin, VM/flash DB)
- Identificar quais campos de NVRAM correspondem a quais settings
- Entender o formato de escrita em NVRAM (endereçamento, checksums)

### 8.2 Autenticação RCSP
- Implementar o handshake de autenticação (challenge/response)
- Entender quando a autenticação é necessária (sempre? apenas para OTA?)
- Testar se a autenticação afeta a confiabilidade dos comandos

### 8.3 Comandos não documentados
- Varredura sistemática de todos os cmd IDs 0x01-0x63 no H3S
- Documentar quais respondem, quais são fire-and-forget, quais são ignorados
- Testar cada SET com read-back para confirmar se foi aplicado

### 8.4 Cooldown e timing
- Medir o tempo mínimo entre escritas em NVRAM
- Testar se diferentes comandos precisam de delays diferentes
- Identificar quais comandos podem ser enviados em sequência sem delay

### 8.5 factory_reset via BLE
- Entender por que não funcionou (estado do fone? comando errado? timing?)
- Testar em diferentes estados (idle, tocando música, ANC ligado, etc.)
- Identificar se precisa de autenticação antes

### 8.6 Read-back verification
- Implementar read-back para todos os comandos de escrita
- Mapear quais comandos têm read correspondente
- Documentar quais são "fire-and-forget" (sem read possível)

### 8.7 Modo read-only
- Implementar QCY_READ_ONLY=1
- Testar que nenhuma escrita é enviada quando ativo

### 8.8 Rate limiting
- Implementar rate limit mínimo (500 ms) no _lock
- Testar que comandos não são enviados mais rápido que o limite

---

## 9. Próximos passos (ordem de prioridade)

1. **Obter firmware real** — sniffar OTA do app QCY ou dump via hardware
2. **Corrigir `set_anc_mode`** — payload está errado (envia 0x01 como mode)
3. **Implementar cooldown** em todas as escritas R1
4. **Implementar read-back** para comandos críticos
5. **Implementar modo read-only**
6. **Implementar rate limiting**
7. **Reclassificar** set_multipoint e set_spatial_audio como DESTRUCTIVE
8. **Corrigir `_connect`** para reconectar se cliente morto
9. **Documentar** factory_reset via BLE como não confiável
10. **Testar** sequência de múltiplas escritas em hardware real

---

## 10. Referências

### Documentação oficial
- Jieli doc center: https://doc.zh-jieli.com/Apps/Android/jielihome/zh-cn/master/index.html
- Jieli RCSP API: https://doc.zh-jieli.com/Apps/Android/jielihome/zh-cn/master/development/api/rcsp_api.html
- Jieli func codes: https://doc.zh-jieli.com/Apps/Android/jielihome/zh-cn/master/development/constant/func_code.html

### SDKs oficiais
- Android-JL_Bluetooth: https://github.com/Jieli-Tech/Android-JL_Bluetooth
- Android-JL_OTA: https://github.com/Jieli-Tech/Android-JL_OTA
- WeChat-Mini-Program-OTA: https://github.com/Jieli-Tech/WeChat-Mini-Program-OTA

### Engenharia reversa
- Quicky (Go, protocolo completo): https://github.com/hui1601/Quicky
- OpenQCY (Dart/Flutter): https://github.com/HttpKiwi/OpenQCY
- QCY_H3_WIndowsEdition: https://github.com/GMarzochi/QCY_H3_WIndowsEdition
- jieli-ble-badge-research: https://github.com/ElectronicCats/jieli-ble-badge-research
- fm1-custom-fw: https://github.com/aroum/fm1-custom-fw
- spacebuds-ctl: https://github.com/Desmond123-arch/spacebuds-ctl
- libboat: https://github.com/Karthik-Unni/libboat
- qcy-menubar (Swift): https://github.com/lucianothesilva/qcy-menubar

### Análises técnicas
- goughlui.com QCY H3S review: https://goughlui.com/2025/11/17/review-qcy-h3s-ldac-dual-driver-bluetooth-v6-0-anc-headphones/
- Quarkslab "Modern tale of blinkenlights": https://blog.quarkslab.com/modern-tale-blinkenlights.html
- Reddit r/bluetooth reverse engineering: https://www.reddit.com/r/bluetooth/comments/1w81bkw/

### Firmware/tools
- Jieli OTA SDK docs: https://doc.zh-jieli.com/Apps/Android/ota/en-us/master/
- flutter_jl_ota: https://pub.dev/packages/flutter_jl_ota
- Ghidra plugin jieli: https://github.com/Jieli-Tech/ghidra-jieli (se existir)
