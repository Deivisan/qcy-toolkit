# Plataforma JieLi (AC701N/BR28 e família) — arquitetura, formatos, OTA/auth, SDK e caminhos para o H3S

Pesquisa paralela (24/12/2026), **somente leitura**, sobre os clones em
`/tmp/opencode/refs`: `jielie` (kagaimiq), `jl-uboot-tool` (kagaimiq),
`jl-misctools` (kagaimiq), `ghidra-jieli` (Quarkslab),
`jieli-ble-badge-research` (ElectronicCats), `Android-JL_OTA` (Jieli-Tech
oficial), `fw-Bootloader` (Jieli-Tech oficial), `Quicky` (hui1601),
`web-bluetooth-e87` (hybridherbst) e `Alternative-HeyCyan-App-and-SDK`.

**Nada foi executado no fone, nada de Bluetooth foi tocado.** Onde o texto diz
"hipótese", "inferência" ou "NÃO TESTADO", não há validação de hardware.
Complementa (não substitui) `docs/FIRMWARE-FORMATOS.md` e
`docs/FIRMWARE-JL7018.md`, que já descreviam os formatos a partir de leitura
estática do APK; aqui entram as confirmações dos clones, principalmente o RE do
AC707N/BR35 (família vizinha do BR28) e o SDK OTA oficial.

---

## 1. Arquitetura AC701N/BR28 e o que os clones confirmam

### 1.1 O que está declarado nos clones

`jl-uboot-tool/data/chips.yaml` (linhas 390–399):

```yaml
br28:
    name:
        - AC701N
    arch: pi32v2
    uboot1.00:
        protocol-version: v2
        quirks:
            memory-rw-mengli-crypt: yes
```

- **Não há bloco `memory:` para br28** nesse `chips.yaml` (o kagaimiq só
  preencheu mapas de SRAM/SFC para chips antigos; BR17–BR25 etc.). Portanto
  **os endereços de SRAM/flash do BR28 não estão confirmados pelos clones**.
  O que o clone afirma é: arquitetura **pi32v2**, UBOOT `1.00` protocolo **v2**
  e o quirk `memory-rw-mengli-crypt: yes` (o UBOOT1.00 do BR28 cifra/decifra
  memória com o "MengLi cipher" durante `mem_write`/`mem_read`).
- `jl-uboot-tool/data/usb-loaders.yaml` (seção `br28`):
  `file: loaderblobs/usb/br28loader.bin`, **`address: 0x120000`**,
  **`encryption: MengLi`**, `block-size: 512`, `protocol-version: v2`.
  Ou seja, o loader é carregado em RAM em **0x120000** (não em 0x2000/0x12000
  como chips mais antigos), escrito em blocos de 512 B cifrados com MengLi
  (implementado como `jl_crc_cipher` em `jltech/cipher.py`, XOR com CRC da
  string GB2312 `"孟黎我爱你，玉林"`). Ver
  `jluboottool.py:654-725`.
- `jl-uboot-tool/README.md` (tabela "Supported chips"):
  `BR28 | AC701N | seems to work`. O próprio README ressalva que a ferramenta
  foi validada de fato só em AC690–AC696N (BR17–BR25) e que chips mais novos
  têm quirks de protocolo.
- `jl-uboot-tool/docs/what-is-uboot.md`: **BR23 em diante tem `uboot.boot`
  reduzido**; o download USB fica no **MaskROM (UBOOT1.00)**, que só lê/escreve
  memória e executa código; é preciso subir o `loader` para ter flash
  read/write. BR28 está nessa geração (não é UBOOT2.00).
- `fw-Bootloader/README.md` (oficial): AC701N/BR28 está na tabela
  `AC701N -> br28`, projeto `user_boot/cpu/br28/br28_uboot.cbp` e
  `user_boot/cpu/br28/Makefile`. Isso confirma o mapeamento de família e que
  o bootloader de usuário (segundo estágio, com atualização UART/USB-HID) é
  aberto, mas **não é o MaskROM/UBOOT1.00** que o jl-uboot-tool usa.
- `jielie/cpu/pi32v2.md`: ELF machine ID `0xF1` (241), little-endian,
  32-bit, 16 GPRs `r0..r15`, pares formam registradores de 64 bits, instruções
  de 16/32/48 bits, SFRs `reti/rete/retx/rets/psr/.../sp/pc`. `ghidra-jieli/`
  é o processador Ghidra para pi32v2 (Quarkslab), derivado do módulo original
  do kagaimiq; o README diz "covers most instructions, some remain unknown".
  Há também um processador para pi32 (antigo) e q32s (AC632N/AC630N).
- `jielie/` **não tem pasta de chip br28/br35**; só vai até `br25`. Portanto
  datasheet/endereços do JL7018F6 continuam vindo de fora dos clones
  (o `docs/CHIP-JL7018F.md` deste repo: 2 MB flash, 640 KB SRAM, dual-core
  160 MHz, QFN-40 5x5, USB OTG full-speed).

### 1.2 O que o RE do AC707N/BR35 (badge) mostra por analogia

`jieli-ble-badge-research` cobre **AC707N/BR35** (E87, DG01, BG02), que é a
geração seguinte ao BR28 e usa o mesmo esquema de UBOOT/loader:

- `docs/bg02-hardware.md`: SoC `AC7076A6`, flash SPI NOR interna de **2 MiB
  (ID `0x856015`), LoaderV2 device type 3; chip key lido da unidade
  `0xB165`; bootloader `BR35 UBOOT1.00`; USB **VID:PID `4c4a:2942`**;
  loader `br35loader.bin` (27 648 B) carregado em **RAM `0x102600`** com
  argumento **`0x0081`** (div1 + modo SPI; ver a regra dos bits em
  `jl-uboot-tool/docs/usb-loader-v2.md` §"Arguments field": bits 0–3 alvo,
  4–7 div de clock, 12–15 modo SPI); buffer USB do loader 32 KiB, leitura de
  flash em blocos de 4 KiB. Leitura de `[0x000000, 0x200000)`.
- `docs/dump-firmware.md`: E87 tem 4 MiB; `lsusb | grep 4c4a:2942` mostra
  `BR35UBOOT1.00`; a escrita crua em `0x0` restaura o dump inteiro.
- O loader do BR35 no fork usado pelo badge
  (`HeikkiRadu/jl-uboot-tool`, submodule em `.gitmodules`) não está no clone
  local do kagaimiq; o nosso `/tmp/opencode/refs/jl-uboot-tool` não tem
  seção br35 em `chips.yaml`/usb-loaders. Portanto, para o BR28, o loader
  oficial de fato é `br28loader.bin` com `0x120000` + MengLi.
- **Para o H3S (JL7018F6) especificamente:** não há BR28/BR35/JL7018 no
  `chips.yaml` local do kagaimiq além do br28 "seems to work"; usar
  `--chip br28`/loader BR28 é **inferência** (o JL7018F6 é vendido como
  família AC701N? o teardown diz JL7018F6; o próprio repo `docs/CHIP-JL7018F.md`
  documenta JL7018F6 como genérico da linha JL701N/AC701N). Isso **NÃO foi
  testado** em nenhum H3S.

---

## 2. Formatos: `.ufw`, JLFS/new-fw, `.bfu`, Qix wrapper

### 2.1 O `.ufw` é um container de duas camadas

Confirmado por `jl-misctools/firmware/fwunpack_newfw.py` (funções
`load_ufw_now`/`parsefw`):

1. **Camada externa (container UFW)**: header de `0x40` B + `numents` entradas
   de `0x50` B + dados. Header e tabela são embaralhados com
   `jl_enc_cipher(..., key=0xFFFF)` (XOR LFSR, chave fixa pública).
   Header `<HHIHHI48s`: `hdrcrc, listcrc, imgsize, numents, wa3, wa4,
   chipname[48]`. Entrada `<HHHHIII44s16s`:
   `etype, eindex, edcrc, ewa1, eoffset, esize, esize2, ewa2, ename`.
   - `etype == 0` = `flash.bin`, a imagem crua completa da flash (com header
     de 32 B do BootROM, já no formato em que fica na flash, isto é,
     SFC-scrambled na área de app).
   - `hdrcrc` e `listcrc` são validados; o `edcrc` dos dados é só avisado
     ("data crc mismatch but who cares?").
   - `load_fwsc` aceita também `.fwsc` (20 blocos de 0x30 aproveitando 0x2F
     → header de 0x3B0, offskew 0x10); `load_raw` aceita imagem crua.
2. **Camada interna (imagem de flash / new-fw)**: `parse_newfw` procura o
   header de flash de 32 B nos offsets `[0, 0x1000, 0x10000, 0x80000,
   0x100000, 0x180000]`, decifrando com `0xFFFF`. Campos
   `<HH4sIBBBB16s`: `fhcrc, fburnersz, fvid, fflashsz, ffsver, fblockalign,
   fresvd, fspecopt, fpid`; `vid`/`pid` ficam em claro (o unpacker os
   recopia do arquivo original). `ffsver` 0x00=BR18, 0x01=BR22, 0x02=BR23?,
   0x03=BR25? (ver `jielie/datafmt/jlfs.md`).
   A partir daí lista **JLFS** (`JLFSIterator`): entrada de 32 B
   `<HIIBBH16s` = `hcrc, dcrc, offset, size, flags, resvd, index, name`.
   - Topo (chave 0xFFFF): 1ª entrada é o SPL `uboot.boot` (conteúdo BANKCB,
     flag `0x40` = comprimido LZ4 com dicionário do BootROM);
     `app_dir_head` (flags `0x81`, campo `offset` = **entry point**);
     `isd_config.ini` (config `[SYS_CFG_PARAM]`; também contém o
     **chipkey.bin** de 32 B + CRC16 no início!); `key_mac` (flag `0x10`,
     área reservada).
   - Área de app/recursos: `JLFSIterator(..., key=chipkey, sfc=True)`
     decifra blocos de 32 B com `jl_sfc_cipher` (chave por bloco =
     `chipkey ^ (offset_rel >> 2)`). Extrai `files/` (`app.bin`,
     `cfg_tool.bin`, etc.), diretórios `0x83`, entradas reservadas `0x10`.
     O chipkey é decodificado de `isd_config.ini` por
     `jltech/chipkeybin.py:chipkeybin_decode` (32 B: soma dos 16 primeiros vira
     limiar; bit *i* = `(data[16+i] ^ data[15-i]) < limiar`).
   - Escrita do resultado em `decrypted.bin`, `top/`, `files/`,
     `jlfw.yaml` (`base-offset`, `chip-key`, `entry-point`, `spl.compressed`,
     `app-files`, `res-files`).

O `docs/ota-howto.md` e `tools/ufw-repack/README.md` do badge confirmam na
prática o **dual bank** de outro jeito: um UFW **vanilla** (não-Qix) pode ter
duas cópias `flash.bin` e `flash2.bin` (o patch de aplicação escolhe o banco;
`make_app_only_ufw.py` remove a duplicata), além de uma entrada
`ota.bin` de **etype 100** (o updater/lcflash que roda no device;
`transplant_ota.py` troca essa entrada). O `.ufw` do OEM E87 ainda tem um
**wrapper Qix de 27 bytes** (magic `bcaf`, ver `tools/qix-ble/qix_ble/image.py`
e `tools/ufw-repack/wrap_qix.py`); isso é específico do app ZRun/E87, **não**
do formato JieLi. `parse_outer.py` detecta e ignora o wrapper.

### 2.2 `recrypt.py` e `chipkey`

`jl-misctools/firmware/recrypt.py`: cifra/decifra uma faixa `[start, end]`
(inclusivo) em blocos de 32 B com `jl_enc_cipher`, derivando `key ^ (off-start
>>2)`; `srckey`/`dstkey` < 0 desliga a etapa. Serve para converter o
envelope/área entre chave `0xFFFF` (topo) e `0x<chipkey>` (app/SFC) — e
também para reembaralhar um firmware modificado.

`jl-misctools/keyfile/`: o **key file** de 72 caracteres ASCII
(`keyfparse.py`/`keyfgen.py`, `jltech/chipkeyfile.py`): 64 hex = 16 B
cifrados com AES-128-ECB + 16 B de chave AES; decifra para
`"<chipkey:04x>a000\0"` (ex.: `baca.key` → `BACAA000\0`); 8 hex finais =
CRC32 (poly `0x104C11DB7`, init `0x26536734`, refletido). É o formato que o
`isd_download` oficial usa para saber a chipkey da unidade ao gravar. **Não
é OTP**; é só um transporte. O repo não documenta write-protect nesse arquivo.

### 2.3 Ler/parsear firmware baixado do app oficial (hipótese)

- O **conteúdo** do firmware do app QCY é um `.ufw`/imagem JieLi (como o app
  manda bytes cegos ao fone via opcodes `0xE1..0xE8`, ver
  `docs/FIRMWARE-JL7018.md` §3): `fwunpack_newfw.py` deve abrir qualquer
  `.ufw` da família, extrair `flash.bin`, listar JLFS e revelar o chipkey do
  próprio arquivo.
- **Onde achar o link:** o APK QCY Audio **não** traz URL fixa; consulta
  `POST https://qcyaudio.qcy.com/earphoneoOta/findEarphoneoOta` com
  `{firmwareVersion, modelId=VendorId, classMac, otherMac}` e exige
  `Authorization: Bearer <token>` (ver `docs/FIRMWARE-JL7018.md` §7 e
  `docs/PESQUISA_QCY_AUDIO_APK.md`). O download força sufixo `.ota`, que
  nesse caso é o arquivo de firmware propriamente dito (não confundir com o
  `.ota` de tom/tema, que é formato do app, Ver §3.4 de
  `docs/FIRMWARE-FORMATOS.md`). **Hipótese, não testado:** capturar a
  resposta autenticada do app (mitmproxy no Android) ou usar o endpoint com
  o token da conta e comparar o arquivo baixado com `fwunpack_newfw.py`.
  Enviar MAC ao servidor QCY é ação externa — precisa de ok do Deivi.

---

## 3. Caminhos de dump/flash

> **USB-C do H3S (24/12/2026):** o conector é o USB nativo do JL7018F6
> (`VID 3654:4A55`, UAC1 + HID, sem MSD/CDC em stock) — log, debug, USB_KEY
> sem abrir o fone e a questão do "kernel" estão em
> [`USB-DEBUG-FIRMWARE.md`](./USB-DEBUG-FIRMWARE.md).

### 3.1 UBOOT USB (MaskROM, "UBOOT1.00")

- **Como entra** (`jl-uboot-tool/docs/how-to-enter-uboot.md`):
  - **USB_KEY = `0x16EF`** (16 bits, bit 0 primeiro, D- clock e D+ data
    alternando, ~50 kHz no teste Pico W do badge) enviado continuamente no
    boot; o chip responde puxando D+/D- a GND por 1–2 ms (ACK). Depois o host
    conecta o barramento USB. Chip também entra sozinho se não conseguir
    bootar da flash (flash vazia/inválida).
  - **ISP_KEY** (chips recentes): payload pelo protocolo ISP antes do boot.
  - Via **dongle oficial** ("USB Updater"): um chip JieLi (AC69xx/AC5213B)
    que só gera o sinal USB_KEY e comuta o bus.
  - Cuidado de barramento: após o key o chip enumera FS para medir SOF
    (1 kHz) e calcular o clock; outros dispositivos FS/LS no mesmo bus podem
    atrapalhar (usar outro controlador ou hub USB 2.0 com TT).
- **Transporte**: dispositivo **USB Mass Storage** com SCSI vendor-specific;
  CB de 16 B (opcode+subopcode+args, padding 0xFF). Ver
  `docs/usb-protocol.md` e `docs/usb-loader-v2.md`. Opcodes principais:
  `0xFB00/01/02` erase block/sector/chip, `0xFB04` write flash,
  `0xFB06` write memory, `0xFB08` jump to memory (com arg 16 bits),
  `0xFD05` read flash, `0xFD07` read memory, `0xFC09` read key,
  `0xFC0A` online device, `0xFC0B` read ID, `0xFC0C` run app,
  `0xFC0E` flash CRC16, `0xFC12` write key (**OTP irreversível**),
  `0xFC14` USB buffer size, `0xFC15` loader version, `0xFC16` MaskROM ID.
- **Quirk br28**: em UBOOT1.00 de BR23+, `write/read memory` cifram/decifram
  o payload com **MengLi** (o `chips.yaml` marca
  `memory-rw-mengli-crypt: yes`); o loader em si **não** decifra os dados de
  memória. No `jluboottool.py`, `menglicrypt` é ligado/desligado conforme o
  quirk vs. a cifra declarada do loader; para o loader br28 (MengLi) o código
  termina **não** aplicando `jl_crc_cipher` antes de `mem_write` porque o
  próprio UBOOT aplica/desfaz a cifra MengLi (lógica de dupla negação nas
  linhas 686–709). Ou seja: o repo espera que o UBOOT1.00 do br28 aceite os
  blocos do loader já "claros" e cuide da cifra MengLi.
- **Fluxo do jluboottool** (`jluboottool.py:650-770`):
  1. enumera o MSC, faz SCSI INQUIRY; `vendor` (ex. "BR28"?) vira chipname no
     `chips.yaml`, `product == "UBOOT1.00"` dispara upload do loader;
  2. `mem_write` dos blocos do loader (512 B) no endereço do yaml
     (br28: `0x120000`); `mem_jump 0x120000 <argument>` (argumento padrão:
     `(spimode<<12)|(clkdiv<<4)|target`, ex. `0x0081` = div1 + SPI);
  3. entra em `JL_LoaderV2`: imprime chip key (`0xFC09`), online device,
     e abre shell com `read/write/erase/erasechip/dump/memread/memwrite/
     memjump/reset`. O `do_reset` usa `run_app`.
- **Status BR28** ("seems to work" no upstream). No BR35, o badge validou
  `4c4a:2942` + loader BR35 `0x102600` arg `0x0081` + leitura de 4 MB.
  Para o **BR28/JL7018F6 do H3S**: VID `4c4a` e PID desconhecido;
  `0x120000`/loader br28/MengLi são a aposta do yaml, **NÃO TESTADO**.
- **Acesso físico**: precisa expor **D+/D−/GND** (pads ou testpoints da PCB) e
  uma chave USB_KEY (Pico W / adaptador; em `tools/pi-pico-jl-dongle` do
  badge há implementação RP2040 que emite `0x16EF` e faz PIO-USB; alternativa
  é um dongle oficial). No H3S ainda não há mapa de pads/teardown do PCB.

### 3.2 RCSP OTA (o caminho "natural" do fone)

- **Onde fica no H3S (validado neste repo, sem auth):** service
  `0000a002-0000-1000-8000-00805f9b34fb`, write
  `00000001-0000-1000-8000-00805f9b34fb`, notify
  `00000002-0000-1000-8000-00805f9b34fb` — ver `qcy_h3s/device.py:123-125`
  e `qcy_h3s/rcsp.py`. **Atenção:** o SDK do badge AC707N expõe RCSP em
  `0000AE00-...` com `AE01` (write) / `AE02` (notify) — ver
  `jieli-ble-badge-research/tools/qix-ble/qix_ble/service.py`. Os UUIDs
  mudam por configuração de SDK/placa; o **framing é o mesmo**
  (`FE DC BA | flag | opCode | len BE16 | ... | EF`, ver
  `qcy_h3s/rcsp.py` e `qix_ble/rcsp_frame.py`). No H3S o handshake validado
  é `NOTIFY_COMMUNICATION_WAY` (op `0x0B`, params `00 00`) após conectar
  (`qcy_h3s/device.py:269-272`); o repo **não** implementou/validou o
  handshake de auth RCSP no H3S.
- **Protocolo OTA oficial (Android-JL_OTA, Jieli-Tech):** README_en lista
  suporte a `AC707N, AC703N, AC701N, AC697N, AC696N, AC695N`; é a biblioteca
  `jl_bt_ota_V1.11.0_11015-release.aar` (fonte Java só do demo/app; o core
  RCSP está no AAR + libs nativas `libjl_ota_auth.so`/`libjl_auth.so`). A
  documentação oficial fica em
  `https://doc.zh-jieli.com/Apps/Android/ota/en-us/master/index.html`
  (links em `doc/ReadMe.txt`). Suporta BLE e SPP, single-backup e dual-backup,
  reconexão automática, MTU 270/500.
- **Fluxo RCSP OTA** (do RE em `qix_ble/rcsp_ota.py` e do APK em
  `docs/FIRMWARE-JL7018.md` §3; opcodes `0xE1..0xE8`):
  `E1 GET_FILE_INFO_OFFSET` (fone devolve `{offset,len}` do "update file
  flag" dentro do arquivo), `E2 INQUIRE_CAN_UPDATE` (app manda os bytes do
  flag; fone responde 0=ok, 1=bateria, 2=arquivo inválido, 3=mesma versão,
  4=TWS, 5=estojo, 6=já atualizando, 7=dupla conexão), `E3 ENTER_UPDATE_MODE`
  (reinicia no loader/update mode), `E8 NOTIFY_CONTENT_SIZE`,
  `E5 SEND_FW_UPDATE_BLOCK` (**modelo pull**: o fone pede
  `[offset u32 BE][len u16 BE]` e o app responde com os bytes crus do
  arquivo — **sem CRC por bloco**), `E6 GET_REFRESH_FW_STATUS`
  (0=ok, 0x80=loader baixado/relink para segundo passe dual-bank, 1=verify
  fail, 3=key mismatch, 5=uboot mismatch...), `E7 SET_DEVICE_REBOOT`.
  No fluxo dual-bank, depois do `0x80` o app manda `OP_SWITCH_DEVICE`
  `0x0B {way=0x00, reconnect=0x01}` no link ainda aberto e o fone dropa e
  volta em outro endereço para o segundo passe.
- **Auth RCSP** (handshake de 6 passos **raw** em AE01/AE02, fora do framing
  `FE DC BA`): ver §4. O SDK oficial tem `setUseAuthDevice(true)` por
  padrão ("Choose based on firmware configuration").
- **O que o H3S já respondeu** (`docs/FIRMWARE-JL7018.md`): `GET_TARGET_INFO`
  diz `SUPPORT_DOUBLE_BACKUP=1` (dois bancos!), `VID_AND_PID 1C 52 41 7C`
  (PID `0x417C`=16764), `ATTR_TYPE_AUTH_KEY` 16 B presente, MTU 272/540,
  `GET_DEV_MD5 0xD4` recusa fora do modo update. **Nenhum `E1/E2/E3` foi
  enviado ao H3S** — NÃO TESTADO.

### 3.3 Qix FD00 (só o badge E87/AC707N com app ZRun)

- `qix_ble/service.py`/`ota-howto.md`: service 128-bit
  `C2E6FD00-E966-1000-8000-BEF9C223DF6A`, chars `FD01` notify, `FD02` write,
  `FD03` ctrl (e `FD04/FD05` não caracterizadas, suspeitas de canal
  secundário; `FD05` no subscribe set **quebra** o OTA no E87). É um canal
  **sideband do app Qix/ZRun**, sem auth, com opcode `0xC0 REQ_UPDATE`
  (timeout ~15 s no OEM) e wrapper de 27 B magic `bcaf` no `.ufw`. O
  `ota-howto.md` diz explicitamente **"E87 only. The DG01 has no FD00 — its
  OTA is pure RCSP"**. Ou seja, FD00 é **do firmware OEM do badge**, não da
  plataforma JieLi; **não se espera FD00 no H3S**, mas o GATT do H3S não foi
  inspecionado em busca dele (NÃO TESTADO; provavelmente ausente).
- O que **generaliza** do badge para BR28/H3S: UBOOT USB (VID 4c4a, USB_KEY
  0x16EF, loader em RAM, protocolo loader v2), formato JLFS/new-fw + UFW,
  chipkey/SFC, RCSP OTA `E1..E8` e framing `FE DC BA`. O que é
  **específico BR35/E87**: endereços `0x102600`/geom. 4 MiB, chipkey
  `0x9847`/PID 1558, `FD00`/Qix, dual-bank 0x17E000/0x33E000.

---

## 4. Autenticação e criptografia

Há **quatro coisas diferentes** que não podem ser confundidas:

| Mecanismo | O que é | Onde está | Cobre |
|---|---|---|---|
| **Auth RCSP (E1 / "JliCipher")** | challenge-response de 6 passos; cifra de bloco 16 B com chave fixa `STATIC_KEY = 06775F87918DD423005DF1D8CF0C142B` e `MAGIC = 112233332211`, SBOX/ISBOX/KS_TABLE hardcoded | `qix_ble/auth.py` (port do `libjl_auth.so` do APK ZRun, validado em disassembly ARM64 e KAT real E87); `web-bluetooth-e87/protocol-understanding/jl_auth_v3.py` | Gate de sessão RCSP/OTA/fs (AE00 no badge). Não é a chipkey da flash. |
| **Chipkey (SFC)** | chave 16-bit (ex. 0x9847 E87, 0xB165 DG01, 0xFFFF sem chave) | gravada em OTP/eFuse; também viaja no `isd_config.ini` do firmware | Cifra "de confidencialidade" `jl_sfc_cipher` dos blocos de 32 B da área de app/recursos na flash |
| **Chipkey OTP WRITE_KEY** | comando `0xFC12` com VPP 5000; apenas apaga bits (`nova = nova & atual`) | `jl-uboot-tool/docs/usb-loader-v2.md`, `jltech/uboot.py:write_chipkey` | **Irreversível**; quebra a unidade se errado. READ_KEY (`0xFC09`) é livre. |
| **Envelope `.ufw`** | `jl_enc_cipher` com chave constante `0xFFFF` | `fwunpack_newfw.py`, `jltech/cipher.py` | Só ofuscação/embaralhamento; não é segurança |

Detalhe do **auth RCSP** (`qix_ble/auth.py`, `docs/ota-howto.md`,
`web-bluetooth-e87`): handshake **raw** em AE01/AE02, 6 passos:
1. phone→AE01: `00 || random16`;
2. dev→AE02: `01 || encrypt(random16)` (phone confere);
3. phone→AE01: literal `02 70 61 73 73` (`"\x02pass"`);
4. dev→AE02: `00 || challenge16`;
5. phone→AE01: `01 || encrypt(challenge16)`;
6. dev→AE02: literal `"\x02pass"`.
O cipher é `function_E1test` com `STATIC_KEY`/`MAGIC` fixos — a "chave" está
no APK/SO, não é segredo por dispositivo. Ele **gateia as operações RCSP
pós-auth** (OTA, filesystem, etc.) em firmwares com auth habilitada; no badge
o OTA nativo só anda depois do handshake. No H3S, o `GET_TARGET_INFO`
devolve `ATTR_TYPE_AUTH_KEY` (16 B ASCII) e o app Android tem
`setUseAuthDevice(true)` por padrão; **não sabemos se o OTA do H3S exige
auth** e não testamos. `AUTH_CODE=0` é default no `isd_config.ini` segundo a
doc oficial (pode ser alterado na compilação do firmware).

**Riscos de brick e recuperação**:
- Interromper OTA/escrita (bateria fraca, queda de BLE) durante o CODE pode
  brickar a aplicação. O H3S tem `SUPPORT_DOUBLE_BACKUP=1`, que deveria manter
  o banco antigo; o badge confirma na prática que o dual-bank salva de apply
  ruim **desde que** o uboot OEM esteja intacto. Se subir imagem SDK com uboot
  nativo/diferente via OTA, o badge "bricks silenciosamente no apply" (ver
  `ota-howto.md`).
- **Nunca** mandar `WRITE_KEY`; é OTP irreversível.
- Recuperação garantida só com acesso **USB UBOOT** (BootROM independe da
  flash; escrever dump byte-exato de volta em `0x0` + reset). Sem pads
  D+/D− e sem conseguir entrar em UBOOT, um brick de bootloader é irrecuperável
  por BLE.
- `FLASH_WRITE_PROTECT` (parâmetro de flash do SDK) protege **escrita**, não
  leitura; não há read-out protection documentada. O dump sai cifrado com a
  chipkey do próprio fone (SFC), não em claro. `docs/bg02-hardware.md` e
  `docs/dump-firmware.md` mostram o ciclo dump→restore validado em units
  próprias (nunca gravar dump de outra unidade: `key_mac`/MAC é clonado).

---

## 5. SDK, toolchain e firmware custom

### 5.1 Disponibilidade (verificada agora com `git ls-remote`)

- **SDK AC701N (soundbox):**
  `https://gitlab.zh-jieli.com/soundbox/novisualization/ac701n_soundbox_sdk`
  responde **anônimo** (sem login): HEAD `a1f4bb08...`, branch
  `SDK_1.3.1_beta3` etc. É o SDK oficial de **caixa de som** para AC701N/BR28
  (o mesmo já citado em `docs/FIRMWARE-FORMATOS.md` §7).
- **SDKs públicos JL701N (BR28) no GitLab da JieLi (confirmados 24/12/2026,
  também clonados em `/tmp/opencode/refs`):**
  - `https://gitlab.zh-jieli.com/JL-Studio/Leaudio/701N/jl701n_le_audio_2.0.0`
    — `jl701n_V200-@20250221`, ~378 MB; traz `SDK/cpu/br28/`,
    `SDK/JL701N.cbp` (compilador `pi32v2_r3_large_lto_compiler`), `Makefile`
    com caminho Linux (`/opt/jieli/pi32v2/bin/clang`), fonte do servidor
    RCSP em `apps/common/third_party_profile/jieli/rcsp/`, board demo em
    `apps/soundbox/board/br28/`, `cpu/br28/tools/download/earphone/download.bat`
    (usa `anc_coeff.bin`, `anc_gains.bin`, `br28loader.bin`, `ota.bin`,
    `isd_download.exe` `-dev br28 -boot 0x120000`), `tones`, `json_to_res.exe`.
  - `https://gitlab.zh-jieli.com/JL-Studio/SoundBox/701N/JL701N_SoundBox_1.0.0`
    — `jl701n_V100-@20241120`, ~84 MB.
  - `https://gitlab.zh-jieli.com/ai_test/701n` — público (não examinado).
  Mesmo sendo soundbox/LeAudio e não um SDK de headphone, é a mesma
  plataforma BR28/AC701N e inclui artefatos de earphone/ANC.
- **SDK do badge AC707N (BR35, referência de build Linux):**
  um submodule git em `https://gitlab.zh-jieli.com/e_badge/e_badge_707_sdk_200`
  (branch `main`, pinned `d0167685d032d745d88fe50233302edd46941622`), clonável
  anonimamente (`jieli-ble-badge-research/.gitmodules`; confirmado por
  `git ls-remote`). ~1,1 GB.
- **SDK de headphone para AC701N:** não foi encontrado/confirmado nos clones
  nem em teste anônimo simples (uma tentativa de caminho genérico
  `headphone/headphone_sdk` falhou pedindo credencial — não prova ausência,
  só que esse nome não é público). O H3S é headphone (ANC, multipoint, LDAC),
  enquanto o SDK AC701N público é soundbox; um firmware custom "de verdade"
  precisaria do SDK de headphone/BR28 com os drivers de codec/ANC/rádio do
  H3S ou de reimplementar sobre o SDK soundbox (muito trabalho e risco). Ver
  §5.4.
- **Bootloader:** `https://github.com/Jieli-Tech/fw-Bootloader` já inclui
  `user_boot/cpu/br28` e as fontes `user_boot/app/src/*` (USB HID/UART
  update); compila com o mesmo toolchain e `.a` vendor
  (`include_lib/liba/br28/uboot.a`). Licença/uso: repositório oficial
  Jieli-Tech.
- **Android-JL_OTA** (oficial) e **fw-Bootloader** (oficial) são os dois
  repos oficiais úteis; `Alternative-HeyCyan-App-and-SDK` é SDK de óculos
  (não tem relação com o H3S; inclui discussão de OTA de outros fabricantes,
  não do JL7018).

### 5.2 Toolchain pi32v2

- `jieli-ble-badge-research/scripts/setup-jieli-toolchain.sh`: baixa
  `https://pkgman.jieliapp.com/s/linux-toolchain` (redireciona para Aliyun
  OSS), arquivo `jieli-linux-toolchains-20250805.1.tar.xz` (~200 MB?,
  sha256 validado `f686586b...`), extrai para
  `tools/jieli-toolchain/pi32v2` e cria symlink `/opt/jieli`; o compilador é
  `/opt/jieli/pi32v2/bin/clang` — **clang 4.0.1 fork da JieLi**, alvo
  `pi32v2 -mcpu=r3` (ver `docs/build-badge-firmware.md` linha 66).
- Post-build Linux: `https://pkgman.jieliapp.com/s/linux-postbuild`
  (`jieli-linux-post-build-tools-20260908.1.tar.xz`), com
  `isd_download, ufw_maker, fw_add, packres, json_to_res, fat_comm,
  remove_tailing_zeros` — ELF x86-64 nativos, **sem wine/docker**
  (`scripts/setup-badge-build.sh` passos 4–5). Versão Windows também existe
  (`pkgman.jieliapp.com/s/win-toolchain`,
  `https://jl-update.oss-cn-shenzhen.aliyuncs.com/2.5.3.exe` citado em
  `docs/bg02-hardware.md`).
- Fluxo do badge no Linux (`docs/jieli-sdk-build.md`,
  `docs/build-badge-firmware.md`):
  1. `scripts/setup-badge-build.sh` instala toolchain, clona SDK, aplica
     `patches/badge/badge-menu.patch`, instala post-build e chipkey
     `chipkey_9847.bin` em `SDK/cpu/br35/tools/download/watch/`;
  2. `scripts/build-badge-fw.sh --ota` roda `make MENU=1 BOARD=e87` no SDK
     (GNU Make + bash; variáveis `TOOL_DIR=/opt/jieli/pi32v2/bin`,
     `SYS_LIB_DIR=/opt/jieli/pi32v2/pi32v2-lib/r3-large`,
     `SYS_INC_DIR=/opt/jieli/pi32v2/pi32v2-include`);
  3. o SDK gera `SDK/cpu/br35/tools/app.bin` (~973 KB) e o
     `download.sh` chama `isd_download` com `-dev br35 -uboot uboot.boot
     -app app.bin -tone ... -res cfg_tool.bin p11_code.bin config.dat
     -flash-params flash_params_v3.bin -output-fw jl_isd.fw -output-ufw
     update.ufw` (ver `docs/jieli-sdk-build.md` §"Internal pipeline" e
     "args"); gera `update.ufw` (~2,27 MB, **USB-only**, leva o uboot nativo)
     e `jl_isd.fw`/`jl_isd.bin` para USB-ISP; o BLE OTA usa só `app.bin`
     costurado num `.ufw` OEM (ou `swap_app.py`/`repack_ufw.py`).
  4. `tools/ufw-repack/` é Python puro (sem wine) para parse/patch/repack de
     UFW OEM, incluindo `swap_app.py` (troca `app.bin` preservando OEM uboot),
     `dump2ufw.py` (dump cru → UFW vanilla com loader `ota.bin`),
     `repack_ufw.py`, `wrap_qix.py` (wrapper Qix).
- A doc mais antiga `docs/jieli-sdk-build.md` descreve ainda o caminho
  wine+docker (`scottyhardy/docker-wine`, `isd_download.exe`,
  `lz4_packet` Linux) usado antes da ferramenta Linux nativa; o fluxo
  principal atual do badge é o Linux nativo.
- `ghidra-jieli`: para analisar o binário do H3S depois de um dump;
  `ghidra-jieli/README.md` avisa que pi32v2 ainda tem instruções desconhecidas.

### 5.3 O que seria preciso para compilar um firmware do H3S

1. Dump próprio do H3S via UBOOT USB (não existe ainda) para ter geometria
   real da flash, partições, `key_mac`, chipkey, versão de uboot e
   parâmetros de SDK (`isd_config.ini`).
2. SDK/board files de **headphone BR28/JL7018F6** com os drivers do H3S
   (codecs, ANC, key mapping, LED, multipoint, LDAC) — não disponível
   publicamente até onde os clones mostram. Usar o SDK soundbox AC701N
   `ac701n_soundbox_sdk` como base do **core** BR28 (boot/UBOOT/rádio BLE/RCSP)
   é possível em tese, mas não gera o comportamento do H3S sem portar o app
   de áudio/ANC.
3. Toolchain pi32v2 + post-build Linux (já resolvido pelos scripts do badge).
4. Chipkey do H3S (lida por `READ_KEY 0xFC09` via UBOOT ou extraída do
   `isd_config.ini` de um firmware oficial; **não** escrever em OTP).
5. Pacote compatível com o **uboot OEM do H3S** (dual-bank, verificações
   `E2/E6`): no badge, o firmware custom só foi confiável porque manteve o
   uboot OEM e trocou só `app.bin` com `swap_app.py`; o mesmo princípio se
   aplicaria ao H3S, mas o flag/versão de update do H3S precisam ser
   respeitados.

### 5.4 Realista vs. especulativo

- **Realista (com o que existe hoje):** dump UBOOT USB (se o BR28 "seems to
  work" se confirmar no H3S); abrir/reescrever recursos/logos/tons do dump;
  editar `app.bin` compilado do SDK AC701N para BLE/RCSP experimental em
  hardware próprio; usar Ghidra pi32v2 para análise.
- **Especulativo:** rodar o firmware do H3S com SDK soundbox sem perder ANC/
  codecs; achar SDK headphone AC701N público; usar BLE OTA oficial para
  cross-flash sem o payload OEM correto; FD00 no H3S; OTA sem auth no H3S.

---

## 6. Funções extras potenciais

### 6.1 Pelo RCSP atual (sem trocar firmware) — já mapeado no repo

Validado no H3S (`AGENTS.md` §2, `docs/PROTOCOLO-LEITURAS.md`): bateria,
ANC (8 modos via `CUSTOM 0x17`, leitura ecoa o último SET — **falta prova
auditiva**), game mode (`SET_ADV_INFO` tipo 5), EQ 10 bandas (GET/SET,
fragmentado por MTU), mapa de botões (GET/SET_ADV_INFO tipo 2), versão
(`0x30`), LDAC (`0x23`), multipoint (`0x24`), spatial sound (`0x2D`),
volume, música, play/pause/next/prev, tone volume (0–8). Também o canal
`.ota` de tons/temas do app QCY (formato do app, §2.3 de
`docs/FIRMWARE-FORMATOS.md`) — troca de prompts/tema **sem** firmware custom,
risco baixo (não testado no H3S).
Limitações medidas: só 13 de 99 cmd IDs respondem `FE 01 <id>`; `GET 0x17` é
eco; firmware responde `status=0` para comandos ignorados.

### 6.2 O que só firmware custom/mais engenharia destravaria (hipóteses)

- **EQ paramétrico / mais bandas / presets custom** além das 10 bandas fixas
  expostas pelo firmware OEM (setar ganhos além do mapa conhecido é chute;
  requer mapa de coeficientes no firmware).
- **ANC com controles finos** (sensibilidade, wind noise, custom ANC) que o
  firmware OEM não expõe via ADV/CUSTOM.
- **LE Audio (BIS/CIS/Auracast)** — o chip suporta (datasheet), mas o firmware
  OEM do H3S precisa ter o stack e os comandos; via RCSP atual não há
  evidência (hipótese).
- **Prompts de voz/tons** já possível via `.ota`/tone sem firmware; **novos
  idiomas ou prompts no code-image** exigiriam resources JLFS editados.
- **Volume step / curvas / ganho por modo** — provavelmente tabela no
  firmware; via RCSP só o valor 0..N atual.
- **Botões**: remapear só dentro do que `SET_ADV_INFO` tipo 2 aceita;
  combos novas/macro/gestos exigem firmware.
- **Funções novas** (gravador, EQ dinâmico por música, display, sensores) só
  com SDK/board headphone + compilação; no BR28 soundbox há stack BT/audio
  básico, não o app do H3S.

Tudo em 6.2 é **hipótese**, não verificado.

---

## 7. Próximos passos concretos para o H3S (todos NÃO TESTADOS)

1. **Inspecionar todos os services GATT do H3S** (leitura passiva, sem connect
   de escrita; primeiro com o fone em uso normal e depois em modo pareamento)
   para confirmar se existe `0000AE00`/`AE01`/`AE02`, `FD00` ou só
   `0000A002` + `00000001/00000002`; registrar também standard services e
   Manufacturer Data. (Ver `docs/PESQUISA_QCY_AUDIO_APK.md` §GATT.)
   Script pronto, **somente leitura** (sem writes/handshake):
   `python3 tools/linux/qcy-gatt-enum.py [--address ...]`. Em 24/12/2026,
   durante chamada HFP ativa, o scan BLE de 8 s não anunciou o H3S (visto só
   1 outro dispositivo) — não concluir ausência; repetir fora de chamada.
2. **Ler `GET_TARGET_INFO` attr 11 (AUTH_KEY) e attr 8 (double backup)** já
   feito; anotar e **não** usar para testes destrutivos ainda. Confirmar se
   `SUPPORT_DOUBLE_BACKUP` implica UFW com `flash.bin`+`flash2.bin` quando
   houver um UFW de referência.
3. **Obter um `.ufw`/imagem de referência da família** (ex.: o watch DaFit
   JL701N/BR28 citado em `docs/FIRMWARE-JL7018.md` §7, ou um firmware
   AC701N soundbox do SDK) e validar `fwunpack_newfw.py` + `repack_ufw.py`/
   `parse_outer.py` + `recrypt.py` em cima dele, sem tocar no H3S. Comparar
   estrutura de partições com `qcy_h3s` quando houver dump.
4. **Tentar um link de firmware oficial do H3S**: com token/conta QCY (ou
   captura mitmproxy do app), chamar
   `findEarphoneoOta` com `modelId=16764` e `firmwareVersion=1.2.2`
   (formato `30 03 00 01 08`); se baixar algo, identificar header
   `.ufw`/JieLi com `xxd`/parser. **Requer ok do Deivi** (envia MAC ao
   servidor QCY).
5. **Roteiro UBOOT USB (quando houver acesso físico e autorização):**
   - localizar pads D+/D−/GND na PCB do H3S (teardown/fotos; inspiração:
     `docs/bg02-hardware.md` mostra 2 pads redondos perto do oscilador de
     24 MHz);
   - montar adaptador USB_KEY 0x16EF (Pico W ou dongle oficial; não soldar
     antes de confirmar polaridade);
   - plugar com fone desligado e alimentar/acionar o key no boot; verificar
     `lsusb` `4c4a:<pid>` (PID BR28 desconhecido; pode aparecer como
     "BR28 UBOOT1.00" no SCSI inquiry);
   - se aparecer `UBOOT1.00`: `python3 jluboottool.py --chip br28` (ou
     `--loader-arg` condizente) e, **antes de qualquer escrita**, apenas
     `dump 0x0 0x100`/`read 0x0 0x200000 dump.bin`; registrar chip key
     (`0xFC09`) e flash ID; comparar duas leituras (sha256) e só então
     considerar `write`/`erase`;
   - **nunca** `burnchipkey`/`WRITE_KEY`.
6. **Capturar a sequência RCSP de um OTA oficial H3S** (se houver firmware):
   btsnoop do app durante `E1..E8` para ver `updateFileFlagOffset/Len`,
   se há auth 6 passos antes e se o dual-bank manda `0x0B` após `E6=0x80`.
   (Só captura; não enviar `E2/E3` ao fone real sem arquivo válido.)
7. **Firmware custom mínimo (médio prazo):** provar primeiro um build
   AC701N soundbox (toolchain Linux + `isd_download`) reproduzível; depois
   investigar SDK headphone BR28/JL7018 e patch de `app.bin` sobre base OEM
   seguindo o padrão do badge (`swap_app.py`, mantendo uboot OEM).
8. **Atualizar `AGENTS.md`/docs** deste repo só depois de confirmar com
   hardware o que é BR28 real vs. inferido.

---

## 8. Fontes e mapa de arquivos relevantes nos clones

Base local: `/tmp/opencode/refs/`.

| Clone / caminho | Conteúdo útil |
|---|---|
| `jl-uboot-tool/README.md` | tabela de chips (BR28 AC701N "seems to work"), comandos do shell |
| `jl-uboot-tool/data/chips.yaml` | `br28` (linhas 390–399): AC701N, pi32v2, uboot1.00 v2, quirk mengli |
| `jl-uboot-tool/data/usb-loaders.yaml` | `br28`: `br28loader.bin`, addr `0x120000`, MengLi, block 512 |
| `jl-uboot-tool/data/loaderblobs/usb/br28loader.bin` | loader BR28 |
| `jl-uboot-tool/docs/how-to-enter-uboot.md` | USB_KEY 0x16EF, ISP_KEY, dongle, SOF |
| `jl-uboot-tool/docs/what-is-uboot.md` | UBOOT1.00 vs 2.00, BR23+ só MaskROM |
| `jl-uboot-tool/docs/usb-protocol.md`, `usb-loader-v2.md` | SCSI vendor, opcodes FB/FC/FD, argument field, MengLi |
| `jl-uboot-tool/jluboottool.py` (650–770) | fluxo upload loader, quirk menglicrypt, shell |
| `jl-uboot-tool/jltech/cipher.py`, `uboot.py` | `jl_enc_cipher`, `jl_crc_cipher` (MengLi), `JL_Uboot`/`JL_LoaderV2` |
| `jl-misctools/firmware/fwunpack_newfw.py` | parser UFW/fwsc/raw, header flash, JLFS, chipkey de isd_config |
| `jl-misctools/firmware/recrypt.py` | re-cifra faixa por chave SFC |
| `jl-misctools/firmware/jltech/{chipkeybin,chipkeyfile,cipher,crc}.py` | primitivas |
| `jl-misctools/keyfile/{keyfgen,keyfparse}.py`, `README.md` | key file 72 ASCII / AES-ECB |
| `jielie/datafmt/newfw.md`, `jlfs.md`, `bankcb.md`, `sdfile.md` | layout new-fw/JLFS/BANKCB, header flash, LZ4 |
| `jielie/cpu/pi32v2.md`, `ghidra-jieli/README.md` | ISA pi32v2 e processador Ghidra |
| `jieli-ble-badge-research/README.md` | visão do RE AC707N/BR35, E87/DG01/BG02, PID 1558, chipkey 0x9847 |
| `jieli-ble-badge-research/docs/dump-firmware.md` | dump/restore UBOOT USB, 4c4a:2942, `read 0x0 0x400000` |
| `jieli-ble-badge-research/docs/bg02-hardware.md` | 2 MiB, loader BR35 0x102600 arg 0x0081, Pico W/USB_KEY, PIDs, flash ID 0x856015, layout 0x17E000/0x33E000 |
| `jieli-ble-badge-research/docs/ota-howto.md` | Qix FD00 0xC0, RCSP AE00, dual-bank, auth, restore |
| `jieli-ble-badge-research/docs/build-badge-firmware.md` | SDK GitLab anônimo, toolchain clang 4.0.1, post-build Linux, patch |
| `jieli-ble-badge-research/docs/jieli-sdk-build.md` | pipeline wine/docker/isd_download e args |
| `jieli-ble-badge-research/scripts/setup-*.sh`, `build-badge-fw.sh` | URLs/hashes oficiais e passos de build |
| `jieli-ble-badge-research/tools/qix-ble/qix_ble/{service,auth,rcsp_frame,rcsp_ota,bootstrap}.py` | UUIDs AE00/AE01/AE02 e FD00, auth 6 passos, RCSP OTA E1–E8 |
| `jieli-ble-badge-research/tools/ufw-repack/` | parse/repack/swap_app/dump2ufw/wrap_qix; `ota.bin` type 100; flash2 |
| `web-bluetooth-e87/protocol-understanding/jl_auth_v3.py` | cipher auth original (disassembly libjl_auth.so) |
| `Android-JL_OTA/README_en.md`, `doc/` | SDK oficial Android, AC701N suportado, docs online |
| `fw-Bootloader/README.md`, `user_boot/cpu/br28/` | bootloader oficial BR28/AC701N, USB-HID/UART |
| `Quicky/docs/{service,protocol}.md`, `internal/protocol/jl/` | RCSP JL/JL-NEW service 0xA002, framing e dialeto QCY |
| `Alternative-HeyCyan-App-and-SDK` | SDK de óculos (não relacionado ao H3S) |

Links externos úteis (já citados nos clones):
- Toolchain Linux: <https://pkgman.jieliapp.com/s/linux-toolchain>
- Post-build Linux: <https://pkgman.jieliapp.com/s/linux-postbuild>
- Toolchain/post-build Windows: <https://pkgman.jieliapp.com/s/win-toolchain> / <https://pkgman.jieliapp.com/s/downtool>
- SDK badge: <https://gitlab.zh-jieli.com/e_badge/e_badge_707_sdk_200>
- SDK AC701N soundbox: <https://gitlab.zh-jieli.com/soundbox/novisualization/ac701n_soundbox_sdk>
- Doc JieLi: <https://doc.zh-jieli.com> (Tools, SDKWiki, OTA Android)
- OTA Android docs: <https://doc.zh-jieli.com/Apps/Android/ota/en-us/master/index.html>
- Org Jieli-Tech: <https://github.com/Jieli-Tech> (`fw-Bootloader`, `Android-JL_OTA`)
- qcy_h3s local: `docs/FIRMWARE-FORMATOS.md`, `docs/FIRMWARE-JL7018.md`, `docs/CHIP-JL7018F.md`, `qcy_h3s/{rcsp,device}.py`
