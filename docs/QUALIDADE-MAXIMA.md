# Qualidade máxima: a escada completa, do AAC de 160k ao lossless

Complemento prático do [CODECS-WINDOWS.md](CODECS-WINDOWS.md). Aquele explica
*por que* o LDAC é pago no Windows; este diz **o que fazer, em ordem de custo e
de ganho real**, com o que foi medido nesta máquina.

Medido em **01/11/2026**, Windows 11 `10.0.26300`, QCY H3S firmware
`30 03 00 01 08`, dongle BARROT CM748.

---

## 1. O que muda o som (e o que é placebo)

| Alavanca | Ganho audível | Custo | Estado aqui |
|---|---|---|---|
| **EQ do fone** (estava com −6 dB em 10 kHz) | **grande** | R$ 0 | ✅ zerado |
| **Aprimoramentos de áudio** do Windows (APO) | pequeno/médio | R$ 0 | ✅ desligado |
| **Codec** (SBC → AAC → LDAC) | médio a grande | dongle ou licença | ❌ AAC 160k |
| **Sample rate do endpoint** (44,1 × 48 kHz) | discutível, não provado | R$ 0 | 48 kHz (padrão) |
| "Volume boost", normalização, nivelamento | zero (só volume) | R$ 0 | — |
| Spatial audio / 360° | **piora** (e desliga o LDAC) | R$ 0 | desligado |

Ordem correta de ataque: EQ → efeitos → codec → cabo. Sempre nessa ordem,
porque o EQ mexe ±6 dB e o codec mexe em coisa de 2 a 4 dB equivalentes.

## 2. O que este fone realmente suporta

Não é chute: o SDP do H3S foi lido por HCI log independente
([Gough's Tech Zone](https://goughlui.com/2025/11/17/review-qcy-h3s-ldac-dual-driver-bluetooth-v6-0-anc-headphones/)).

| Codec | Faixas | Bits |
|---|---|---|
| SBC | 16 / 32 / 44,1 / 48 kHz, joint stereo, bitpool 2–38 | 16 |
| **AAC-LC** | 44,1 / 48 kHz, mono/estéreo, VBR | 16 |
| **LDAC** | 44,1 / 48 / 88,2 / 96 kHz | 24 |
| **USB-C (UAC)** | 44,1 / 48 / 96 kHz | **16/24** |

Três consequências que mudam a estratégia:

1. **O H3S não tem jack 3,5 mm.** Só Bluetooth ou cabo USB-C. (O H3 Pro tem P2;
   o H3S não.)
2. **Ele é uma placa de som USB.** Ao plugar o cabo em uma porta de dados, ele
   enumera como `USB\VID_3654&PID_4A55` e aceita PCM 24-bit/96 kHz. Isso não é
   codec: é áudio cru. É o melhor som fisicamente possível neste fone.
3. **LDAC e multipoint são exclusivos** (a própria QCY documenta). Ligar o LDAC
   no app derruba a conexão dupla com celular + PC.

## 3. A escada, do pior ao melhor

| # | Caminho | Bits/s efetivos | Custo | Pré-requisito |
|---|---|---|---|---|
| 1 | **Windows stock, AAC** (atual) | ~160 kbps | R$ 0 | — |
| 2 | Stock + endpoint em 44,1 kHz | ~160 kbps | R$ 0 | `tools/audio_format.py` |
| 3 | **A2DPWB + dongle Realtek**, AAC | 128/192/**256** kbps em 48 kHz | ~R$ 65 | dongle novo |
| 4 | **A2DPWB + dongle Realtek**, LDAC | 330/660/**990** kbps | ~R$ 65 | dongle novo + LDAC no fone |
| 5 | **Cabo USB-C** (modo DAC) | PCM 24-bit/96 kHz (**lossless**) | R$ 0 | cabo com dados |
| 6 | **Arch + PipeWire**, LDAC | 330/660/990 kbps | R$ 0 | dual boot (já planejado) |

O item 5 vence todos os outros em qualidade e custa zero. O item 4 é o melhor
sem cabo. O item 6 é o melhor sem comprar nada.

### Por que o item 2 está "no meio"

O encoder AAC do Windows é caixa-preta: um perfil, sem bitrate nem sample rate
configuráveis. A hipótese é que ele codifique em 44,1 kHz — se for verdade, o
endpoint em 48 kHz obriga uma reamostragem antes do encoder.

`tools/audio_format.py` troca o formato do endpoint (é a mesma coisa que o
combo "Formato padrão" nas Propriedades do dispositivo, mas por script). **É um
teste A/B, não uma melhoria provada.** Não conseguimos medir o rate real do
encoder sem um sniffer HCI, então não afirmamos ganho.

```powershell
python tools\audio_format.py --rate 44100    # testa 44,1 kHz
python tools\audio_format.py --restore       # volta ao backup
```

Deixe a máquina em 48 kHz por padrão: em conteúdo 48 kHz (vídeo, YouTube, jogos)
é o outro lado da mesma moeda, e o padrão do Windows é mais previsível.

## 4. O item 4 na prática: A2DPWB com dongle suportado

[A2DP-Windows-Bridge](https://github.com/SeiyaFunaokaJP/A2DP-Windows-Bridge)
roda a pilha Bluetooth inteira em user mode (BTstack) sobre um dongle tomado do
Windows via WinUSB. Sem driver de kernel, sem assinatura, Apache-2.0/MIT.

- **Dongle:** TP-Link **UB500** (Realtek RTL8761BU) — o mais testado pelo autor,
  ~R$ 65 no Brasil. CSR8510 genérico também serve, e não precisa de firmware.
- **O dongle atual não serve:** Barrot BR8554 não tem *firmware loader* no
  A2DPWB e a família declara <200 kbps — não cabe nem o LDAC mínimo (330).
- **Custo real:** o PC perde o rádio Bluetooth enquanto o A2DPWB estiver
  rodando (ele toma o adaptador). O programa restaura o driver depois.
- **Antes de usar:** ligar o LDAC no fone (`set_ldac(True)`), senão o fone não
  anuncia LDAC no SDP. Isso derruba o multipoint.

## 5. O item 5 na prática: cabo USB-C

1. Cabo **com dados** (o que veio na caixa é de carga; muitos cabos de celular
   funcionam).
2. Plugar. O fone aparece como endpoint novo de nome parecido, com driver USB
   Audio 2.0.
3. Conferir o formato:

```powershell
python tools\audio_format.py --list
```

4. Se o padrão vier 48 kHz/16-bit, subir para 24-bit:

```powershell
python tools\audio_format.py --bits 24
```

Relatos divergem sobre o ANC no modo cabo — a QCY diz que funciona, reviews
dizem que fica passivo. **Testar, não assumir.**

## 6. O item 6: Arch + PipeWire

O dual boot já está no plano. No Arch, `pipewire` + `wireplumber` negociam LDAC
330/660/990 nativamente: aparece como opção de codec por dispositivo, sem
driver, sem licença, sem dongle novo — **desde que o kernel seja ≥ 6.12.58**, que
é onde o bug do BR8554 (`HCI_Read_Local_Extended_Features` estourando timeout)
foi corrigido. Qualquer kernel atual do Arch já está acima disso.

## 7. E a licença do Alternative A2DP?

| Item | Valor |
|---|---|
| Preço regular | **US$ 9,99** (uma vez, travada nesta máquina) |
| Preço durante o trial | **US$ 5,99** |
| LDAC / aptX HD / aptX LL | **inclusos na licença base** |
| **AAC configurável** | exige a edição *"with AAC CODEC support"* |

Ou seja: o caminho "mais AAC" é justamente o que custa mais. E para este fone o
LDAC (que vem na base) seria o prêmio — mas **o dongle atual não sustenta
330 kbps**, então pagar não resolve. O gargalo aqui é o rádio, não a licença.

E o trial **não reinicia**: reinstalar o driver reinicia o relógio de 7 dias
apenas na primeira instalação da máquina; nesta unidade ele já expirou uma vez e
foi o que zerou o áudio (ver [FALHA-TRAVAMENTO.md](FALHA-TRAVAMENTO.md)).

## 8. Recomendação por uso

| Uso | Escolha |
|---|---|
| Ouvir música com atenção, no PC | **cabo USB-C, 24-bit/96 kHz** — grátis, ganha de tudo |
| Usar o PC sem cabo e sem comprar nada | **stock AAC** (o que já está hoje) |
| Wireless com qualidade e PC sem cabo | **UB500 (~R$ 65) + A2DPWB**, LDAC 660/990 |
| Quando o Arch entrar | **PipeWire + LDAC 990** com o dongle atual, de graça |
| Jogar / assistir vídeo | stock AAC ou P2 só no H3 Pro — LDAC tem latência alta |

## 9. Comandos de verificação

```powershell
# estado do caminho atual (driver, endpoints, pico)
python tools\audio_doctor.py

# formato de cada endpoint do fone
python tools\audio_format.py --list

# aprimoramentos de audio (APO)
python tools\audio_enhancements.py
python tools\audio_enhancements.py --off
python tools\audio_enhancements.py --on

# formato do endpoint
python tools\audio_format.py --rate 44100
python tools\audio_format.py --restore
```

Estado aplicado nesta sessão:

```
endpoint  {a84f83db-f184-4aa8-83fa-8c73b7ba16d8}  48000 Hz / 16 bit / 2 ch
Disable_SysFx = 1        (aprimoramentos desligados)
EQ           [0]*10      (era [0,0,0,0,0,300,0,0,-600,0])
LDAC         desligado   (0x23=0; ligar antes de qualquer caminho LDAC)
```
