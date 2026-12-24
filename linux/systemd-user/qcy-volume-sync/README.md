# qcy-volume-sync — volume A2DP = HFP no QCY H3S

Serviço systemd de usuário que evita o volume ir a 100% quando o perfil
`headset-head-unit` (HFP) nasce ao iniciar uma captura/transcrição.

## Como funciona
- O WirePlumber guarda rotas de volume separadas para A2DP
  (`headset-output`) e HFP (`headset-hf-output`); a rota HFP costuma resetar
  para 100% quando o perfil é recriado (ex.: após pareamento/restart).
- O script observa `pactl subscribe`: no perfil `a2dp-sink` salva o volume do
  sink QCY em `~/.local/state/qcy-volume-sync/volume`; ao entrar em
  `headset-head-unit` aplica esse valor no sink HFP.

## Arquivos instalados
- `~/.local/bin/qcy-volume-sync` (cópia de `qcy-volume-sync.sh`)
- `~/.config/systemd/user/qcy-volume-sync.service` (habilitado)

## Verificar
```sh
systemctl --user status qcy-volume-sync
journalctl --user -u qcy-volume-sync -f
```
