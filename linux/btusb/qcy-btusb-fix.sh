#!/usr/bin/env bash
# qcy-btusb-fix — mantém o btusb patcheado (0.8-barrot8) para o dongle Barrot
# 33fa:0012 + QCY H3S em TODOS os kernels CachyOS instalados.
#
# Para cada kernel (--all) ou um kernel específico:
#   1. baixa o fonte exato do kernel (cdn.kernel.org; cache em /var/cache/qcy-btusb);
#   2. extrai drivers/bluetooth/btusb_main.c (ou btusb.c) + headers privados;
#   3. aplica P2 (SCO clássico 0x0028) + P3 (CVSD 16-bit alt 2 = 17 bytes) + P4 (log
#      "SCO altsetting") e marca VERSION "0.8-barrot8";
#   4. compila contra /lib/modules/<krel>/build com LLVM=1 (CachyOS é clang/LTO)
#      e instala em /lib/modules/<krel>/updates/dkms/btusb.ko;
#   5. depmod + confere modinfo -k <krel> (override precisa ganhar do stock);
#   6. garante /etc/modprobe.d/btusb-barrot-qcy.conf (force_scofix=0,
#      enable_autosuspend=0).
#
# Chamado pelo hook /etc/pacman.d/hooks/50-qcy-btusb.hook (PostTransaction)
# após instalar/atualizar linux-cachyos ou linux-cachyos-headers.
# Manual:  sudo qcy-btusb-fix --all
#          sudo qcy-btusb-fix --reload          # alvo = uname -r + recarrega módulo
#          sudo qcy-btusb-fix 7.3.9-1-cachyos   # alvo específico
set -euo pipefail

if [[ $EUID -ne 0 ]]; then exec sudo -E "$0" "$@"; fi

LOG=/var/log/qcy-btusb-fix.log
CACHE=/var/cache/qcy-btusb
WORK_BASE=/var/tmp/qcy-btusb-build
MODPROBE_CONF=/etc/modprobe.d/btusb-barrot-qcy.conf
TARGET_VERSION="0.8-barrot8"

mkdir -p "$CACHE" "$WORK_BASE"
touch "$LOG"
exec > >(tee -a "$LOG") 2>&1

log() { printf '%s qcy-btusb-fix: %s\n' "$(date '+%F %T')" "$*"; }
warn() { log "AVISO: $*"; }
die() { log "ERRO: $*"; exit 1; }

write_modprobe_conf() {
  cat > "$MODPROBE_CONF" <<'EOF'
# QCY H3S + UGREEN/Barrot 33fa:0012 — btusb patcheado (0.8-barrot8)
# force_scofix=1 sobrescreve sco_mtu 255->64 e quebra o mic; nunca religar.
# enable_autosuspend=0 evita suspender o dongle com link de áudio ativo.
options btusb force_scofix=0
options btusb enable_autosuspend=0
EOF
  chmod 644 "$MODPROBE_CONF"
}

patch_source() {
  python3 - "$1" <<'PY'
import sys
p = sys.argv[1]
t = open(p).read()
if "0.8-barrot8" in t:
    print("ja patcheado")
    sys.exit(0)
T = chr(9)
N = chr(10)
def L(*xs):
    return N.join(xs)

# data->flags usa indices de bit (test_bit/set_bit), NAO mascaras BIT(n).
lines = t.splitlines(keepends=True)
idx = None
for i, l in enumerate(lines):
    if l.startswith("#define BTUSB_ALT6_CONTINUOUS_TX"):
        idx = i
        break
if idx is None:
    raise SystemExit("P3: ancora dos defines de data->flags nao encontrada")
used = set()
for l in lines:
    if l.startswith("#define BTUSB_"):
        parts = l.split()
        if len(parts) == 3 and parts[2].isdigit():
            used.add(int(parts[2]))
bit = 0
while bit in used:
    bit += 1
lines.insert(idx + 1, "#define BTUSB_BROKEN_SCO_ALT" + T + T + str(bit) + N)
t = "".join(lines)

p3old = L(
 T*2 + "if (data->air_mode == HCI_NOTIFY_ENABLE_SCO_CVSD) {",
 T*3 + "if (hdev->voice_setting & 0x0020) {",
 T*4 + "static const int alts[3] = { 2, 4, 5 };",
 T*4 + "unsigned int sco_idx;",
 "",
 T*4 + "sco_idx = min_t(unsigned int, data->sco_num - 1,",
 T*6 + "ARRAY_SIZE(alts) - 1);",
 T*4 + "new_alts = alts[sco_idx];",
 T*3 + "} else {",
)
p3new = L(
 T*2 + "if (data->air_mode == HCI_NOTIFY_ENABLE_SCO_CVSD) {",
 T*3 + "if (hdev->voice_setting & 0x0020) {",
 T*4 + "static const int alts[3] = { 2, 4, 5 };",
 T*4 + "unsigned int sco_idx;",
 "",
 T*4 + "sco_idx = min_t(unsigned int, data->sco_num - 1,",
 T*6 + "ARRAY_SIZE(alts) - 1);",
 T*4 + "new_alts = alts[sco_idx];",
 T*3 + "} else if (test_bit(BTUSB_BROKEN_SCO_ALT, &data->flags)) {",
 T*4 + "/* Barrot 33fa:0010/0012: CVSD 16-bit = 48 bytes por pacote HCI",
 T*4 + " * (24 amostras a 8 kHz = 3 ms), que cabe exatamente em 3 frames",
 T*4 + " * USB do alt 2 (3 x 17 = 51 = 3 + 48). O alt 3 (25 B) quebrava o",
 T*4 + " * framing e gerava corrupted SCO/buzz; o alt 2 e o ramo 2EV3",
 T*4 + " * do mainline, so que o Barrot nao anuncia 2EV3.",
 T*4 + " */",
 T*4 + "static const int alts[3] = { 2, 4, 5 };",
 T*4 + "unsigned int sco_idx;",
 "",
 T*4 + "sco_idx = min_t(unsigned int, data->sco_num - 1,",
 T*6 + "ARRAY_SIZE(alts) - 1);",
 T*4 + "new_alts = alts[sco_idx];",
 T*3 + "} else {",
)
if t.count(p3old) != 1:
    raise SystemExit("P3: ancora do ramo CVSD/tabela nao encontrada (%d)" % t.count(p3old))
t = t.replace(p3old, p3new, 1)

p3probe_old = L(
 T + "if (id->driver_info & BTUSB_BROKEN_ISOC)",
 T*2 + "data->isoc = NULL;",
)
if t.count(p3probe_old) != 1:
    raise SystemExit("P3: ancora do probe nao encontrada")
p3probe_add = L(
 T + "/* Barrot 33fa:0010/0012: o SCO CVSD usa 16-bit (BT_VOICE_CVSD_16BIT",
 T + " * = 0x0060 no socket), apesar de hdev->voice_setting ler 0x0000 no",
 T + " * init. Precisa do alt 2 (17 B/frame -> dlen 48 = 24 amostras/3 ms).",
 T + " * Sem isso o kernel cai no alt 1 e o mic vira corrupted SCO/buzz.",
 T + " */",
 T + "if (id->driver_info & BTUSB_BARROT)",
 T*2 + "set_bit(BTUSB_BROKEN_SCO_ALT, &data->flags);",
 "") + N + p3probe_old
t = t.replace(p3probe_old, p3probe_add, 1)

p2anchor = L(
 T + "if (id->driver_info & BTUSB_BCM2045)",
 T*2 + "hci_set_quirk(hdev, HCI_QUIRK_BROKEN_STORED_LINK_KEY);",
)
if t.count(p2anchor) != 1:
    raise SystemExit("P2: ancora BCM2045 nao encontrada")
p2add = N + N + L(
 T + "/* Barrot 33fa:0010/0012: firmware anuncia Enhanced Setup SCO (0x043d)",
 T + " * mas rejeita em runtime -> cai para o comando classico (0x0028), como",
 T + " * o driver do Windows. Precedente: btmtk MT6639 (mai/2026).",
 T + " */",
 T + "if (id->driver_info & BTUSB_BARROT)",
 T*2 + "hci_set_quirk(hdev, HCI_QUIRK_BROKEN_ENHANCED_SETUP_SYNC_CONN);",
)
t = t.replace(p2anchor, p2anchor + p2add, 1)

p4old = L(
 T*2 + "if (btusb_switch_alt_setting(hdev, new_alts) < 0)",
 T*3 + 'bt_dev_err(hdev, "set USB alt:(%d) failed!", new_alts);',
)
if t.count(p4old) != 1:
    raise SystemExit("P4: ancora do switch_alt_setting nao encontrada")
p4new = L(
 T*2 + 'bt_dev_info(hdev, "SCO altsetting: %d (air_mode=%u sco_num=%u "',
 T*3 + '     "voice_setting=0x%04x flag=%u sco_mtu=%u)",',
 T*3 + "     new_alts, data->air_mode, data->sco_num,",
 T*3 + "     hdev->voice_setting,",
 T*3 + "     test_bit(BTUSB_BROKEN_SCO_ALT, &data->flags),",
 T*3 + "     hdev->sco_mtu);",
 T*2 + "if (btusb_switch_alt_setting(hdev, new_alts) < 0)",
 T*3 + 'bt_dev_err(hdev, "set USB alt:(%d) failed!", new_alts);',
)
t = t.replace(p4old, p4new, 1)

if t.count('#define VERSION "0.8"') != 1:
    raise SystemExit("VERSION nao encontrado")
t = t.replace('#define VERSION "0.8"', '#define VERSION "0.8-barrot8"', 1)
open(p, "w").write(t)
print("P2+P3+P4 aplicados -> 0.8-barrot8 (bit %d)" % bit)
PY
  grep -q 'VERSION "0.8-barrot8"' "$1" || die "patch: VERSION barrot7 nao aplicada"
  grep -q "BTUSB_BROKEN_SCO_ALT" "$1" || die "patch: P3 nao aplicou"
  grep -q "SCO altsetting:" "$1" || die "patch: P4 nao aplicou"
  grep -q 'CVSD 16-bit = 48 bytes' "$1" || die "patch: P3 tabela {2,4,5} nao aplicada"
}

process_kernel() {
  local krel="$1"
  log "=== kernel $krel ==="
  local out="/lib/modules/$krel/updates/dkms/btusb.ko"
  if [[ -f "$out" ]]; then
    local cur_v cur_vm
    cur_v=$(modinfo -F version "$out" 2>/dev/null || true)
    cur_vm=$(modinfo -F vermagic "$out" 2>/dev/null | awk '{print $1}')
    if [[ "$cur_v" == "$TARGET_VERSION" && "$cur_vm" == "$krel" ]]; then
      log "ja ok ($cur_v / vermagic $cur_vm)"
      return 0
    fi
  fi

  local base
  base=$(printf '%s' "$krel" | cut -d- -f1)
  case "$base" in
    [0-9]*.[0-9]*.[0-9]*) ;;
    *) warn "versao de kernel nao reconhecida: $krel"; return 1 ;;
  esac

  local kbuild="/lib/modules/$krel/build"
  if [[ ! -f "$kbuild/Makefile" ]]; then
    warn "$krel sem headers ($kbuild/Makefile ausente) — instale linux-cachyos-headers; pulando"
    return 1
  fi

  local major tb url
  major=${base%%.*}
  tb="linux-$base.tar.xz"
  url="https://cdn.kernel.org/pub/linux/kernel/v$major.x/$tb"
  if [[ ! -s "$CACHE/$tb" ]]; then
    log "baixando $url"
    local got=0 tries=0
    while [[ $tries -lt 6 && $got -eq 0 ]]; do
      tries=$((tries + 1))
      for mu in "https://cdn.kernel.org/pub/linux/kernel/v$major.x/$tb" "https://mirrors.edge.kernel.org/pub/linux/kernel/v$major.x/$tb"; do
        if curl -fsSL --connect-timeout 10 --max-time 600 -o "$CACHE/$tb.tmp" "$mu"; then
          mv "$CACHE/$tb.tmp" "$CACHE/$tb"; got=1; break
        fi
      done
      if [[ $got -eq 0 ]]; then
        sleep 5
        log "tentativa $tries falhou; repetindo..."
      fi
    done
    if [[ $got -eq 0 ]]; then
      rm -f "$CACHE/$tb.tmp"; warn "falha ao baixar $url (6 tentativas)"; return 1
    fi
  fi

  local work="$WORK_BASE/$krel"
  rm -rf "$work"; mkdir -p "$work"
  local prefix="linux-$base/drivers/bluetooth"
  local src=btusb_main.c
  if ! tar -tJf "$CACHE/$tb" "$prefix/$src" >/dev/null 2>&1; then src=btusb.c; fi
  if ! tar -xJf "$CACHE/$tb" -C "$work" --strip-components=3         "$prefix/$src" "$prefix/btintel.h" "$prefix/btbcm.h" "$prefix/btrtl.h" "$prefix/btmtk.h"; then
    warn "falha ao extrair fontes de $tb ($src)"; return 1
  fi
  [[ "$src" == "btusb.c" ]] || mv "$work/$src" "$work/btusb.c"
  log "fonte: $src -> btusb.c"

  patch_source "$work/btusb.c"

  printf 'obj-m += btusb.o\n\nall:\n\t$(MAKE) -C %s M=%s LLVM=1 modules\n\nclean:\n\t$(MAKE) -C %s M=%s clean\n' \
    "$kbuild" "$work" "$kbuild" "$work" > "$work/Makefile"

  log "compilando contra $kbuild (LLVM=1)"
  if ! make -C "$work" >"$work/build.log" 2>&1; then
    tail -20 "$work/build.log" | while IFS= read -r l; do log "  $l"; done
    warn "build falhou para $krel (log: $work/build.log)"; return 1
  fi
  if [[ ! -f "$work/btusb.ko" ]]; then warn "build nao gerou btusb.ko"; return 1; fi

  local bv bvm
  bv=$(modinfo -F version "$work/btusb.ko" 2>/dev/null || true)
  bvm=$(modinfo -F vermagic "$work/btusb.ko" 2>/dev/null | awk '{print $1}')
  if [[ "$bv" != "$TARGET_VERSION" ]]; then warn "versao do modulo inesperada: $bv"; return 1; fi
  if [[ "$bvm" != "$krel" ]]; then warn "vermagic $bvm != $krel"; return 1; fi

  install -Dm644 "$work/btusb.ko" "$out"
  depmod -a "$krel"

  local got want gv
  got=$(readlink -f "$(modinfo -k "$krel" -n btusb 2>/dev/null || true)")
  want=$(readlink -f "$out")
  if [[ "$got" != "$want" ]]; then
    warn "gate falhou: modinfo -k $krel aponta para $got (esperado $want)"; return 1
  fi
  gv=$(modinfo -k "$krel" -F version btusb 2>/dev/null || true)
  if [[ "$gv" != "$TARGET_VERSION" ]]; then warn "versao ativa inesperada: $gv"; return 1; fi
  log "OK $krel: btusb $gv instalado em $out (override ativo para este kernel)"

  if [[ $RELOAD -eq 1 && "$krel" == "$(uname -r)" ]]; then
    systemctl stop bluetooth 2>/dev/null || true
    modprobe -r btusb 2>/dev/null || true
    modprobe btusb || warn "falha ao recarregar btusb; reinicie bluetooth ou o PC"
    systemctl start bluetooth 2>/dev/null || true
    log "versao em uso agora: $(cat /sys/module/btusb/version 2>/dev/null || echo '?')"
  fi
  return 0
}

RELOAD=0
if [[ $# -gt 0 && "$1" == "--reload" ]]; then RELOAD=1; shift; fi

write_modprobe_conf

RC=0
if [[ $# -eq 0 ]]; then
  process_kernel "$(uname -r)" || RC=1
elif [[ "$1" == "--all" ]]; then
  found=0
  for krel in $(ls /lib/modules 2>/dev/null); do
    if [[ -d "/lib/modules/$krel" && -e "/lib/modules/$krel/build/Makefile" ]]; then
      found=1
      process_kernel "$krel" || RC=1
    fi
  done
  if [[ $found -eq 0 ]]; then warn "nenhum kernel com headers encontrado"; RC=1; fi
else
  process_kernel "$1" || RC=1
fi

if [[ $RC -eq 0 ]]; then log "concluido sem erros"; else warn "concluido com erros (rc=$RC)"; fi
exit $RC
