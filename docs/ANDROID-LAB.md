# Laboratório Android — Poco X7 Pro como capturador/validador do QCY H3S

> Branch **`android-test`** (24/12/2026). Esta branch existe para ser clonada
> **no celular** e validada fora do PC: capturar o BLE do H3S com o app
> oficial + nRF Connect, analisar o `btsnoop`, registrar achados e levar de
> volta para a `main` no PC. **Nada aqui autoriza mexer no fone durante
> chamada nem comando destrutivo sem ok do Deivi.**

## 0. Por que o Android

- O fone aceita **um cliente BLE por vez**; o app QCY no celular é o único
  cliente "oficial" que vemos falar com o firmware.
- No Linux, um scan BLE de 8 s **não anunciou** o H3S durante chamada HFP
  (`docs/ESTADO-ATUAL.md`); o celular vê o fone normalmente via BR/EDR + BLE.
- O Android permite **HCI snoop log** sem root (`adb bugreport`) e o
  **nRF Connect** exporta scan/services — dá para responder:
  endereço BLE, mapa GATT (existe `AE00`/`FD00` além de `A002`?), comandos
  RCSP do app em cada tela, mapa de funções liberado pelo servidor QCY,
  sequência de OTA/auth.

Issues relacionadas: **#2** (endereço/GATT), **#3** (captura Android),
**#4** (OTA/UFW), **#11** (Cmd IDs), **#12** (ANC), **#26** (privacidade).

## 1. Regras de segurança (valem no celular)

1. **Um cliente BLE por vez.** Feche o app QCY antes de usar o nRF Connect e
   vice-versa; não deixe o fone conectado a dois apps/celulares.
2. **Somente leitura no nRF Connect.** Ler serviços/characteristics, ver
   adverts; **não escrever** characteristics nem mandar comandos por lá (é
   fácil travar o fone com write aleatório).
3. **Nada destrutivo pelo app oficial** durante a captura: não atualizar
   firmware, não resetar, não trocar pareamento, não mexer em LDAC/multipoint
   além de abrir a tela.
4. **Captura crua não vai para o repo público** (`Deivisan/qcy-toolkit` é
   público!). `btsnoop_hci.log`, bugreport e screenshots com MAC/serial ficam
   em `captures/` (ignorado pelo `.gitignore`); commite só resumo sanitizado
   (MAC/serial trocados por placeholder, segredos fora).
5. Não iniciar teste com o fone em chamada/uso; esperar o Deivi liberar.

## 2. O que capturar (ordem de prioridade)

1. **HCI snoop log completo** de uma sessão no **QCY Audio**:
   - conectar ao H3S;
   - passar por todas as telas: início (bateria/versão), ANC/transparência,
     EQ (ler; opcionalmente mudar um preset/banda e voltar), game mode,
     LDAC, multipoint, mapa de botões/configurações;
   - abrir a tela de **atualização de firmware** e apenas **verificar** (não
     atualizar);
   - desconectar/parar.
2. **nRF Connect for Mobile** (fechar o QCY antes):
   - scan: anotar/exportar **endereço BLE**, nome, Manufacturer Data,
     Service UUIDs e RSSI do "QCY H3S";
   - conectar e listar **Services/Characteristics** (só ler; exportar
     screenshot/lista). Procurar `0000A002`, `0000AE00`, `0000FD00` e
     Device Info (`0x180A`).
3. **Screenshots** de todas as telas do app QCY do H3S (mapa de funções,
   versão de firmware, "atualização disponível?").
4. Se possível, um **segundo btsnoop** curto só com o fone em chamada/A2DP
   (sem abrir o app) para ver se o advertiser BLE aparece nesse estado.

## 3. Ativar o HCI snoop log (sem root)

1. Configurações → Sobre o telefone → tocar 7× em "Versão do HyperOS" (ou
   "Número da versão") para ativar Opções do desenvolvedor.
2. Opções do desenvolvedor → **"Ativar registro de despejo HCI do Bluetooth"**
   (`Enable Bluetooth HCI snoop log`) → ON.
3. Desligar e religar o Bluetooth (ou reiniciar o celular).
4. Fazer a sessão de captura (item 2 acima).
5. Extrair o log:
   - **Opção A (PC, recomendado):** no PC, `adb bugreport bugreport.zip`;
     `tools/android/qcy-btsnoop-extract.sh bugreport.zip captures/` faz o
     unzip de `FS/data/misc/bluetooth/logs/btsnoop_hci.log` e roda o
     analisador.
   - **Opção B (só celular):** Opções do desenvolvedor → "Fazer relatório de
     bug" / Compartilhar relatório → salvar o zip em `Download/`; no Termux:
     `tools/android/qcy-btsnoop-extract.sh ~/storage/downloads/bugreport*.zip captures/`.
     (No primeiro uso do Termux: `termux-setup-storage` e `pkg install unzip python`.)
6. Depois da captura, **desligar o HCI snoop** nas opções do desenvolvedor
   (ele fica gravando e consome espaço).

## 4. Termux no Poco X7 Pro (setup)

Instale o **Termux** pelo F-Droid (não a versão antiga da Play) e:

```bash
pkg update && pkg upgrade -y
pkg install -y git python unzip
termux-setup-storage

# clone da branch de laboratório (repo público; leitura não pede login)
git clone -b android-test https://github.com/Deivisan/qcy-toolkit.git ~/qcy-toolkit
cd ~/qcy-toolkit
python3 -m unittest discover -s tests -v    # 22 testes sem hardware (inclui parser btsnoop)
```

O analisador é **stdlib puro** (nada de scapy/wireshark). Uso:

```bash
python3 tools/android/qcy-btsnoop-analyze.py captures/btsnoop_hci.log
python3 tools/android/qcy-btsnoop-analyze.py captures/btsnoop_hci.log --show-discovery
python3 tools/android/qcy-btsnoop-analyze.py captures/btsnoop_hci.log --json > captures/resumo.json
```

Saída: advertising LE (endereço/nome/UUIDs/manufacturer data), conexão LE,
ATT (reads/writes/notifications), frames **RCSP** decodificados
(`CUSTOM/ANC`, `CUSTOM/EQ`, `CUSTOM/LDAC`, `OTA_*`, `GET_TARGET_INFO`…) e
bytes crus (possível handshake `RcspAuth` `0x00/0x01/0x02`).

## 5. Como devolver os achados para o PC / `main`

- Commitar na `android-test` só **resumos sanitizados** (markdown/JSON sem
  MAC, serial ou segredos; capturas cruas ficam fora do git em `captures/`).
  Se o `git push` da branch pedir login no celular, configure um token
  fine-grained (ou faça commit local e copie via `adb`/nuvem; no PC você
  extrai o patch).
- No PC: `git fetch origin && git checkout android-test && git pull` → revisar
  → rodar testes → atualizar issues (#2/#3/#4/#11/#12) e, se validado,
  `git checkout main && git merge android-test` (ou cherry-pick) → push.
- Achados para `docs/`: atualizar `docs/ESTADO-ATUAL.md` (endereço/serviços),
  `docs/FIRMWARE-JIELI-PLATAFORMA.md` (GATT/OTA/auth observados),
  `docs/PROTOCOLO-LEITURAS.md` (comandos/IDs vistos) e anexar (sanitizados)
  os screenshots em `docs/images/`.
- **Nunca** copiar `captures/` para o repo público; se precisar compartilhar
  no PC, use pasta local/pessoal (`/tmp/opencode/phone/`).

## 6. Checklist de validação no celular

- [ ] HCI snoop ON + sessão no QCY Audio passando por todas as telas;
- [ ] nRF Connect: scan (endereço BLE, manufacturer data, UUIDs) + Services;
- [ ] screenshots das telas (funções, versão, atualização);
- [ ] `qcy-btsnoop-extract.sh` rodou e gerou `captures/btsnoop_hci.log`;
- [ ] analisador mostrou `LE_ADV`/`LE_CONN`, ATT e frames RCSP; procurar
      `0000A002`/`0000AE00`/`FD00` na discovery (`--show-discovery`);
- [ ] verificar `0x30` versão, `0x17` ANC, `0x22` EQ, `0x2F` bateria, e se há
      `0xE1..0xE8`/auth;
- [ ] resumo sanitizado commitado na `android-test`; capturas cruas ignoradas;
- [ ] issues #2/#3/#4/#11/#12 atualizadas com o que foi observado.

## 7. Limitações

- Termux **não** acessa BlueZ/GATT do Android diretamente; o BLE é feito pelo
  app QCY/nRF Connect e o que analisamos é o snoop.
- Sem root não dá para puxar `btsnoop_hci.log` direto de
  `/data/misc/bluetooth/logs`; use `adb bugreport` (PC) ou o relatório de bug
  do sistema (celular).
- O snoop mostra o que o **app oficial** faz; comandos do nosso CLI (Linux
  `bleak`) só serão vistos em captura do PC com Bluetooth nativo/sniffer.