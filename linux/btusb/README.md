# qcy-btusb-fix — btusb 0.8-barrot8 persistente

Mantém o `btusb` patcheado (P2 SCO clássico + P3 CVSD 16-bit alt 2 + P4 log) para o
dongle Barrot `33fa:0012` + QCY H3S em **todos os kernels CachyOS**.

## Por que existe
O patch vive fora da árvore do kernel (`updates/dkms/btusb.ko`). Toda vez que
`linux-cachyos` atualiza, o stock `btusb 0.8` volta e o mic/áudio SCO quebra
(alt 1, `corrupted SCO packet`, sessão de áudio trava). Isto automatiza o
rebuild em toda atualização.

## Arquivos instalados
- `/usr/local/bin/qcy-btusb-fix` — script (cópia de `qcy-btusb-fix.sh`)
- `/etc/pacman.d/hooks/50-qcy-btusb.hook` — roda `qcy-btusb-fix --all` no
  PostTransaction de `linux-cachyos` / `linux-cachyos-headers`
- `/etc/systemd/system/qcy-btusb-fix.service` + `qcy-btusb-fix.timer` — rede de
  segurança 30 s após o boot (timer, não bloqueia o boot): garante/recarrega o
  módulo para o kernel em uso
- `/etc/modprobe.d/btusb-barrot-qcy.conf` — force_scofix=0, enable_autosuspend=0
- `/var/log/qcy-btusb-fix.log` e `/var/cache/qcy-btusb/` — log e tarball cacheado

## Requisito
`linux-cachyos-headers` precisa acompanhar o kernel (instalado; o pacote é
atualizado junto com `linux-cachyos`).

## Uso manual
```sh
sudo qcy-btusb-fix --all        # verifica/recompila todos os kernels instalados
sudo qcy-btusb-fix --reload     # alvo = uname -r; recarrega se recompilar
sudo qcy-btusb-fix 7.3.9-1-cachyos
```

## Verificar
```sh
cat /sys/module/btusb/version                  # 0.8-barrot8
modinfo -k "$(uname -r)" -n btusb              # .../updates/dkms/btusb.ko
dmesg | grep "SCO altsetting"                  # alt 2, air_mode=4, sco_mtu=255
```
