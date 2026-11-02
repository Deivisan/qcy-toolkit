# Pesquisa Aprofundada: Firmware do QCY H3S

## 1. Hardware / Chipset

- **SoC**: Jieli **JL7018F6** (família AC70/JL70 — Bluetooth 6.0, ANC/ENC, Hi-Res audio)
- **Confirmado por**: teardown do review de goughlui.com (17/11/2025), NamuWiki (produto QCY H3S)
- **Modelo interno**: BH23H3A (H3) / BH23H3S (H3S)
- **Amplificador**: HT97226
- **Driver**: 40mm dinâmico + driver de agudos (dual-driver)
- **Bluetooth**: v6.0, LDAC, multi-point (trade-off com LDAC)

## 2. Versão de Firmware Atual

- **v1.2.2** — versão encontrada no review de goughlui.com (nov/2025), descrita como "a mais recente na época do review"
- O review do goughlui (segunda unidade) não menciona atualização posterior
- Review do techbuzzireland (out/2025) menciona "OTA firmware updates ensure the headphones continue to improve over time"
- **Não foram encontrados arquivos de firmware públicos** (.bin, .ufw, .hex) para o H3S em repositórios públicos

## 3. Mecanismo de OTA (Over-The-Air)

### 3.1 Protocolo: Jieli RCSP

- O QCY H3S usa o protocolo **RCSP (Real-time Command/Service Protocol)** da Jieli para OTA
- Comunicação via **BLE (Bluetooth Low Energy)** — serviço GATT
- O app QCY envia o firmware em chunks via BLE writes
- Autenticação mútua (handshake) antes do OTA:
  - Baseada na função **E1** (Bluetooth legacy authentication)
  - Chave secreta hardcoded: `06 77 5f 87 91 8d d4 23 00 5d f1 d8 cf 0c 14 2b`
  - BD_ADDR hardcoded: `11:22:33:33:22:11`
  - **Vulnerabilidade**: autenticação fraca, pode ser bypassada (man-in-the-middle)
- Referência: blog Quarkslab "A modern tale of blinkenlights" (dez/2025)

### 3.2 Formato do Firmware

- **Container**: **UFW (JieLi Firmware Container)** — formato proprietário Jieli
- **Magic bytes**: `@JMUA` (offset do container), `JLUFW` (magic do container Jieli)
- **Header**: `@JMUA` + `JLUFW` + tag de CPU (ex: `AC791N`, `JL7018`)
- **Estrutura**:
  - UBOOT (bootloader) nos primeiros 16-64 KB
  - Partition table / header (`app_dir_head`, `isd_config.ini`)
  - App code offset (tipicamente `0x4000` ou `0x10000`)
  - VM/Flash DB nos últimos 16-64 KB
  - Máximo ~3.9 MB para flash de 4 MB
- **Extensão de arquivo**: `.ufw`
- **Empacotamento**: `isd_tools` / `fw_pack` / `isd_download`
- **Formato intermediário**: `.bin` (app.bin) que é empacotado em `.ufw`
- **Qix wrapper**: alguns builds usam wrapper de 27 bytes com magic `bcaf` (para OTA via app custom)

### 3.3 SDKs Oficiais Jieli (GitHub)

- **Jieli-Tech/Android-JL_OTA**: SDK oficial Android para RCSP OTA
  - URL: https://github.com/Jieli-Tech/Android-JL_OTA
  - README: implementa RCSP OTA para produtos Bluetooth Jieli
- **Jieli-Tech/iOS-JL_OTA**: SDK oficial iOS
  - URL: https://github.com/Jieli-Tech/iOS-JL_OTA
  - Releases: v1.9.x (out/2025)
- **Jieli-Tech/HarmonyOS-JL_OTA**: SDK HarmonyOS
- **Jieli-Tech/fw-Bootloader**: bootloader customizado
- **Jieli-Tech/fw-AD15N**: SDK MCU (AD14N/AD15N/AC104N/AD17N/AD18N)

### 3.4 Documentação Oficial Jieli

- Android OTA SDK: https://doc.zh-jieli.com/Apps/Android/ota/en-us/master/
- RCSP OTA flow: https://doc.zh-jieli.com/SDKWiki/master/Jieli-Tech/HarmonyOS-JL_OTA/core-capabilities/rcsp-ota-flow.html
- Flashing/upgrade: https://doc.zh-jieli.com/SDKWiki/master/Jieli-Tech/fw-AC792_SDK/1-overview/3-flashing-upgrade.html

## 4. App QCY (Mecanismo de Distribuição de Updates)

### 4.1 Apps Disponíveis

- **QCY** (antigo): `com.qcymall.googleearphonesetup` — Google Play
- **QCY Audio** (novo): `com.qcy.audio.google` — Google Play / App Store
  - Suporta OTA firmware updates
  - Suporta enabling additional features
  - Features variam por modelo

### 4.2 Como o App Distribui Firmware

- O app conecta ao dispositivo via BLE
- Verifica se há nova versão de firmware no servidor QCY
- Download do firmware do servidor QCY (URL não documentada publicamente)
- Transmite o firmware via RCSP OTA over BLE em chunks
- O app não armazena firmware localmente (download sob demanda)

### 4.3 Endpoints de Firmware

- **Não foram encontrados endpoints públicos** de download de firmware do QCY
- O app QCY Audio parece consultar um servidor QCY proprietário
- A estrutura de URL segue padrão típico: `https://[servidor-qcy]/firmware/[modelo]/[versão]`
- **Nenhum arquivo de firmware H3S foi encontrado em repositórios públicos** (GitHub, GitLab, etc.)

## 5. Repositórios GitHub de Reverse Engineering

### 5.1 Jieli / QCY

| Repositório | Descrição | URL |
|---|---|---|
| ElectronicCats/jieli-ble-badge-research | Reverse engineering de badge Jieli AC707N/BR35 — UFW tooling, RCSP OTA, chipkey/flash helpers | https://github.com/ElectronicCats/jieli-ble-badge-research |
| aroum/fm1-custom-fw | Reverse engineering do M-Vave FM-1 (Jieli AC791N) — UFW format, OTA protocol, memory map | https://github.com/aroum/fm1-custom-fw |
| AL-255/FM-1-RE | Reverse engineering do M-Vave FM-1 — OTA protocol, flash memory specs | https://github.com/AL-255/FM-1-RE |
| Jieli-Tech/Android-JL_OTA | SDK oficial Jieli para OTA Android | https://github.com/Jieli-Tech/Android-JL_OTA |
| Jieli-Tech/iOS-JL_OTA | SDK oficial Jieli para OTA iOS | https://github.com/Jieli-Tech/iOS-JL_OTA |
| Jieli-Tech/HarmonyOS-JL_OTA | SDK oficial Jieli para OTA HarmonyOS | https://github.com/Jieli-Tech/HarmonyOS-JL_OTA |

### 5.2 Ferramentas de UFW

- **ufw-repack** (no repo ElectronicCats): `swap_app.py`, `dump2ufw.py`, `wrap_qix.py`
- **jl-uboot-tool**: ferramenta para dump/flash via USB-ISP
- **qix-ble**: cliente BLE para OTA (opcodes 0xC0, RCSP AE00)
- **jltech** (vendored): helpers de crypto/CRC em Python puro

### 5.3 Ferramentas de Análise

- **Jadx**: decompilador APK (usado para extrair RcspAuth)
- **Ghidra**: disassembler (plugin ghidra-jieli para arquiteturas Pi32/Pi32v2/q32s)
- **WHAD**: framework para sniffing BLE
- **nRF Connect**: app para análise de GATT services

## 6. Formato do Firmware Jieli (Detalhado)

### 6.1 Container UFW

```
Offset 0x0000: @JMUA (4 bytes) — assinatura do container
Offset 0x0004: JLUFW (5 bytes) — magic Jieli firmware
Offset 0x0009: tag de CPU (ex: "AC791N", "JL7018")
...
Offset 0x0000: UBOOT (bootloader) — 16-64 KB
Offset 0x4000: app.bin (código da aplicação) — offset configurável
Offset final: VM/Flash DB (configurações) — 16-64 KB
```

### 6.2 Campos do Header

- `@JMUA`: assinatura do container (Qt resource)
- `JLUFW`: magic do container Jieli
- `AC791N` / `JL7018`: tag de CPU alvo
- `isd_config.ini`: configuração do bootloader (power pin, UART, SD, etc.)
- `app_dir_head`: cabeçalho de diretório da aplicação
- `uboot`: bootloader

### 6.3 Validações

- Assinatura `@JMUA` / `JLUFW`
- Tag de dispositivo (target device type)
- Strings de versão
- Limites de tamanho (min/max)
- Checksums (CRC/byte checksums) por bloco

### 6.4 Processo de Flash

1. Entrada em modo de upgrade (SysEx ou RCSP auth)
2. Device re-enumerates como `ota-FM-1` ou serviço RCSP
3. Host envia chunks de firmware via read requests (device-pull) ou writes (host-push)
4. Device valida checksums e aplica
5. Reboot com novo firmware

## 7. Autenticação RCSP (Detalhado)

### 7.1 Handshake

1. APP envia 17 bytes (0x00 + 16 bytes random challenge)
2. Device responde com 17 bytes (0x01 + response)
3. APP envia 5 bytes (0x02 + "pass") se válido
4. Device inicia autenticação reversa (mesmo processo)
5. Ambos confirmam "pass"

### 7.2 Algoritmo

- Função **E1** (Bluetooth legacy authentication)
- Input: chave secreta (16 bytes) + BD_ADDR (6 bytes) + challenge (16 bytes)
- Output: SRES (4 bytes) + ACO (12 bytes)
- Chave secreta hardcoded no `libjl_ota_auth.so`
- BD_ADDR hardcoded: `11:22:33:33:22:11`

### 7.3 Vulnerabilidades Conhecidas

- Chave secreta hardcoded (mesma para todos os dispositivos)
- BD_ADDR hardcoded (mesmo para todos)
- `rand()` sem `srand()` (seed previsível)
- Sem proteção contra replay/TOCTOU
- Autenticação pode ser bypassada com MITM (forward challenge para dispositivo legítimo)

## 8. Resumo de URLs e Referências

### Sites Oficiais

- QCY: https://www.qcy.com
- Jieli: https://www.zh-jieli.com
- QCY App (Google Play): https://play.google.com/store/apps/details?id=com.qcy.audio.google
- QCY App (App Store): https://apps.apple.com/us/app/qcy-audio/id6756511140

### Documentação

- Jieli Android OTA SDK: https://doc.zh-jieli.com/Apps/Android/ota/en-us/master/
- Jieli RCSP OTA flow: https://doc.zh-jieli.com/SDKWiki/master/Jieli-Tech/HarmonyOS-JL_OTA/core-capabilities/rcsp-ota-flow.html
- QCY firmware update guide: https://www.qcy.com/blogs/support/how-to-optimize-the-performance-of-your-headphones-through-firmware-updates

### GitHub Repos

- Jieli-Tech/Android-JL_OTA: https://github.com/Jieli-Tech/Android-JL_OTA
- Jieli-Tech/iOS-JL_OTA: https://github.com/Jieli-Tech/iOS-JL_OTA
- ElectronicCats/jieli-ble-badge-research: https://github.com/ElectronicCats/jieli-ble-badge-research
- aroum/fm1-custom-fw: https://github.com/aroum/fm1-custom-fw
- AL-255/FM-1-RE: https://github.com/AL-255/FM-1-RE

### Reviews / Artigos

- goughlui.com QCY H3S review (firmware v1.2.2): https://goughlui.com/2025/11/17/review-qcy-h3s-ldac-dual-driver-bluetooth-v6-0-anc-headphones/
- Quarkslab "Modern tale of blinkenlights" (Jieli OTA reverse engineering): https://blog.quarkslab.com/modern-tale-blinkenlights.html
- Reddit r/bluetooth reverse engineering QCY: https://www.reddit.com/r/bluetooth/comments/1w81bkw/

### Ferramentas

- Jieli OTA SDK docs: https://doc.zh-jieli.com/Apps/Android/ota/en-us/master/
- flutter_jl_ota (Flutter plugin): https://pub.dev/packages/flutter_jl_ota

## 9. Conclusões e Próximos Passos

### O que foi encontrado:
1. ✅ Chipset: Jieli JL7018F6
2. ✅ Versão atual: v1.2.2 (nov/2025)
3. ✅ Mecanismo: RCSP OTA over BLE via app QCY Audio
4. ✅ Formato: UFW (JieLi Firmware Container) com magic @JMUA/JLUFW
5. ✅ SDKs oficiais Jieli disponíveis no GitHub
6. ✅ Autenticação RCSP reversa-engineered (vulnerável)

### O que NÃO foi encontrado:
1. ❌ Arquivos de firmware H3S públicos (.bin, .ufw, .hex)
2. ❌ Endpoints de download de firmware do servidor QCY
3. ❌ Firmware dump do H3S
4. ❌ Versões de firmware além de v1.2.2

### Para obter o firmware do H3S:
- **Opção 1**: Decompilar o APK do QCY Audio para encontrar endpoints de firmware
- **Opção 2**: Sniffar o tráfego BLE durante um update real (usando nRF Connect, Wireshark, etc.)
- **Opção 3**: Usar o SDK Jieli Android-JL_OTA para conectar e tentar download
- **Opção 4**: Dump via hardware (JTAG/SWD ou USB-ISP se disponível no H3S)
- **Opção 5**: Monitorar o app QCY Audio com mitmproxy para capturar URLs de download
