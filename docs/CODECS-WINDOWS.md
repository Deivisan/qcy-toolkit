# Codecs no Windows: por que LDAC custa dinheiro e o que fazer sem pagar

Medido nesta máquina em **01/11/2026** (Windows 11 `10.0.26300`, dongle BARROT
CM748, QCY H3S firmware `30 03 00 01 08`). Este documento existe porque o
usuário pagou/instalou um driver e ficou sem áudio — e a pergunta honesta é
"preciso mesmo pagar por isso?".

Resposta curta: **no Windows, sim, LDAC é pago**. Mas neste hardware o LDAC não
entregaria nada, e existe caminho grátis de qualidade igual ou melhor.

---

## 1. O que o driver da Microsoft faz (e não faz)

| Codec | Windows 10 stock | Windows 11 stock | Alternative A2DP (pago) |
|---|---|---|---|
| SBC | sim | sim | sim (bitpool configurável) |
| AAC | não | **sim** | sim |
| aptX | em algumas máquinas | em algumas máquinas | sim |
| aptX HD / LL | não | não | sim |
| **LDAC** | **não** | **não** | sim |

Fonte: tabela oficial do fabricante do driver (bluetoothgoodies.com/a2dp) e
documentação da Microsoft. Não é boato: o Windows não tem encoder LDAC.

### AAC: o que o Windows 11 já entrega de graça

- Windows 10: **não** tem AAC no A2DP. Windows 11: **sim**, nativo, 128/192/256
  kbps em 44,1/48 kHz.
- Qualidade: AAC em 256 kbps é o suficiente para chegar perto de codecs "hi-res"
  em teste cego — o iPhone (AAC 256k) mediu THD+N na faixa do LDAC 909k no
  comparativo do Archimago. O encoder do Windows 11 fica **atrás do da Apple**,
  mas ainda bem acima de SBC.
- **Neste fone o teto é do fone, não do Windows**: `AacBitrate=158720`,
  `AacPeakBitrate=160500`. A negociação para em ~159 kbps. Ou seja, aqui o AAC
  já está no máximo que o H3S aceita — e é justamente por isso que LDAC (330+
  kbps) seria o único degrau acima.
- Existe um bug documentado de **negociação AAC que abre o stream e sai
  silêncio** (caso Intel + soundbar em build 26200). Se acontecer, force SBC —
  ver [seção 7](#7-comandos-de-verificação).

### Por que o AAC do Windows soa pior que no celular (medido)

Não é impressão. O Archimago mediu o AAC de cada plataforma na mesma bancada
(codec AAC → receptor → ADC):

| Transmissor | THD+N / TD+N | Observação |
|---|---|---|
| iPhone (AAC 256k) | **melhor que −70 / −65 dB** | equivalente ao LDAC 909k no teste dele |
| macOS Ventura | ~−60 dB | corta em 15,4 kHz |
| **Windows 11** | **~−55 dB** | extensão completa, mas com ruído audível na base dos tons |
| Android 10/13 (testados) | pior que Windows | encoder por software |

O iPhone usa encoder em hardware; Windows/macOS/Android usam software
(Fraunhofer). Some a isso, no Windows:

1. O endpoint mistura em **48 kHz/16 bits** (medido aqui: `48000 Hz`, 16-bit,
   estéreo), e o A2DP *inbox* tende a codificar em **44,1 kHz** → uma
   reamostragem extra antes do encoder.
2. O driver da Microsoft expõe **um** perfil AAC e não deixa escolher bitrate
   nem sample rate.

O Alternative A2DP Driver codificava **ele mesmo**, em 48 kHz, com bitrate
configurável — é exatamente isso que explica "no outro driver era melhor". Não
era o fone: era o encoder e o sample rate.

### E o EQ do fone não está plano

Leitura de hoje (`GET 0x22`), 1/100 dB por banda:

```
37Hz 220 500 1k 1.8k 2.8k 4.5k 7.5k 10k 22k
  0    0   0  0   0  +300   0    0  -600  0
```

**+3 dB em 2,8 kHz e −6 dB em 10 kHz**: isso é uma curva "quente/abafada".
Antes de culpar o codec, zere o EQ (`set_eq` com dez `0`) e compare — é o teste
mais barato que existe.

## 2. Por que não dá para "só escrever um app"

A2DP no Windows é implementado por um **driver de kernel** (`BthA2dp.sys`),
ligado ao serviço `BthA2dp` e à instância do dispositivo A2DP Sink
(`BTHENUM\{0000110B-...}`). Não existe API em user mode para entregar quadros
A2DP já codificados. Para trocar o codec é preciso:

1. um driver de áudio AVStream/portcls que substitua o `BthA2dp.sys` na pilha do
   dispositivo;
2. um encoder LDAC — o do PipeWire (`libldac`) é open source, então essa parte
   não é o problema;
3. assinatura de driver (kernel-mode, com WHQL ou teste) e manutenção a cada
   atualização do Windows.

Ou seja: é tecnicamente possível, mas é um projeto de meses e o resultado seria
exatamente o que o Alternative A2DP já faz. Não é "a Microsoft escondendo um
botão".

**Porém** existe um atalho que dispensa o driver: rodar a pilha Bluetooth
inteira em user mode **em cima de um adaptador USB que você entrega ao
programa** (WinUSB). Aí ninguém precisa assinar kernel driver nenhum — ver
[seção 5](#5-existe-ldac-open-source-no-windows-sim-a2dp-windows-bridge).

## 3. O LDAC neste hardware não pagaria a conta

Três limites medidos, todos independentes do driver:

| Limite | Valor | Onde foi medido |
|---|---|---|
| Teto de AAC do próprio fone | `AacBitrate=158720`, `AacPeakBitrate=160500` | `Capability` do driver |
| Banda que o dongle BARROT declara | **< 200 kbps** (CM748, `VID_33FA&PID_0012`) | nota do fabricante, ver [COMANDOS-DESTRUTIVOS.md](COMANDOS-DESTRUTIVOS.md) |
| LDAC precisa de | 330 / 660 / 990 kbps | especificação Sony |

Com esse dongle, LDAC cairia para 330 kbps no melhor caso — e o link não
sustenta nem isso com folga. Trocar de codec sem trocar de dongle só muda o
nome do problema.

Além disso: o `Capability` do driver **nunca ofereceu LDAC** (`Ldac*` todos `0`),
porque o Windows não tem esse codec — não porque o fone não tenha. O SDP do H3S
anuncia **LDAC em 44,1/48/88,2/96 kHz** (lido por HCI log independente, ver
[QUALIDADE-MAXIMA.md](QUALIDADE-MAXIMA.md)). O comando `0x23` (`set_ldac`) é
real: com `0x23=1` o fone anuncia LDAC e **Android/iOS usam**; com `0x23=0` o
fone não anuncia. O que não muda é o Windows stock, que ignora LDAC em qualquer
configuração.

Ou seja, desligar o LDAC no fone (feito em 01/11) não tira nada do Windows, mas
tira o LDAC do celular. Ligue de volta (`set_ldac(True)`) **antes** de qualquer
caminho que use LDAC — e lembre que LDAC desliga o multipoint.

## 4. O que realmente aconteceu em 01/11/2026 (o áudio mudo)

Sintoma: microfone funcionava, Chrome mostrava sessão ativa, e **nenhum som**
saía — nem do Windows, nem o bipe interno do firmware.

Estado no momento da falha:

```
AltA2DP Current\000084ac6005552c
  Codec=2 (AAC)  Bitrate=158625  Opened=1  Error=0  ScoActive=0
endpoint "Fones de ouvido (QCY H3S)": pico 0.32 durante o YouTube
sessão do chrome.exe: mesma rota, volume 1.0, mute 0
```

Tudo "verde" e nada audível. Isso é a assinatura do **Alternative A2DP Driver
1.8.3.1 (Luculent) com trial expirado**: ele mantém o stream aberto, informa
bitrate e zera a saída. Não há erro em lugar nenhum — nem no driver, nem no
log de eventos, nem no medidor de pico do Windows.

Depois de desinstalar o pacote, com o driver da Microsoft:

```
endpoint "Fones de ouvido (QCY H3S)" Active, tom 440 Hz -> pico 0.67, audível
```

### Fingerprint para reconhecer em 10 segundos

- `Get-Service AltA2DP` existe (mesmo `Stopped`) **ou** `pnputil /enum-drivers`
  mostra `alta2dp.inf`, **e**
- áudio mudo com `Opened=1` e `Error=0`.

Solução: remover o driver, não reinstalar. Ver seção 6.

## 5. Existe LDAC open source no Windows? Sim: A2DP Windows Bridge

[A2DP-Windows-Bridge](https://github.com/SeiyaFunaokaJP/A2DP-Windows-Bridge)
(A2DPWB) resolve exatamente a parede descrita acima **sem driver de kernel**:

- roda a pilha Bluetooth inteira em **user mode** (BTstack) sobre um adaptador
  USB dedicado, tomado do Windows via **WinUSB** — driver genérico, assinado
  pela Microsoft;
- suporta **LDAC 330/660/990 kbps**, LHDC V5, aptX/aptX HD/LL, AAC 128/192/256,
  SBC XQ (até 552 kbps), Opus experimental;
- código **Apache-2.0 / MIT**; o binário embute BTstack, cuja licença é
  *pessoal, não comercial* (serve para uso próprio, não para revender).

Preço: você perde um dongle para o Windows (ele passa a ser exclusivo do
A2DPWB) e precisa de um adaptador **suportado**.

### O dongle desta máquina não serve

O BARROT/UGREEN **CM748** (`VID_33FA&PID_0012`, chip **Barrot BR8554**)
enumera como HCI padrão (classe `E0/01/01`, serviço `BTHUSB`), então o WinUSB
pega — mas o A2DPWB não tem *firmware loader* para Barrot. A lista suportada é:

| Chipset | Exemplo | Situação |
|---|---|---|
| Realtek RTL8761BU | TP-Link UB500 | ✅ melhor testado (precisa dos `.bin` do linux-firmware) |
| CSR8510 | dongles CSR genéricos | ✅ funciona sem firmware |
| Broadcom BCM20702 | ASUS BT400 | 🧪 experimental |
| Intel 8265/9260/AX200/AX201 | — | 🧪 experimental |
| **Barrot BR8554 (CM748)** | **o desta máquina** | ❌ sem loader |
| MediaTek / Qualcomm | MT7921/7922, QCA61x4 | ❌ |

Some isso ao teto de <200 kbps que o fabricante declara para esta família: mesmo
que o loader existisse, LDAC (mínimo 330 kbps) não caberia. **Para LDAC, este
dongle precisa ser trocado — em qualquer sistema operacional.**

### O ponto de atenção para o Arch

O BR8554 tem bug conhecido no Linux: `HCI_Read_Local_Extended_Features`
estoura timeout e o adaptador não sobe. Corrigido no kernel **6.18** e
retroportado para **6.12.58+** e **6.6.117+**
([SteamOS#2472](https://github.com/ValveSoftware/SteamOS/issues/2472)). No Arch,
use kernel ≥ 6.12.58 — o `linux` atual já está acima disso.

---

## 6. Opções sem pagar nada

Ver a escada completa, com bits/s e pré-requisitos, em
[QUALIDADE-MAXIMA.md](QUALIDADE-MAXIMA.md).

| Caminho | Qualidade real | Custo | Observação |
|---|---|---|---|
| **Windows stock (AAC)** | 160 kbps, teto do fone | 0 | É o que está ativo hoje. Estável. |
| **Cabo USB-C (modo DAC)** | PCM 24-bit/96 kHz, **lossless** | 0 | Melhor som possível neste fone. O H3S não tem P2: só BT ou USB-C. |
| **A2DPWB + dongle Realtek/CSR** | LDAC 330/660/990 · AAC 192/256 em 48 kHz | ~R$ 65 (dongle) | Open source, sem licença, sem driver de kernel. O dongle atual não serve. |
| **Linux + PipeWire** | LDAC 330/660/990 e aptX, escolha por clique | 0 | O dual boot Arch já está planejado. PipeWire expõe `ldac` como codec padrão. |
| **Dongle melhor** | destrava LDAC de verdade | hardware | Só faz sentido junto com o item acima. |
| Alternative A2DP | LDAC/aptX HD (AAC só na edição "with AAC CODEC support") | US$ 9,99 (US$ 5,99 no trial) | Não resolve banda do dongle; trial expira em silêncio. |

Conclusão prática: **não pague de novo**. No Windows, AAC stock + cabo quando
importa. Para LDAC de verdade, o caminho é **A2DPWB com um dongle novo** ou o
Linux — os dois de graça.

## 7. Comandos de verificação

```powershell
# o driver alternativo ainda está instalado?
Get-Service AltA2DP -ErrorAction SilentlyContinue
pnputil /enum-drivers | Select-String -Pattern "alta2dp" -Context 0,6

# qual endpoint está ativo e qual é o padrão
python tools\audio_doctor.py

# codec ativo (o Windows não expõe isso nativamente)
# opção gratuita: app "Bluetooth Audio Codec Viewer" (Microsoft Store)
```

Remoção completa do pacote (requer admin; apaga o `.inf`, não mexe em mais nada):

```powershell
pnputil /delete-driver oem25.inf /uninstall /force
```

> Cuidado: só faça isso se `pnputil /enum-drivers` confirmar que esse
> `oemNN.inf` é o `alta2dp.inf`. O número muda de máquina para máquina (nesta
> unidade, em 01/11/2026, era `oem25.inf`). Precisa de terminal como admin.

### Forçar SBC (se AAC der áudio mudo)

Existe um bug conhecido de negociação AAC: o stream abre e sai silêncio. O
workaround documentado é desligar o AAC do stack:

```powershell
New-Item -Path 'HKLM:\SYSTEM\CurrentControlSet\Services\BthA2dp\Parameters' -Force | Out-Null
Set-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Services\BthA2dp\Parameters' -Name 'BluetoothAacEnable' -Value 0 -Type DWord
```

Não aplique por reflexo: só se o sintoma for "abre, medidor mostra sinal do
lado do Windows, sai silêncio" **com o driver da Microsoft**. Nesta unidade o
AAC stock funcionou.
