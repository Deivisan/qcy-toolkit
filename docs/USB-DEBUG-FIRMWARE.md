# USB-C, firmware e debug — o que dá acesso, o que não dá, e o que é o "kernel" do H3S

> Pesquisa de **24/12/2026** (somente leitura; o fone estava em chamada HFP e
> **não foi plugado nem conectado**). Fontes: datasheet JL7018F V1.6, SDK
> público JL701N LeAudio 2.0.0 (`/tmp/opencode/refs/jl701n_le_audio_2.0.0`),
> `jl-uboot-tool`, `jieli-ble-badge-research`, journal do kernel desta máquina
> (24/12 07:39, quando o fone foi plugado antes) e docs do repo
> (`QUALIDADE-MAXIMA.md`, `MIC-QUALITY.md`, `qcy-fix.md`). Onde está "hipótese"
> ou "NÃO TESTADO", não houve validação no hardware.

## 0. Respostas diretas

| Pergunta | Resposta curta |
|---|---|
| O USB-C dá acesso ao firmware no modo normal? | **Não.** Em stock o fone enumera como **UAC1 + HID** (`VID 3654:4A55`, "Jieli Technology QCY H3S"); o journal mostra só interfaces de áudio (1:1, 1:2, 2:1) e HID (1:3), **sem USB Mass Storage e sem CDC**. Não há leitura/gravação de flash por aí. |
| Existe algum nível de acesso a firmware via USB? | **Sim, pelo Boot ROM (UBOOT 1.00 USB download)**. O chip entra nesse modo se receber o `USB_KEY 0x16EF` em D+/D- no boot (ou se o boot da flash falhar). Lá o protocolo SCSI privado lê/escreve **toda a flash de 2 MB**, lê/escreve RAM e executa código (`jl-uboot-tool`, `--chip br28` "seems to work"). |
| Os devs deixaram o USB-C acessível? | O **USB-C já é o USB nativo do JL7018F6** (D+/D- ligados ao SoC; é o que permite USB Audio). Não é preciso abrir o fone para acessar D+/D-/GND: dá para usar um **adaptador/breakout USB-C** externo. Para entrar em UBOOT é preciso um dongle/adapter que faça o `USB_KEY` (Pi Pico/RP2040 ou o 强制升级工具 da JieLi) — **NÃO TESTADO no H3S**. |
| Dá para debugar via Bluetooth *e* via cabo USB ao mesmo tempo? | **Em stock, não:** plugar USB desliga o rádio BT (o firmware sai do BT e entra em PC mode). Em UBOOT não há BT. Só com firmware custom (habilitar CDC/UART de log e/ou manter BT em background) — não existe hoje. |
| Esse fone tem um "kernel" reescrevível? | **Não no sentido de Linux/RTOS aberto.** É um firmware JieLi bare-metal/RTOS ligado a **bibliotecas fechadas** (`cpu.a`, `btctrler.a`, `btstack.a`, `fs.a`, `le_audio_profile.a`, `aec.a`…); o app/drivers estão em C no SDK. O Boot ROM é imutável; `uboot.boot` e o `app.bin`/JLFS da flash são graváveis via UBOOT/OTA. Dá para recompilar o **app** em cima das libs fechadas (em tese), não reescrever o kernel/stack a partir de fonte aberta. |

## 1. O que o USB-C do H3S expõe hoje (stock, medido)

- Enumeração no Linux (journal de 24/12, `usb 1-5`):
  - `idVendor=3654 idProduct=4a55 bcdDevice=1.00` → **Zhuhai Jieli Technology**;
  - `Product: QCY H3S`, `Manufacturer: Jieli Technology`;
  - `snd-usb-audio` com 3 endpoints/streams (1:1, 1:2, 2:1 — UAC1) +
    `hid-generic` na interface 1.3 (`hidraw`, botões);
  - **não** aparece `usb-storage`, `cdc_acm` nem outro driver para o fone.
- O H3S é um **DAC USB**: PCM 24-bit/96 kHz (44,1/48/96 kHz), descrito em
  `docs/QUALIDADE-MAXIMA.md` §2; também serve de microfone USB (até 48 kHz,
  `docs/MIC-QUALITY.md`).
- Plugar o cabo **desliga o rádio Bluetooth** do fone (`docs/ESTADO-ATUAL.md`,
  `docs/qcy-fix.md`): o firmware entra em PC mode e o `btstack` sai
  (`pc.c`: `btstack_exit_in_other_mode()`).
- No teardown (52audio) o carregamento usa um CI separado (LPSemi LP4069), mas
  os dados do USB-C vão ao próprio JL7018F6 (pinos USBDM/USBDP 29/30 do
  datasheet) — confirmado na prática pela enumeração `3654:4a55` e pelo áudio
  UAC.

Consequência: **o conector USB-C é a porta de dados do SoC, acessível por
fora**. Qualquer acesso de baixo nível pelo USB (UBOOT) usa fisicamente estes
mesmos D+/D-.

## 2. Nível 1 — USB normal (UAC1 + HID): o que dá e o que não dá

Dá:
- tocar/capturar áudio PCM 24-bit/96 kHz;
- botões do fone via HID;
- medir qualidade, gravar, testes A/B de codec (comparado ao BT).

Não dá:
- ler ou escrever firmware/flash/NVRAM;
- mandar comando de controle (ANC/EQ/LDAC/multiponto) — o controle é RCSP/BLE
  (fora o app QCY, que usa BLE; ver `docs/ESTADO-ATUAL.md`);
- ver log interno de firmware.

## 3. Nível 2 — Boot ROM USB download ("UBOOT1.00")

O que é (de `jl-uboot-tool/docs/what-is-uboot.md` e `usb-protocol.md`):
- O BR23 em diante tem `uboot.boot` de flash enxuto; o download USB mora no
  **Boot ROM (MaskROM)**, que expõe o modo **UBOOT1.00**.
- Ao entrar, o chip aparece no host como **Mass Storage** com VID **`4c4a`**
  (`BR35 UBOOT1.00` = `4c4a:2942` no badge; o PID do BR28 não é conhecido)
  e fala SCSI privado (CB de 16 bytes, opcodes `0xFB/0xFC/0xFD`).
- **Não tem autenticação/challenge** nesse modo. O loader (ex.: `br28loader.bin`)
  é carregado na RAM e executado para ter operações de flash.

O que o modo dá (protocolo v2, `jl-uboot-tool/docs/usb-loader-v2.md`):

| Op | Comando | O que faz |
|---|---|---|
| `FB 00/01/02` | erase block/sector/chip | apaga flash |
| `FB 04` | write flash | grava flash (sem CRC no argumento desde BR17) |
| `FD 05` | read flash | **dump** da flash |
| `FB 06` / `FD 07` | write/read memory | RAM (no BR28 com quirk `memory-rw-mengli-crypt`) |
| `FB 08` | jump to memory | executa código na RAM |
| `FC 09` | read key | lê chipkey (OTP) — só leitura |
| `FC 0B` / `FD 0B` | read ID | flash ID |
| `FC 0C` | run app | sai do loader e volta a rodar o app |
| `FC 12` | write key | **OTP, IRREVERSÍVEL — NUNCA USAR** |

Específico da família do H3S (`jl-uboot-tool/data/`):
- `chips.yaml`: `br28` → `name: [AC701N]`, `arch: pi32v2`, `uboot1.00.protocol-version: v2`, quirk `memory-rw-mengli-crypt: yes`; **não há mapa de memória/size no yaml**.
- `usb-loaders.yaml`: `br28` → `loaderblobs/usb/br28loader.bin`, endereço **`0x120000`**, cifra **MengLi**, bloco 512 B.
- README upstream: **BR28 "seems to work"** (não é "Working"). Ainda **não testado** no H3S; `jluboottool.py` precisa das deps (`crcmod`, `pycryptodomex`, `pyyaml`, `tqdm` — não instaladas aqui; `python3 jluboottool.py --help` falhou por `crcmod` ausente).
- Para dump do H3S: flash F6 = **16 Mbit = 2 MB** → `read 0x0 0x200000 dump.bin` (o dump sai **como está na flash, SFC-scrambled**, não decifrado — ver `docs/FIRMWARE-FORMATOS.md`).

### 3.1 Como entrar em UBOOT sem abrir o fone

1. **`USB_KEY` em D+/D- no boot** (método oficial; `how-to-enter-uboot.md`):
   o Boot ROM amostra um sinal específico em D+/D- antes de inicializar a
   flash. É o `0x16EF` (`0001 0110 1110 1111`) bit-bang, **D- = clock**
   (~51,8 kHz, período ~19,3 µs), **D+ = data**, MSB primeiro, com skew de
   ~125 ns; o chip responde puxando D+ e D- para GND por 1–2 ms (ACK); aí o
   bus USB normal é conectado ao host.
   - Quem faz isso: o **dongle "强制升级工具" (USB Updater) da JieLi** (tem um
     próprio chip JieLi + chave de força/USB) ou um **MCU tipo Pi Pico/RP2040**
     (o `jieli-ble-badge-research` tem o `br35-transporter`, validado em
     AC707N/BR35, que faz USB_KEY + USB host + loader no mesmo firmware).
   - No H3S **não precisa soldar na placa**: os D+/D-/GND estão no conector
     USB-C, então um **adaptador USB-C pass-through/breakout** com o Pico no
     meio acessa as linhas por fora. O fone usa a própria bateria; **não
     alimentar VBUS/3V3** pelo Pico (no badge, só D+/D-/GND; checar
     continuidade/pinout do breakout antes). **NÃO TESTADO no H3S.**
   - Precisa de um **ciclo de boot** do chip com o key sendo enviado (fone
     desligado → ligar/segurar botão com o dongle mandando key, ou um
     power-cycle via botão). Como o H3S ativa USB ao detectar VBUS/cabo, o
     momento exato precisa ser descoberto na prática.
2. **Falha de boot** da flash → o rom entra automaticamente em USB download.
   Não é caminho desejável (significa flash inválida).
3. **"Soft key" pelo próprio firmware** (só se o firmware tiver PC mode + MSD):
   no SDK, `apps/common/device/usb/device/msd_upgrade.c` define
   `WRITE_FLASH 0xFB / READ_FLASH 0xFD / OTHER_CMD 0xFC`; quando chega um
   desses SCSI opcodes, `private_scsi_cmd()` chama `go_mask_usb_updata()` →
   `nvram_set_boot_state(UPGRADE_USB_SOFT_KEY)` → `cpu_reset()`. E
   `usb_common_def.h` liga `TCFG_PC_UPDATE=1` sempre que `TCFG_PC_ENABLE=1`.
   **Porém** isso só existe se a interface **Mass Storage** for exposta no USB.
   No stock do H3S (journal de 24/12) o fone mostra **só UAC1 + HID** — sem
   MSD — então na prática **essa via não está disponível** (a menos que o
   firmware tenha outro modo USB oculto; não verificado). Ainda assim, o
   mecanismo é a base do "升级工具" da JieLi: o dongle segura o barramento,
   manda o key e depois passa o bus para o PC.

### 3.2 Depois de entrar em UBOOT — roteiro seguro

1. `lsusb`/sysfs: ver `4c4a:*` (SCSI inquiry `BR28 UBOOT1.00` — PID exato a
   descobrir).
2. Instalar deps do `jl-uboot-tool` e rodar `python3 jluboottool.py "--chip br28"`(ou opção equivalente; conferir `--help` com deps instaladas) e **só leitura**:
   - `read 0x0 0x200000 dump1.bin` (2 MB), repetir para `dump2.bin` e comparar
     `sha256`; guardar os dois fora de repo;
   - opcional: `read id` / `read key` (chipkey) — só leitura;
   - `reset`/`run app` para voltar ao normal.
3. **Não escrever** nada na flash até: (a) ter dois dumps idênticos, (b) ter
   confirmado o loader BR28/MengLi e o layout JLFS, (c) ter backup do dump.
4. **NUNCA** `WRITE_KEY`/`FC 12` (OTP é irreversível). `erasechip`/`write`
   também são irreversíveis se o dump não estiver validado.
5. O H3S tem `SUPPORT_DOUBLE_BACKUP = 1` (lido em 30/10) — dois bancos — o que
   ajuda na recuperação, mas não é garantia.

## 4. "Kernel reescrevível?" — arquitetura real do firmware

- **Não há kernel Linux.** O firmware é um **RTOS proprietário JieLi** + stack
  BT, tudo num `app.bin` (JLFS) que o `uboot.boot` carrega.
- Cadeia de boot: **Boot ROM (MaskROM, imutável)** → `uboot.boot` (flash,
  mínimo; no BR28+ o download USB é no ROM) → `app_dir_head` / `app.bin` /
  recursos/JLFS na flash.
- O SDK público do JL701N/LeAudio 2.0.0 (`docs/FIRMWARE-JIELI-PLATAFORMA.md`
  §5) tem:
  - **fonte aberta/código C**: `apps/` (modes, soundbox, RCSP server/update,
    USB stack, etc.), `interface/` (headers), `cpu/br28/periph`, configs,
    `tools/`, `download.bat`/`Makefile`;
  - **bibliotecas fechadas `.a`** em `cpu/br28/liba/`: `cpu.a` (1.9 MB),
    `btctrler.a` (8.5 MB), `btstack.a` (3.9 MB), `le_audio_profile.a` (2.1 MB),
    `aec.a` (0.95 MB), `fs.a`, `crypto_toolbox_Osize.a`, `debug_record.a`,
    DSP/ANC/EQ libs (`libEchoSuppress…`, `lib_dns.a`, `DynamicEQ.a`, etc.).
    Ou seja: o **kernel/RTOS, controller BT e stack são binários fechados**
    linkados ao app — não há fonte para reescrevê-los (só RE com
    `ghidra-jieli`/pi32v2 ou patch de binário).
  - **toolchain** pi32v2 (clang 4.0.1 fork JieLi) para compilar o app.
- A **flash é reescrevível** (UBOOT/OTA) e `uboot.boot` também; o **Boot ROM
  não**. A região de app é cifrada no chip (SFC scramble com chipkey); a
  chipkey viaja no próprio firmware/OTA (`isd_config.ini`) ou é lida por
  `FC 09` — **não** gravar em OTP.
- Logo:
  - "reescrever o kernel": **não** (fechado, sem fonte; só patch/RE);
  - "recompilar/alterar o firmware" no nível aplicação: **sim em teoria**
    (SDK + toolchain + libs fechadas + chipkey + layout + uboot OEM), com o
    trabalho e os riscos descritos em `FIRMWARE-JIELI-PLATAFORMA.md` §5.3–5.4;
  - "trocar recursos/tons/UI/ícones": mais barato (ver `.ota` de
    tom/tema em `FIRMWARE-JL7018.md` §6); "rodar o firmware do H3S com SDK
    soundbox sem perder ANC/LDAC/tuning": **especulativo**.

## 5. Dá para debugar via Bluetooth e/ou USB?

### 5.1 No firmware stock (o que existe hoje)

| Interface | O que dá | O que não dá |
|---|---|---|
| BLE RCSP (`0000a002`, `0001`/`0002`) | comandos de controle com `WriteGuard`, leitura de estado, OTA em modo update (com auth/flag) | log interno, HCI trace do lado do fone, acesso a memória/flash |
| USB-C (UAC1 + HID) | áudio PCM 24/96, botões | firmware, log, SCSI/UBOOT (sem MSD), CDC |
| USB-C + UBOOT (após USB_KEY) | dump/escrita de flash, RAM read/write/jump, loader, `jlrunner` p/ executar código da RAM | Bluetooth (o rádio BT não roda nesse modo); sem USB normal |
| USB + BT ao mesmo tempo | **não** em stock: plugar USB desliga o rádio BT | — |

Observações do SDK (não expostas no stock do H3S; poderiam ser habilitadas em
firmware custom):
- **UART de debug**: `TCFG_DEBUG_UART_ENABLE 1` no board demo → `IO_PORTA_05`
  (TX), baud **2.000.000**, logs/exceções (`TCFG_EXCEPTION_LOG_ENABLE 1`).
  Não fica no USB-C; exigiría pad/abertura — não acessível por fora.
- **USB CDC (ttyACM)**: `TCFG_USB_SLAVE_CDC_ENABLE` existe no SDK (default 0);
  `task_pc.c` trata `usb_cdc_wakeup` e `cfg_tool_data_from_cdc` se
  `TCFG_CFG_TOOL_ENABLE` (default 0 → "FW编辑、在线调音" usa CDC ou UART em
  DP/DM). No H3S stock não há CDC (journal não mostrou `cdc_acm`).
- **Log em flash**: `debug_record.a` / `dlog` (`TCFG_DEBUG_DLOG_ENABLE`,
  `TCFG_CONFIG_DEBUG_RECORD_ENABLE`) são opcionais e **não** habilitados por
  padrão no demo; poderiam gerar log pós-crash em firmware custom.
- **BT em background com USB**: o SDK tem `TCFG_BT_BACKGROUND_ENABLE`
  (`pc.c` só desliga o BT de vez se ele estiver 0); o demo tem 1, mas o H3S
  stock claramente desliga o rádio BT com o cabo. Ou seja: **existe caminho de
  código** para BT+USB simultâneo em custom, mas não no stock — e o hardware
  teria de aguentar os dois (não testado).

### 5.2 Conclusão prática para debug

- **Hoje (stock):** só RCSP/BLE para controle/leitura e UAC1 USB para áudio.
  Para debug real de firmware: **UBOOT USB** (RAM/flash) é a única porta.
- **Firmware custom (futuro):** aí sim dá para expor log por USB CDC (ttyACM)
  ou UART, usar `cfg_tool`/`online_db` para tuning online de EQ, e talvez
  manter BT+USB juntos (via `TCFG_BT_BACKGROUND_ENABLE`); em troca, você
  abandona o uboot OEM se não souber preservá-lo (no badge, substituir o uboot
  e usar OTA dá brick silencioso — ver badge research).
- **Depurar "pelo Bluetooth com o cabo USB" (espelhar/loopback)**: não há
  nada disso no stock; o cabo desliga o BT. Um firmware custom poderia
  escrever logs num buffer e servi-los por RCSP ou USB CDC, mas isso é
  desenvolvimento nosso, não um recurso existente.

## 6. "Sem abrir o fone" — o que é viável e o que exige abrir

| Caminho | Abre o fone? | Precisa cortar/soldar? | Estado |
|---|---|---|---|
| Inspecionar USB-C no PC (`/sys/bus/usb/devices`, `snd-usb-audio`, HID) | não | não | **feito** (journal/descrição); confirmar interface list quando plugar |
| USB normal p/ áudio | não | não | funciona (validado) |
| UBOOT via **dongle 强制升级 / Pico + breakout USB-C** (USB_KEY 0x16EF) | **não** (usa o conector externo) | não se usar adaptador USB-C; só um breakout/pass-through | **NÃO TESTADO** no H3S; USB_KEY é validado em BR17/BR35 (família), BR28 "seems to work" |
| Soft-key via SCSI no PC mode | não | não | **indisponível em stock** (H3S não expõe MSD no USB; só UAC1+HID) |
| UART de debug (IO_PORTA_05) | provavelmente sim | sim/não (pads internos) | não mapeado no H3S; não é no USB-C |
| Pads internos D+/D- (se existirem) | sim (tampa/cápsula) | solda | só fallback se o conector USB-C não bastar; teardown 52audio mostra parafusos dentro da cápsula — não mapeamos pads |
| JTAG/SWD | sim | sim | JieLi tem ferramenta com "jtag 调试" no modo expandido do dongle (doc oficial), mas não há pinout/validação para o H3S; **não contar com isso** |

Detalhes para o caminho sem abrir:
- O USB-C do H3S transporta D+/D- do JL7018F6 (confirmado pelo áudio USB
  `3654:4a55`). Um **breakout USB-C pass-through** com D+/D-/GND + o Pico W
  (ou dongle oficial JieLi) permite injetar o `USB_KEY` **sem abrir** e sem
  soldar no PCB — só em um adaptador/cabo. Precisa de um **boot/reset** do CPU
  com o key presente.
- Cuidados elétricos: não ligar VBUS/3V3 do Pico no fone (o fone tem bateria;
  o badge research liga só D+/D-/GND); não alimentar o fone por dois lados;
  conferir pinout do breakout (USB-C tem CC1/CC2, SBU — não usar).
- Antes de qualquer tentativa no H3S: montar/validar o Pico com o **transporter
  BR35** (o repo tem código testado em AC707N) ou com loopback/LA, para não
  sair mandando key errado no fone. O ACK do key é D+/D- em GND 1–2 ms.

## 7. Testes propostos (nenhum feito ainda; em ordem)

1. **Sem risco, só áudio:** com o fone fora de chamada, plugar o cabo USB-C no
   PC e rodar `tools/linux/qcy-usb-inspect.sh` (ou ler
   `/sys/bus/usb/devices/*/bInterfaceClass` e `descriptors`). Confirmar
   UAC1+HID e a **ausência de MSD/CDC**. Guardar a lista de interfaces.
2. **UBOOT via USB-C (quando houver ok e adaptador):**
   - montar o breakout USB-C + Pico W com o handshake `0x16EF` (base:
     `jieli-ble-badge-research/tools/pi-pico-jl-dongle/br35-transporter`, que
     já faz key + PIO USB host + loader BR35; portar para BR28 usando
     `br28loader.bin` e `--chip br28`);
   - fone desligado → conectar apenas D+/D-/GND → energizar/ligar o fone com
     o key rodando; observar `4c4a:*` e o inquiry `BR28 UBOOT1.00`;
   - **primeiro comando só leitura**: `read 0x0 0x100` e depois
     `read 0x0 0x200000` duas vezes (`sha256` igual); **nada de write**;
   - `run app`/reset para voltar; verificar que o fone volta a parear normal.
3. **Se o dump sair:** analisar `flash.bin` (SFC scramble): achar `isd_config`,
   chipkey, `app_dir_head`, partições, flags de dual-bank/OTA, versão, NVRAM;
   validar `fwunpack_newfw.py`/`recrypt.py` em cima do dump; só depois pensar em
   editar/regravar (e sempre com backup duplo).
4. **Debug/log:** só em firmware custom — habilitar `TCFG_DEBUG_UART_ENABLE`
   (precisa de pad UART) ou `TCFG_USB_SLAVE_CDC_ENABLE`/`cfg_tool` (USB-C) e
   testar se BT+USB coexistem; antes disso, nada de log interno no stock.

## 8. Fontes internas e referências

- `docs/FIRMWARE-JIELI-PLATAFORMA.md` — plataforma AC701N/BR28, UBOOT, SDK,
  OTA, riscos (leitura detalhada).
- `docs/FIRMWARE-FORMATOS.md`, `docs/FIRMWARE-JL7018.md` — UFW/JLFS/chipkey,
  fluxo OTA, APK QCY.
- `/tmp/opencode/refs/jl-uboot-tool/docs/{how-to-enter-uboot,what-is-uboot,usb-protocol,usb-loader-v2}.md`
  e `data/{chips,usb-loaders}.yaml` (br28).
- `/tmp/opencode/refs/jl701n_le_audio_2.0.0/SDK/apps/common/device/usb/device/{msd_upgrade.c,msd.c,task_pc.c,usb_device.c}`;
  `apps/common/device/usb/usb_common_def.h`; `apps/soundbox/board/br28/sdk_config.h`;
  `apps/soundbox/mode/pc/pc.c`.
- `/tmp/opencode/refs/jieli-ble-badge-research/{docs/bg02-hardware.md,docs/ota-howto.md,docs/dump-firmware.md,tools/pi-pico-jl-dongle/README.md,tools/pi-pico-jl-dongle/br35-transporter/README.md}`.
- JieLi docs: `https://doc.zh-jieli.com/Tools/zh-cn/dev_tools/forced_upgrade/` (强制升级工具 4.0 / upgrade_and_download),
  `https://doc.zh-jieli.com/AC79/zh-cn/master/module_example/peripherals/usb.html` (USB virtual serial log),
  `https://doc.zh-jieli.com/SDKWiki/master/Jieli-Tech/fw-AD1NN_GP-MCU_SDK/getting-started/flashing.html`.
- Journal desta máquina, 24/12/2026 07:39:41: `idVendor=3654 idProduct=4a55`,
  `Jieli Technology QCY H3S`, `snd-usb-audio` (1:1/1:2/2:1) + HID 1.3; sem
  `usb-storage`/`cdc_acm`.
- `docs/QUALIDADE-MAXIMA.md` §2 (UAC 24-bit/96 kHz, `3654:4a55`),
  `docs/MIC-QUALITY.md`, `docs/qcy-fix.md` (cabo desliga BT; UAC1+HID).