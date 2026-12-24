# Instalação e uso — QCY H3S (repo único)

O núcleo é Python (bleak) e roda em **Linux** (BlueZ) e **Windows** (WinRT).
O app desktop PySide6 é específico de Windows; a CLI/MCP funcionam nos dois.
No Linux há ainda o lado de áudio/kernel do dongle Barrot (abaixo).

## 1. Núcleo + CLI (Linux e Windows)

Requisitos: Python 3.10+ e `bleak`.

```bash
# Debian/Arch/Fedora: use venv ou pip --user
python3 -m pip install --user bleak        # (no Arch: --break-system-packages se precisar)
# ou: python3 -m pip install -e .        # instala o pacote e o script `qcy`
```

Sem instalar nada, rode da raiz do repo:

```bash
./bin/qcy --help
./bin/qcy doctor          # diagnóstico do host Linux (NÃO conecta no fone)
export QCY_H3_BLE_ADDRESS="AA:BB:CC:DD:EE:FF"   # endereço BLE/GATT (pode diferir do MAC clássico)
./bin/qcy state           # lê tudo (somente leitura)
./bin/qcy anc adaptive
./bin/qcy eq get
./bin/qcy game on
./bin/qcy music next
```

Comandos destrutivos exigem confirmação explícita:

```bash
./bin/qcy --confirm SET_LDAC ldac off
./bin/qcy --confirm SET_MULTIPOINT multipoint on
```

Modo somente-leitura (bloqueia qualquer escrita no `WriteGuard`):

```bash
QCY_READ_ONLY=1 ./bin/qcy --read-only state
```

## 2. Servidor MCP

```bash
export QCY_H3_BLE_ADDRESS="AA:BB:CC:DD:EE:FF"   # opcional; sem isso exige 1 único H3/H3S no scan
python3 mcp_server.py
```

Regras no [docs/MCP-SERVER.md](docs/MCP-SERVER.md) e risco em
[docs/COMANDOS-DESTRUTIVOS.md](docs/COMANDOS-DESTRUTIVOS.md).

## 3. App Windows (PySide6)

```powershell
cd apps\windows
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r ..\..\requirements.txt PySide6 pyinstaller
python app.py
# build: pyinstaller --noconfirm QCY_H3_Controller.spec
```

O app importa `qcy_h3s` da raiz do repo (2 níveis acima). Ver
[docs/WINDOWS-APP-README.md](docs/WINDOWS-APP-README.md).

## 4. Linux — áudio/microfone do H3S com dongle Barrot `33fa:0012`

Estado atual: `btusb 0.8-barrot8` + `qcy-volume-sync` (ver docs/ESTADO-ATUAL.md).

```bash
# 1) btusb patcheado persistente (P2+P3 alt2+P4) + hook pacman + timer
sudo ./linux/btusb/qcy-btusb-fix --all
#   arquivos do pacote: linux/btusb/{qcy-btusb-fix.sh,50-qcy-btusb.hook,*.service,*.timer}
#   (ver linux/btusb/README.md para instalar em /usr/local/bin e /etc)

# 2) WirePlumber (mSBC desligado de propósito neste dongle)
mkdir -p ~/.config/wireplumber/wireplumber.conf.d
cp linux/wireplumber/51-qcy-h3s-bt.conf linux/wireplumber/52-qcy-disable-analog-mic.conf \
   ~/.config/wireplumber/wireplumber.conf.d/
systemctl --user restart wireplumber

# 3) Volume A2DP↔HFP + keeper de ligação
cp linux/systemd-user/qcy-volume-sync/qcy-volume-sync.sh ~/.local/bin/qcy-volume-sync
chmod +x ~/.local/bin/qcy-volume-sync
cp linux/systemd-user/qcy-volume-sync/qcy-volume-sync.service ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now qcy-volume-sync

# 4) checar
./bin/qcy doctor
cat /sys/module/btusb/version          # 0.8-barrot8
cat /sys/module/btusb/parameters/force_scofix   # N
```

Diagnóstico de mic: `tools/linux/qcy-mic-diagnose.sh`,
`tools/linux/qcy-mic-probe.sh`, `tools/linux/qcy-mic-transcribe.sh`
(veredito por transcrição; `absmax`/rms não provam nada).

> ⚠️ O cabo USB-C plugado desliga o rádio Bluetooth do fone. Remova para
> controlar via BT/áudio BT; use o cabo apenas para carga/áudio USB.

## 5. Testes (sem hardware)

```bash
python3 -m unittest discover -s tests -v
```