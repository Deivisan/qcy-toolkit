# Pesquisa: QCY Audio (Android) — APK e engenharia reversa

> Compilado em 02/11/2026. Cobre APKs disponíveis, repositórios que decompilaram/engenharia reversa, e como o app se comunica com o fone (BLE GATT / RCSP).

---

## 1. APKs disponíveis para download

### QCY Audio (novo app — recomendado para H3/H3S)
- **Package:** `com.qcy.audio.google`
- **Versão atual:** 1.2.1 (atualizado 29/07/2026)
- **Tamanho:** ~38 MB
- **Downloads:** 10K+ (Play Store)
- **Google Play:** https://play.google.com/store/apps/details?id=com.qcy.audio.google
- **APKPure (XAPK):** https://qcy-audio.en.softonic.com/android  *(arquivo `com.qcy.audio.google_1.2.1.xapk`, 38.17 MB)*
- **APKMirror:** não listado separadamente (apenas o app "QCY" antigo)
- **CNET Download:** https://download.cnet.com/qcy-audio/3000-android-qcy-audio.html  *(apenas informativo, sem link direto)*
- **Softonic:** https://qcy-audio.en.softonic.com/android  *(download com anúncio)*
- **Uptodown:** não possui versão "Audio" específica (apenas "QCY")

### QCY (app antigo — mais usado, suporta H3/H3S)
- **Package:** `com.qcymall.googleearphonesetup`
- **Versão atual:** 4.0.7
- **Tamanho:** ~71 MB
- **Downloads:** 5M+ (Play Store)
- **Google Play:** https://play.google.com/store/apps/details?id=com.qcymall.googleearphonesetup
- **APKPure:** https://apkpure.com/qcy/com.qcymall.googleearphonesetup
- **APKMirror:** https://www.apkmirror.com/apk/dongguan-hele-electronics-co-ltd/qcy
- **Uptodown:** https://qcy.en.uptodown.com/android
- **Aptoide:** https://qcy.en.aptoide.com/app

### App Store (iOS)
- **QCY:** https://apps.apple.com/us/app/qcy/id1506118956
- **QCY Audio:** https://apps.apple.com/us/app/qcy-audio/id6756511140

### Observação sobre descompilação
O app QCY Audio (novo) é menor (~38 MB vs 71 MB) e provavelmente mais moderno (Kotlin/Flutter?). Para engenharia reversa do protocolo BLE, o app antigo "QCY" (`com.qcymall.googleearphonesetup`) tem mais histórico de decompilação e é o que a maioria dos projetos open-source usa como referência.

---

## 2. Repositórios que decompilaram / engenharia reversa

### ⭐ hui1601/Quicky — A principal referência (Go, Linux)
- **URL:** https://github.com/hui1601/Quicky
- **Stars:** 28 | **Forks:** 2 | **Commits:** 49
- **Linguagem:** Go
- **Descrição:** Biblioteca Go para controlar fones QCY no Linux via BLE GATT. Proof of concept.
- **O que fez:** Engenharia reversa do tráfego BLE do app QCY. Documenta **40+ comandos** (ANC, EQ v1/v2/per-canal, mapeamento de teclas, LED, áudio espacial, detecção de uso, alarmes, controle de música).
- **Discovery:** Escaneia por manufacturer data CompanyID `0x521c` (QCY). Parseia bateria, estado de carga e MACs dos anúncios.
- **Model identification:** Banco embutido de **199 modelos** mapeia `vendorId` → nome do modelo + features suportadas.
- **Protocolo:** https://github.com/hui1601/Quicky/blob/main/docs/protocol.md
- **GATT services:** https://github.com/hui1601/Quicky/blob/main/docs/service.md
- **Licença:** Sem LICENSE file (copyright padrão).

### HttpKiwi/OpenQCY — Cliente Flutter (Android)
- **URL:** https://github.com/HttpKiwi/OpenQCY
- **Stars:** 0 | **Forks:** 2 | **Commits:** 3
- **Linguagem:** Dart/Flutter
- **Descrição:** App Flutter não-oficial para controlar QCY MeloBuds Pro (e outros com vendor IDs compatíveis) via BLE GATT no Android.
- **Features:** Scan/conexão (manufacturer ID `0x521c`), modos ANC, presets EQ e paramétrico por banda, gaming mode, LDAC, dual-device, sleep mode, detecção in-ear, mapeamento de toque, timer auto-power-off, volume, balance, find earbuds, rename, reset, auto-reconnect.
- **Crédito:** Protocolo baseado no Quicky de hui1601. Reimplementa em Dart — não é fork.
- **Licença:** MIT (Copyright 2026 httpkiwi).
- **Nota de licenciamento:** Quicky não tem LICENSE; OpenQCY documenta a dependência para interoperabilidade.

### Deivisan/qcy-ble-linux — Seu projeto (Linux, TypeScript/Bun)
- **URL:** https://github.com/Deivisan/qcy-ble-linux
- **Descrição:** Controle total dos fones QCY (H3S e compatíveis) via BLE no Linux, sem depender do app Android.
- **Status:** 🧪 Em desenvolvimento — funcionalidade básica implementada, aguardando validação de UUIDs GATT.
- **Stack:** Bun + TypeScript. Guia de instalação: https://github.com/Deivisan/qcy-ble-linux/blob/main/INSTALL.md

### Deivisan/qcy-h3s-windows — Seu projeto (Windows, Python)
- **URL:** https://github.com/Deivisan/qcy-h3s-windows
- **Descrição:** App desktop Windows para controlar QCY H3/H3S via BLE (RCSP/JieLi).
- **Stack:** Python (PySide6) + bleak. Protocolo RCSP (JieLi).
- **Status:** v0.1.1-beta.

### GMarzochi/QCY_H3_WIndowsEdition — Controle QCY H3 no Windows
- **URL:** https://github.com/GMarzochi/QCY_H3_WIndowsEdition
- **Stars:** (não informado) | **Commits:** 5
- **Linguagem:** Python (PySide6)
- **Descrição:** App desktop para Windows controlar QCY H3 via BLE.
- **Protocolo:** RCSP/JieLi (Remote Control Service Protocol da JieLi Technology). Serviço GATT customizado:
  - Serviço: `0000a002-0000-1000-8000-00805f9b34fb`
  - Write (host → fone): `0000ae01-...`
  - Notify (fone → host): `0000ae02-...`
- **Comandos RCSP:** GET_TARGET_INFO (3), NOTIFY_COMMUNICATION_WAY (11), GET_SYS_INFO (7), SET_ADV_INFO (192/0xC0), GET_ADV_INFO (193/0xC1), CUSTOM (255/0xFF) para sub-protocolo QCY (ANC, EQ).
- **Handshake obrigatório:** `Packet(op_code=NOTIFY_COMMUNICATION_WAY, params=bytes([0x00, 0x00]))` (way=0 BLE, reconnect=0).
- **Licença:** MIT.

### alexandrefelipea/BlueQ — QCY utility para Linux
- **URL:** https://github.com/alexandrefelipea/BlueQ
- **Linguagem:** Go (Wails: Go + React)
- **Descrição:** Interface gráfica independente para gerenciar fones QCY no Linux. Baseado no protocolo QCY.

### realazizk/soundpeats-linux — Soundpeats (compatível com QCY)
- **URL:** https://github.com/realazizk/soundpeats-linux
- **Linguagem:** Python
- **Descrição:** Controle BLE de Soundpeats Capsule3 Pro. Suporta alguns modelos QCY (firmware similar).

---

## 3. Protocolo BLE — Como o app se comunica com o fone

### 3.1 Descoberta (Discovery)
- **Filtro:** Manufacturer data CompanyID `0x521c` (QCY). Secundário `0x05D6` para watches (ignorar para fones).
- **MAC addresses:** 3 endereços Bluetooth: Control, Left, Right. O MAC de controle é broadcast após conectar a um lado e receber L2CAP Disconnect. Alternativa: conectar e desconectar (workaround).

### 3.2 GATT Services / Characteristics

**Serviço principal QCY (padrão — Quicky):**
| UUID | Descrição | Modo |
|------|-----------|------|
| `0000a001-0000-1000-8000-00805f9b34fb` | Main BLE Service | service |
| `00001001-0000-1000-8000-00805f9b34fb` | Command Write (canal principal) | write |
| `00001002-0000-1000-8000-00805f9b34fb` | Settings Read / Notify | read/notify |
| `0000000b-0000-1000-8000-00805f9b34fb` | EQ (write direto, sem frame 0xFF) | read/write |
| `0000000d-0000-1000-8000-00805f9b34fb` | Key Function V2 (write direto) | read/write |
| `00000007` / `00000008` | Version / Battery (read direto ou via cmd 0x30/0x2F) | read |
| `0000000e-0000-1000-8000-00805f9b34fb` | ZR Device Settings (chipset ZR) | read/write |
| `0000000f-0000-1000-8000-00805f9b34fb` | In-Ear Check (dispositivos JL) | read |

**V1 (legacy — characteristics individuais):**
- `00000001`–`00000006`: Left/Right Single/Double/Triple Tap Key (V1)

**Padrão Bluetooth:**
- `00002a19`: Battery Level
- `00002a24`–`00002a29`: Model Number, Serial, Firmware, Hardware, Software, Manufacturer
- `00002a50`: PnP ID
- `00002902`: CCCD

**Serviço RCSP (JieLi — usado pelo H3/H3S):**
| UUID | Descrição |
|------|-----------|
| `0000a002-0000-1000-8000-00805f9b34fb` | Serviço RCSP (JieLi) |
| `0000ae01-0000-1000-8000-00805f9b34fb` | Write (host → fone) |
| `0000ae02-0000-1000-8000-00805f9b34fb` | Notify (fone → host) |

### 3.3 Framing (protocolo QCY padrão)
- Comandos enviados em `00001001` são encapsulados em frame `[0xFF, bodyLen, ...]`.
- Notificações em `00001002` usam o mesmo framing.
- EQ (`0000000B`) e Key Function (`0000000D`) usam writes diretos sem framing 0xFF.

### 3.4 Variantes de protocolo (chipsets)
| Vendor | Caminho de protocolo | Notas |
|--------|---------------------|-------|
| QCY | QCYHeadsetClient via `00001001`/`00001002` | Protocolo principal documentado |
| JL (JieLi) | RCSP via `0000a002`/`0000ae01`/`0000ae02` | H3/H3S usa este |
| ZR | Via UUID `0000000E` | Settings específicos do dispositivo |

### 3.5 Identificação de modelo
- O app/fone **não reporta** nome do modelo nem features via BLE characteristics.
- A identificação é feita pelo `vendorId` de 16 bits broadcast no manufacturer data.
- O app QCY baixa um banco de produtos (199 produtos) da API oficial do servidor QCY (`vendorId`, `title`, `subTitle`, `features`: ANC, EQ, etc.).
- H3S usa o protocolo RCSP/JieLi (não o protocolo QCY padrão via `00001001`).

### 3.6 Comunicação com servidor (cloud)
- O app QCY se conecta ao servidor oficial (content.qcy.com, qcy.com) para:
  - Banco de produtos (199 modelos)
  - OTA firmware updates
  - Login/conta (opcional, por telefone/email)
- Dados coletados (declarado): localização, info pessoal, atividade do app, info/performance do app. Criptografado em trânsito.
- O app QCY Audio (novo) declara "No data shared with third parties" e "No data collected".

---

## 4. Ferramentas de engenharia reversa relevantes

### Decompilação de APK
- **jadx** (https://github.com/skylot/jadx) — Dex to Java decompiler. Suporta APK, dex, aab, xapk, apkm. GUI disponível.
- **apktool** (https://github.com/vladik9/apktool ou https://github.com/iBotPeaches/Apktool) — decodifica recursos e smali.
- **dex2jar** + **JD-GUI** — converte DEX para JAR e decompila.
- **Vineflower/Fernflower** — decompilação de maior qualidade.
- **APKEditor** (https://github.com/REAndroid/APKEditor) — merge de APKM/XAPK, refatoração de recursos.

### Análise de tráfego BLE
- **nRF Connect** (Android/iOS) — scanner BLE, leitura de GATT services/characteristics.
- **Bluetooth Smart Scanner** — usado para capturar tokens BLE (ex: Xgimi H3S).
- **Wireshark** + **btsnoop** (Android HCI snoop log) — captura de pacotes BLE/Classic.
- **BLE:Bit** — ferramenta para criar dispositivos BLE falsos (rogue) para testar apps.
- **Frida** — instrumentação dinâmica para bypass de anti-debug/root detection.
- **Burp Suite / mitmproxy** — interceptação de tráfego HTTP/HTTPS do app (APIs de produto, OTA).

### Skills/agentes de reverse engineering
- **SimoneAvogadro/android-reverse-engineering-skill** — skill Claude Code para decompilar APK e extrair APIs HTTP.
- **ShaoLongFei/android-reverse-skill** — skill Codex similar.
- **incogbyte/android-reverse-engineering-claude-skill** — skill Claude para decompilação + análise de segurança.
- **nightlye/reverse-skill** — skill para protocol reverse engineering (PCAP, Protobuf, etc.).

---

## 5. Dicas para decompilar o app QCY Audio

1. **Baixe o XAPK** do Softonic (38.17 MB) — contém o APK base + splits de ABI/densidade.
2. **Merge com APKEditor** para obter um APK único instalável/decompilável:
   ```
   java -jar APKEditor.jar m -i com.qcy.audio.google_1.2.1.xapk -o merged.apk
   ```
3. **Decompile com jadx:**
   ```
   jadx -d out merged.apk
   ```
   ou com deobfuscação:
   ```
   jadx --deobf -d out merged.apk
   ```
4. **Procure por:**
   - `0x521c` / manufacturer data handling
   - `00001001`, `00001002`, `0000a002`, `0000ae01`, `0000ae02` (UUIDs GATT)
   - Classes relacionadas a `QCYHeadsetClient`, `RCSP`, `JieLi`
   - Endpoints HTTP: `content.qcy.com`, `qcy.com`, APIs de produto/OTA
   - Strings de comandos: `NOTIFY_COMMUNICATION_WAY`, `GET_ADV_INFO`, `CUSTOM`
5. **Para tráfego BLE ao vivo:**
   - Ative HCI snoop log no Android (Opções do desenvolvedor → Enable Bluetooth HCI snoop log)
   - Capture com `adb bugreport` ou leia `/data/misc/bluetooth/logs/`
   - Analise no Wireshark com filtro `bthci_acl` ou `att`.
6. **Para H3/H3S especificamente:** o fone usa protocolo RCSP (JieLi), não o protocolo QCY padrão. Os comandos de ANC/EQ são encapsulados em `CUSTOM (0xFF)` dentro do RCSP.

---

## 6. Links rápidos

| Recurso | URL |
|---------|-----|
| QCY Audio (Play Store) | https://play.google.com/store/apps/details?id=com.qcy.audio.google |
| QCY (Play Store, antigo) | https://play.google.com/store/apps/details?id=com.qcymall.googleearphonesetup |
| APKPure QCY | https://apkpure.com/qcy/com.qcymall.googleearphonesetup |
| APKMirror QCY | https://www.apkmirror.com/apk/dongguan-hele-electronics-co-ltd/qcy |
| Uptodown QCY | https://qcy.en.uptodown.com/android |
| Softonic QCY Audio | https://qcy-audio.en.softonic.com/android |
| Quicky (repo) | https://github.com/hui1601/Quicky |
| Quicky protocol.md | https://github.com/hui1601/Quicky/blob/main/docs/protocol.md |
| Quicky service.md | https://github.com/hui1601/Quicky/blob/main/docs/service.md |
| OpenQCY (Flutter) | https://github.com/HttpKiwi/OpenQCY |
| qcy-ble-linux (seu) | https://github.com/Deivisan/qcy-ble-linux |
| qcy-h3s-windows (seu) | https://github.com/Deivisan/qcy-h3s-windows |
| QCY_H3_WIndowsEdition | https://github.com/GMarzochi/QCY_H3_WIndowsEdition |
| BlueQ (Linux) | https://github.com/alexandrefelipea/BlueQ |
| soundpeats-linux | https://github.com/realazizk/soundpeats-linux |
| QCY Official | https://www.qcy.com |
| QCY Support H3S | https://www.qcy.com/pages/support-center-h3s |
| QCY H3S Manual | https://www.qcy.com (link "Manual" na página de suporte) |
| jadx | https://github.com/skylot/jadx |
| APKEditor | https://github.com/REAndroid/APKEditor |

---

## 7. Resumo

- **Onde baixar o APK:** Softonic (XAPK 38.17 MB, v1.2.1) ou APKPure/Uptodown (app "QCY" antigo, v4.0.7, 71 MB). Play Store é a fonte oficial.
- **Decompilação existente:** Nenhum repo público decompilou especificamente o app "QCY Audio" (novo). Os projetos existentes (Quicky, OpenQCY, BlueQ, qcy-h3s-windows) engenharia-reversaram o **protocolo BLE** via captura de tráfego, não decompilando o APK. O app antigo "QCY" é o mais usado como referência.
- **Comunicação com o fone:** BLE GATT. Dois protocolos: (1) protocolo QCY padrão via `00001001`/`00001002` com framing `[0xFF, len, ...]`; (2) protocolo RCSP/JieLi via `0000a002`/`0000ae01`/`0000ae02` (usado pelo H3/H3S). Descoberta por manufacturer data `0x521c`. Identificação de modelo via `vendorId` de 16 bits + banco de produtos do servidor QCY.
- **Para o H3S:** usar protocolo RCSP/JieLi. Handshake obrigatório: `NOTIFY_COMMUNICATION_WAY` com `way=0` (BLE). Comandos ANC/EQ encapsulados em `CUSTOM (0xFF)`.
- **Próximo passo sugerido:** decompilar o APK do app "QCY" (antigo) com jadx para extrair a lista de comandos RCSP e o mapeamento de features por modelo, especialmente para validar comandos do H3S que ainda não estão confirmados (áudio espacial, redução de vento, detecção de uso, etc.).