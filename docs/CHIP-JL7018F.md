# Chip do QCY H3S — JieLi JL7018F6 (família JL701N / AC701N)

> Pesquisa de 24/12/2026. Fontes na seção 7. Este documento responde: **o chip é
> genérico ou igual a outros?** — é genérico de plataforma, com firmware
> específico de produto por cima.

## 1. Identificação

| Item | Valor | Fonte |
|---|---|---|
| SoC | Zhuhai JieLi **JL7018F6** | teardown goughlui (H3S), datasheet |
| Família | **JL701N / AC701N** (marcação do chip: `JL701Nx`) | datasheet V1.6, seção IC Marking |
| Sufixo **6** | flash embutida de **16 Mbit = 2 MB** | datasheet: 0=0, 2=2, 4=4, 8=8, **6=16**, 3=32 Mbit |
| Pacote | QFN-40 **5×5 mm** | datasheet, JLCPCB (C9900156089) |
| CPU | 32-bit **dual-core DSP** até **160 MHz**, FPU IEEE754, 32 KB ICache + 16 KB DCache | datasheet V1.1/V1.6 |
| RAM | **640 KB SRAM** on-chip + MMU | datasheet V1.1 |
| Rádio | **Bluetooth 5.4** + BR/EDR + BLE no datasheet V1.6 (ago/2024, QDID 222830); docs de 2025 da família JL701x dizem **6.0** (DN Q332415) — ver §1.1 | datasheet V1.6, datasheets JL7012F/JL7014F |
| Áudio | DAC 24-bit 2ch, ADC 24-bit 4ch; SBC, AAC, **LDAC, LHDC**, mSBC, L2HC? (V1.6 lista LDAC/LHDC/SBC/AAC + mSBC) | datasheet |
| ANC | engine até **750 kHz**, 7,5 µs analógico→analógico, 2ch FF/FB/híbrido, 20 biquads | datasheet |
| USB | 1 controlador **USB OTG full-speed** (pinos 29/30 USBDM/USBDP) | datasheet |
| PMU | gerenciador de carga Li-ion embutido até **200 mA**; VPWR 4.5–5.5 V; VBAT 2.2–4.5 V | datasheet |
| Consumo | < 2 µA em sleep | datasheet |
| GPIO | 24 GPIOs programáveis / multiplexados | datasheet |
| Marca "BT 6.0" | QCY anuncia 6.0; o único datasheet do JL7018F achado (V1.6, 2024) diz 5.4; datasheets irmãos de 2025 dizem 6.0. Ver §1.1 — não tratar como fato fechado. | §1.1 |

O H3S foi confirmado no teardown do goughlui como baseado no **JieLi JL7018F**;
o part number completo `JL7018F6` (sufixo 6 = 16 Mbit) aparece em listagens de
distribuidor (JLCPCB/LCSC). As docs antigas diziam "JL7018F6 — família
AC70/JL70" e "flash 8/16 Mbit": precisa corrigir — a família é **JL701N /
AC701N**, e a unidade F6 tem **16 Mbit (2 MB)**.

### 1.1 Afinal é Bluetooth 6.0? (verificação 24/12/2026)

O que foi lido de fonte primária/paralela:

| Fonte | Diz | Data |
|---|---|---|
| Datasheet **JL7018F V1.6** (JieLi via yunthinker) | **V5.4 + BR + EDR + BLE**, `QDID 222830` | 09/08/2024 |
| Datasheet **JL7012F V2.2** (irmão JL701x) | **V6.0 + BR + EDR + BLE**, `DN Q332415` | 04/03/2025 |
| Datasheet **JL7014F V1.3** (Scribd) | V6.0 + BR + EDR + BLE, `DN Q332415` | 2025 |
| Distribuidor `siwilink.com` (JL7018F6) | "双模蓝牙 V6.0" | 2025/2026 |
| Soundpeats Cove Pro (mesmo JL7018F6) | anuncia Bluetooth V6.0 | 2025/2026 |
| QCY H3S (marketing/reviews) | Bluetooth 6.0 | 2025/2026 |
| SDK oficial `jl701n_le_audio_2.0.0` (fev/2025) | cabeçalhos `ll_config.h` listam features de Core Spec 4.0 a **5.2**; controller/stack são libs fechadas | 21/02/2025 |

Leitura honesta:

- O selo **QDID 222830** é a qualificação Bluetooth SIG do design silicon
  JL7018F **até 5.4** (2024). Os documentos mais novos da mesma base **BR28 /
  AC701N** (JL7012F/JL7014F, 2025) já usam **DN Q332415** com **6.0** — ou
  seja, a JieLi re-qualificou a plataforma sob o Core 6.0 com stack/SDK novo.
- **Não achamos** um datasheet do JL7018F que diga 6.0; então "o H3S é
  Bluetooth 6.0?" só se confirma pela homologação/firmware que a QCY usou, e
  isso não é público. Não é obrigatório o silício ser "outro": a família
  BR28 é a mesma, o que muda é revisão de SDK/stack homologada.
- Nenhum recurso exclusivo do Core 6.0 (Channel Sounding, Decision-Based
  Advertising Filtering, etc.) foi visto no H3S nem nos headers do SDK
  público de 2025. O que o H3S usa (BR/EDR clássico, A2DP/AAC/LDAC, HFP,
  LE GATT RCSP, LE Audio BIS/CIS/AoA-AoD por datasheet) é todo >= 5.2.
- Prático: para o fone e para o nosso controle, tanto faz 5.4 ou 6.0 — o
  que vale é o que o firmware expõe (comandos RCSP, codecs, perfis). O
  "BT 6.0" do anúncio deve ser tratado como qualificação de stack,
  **não** como garantia de recursos 6.0.


## 2. É genérico ou igual a outros?

**Genérico.** O JL7018F6 é um SoC da linha JL701N/AC701N que a JieLi vende para
qualquer fabricante de fone/TWS/caixa. A JieLi divulgou o JL7018F entre os SoCs
adotados por 32 marcas em 46 produtos só em 2024 (52audio). O que é da QCY:

- o **firmware** aplicacional (subcomandos CUSTOM 0xFF, mapa de botões, layout
  do EQ, tabela ANC, texto de voz, versionamento);
- as escolhas de NVRAM e o comportamento de energia do modelo;
- o **nome** e a casca do protocolo na camada de transporte.

O que é **da JieLi e vale para outros aparelhos** (mesma família):

- o protocolo **RCSP** (framing `FE DC BA ... EF`, opcodes 0x01/0x03/0x07/0x0B/
  0xC0/0xC1/0xFF, handshake `NOTIFY_COMMUNICATION_WAY` 0x0B);
- o serviço/char genéricos `0000a002 / 00000001 / 00000002` (ou `0000AE00` em
  badges AC707N; o SDK JieLi aceita mapeamento variável);
- a autenticação **RcspAuth** com função E1 e chaves hardcoded (ver §4);
- o formato de firmware **UFW** e o boot **UBOOT/USB download**;
- o próprio SoC (DSP Pi32, periféricos, USB OTG, PMU).

**Implicação prática:** o RCSP que já funciona no H3S é a porta de entrada para
outros fones JieLi; mas os subcomandos `0x17` (ANC), `0x22` (EQ), `0x1D` (tom)
etc. são **específicos do firmware**. Exemplo medido: o doc genérico do Quicky
diz `0x1D` = `[0x1D,0x01,vol]`, mas o H3S só aceita
`[0x1D,0x02,vol,0x00]`; o `0x17` do H3S usa um layout de 5 bytes diferente do
"ANC scene" genérico do Quicky. Sempre validar no hardware (e por áudio real,
não por eco de leitura — o H3S ecoa `GET 0x17`).

## 3. Por que isso importa para o nosso debug do "LED vermelho / travamento"

- O PMU de carga é **interno ao SoC** (até 200 mA). O LED vermelho fixo sem
  cabo = o firmware ficou preso no estado de carga (manual QCY: vermelho fixo
  = carregando; vermelho piscando a cada 10 s = bateria baixa). Um ciclo de
  USB-C (ou reset de hardware VOL+ + VOL- 10 s) força o PMU/controlador a
  sair do estado travado. Isso é **compatível com o relato de usuários do QCY
  H3** (mesma linha): "desliga sozinho, luz vermelha constante; não reseta
  pelos botões; colocar no carregador e tirar desbloqueia; a atualização de
  firmware resolveu" (Reddit r/audiofiliabrasil, jan/2025).
- A JieLi tem histórico documentado de **trava de firmware/RTOS** em
  AC701N/JL701N (watchdog, condição de corrida em desconexão) — ver docs
  chinesas da JieLi (KDocs JL701N, artigos de watchdog AC701N). Não existe
  errata pública dizendo "LED vermelho ao receber escritas BLE rápidas"; o que
  temos é: (a) sintoma conhecido da linha H3/H3S; (b) evidência de que nosso
  app antigo mandava rajadas de escritas persistentes sem cooldown e sem
  leitura; (c) nenhuma prova de corrupção de NVRAM (mapa de botões, EQ, LDAC
  etc. voltaram ao padrão; firmware intocado).
- Conclusão honesta: o **firmware pode travar em estado de energia/controle**
  (transitório, recupera com alimentação/reset); a causa exata não é provada,
  mas a contenção necessária é óbvia: um cliente BLE por vez, intervalo entre
  escritas, quarentena depois de comando que reinicia (`0x23`, `0x24`),
  read-back, e nunca mandar comando durante reinício. O `WriteGuard` novo
  aplica isso.

## 4. Autenticação RCSP e OTA (o que é genérico e o que exige cuidado)

- O SDK JieLi exige um **handshake de autenticação mútua** antes do caminho de
  OTA/firmware: 6 mensagens **sem framing FE** na característica de
  notificação/escrita (`AE01`/`AE02` no badge E87), usando a função **E1** do
  Bluetooth legacy com chave e BD_ADDR hardcoded. Quarkslab (dez/2025)
  demonstrou que isso é fraco e quebrou a "criptografia" do firmware.
- No H3S, os comandos de controle **funcionam sem autenticação** (o app
  Windows nunca implementou auth). Portanto: auth é provavelmente só para
  OTA/alguns recursos de fábrica. **Não implementada** aqui; é o bloqueio
  principal para um dump/OTA próprio.
- Formato de firmware: container **UFW** (`@JMUA`/`JLUFW`), SDKs oficiais
  `Jieli-Tech/Android-JL_OTA` etc. Ver `docs/FIRMWARE-JL7018.md` e
  `docs/FIRMWARE-FORMATOS.md`.

## 5. Dump de firmware — caminho real pelo USB

O JL7018F tem USB OTG full-speed e os pinos USBDM/USBDP (29/30) — no H3S eles
estão no USB-C (o mesmo que serve de áudio UAC1 e carga). A família JL701N
usa **UBOOT1.00 na ROM** (a partir da BR23 o uboot.boot de flash foi
enxugado). O modo download USB (`UBOOT`) é entry:
- por dongle "USB Updater" (sinal `USB_KEY` 0x16EF nos fios D+/D-), ou
- automático se o boot da flash falhar (chip em branco/flash inválida).

Ferramenta aberta: `kagaimiq/jl-uboot-tool` (dump/flash). Para o H3S seria um
dump de ~2 MB (flash F6 = 16 Mbit), suficiente para analisar firmware/NVRAM e
entender o lockup de energia — mas exige abrir o fone ou um dongle/ISP e é
arriscado. **Não tentado**. Prioridade de pesquisa, não de uso diário.

## 5.1 Plataforma/SDK público da família (confirmado 24/12/2026)

O que os clones e a API pública do GitLab da JieLi confirmaram (sem tocar no
fone):

- **SDKs oficiais do AC701N/JL701N (BR28) são públicos no GitLab da JieLi**
  (clone anônimo funciona; `git ls-remote` e API `/api/v4/projects` respondem):
  - `gitlab.zh-jieli.com/soundbox/novisualization/ac701n_soundbox_sdk`
  - `gitlab.zh-jieli.com/JL-Studio/SoundBox/701N/JL701N_SoundBox_1.0.0`
    (`jl701n_V100-@20241120`)
  - `gitlab.zh-jieli.com/JL-Studio/Leaudio/701N/jl701n_le_audio_2.0.0`
    (`jl701n_V200-@20250221`) — traz `cpu/br28/`, `JL701N.cbp`, Makefile
    Linux (toolchain `pi32v2` em `/opt/jieli`), `apps/common/third_party_profile/
    jieli/rcsp/` (fonte RCSP server/update), `apps/soundbox/board/br28/`,
    `cpu/br28/tools/download/{earphone,soundbox}/download.bat`, `anc_coeff.bin`,
    `anc_gains.bin`, `br28loader.bin`, `ota.bin`, `isd_download.exe`,
    `ufw_maker.exe`, `lz4_packet`, tons e `ton*.cfg`.
  - Ainda não há repositório público de *headphone SDK* específico; o que é
    público é soundbox/LeAudio SDK da mesma plataforma BR28, com artefatos de
    earphone/ANC. (O `ai_test/701n` também é público, não examinado ainda.)
- **`jl-uboot-tool` suporta a família**: upstream `data/chips.yaml` lista
  **BR28 / AC701N como "seems to work"** (não é o literal "JL7018", mas é
  a família do chip do H3S). `jl-misctools/fwunpack_newfw.py` declara cobrir
  AC7xxx/new-fw.
- **Blueprint de firmware custom completo**: o
  `ElectronicCats/jieli-ble-badge-research` (AC707N/BR35) tem fluxo validado
  em hardware: dump USB cru → repack `.ufw` (`dump2ufw.py`/`swap_app.py`) →
  OTA BLE (`qix flash --oem` / `qix rcsp-flash`, serviços FD00/AE00) → build
  do SDK com toolchain JieLi + wine/docker + `lz4_packet`. É outro chip
  (BR35), mas a arquitetura JieLi/UFW/UBOOT/RCSP é a mesma — blueprint, não
  receita pronta para BR28.
- Consolidação completa, com caminhos e limitações:
  [`FIRMWARE-JIELI-PLATAFORMA.md`](./FIRMWARE-JIELI-PLATAFORMA.md).

## 6. Ambiguidades ainda abertas (não tratar como fato)

1. **Semântica do 0x17 no H3S.** O HC H3S foi validado com a tabela de 8
   índices do app QCY (off/transp/ANC Low..Ultra/adaptativo) usando os bytes
   de `ANCMode.ALL`; o Quicky genérico descreve outro layout (mode/subScene/
   noiseValue com mode 0x02=ANC etc.). O GET 0x17 **ecoa** o último SET, então
   leitura não resolve. Falta teste **auditivo** com ruído real para fechar.
2. **Causa do lockup de energia.** Hipótese forte (rajadas BLE + reinícios),
   mas sem prova de nexo; existe relato de H3 com o mesmo sintoma resolvido
   por firmware update. A atualização oficial do H3S pelo app QCY é a ação
   mais segura a considerar quando a unidade estiver estável.
3. **firmware 30 03 00 01 08** = "v1.2.2" segundo o review goughlui (nov/2025);
   não há changelog público da QCY.

## 7. Fontes

- Datasheet JL7018F V1.6 (JieLi, 09/08/2024): <https://www.yunthinker.net/wp-content/uploads/2024/08/JL7018F-Datasheet-V1.6.pdf>
- Datasheet JL7018F V1.1 (2022, com SRAM 640 KB): <http://ru.yufanchip.com/web/uploads/file/20230315/jxp46oYb07jek083g3e82e97KB3LG81Y.pdf>
- Teardown/review QCY H3S (goughlui, 17/11/2025): <https://goughlui.com/2025/11/17/review-qcy-h3s-ldac-dual-driver-bluetooth-v6-0-anc-headphones/>
- JL7018F entre 46 produtos de 32 marcas (52audio): <https://www.52audio.com/archives/224824.html>
- Manual QCY H3S (LEDs, reset): <https://manuals.plus/qcy/h3s-bluetooth-noise-cancelling-headphones-manual>
- Suporte QCY H3S: <https://support.qcy.com/support-center-h3s>
- Relato QCY H3 (luz vermelha constante, carga desbloqueia, firmware update): <https://www.reddit.com/r/audiofiliabrasil/comments/1ijv0jj/>
- Quarkslab, "A modern tale of blinkenlights" (auth JieLi/E1): <https://blog.quarkslab.com/modern-tale-blinkenlights.html>
- `kagaimiq/jl-uboot-tool` (UBOOT/USB download, USB_KEY 0x16EF): <https://github.com/kagaimiq/jl-uboot-tool>
- `ElectronicCats/jieli-ble-badge-research` (RCSP/UFW/OTA em AC707N): <https://github.com/ElectronicCats/jieli-ble-badge-research>
- `hybridherbst/web-bluetooth-e87` (framing RCSP e handshake auth em AE00): <https://github.com/hybridherbst/web-bluetooth-e87>
- `hui1601/Quicky` (stacks QCY legacy A001/0xFF vs JieLi RCSP A002): <https://github.com/hui1601/Quicky>
- KDocs JieLi JL701N (problemas de plataforma): <https://doc.zh-jieli.com/KDocs/>
- Datasheet JL7012F V2.2 (2025-03-04, BT 6.0 / DN Q332415): <https://www.yunthinker.com/static/upload/file/20260604/1780537749148132.pdf>
- SDK público JL701N LeAudio 2.0.0 (BR28): <https://gitlab.zh-jieli.com/JL-Studio/Leaudio/701N/jl701n_le_audio_2.0.0>
- SDK público JL701N SoundBox 1.0.0 (BR28): <https://gitlab.zh-jieli.com/JL-Studio/SoundBox/701N/JL701N_SoundBox_1.0.0>
- SDK público ac701n_soundbox_sdk: <https://gitlab.zh-jieli.com/soundbox/novisualization/ac701n_soundbox_sdk>
- Distribuidor siwilink (JL7018F6, "双模蓝牙 V6.0"): <https://www.siwilink.com/sys-pd/118.html>
- `aroum/fm1-custom-fw` / `AL-255/FM-1-RE` (custom firmware JieLi AC791N): <https://github.com/aroum/fm1-custom-fw> · <https://github.com/AL-255/FM-1-RE>