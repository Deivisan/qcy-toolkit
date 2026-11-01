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

Além disso: o `Capability` do driver **nunca ofereceu LDAC** (`Ldac*` todos `0`).
Quando o firmware do fone estava com `0x23=1` (LDAC ligado), isso era bandeira
decorativa — o link negociava AAC do mesmo jeito.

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

## 5. Opções sem pagar nada

| Caminho | Qualidade real | Custo | Observação |
|---|---|---|---|
| **Windows stock (AAC)** | 160 kbps, teto do fone | 0 | É o que está ativo hoje. Estável. |
| **Cabo 3,5 mm** | lossless, sem codec, sem latência | 0 | Melhor som possível neste fone. |
| **Linux + PipeWire** | LDAC 330/660/990 e aptX, escolha por clique | 0 | O dual boot Arch já está planejado. PipeWire expõe `ldac` como codec padrão. |
| **Dongle melhor** | destrava LDAC de verdade | hardware | Só faz sentido junto com o item acima. |
| Alternative A2DP | LDAC/aptX HD | licença paga | Não resolve banda do dongle; trial expira em silêncio. |

Conclusão prática: **não pague de novo**. No Windows, AAC stock + cabo quando
importa. Para LDAC de verdade, o caminho é o Linux, onde o PipeWire já faz isso
sem licença.

## 6. Comandos de verificação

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
