#!/usr/bin/env bash
# Inspeção read-only do USB do QCY H3S (VID 3654 PID 4a55) via sysfs.
# Não fala com o fone, não escreve nada; só lê /sys.
set -u
found=0
for d in /sys/bus/usb/devices/*; do
  [ -f "$d/idVendor" ] || continue
  vid=$(cat "$d/idVendor" 2>/dev/null)
  pid=$(cat "$d/idProduct" 2>/dev/null)
  if [ "$vid" = "3654" ] && [ "$pid" = "4a55" ]; then
    found=1
    echo "== $d ($vid:$pid) =="
    for f in manufacturer product serial bcdDevice version speed bDeviceClass bNumInterfaces; do
      [ -f "$d/$f" ] && echo "  $f: $(cat "$d/$f" 2>/dev/null)"
    done
    for i in "$d"/*:*; do
      [ -d "$i" ] || continue
      echo "  interface $(basename "$i"): class=$(cat "$i/bInterfaceClass" 2>/dev/null) subclass=$(cat "$i/bInterfaceSubClass" 2>/dev/null) proto=$(cat "$i/bInterfaceProtocol" 2>/dev/null)"
      drv=$(readlink "$i/driver" 2>/dev/null)
      [ -n "$drv" ] && echo "    driver: $(basename "$drv")"
    done
    echo "  (MSD/usb-storage ausente = sem interface de armazenamento; CDC ausente = sem ttyACM)"
  fi
done
if [ "$found" = 0 ]; then
  echo "QCY H3S USB (3654:4a55) não encontrado no sysfs. Plugue o cabo USB-C (isso desliga o rádio BT do fone) e rode de novo."
fi
