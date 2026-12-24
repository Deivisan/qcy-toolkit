#!/usr/bin/env bash
# Extrai o btsnoop_hci.log de um bugreport.zip (ou copia um .log) e roda o analyzer.
# Uso: tools/android/qcy-btsnoop-extract.sh <bugreport.zip|btsnoop_hci.log> [outdir]
# Nao fala com o fone; so le o arquivo.
set -euo pipefail

if [ "${1:-}" = "" ] || [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  echo "Uso: $0 <bugreport.zip|btsnoop_hci.log> [outdir=padrao captura local] [--show-discovery] [--json]"
  exit 0
fi
src="$1"
outdir="${2:-captures}"
here="$(cd "$(dirname "$0")" && pwd)"
analyzer="$here/qcy-btsnoop-analyze.py"
mkdir -p "$outdir"

out="$outdir/btsnoop_hci.log"
if [ -f "$src" ] && [ "${src##*.}" = "log" ]; then
  cp "$src" "$out"
elif [ -f "$src" ]; then
  if ! command -v unzip >/dev/null 2>&1; then
    echo "erro: 'unzip' nao encontrado (Termux: pkg install unzip)" >&2
    exit 1
  fi
  entry="$(unzip -Z1 "$src" 2>/dev/null | grep -i -m1 'btsnoop.*\.log$' || true)"
  if [ -z "$entry" ]; then
    echo "erro: nenhum *btsnoop*.log dentro de $src" >&2
    exit 1
  fi
  echo "extraindo: $entry -> $out"
  unzip -p "$src" "$entry" > "$out"
else
  echo "arquivo nao encontrado: $src" >&2
  exit 1
fi

echo "captura salva em $out (NAO commitar capturas cruas; contem MAC/segredos)"
# argumentos extras (ex.: --show-discovery) vao para o analyzer
if [ "$#" -ge 2 ]; then shift 2; else shift "$#"; fi
echo "--- analise ---"
python3 "$analyzer" "$out" "$@"